# Shared helpers, dot-sourced by the other scripts.

function Find-FH6GamePath {
    # Finds folders that hold forzahorizon6.exe, without scanning whole disks:
    #   <any drive>\*\*6\Content and <any drive>\*\*\*6\Content   (Xbox app libraries, e.g. E:\XBOX\Forza Horizon 6\Content)
    #   <Xbox library from the drive's .GamingRoot marker>\*6\Content
    #   <any drive>\*\steamapps\common\*6 and Program Files*\Steam\steamapps\common\*6   (Steam: no Content folder)
    param(
        # Folders to search from (default: every drive root). Used by tests.
        [string[]]$Roots
    )
    $patterns = New-Object System.Collections.Generic.List[string]
    if (-not $Roots) {
        # Plain property access on purpose: "ForEach-Object Root" honours -WhatIf
        # and returns nothing during a preview, which hid every drive.
        $Roots = @(Get-PSDrive -PSProvider FileSystem -ErrorAction SilentlyContinue |
            Where-Object { $_.Root -match '^[A-Z]:\\$' }) | Select-Object -ExpandProperty Root
    }
    foreach ($d in $Roots) {
        $d = $d.TrimEnd('\') + '\'
        $marker = Join-Path $d '.GamingRoot'
        if (Test-Path -LiteralPath $marker) {
            try {
                $b = [IO.File]::ReadAllBytes($marker)
                $rel = [Text.Encoding]::Unicode.GetString($b, 8, $b.Length - 8).Trim([char]0)
                if ($rel) { $patterns.Add((Join-Path (Join-Path $d $rel) '*6\Content')) }
            } catch { }
        }
        $patterns.Add("${d}*\*6\Content")
        $patterns.Add("${d}*\*\*6\Content")
        $patterns.Add("${d}*\steamapps\common\*6")
        $patterns.Add("${d}Program Files*\Steam\steamapps\common\*6")
    }
    $found = foreach ($p in $patterns) {
        Get-Item -Path $p -Force -ErrorAction SilentlyContinue |
            Where-Object { $_.PSIsContainer -and $_.FullName -notmatch '\\WindowsApps\\' -and (Test-Path -LiteralPath (Join-Path $_.FullName 'forzahorizon6.exe')) } |
            ForEach-Object { $_.FullName.TrimEnd('\') }
    }
    @($found | Sort-Object -Unique)
}

function Get-FH6Config {
    param([string]$ConfigPath)
    $repoRoot = Split-Path $PSScriptRoot -Parent
    if (-not $ConfigPath) { $ConfigPath = Join-Path $repoRoot 'fh6.config.psd1' }
    if (-not (Test-Path -LiteralPath $ConfigPath)) { throw "Config not found: $ConfigPath" }
    $cfg = Import-PowerShellDataFile -LiteralPath $ConfigPath
    foreach ($k in 'GamePath', 'BackupRoot', 'SnapshotDir', 'GameProcess') {
        if (-not $cfg.ContainsKey($k)) { throw "Config is missing '$k': $ConfigPath" }
    }
    # Relative BackupRoot / SnapshotDir are relative to the folder holding the config.
    $base = Split-Path $ConfigPath -Parent
    foreach ($k in 'BackupRoot', 'SnapshotDir') {
        if (-not [IO.Path]::IsPathRooted($cfg[$k])) { $cfg[$k] = Join-Path $base $cfg[$k] }
    }
    # GamePath 'auto' (or blank, or a path that no longer exists) finds the game by itself.
    # An explicit path that exists is always used as is, so a test or custom
    # folder is never silently swapped for the real game.
    $gp = "$($cfg.GamePath)".TrimEnd('\')
    if (-not $gp -or $gp -eq 'auto' -or -not (Test-Path -LiteralPath $gp)) {
        $hits = @(Find-FH6GamePath)   # @() so a single result stays a list, not a bare string
        if ($hits.Count -eq 0) {
            throw "Couldn't find Forza Horizon 6 (a '...6\Content' folder with forzahorizon6.exe). Set GamePath in $ConfigPath to the folder that holds forzahorizon6.exe."
        }
        if ($hits.Count -gt 1) {
            Write-Warning "Found more than one FH6 install; using $($hits[0]). Set GamePath in $ConfigPath to pick another: $($hits -join '; ')"
        }
        $gp = $hits[0]
    }
    $cfg.GamePath = $gp
    $cfg
}

function Get-RelativePath {
    param([string]$Root, [string]$FullPath)
    $root = $Root.TrimEnd('\') + '\'
    if (-not $FullPath.StartsWith($root, [StringComparison]::OrdinalIgnoreCase)) {
        throw "$FullPath is not under $Root"
    }
    $FullPath.Substring($root.Length)
}

function Assert-GameNotRunning {
    param($Config)
    if (Get-Process -Name $Config.GameProcess -ErrorAction SilentlyContinue) {
        throw "$($Config.GameProcess) is running. Close the game first."
    }
}

function Get-FileSha256 {
    param([string]$Path)
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
}

function Get-InstallRecordDir {
    param($Config)
    $dir = Join-Path $Config.BackupRoot 'installed'
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force $dir | Out-Null }
    $dir
}

function Get-ModHealth {
    # Checks an install record against the game folder and the mod's own folder.
    # Issues:
    #   missing / changed : the game file is gone or no longer what was deployed
    #                       (typically a game repair or update)
    #   updated / new     : the mod's own copy changed or gained a file since it
    #                       was installed (a new build of the mod is ready)
    param($Config, $Record)
    $src = $Record.Source
    $haveSrc = $src -and (Test-Path -LiteralPath $src)
    $known = @{}
    $problems = foreach ($f in $Record.Files) {
        $known[$f.RelPath.ToLower()] = $true
        $target = Join-Path $Config.GamePath $f.RelPath
        if (-not (Test-Path -LiteralPath $target)) {
            [pscustomobject]@{ RelPath = $f.RelPath; Issue = 'missing' }
        } elseif ((Get-FileSha256 $target) -ne $f.DeployedSHA256) {
            [pscustomobject]@{ RelPath = $f.RelPath; Issue = 'changed' }
        } elseif ($haveSrc) {
            $s = Join-Path $src $f.RelPath
            if ((Test-Path -LiteralPath $s) -and (Get-FileSha256 $s) -ne $f.DeployedSHA256) {
                [pscustomobject]@{ RelPath = $f.RelPath; Issue = 'updated' }
            }
        }
    }
    if ($haveSrc) {
        $srcRoot = (Resolve-Path -LiteralPath $src).Path.TrimEnd('\')
        $added = Get-ModFiles $srcRoot |
            ForEach-Object { Get-RelativePath $srcRoot $_.FullName } |
            Where-Object { -not $known.ContainsKey($_.ToLower()) } |
            ForEach-Object { [pscustomobject]@{ RelPath = $_; Issue = 'new' } }
        $problems = @($problems) + @($added)
    }
    $problems = @($problems | Where-Object { $_ })
    [pscustomobject]@{
        Ok            = ($problems.Count -eq 0)
        Problems      = $problems
        UpdateOnly    = ($problems.Count -gt 0 -and -not ($problems | Where-Object { $_.Issue -in 'missing', 'changed' }))
    }
}

function Get-ModFiles {
    # The files a mod deploys: everything in its folder except its README/mod.json and hidden files
    # (third-party archives can carry hidden provenance files that must not end up in Content).
    param([string]$ModPath)
    Get-ChildItem -LiteralPath $ModPath -Recurse -File -Force |
        Where-Object { $_.Name -notin 'README.md', 'mod.json', '.gitkeep' -and -not ($_.Attributes -band [IO.FileAttributes]::Hidden) }
}

function Get-LogicalPath {
    # media\X and mediapc\X are the same game file (mediapc overrides media).
    param([string]$RelPath)
    ($RelPath -replace '^(media|mediapc)\\', '').ToLower()
}

function Get-InstallRecords {
    param($Config)
    $dir = Get-InstallRecordDir $Config
    Get-ChildItem -LiteralPath $dir -Filter *.json -ErrorAction SilentlyContinue |
        ForEach-Object { Get-Content -LiteralPath $_.FullName -Raw | ConvertFrom-Json } |
        Sort-Object InstalledAt
}
