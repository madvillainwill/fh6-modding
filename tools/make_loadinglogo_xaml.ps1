<#
.SYNOPSIS
  Builds mods\VCCC-LoadingLogo\mediapc\UI\Resources\Anthem\Shared_LoadingScreens.xaml from the copy
  inside VCCC-Minimap's UI.zip (the VCCC version: 300x300 logo spinner, black glow hidden) and
  restyles the loading-screen logo spinner (A_Style_ContentControl_VideoLoadingSpinnerWithMessage):
    - -Corner BottomRight (default), BottomLeft, TopLeft or TopRight, -MarginPx from both edges. On the loading page
      1 UI unit = ScreenHeight/1080 px, so pixel values are converted with -ScreenHeight.
    - -Size UI units for the video (default 169: two 25% cuts from VCCC's 300, 300 -> 225 -> 169)
    - a solid black disc behind it at -DiscScale of the video's width, with a sharp -RingColor
      ring -RingPx wide around the disc. The video gets a round opacity mask that fades out
      right at the disc's edge, so the logo's own soft edge melts into the black.
    - -SpinnerColor for the small dot spinner next to loading messages (stock: the game's
      yellow-green accent)
  powershell -File tools\make_loadinglogo_xaml.ps1 [-MarginPx 4] [-Size 169] [-DiscScale 0.82]
      [-Corner BottomRight|BottomLeft|TopLeft|TopRight] [-RingColor '#FFFF2BD6'] [-RingPx 4] [-ScreenHeight 1600]
      [-SpinnerColor '#FFFF2BD6']
#>
param([double]$MarginPx = 4, [double]$Size = 169,
      # black disc (and the video's round crop) as a share of the video's width, so the ring
      # hugs the artwork rather than the empty frame around it
      [ValidateRange(0.4, 1.0)][double]$DiscScale = 0.82,
      [ValidateSet('BottomRight', 'BottomLeft', 'TopLeft', 'TopRight')][string]$Corner = 'BottomRight', [string]$RingColor = '#FFFF2BD6', [double]$RingPx = 4, [double]$ScreenHeight = 1600,
      # the small dot spinner next to loading messages (stock: the game's yellow-green accent)
      [string]$SpinnerColor = '#FFFF2BD6')
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot\xml_edit.ps1"
Add-Type -AssemblyName System.IO.Compression.FileSystem

$zip = Join-Path $root 'mods\VCCC-Minimap\mediapc\UI.zip'
$out = Join-Path $root 'mods\VCCC-LoadingLogo\mediapc\UI\Resources\Anthem\Shared_LoadingScreens.xaml'
New-Item -ItemType Directory -Force (Split-Path $out -Parent) | Out-Null
$z = [IO.Compression.ZipFile]::OpenRead($zip)
try { $in = $z.GetEntry('Resources/Anthem/Shared_LoadingScreens.xaml').Open(); $fs = [IO.File]::Create($out); try { $in.CopyTo($fs) } finally { $fs.Close(); $in.Close() } } finally { $z.Dispose() }

# everything from here on is in UI units; $fade is where the round mask starts to fade
# (97% of the disc radius), so it's clear by the disc's edge
$px = $ScreenHeight / 1080
$u = [math]::Round($MarginPx / $px, 2)
$ring = [math]::Round($RingPx / $px, 2)
$disc = [math]::Round($Size * $DiscScale, 2)
$outer = $disc + 2 * $ring
$inset = [math]::Round(($Size - $outer) / 2, 2)
$fade = [math]::Round($DiscScale * 0.97, 3)
$left = $Corner -like '*Left'
$top = $Corner -like 'Top*'
$t = Read-GameText $out
$nl = Get-NewLine $t
$t = Edit-InBlock $t '(?s)x:Key="A_Style_ContentControl_VideoLoadingSpinnerWithMessage".*?</ControlTemplate>' {
    param($b)
    # stock sits bottom-right; only the top corners need the vertical flip
    $vert = if ($top) { 'Top' } else { 'Bottom' }
    $b = Edit-Exact $b '<Setter Property="VerticalAlignment" Value="Bottom"/>' "<Setter Property=`"VerticalAlignment`" Value=`"$vert`"/> <!-- VCCC-LoadingLogo: $Corner corner -->"
    if ($left) { $b = Edit-Exact $b '<Setter Property="HorizontalAlignment" Value="Right"/>' '<Setter Property="HorizontalAlignment" Value="Left"/>' }
    # Offset by the inset so the ring, not the bigger video frame, sits ~MarginPx from the
    # edges. With the defaults this goes negative: the empty part of the frame hangs off-screen.
    $e = [math]::Round($u - $inset, 2)
    $m = '{0},{1},{2},{3}' -f $(if ($left) { $e } else { 0 }), $(if ($top) { $e } else { 0 }), $(if ($left) { 0 } else { $e }), $(if ($top) { 0 } else { $e })
    $b = Edit-Exact $b '<Setter Property="Margin" Value="10,10"/>' "<Setter Property=`"Margin`" Value=`"$m`"/> <!-- ~$MarginPx px from the edges at ${ScreenHeight}p (1 unit = $([math]::Round($px,2)) px) -->"
    $dock = if ($left) { 'Left' } else { 'Right' }
    # the bare 300x300 MediaElement becomes a grid: ring, black disc, then the video cropped round to the disc
    $b = Edit-Regex $b '(?s)([ \t]*)<MediaElement\r?\n[ \t]*DockPanel\.Dock="Right"\r?\n[ \t]*Width="300"\r?\n[ \t]*Height="300"(.*?)</MediaElement>' (
        '$1<Grid DockPanel.Dock="' + $dock + '" Width="' + $Size + '" Height="' + $Size + '"> <!-- VCCC-LoadingLogo: ' + $RingColor + ' ring + black disc (' + $DiscScale + ' of the video) behind the logo -->' + $nl +
        '$1    <FZMaterial Margin="' + $inset + '" Preset="{Roundtangle CornerRadius=' + ($outer / 2) + '}" Color="' + $RingColor + '" />' + $nl +
        '$1    <FZMaterial Margin="' + ($inset + $ring) + '" Preset="{Roundtangle CornerRadius=' + ($disc / 2) + '}" Color="#FF000000" />' + $nl +
        '$1    <MediaElement Width="' + $Size + '" Height="' + $Size + '" Stretch="Uniform" StretchDirection="Both" Loop="True" Source="game:/Media/UI/Videos/Loading_Spinner.bk2">' + $nl +
        '$1        <MediaElement.OpacityMask>' + $nl +
        '$1            <RadialGradientBrush Center="0.5,0.5" GradientOrigin="0.5,0.5" RadiusX="0.5" RadiusY="0.5">' + $nl +
        '$1                <GradientStop Color="#FFFFFFFF" Offset="' + $fade + '"/>' + $nl +
        '$1                <GradientStop Color="#00FFFFFF" Offset="' + $DiscScale + '"/>' + $nl +
        '$1            </RadialGradientBrush>' + $nl +
        '$1        </MediaElement.OpacityMask>' + $nl +
        '$1    </MediaElement>' + $nl +
        '$1</Grid>')
    # in the left corner the loading message sits to the right of the logo: mirror its 20-unit gap
    if ($left) { $b = Edit-Exact $b 'Margin="0,0,20,0"/>' 'Margin="20,0,0,0"/>' }
    $b
}
# the dot spinner takes its colour through Tag; point it at our own Color, defined just above StatTitle
$t = Edit-Exact $t ('DockPanel.Dock="Right"' + $nl + '                                     Tag="{StaticResource H_Color_Primary_Green}"/>') ('DockPanel.Dock="Right"' + $nl + '                                     Tag="{StaticResource VCCC_Color_LoadingSpinner}"/> <!-- VCCC-LoadingLogo: spinner colour (was the yellow-green accent) -->')
$t = Edit-Exact $t '    <Style x:Key="A_Style_FZTextBlock_StatTitle"' ('    <Color x:Key="VCCC_Color_LoadingSpinner">' + $SpinnerColor + '</Color> <!-- VCCC-LoadingLogo -->' + $nl + '    <Style x:Key="A_Style_FZTextBlock_StatTitle"')
Save-GameText $out $out $t
"Built $out ($Corner, video $Size, disc $disc + ring $ring units $RingColor, margin $u units)"
