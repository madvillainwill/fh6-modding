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

  Also adds "vibecheck tips": one line at a time in the bottom-left corner over the video,
  cycling every -TipSeconds (the game itself has no tip list: its loading screens show your
  stats). Edit -Tips to change them; keep each short (one line) and avoid & < > ".

  powershell -File tools\make_loadingscreens_xaml.ps1 [-Tips 'one','two'] [-TipSeconds 7]
#>
param(
    [string[]]$Tips = @(
        'Press LINK above the minimap to open ForzaLink. The pink chase lights up while it''s open.',
        'Friends and convoy show as purple dots on the minimap, everyone else white.',
        'Playing online? Pick the online profile in the installer: no DLL mods.',
        'Game updated or repaired? Open Install-Mods.cmd and press F to put the mods back.',
        'Something feels off? Install-Mods.cmd, K: back to the known-good set in one key.',
        'Skill chains stay in one spot now. Watch the score, not the popups.',
        'Low on frames? The performance profile swaps in AtmosphereMax-Lite.',
        'Drive clean, park cleaner. vibecheck.'
    ),
    [ValidateRange(3, 30)][double]$TipSeconds = 7,
    # the game's stat blurbs (favourite radio station etc.) are hidden unless this is set
    [switch]$ShowStats
)
$ErrorActionPreference = 'Stop'

function New-TipsXaml([string[]]$tips, [string]$nl) {
    foreach ($tip in $tips) { if ($tip -match '[&<>"]') { throw "tip has & < > or a double quote: $tip" } }
    $n = $tips.Count
    $period = $n * $TipSeconds
    $f = { param($s) '0:0:{0:00.00}' -f $s }   # KeyTime as h:m:s, seconds up to 59.99
    if ($period -ge 60) { throw "tips cycle must stay under 60 s (now $period s): fewer tips or shorter -TipSeconds" }
    $x = @(
        '                <!-- VCCC-LoadingScreens: vibecheck tips, one at a time, bottom-left (tools\make_loadingscreens_xaml.ps1 -Tips) -->',
        '                <Grid HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="34,0,0,36">',
        '                    <local:FZMaterial Color="#D9050508" Margin="-14,-10,-18,-10"/>',
        '                    <local:FZMaterial HorizontalAlignment="Left" Width="3" Color="#FFFF2BD6" Margin="-14,-10,0,-10"/>',
        '                    <StackPanel Orientation="Vertical">',
        '                        <local:FZTextBlock Text="VIBECHECK TIP" FontFamily="Horizon_A" CapHeight="11" TrackingAdjust="0.12" Color="#FFFF2BD6" Margin="0,0,0,8"/>',
        '                        <Grid>')
    for ($i = 0; $i -lt $n; $i++) {
        $start = $i * $TipSeconds; $in = $start + 0.5; $hold = $start + $TipSeconds - 0.5; $end = $start + $TipSeconds
        $x += '                            <local:FZTextBlock Text="' + $tips[$i] + '" FontFamily="Horizon_D" CapHeight="17" Color="#FFFFFFFF" Opacity="0">'
        $x += '                                <local:FZTextBlock.Style>'
        $x += '                                    <Style TargetType="{x:Type local:FZTextBlock}">'
        $x += '                                        <Style.Triggers>'
        $x += '                                            <EventTrigger RoutedEvent="FrameworkElement.Loaded">'
        $x += '                                                <local:BeginUIStoryboard>'
        $x += '                                                    <local:UIStoryboard RepeatBehavior="Forever">'
        $x += '                                                        <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">'
        $x += '                                                            <DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="0"/>'
        if ($start -gt 0) { $x += '                                                            <DiscreteDoubleKeyFrame KeyTime="' + (& $f $start) + '" Value="0"/>' }
        $x += '                                                            <LinearDoubleKeyFrame KeyTime="' + (& $f $in) + '" Value="1"/>'
        $x += '                                                            <DiscreteDoubleKeyFrame KeyTime="' + (& $f $hold) + '" Value="1"/>'
        $x += '                                                            <LinearDoubleKeyFrame KeyTime="' + (& $f $end) + '" Value="0"/>'
        if ($end -lt $period) { $x += '                                                            <DiscreteDoubleKeyFrame KeyTime="' + (& $f $period) + '" Value="0"/>' }
        $x += '                                                        </DoubleAnimationUsingKeyFrames>'
        $x += '                                                    </local:UIStoryboard>'
        $x += '                                                </local:BeginUIStoryboard>'
        $x += '                                            </EventTrigger>'
        $x += '                                        </Style.Triggers>'
        $x += '                                    </Style>'
        $x += '                                </local:FZTextBlock.Style>'
        $x += '                            </local:FZTextBlock>'
    }
    $x += '                        </Grid>', '                    </StackPanel>', '                </Grid>'
    ($x -join $nl) + $nl
}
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
    '            <Grid>' + $nl +
    '                <MediaElement Stretch="UniformToFill" Loop="True" Source="game:/Media/UI/Videos/pgc3600_loading_1.bk2" />' + $nl +
    (New-TipsXaml $Tips $nl) +
    '            </Grid>' + $nl +
    '        </Decorator>' + $nl)
if (-not $ShowStats) {
    # hidden with Opacity, not removed: the scene's storyboards switch its Visibility by name
    $t = Edit-Exact $t '<Control x:Name="A_Stats" Style="{StaticResource A_Style_Control_Loading_StatsDisplay}" Visibility="Collapsed" DataContext="{Binding Stats}"/>' '<Control x:Name="A_Stats" Style="{StaticResource A_Style_Control_Loading_StatsDisplay}" Visibility="Collapsed" Opacity="0" DataContext="{Binding Stats}"/> <!-- VCCC-LoadingScreens: stat blurbs hidden (-ShowStats brings them back) -->'
}
Save-GameText $out $out $t
"Built $out"
