<#
.SYNOPSIS
  Builds mods\VCCC-DarkMode-Dim: VCCC-DarkMode with the bright picture tiles toned down.
  DarkMode already turns text tiles into dark glass with white text; the picture tiles
  (tile art, tile videos, festival pass, convoy/friends, sync & exit, world map) still
  show full-brightness art with dark text. This adds a dark layer over the picture
  (below the text and the lock icon) and switches those tiles' text to white.

  The layer is a plain coloured roundtangle (the same kind of material as DarkMode's
  glass tiles): no Saturation or other effect on texture-less materials, which is what
  crashed the first DarkMode-Mono on the Options screen.

  -Dim / -DimFocused set the layer's black opacity (0-255) normally and on the selected tile.

  powershell -File tools\make_darkmode_dim.ps1 [-Dim 115] [-DimFocused 51]
#>
param([ValidateRange(0, 255)][int]$Dim = 115, [ValidateRange(0, 255)][int]$DimFocused = 51)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot\xml_edit.ps1"

$src = Join-Path $root 'mods\VCCC-DarkMode'
$dst = Join-Path $root 'mods\VCCC-DarkMode-Dim'
$keep = @('README.md', 'mod.json')
if (Test-Path $dst) { Get-ChildItem $dst -Force | Where-Object { $_.Name -notin $keep } | Remove-Item -Recurse -Force }
else { New-Item -ItemType Directory $dst | Out-Null }
Copy-Item (Join-Path $src 'mediapc') $dst -Recurse

$a = '#{0:X2}000000' -f $Dim
$af = '#{0:X2}000000' -f $DimFocused
$overlay = '<FZMaterial Style="{StaticResource VCCC_Style_TileDim}" />'
function White([string]$block) {
    $block = $block.Replace('{StaticResource H_Style_ImageTile_HeadingText}', '{StaticResource VCCC_Style_ImageTile_HeadingText_White}')
    $block = $block.Replace('{StaticResource H_Style_ImageTile_DescriptionText}', '{StaticResource VCCC_Style_ImageTile_DescriptionText_White}')
    $block.Replace('{StaticResource H_Style_SingleLineTextTile_HeadingText}', '{StaticResource H_Style_SingleLineTextTile_HeadingText_White}')
}
function Add-Overlay([string]$block, [string]$after) {
    # insert the dim layer on its own line after $after (exactly once), same indentation
    $m = [regex]::Matches($block, '(?m)^([ \t]*)' + [regex]::Escape($after) + '\r?\n')
    if ($m.Count -ne 1) { throw "overlay anchor found $($m.Count) times: $after" }
    $nl = if ($block.Contains("`r`n")) { "`r`n" } else { "`n" }
    $block.Insert($m[0].Index + $m[0].Length, $m[0].Groups[1].Value + $overlay + $nl)
}
$lockBg = '<FZMaterial Style="{StaticResource A_Style_ImageTile_LockBackground}" />'

# --- Global_KitParts.xaml: the shared styles, picture tile, video tile
$kit = 'mediapc\UI\Resources\Anthem\Global_KitParts.xaml'
$t = Read-GameText (Join-Path $src $kit)
$nl = Get-NewLine $t
$style = @"
    <!-- VCCC-DarkMode-Dim: dark layer over picture tiles (lighter on the selected tile) -->
    <Style x:Key="VCCC_Style_TileDim" TargetType="{Type FZMaterial}">
        <Setter Property="Preset" Value="{Roundtangle CornerRadius=8}" />
        <Setter Property="Color" Value="$a" />
        <Setter Property="IsHitTestVisible" Value="False" />
        <Style.Triggers>
            <DataTrigger Binding="{Binding IsKeyboardFocused, RelativeSource={RelativeSource AncestorType=FZButton}, FallbackValue=False}" Value="True">
                <Setter Property="Color" Value="$af" />
            </DataTrigger>
        </Style.Triggers>
    </Style>
    <!-- white text for the dimmed picture tiles (defined here, before first use) -->
    <Style x:Key="VCCC_Style_ImageTile_HeadingText_White" TargetType="{Type FZTextBlock}" BasedOn="{StaticResource H_Style_ImageTile_HeadingText}">
        <Setter Property="Color" Value="{StaticResource H_Color_Primary_White}" />
    </Style>
    <Style x:Key="VCCC_Style_ImageTile_DescriptionText_White" TargetType="{Type FZTextBlock}" BasedOn="{StaticResource H_Style_ImageTile_DescriptionText}">
        <Setter Property="Color" Value="{StaticResource H_Color_Primary_White}" />
    </Style>

"@ -replace "`r?`n", $nl
$t = Edit-Exact $t '    <DataTemplate x:Key="H_Template_ImageTile">' ($style + '    <DataTemplate x:Key="H_Template_ImageTile">')
$t = Edit-InBlock $t '(?s)<DataTemplate x:Key="H_Template_ImageTile">.*?</DataTemplate>' { param($b) White (Add-Overlay $b $lockBg) }
$t = Edit-InBlock $t '(?s)<DataTemplate x:Key="H_Template_VideoTile">.*?</DataTemplate>' {
    param($b)
    # layer goes over the video too: after the FZMediaElement, before the text
    $b = Edit-Regex $b '(?m)^([ \t]*)</FZMediaElement>\r?\n' ('$1</FZMediaElement>' + $nl + '$1' + $overlay + $nl)
    White $b
}
Save-GameText (Join-Path $src $kit) (Join-Path $dst $kit) $t

# --- A_PauseMenu.xaml: world map, convoy/friends, festival pass, sync & exit
$pause = 'mediapc\UI\Scenes\Anthem\A_PauseMenu.xaml'
$t = Read-GameText (Join-Path $src $pause)
$t = Edit-InBlock $t '(?s)<DataTemplate x:Key="H_Template_WorldMapTile">.*?</DataTemplate>' {
    param($b)
    Edit-Regex $b '(?m)^([ \t]*)<FZMaterial ImageSource="/ForzaUI;component/Textures/Data_Bound/PauseMenu_Images/Map_Vignette.png"\r?\n[ \t]*Preset="\{Roundtangle CornerRadius=8\}"/>\r?\n' ('$0' + '$1' + $overlay + $nl)
}
$t = Edit-InBlock $t '(?s)<DataTemplate x:Key="H_Template_SocialTile">.*?</DataTemplate>' {
    param($b) White (Add-Overlay $b '<FZMaterial Style="{StaticResource A_Style_SocialTile_Background}" />')
}
$t = Edit-InBlock $t '(?s)<DataTemplate x:Key="H_Template_FestivalPassTile">.*?</DataTemplate>' { param($b) White (Add-Overlay $b $lockBg) }
$t = Edit-InBlock $t '(?s)<DataTemplate x:Key="H_Template_SyncAndExitTile">.*?</DataTemplate>' {
    param($b)
    # the text sits inside the background material, so wrap it: <Grid> layer + text </Grid>
    $b = Edit-Regex $b '(?s)(Style="\{StaticResource H_Style_Tile_Background\}">\r?\n)([ \t]*)(<DockPanel.*</DockPanel>)(\r?\n)' ('$1$2<Grid>$4$2    ' + $overlay + '$4$2$3$4$2</Grid>$4')
    White $b
}
Save-GameText (Join-Path $src $pause) (Join-Path $dst $pause) $t

$n = @(Get-ChildItem $dst -Recurse -File | Where-Object { $_.Name -notin $keep }).Count
"Built $dst ($n files; 2 patched; layer $a, selected $af)"
