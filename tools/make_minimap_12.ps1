<#
.SYNOPSIS
  Minimap build 12, from build 11: the minimap's map background uses the pause map's tile
  level 3 (8x8 tiles, streamed on demand, twice the resolution) instead of level 2 (4x4),
  so the zoomed-in minimap stops looking pixelated. In MapProfiles\MapProfileBrioHud.xml:
    <Texture resource_key="background_textures_2"/>  -> background_textures_3_load_on_demand
    <Tiles resource_key="background_tiles_2"/>       -> background_tiles_3
  Both already exist in MapIncludes\MapIncludeSharedResources.xml for MapProfileBrioPause.xml,
  so nothing new has to be defined. Level 3 is the most detailed the game ships; anything
  sharper means generating a level 4 ourselves.
  The edited profile is the same for all four variants: built once, dropped into each zip.
  powershell -File tools\make_minimap_12.ps1
#>
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot\xml_edit.ps1"
Add-Type -AssemblyName System.IO.Compression.FileSystem
$B = Join-Path $root 'builds\minimap'
$W = Join-Path $root 'work\minimap-edit\b12'
New-Item -ItemType Directory -Force $W | Out-Null
$entry = 'MapProfiles/MapProfileBrioHud.xml'

$src = Join-Path $W 'MapProfileBrioHud_11.xml'
$z = [IO.Compression.ZipFile]::OpenRead((Join-Path $B 'UI_11_speedzoom.zip'))
try { $in = $z.GetEntry($entry).Open(); $fs = [IO.File]::Create($src); try { $in.CopyTo($fs) } finally { $fs.Close(); $in.Close() } } finally { $z.Dispose() }
$t = Read-GameText $src
$t = Edit-Exact $t '<Texture resource_key="background_textures_2"/>' '<Texture resource_key="background_textures_3_load_on_demand"/> <!-- VCCC 12: pause-map tile level (8x8) for a sharper zoomed-in minimap; stock HUD uses level 2 (4x4) -->'
$t = Edit-Exact $t '<Tiles resource_key="background_tiles_2"/>' '<Tiles resource_key="background_tiles_3"/>'
$dst = Join-Path $W 'MapProfileBrioHud_12.xml'
Save-GameText $src $dst $t

foreach ($j in @(
    @('UI_11_speedzoom.zip', 'UI_12_sharp.zip'),
    @('UI_11n_speedzoom_northup.zip', 'UI_12n_sharp_northup.zip'),
    @('UI_11s_speedzoom_h410.zip', 'UI_12s_sharp_h410.zip'),
    @('UI_11ns_speedzoom_northup_h410.zip', 'UI_12ns_sharp_northup_h410.zip'))) {
    & python -I (Join-Path $PSScriptRoot 'fzip_repack.py') (Join-Path $B $j[0]) (Join-Path $B $j[1]) "$entry=$dst" | Select-Object -Last 1
    if ($LASTEXITCODE -ne 0) { throw "repack failed: $($j[1])" }
}
