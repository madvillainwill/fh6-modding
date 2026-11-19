<#
.SYNOPSIS
  Builds mods\VCCC-DarkMode-Dim: VCCC-DarkMode with the bright picture tiles toned down.
  DarkMode already turns the text tiles into dark glass with white text, but the picture
  tiles (tile art, tile videos, festival pass, convoy/friends, sync & exit, world map)
  still blast full-brightness art with dark text on top. This lays a dark layer over the
  picture, under the text and the lock icon, and switches those tiles' text to white.
  Headings the game hides on purpose (TextColorScheme Headerless*: the art carries its
  own title) stay hidden.

  The layer is a plain coloured roundtangle, the same kind of material as DarkMode's
  glass tiles. No Saturation or any other effect on texture-less materials: the first
  DarkMode-Mono did exactly that and Options crashed while it was installed. Once was
  enough.

  -Dim / -DimFocused set the layer's black opacity (0-255), normally and on the selected
  tile. The selected tile only gets a little lighter, so its white text stays readable
  on light art.

  powershell -File tools\make_darkmode_dim.ps1 [-Dim 115] [-DimFocused 89]
#>
param([ValidateRange(0, 255)][int]$Dim = 115, [ValidateRange(0, 255)][int]$DimFocused = 89)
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
function Add-Overlay([string]$block, [string]$after, [string]$layer = $overlay) {
    # put the layer on its own line right after $after, at the same indent; $after must match exactly once
    $m = [regex]::Matches($block, '(?m)^([ \t]*)' + [regex]::Escape($after) + '\r?\n')
    if ($m.Count -ne 1) { throw "overlay anchor found $($m.Count) times: $after" }
    $nl = if ($block.Contains("`r`n")) { "`r`n" } else { "`n" }
    $block.Insert($m[0].Index + $m[0].Length, $m[0].Groups[1].Value + $layer + $nl)
}
function Add-OverlayAfterElement([string]$block, [string]$startPattern, [string]$layer) {
    # same idea for a self-closing element that may run over several lines: $layer goes after
    # the element whose opening matches $startPattern (exactly once), at that element's indent
    $m = [regex]::Matches($block, '(?ms)^([ \t]*)' + $startPattern + '[^>]*?/>\r?\n')
    if ($m.Count -ne 1) { throw "element anchor found $($m.Count) times: $startPattern" }
    $nl = if ($block.Contains("`r`n")) { "`r`n" } else { "`n" }
    $block.Insert($m[0].Index + $m[0].Length, $m[0].Groups[1].Value + $layer + $nl)
}
Add-Type -AssemblyName System.IO.Compression.FileSystem
. "$root\scripts\FH6.Common.ps1"
$game = (Get-FH6Config).GamePath
function Copy-StockEntry([string]$entry, [string]$to) {
    # pull the current stock file out of the game's media\UI.zip (opened read-only) into $to
    $z = [IO.Compression.ZipFile]::OpenRead((Join-Path $game 'media\UI.zip'))
    try {
        $e = $z.GetEntry($entry); if (-not $e) { throw "not in media\UI.zip: $entry" }
        New-Item -ItemType Directory -Force (Split-Path $to -Parent) | Out-Null
        $in = $e.Open(); $out = [IO.File]::Create($to)
        try { $in.CopyTo($out) } finally { $out.Close(); $in.Close() }
    } finally { $z.Dispose() }
}
$lockBg = '<FZMaterial Style="{StaticResource A_Style_ImageTile_LockBackground}" />'

# --- Global_KitParts.xaml: our shared styles, the picture tile and the video tile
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
    <!-- white text for the dimmed picture tiles (defined here, before first use). The heading
         keeps the game's rule that headerless tiles show no heading (H_TextColorSchemeToHeaderTextColor). -->
    <MappingConverter
        x:Key="VCCC_TextColorSchemeToHeaderTextColor_White"
        Default="{StaticResource H_Color_Primary_White}">
        <MappingConverterEntry
            Key="{x:Static TextColorScheme.HeaderlessDark}"
            Value="{StaticResource A_Color_Transparent}"/>
        <MappingConverterEntry
            Key="{x:Static TextColorScheme.HeaderlessLight}"
            Value="{StaticResource A_Color_Transparent}"/>
    </MappingConverter>
    <Style x:Key="VCCC_Style_ImageTile_HeadingText_White" TargetType="{Type FZTextBlock}" BasedOn="{StaticResource H_Style_ImageTile_HeadingText}">
        <Setter Property="Color" Value="{Binding (TileMenuNavigationManager.TextColorScheme), RelativeSource={RelativeSource AncestorType=ContentControl}, Converter={StaticResource VCCC_TextColorSchemeToHeaderTextColor_White}, FallbackValue={StaticResource H_Color_Primary_White}}" />
    </Style>
    <Style x:Key="VCCC_Style_ImageTile_DescriptionText_White" TargetType="{Type FZTextBlock}" BasedOn="{StaticResource H_Style_ImageTile_DescriptionText}">
        <Setter Property="Color" Value="{StaticResource H_Color_Primary_White}" />
    </Style>

"@ -replace "`r?`n", $nl
$t = Edit-Exact $t '    <DataTemplate x:Key="H_Template_ImageTile">' ($style + '    <DataTemplate x:Key="H_Template_ImageTile">')
$t = Edit-InBlock $t '(?s)<DataTemplate x:Key="H_Template_ImageTile">.*?</DataTemplate>' { param($b) White (Add-Overlay $b $lockBg) }
$t = Edit-InBlock $t '(?s)<DataTemplate x:Key="H_Template_VideoTile">.*?</DataTemplate>' {
    param($b)
    # the layer covers the video too: after the FZMediaElement, before the text. Stock draws
    # the lock icon before the video; it moves to just above the layer so a locked tile's lock
    # doesn't get dimmed. The video only plays on unlocked tiles, so nothing else changes.
    $lockIcon = '<FZMaterial Style="{StaticResource A_Style_ImageTile_LockMaterial}" />'
    $b = Edit-Regex $b ('(?m)^[ \t]*' + [regex]::Escape($lockIcon) + '\r?\n') ''
    $b = Edit-Regex $b '(?m)^([ \t]*)</FZMediaElement>\r?\n' ('$1</FZMediaElement>' + $nl + '$1' + $overlay + $nl + '$1' + $lockIcon + $nl)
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
    # stock nests the text inside the background material. Rather than nest our layer in
    # H_Style_Tile_Background as well, which nothing in the game ever does, stack them in a
    # Grid: background, layer, text. Same layering as H_Template_ImageTile.
    $b = Edit-Regex $b '(?ms)^(?<i>[ \t]*)<FZMaterial(?<nl>\r?\n)(?<j>[ \t]*)Style="\{StaticResource H_Style_Tile_Background\}">\r?\n(?<k>[ \t]*)(?<dock><DockPanel.*</DockPanel>)\r?\n[ \t]*</FZMaterial>' (
        '${i}<Grid>${nl}${i}    <FZMaterial${nl}${j}    Style="{StaticResource H_Style_Tile_Background}" />${nl}${k}' + $overlay + '${nl}${k}${dock}${nl}${i}</Grid>')
    White $b
}
Save-GameText (Join-Path $src $pause) (Join-Path $dst $pause) $t

# --- Shared_FeaturedLiveTile.xaml (not in DarkMode): the pause menu's featured live tiles.
# Built from the CURRENT stock file, because the copy inside VCCC-Minimap's UI.zip is from an
# older game version. The loose file overrides that zip entry.
$feat = 'mediapc\UI\Resources\Anthem\Shared_FeaturedLiveTile.xaml'
$fp = Join-Path $dst $feat
Copy-StockEntry 'Resources/Anthem/Shared_FeaturedLiveTile.xaml' $fp
$t = Read-GameText $fp
$nl = Get-NewLine $t
# Self-contained: everything it uses is defined in the file itself, before first use, so it
# doesn't care what the mod's Global_KitParts.xaml holds. (They're copies of VCCC_Style_TileDim /
# VCCC_Style_TiledDim and the white heading.)
$fstyles = @"
    <!-- VCCC-DarkMode-Dim: dark layers and white text for the featured live tiles -->
    <Style x:Key="VCCC_Style_FeaturedDim" TargetType="{Type FZMaterial}">
        <Setter Property="Preset" Value="{Roundtangle CornerRadius=8}" />
        <Setter Property="Color" Value="$a" />
        <Setter Property="IsHitTestVisible" Value="False" />
        <Style.Triggers>
            <DataTrigger Binding="{Binding IsKeyboardFocused, RelativeSource={RelativeSource AncestorType=FZButton}, FallbackValue=False}" Value="True">
                <Setter Property="Color" Value="$af" />
            </DataTrigger>
        </Style.Triggers>
    </Style>
    <!-- square, like the featured items' pictures and title strip -->
    <Style x:Key="VCCC_Style_FeaturedItemDim" TargetType="{x:Type local:FZMaterial}">
        <Setter Property="Preset" Value="{StaticResource A_FZMaterialPreset_FlatPanel_Base}" />
        <Setter Property="Color" Value="$a" />
        <Setter Property="IsHitTestVisible" Value="False" />
        <Style.Triggers>
            <DataTrigger Binding="{Binding IsKeyboardFocused, RelativeSource={RelativeSource AncestorType={x:Type local:FZButton}}, FallbackValue=False}" Value="True">
                <Setter Property="Color" Value="$af" />
            </DataTrigger>
        </Style.Triggers>
    </Style>
    <MappingConverter
        x:Key="VCCC_FeaturedTextColorSchemeToHeaderTextColor_White"
        Default="{StaticResource H_Color_Primary_White}">
        <MappingConverterEntry
            Key="{x:Static TextColorScheme.HeaderlessDark}"
            Value="{StaticResource A_Color_Transparent}"/>
        <MappingConverterEntry
            Key="{x:Static TextColorScheme.HeaderlessLight}"
            Value="{StaticResource A_Color_Transparent}"/>
    </MappingConverter>
    <Style x:Key="VCCC_Style_FeaturedHeadingText_White" TargetType="{Type FZTextBlock}" BasedOn="{StaticResource H_Style_ImageTile_FeaturedHeadingText}">
        <Setter Property="Color" Value="{Binding (TileMenuNavigationManager.TextColorScheme), RelativeSource={RelativeSource AncestorType=ContentControl}, Converter={StaticResource VCCC_FeaturedTextColorSchemeToHeaderTextColor_White}, FallbackValue={StaticResource H_Color_Primary_White}}" />
    </Style>
    <Style x:Key="VCCC_Style_FeaturedDescriptionText_White" TargetType="{Type FZTextBlock}" BasedOn="{StaticResource H_Style_ImageTile_FeaturedDescriptionText}">
        <Setter Property="Color" Value="{StaticResource H_Color_Primary_White}" />
    </Style>

"@ -replace "`r?`n", $nl
$t = Edit-Exact $t '    <DataTemplate x:Key="H_Template_FeaturedImageTile">' ($fstyles + '    <DataTemplate x:Key="H_Template_FeaturedImageTile">')
$t = Edit-InBlock $t '(?s)<DataTemplate x:Key="H_Template_FeaturedImageTile">.*?</DataTemplate>' {
    param($b)
    $b = Add-Overlay $b $lockBg '<FZMaterial Style="{StaticResource VCCC_Style_FeaturedDim}" />'
    $b = Edit-Exact $b '{StaticResource H_Style_ImageTile_FeaturedHeadingText}' '{StaticResource VCCC_Style_FeaturedHeadingText_White}'
    Edit-Exact $b '{StaticResource H_Style_ImageTile_FeaturedDescriptionText}' '{StaticResource VCCC_Style_FeaturedDescriptionText_White}'
}
$lOverlay = '<local:FZMaterial Style="{StaticResource VCCC_Style_FeaturedItemDim}" />'
# featured design (car on the light grid), photo, auction (white-grey gradient), join friend:
# a square layer over the picture, under the title strip, which is dark already
$t = Edit-InBlock $t '(?s)<DataTemplate DataType="\{x:Type local:FeaturedPaintLiveTileItem\}">.*?</DataTemplate>' { param($b) Add-OverlayAfterElement $b '<local:FZMaterial x:Name="CarImageMaterial"' $lOverlay }
$t = Edit-InBlock $t '(?s)<DataTemplate DataType="\{x:Type local:FeaturedPhotoLiveTileItem\}">.*?</DataTemplate>' { param($b) Add-OverlayAfterElement $b '<local:FZMaterial ImageSourceNoPreload="/ForzaUI;component/Textures/Anthem/TileBackgrounds/Vignette.png"' $lOverlay }
$t = Edit-InBlock $t '(?s)<DataTemplate DataType="\{x:Type local:FeaturedAuctionLiveTileItem\}">.*?</DataTemplate>' { param($b) Add-OverlayAfterElement $b '<local:FZMaterial x:Name="CarImageMaterial"' $lOverlay }
$t = Edit-InBlock $t '(?s)<DataTemplate DataType="\{x:Type local:JoinFriendItem\}">.*?</DataTemplate>' { param($b) Add-OverlayAfterElement $b '<local:FZMaterial x:Name="GamerPicMaterial"' $lOverlay }
Save-GameText $fp $fp $t

# --- Shared_TiledMenus.xaml (not in DarkMode; VCCC-MonoMenus ships it too, so those two can't
# be installed together): the picture tiles the game builds in code. Stock is picture + white
# frame + 90-px white title bar (bordered), or picture + 3-px white edge (edge-only). Dimmed: a
# layer over the picture; frame and bar in the game's own dark tint A_Color_Tile_TintedPanel; and
# the game's "alternate" text for dark tiles (white title, green description in the default
# theme). The white value box of InfoBoxWithIcon gets the same tint; only the featured auction
# live tile uses that box ("Highest Bid").
$tiled = 'mediapc\UI\Resources\Anthem\Shared_TiledMenus.xaml'
$tp = Join-Path $dst $tiled
Copy-StockEntry 'Resources/Anthem/Shared_TiledMenus.xaml' $tp
$t = Read-GameText $tp
$nl = Get-NewLine $t
$tstyle = @"
    <!-- VCCC-DarkMode-Dim: dark layer over the code-built picture tiles (square, like their picture) -->
    <Style x:Key="VCCC_Style_TiledDim" TargetType="{x:Type local:FZMaterial}">
        <Setter Property="Preset" Value="{StaticResource A_FZMaterialPreset_FlatPanel_Base}" />
        <Setter Property="Color" Value="$a" />
        <Setter Property="IsHitTestVisible" Value="False" />
        <Style.Triggers>
            <DataTrigger Binding="{Binding IsKeyboardFocused, RelativeSource={RelativeSource AncestorType={x:Type local:FZButton}}, FallbackValue=False}" Value="True">
                <Setter Property="Color" Value="$af" />
            </DataTrigger>
        </Style.Triggers>
    </Style>

"@ -replace "`r?`n", $nl
$t = Edit-Exact $t '    <ControlTemplate x:Key="A_ControlTemplate_BorderedTile"' ($tstyle + '    <ControlTemplate x:Key="A_ControlTemplate_BorderedTile"')
$tOverlay = '<local:FZMaterial Style="{StaticResource VCCC_Style_TiledDim}" />'
$frameOld = '<local:FZMaterial Style="{StaticResource A_Style_FZMaterial_TileBackground_NoAlternate}"'
$frameNew = '<local:FZMaterial Style="{StaticResource A_Style_FZMaterial_TileBackground_NoAlternate}" Color="{StaticResource A_Color_Tile_TintedPanel}"'
$t = Edit-InBlock $t '(?s)<ControlTemplate x:Key="A_ControlTemplate_BorderedTile"\s.*?</ControlTemplate>' {
    param($b)
    $b = Add-Overlay $b '<ContentPresenter />' $tOverlay
    $b = Edit-Exact $b $frameOld $frameNew
    $b = Edit-Exact $b '{StaticResource A_Style_FZTextBlock_TileTitle}' '{StaticResource A_Style_FZTextBlock_TileTitle_Alternate}'
    Edit-Exact $b '{StaticResource A_Style_FZTextBlock_TileText_ImageTile}' '{StaticResource A_Style_FZTextBlock_TileText_ImageTile_Alternate}'
}
$t = Edit-InBlock $t '(?s)<ControlTemplate x:Key="A_ControlTemplate_BorderedEdgeOnlyTile"\s.*?</ControlTemplate>' {
    param($b)
    $b = Add-Overlay $b '<ContentPresenter />' $tOverlay
    Edit-Exact $b $frameOld $frameNew
}
$t = Edit-InBlock $t '(?s)<ControlTemplate x:Key="A_ControlTemplate_InfoBoxWithIcon"\s.*?</ControlTemplate>' {
    param($b)
    # its grey text (A_Color_Tile_Text) reads fine on the dark tint
    Edit-Exact $b '<local:FZMaterial Style="{StaticResource A_Style_FZMaterial_FlatPanel_TileRight}"' '<local:FZMaterial Style="{StaticResource A_Style_FZMaterial_FlatPanel_TileRight}" Color="{StaticResource A_Color_Tile_TintedPanel}"'
}
Save-GameText $tp $tp $t

# loading spinners white, not pink: they spin on screen for a whole load, and in the dark themes pink
# only shows up in short flashes (Silver turns them silver again, Neon pink)
$gc = Join-Path $dst 'mediapc\UI\Resources\Anthem\Global_Colors.xaml'
$t = Read-GameText $gc
foreach ($k in 'A_Color_LoadingSpinner_Default', 'A_Color_LoadingSpinner_Dark') {
    $t = Edit-Exact $t "<Color x:Key=`"$k`">#FFFF2BD6</Color>" "<Color x:Key=`"$k`">#FFFFFFFF</Color>"
}
Save-GameText $gc $gc $t

$n = @(Get-ChildItem $dst -Recurse -File | Where-Object { $_.Name -notin $keep }).Count
"Built $dst ($n files; 5 patched; layer $a, selected $af)"
