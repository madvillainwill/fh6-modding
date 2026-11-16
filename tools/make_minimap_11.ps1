<#
.SYNOPSIS
  Minimap build 11, from build 10 (UI_10_tall / UI_10n_tall_northup / UI_10s_h410 /
  UI_10ns_northup_h410). Speed zoom: close under 60 mph, 25% further out above it.
    A_Double_MiniMap_MinSpeed      2.0   -> 24.6  (~55 mph, assuming the unit is m/s)
    A_Double_MiniMap_MaxSpeed      50.0  -> 26.8  (~60 mph)
    A_Double_MiniMap_MaxDistance   262.5 -> 328   (+25% at speed)
    A_Double_MiniMap_MaxiumProjectionSize 300 -> 375 (+25%; the game's own speed zoom-out
      limit, and the value that actually moves the view. The typo is the game's.)
  Squeezing MinSpeed..MaxSpeed into 55-60 mph turns the zoom blend into something close
  to a switch. MinDistance stays 262.5, the close view below 55 mph.
  powershell -File tools\make_minimap_11.ps1
#>
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot\xml_edit.ps1"
Add-Type -AssemblyName System.IO.Compression.FileSystem
$B = Join-Path $root 'builds\minimap'
$W = Join-Path $root 'work\minimap-edit\b11'
New-Item -ItemType Directory -Force $W | Out-Null
$annaEntry = 'Controls/HUDAnnaControl.xaml'

$jobs = @(
    @('UI_10_tall.zip', 'UI_11_speedzoom.zip'),
    @('UI_10n_tall_northup.zip', 'UI_11n_speedzoom_northup.zip'),
    @('UI_10s_h410.zip', 'UI_11s_speedzoom_h410.zip'),
    @('UI_10ns_northup_h410.zip', 'UI_11ns_speedzoom_northup_h410.zip')
)
foreach ($j in $jobs) {
    $src = Join-Path $W ($j[0] -replace '\.zip$', '_anna.xaml')
    $z = [IO.Compression.ZipFile]::OpenRead((Join-Path $B $j[0]))
    try { $in = $z.GetEntry($annaEntry).Open(); $fs = [IO.File]::Create($src); try { $in.CopyTo($fs) } finally { $fs.Close(); $in.Close() } } finally { $z.Dispose() }
    $t = Read-GameText $src
    # the [^\r\n]* on the last two also eats the older VCCC comment on those lines, so notes don't pile up
    $t = Edit-Regex $t '<System:Double x:Key="A_Double_MiniMap_MinSpeed">2\.0</System:Double>' '<System:Double x:Key="A_Double_MiniMap_MinSpeed">24.6</System:Double> <!-- VCCC 11: ~55 mph (m/s assumed); stock 2 -->'
    $t = Edit-Regex $t '<System:Double x:Key="A_Double_MiniMap_MaxSpeed">50\.0</System:Double>' '<System:Double x:Key="A_Double_MiniMap_MaxSpeed">26.8</System:Double> <!-- VCCC 11: ~60 mph; narrow blend = close to a switch; stock 50 -->'
    $t = Edit-Regex $t '<System:Double x:Key="A_Double_MiniMap_MaxDistance">262\.5</System:Double>[^\r\n]*' '<System:Double x:Key="A_Double_MiniMap_MaxDistance">328</System:Double> <!-- VCCC 11: +25% above 60 mph (10: 262.5) -->'
    $t = Edit-Regex $t '<System:Double x:Key="A_Double_MiniMap_MaxiumProjectionSize">300</System:Double>[^\r\n]*' '<System:Double x:Key="A_Double_MiniMap_MaxiumProjectionSize">375</System:Double> <!-- VCCC 11: +25% zoom-out limit at speed (10: 300) -->'
    $dst = Join-Path $W ($j[1] -replace '\.zip$', '_anna.xaml')
    Save-GameText $src $dst $t
    & python -I (Join-Path $PSScriptRoot 'fzip_repack.py') (Join-Path $B $j[0]) (Join-Path $B $j[1]) "$annaEntry=$dst" | Select-Object -Last 1
    if ($LASTEXITCODE -ne 0) { throw "repack failed: $($j[1])" }
}
