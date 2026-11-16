<#
.SYNOPSIS
  Minimap build 10, cut from build 09 (builds\minimap\UI_09_steady.zip and
  UI_09n_steady_northup.zip):
    - map 25% taller and 10% narrower: 680x410 -> 612x512. The "s" fallback (612x410)
      keeps the old height, because heights above 380 crashed the old build. 410 has
      been fine; 512 is new ground.
    - your arrow at half size (TransformScale 33 -> 16.5)
    - other players white, friends/convoy purple, both with a black border. The dots are
      single-colour atlas icons with no outline of their own, so the border is a slightly
      bigger black dot drawn underneath (new symbolizer, sort_order 179). It only shows in
      the normal states where those dot colours apply; eliminator, hide and seek and
      copter mode get a transparent one.
  Working copies go to work\minimap-edit\b10\, the zips to builds\minimap\UI_10*.zip,
  repacked by fzip_repack.py so they keep the game's own layout.
  powershell -File tools\make_minimap_10.ps1
#>
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot\xml_edit.ps1"
Add-Type -AssemblyName System.IO.Compression.FileSystem
$B = Join-Path $root 'builds\minimap'
$W = Join-Path $root 'work\minimap-edit\b10'
New-Item -ItemType Directory -Force $W | Out-Null
$annaEntry = 'Controls/HUDAnnaControl.xaml'
$vehEntry = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'

# Reading the game's zips with .NET is fine. Writing one back with it is what crashes the
# game (no 4096-byte alignment), so every zip goes out through fzip_repack at the end.
function Get-Entry([string]$zip, [string]$entry, [string]$to) {
    $z = [IO.Compression.ZipFile]::OpenRead($zip)
    try { $in = $z.GetEntry($entry).Open(); $fs = [IO.File]::Create($to); try { $in.CopyTo($fs) } finally { $fs.Close(); $in.Close() } } finally { $z.Dispose() }
}

# map size, once per base: rotating 09 and north-up 09n
foreach ($v in @(@('09_steady', ''), @('09n_steady_northup', 'n'))) {
    $src = Join-Path $W "anna_$($v[1])base.xaml"
    Get-Entry (Join-Path $B "UI_$($v[0]).zip") $annaEntry $src
    $t = Read-GameText $src
    $t = Edit-Exact $t '<System:Double x:Key="A_Double_Map_Width">680</System:Double> <!-- Rectangular 400x300 map (was 300x300 square). -->' '<System:Double x:Key="A_Double_Map_Width">612</System:Double> <!-- VCCC 10: -10% (680 -> 612); stock 300 -->'
    $tall = Edit-Exact $t '<System:Double x:Key="A_Double_Map_Height">410</System:Double> <!-- VCCC 08: +20% (342 -> 410); vibecheckUI was 342, stock 300 -->' '<System:Double x:Key="A_Double_Map_Height">512</System:Double> <!-- VCCC 10: +25% (410 -> 512); above the 380 that crashed in the old minimap chat, 410 was fine -->'
    Save-GameText $src (Join-Path $W "HUDAnnaControl_10$($v[1]).xaml") $tall
    Save-GameText $src (Join-Path $W "HUDAnnaControl_10$($v[1])s.xaml") $t   # "s" fallback: narrower only, height stays 410
}

# icons: one edited MapIncludeHudVehicles goes into all four zips
$vsrc = Join-Path $W 'veh_base.xml'
Get-Entry (Join-Path $B 'UI_09_steady.zip') $vehEntry $vsrc
$t = Read-GameText $vsrc
$nl = Get-NewLine $t
$t = Edit-Exact $t '<TransformScale order="100" value="33" />' '<TransformScale order="100" value="16.5" />'
$t = Edit-Exact $t '<!-- VCCC 08: arrow from the 4x4 atlas; 33 = same cell density as the 2x2 dot at 11, x1.5 -->' '<!-- VCCC 10: arrow 50% smaller (08/09: 33) -->'
$t = Edit-Exact $t '<Resource Key="colour_player_remote_plain_other" r="113" g="112" b="110" a="255" />' '<Resource Key="colour_player_remote_plain_other" r="255" g="255" b="255" a="255" /> <!-- VCCC 10: white (was dark silver 113,112,110) -->'
$t = Edit-Exact $t '<Resource Key="colour_player_remote_plain_friend" r="0" g="230" b="70" a="255" /> <!-- VCCC 08: green (was yellow 255,221,0) -->' '<Resource Key="colour_player_remote_plain_friend" r="155" g="60" b="255" a="255" /> <!-- VCCC 10: purple (08/09 green 0,230,70; stock yellow 255,221,0) -->'
$friends = @'
                <AndFilter>
                    <OrFilter>
                        <Filter tag="friend_state" value="friends" />
                        <Filter tag="car_state" value="convoy" />
                        <Filter tag="car_state" value="convoy_race_opponent" />
                    </OrFilter>
                    <NotFilter tag="game_state" value="eliminator" />
                    <NotFilter tag="game_state" value="hide_seek" />
                    <NotFilter tag="game_state" value="copter_mode" />
                </AndFilter>
'@
$others = @'
                <AndFilter>
                    <Filter tag="friend_state" value="not_friends" />
                    <NotFilter tag="car_state" value="convoy" />
                    <NotFilter tag="car_state" value="convoy_race_opponent" />
                    <NotFilter tag="game_state" value="eliminator" />
                    <NotFilter tag="game_state" value="hide_seek" />
                    <NotFilter tag="game_state" value="copter_mode" />
                </AndFilter>
'@
# Border colour and size per player: black, and a few units bigger than the dot it sits
# under (21.5 over the friends' 16.5, 10.5 over everyone else's 7.33). Anyone outside
# those filters gets the transparent default. Here-strings come out with the .ps1's own
# line endings, hence the -replace to match the game file's.
$res = @"
        <!-- VCCC 10: black border = a slightly bigger black dot under each player dot (normal states only) -->
        <Resource Key="vccc_remote_border_black" r="0" g="0" b="0" a="255" />
        <Resource Key="vccc_remote_border_none" r="0" g="0" b="0" a="0" />
        <Resource key="vccc_remote_border_colour">
            <DefaultValue resource_key="vccc_remote_border_none" />
            <Value resource_key="vccc_remote_border_black">
$friends            </Value>
            <Value resource_key="vccc_remote_border_black">
$others            </Value>
        </Resource>
        <Resource key="vccc_remote_border_size">
            <DefaultValue resource_key="all_sunrise_dynamic_size_2x2" />
            <Value value="21.5">
$friends            </Value>
            <Value value="10.5">
$others            </Value>
        </Resource>

"@ -replace "`r?`n", $nl
$t = Edit-Exact $t '        <Resource key="remote_player_plain_dynamic_size">' ($res + '        <Resource key="remote_player_plain_dynamic_size">')
$sym = @'
        <Symbolizer type="icon" sort_order="179" > <!-- VCCC 10: black border under the dot -->
            <TransformScale order="100" resource_key="vccc_remote_border_size"/>
            <TransformViewOrientation />
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="remote_player_plain_atlas_slots" />
            <Texture resource_key="atlas_texture" />
            <AtlasPos resource_key="remote_player_plain_pos"/>
            <ColourPrimary resource_key="vccc_remote_border_colour" />
            <ColourSecondary resource_key="vccc_remote_border_colour" />
            <animation event="hide" animation="fade_out" />
            <animation event="show" animation="fade_in" />
        </Symbolizer>

'@ -replace "`r?`n", $nl
$t = Edit-Exact $t ('    <Group name="vehicle_player_remote_plain">' + $nl) ('    <Group name="vehicle_player_remote_plain">' + $nl + $sym)
Save-GameText $vsrc (Join-Path $W 'MapIncludeHudVehicles_10.xml') $t

# zips: (base, output, which HUDAnnaControl goes in)
$veh = Join-Path $W 'MapIncludeHudVehicles_10.xml'
$jobs = @(
    @('UI_09_steady.zip', 'UI_10_tall.zip', 'HUDAnnaControl_10.xaml'),
    @('UI_09_steady.zip', 'UI_10s_h410.zip', 'HUDAnnaControl_10s.xaml'),
    @('UI_09n_steady_northup.zip', 'UI_10n_tall_northup.zip', 'HUDAnnaControl_10n.xaml'),
    @('UI_09n_steady_northup.zip', 'UI_10ns_northup_h410.zip', 'HUDAnnaControl_10ns.xaml')
)
foreach ($j in $jobs) {
    & python -I (Join-Path $PSScriptRoot 'fzip_repack.py') (Join-Path $B $j[0]) (Join-Path $B $j[1]) "$annaEntry=$(Join-Path $W $j[2])" "$vehEntry=$veh" | Select-Object -Last 1
    if ($LASTEXITCODE -ne 0) { throw "repack failed: $($j[1])" }
}
