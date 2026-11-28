# Helpers shared by every script (they dot-source this). Functions only, nothing runs on load.

function Find-FH6GamePath {
    # Every folder holding forzahorizon6.exe, found by trying a few likely paths per drive
    # rather than crawling whole disks (about 3 s all in):
    #   <drive>\*\*6*\Content, <drive>\*\*\*6*\Content   Xbox app libraries, e.g. E:\XBOX\Forza Horizon 6\Content
    #     (6* not 6: the Xbox app names a reinstall next to an old folder 'Forza Horizon 6_1')
    #   <library named in the drive's .GamingRoot>\*6*\Content
    #   <drive>\*\steamapps\common\*6*, Program Files*\Steam\steamapps\common\*6*   Steam, which has no Content folder
    param(
        # Where to start looking (default: every drive root). Tests point it at a dummy tree.
        [string[]]$Roots
    )
    $patterns = New-Object System.Collections.Generic.List[string]
    if (-not $Roots) {
        # -ExpandProperty on purpose, not "ForEach-Object Root": that one honours -WhatIf and
        # quietly returns nothing in a preview, which once made every drive disappear.
        $Roots = @(Get-PSDrive -PSProvider FileSystem -ErrorAction SilentlyContinue |
            Where-Object { $_.Root -match '^[A-Z]:\\$' }) | Select-Object -ExpandProperty Root
    }
    foreach ($d in $Roots) {
        $d = $d.TrimEnd('\') + '\'
        $marker = Join-Path $d '.GamingRoot'
        if (Test-Path -LiteralPath $marker) {
            try {
                $b = [IO.File]::ReadAllBytes($marker)
                $rel = [Text.Encoding]::Unicode.GetString($b, 8, $b.Length - 8).Trim([char]0)   # 8-byte header, then the library folder in UTF-16
                if ($rel) { $patterns.Add((Join-Path (Join-Path $d $rel) '*6*\Content')) }
            } catch { }
        }
        $patterns.Add("${d}*\*6*\Content")
        $patterns.Add("${d}*\*\*6*\Content")
        $patterns.Add("${d}*\steamapps\common\*6*")
        $patterns.Add("${d}Program Files*\Steam\steamapps\common\*6*")
    }
    $found = foreach ($p in $patterns) {
        Get-Item -Path $p -Force -ErrorAction SilentlyContinue |
            Where-Object { $_.PSIsContainer -and $_.FullName -notmatch '\\WindowsApps\\' -and (Test-Path -LiteralPath (Join-Path $_.FullName 'forzahorizon6.exe')) } |
            ForEach-Object { $_.FullName.TrimEnd('\') }
    }
    @($found | Sort-Object -Unique)
}

function Import-FH6DataFile {
    param([string]$Path)
    if (-not (Get-Command Import-PowerShellDataFile -ErrorAction SilentlyContinue)) {
        $utility = Join-Path $PSHOME 'Modules\Microsoft.PowerShell.Utility\Microsoft.PowerShell.Utility.psd1'
        try {
            Import-Module -Name $utility -ErrorAction Stop
        } catch {
            throw "Cannot load the PowerShell Utility module needed to read $Path. $($_.Exception.Message)"
        }
    }
    Import-PowerShellDataFile -LiteralPath $Path -ErrorAction Stop
}

function Get-FH6Config {
    param([string]$ConfigPath)
    $repoRoot = Split-Path $PSScriptRoot -Parent
    $defaultConfig = Join-Path $repoRoot 'fh6.config.psd1'
    if (-not $ConfigPath) { $ConfigPath = $defaultConfig }
    if (-not (Test-Path -LiteralPath $ConfigPath)) { throw "Config not found: $ConfigPath" }
    $ConfigPath = (Resolve-Path -LiteralPath $ConfigPath).Path
    $isDefaultConfig = $ConfigPath -eq ([IO.Path]::GetFullPath($defaultConfig))
    $cfg = Import-FH6DataFile -Path $ConfigPath
    foreach ($k in 'GamePath', 'BackupRoot', 'SnapshotDir', 'GameProcess') {
        if (-not $cfg.ContainsKey($k)) { throw "Config is missing '$k': $ConfigPath" }
    }
    # A relative BackupRoot / SnapshotDir hangs off the config's own folder, not the current directory.
    $base = Split-Path $ConfigPath -Parent
    foreach ($k in 'BackupRoot', 'SnapshotDir') {
        if (-not [IO.Path]::IsPathRooted($cfg[$k])) { $cfg[$k] = Join-Path $base $cfg[$k] }
    }
    # GamePath 'auto' (or blank) goes looking for the game. A path that exists always wins.
    # A path that doesn't exist only falls back to looking (with a warning) in the repo's own
    # fh6.config.psd1, where it just means the game moved. Any other config (-ConfigPath) is a
    # test config aimed at a dummy folder, and a typo there must never land a test on the real game.
    $gp = "$($cfg.GamePath)".Trim().Trim('"', "'").TrimEnd('\')
    $auto = -not $gp -or $gp -eq 'auto'
    $wanted = if ($auto) { '' } else { $gp }
    # Forgive the usual near misses: the exe itself, or the install folder above Content.
    if (-not $auto -and (Test-Path -LiteralPath $gp -PathType Leaf)) { $gp = Split-Path $gp -Parent }
    if (-not $auto -and (Test-Path -LiteralPath $gp -PathType Container) -and
        -not (Test-Path -LiteralPath (Join-Path $gp 'forzahorizon6.exe')) -and
        (Test-Path -LiteralPath (Join-Path $gp 'Content\forzahorizon6.exe'))) { $gp = Join-Path $gp 'Content' }
    if (-not $auto -and (Test-Path -LiteralPath $gp -PathType Container) -and
        -not (Test-Path -LiteralPath (Join-Path $gp 'forzahorizon6.exe'))) {
        throw "GamePath in $ConfigPath is '$wanted', but there's no forzahorizon6.exe in it. Point it at the folder that holds forzahorizon6.exe (Xbox app: the 'Content' folder, e.g. C:\XboxGames\Forza Horizon 6\Content)."
    }
    if (-not $auto -and -not (Test-Path -LiteralPath $gp)) {
        if (-not $isDefaultConfig) { throw "GamePath in $ConfigPath doesn't exist: $gp" }
        Write-Warning "GamePath in $ConfigPath doesn't exist ($gp); looking for the game instead."
        $auto = $true
    }
    if ($auto) {
        $hits = @(Find-FH6GamePath)   # without @() a single hit is a bare string and $hits[0] is its first letter
        if ($hits.Count -eq 0) {
            $why = if ($wanted) { "GamePath '$wanted' doesn't exist on this PC, and searching every drive" } else { 'Searching every drive' }
            throw "$why found no Forza Horizon 6 (a '...6\Content' folder with forzahorizon6.exe; installs inside C:\Program Files\WindowsApps can't be modded). Set GamePath in $ConfigPath to the folder that holds forzahorizon6.exe, e.g. C:\XboxGames\Forza Horizon 6\Content."
        }
        if ($hits.Count -gt 1) {
            Write-Warning "Found more than one FH6 install; using $($hits[0]). Set GamePath in $ConfigPath to pick another: $($hits -join '; ')"
        }
        $gp = $hits[0]
    }
    $cfg.GamePath = $gp
    $cfg
}

function Get-FH6Language {
    # Which language the menu (and the loading tips) should speak: the name of a
    # scripts\lang\<code>.json ('ja', 'de', 'zh-Hans', ...), or 'en' for the built-in English.
    # First hit wins: the FH6_LANG environment variable (quickest way to test a language), the
    # config's Language, then Windows' display language. A language we have no file for is 'en'.
    # Pass -Config if you already loaded one; otherwise only the Language key is read from
    # -ConfigPath (default: the repo's config), so nothing goes hunting for the game.
    param($Config, [string]$ConfigPath)
    $want = "$env:FH6_LANG".Trim()
    if (-not $want) {
        if (-not $Config) {
            if (-not $ConfigPath) { $ConfigPath = Join-Path (Split-Path $PSScriptRoot -Parent) 'fh6.config.psd1' }
            if (Test-Path -LiteralPath $ConfigPath) { try { $Config = Import-FH6DataFile -Path $ConfigPath } catch { } }
        }
        if ($Config) { $want = "$($Config.Language)".Trim() }
    }
    if (-not $want -or $want -eq 'auto') { $want = (Get-UICulture).Name }
    # Chinese is the one split by script: zh-CN / zh-SG / zh-Hans are Simplified, zh-TW / zh-HK /
    # zh-MO / zh-Hant Traditional. We only ship Simplified, and English beats the wrong script.
    # Everything else goes by its first part: pt-BR -> pt, de-AT -> de.
    $code = if ($want -match '^zh([-_]|$)') {
        if ($want -match '^zh[-_](TW|HK|MO|Hant|CHT)') { 'zh-Hant' } else { 'zh-Hans' }
    } else { ($want -split '[-_]')[0] }
    if ($code -notmatch '^[A-Za-z]{2,3}(-[A-Za-z]{4})?$' -or $code -eq 'en') { return 'en' }
    # matched against the real file names, so 'JA' comes back as 'ja'
    $file = Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'lang') -Filter *.json -File -ErrorAction SilentlyContinue |
        Where-Object { $_.BaseName -eq $code } | Select-Object -First 1
    if ($file) { $file.BaseName } else { 'en' }
}

function Read-FH6LangFile {
    # scripts\lang\<code>.json parsed, or $null (English, no such file, or it won't parse).
    # Top level: menu strings by key, plus "mods" (mod folder -> one-line summary), "tip_label"
    # and "tips" for the loading screens. Callers fall back to English key by key.
    param([string]$Language)
    if (-not $Language -or $Language -eq 'en') { return $null }
    $f = Join-Path (Join-Path $PSScriptRoot 'lang') "$Language.json"
    if (-not (Test-Path -LiteralPath $f)) { return $null }
    # -Encoding UTF8 matters: Windows PowerShell 5.1 reads a BOM-less file as ANSI and mangles it
    try { Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json } catch { $null }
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
    # Same output as (Get-FileHash -Algorithm SHA256).Hash, upper-case hex. Why not just call
    # Get-FileHash: in Windows PowerShell 5.1 it's a script that uses "ForEach-Object ProviderPath",
    # and under "powershell -File Deploy-Mod.ps1 ... -WhatIf" that step counts as a what-if, gets
    # skipped, and every hash comes back empty. -WhatIf strikes again.
    param([string]$Path)
    $full = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Path)
    $sha = [Security.Cryptography.SHA256]::Create()
    $fs = [IO.File]::OpenRead($full)
    try { [BitConverter]::ToString($sha.ComputeHash($fs)).Replace('-', '') }
    finally { $fs.Dispose(); $sha.Dispose() }
}

function Get-FileSha256Cached {
    # Get-FileSha256 with a memory: the menu's health check hashes every installed file on
    # every redraw, and with GBs of loading videos that took a minute and a half. A file
    # whose size, write time and creation time haven't moved since the last hash keeps its
    # old hash (cache in <BackupRoot>\hashcache.json). Deploy-Mod and Test-ModSetup still
    # hash for real; this is only for the menu's quick status.
    param([string]$Path, $Config)
    if (-not $script:HashCache) {
        $script:HashCache = @{}
        $script:HashCachePath = Join-Path $Config.BackupRoot 'hashcache.json'
        if (Test-Path -LiteralPath $script:HashCachePath) {
            try { foreach ($p in (Get-Content -LiteralPath $script:HashCachePath -Raw | ConvertFrom-Json).PSObject.Properties) { $script:HashCache[$p.Name] = $p.Value } } catch { }
        }
    }
    $fi = Get-Item -LiteralPath $Path -Force
    $stamp = '{0}|{1}|{2}' -f $fi.Length, $fi.LastWriteTimeUtc.Ticks, $fi.CreationTimeUtc.Ticks
    $key = $fi.FullName.ToLowerInvariant()
    $hit = $script:HashCache[$key]
    if ($hit -and $hit.Stamp -eq $stamp) { return [string]$hit.Hash }
    $h = Get-FileSha256 $fi.FullName
    $script:HashCache[$key] = [pscustomobject]@{ Stamp = $stamp; Hash = $h }
    $script:HashCacheDirty = $true
    $h
}

function Save-HashCache {
    if (-not $script:HashCacheDirty -or -not $script:HashCachePath) { return }
    try {
        $o = [ordered]@{}; foreach ($k in $script:HashCache.Keys) { $o[$k] = $script:HashCache[$k] }
        [IO.File]::WriteAllText($script:HashCachePath, ([pscustomobject]$o | ConvertTo-Json -Depth 3 -Compress), (New-Object Text.UTF8Encoding $false))
        $script:HashCacheDirty = $false
    } catch { }
}

function Get-InstallRecordDir {
    param($Config)
    $dir = Join-Path $Config.BackupRoot 'installed'
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force $dir | Out-Null }
    $dir
}

function Get-ModHealth {
    # Holds an install record up against the game folder and the mod's own folder.
    #   missing / changed        the game file is gone or isn't what we deployed any more;
    #                            nearly always a game repair or update
    #   updated / new / removed  the mod folder changed, gained or lost a file since install,
    #                            i.e. a newer build of the mod is waiting
    param($Config, $Record, [switch]$NoCache)   # -NoCache: hash everything for real (Test-ModSetup)
    $src = $Record.Source
    $haveSrc = $src -and (Test-Path -LiteralPath $src)
    # what the mod folder would deploy right now, keyed by lower-case relative path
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
        } elseif ($(if ($NoCache) { Get-FileSha256 $target } else { Get-FileSha256Cached $target $Config }) -ne $f.DeployedSHA256) {
            [pscustomobject]@{ RelPath = $f.RelPath; Issue = 'changed' }
        } elseif ($haveSrc) {
            if (-not $current.ContainsKey($key)) {
                [pscustomobject]@{ RelPath = $f.RelPath; Issue = 'removed' }
            } elseif ($(if ($NoCache) { Get-FileSha256 $current[$key].FullName } else { Get-FileSha256Cached $current[$key].FullName $Config }) -ne $f.DeployedSHA256) {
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
    Save-HashCache
    [pscustomobject]@{
        Ok            = ($problems.Count -eq 0)
        Problems      = $problems
        UpdateOnly    = ($problems.Count -gt 0 -and -not ($problems | Where-Object { $_.Issue -in 'missing', 'changed' }))
    }
}

function Get-ModFiles {
    # What a mod actually deploys: everything in its folder except README.md, mod.json, .gitkeep
    # and anything hidden (a hidden file, or any file under a hidden folder). Some third-party
    # archives carry hidden provenance files, and those have no business in Content.
    # -HiddenOnly lists the skipped hidden files instead.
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
    # A python that actually runs, or $null. A PC without Python still has the Windows "app
    # execution alias" ...\WindowsApps\python.exe on PATH, which does nothing but print "Python
    # was not found" and fail. So every candidate gets one test run, and the answer is cached.
    if ($null -ne $script:FH6PythonPath) { if ($script:FH6PythonPath) { return $script:FH6PythonPath } else { return $null } }
    $ErrorActionPreference = 'Continue'   # 5.1 turns a native command's stderr into errors, and under 'Stop' those throw
    $script:FH6PythonPath = ''
    foreach ($c in @(Get-Command python -CommandType Application -All -ErrorAction SilentlyContinue)) {
        try { & $c.Source -I -c 'import sys' *> $null } catch { continue }
        if ($LASTEXITCODE -eq 0) { $script:FH6PythonPath = $c.Source; break }
    }
    if ($script:FH6PythonPath) { $script:FH6PythonPath } else { $null }
}

function Invoke-VerifyZip {
    # tools\verify_zip.py on one zip, with the game's own copy as the baseline when we have one.
    # Ran = $false means no working python and nothing was checked; Ok is $true then, which proves nothing.
    param([string]$ZipPath, [string]$Baseline)
    $python = Get-PythonPath
    if (-not $python) { return [pscustomobject]@{ Ran = $false; Ok = $true; Lines = @() } }
    $zargs = @()
    if ($Baseline) { $zargs += '--baseline', $Baseline }
    $zargs += $ZipPath
    $verify = Join-Path (Split-Path $PSScriptRoot -Parent) 'tools\verify_zip.py'
    $ErrorActionPreference = 'Continue'   # same 5.1 stderr trap as in Get-PythonPath
    $lines = @(& $python -I $verify @zargs 2>&1 | ForEach-Object { "$_" })
    [pscustomobject]@{ Ran = $true; Ok = ($LASTEXITCODE -eq 0); Lines = $lines }
}

function Test-OwnZipLoader {
    # mod.json { "ownZipLoader": true }: the mod brings its own loader, which mounts its zips from a
    # manifest of exact byte offsets (Revolusound: wevtapi.dll + zipmanifest.user.xml). The game's
    # reader never sees them, so the layout check means nothing here, and repacking one would move
    # the offsets out from under the manifest. Hands off.
    param([string]$ModPath)
    $meta = Join-Path $ModPath 'mod.json'
    if (-not $ModPath -or -not (Test-Path -LiteralPath $meta)) { return $false }
    try { [bool](Get-Content -LiteralPath $meta -Raw | ConvertFrom-Json).ownZipLoader } catch { $false }
}

function Assert-ModDeployable {
    # The checks Deploy-Mod runs before touching anything (the overlap check lives in Deploy-Mod
    # itself): there's something to deploy, no Xbox package files, and every game zip has the
    # game's layout. -Force only waives the zip check. Mod-Menu runs this too, before a variant
    # switch removes the old version, so a refused install can't leave you with neither.
    param($Config, [string]$ModPath, [switch]$Force)
    $modFiles = @(Get-ModFiles $ModPath)
    if ($modFiles.Count -eq 0) { throw "No files to deploy in $ModPath" }
    # The Xbox package's own files, root splash images included. They belong to the package, not
    # to us; Revolusound's "copy the whole Content folder" advice would have overwritten the splashes.
    # A mod that says "packageSplash": true in mod.json may replace exactly the two launch splash
    # images (same size and format as the originals); everything else stays off limits.
    $splashOk = $false
    $meta = Join-Path $ModPath 'mod.json'
    if (Test-Path -LiteralPath $meta) { try { $splashOk = [bool](Get-Content -LiteralPath $meta -Raw | ConvertFrom-Json).packageSplash } catch {} }
    $blocked = @($modFiles | ForEach-Object { Get-RelativePath $ModPath $_.FullName } |
        Where-Object { -not ($splashOk -and $_ -match '^(SplashScreen\.png|AppWindowSplash\.bmp)$') } |
        Where-Object { $_ -match '^(appxmanifest\.xml|MicrosoftGame\.Config|hash\.manifest|layout_.*\.xml|SplashScreen.*\.png|AppWindowSplash.*\.bmp|StoreLogo.*\.png|Square.*Logo.*\.png)$' })
    if ($blocked) { throw "Mod contains Xbox package files that must not be replaced: $($blocked -join ', ')" }
    # Game zips need the game's layout (data on 4096-byte boundaries, 0x1123 extra fields). A zip
    # from an ordinary zip tool crashes the game as soon as it loads the menus.
    if (Test-OwnZipLoader $ModPath) { return }   # its own loader reads them (see Test-OwnZipLoader)
    $zips = @($modFiles | Where-Object { $_.Extension -eq '.zip' })
    if ($zips.Count -eq 0) { return }
    $badZips = foreach ($z in $zips) {
        $rel = Get-RelativePath $ModPath $z.FullName
        # Baseline is the game's own copy, since its layout is what this zip has to match: the vanilla
        # backup if we already replaced the file, otherwise the live one (media\X for mediapc\X).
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

function Get-PackageFiles {
    # Every file the game itself ships, from the Xbox package's own list (Content\layout_*.xml).
    # Anything else in the game folder isn't the game's: an old hand install, a log, a mod leftover.
    # That's how FastStartup's version.dll once got "backed up" as an original and came straight
    # back on every uninstall. $null when there's no layout we can read (a Steam install, the dummy
    # test folders): then every file that's already there counts as the game's.
    param($Config)
    if ($script:PackageFilesFor -ne $Config.GamePath) {
        $script:PackageFilesFor = $Config.GamePath
        $script:PackageFiles = $null
        $layouts = @(Get-ChildItem -LiteralPath $Config.GamePath -Filter 'layout_*.xml' -File -ErrorAction SilentlyContinue)
        if ($layouts) {
            $set = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
            foreach ($l in $layouts) {
                foreach ($m in [regex]::Matches([IO.File]::ReadAllText($l.FullName), '<FileGroup\s+DestinationPath="([^"]*)"[^>]*?\sInclude="([^"]*)"')) {
                    $dir = $m.Groups[1].Value.Trim('\')
                    [void]$set.Add($(if ($dir) { "$dir\$($m.Groups[2].Value)" } else { $m.Groups[2].Value }))
                }
            }
            if ($set.Count -ge 100) { $script:PackageFiles = $set }   # fewer means it's not a layout we understand
        }
    }
    # the comma keeps PowerShell from unrolling the set into an array on the way out
    if ($null -eq $script:PackageFiles) { return $null }
    return ,$script:PackageFiles
}

function Test-GameFile {
    # True when the game ships this file (or when we can't tell, see Get-PackageFiles).
    param($Config, [string]$RelPath)
    $set = Get-PackageFiles $Config
    if ($null -eq $set) { return $true }
    $set.Contains($RelPath)
}

function Get-LogicalPath {
    # media\X and mediapc\X are one file as far as the game cares, and mediapc wins.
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
