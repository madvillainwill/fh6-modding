<#
.SYNOPSIS
  Builds mods\VCCC-LoadingLogo\mediapc\UI\Resources\Anthem\Shared_LoadingScreens.xaml from the copy
  inside VCCC-Minimap's UI.zip (VCCC version: 300x300 logo spinner, black glow hidden), restyling the
  loading-screen logo spinner (A_Style_ContentControl_VideoLoadingSpinnerWithMessage):
    - top-right corner, -MarginPx from the top and right (loading page: 1 UI unit = ScreenHeight/1080 px)
    - -Size UI units (default 225 = 25% smaller than VCCC's 300)
    - sits on a solid black disc exactly the video's size (the video's own soft-edged fade blends
      into it), with a sharp -RingColor ring -RingPx wide around it
  powershell -File tools\make_loadinglogo_xaml.ps1 [-MarginPx 4] [-Size 225] [-RingColor '#FFFF2BD6'] [-RingPx 4] [-ScreenHeight 1600]
#>
param([double]$MarginPx = 4, [double]$Size = 225, [string]$RingColor = '#FFFF2BD6', [double]$RingPx = 4, [double]$ScreenHeight = 1600,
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

$px = $ScreenHeight / 1080
$u = [math]::Round($MarginPx / $px, 2)
$ring = [math]::Round($RingPx / $px, 2)
$outer = $Size + 2 * $ring
$t = Read-GameText $out
$nl = Get-NewLine $t
$t = Edit-InBlock $t '(?s)x:Key="A_Style_ContentControl_VideoLoadingSpinnerWithMessage".*?</ControlTemplate>' {
    param($b)
    $b = Edit-Exact $b '<Setter Property="VerticalAlignment" Value="Bottom"/>' '<Setter Property="VerticalAlignment" Value="Top"/> <!-- VCCC-LoadingLogo: top-right corner (was bottom-right) -->'
    $b = Edit-Exact $b '<Setter Property="Margin" Value="10,10"/>' "<Setter Property=`"Margin`" Value=`"0,$u,$u,0`"/> <!-- ~$MarginPx px from the top and right at ${ScreenHeight}p (1 unit = $([math]::Round($px,2)) px) -->"
    # the video element: wrap it in ring + black disc, resize it
    $b = Edit-Regex $b '(?s)([ \t]*)<MediaElement\r?\n[ \t]*DockPanel\.Dock="Right"\r?\n[ \t]*Width="300"\r?\n[ \t]*Height="300"(.*?)</MediaElement>' (
        '$1<Grid DockPanel.Dock="Right" Width="' + $outer + '" Height="' + $outer + '"> <!-- VCCC-LoadingLogo: ' + $RingColor + ' ring + solid black disc behind the logo -->' + $nl +
        '$1    <FZMaterial Preset="{Roundtangle CornerRadius=' + ($outer / 2) + '}" Color="' + $RingColor + '" />' + $nl +
        '$1    <FZMaterial Margin="' + $ring + '" Preset="{Roundtangle CornerRadius=' + ($Size / 2) + '}" Color="#FF000000" />' + $nl +
        '$1    <MediaElement' + $nl +
        '$1        Margin="' + $ring + '"' + $nl +
        '$1        Width="' + $Size + '"' + $nl +
        '$1        Height="' + $Size + '"$2</MediaElement>' + $nl +
        '$1</Grid>')
    $b
}
$t = Edit-Exact $t ('DockPanel.Dock="Right"' + $nl + '                                     Tag="{StaticResource H_Color_Primary_Green}"/>') ('DockPanel.Dock="Right"' + $nl + '                                     Tag="{StaticResource VCCC_Color_LoadingSpinner}"/> <!-- VCCC-LoadingLogo: spinner colour (was the yellow-green accent) -->')
$t = Edit-Exact $t '    <Style x:Key="A_Style_FZTextBlock_StatTitle"' ('    <Color x:Key="VCCC_Color_LoadingSpinner">' + $SpinnerColor + '</Color> <!-- VCCC-LoadingLogo -->' + $nl + '    <Style x:Key="A_Style_FZTextBlock_StatTitle"')
Save-GameText $out $out $t
"Built $out (size $Size, ring $ring units $RingColor, margin $u units)"
