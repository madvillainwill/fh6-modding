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
    $defaultConfig = Join-Path $repoRoot 'fh6.config.psd1'
    if (-not $ConfigPath) { $ConfigPath = $defaultConfig }
    if (-not (Test-Path -LiteralPath $ConfigPath)) { throw "Config not found: $ConfigPath" }
    $ConfigPath = (Resolve-Path -LiteralPath $ConfigPath).Path
    $isDefaultConfig = $ConfigPath -eq ([IO.Path]::GetFullPath($defaultConfig))
    $cfg = Import-PowerShellDataFile -LiteralPath $ConfigPath
    foreach ($k in 'GamePath', 'BackupRoot', 'SnapshotDir', 'GameProcess') {
        if (-not $cfg.ContainsKey($k)) { throw "Config is missing '$k': $ConfigPath" }
    }
    # Relative BackupRoot / SnapshotDir are relative to the folder holding the config.
    $base = Split-Path $ConfigPath -Parent
    foreach ($k in 'BackupRoot', 'SnapshotDir') {
        if (-not [IO.Path]::IsPathRooted($cfg[$k])) { $cfg[$k] = Join-Path $base $cfg[$k] }
    }
    # GamePath 'auto' (or blank) finds the game by itself. An explicit path that exists is
    # always used as is. An explicit path that doesn't exist falls back to finding the game,
    # with a warning, but only in the main fh6.config.psd1 (the game moved): any other config
    # (-ConfigPath) points at a test folder, and a typo there must never reach the real game.
    $gp = "$($cfg.GamePath)".TrimEnd('\')
    $auto = -not $gp -or $gp -eq 'auto'
    if (-not $auto -and -not (Test-Path -LiteralPath $gp)) {
        if (-not $isDefaultConfig) { throw "GamePath in $ConfigPath doesn't exist: $gp" }
        Write-Warning "GamePath in $ConfigPath doesn't exist ($gp); looking for the game instead."
        $auto = $true
    }
    if ($auto) {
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
    # Same result as (Get-FileHash -Algorithm SHA256).Hash (upper-case hex). Not Get-FileHash itself:
    # in Windows PowerShell 5.1 it's a script that uses "ForEach-Object ProviderPath", which under
    # "powershell -File Deploy-Mod.ps1 ... -WhatIf" is skipped as a what-if and returns nothing.
    param([string]$Path)
    $full = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Path)
    $sha = [Security.Cryptography.SHA256]::Create()
    $fs = [IO.File]::OpenRead($full)
    try { [BitConverter]::ToString($sha.ComputeHash($fs)).Replace('-', '') }
    finally { $fs.Dispose(); $sha.Dispose() }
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
    #   missing / changed       : the game file is gone or no longer what was deployed
    #                             (typically a game repair or update)
    #   updated / new / removed : the mod's own copy changed, gained a file or dropped one
    #                             since it was installed (a new build of the mod is ready)
    param($Config, $Record)
    $src = $Record.Source
    $haveSrc = $src -and (Test-Path -LiteralPath $src)
    # the mod folder's deployable files now: lower-case relative path -> file
    $current = @{}
    if ($haveSrc) {
        $srcRoot = (Resolve-Path -LiteralPath $src).Path.TrimEnd('\')
        foreach ($m in Get-ModFiles $srcRoot) { $current[(Get-RelativePath $srcRoot $m.FullName).ToLower()] = $m }
    }
    $known = @{}
    $problems = foreach ($f in $Record.Files) {
        $key = $f.RelPath.ToLower()
        $known[$key] = $true
        $target = Join-Path $Config.GamePath $f.RelPath
        if (-not (Test-Path -LiteralPath $target)) {
            [pscustomobject]@{ RelPath = $f.RelPath; Issue = 'missing' }
        } elseif ((Get-FileSha256 $target) -ne $f.DeployedSHA256) {
            [pscustomobject]@{ RelPath = $f.RelPath; Issue = 'changed' }
        } elseif ($haveSrc) {
            if (-not $current.ContainsKey($key)) {
                [pscustomobject]@{ RelPath = $f.RelPath; Issue = 'removed' }
            } elseif ((Get-FileSha256 $current[$key].FullName) -ne $f.DeployedSHA256) {
                [pscustomobject]@{ RelPath = $f.RelPath; Issue = 'updated' }
            }
        }
    }
    if ($haveSrc) {
        $added = foreach ($key in $current.Keys) {
            if (-not $known.ContainsKey($key)) {
                [pscustomobject]@{ RelPath = (Get-RelativePath $srcRoot $current[$key].FullName); Issue = 'new' }
            }
        }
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
    # The files a mod deploys: everything in its folder except its README/mod.json and anything
    # hidden, i.e. a hidden file or any file inside a hidden folder (third-party archives can
    # carry hidden provenance files that must not end up in Content).
    # -HiddenOnly returns the hidden files that are skipped instead.
    param([string]$ModPath, [switch]$HiddenOnly)
    $hiddenAttr = [IO.FileAttributes]::Hidden
    $hiddenDirs = @(Get-ChildItem -LiteralPath $ModPath -Recurse -Directory -Force -ErrorAction SilentlyContinue |
        Where-Object { $_.Attributes -band $hiddenAttr } | Select-Object -ExpandProperty FullName)
    Get-ChildItem -LiteralPath $ModPath -Recurse -File -Force | Where-Object {
        $file = $_
        $isHidden = [bool]($file.Attributes -band $hiddenAttr) -or
            [bool]($hiddenDirs | Where-Object { $file.FullName.StartsWith($_.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase) })
        if ($HiddenOnly) { $isHidden }
        else { -not $isHidden -and $file.Name -notin 'README.md', 'mod.json', '.gitkeep' }
    }
}

function Get-PythonPath {
    # A python that actually runs, or $null. On a PC without Python, PATH still finds the
    # Windows "app execution alias" ...\WindowsApps\python.exe, which only prints "Python was
    # not found" and fails, so each candidate is tried once (the result is cached).
    if ($null -ne $script:FH6PythonPath) { if ($script:FH6PythonPath) { return $script:FH6PythonPath } else { return $null } }
    $ErrorActionPreference = 'Continue'   # Windows PowerShell 5.1: a native command's stderr must not throw here
    $script:FH6PythonPath = ''
    foreach ($c in @(Get-Command python -CommandType Application -All -ErrorAction SilentlyContinue)) {
        try { & $c.Source -I -c 'import sys' *> $null } catch { continue }
        if ($LASTEXITCODE -eq 0) { $script:FH6PythonPath = $c.Source; break }
    }
    if ($script:FH6PythonPath) { $script:FH6PythonPath } else { $null }
}

function Invoke-VerifyZip {
    # Runs tools\verify_zip.py on one zip, with the game's own copy as -Baseline when there is one.
    # Ran = $false when no working python was found (then nothing was checked).
    param([string]$ZipPath, [string]$Baseline)
    $python = Get-PythonPath
    if (-not $python) { return [pscustomobject]@{ Ran = $false; Ok = $true; Lines = @() } }
    $zargs = @()
    if ($Baseline) { $zargs += '--baseline', $Baseline }
    $zargs += $ZipPath
    $verify = Join-Path (Split-Path $PSScriptRoot -Parent) 'tools\verify_zip.py'
    $ErrorActionPreference = 'Continue'   # Windows PowerShell 5.1: python's stderr must not throw here
    $lines = @(& $python -I $verify @zargs 2>&1 | ForEach-Object { "$_" })
    [pscustomobject]@{ Ran = $true; Ok = ($LASTEXITCODE -eq 0); Lines = $lines }
}

function Test-OwnZipLoader {
    # mod.json { "ownZipLoader": true }: the mod's zips are mounted by its own loader from a manifest
    # with exact offsets (Revolusound's wevtapi.dll + zipmanifest.user.xml), not by the game's
    # reader, so the game-layout check doesn't apply and the zips must never be repacked.
    param([string]$ModPath)
    $meta = Join-Path $ModPath 'mod.json'
    if (-not $ModPath -or -not (Test-Path -LiteralPath $meta)) { return $false }
    try { [bool](Get-Content -LiteralPath $meta -Raw | ConvertFrom-Json).ownZipLoader } catch { $false }
}

function Assert-ModDeployable {
    # Deploy-Mod's checks that come before any change, other than overlaps with installed mods:
    # something to deploy, no Xbox package files, game zips in the game's layout (-Force skips
    # only the zip check). Mod-Menu also runs it before a variant switch removes the old version.
    param($Config, [string]$ModPath, [switch]$Force)
    $modFiles = @(Get-ModFiles $ModPath)
    if ($modFiles.Count -eq 0) { throw "No files to deploy in $ModPath" }
    # The Xbox package's own protected files (Content root splash images included).
    $blocked = @($modFiles | ForEach-Object { Get-RelativePath $ModPath $_.FullName } |
        Where-Object { $_ -match '^(appxmanifest\.xml|MicrosoftGame\.Config|hash\.manifest|layout_.*\.xml|SplashScreen.*\.png|AppWindowSplash.*\.bmp|StoreLogo.*\.png|Square.*Logo.*\.png)$' })
    if ($blocked) { throw "Mod contains Xbox package files that must not be replaced: $($blocked -join ', ')" }
    # Game zips need the game's layout (4096-byte alignment, 0x1123 fields); a normal zip crashes the game.
    if (Test-OwnZipLoader $ModPath) { return }   # its own loader reads them (see Test-OwnZipLoader)
    $zips = @($modFiles | Where-Object { $_.Extension -eq '.zip' })
    if ($zips.Count -eq 0) { return }
    $badZips = foreach ($z in $zips) {
        $rel = Get-RelativePath $ModPath $z.FullName
        # baseline = the game's own copy (its layout rules decide what this zip needs): the vanilla
        # backup if this file was already replaced, else the game file (media\X for mediapc\X)
        $stockRel = $rel -replace '^mediapc\\', 'media\'
        $backup = Join-Path (Join-Path $Config.BackupRoot 'vanilla') $stockRel
        $stock = Join-Path $Config.GamePath $stockRel
        $base = if (Test-Path -LiteralPath $backup) { $backup } elseif (Test-Path -LiteralPath $stock) { $stock } else { '' }
        $r = Invoke-VerifyZip $z.FullName $base
        if (-not $r.Ran) { Write-Warning 'python not found: zip layout not checked.'; break }
        if (-not $r.Ok) { "$rel`n    " + (($r.Lines | Select-Object -First 4) -join "`n    ") }
    }
    if ($badZips -and -not $Force) { throw "These zips don't have the game's layout and would likely crash it:`n  $($badZips -join "`n  ")`nRepack with tools\fzip_repack.py, or pass -Force." }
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
