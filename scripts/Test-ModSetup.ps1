<#
.SYNOPSIS
  Read-only health check of the whole setup. Writes nothing, so it's safe with the game running.
  Run it whenever something looks off.
    1. Each installed mod's files are in the game folder exactly as deployed (pending mod updates get a note).
    2. No game file is claimed by two install records.
    3. Every replaced original has its backup in backups\vanilla.
    4. Loose .xaml/.xml in the game's mediapc parses, or at least fails no worse than the game's own copy.
    5. Every .zip in mediapc has the game's layout (4096-byte alignment, 0x1123 field, CRCs) and its XAML parses (tools\verify_zip.py).
    6. Every .bk2 in mediapc has a Bink 2 header (frames, size).
    7. Files in mediapc that no install record owns.
    8. The XAML and zip checks again on every mod folder, so a staged update or an option you haven't
       installed gets caught before it goes in, not after the game falls over.
  Ends with PASS or FAIL.
#>
[CmdletBinding()]
param([string]$ConfigPath)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\FH6.Common.ps1"
$cfg = Get-FH6Config $ConfigPath
$root = Split-Path $PSScriptRoot -Parent
$game = $cfg.GamePath
$mp = Join-Path $game 'mediapc'
$fails = New-Object System.Collections.Generic.List[string]
$warns = New-Object System.Collections.Generic.List[string]
function Fail($m) { $fails.Add($m); Write-Host "  FAIL $m" -ForegroundColor Red }
function Warn($m) { $warns.Add($m); Write-Host "  note $m" -ForegroundColor Yellow }
function Head($m) { Write-Host ''; Write-Host "== $m" -ForegroundColor Cyan }

Add-Type -AssemblyName System.IO.Compression.FileSystem
$stockUi = $null
function Get-StockText($path) {
    # the game's own copy of a loose ...\mediapc\UI\<rest> file: entry <rest> in media\UI.zip
    if ($path -notmatch '\\mediapc\\UI\\(.+)$') { return $null }
    $rest = $Matches[1] -replace '\\', '/'
    if (-not $script:stockUi) { $script:stockUi = [IO.Compression.ZipFile]::OpenRead((Join-Path $game 'media\UI.zip')) }
    $e = $script:stockUi.Entries | Where-Object { $_.FullName -ieq $rest } | Select-Object -First 1
    if (-not $e) { return $null }
    $r = New-Object IO.StreamReader($e.Open()); try { $r.ReadToEnd() } finally { $r.Close() }
}
$script:lenient = 0
function Test-XmlFile($path) {
    # Plenty of the game's own XAML isn't strict XML (its parser shrugs off duplicate attributes
    # and the like), so a parse error only counts when the stock copy of the same file parses.
    try { [xml]([IO.File]::ReadAllText($path)) | Out-Null; return $true } catch { $err = $_.Exception.Message }
    $stock = Get-StockText $path
    $stockOk = $false
    if ($stock) { try { [xml]$stock | Out-Null; $stockOk = $true } catch { } }
    if ($stockOk) { Fail "XML does not parse but the game's copy does: $path ($err)"; return $false }
    $script:lenient++; return $true
}
function Get-StockZip($zipPath) {
    # ...\mediapc\<rest>.zip  ->  <game>\media\<rest>.zip
    if ($zipPath -match '\\mediapc\\(.+\.zip)$') { $s = Join-Path $game ('media\' + $Matches[1]); if (Test-Path -LiteralPath $s) { return $s } }
    $null
}
function Get-BinkInfo($path) {
    # Bink 2 header: "KB2", frames at +8, width/height at +20/+24, fps as num/den at +28/+32, audio tracks at +40
    $fs = [IO.File]::OpenRead($path)
    try { $b = New-Object byte[] 44; [void]$fs.Read($b, 0, 44) } finally { $fs.Close() }
    [pscustomobject]@{
        Sig = [Text.Encoding]::ASCII.GetString($b, 0, 3); Frames = [BitConverter]::ToUInt32($b, 8)
        W = [BitConverter]::ToUInt32($b, 20); H = [BitConverter]::ToUInt32($b, 24)
        Fps = [BitConverter]::ToUInt32($b, 28) / [math]::Max(1, [BitConverter]::ToUInt32($b, 32))
        Audio = [BitConverter]::ToUInt32($b, 40)
    }
}
function Test-Zips($zips) {
    if (-not $zips) { return }
    foreach ($z in $zips) {
        $r = Invoke-VerifyZip $z.FullName (Get-StockZip $z.FullName)
        if (-not $r.Ran) { Warn 'python not found, zip layout not checked'; return }
        foreach ($l in $r.Lines) { if ($l -match '^FAIL|^     ') { Fail $l } else { Write-Host "  $l" } }
        if (-not $r.Ok -and -not ($r.Lines -match '^FAIL')) { Fail "verify_zip.py could not check $($z.FullName)" }
    }
}

Write-Host "Game folder: $game"
if (Get-Process -Name $cfg.GameProcess -ErrorAction SilentlyContinue) { Write-Host '(game is running: fine, this only reads)' -ForegroundColor DarkGray }

Head '1. Installed mods match what was deployed'
$records = @(Get-InstallRecords $cfg)
foreach ($r in $records) {
    $h = Get-ModHealth $cfg $r -NoCache
    if ($h.Ok) { Write-Host ("  OK   {0} ({1} files)" -f $r.ModName, @($r.Files).Count) }
    elseif ($h.UpdateOnly) { Warn ("{0}: update staged, not installed yet ({1} file(s): {2})" -f $r.ModName, @($h.Problems).Count, (($h.Problems | Select-Object -First 3 | ForEach-Object { "$($_.Issue) $($_.RelPath)" }) -join '; ')) }
    else { foreach ($p in $h.Problems | Where-Object Issue -in 'missing', 'changed') { Fail "$($r.ModName): $($p.Issue) $($p.RelPath)" } }
    if (-not (Test-Path -LiteralPath $r.Source)) { Warn "$($r.ModName): its mod folder $($r.Source) is gone" }
}

Head '2. No file claimed by two mods'
$owner = @{}
foreach ($r in $records) { foreach ($f in $r.Files) {
    $k = $f.RelPath.ToLower()
    if ($owner.ContainsKey($k)) { Fail "$($f.RelPath) is in both $($owner[$k]) and $($r.ModName)" } else { $owner[$k] = $r.ModName }
} }
Write-Host "  $($owner.Count) game files owned by $($records.Count) mods"

Head '3. Backups of replaced originals'
$vanilla = Join-Path $cfg.BackupRoot 'vanilla'
$replaced = @($records | ForEach-Object { $m = $_.ModName; $_.Files | Where-Object Action -eq 'Replaced' | ForEach-Object { [pscustomobject]@{ Mod = $m; RelPath = $_.RelPath } } })
foreach ($x in $replaced) { if (-not (Test-Path -LiteralPath (Join-Path $vanilla $x.RelPath))) { Fail "$($x.Mod): no backup for $($x.RelPath)" } }
Write-Host "  $($replaced.Count) replaced file(s) checked"

Head '4. Loose XAML/XML in the game''s mediapc'
# not -Include: Windows PowerShell 5.1 ignores it with -LiteralPath and hands back every file (GBs of zips and videos)
$xmls = @(Get-ChildItem -LiteralPath $mp -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -in '.xaml', '.xml' })
$okX = @($xmls | Where-Object { Test-XmlFile $_.FullName }).Count
Write-Host "  $okX of $($xmls.Count) parse"

Head '5. Game zips in mediapc'
$loaderMods = @($records | Where-Object { Test-OwnZipLoader $_.Source } | ForEach-Object ModName)
$mpZips = @(Get-ChildItem -LiteralPath $mp -Recurse -File -Filter *.zip -ErrorAction SilentlyContinue)
$ownLoaded = @($mpZips | Where-Object { $owner[(Get-RelativePath $game $_.FullName).ToLower()] -in $loaderMods })
if ($ownLoaded) { Write-Host ("  {0} zip(s) mounted by a mod's own loader ({1}): layout not checked, must stay unmodified" -f $ownLoaded.Count, ($loaderMods -join ', ')) }
Test-Zips @($mpZips | Where-Object { $_.FullName -notin $ownLoaded.FullName })

Head '6. Bink videos in mediapc'
foreach ($v in Get-ChildItem -LiteralPath $mp -Recurse -File -Filter *.bk2 -ErrorAction SilentlyContinue) {
    $i = Get-BinkInfo $v.FullName
    $rel = Get-RelativePath $game $v.FullName
    if ($i.Sig -ne 'KB2') { Fail "$rel is not Bink 2 ($($i.Sig))" }
    else { Write-Host ("  OK   {0}: {1}x{2}, {3} frames, {4:N2} fps, {5} audio track(s)" -f $rel, $i.W, $i.H, $i.Frames, $i.Fps, $i.Audio) }
}

Head '7. Files in mediapc no mod owns'
$stray = @(Get-ChildItem -LiteralPath $mp -Recurse -File -ErrorAction SilentlyContinue | Where-Object { -not $owner.ContainsKey((Get-RelativePath $game $_.FullName).ToLower()) })
if ($stray) {
    $stray | Group-Object { Split-Path (Get-RelativePath $game $_.FullName) -Parent } | ForEach-Object { Warn ("{0}: {1} file(s) not from any install record" -f $_.Name, $_.Count) }
} else { Write-Host '  none' }
# Two strays I never made: media\mediapc (a copy of mediapc one folder too deep) and mediapc.rar
# (an older, bigger mediapc backup). Flagged, never deleted, until whoever made them owns up.
foreach ($odd in 'media\mediapc', 'mediapc.rar') { if (Test-Path -LiteralPath (Join-Path $game $odd)) { Warn "$odd exists (not from Deploy-Mod; see the vibecheck notes)" } }

Head '7b. Files outside mediapc the game doesn''t ship and no mod owns'
# The Xbox package lists every file it ships (layout_*.xml). Anything else outside mediapc is an
# old hand install, a mod leftover or a log: that's where FastStartup's version.dll hid.
$pkg = Get-PackageFiles $cfg
if ($null -eq $pkg) { Write-Host '  skipped (no package file list to compare with)' }
else {
    $runtimeLogs = @{ 'fastboot.log' = 'FastStartup'; 'fh6_ziploader.log' = 'Revolusound' }
    $outside = @(Get-ChildItem -LiteralPath $game -Recurse -File -ErrorAction SilentlyContinue | ForEach-Object { Get-RelativePath $game $_.FullName } |
        Where-Object { $_ -notmatch '^(mediapc|media\\mediapc)\\' -and $_ -ne 'mediapc.rar' -and -not $pkg.Contains($_) -and -not $owner.ContainsKey($_.ToLower()) })
    $logs = @($outside | Where-Object { $runtimeLogs.ContainsKey($_.ToLower()) })
    foreach ($l in $logs) { Write-Host "  log  $l (written at runtime by $($runtimeLogs[$l.ToLower()]))" }
    $rest = @($outside | Where-Object { -not $runtimeLogs.ContainsKey($_.ToLower()) })
    if ($rest) { $rest | Group-Object { $d = Split-Path $_ -Parent; if ($d) { $d } else { '(game root)' } } | ForEach-Object { Warn ("{0}: {1} file(s) not shipped by the game and not from any install record (e.g. {2})" -f $_.Name, $_.Count, (Split-Path $_.Group[0] -Leaf)) } }
    elseif (-not $logs) { Write-Host '  none' }
}

Head '8. Mod folders (installed or not)'
foreach ($m in Get-ChildItem (Join-Path $root 'mods') -Directory) {
    $mx = @(Get-ChildItem -LiteralPath $m.FullName -Recurse -File | Where-Object { $_.Extension -in '.xaml', '.xml' })
    $okM = @($mx | Where-Object { Test-XmlFile $_.FullName }).Count
    if ($mx) { Write-Host ("  {0}: {1} of {2} XAML/XML parse" -f $m.Name, $okM, $mx.Count) }
    if (Test-OwnZipLoader $m.FullName) { Write-Host ("  {0}: zips mounted by its own loader, not layout-checked" -f $m.Name) } else { Test-Zips @(Get-ChildItem -LiteralPath $m.FullName -Recurse -File -Filter *.zip) }
}

if ($script:stockUi) { $script:stockUi.Dispose() }
Write-Host ''
Write-Host "($script:lenient loose XAML file(s) aren't strict XML, same as the game's own copies)" -ForegroundColor DarkGray
if ($fails.Count) { Write-Host "FAIL: $($fails.Count) problem(s), $($warns.Count) note(s)" -ForegroundColor Red; exit 1 }
Write-Host "PASS ($($warns.Count) note(s))" -ForegroundColor Green
