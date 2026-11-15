<#
.SYNOPSIS
  Builds mods\VCCC-LoadingScreens\mediapc\UI\Scenes\Anthem\Loading.xaml from the copy inside
  VCCC-Minimap's UI.zip (which already has the VCCC loading edits: full-window video, logo
  spinner in the corner).

  Why: the loading scene has three backgrounds (Loading.xaml visual states). Normal loads
  use A_CyclingLoadingBackgrounds (panning stills from Data_Bound\Anthem\LoadingScreens), boxed
  in the HUD-scaled scene. Only season transitions use A_VideoLoadingBackgrounds (the
  pgc36xx_loading videos). So the replaced videos almost never showed. This makes the cycling
  background play pgc3600_loading_1.bk2 (VCCC-LoadingScreens' copy of the welcome video)
  full-window, looping, with a fixed-source MediaElement: the same pattern the game's own
  loading spinner uses (Shared_LoadingScreens.xaml, Source="game:/Media/UI/Videos/...").

  powershell -File tools\make_loadingscreens_xaml.ps1
#>
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot\xml_edit.ps1"
Add-Type -AssemblyName System.IO.Compression.FileSystem

$zip = Join-Path $root 'mods\VCCC-Minimap\mediapc\UI.zip'
$out = Join-Path $root 'mods\VCCC-LoadingScreens\mediapc\UI\Scenes\Anthem\Loading.xaml'
New-Item -ItemType Directory -Force (Split-Path $out -Parent) | Out-Null
$z = [IO.Compression.ZipFile]::OpenRead($zip)
try {
    $e = $z.GetEntry('Scenes/Anthem/Loading.xaml'); $in = $e.Open(); $fs = [IO.File]::Create($out)
    try { $in.CopyTo($fs) } finally { $fs.Close(); $in.Close() }
} finally { $z.Dispose() }

$t = Read-GameText $out
$nl = Get-NewLine $t
$t = Edit-Regex $t ('(?s)[ \t]*<Decorator Style="\{StaticResource A_Style_FrameworkElement_LayoutRoot\}" >\r?\n' +
    '[ \t]*<Decorator x:Name="A_CyclingLoadingBackgrounds" Visibility="Collapsed" Height="\{StaticResource A_Double_SceneHeight\}" ClipToBounds="True">\r?\n' +
    '[ \t]*<Control Style="\{StaticResource A_Style_Control_CyclingLoadingBackground\}"/>\r?\n' +
    '[ \t]*</Decorator>\r?\n[ \t]*</Decorator>\r?\n') (
    '        <!-- VCCC-LoadingScreens: the usual (cycling-picture) loading screens play the welcome video full-window, looping -->' + $nl +
    '        <Decorator x:Name="A_CyclingLoadingBackgrounds" Visibility="Collapsed" ClipToBounds="True">' + $nl +
    '            <MediaElement Stretch="UniformToFill" Loop="True" Source="game:/Media/UI/Videos/pgc3600_loading_1.bk2" />' + $nl +
    '        </Decorator>' + $nl)
Save-GameText $out $out $t
"Built $out"
