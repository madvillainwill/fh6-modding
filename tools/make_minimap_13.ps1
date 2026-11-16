<#
.SYNOPSIS
  Minimap build 13, from build 12 (UI_12_sharp / UI_12n_sharp_northup):
    map 612x512 -> 551x614 (another 10% narrower, 20% taller)
    your arrow 16.5 -> 13.2 (-20%)
    other players 7.33 -> 5.5 (-25%), their border dot 10.5 -> 6.5 (thin)
    friends/convoy stay 16.5, border dot 21.5 -> 18 (thin)
  The border is just a bigger black dot under each player dot (build 10), so its
  thickness is the size difference between the two.
  "s" fallback: the same, but the height stays 512 (UI_13s / UI_13ns), in case 614 is
  a step too far.
  powershell -File tools\make_minimap_13.ps1
#>
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot\xml_edit.ps1"
Add-Type -AssemblyName System.IO.Compression.FileSystem
$B = Join-Path $root 'builds\minimap'
$W = Join-Path $root 'work\minimap-edit\b13'
New-Item -ItemType Directory -Force $W | Out-Null
$annaEntry = 'Controls/HUDAnnaControl.xaml'
$vehEntry = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
function Get-Entry([string]$zip, [string]$entry, [string]$to) {
    $z = [IO.Compression.ZipFile]::OpenRead($zip)
    try { $in = $z.GetEntry($entry).Open(); $fs = [IO.File]::Create($to); try { $in.CopyTo($fs) } finally { $fs.Close(); $in.Close() } } finally { $z.Dispose() }
}

# map size per base; $t (width only) becomes the "s" fallback
foreach ($v in @(@('UI_12_sharp.zip', ''), @('UI_12n_sharp_northup.zip', 'n'))) {
    $src = Join-Path $W "anna_$($v[1])base.xaml"
    Get-Entry (Join-Path $B $v[0]) $annaEntry $src
    $t = Read-GameText $src
    $t = Edit-Regex $t '<System:Double x:Key="A_Double_Map_Width">612</System:Double>[^\r\n]*' '<System:Double x:Key="A_Double_Map_Width">551</System:Double> <!-- VCCC 13: -10% (612 -> 551); stock 300 -->'
    $tall = Edit-Regex $t '<System:Double x:Key="A_Double_Map_Height">512</System:Double>[^\r\n]*' '<System:Double x:Key="A_Double_Map_Height">614</System:Double> <!-- VCCC 13: +20% (512 -> 614); 512 ran fine -->'
    Save-GameText $src (Join-Path $W "HUDAnnaControl_13$($v[1]).xaml") $tall
    Save-GameText $src (Join-Path $W "HUDAnnaControl_13$($v[1])s.xaml") $t
}

# icons: one edited copy for all four zips. Each size value occurs exactly once in the
# file, so Edit-Exact can find the bare <Value> lines by number alone.
$vsrc = Join-Path $W 'veh_base.xml'
Get-Entry (Join-Path $B 'UI_12_sharp.zip') $vehEntry $vsrc
$t = Read-GameText $vsrc
$t = Edit-Exact $t '<TransformScale order="100" value="16.5" /> <!-- VCCC 10: arrow 50% smaller (08/09: 33) -->' '<TransformScale order="100" value="13.2" /> <!-- VCCC 13: arrow -20% (10-12: 16.5; 08/09: 33) -->'
$t = Edit-Exact $t '<Value value="7.33">' '<Value value="5.5"> <!-- VCCC 13: other players -25% (was 7.33) -->'
$t = Edit-Exact $t '<Value value="21.5">' '<Value value="18"> <!-- VCCC 13: thin border (10-12: 21.5) -->'
$t = Edit-Exact $t '<Value value="10.5">' '<Value value="6.5"> <!-- VCCC 13: thin border for the smaller dot (10-12: 10.5) -->'
Save-GameText $vsrc (Join-Path $W 'MapIncludeHudVehicles_13.xml') $t
$veh = Join-Path $W 'MapIncludeHudVehicles_13.xml'

foreach ($j in @(
    @('UI_12_sharp.zip', 'UI_13_tall.zip', 'HUDAnnaControl_13.xaml'),
    @('UI_12_sharp.zip', 'UI_13s_h512.zip', 'HUDAnnaControl_13s.xaml'),
    @('UI_12n_sharp_northup.zip', 'UI_13n_tall_northup.zip', 'HUDAnnaControl_13n.xaml'),
    @('UI_12n_sharp_northup.zip', 'UI_13ns_northup_h512.zip', 'HUDAnnaControl_13ns.xaml'))) {
    & python -I (Join-Path $PSScriptRoot 'fzip_repack.py') (Join-Path $B $j[0]) (Join-Path $B $j[1]) "$annaEntry=$(Join-Path $W $j[2])" "$vehEntry=$veh" | Select-Object -Last 1
    if ($LASTEXITCODE -ne 0) { throw "repack failed: $($j[1])" }
}
