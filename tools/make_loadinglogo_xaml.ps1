<#
.SYNOPSIS
  Builds mods\VCCC-LoadingLogo\mediapc\UI\Resources\Anthem\Shared_LoadingScreens.xaml from the copy
  inside VCCC-Minimap's UI.zip (VCCC version: 300x300 logo spinner, black glow hidden), moving the
  loading-screen logo spinner (A_Style_ContentControl_VideoLoadingSpinnerWithMessage) from the
  bottom-right to the top-right corner, about 10 px from the top and right at 3840x1600.
  The loading page isn't HUD-scaled: 1 UI unit = 1600/1080 = ~1.48 px there, so 10 px = 6.75 units.
  powershell -File tools\make_loadinglogo_xaml.ps1 [-MarginPx 10] [-ScreenHeight 1600]
#>
param([double]$MarginPx = 10, [double]$ScreenHeight = 1600)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot\xml_edit.ps1"
Add-Type -AssemblyName System.IO.Compression.FileSystem

$zip = Join-Path $root 'mods\VCCC-Minimap\mediapc\UI.zip'
$out = Join-Path $root 'mods\VCCC-LoadingLogo\mediapc\UI\Resources\Anthem\Shared_LoadingScreens.xaml'
New-Item -ItemType Directory -Force (Split-Path $out -Parent) | Out-Null
$z = [IO.Compression.ZipFile]::OpenRead($zip)
try { $in = $z.GetEntry('Resources/Anthem/Shared_LoadingScreens.xaml').Open(); $fs = [IO.File]::Create($out); try { $in.CopyTo($fs) } finally { $fs.Close(); $in.Close() } } finally { $z.Dispose() }

$u = [math]::Round($MarginPx * 1080 / $ScreenHeight, 2)
$t = Read-GameText $out
$t = Edit-InBlock $t '(?s)x:Key="A_Style_ContentControl_VideoLoadingSpinnerWithMessage".*?<Setter Property="Template">' {
    param($b)
    $b = Edit-Exact $b '<Setter Property="VerticalAlignment" Value="Bottom"/>' '<Setter Property="VerticalAlignment" Value="Top"/> <!-- VCCC-LoadingLogo: top-right corner (was bottom-right) -->'
    Edit-Exact $b '<Setter Property="Margin" Value="10,10"/>' "<Setter Property=`"Margin`" Value=`"0,$u,$u,0`"/> <!-- ~$MarginPx px from the top and right at ${ScreenHeight}p (1 unit = $([math]::Round($ScreenHeight/1080,2)) px) -->"
}
Save-GameText $out $out $t
"Built $out (margin $u units)"
