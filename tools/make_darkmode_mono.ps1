<#
.SYNOPSIS
  Builds mods\VCCC-DarkMode-Mono: a full copy of VCCC-DarkMode with the pause
  menu's picture tiles in greyscale. Tile pictures, videos and the world-map tile
  get Saturation=0 on their material preset, the same trick the game uses to grey
  a capture in A_WhatsNext.xaml ({Roundtangle Saturation=0}).

  It can't be a separate mod: the pause-menu tiles come from Global_KitParts.xaml
  (H_Style_Tile_Background and friends) and A_PauseMenu.xaml, and DarkMode already
  overrides both, so this has to be a DarkMode variant.

  This is v2 (textured tiles only) and it's untested in game; the mod is retired.
  If you bring it back, rerun this whenever VCCC-DarkMode changes:
    powershell -File tools\make_darkmode_mono.ps1
#>
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot\xml_edit.ps1"

$src = Join-Path $root 'mods\VCCC-DarkMode'
$dst = Join-Path $root 'mods\VCCC-DarkMode-Mono'
$keep = @('README.md', 'mod.json')

# start from a clean copy of DarkMode's deployable files; this mod's own README/mod.json stay
if (Test-Path $dst) {
    Get-ChildItem $dst -Force | Where-Object { $_.Name -notin $keep } | Remove-Item -Recurse -Force
} else {
    New-Item -ItemType Directory $dst | Out-Null
}
Copy-Item (Join-Path $src 'mediapc') $dst -Recurse

$kit = 'mediapc\UI\Resources\Anthem\Global_KitParts.xaml'
$t = Read-GameText (Join-Path $src $kit)
# Only the materials that actually show a picture: the tile background (tile art and the
# hazard-stripe fallback; tile videos bind to its Saturation too) and the locked-tile art.
# v1 also greyed the texture-less ones (carousel tile, H_Style_Tile_Background_NoTexture,
# H_Template_TileishButton, the plain list button the game's code uses), and the game crashed
# opening Options from the start screen (2026-11-15). The game itself only ever desaturates
# textured materials, so v2 sticks to those.
foreach ($key in 'H_Style_Tile_Background', 'A_Style_ImageTile_LockBackground') {
    $t = Edit-Regex $t ('(?s)(x:Key="' + $key + '"(?:(?!x:Key=).)*?\{Roundtangle CornerRadius=8)\}') '$1, Saturation=0}'
}
Save-GameText (Join-Path $src $kit) (Join-Path $dst $kit) $t

$pause = 'mediapc\UI\Scenes\Anthem\A_PauseMenu.xaml'
$t = Read-GameText (Join-Path $src $pause)
# world-map tile capture and the vignette over it
$t = Edit-Exact $t '{Roundtangle CornerRadius=8}' '{Roundtangle CornerRadius=8, Saturation=0}' 2
# convoy / friend gamerpic (the round one)
$t = Edit-Exact $t '{Roundtangle CornerRadius=100}' '{Roundtangle CornerRadius=100, Saturation=0}' 1
Save-GameText (Join-Path $src $pause) (Join-Path $dst $pause) $t

$n = @(Get-ChildItem $dst -Recurse -File | Where-Object { $_.Name -notin $keep }).Count
"Built $dst ($n files; 2 patched)"
