<#
.SYNOPSIS
  Builds mods\VCCC-LoadingScreens\mediapc\UI\Scenes\Anthem\Loading.xaml from the copy inside
  VCCC-Minimap's UI.zip (which already carries the VCCC loading edits: full-window video, logo
  spinner in the corner).

  Why it exists: the loading scene has three backgrounds, picked by Loading.xaml's visual
  states. Normal loads use A_CyclingLoadingBackgrounds (panning stills from
  Data_Bound\Anthem\LoadingScreens, boxed in the HUD-scaled scene). Only season transitions
  use A_VideoLoadingBackgrounds, the pgc36xx_loading videos. So the videos we replaced
  almost never got any screen time. This points the cycling background at
  pgc3600_loading_1.bk2 (VCCC-LoadingScreens' copy of the welcome video), full-window and
  looping, through a MediaElement with a fixed Source: the same trick the game's own loading
  spinner uses (Shared_LoadingScreens.xaml, Source="game:/Media/UI/Videos/...").

  Also adds vibecheck tips: one line at a time in the bottom-left corner over the video,
  changing every -TipSeconds. The game has no tip list to borrow; its loading screens show
  your stats instead. Edit -Tips to change them, one short line each. The whole cycle (tips x
  -TipSeconds) has to stay under 60 s because the KeyTimes are written as 0:0:ss.ss.

  Language: the tips and their label come from scripts\lang\<lang>.json ("tips", "tip_label")
  when there's a translation, picked the same way the installer picks its language (config,
  then this PC's display language). Non-ASCII goes in as &#xNNNN; references, the way the
  game's own XAML writes its Japanese test strings; no stock XAML has a raw UTF-8 byte in it,
  so we don't either. Font stays Horizon_D: its fallback chain runs through the Russian,
  Korean, Japanese and Chinese fonts in every game language (Fonts.zip fontsettings.xml).

  The game's stat blurbs are hidden unless you pass -ShowStats.

  powershell -File tools\make_loadingscreens_xaml.ps1 [-Tips 'one','two'] [-TipSeconds 7] [-ShowStats] [-Lang ja]
#>
param(
    [string[]]$Tips = @(
        'Friends are light purple arrows on the map, convoy members silver, everyone else dark.',
        'The map keeps one close zoom at every speed, made for tandems.',
        'Park for a bit and the navi recalibrates. Drive off and it clears.',
        'Chat lands top-left in the map; LINK options open to the right of it.',
        'Set a waypoint: the distance shows top-left on the map, under the GPS chip.',
        'Set Proximity Radar to Right Bottom in HUD settings: it becomes a compass in the navi.',
        'Game updated or repaired? Open the installer and press F to put the mods back.',
        'Something feels off? In the installer, K goes back to the known-good set.',
        'Drive clean, park cleaner. vibecheck.'
    ),
    [ValidateRange(3, 30)][double]$TipSeconds = 6.5,
    # the game's stat blurbs (favourite radio station etc.) are hidden unless this is set
    [switch]$ShowStats,
    # which of the six loading videos normal loads play (the game only rotates them on season changes);
    # empty = whatever mod.json's "theme" says, else slot 1. Mod-Menu's T key drives this.
    [string]$Slot = '',
    # small club website line under the tips; '' = none
    [string]$Website = 'www.vibecheckcarclub.net',
    # en, de, ja, zh-Hans... (a scripts\lang file name); empty = same pick as the installer
    [string]$Lang = ''
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent

if (-not $Lang) {
    $common = Join-Path $root 'scripts\FH6.Common.ps1'
    if (Test-Path -LiteralPath $common) { . $common }
    $Lang = if (Get-Command Get-FH6Language -ErrorAction SilentlyContinue) { [string](Get-FH6Language) } else { 'en' }
}
$TipLabel = 'ViBECHECK TIP'
$langFile = Join-Path $root "scripts\lang\$Lang.json"
if ($Lang -ne 'en' -and (Test-Path -LiteralPath $langFile)) {
    # a lang file that won't parse or has odd values just means English tips, same as the menu
    $tr = try { [IO.File]::ReadAllText($langFile, [Text.Encoding]::UTF8) | ConvertFrom-Json } catch { $null }
    $trTips = @($tr.tips | Where-Object { $_ -is [string] -and $_.Trim() })
    # -Tips on the command line beats the translation
    if (-not $PSBoundParameters.ContainsKey('Tips') -and $tr.tips -is [array] -and $trTips.Count -eq @($tr.tips).Count -and $trTips.Count) { $Tips = $trTips }
    if ($tr.tip_label -is [string] -and $tr.tip_label.Trim()) { $TipLabel = $tr.tip_label }
}

# attribute-safe text: XML specials escaped, anything past ASCII as &#xNNNN;
function ConvertTo-XamlText([string]$s) {
    $sb = New-Object Text.StringBuilder
    for ($i = 0; $i -lt $s.Length; $i++) {
        $c = $s[$i]
        if ([char]::IsHighSurrogate($c) -and $i + 1 -lt $s.Length) {
            [void]$sb.AppendFormat('&#x{0:X};', [char]::ConvertToUtf32($c, $s[$i + 1])); $i++; continue
        }
        switch ($c) {
            '&' { [void]$sb.Append('&amp;') }
            '<' { [void]$sb.Append('&lt;') }
            '>' { [void]$sb.Append('&gt;') }
            '"' { [void]$sb.Append('&quot;') }
            default { if ([int]$c -gt 126 -or [int]$c -lt 32) { [void]$sb.AppendFormat('&#x{0:X4};', [int]$c) } else { [void]$sb.Append($c) } }
        }
    }
    $sb.ToString()
}

$modJson = Join-Path (Split-Path $PSScriptRoot -Parent) 'mods\VCCC-LoadingScreens\mod.json'
if (-not $Slot) {
    $j = Get-Content -LiteralPath $modJson -Raw | ConvertFrom-Json
    $Slot = if ($j.theme) { [string]$j.theme } else { 'pgc3600_loading_1' }
}
if ($Slot -notmatch '^pgc36\d\d_loading_\d$') { throw "not a loading video slot: $Slot" }

function New-TipsXaml([string[]]$tips, [string]$nl) {
    $n = $tips.Count
    $period = $n * $TipSeconds
    $f = { param($s) '0:0:{0:00.00}' -f $s }   # KeyTime as 0:0:ss.ss, so nothing past 59.99 s
    if ($period -ge 60) { throw "tips cycle must stay under 60 s (now $period s): fewer tips or shorter -TipSeconds" }
    $x = @(
        '                <!-- VCCC-LoadingScreens: vibecheck tips, one at a time, bottom-left (tools\make_loadingscreens_xaml.ps1 -Tips) -->',
        '                <Grid HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="34,0,0,36">',
        '                    <local:FZMaterial Color="#D9000000" Margin="-14,-10,-18,-10"/>',
        '                    <local:FZMaterial HorizontalAlignment="Left" Width="3" Color="#FFFFFFFF" Margin="-14,-10,0,-10"/>',
        '                    <StackPanel Orientation="Vertical">',
        ('                        <local:FZTextBlock Text="' + (ConvertTo-XamlText $TipLabel) + '" FontFamily="Horizon_A" CapHeight="11" TrackingAdjust="0.12" Color="#FFFFFFFF" Margin="0,0,0,8"/>'),
        '                        <Grid>')
    # Every tip runs on the same period: hidden, 0.5 s fade in, hold, 0.5 s fade out, then
    # hidden until its next turn. Tip i owns slot i, so two are never up at once.
    for ($i = 0; $i -lt $n; $i++) {
        $start = $i * $TipSeconds; $in = $start + 0.5; $hold = $start + $TipSeconds - 0.5; $end = $start + $TipSeconds
        $x += '                            <local:FZTextBlock Text="' + (ConvertTo-XamlText $tips[$i]) + '" FontFamily="Horizon_D" CapHeight="17" Color="#FFFFFFFF" Opacity="0">'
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
    $x += '                        </Grid>'
    if ($Website) { $x += '                        <local:FZTextBlock Text="' + (ConvertTo-XamlText $Website) + '" FontFamily="Horizon_D" CapHeight="11" TrackingAdjust="0.1" Color="#99FFFFFF" Margin="0,8,0,0"/>' }
    $x += '                    </StackPanel>', '                </Grid>'
    ($x -join $nl) + $nl
}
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
# The cycling stills sit inside the LayoutRoot decorator at scene height (the HUD-scaled box).
# The replacement drops both, so the video fills the window.
$t = Edit-Regex $t ('(?s)[ \t]*<Decorator Style="\{StaticResource A_Style_FrameworkElement_LayoutRoot\}" >\r?\n' +
    '[ \t]*<Decorator x:Name="A_CyclingLoadingBackgrounds" Visibility="Collapsed" Height="\{StaticResource A_Double_SceneHeight\}" ClipToBounds="True">\r?\n' +
    '[ \t]*<Control Style="\{StaticResource A_Style_Control_CyclingLoadingBackground\}"/>\r?\n' +
    '[ \t]*</Decorator>\r?\n[ \t]*</Decorator>\r?\n') (
    '        <!-- VCCC-LoadingScreens: the usual (cycling-picture) loading screens play the welcome video full-window, looping -->' + $nl +
    '        <Decorator x:Name="A_CyclingLoadingBackgrounds" Visibility="Collapsed" ClipToBounds="True">' + $nl +
    '            <Grid>' + $nl +
    '                <MediaElement Stretch="UniformToFill" Loop="True" Source="game:/Media/UI/Videos/' + $Slot + '.bk2" />' + $nl +
    (New-TipsXaml $Tips $nl) +
    '            </Grid>' + $nl +
    '        </Decorator>' + $nl)
if (-not $ShowStats) {
    # hidden with Opacity, not removed: the scene's storyboards switch its Visibility by name,
    # and they'd have nothing to point at
    $t = Edit-Exact $t '<Control x:Name="A_Stats" Style="{StaticResource A_Style_Control_Loading_StatsDisplay}" Visibility="Collapsed" DataContext="{Binding Stats}"/>' '<Control x:Name="A_Stats" Style="{StaticResource A_Style_Control_Loading_StatsDisplay}" Visibility="Collapsed" Opacity="0" DataContext="{Binding Stats}"/> <!-- VCCC-LoadingScreens: stat blurbs hidden (-ShowStats brings them back) -->'
}
Save-GameText $out $out $t
"Built $out (normal loads play $Slot$(if ($Website) { ", website $Website" }))"
