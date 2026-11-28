<#
  The shared engine behind every installer window: VML (Install-Gui.ps1) and the extra looks (ViBECiTY =
  Install-Retro.ps1, NiGHTDRiVE = Install-NightDrive.ps1). A window can set $StateOffColour, $LinearAnims and $KeepTitle before
  dot-sourcing it to keep its own look.
  Dot-source it after the window is built: it expects $Root, $Menu, $Pass, $VmlName, $win and the window's
  -SelfTestPng / -TestKeys params to exist. Everything that touches the game goes through Mod-Menu.ps1's
  non-interactive modes, exactly like the normal window (Install-Gui.ps1).

  Each window supplies its own look through these functions (the core calls them, PowerShell finds them
  when they run): Add-Log, Clear-Log, Show-Log, Set-Busy, Show-Confirm, Show-Toast, Update-Buttons,
  On-Data (fresh list in hand), On-Selection (picks changed by a profile), On-PreviewChanged.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
#>

# a child powershell run whose output lines land in a queue; a timer drains it (same class as Install-Gui)
if (-not ('VibeChild' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Collections.Concurrent;
using System.Diagnostics;
using System.Text;
public class VibeChild {
    public ConcurrentQueue<string> Lines = new ConcurrentQueue<string>();
    public Process P;
    public VibeChild(string file, string args) {
        var psi = new ProcessStartInfo(file, args);
        psi.UseShellExecute = false; psi.CreateNoWindow = true;
        psi.RedirectStandardOutput = true; psi.RedirectStandardError = true;
        psi.StandardOutputEncoding = Encoding.UTF8; psi.StandardErrorEncoding = Encoding.UTF8;
        P = new Process(); P.StartInfo = psi;
        P.OutputDataReceived += (s, e) => { if (e.Data != null) Lines.Enqueue(e.Data); };
        P.ErrorDataReceived += (s, e) => { if (e.Data != null) Lines.Enqueue(e.Data); };
        P.Start(); P.BeginOutputReadLine(); P.BeginErrorReadLine();
    }
    public bool Finished { get { if (!P.HasExited) return false; P.WaitForExit(); return true; } }
    public int Code { get { return P.ExitCode; } }
}
'@
}

$S = @{ Data = $null; Text = @{}; Sel = @{}; Pick = @{}; Theme = $null; Child = $null; OnDone = $null; Out = $null; Celebrate = $false; JobLines = $null; CloseOnSuccess = $false
        SetPending = [ordered]@{}; Confirm = $null; DoneClose = $false; Player = $null; Muted = $false; Busy = $false; ProfileIdx = 0; Previews = $false
        LogLines = (New-Object System.Collections.ArrayList); TunePath = $null }
# one music switch for all the extra looks, and the previews switch shared with the normal window
$PrefsFile = Join-Path $Root 'backups\retro.json'
# music on/off is kept per loader (muting one window's song no longer silences the others)
try { $mp = Get-Content -LiteralPath $PrefsFile -Raw | ConvertFrom-Json; if ($mp.looks -and $null -ne $mp.looks.$VmlName) { $S.Muted = [bool]$mp.looks.$VmlName } } catch { }
$UiPrefs = Join-Path $Root 'backups\ui.json'
$PreviewDir = Join-Path $Root 'previews'
try { $S.Previews = [bool](Get-Content -LiteralPath $UiPrefs -Raw | ConvertFrom-Json).previews } catch { }

# the tests never put a window on screen: the content comes out of the window and gets laid out on its own
$S0Headless = [bool]($SelfTestPng -or $TestKeys)
function Use-Headless([double]$W, [double]$H) {
    $vb = $win.Content
    $win.Content = $null
    # what the window passed down (font, colour, text mode) goes on the content itself
    [Windows.Documents.TextElement]::SetFontFamily($vb, $win.FontFamily)
    [Windows.Documents.TextElement]::SetFontSize($vb, $win.FontSize)
    [Windows.Documents.TextElement]::SetFontWeight($vb, $win.FontWeight)
    [Windows.Documents.TextElement]::SetForeground($vb, $win.Foreground)
    [Windows.Media.TextOptions]::SetTextFormattingMode($vb, [Windows.Media.TextOptions]::GetTextFormattingMode($win))
    [Windows.Media.TextOptions]::SetTextRenderingMode($vb, [Windows.Media.TextOptions]::GetTextRenderingMode($win))
    $vb.Resources.MergedDictionaries.Add($win.Resources)
    $vb.Measure((New-Object Windows.Size $W, $H))
    $vb.Arrange((New-Object Windows.Rect 0, 0, $W, $H))
    $vb.UpdateLayout()
    $vb
}
function Close-Window {
    if ($S0Headless) { [Windows.Threading.Dispatcher]::CurrentDispatcher.InvokeShutdown() } else { $win.Close() }
}
function Save-Png($Element, [int]$W, [int]$H, [string]$Path) {
    [Windows.Threading.Dispatcher]::CurrentDispatcher.Invoke([Action] {}, [Windows.Threading.DispatcherPriority]::ApplicationIdle)
    $Element.UpdateLayout()
    $bmp = New-Object Windows.Media.Imaging.RenderTargetBitmap $W, $H, 96, 96, ([Windows.Media.PixelFormats]::Pbgra32)
    $bmp.Render($Element)
    $enc = New-Object Windows.Media.Imaging.PngBitmapEncoder
    $enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($bmp))
    $fs = [IO.File]::Create($Path); $enc.Save($fs); $fs.Close()
}

function T([string]$Key) {
    $txt = $S.Text[$Key]   # (not $s: PowerShell names ignore case, so $s would be $S)
    if ($null -eq $txt -and -not ($S.Text -and $S.Text.Count)) {
        # the text table arrives with the mod list; until then say it plainly ('gui_remove_all' -> 'Remove all'), not the key
        $w = ($Key -replace '^(gui|retro|look|panel)_', '' -replace '_n$', '' -replace '_', ' ').Trim()
        if ($w) { return $w.Substring(0, 1).ToUpper() + $w.Substring(1) }
        return $Key
    }
    if ($null -eq $txt) { return $Key }
    if ($args.Count) { try { return ($txt -f $args) } catch { return $txt } }
    $txt
}
function Brush([string]$Hex) { New-Object Windows.Media.SolidColorBrush ([Windows.Media.ColorConverter]::ConvertFromString($Hex)) }
# keyframe animation: steps by default (the pixel looks), smooth when the window set $LinearAnims (VML)
function New-Anim([double[]]$Values, [double[]]$Times) {
    $a = New-Object Windows.Media.Animation.DoubleAnimationUsingKeyFrames
    for ($i = 0; $i -lt $Values.Count; $i++) {
        $at = [Windows.Media.Animation.KeyTime]::FromTimeSpan([TimeSpan]::FromSeconds($Times[$i]))
        $k = if ($LinearAnims) { New-Object Windows.Media.Animation.LinearDoubleKeyFrame $Values[$i], $at } else { New-Object Windows.Media.Animation.DiscreteDoubleKeyFrame $Values[$i], $at }
        [void]$a.KeyFrames.Add($k)
    }
    $a
}
# always this casing: ViBECHECK MOD LOADER (VML) v<version> (build <n>) (the (VML) teaches the short name); version from the VERSION file, build = commit count
# 'v6.0 (build 656)' for the line under the loading bar, ready before the mod list comes in (VERSION + commit count,
# like Mod-Menu's; no Git = no build number). Worked out once.
function Get-VersionLine {
    if ($null -ne $S.VersionLine) { return $S.VersionLine }
    $root = Split-Path $PSScriptRoot -Parent
    $v = ''; $b = ''
    try { $v = ([IO.File]::ReadAllText((Join-Path $root 'VERSION'))).Trim() } catch { }
    if (Test-Path -LiteralPath (Join-Path $root '.git')) { try { $b = "$(& git -C $root rev-list --count HEAD 2>$null)".Trim() } catch { } }
    $S.VersionLine = $(if ($v) { 'v' + $v } else { '' }) + $(if ($b -match '^\d+$') { " (build $b)" } else { '' })
    $S.VersionLine
}
# the busy screen's words from Mod-Menu: 'hint' = why it takes a while, 'status' = the step it's on right now
function Set-BusyLine([string]$Kind, [string]$Text) {
    $el = if ($Kind -eq 'hint') { $ui.BusyHint } else { $ui.BusyStep }
    if (-not $el) { return }
    $el.Text = $Text
    $el.Visibility = if ($Text) { 'Visible' } else { 'Collapsed' }
}
# shows or hides the version line (every window's busy screen calls this); a new or finished job starts with no step
function Set-BusyVersion([bool]$On) {
    Set-BusyLine 'status' ''
    if (-not $ui.BusyVer) { return }
    $t = if ($On) { Get-VersionLine } else { '' }
    $ui.BusyVer.Text = $t
    $ui.BusyVer.Visibility = if ($t) { 'Visible' } else { 'Collapsed' }
}
function Get-LoaderName {
    $t = 'ViBECHECK MOD LOADER (VML) v' + [string]$S.Data.version
    if ($S.Data.build) { $t += ' (build ' + $S.Data.build + ')' }
    $t
}
# the creators some of these mods grew out of (same names as the README)
$Creators = 'HUUSTL3R, Extressado, MikeSaito, Bigdaddy2I42, TheBlackHand666, TigerHix, MadMERCY, RevoluSound Team'   # until the README's table is read (below)
# what a finished job shows: ViBECHECK in big block letters, built here from a 5x7 pixel font out of the block
# characters (two pixel rows per text line, each pixel two characters wide), with a gradient shimmering through it
# a drag bar that sets a panel's height (the log box in every window). -Up: the bar sits above the panel, so dragging up
# makes it taller. $GetMax gives the most room there is right now.
function New-LogGrip($Panel, [double]$Min, [scriptblock]$GetMax, [switch]$Up, [string]$Line = '#55FFFFFF') {
    $xaml = '<Thumb xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" Height="12" Cursor="SizeNS" Focusable="False" ToolTip="Drag to resize the log">' +
        '<Thumb.Template><ControlTemplate TargetType="Thumb"><Border Background="Transparent">' +
        '<Border Width="46" Height="4" CornerRadius="2" Background="' + $Line + '" HorizontalAlignment="Center" VerticalAlignment="Center"/>' +
        '</Border></ControlTemplate></Thumb.Template></Thumb>'
    $g = [Windows.Markup.XamlReader]::Parse($xaml)
    $g.Tag = @{ Panel = $Panel; Min = $Min; GetMax = $GetMax; Up = [bool]$Up }
    $g.Add_DragDelta({
        param($sender, $e)
        $t = $sender.Tag; $p = $t.Panel
        $h = if ([double]::IsNaN($p.Height)) { $p.ActualHeight } else { $p.Height }
        $h += if ($t.Up) { -$e.VerticalChange } else { $e.VerticalChange }
        $max = [Math]::Max($t.Min, [double](& $t.GetMax))
        $p.Height = [Math]::Max($t.Min, [Math]::Min($max, $h))
    })
    $g
}
function Get-BlockArt([string]$Text) {
    $font = @{
        'V' = '#...#|#...#|#...#|#...#|#...#|.#.#.|..#..'; 'i' = '.#.|...|##.|.#.|.#.|.#.|###'
        'B' = '####.|#...#|#...#|####.|#...#|#...#|####.'; 'E' = '#####|#....|#....|####.|#....|#....|#####'
        'C' = '.###.|#...#|#....|#....|#....|#...#|.###.'; 'H' = '#...#|#...#|#...#|#####|#...#|#...#|#...#'
        'K' = '#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#'
    }
    $rows = @('', '', '', '', '', '', '', '')   # 7 rows of pixels and a blank one, so they pair up
    foreach ($ch in $Text.ToCharArray()) {
        $g = $font[[string]$ch]; if (-not $g) { $g = $font[([string]$ch).ToUpper()] }; if (-not $g) { continue }
        $r = $g.Split('|')
        for ($y = 0; $y -lt 8; $y++) { $rows[$y] += $(if ($y -lt 7) { $r[$y] } else { '.' * $r[0].Length }) + '.' }
    }
    $full = [string][char]0x2588; $top = [string][char]0x2580; $low = [string][char]0x2584
    $out = New-Object Text.StringBuilder
    for ($y = 0; $y -lt 8; $y += 2) {
        $a = $rows[$y]; $b = $rows[$y + 1]
        for ($x = 0; $x -lt $a.Length; $x++) {
            $u = $a[$x] -eq '#'; $d = $b[$x] -eq '#'
            $c = if ($u -and $d) { $full } elseif ($u) { $top } elseif ($d) { $low } else { ' ' }
            [void]$out.Append($c + $c)
        }
        if ($y -lt 6) { [void]$out.Append("`n") }
    }
    $out.ToString()
}
$DoneArt = Get-BlockArt 'ViBECHECK'

# block-letter art from any text, in any script: the words are drawn in a real font, then each pair of pixel rows
# becomes one line of half blocks (one character per pixel, so the letters keep their own shape). The pixel work is C#
# (a PowerShell loop over every pixel froze the window for seconds a word)
if (-not ('VmlTextArt' -as [type])) {
    $refs = @([Windows.Window].Assembly.Location, [Windows.Media.Brush].Assembly.Location, [Windows.DependencyObject].Assembly.Location, [System.Xaml.XamlSchemaContext].Assembly.Location)
    Add-Type -ReferencedAssemblies $refs -IgnoreWarnings -TypeDefinition @"
using System; using System.Text; using System.Globalization; using System.Windows; using System.Windows.Media; using System.Windows.Media.Imaging;
public static class VmlTextArt {
    public static string Render(string text, string font, double px) {
        var tf = new Typeface(new FontFamily(font + ", Segoe UI"), FontStyles.Normal, FontWeights.Black, FontStretches.Normal);
        var ft = new FormattedText(text, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, tf, px, Brushes.Black, 1.0);
        int w = (int)Math.Ceiling(ft.WidthIncludingTrailingWhitespace) + 2, h = (int)Math.Ceiling(ft.Height) + 2;
        var dv = new DrawingVisual(); using (var dc = dv.RenderOpen()) dc.DrawText(ft, new Point(1, 1));
        var bmp = new RenderTargetBitmap(w, h, 96, 96, PixelFormats.Pbgra32); bmp.Render(dv);
        var buf = new byte[w * h * 4]; bmp.CopyPixels(buf, w * 4, 0);
        Func<int, int, bool> on = (x, y) => y < h && buf[(y * w + x) * 4 + 3] > 110;
        int x0 = w, x1 = -1, y0 = h, y1 = -1;
        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) if (on(x, y)) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
        if (x1 < 0) return text;
        var sb = new StringBuilder();
        for (int y = y0; y <= y1; y += 2) {
            for (int x = x0; x <= x1; x++) { bool u = on(x, y), d = y + 1 <= y1 && on(x, y + 1); sb.Append(u && d ? '\u2588' : (u ? '\u2580' : (d ? '\u2584' : ' '))); }
            if (y + 2 <= y1) sb.Append('\n');
        }
        return sb.ToString();
    }
}
"@
}
function Get-TextArt([string]$Text, [string]$Font = 'Arial Black', [double]$Size = 15) { [VmlTextArt]::Render($Text, $Font, $Size) }
# the shimmer: the window's colours slide through the letters, with a bright sheen riding along
$ArtColors = '#FF2BD6', '#A66BFF', '#3FE0D0'
function Start-ArtShimmer($TextBlock) {
    $g = New-Object Windows.Media.LinearGradientBrush; $g.StartPoint = New-Object Windows.Point 0, 0; $g.EndPoint = New-Object Windows.Point 1, 0
    $g.SpreadMethod = 'Repeat'
    $cols = @($ArtColors) + @($ArtColors[0]); $n = $cols.Count - 1
    for ($i = 0; $i -le $n; $i++) { [void]$g.GradientStops.Add((New-Object Windows.Media.GradientStop ([Windows.Media.ColorConverter]::ConvertFromString($cols[$i])), ($i / $n * 0.9))) }
    [void]$g.GradientStops.Insert(1, (New-Object Windows.Media.GradientStop ([Windows.Media.Colors]::White), 0.06))
    $mv = New-Object Windows.Media.TranslateTransform; $g.RelativeTransform = $mv
    $TextBlock.Foreground = $g
    $a = New-Object Windows.Media.Animation.DoubleAnimation 0, 1, ([Windows.Duration][TimeSpan]::FromSeconds(2.4))
    $a.RepeatBehavior = [Windows.Media.Animation.RepeatBehavior]::Forever
    $mv.BeginAnimation([Windows.Media.TranslateTransform]::XProperty, $a)
}

# ---- music: our own little tune on loop, quiet; tools\make_retro_tune.py builds it the first time ----
function Save-Prefs {
    if ($S0Headless) { return }
    try {
        New-Item -ItemType Directory -Force (Split-Path $PrefsFile) | Out-Null
        $looks = [ordered]@{}
        try { $old = Get-Content -LiteralPath $PrefsFile -Raw | ConvertFrom-Json; if ($old.looks) { foreach ($pp in $old.looks.PSObject.Properties) { $looks[$pp.Name] = [bool]$pp.Value } } } catch { }
        $looks[[string]$VmlName] = [bool]$S.Muted
        [IO.File]::WriteAllText($PrefsFile, (@{ looks = $looks } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
    } catch { }
}
# every song fades in over 5 s at the start (and again after each loop and after un-muting) and out over the last
# 5 s before it loops; closing the window fades it out quickly (Wait-MusicFade). The songs are all matched to about
# -16 LUFS, so 0.11 is the same steady, quiet level in every look. A look's own song can come with cues
# (scripts\music_<look>.json from tools\make_music_cues.py): "start" = where it begins and loops back to (Retro's
# fades in right before the vocals), plus beat cues the window can dance to (On-MusicStarted hands it the player).
$MusicVolume = 0.11
$MusicFade = 5.0
$S.FadeInAt = [DateTime]::Now
$S.MusicStart = 0.0
$S.MusicCues = $null
# render priority: a busy scene (NiGHTDRiVE draws a lot every frame) starved the default-priority timer, and the
# volume never came up from zero
$fadeTimer = New-Object Windows.Threading.DispatcherTimer ([Windows.Threading.DispatcherPriority]::Render)
$fadeTimer.Interval = [TimeSpan]::FromMilliseconds(50)
$fadeTimer.Add_Tick({ if ($S.Player) { $S.Player.Volume = $MusicVolume * (Get-MusicGain) } })
function Get-MusicGain {
    $p = $S.Player
    $pos = $p.Position.TotalSeconds
    $g = [Math]::Min(1.0, [Math]::Min($pos - $S.MusicStart, ([DateTime]::Now - $S.FadeInAt).TotalSeconds) / $MusicFade)
    if ($p.NaturalDuration.HasTimeSpan) {
        $dur = $p.NaturalDuration.TimeSpan.TotalSeconds
        if ($dur -gt 2 * $MusicFade) { $g = [Math]::Min($g, ($dur - $pos) / $MusicFade) }
    }
    [Math]::Max(0.0, $g)
}
# after the window closes (call it right after ShowDialog): a quick fade, then the player is stopped for good. The
# fade runs on a timer inside a dispatcher frame, because the player only takes volume changes and Stop() while the
# dispatcher runs (a plain sleep loop left the music going until the process ended)
function Wait-MusicFade {
    $p = $S.Player
    if (-not $p) { return }
    $fadeTimer.Stop()
    $S.CloseFrom = $p.Volume
    $S.CloseAt = [DateTime]::Now
    $S.CloseFrame = New-Object Windows.Threading.DispatcherFrame
    # normal priority: a window's endless animations keep the render clock busy after it closes, and a background-priority
    # timer never got a turn (a window's music played on until the process was killed)
    $ct = New-Object Windows.Threading.DispatcherTimer ([Windows.Threading.DispatcherPriority]::Normal)
    $ct.Interval = [TimeSpan]::FromMilliseconds(30)
    $ct.Add_Tick({
        $f = ([DateTime]::Now - $S.CloseAt).TotalSeconds / 0.8
        if ($S.Muted -or $f -ge 1) { $S.Player.Volume = 0; $S.Player.Stop(); $S.Player.Close(); $this.Stop(); $S.CloseFrame.Continue = $false }
        else { $S.Player.Volume = $S.CloseFrom * (1 - $f) }
    })
    $ct.Start()
    [Windows.Threading.Dispatcher]::PushFrame($S.CloseFrame)
    $S.Player = $null
}
function Start-Music {
    if ($S0Headless -or $S.Player -or -not $S.TunePath -or -not (Test-Path -LiteralPath $S.TunePath)) { return }
    $p = New-Object Windows.Media.MediaPlayer
    $p.Volume = 0
    $S.FadeInAt = [DateTime]::Now
    $fadeTimer.Start()
    if ($S.MusicStart -gt 0) { $p.Add_MediaOpened({ $S.Player.Position = [TimeSpan]::FromSeconds($S.MusicStart) }) }
    $p.Add_MediaEnded({ $S.Player.Position = [TimeSpan]::FromSeconds($S.MusicStart); $S.Player.Play() })
    $p.Add_MediaFailed({ param($sender, $e) Add-Log ('Music: ' + $e.ErrorException.Message) })
    $p.Open([Uri]$S.TunePath)
    $S.Player = $p
    if (-not $S.Muted) { $p.Play() }
    if (Get-Command On-MusicStarted -ErrorAction SilentlyContinue) { On-MusicStarted }
}
# the big button on the checking-mods screen: one click and every installer window stays quiet
function Get-NoMusicLabel { $t = T 'gui_music_disable'; if ($t -eq 'gui_music_disable') { 'Disable music' } else { $t } }
function Disable-Music { if (-not $S.Muted) { Switch-Music } }
function Switch-Music {
    $S.Muted = -not $S.Muted
    Save-Prefs
    if ($S.Player) { if ($S.Muted) { $S.Player.Pause() } else { $S.FadeInAt = [DateTime]::Now; $S.Player.Volume = 0; $S.Player.Play() } }
    Update-Buttons
}
$tuneTimer = New-Object Windows.Threading.DispatcherTimer
$tuneTimer.Interval = [TimeSpan]::FromMilliseconds(300)
$tuneTimer.Add_Tick({
    if (-not $S.TuneBuild -or -not $S.TuneBuild.Finished) { return }
    $tuneTimer.Stop()
    if ($S.TuneBuild.Code -eq 0) { Start-Music } else { $l = $null; while ($S.TuneBuild.Lines.TryDequeue([ref]$l)) { [void]$S.LogLines.Add($l) } }
    $S.TuneBuild = $null
})
function Initialize-Music([string]$Path, [string]$Style = 'retro') {
    # your own songs win (local, gitignored): this look's scripts\music_<look>.mp3 first, else scripts\vml_music.mp3
    foreach ($mine in @((Join-Path $PSScriptRoot "music_$VmlName.mp3"), (Join-Path $PSScriptRoot 'vml_music.mp3'))) {
        if (Test-Path -LiteralPath $mine) { $Path = $mine; break }
    }
    $cueFile = [IO.Path]::ChangeExtension($Path, '.json')
    if ($Path -like '*.mp3' -and (Test-Path -LiteralPath $cueFile)) {
        try { $S.MusicCues = Get-Content -LiteralPath $cueFile -Raw | ConvertFrom-Json; $S.MusicStart = [double]$S.MusicCues.start } catch { $S.MusicCues = $null }
    }
    $S.TunePath = $Path
    if ($S0Headless) { return }
    if (Test-Path -LiteralPath $Path) { Start-Music; return }
    # no tune yet: build it in the background (needs Python + numpy); no Python = no music, nothing else changes
    try { $S.TuneBuild = New-Object VibeChild 'python', ("-I `"" + (Join-Path $Root 'tools\make_retro_tune.py') + "`" --style $Style --out `"$Path`""); $tuneTimer.Start() } catch { }
}

# ---- mod data (the same rules as the normal window) ----
if (-not $StateOffColour) { $StateOffColour = '#5A5F66' }   # the dot of a mod that isn't installed (VML's is darker)
function Get-StateColour($m) {
    if (-not $m) { return $StateOffColour }
    switch ($m.state) { 'installed' { '#E9EBEE' } 'broken' { if ($m.updateOnly) { '#4FC3F7' } else { '#FFB020' } } default { $StateOffColour } }
}
function Get-StateText($m) {
    if (-not $m) { return (T 'gui_not_installed') }
    switch ($m.state) { 'installed' { T 'gui_installed' } 'broken' { if ($m.updateOnly) { T 'gui_update' } else { T 'gui_broken' } } default { T 'gui_not_installed' } }
}
function Get-Groups {
    $groups = [ordered]@{}
    foreach ($m in $S.Data.mods) {
        if (-not $groups.Contains($m.group)) { $groups[$m.group] = New-Object System.Collections.ArrayList }
        [void]$groups[$m.group].Add($m)
    }
    $groups
}
function Get-Installed($members) { @($members | Where-Object { $_.state -ne 'available' })[0] }
function Get-Nice([string]$s) {
    if ($s.Contains(' ')) { return $s.Trim() }
    $s = $s -replace '^VCCC-', ''
    $s = $s -creplace '([a-z])([A-Z])', '$1 $2'
    $s = $s -creplace '([A-Z]+)([A-Z][a-z])', '$1 $2'
    ($s -replace '-', ' ').Trim()
}
function Get-ShortTitle($m, $base) {
    if ($base -and $m.name -eq $base.name) { if ($m.optionLabel) { return $m.optionLabel } return (T 'gui_standard') }
    if ($m.optionLabel) { return $m.optionLabel }
    if ($base -and $m.title.StartsWith($base.title + '-')) { return (Get-Nice $m.title.Substring($base.title.Length + 1)) }
    Get-Nice $m.title
}
function Get-ThemeName([string]$name) { $season = @{ 'mexico' = 'Summer'; 'golden-hour' = 'Autumn'; 'snowline' = 'Winter'; 'sakura' = 'Spring' }[$name]; if ($season) { return $season }; (($name -split '-') | ForEach-Object { if ($_) { $_.Substring(0, 1).ToUpper() + $_.Substring(1) } }) -join ' ' }
function Set-RowSelection([string]$Key, [bool]$Themes, [string]$Base) {
    if ($Themes) { $S.Sel[$Key] = 'VCCC-LoadingScreens'; if ($S.Pick[$Key]) { $S.Theme = $S.Pick[$Key] } }
    else { $S.Sel[$Key] = if ($S.Pick[$Key]) { $S.Pick[$Key] } elseif ($Base) { $Base } else { $Key } }
}
function Reset-Picks {
    $S.Pick = @{}
    foreach ($g in (Get-Groups).GetEnumerator()) {
        $i = Get-Installed $g.Value
        $base = @($g.Value | Where-Object { $_.name -eq $g.Key })[0]
        # a retired version that's still installed points at the base, so Apply switches you over to it
        $S.Pick[$g.Key] = if ($i -and -not ($i.retired -and $base -and -not $base.retired)) { $i.name } elseif ($base) { $base.name } else { $g.Value[0].name }
    }
    if ($S.Data.theme) { $S.Pick['VCCC-LoadingScreens'] = [string]$S.Data.theme }
}
function Test-ThemeChange { [bool]($S.Sel['VCCC-LoadingScreens'] -and $S.Theme -and $S.Theme -ne $S.Data.theme) }
function Count-Changes {
    $n = 0
    foreach ($g in (Get-Groups).GetEnumerator()) {
        $inst = Get-Installed $g.Value
        $have = if ($inst) { $inst.name } else { $null }
        if ($S.Sel[$g.Key] -ne $have) { $n++ }
    }
    if (Test-ThemeChange) { $n++ }
    $n + $S.SetPending.Count
}
function Get-Tip($m) {
    $t = $m.description
    if ($m.hint) { $t += '  > ' + $m.hint }
    ($t -replace '\s*[\r\n]+\s*', ' ')
}
# the long version (hover tips and the preview card): summary, the hint, then the details
function Get-FullTip($m) {
    $t = $m.description
    if ($m.hint) { $t += "`n> " + $m.hint }
    if ($m.details) { $t += "`n`n" + $m.details }
    $t
}
# one row per mod group: Key, Members, Base, Themes, Options (Tag/Label/Mod). Two groups in every window: the base mods
# (a plain on/off switch) first, then the mods with options (versions or themes); inside each, the old category order
$Categories = 'menus', 'map', 'look', 'sound', 'startup', ''
$Groups2 = 'base', 'options'
function Get-CategoryTitle([string]$Cat) { T ('gui_cat_' + $(if ($Cat) { $Cat } else { 'other' })) }
function Get-ModRows {
    $groups = Get-Groups
    $rows = @()
    foreach ($cat in $Categories) {
        $mine = @($groups.GetEnumerator() | Where-Object { $b = @($_.Value | Where-Object { -not $_.variantOf })[0]; if (-not $b) { $b = $_.Value[0] }; ($b.category -eq $cat) -or ($cat -eq '' -and $Categories -notcontains $b.category) })
        foreach ($g in $mine) {
            $members = @($g.Value)
            $base = @($members | Where-Object { $_.name -eq $g.Key })[0]
            if (-not $base) { $base = $members[0] }
            $ordered = @($base) + @($members | Where-Object { $_.name -ne $base.name })
            $themes = [bool]($g.Key -eq 'VCCC-LoadingScreens' -and @($S.Data.themes).Count)
            $opts = @()
            if ($themes) { foreach ($th in @($S.Data.themes)) { $opts += @{ Tag = [string]$th; Label = Get-ThemeName $th } } }
            elseif ($members.Count -gt 1) {
                foreach ($m in $ordered) {
                    if ($m.retired -and $m.state -eq 'available') { continue }
                    $label = Get-ShortTitle $m $base
                    if ($m.experimental) { $label += ' (' + (T 'gui_experimental') + ')' }
                    if ($m.retired) { $label += ' (' + (T 'tag_retired') + ')' }
                    $opts += @{ Tag = $m.name; Label = $label; Mod = $m }
                }
            }
            $rows += @{ Kind = 'mod'; Category = $cat; Key = $g.Key; Members = $members; Base = $base; Themes = $themes; Options = $opts }
        }
    }
    foreach ($r in $rows) { $r.Category = if ($r.Themes -or $r.Options.Count -gt 1) { 'options' } else { 'base' } }
    @($rows | Where-Object { $_.Category -eq 'base' }) + @($rows | Where-Object { $_.Category -eq 'options' })
}
# what Apply would do to a row ('' = nothing), and the mod whose text describes the row right now
function Get-RowChange($r) {
    $inst = Get-Installed $r.Members
    $have = if ($inst) { $inst.name } else { $null }
    $want = $S.Sel[$r.Key]
    if ($want -ne $have) { if (-not $have) { return (T 'plan_install') } elseif (-not $want) { return (T 'plan_remove') } else { return (T 'plan_switch') } }
    if ($r.Themes -and $want -and $S.Theme -and $S.Theme -ne $S.Data.theme) { return (T 'gui_theme') }
    ''
}
function Get-RowMod($r) {
    $m = $r.Base
    if ($r.Options.Count -gt 1 -and -not $r.Themes) { $o = @($r.Options | Where-Object { $_.Tag -eq $S.Pick[$r.Key] })[0]; if ($o) { $m = $o.Mod } }
    $m
}
# a row's switch and its version pick (the pick is remembered while the switch is off)
function Set-RowOn($r, [bool]$On) { if ($On) { Set-RowSelection $r.Key $r.Themes $r.Base.name } else { $S.Sel[$r.Key] = $null } }
function Set-RowPick($r, [string]$Tag) {
    $S.Pick[$r.Key] = $Tag
    if ($r.Themes -and $S.Sel[$r.Key]) { $S.Theme = $Tag }
    if ($S.Sel[$r.Key]) { Set-RowSelection $r.Key $r.Themes $r.Base.name }
}


# ---- credits: the creators whose public mods ours grew out of. The README's Credits table is the one list (creator,
# their mod, its Nexus page); the card rolls it like the end of a film, and a click on a name opens their page ----
function Get-Credits {
    $f = Join-Path $Root 'README.md'; $out = @()
    if (-not (Test-Path -LiteralPath $f)) { return $out }
    $in = $false
    foreach ($l in [IO.File]::ReadAllLines($f)) {
        if ($l -match '^## Credits') { $in = $true; continue }
        if ($in -and $l -match '^## ') { break }
        if ($in -and $l -match '^\|\s*(?<mine>[^|]+?)\s*\|\s*\[(?<mod>[^\]]+)\]\((?<url>https?://[^)]+)\)[^|]*\|\s*(?<by>[^|]+?)\s*\|') {
            $out += [pscustomobject]@{ By = $Matches.by; Mod = $Matches.mod; Url = $Matches.url }
        }
    }
    $out
}
$CreditList = @(Get-Credits)
if ($CreditList.Count) { $Creators = (@($CreditList | ForEach-Object { $_.By } | Select-Object -Unique) -join ', ') }
function New-CreditsCard {
    $x = @"
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        WindowStyle="None" AllowsTransparency="True" Background="Transparent" SizeToContent="WidthAndHeight" ResizeMode="NoResize"
        ShowInTaskbar="False" WindowStartupLocation="CenterOwner" FontFamily="Segoe UI" FontSize="13" Foreground="#E9EBEE">
  <Grid x:Name="Root" Margin="18">
    <Border CornerRadius="10" Background="#FC07070E" BorderThickness="1.5" Width="560">
      <Border.BorderBrush>
        <LinearGradientBrush StartPoint="0,0" EndPoint="1,1">
          <GradientStop Color="#FF2BD6" Offset="0"/><GradientStop Color="#A66BFF" Offset="0.5"/><GradientStop Color="#3FE0D0" Offset="1"/>
        </LinearGradientBrush>
      </Border.BorderBrush>
      <Border.Effect><DropShadowEffect Color="#C84BE8" BlurRadius="30" ShadowDepth="0" Opacity="0.6"/></Border.Effect>
      <Grid Margin="28,22,28,18">
        <Grid.RowDefinitions><RowDefinition Height="Auto"/><RowDefinition Height="Auto"/><RowDefinition Height="Auto"/><RowDefinition Height="Auto"/></Grid.RowDefinitions>
        <StackPanel HorizontalAlignment="Center">
          <TextBlock Text="R E S P E C T &#160; T O" FontFamily="Consolas" FontSize="13" FontWeight="Bold" Foreground="#9AA3B5" HorizontalAlignment="Center"/>
          <TextBlock Text="THE CREATORS" FontFamily="Arial Black" FontStyle="Italic" FontSize="42" HorizontalAlignment="Center" Margin="0,-2,0,0">
            <TextBlock.Foreground>
              <LinearGradientBrush x:Name="Sweep" StartPoint="0,0" EndPoint="1,0" SpreadMethod="Repeat">
                <LinearGradientBrush.RelativeTransform><TranslateTransform x:Name="SweepMove"/></LinearGradientBrush.RelativeTransform>
                <GradientStop Color="#4D8BFF" Offset="0"/><GradientStop Color="#9B5CFF" Offset="0.25"/><GradientStop Color="#FF4FD8" Offset="0.5"/>
                <GradientStop Color="#2FE6D0" Offset="0.75"/><GradientStop Color="#4D8BFF" Offset="1"/>
              </LinearGradientBrush>
            </TextBlock.Foreground>
            <TextBlock.Effect><DropShadowEffect Color="#FF2BD6" BlurRadius="14" ShadowDepth="0" Opacity="0.55"/></TextBlock.Effect>
          </TextBlock>
        </StackPanel>
        <TextBlock x:Name="Sub" Grid.Row="1" TextWrapping="Wrap" TextAlignment="Center" Foreground="#AEB6C6" Margin="10,8,10,14"/>
        <Grid x:Name="RollBox" Grid.Row="2" Height="320" ClipToBounds="True" Background="Transparent">
          <Grid.OpacityMask>
            <LinearGradientBrush StartPoint="0,0" EndPoint="0,1">
              <GradientStop Color="#00000000" Offset="0"/><GradientStop Color="#FF000000" Offset="0.14"/>
              <GradientStop Color="#FF000000" Offset="0.86"/><GradientStop Color="#00000000" Offset="1"/>
            </LinearGradientBrush>
          </Grid.OpacityMask>
          <!-- on a canvas, so the whole list draws (a panel would clip it to the box's height and the roll would run dry) -->
          <Canvas><StackPanel x:Name="Roll" Width="501"><StackPanel.RenderTransform><TranslateTransform x:Name="RollMove"/></StackPanel.RenderTransform></StackPanel></Canvas>
        </Grid>
        <DockPanel Grid.Row="3" Margin="0,14,0,0">
          <Button x:Name="Close" DockPanel.Dock="Right" Padding="16,5" Background="#1C1533" Foreground="#E9EBEE" BorderBrush="#5A4A99" Cursor="Hand"/>
          <TextBlock x:Name="Hint" Foreground="#6E7686" FontSize="11.5" VerticalAlignment="Center" TextWrapping="Wrap" Margin="0,0,12,0"/>
        </DockPanel>
      </Grid>
    </Border>
    <Canvas x:Name="Stars" IsHitTestVisible="False"/>
  </Grid>
</Window>
"@
    $w = [Windows.Markup.XamlReader]::Parse($x)
    $c = @{ Win = $w }
    foreach ($n in 'Root', 'Sweep', 'SweepMove', 'Sub', 'RollBox', 'Roll', 'RollMove', 'Close', 'Hint', 'Stars') { $c[$n] = $w.FindName($n) }
    # English until the language table has loaded (or if a file lacks the line)
    $en = @{ credits_sub = "Some of our mods grew out of these creators' public work. Go show them love on Nexus."; credits_hint = 'Click a name to open their page. Hover to hold the roll. Esc closes.'; credits_close = 'Close' }
    foreach ($k in @($en.Keys)) { if ($S.Text -and $S.Text[$k]) { $en[$k] = [string]$S.Text[$k] } }
    # the line along the bottom is mine, in my words (the same in every language); how to use the card moves to tooltips
    $c.Sub.Text = $en.credits_sub; $c.Close.Content = $en.credits_close
    $c.Hint.Text = 'welcome to the total forza experience ~ i am but one of many ~'
    $c.Hint.FontStyle = 'Italic'; $c.Hint.FontSize = 13; $c.Hint.Foreground = Brush '#C9A6FF'
    $c.RollBox.ToolTip = $en.credits_hint; $c.Close.ToolTip = $en.credits_hint
    $accent = '#FF4FD8', '#3FE0D0', '#B48CFF', '#FFC93C'
    # two copies of the list, so the roll can loop without a seam
    for ($copy = 0; $copy -lt 2; $copy++) {
        $blk = New-Object Windows.Controls.StackPanel
        $i = 0
        foreach ($e in $CreditList) {
            $one = New-Object Windows.Controls.StackPanel; $one.Margin = New-Object Windows.Thickness 0, 0, 0, 22; $one.HorizontalAlignment = 'Center'
            $nm = New-Object Windows.Controls.TextBlock; $nm.Text = $e.By; $nm.FontSize = 24; $nm.FontWeight = 'Bold'; $nm.Foreground = Brush '#FFFFFF'
            $nm.HorizontalAlignment = 'Center'; $nm.Cursor = 'Hand'; $nm.Tag = $e.Url; $nm.ToolTip = $e.Url
            $nm.Add_MouseEnter({ param($sender) $sender.TextDecorations = [Windows.TextDecorations]::Underline })
            $nm.Add_MouseLeave({ param($sender) $sender.TextDecorations = $null })
            $nm.Add_MouseLeftButtonUp({ param($sender) try { Start-Process ([string]$sender.Tag) } catch { } })
            $md = New-Object Windows.Controls.TextBlock; $md.Text = $e.Mod; $md.FontSize = 13.5; $md.FontWeight = 'SemiBold'; $md.Foreground = Brush $accent[$i % $accent.Count]; $md.HorizontalAlignment = 'Center'; $md.TextAlignment = 'Center'; $md.TextWrapping = 'Wrap'; $md.MaxWidth = 460
            $id = if ($e.Url -match '/mods/(\d+)') { 'nexusmods  #' + $Matches[1] } else { '' }
            $nx = New-Object Windows.Controls.TextBlock; $nx.Text = $id; $nx.FontSize = 11; $nx.FontFamily = New-Object Windows.Media.FontFamily 'Consolas'; $nx.Foreground = Brush '#5E6676'; $nx.HorizontalAlignment = 'Center'
            [void]$one.Children.Add($nm); [void]$one.Children.Add($md); [void]$one.Children.Add($nx)
            [void]$blk.Children.Add($one); $i++
        }
        $blk.Margin = New-Object Windows.Thickness 0, $(if ($copy -eq 0) { 110 } else { 0 }), 0, 110
        [void]$c.Roll.Children.Add($blk)
    }
    # little sparkles round the card's edge
    $spots = @(@(18, 26), @(560, 18), @(600, 140), @(8, 300), @(590, 420), @(40, 520), @(300, 8))
    $k = 0
    foreach ($sp in $spots) {
        $p = New-Object Windows.Shapes.Path
        $p.Data = [Windows.Media.Geometry]::Parse('M0,-9 L1.8,-1.8 L9,0 L1.8,1.8 L0,9 L-1.8,1.8 L-9,0 L-1.8,-1.8 Z')
        $p.Fill = Brush @('#FFFFFF', '#FFC2F1', '#C2F6EF')[$k % 3]
        $sc = New-Object Windows.Media.ScaleTransform 0.2, 0.2; $p.RenderTransform = $sc
        [Windows.Controls.Canvas]::SetLeft($p, $sp[0]); [Windows.Controls.Canvas]::SetTop($p, $sp[1])
        [void]$c.Stars.Children.Add($p)
        $a = New-Object Windows.Media.Animation.DoubleAnimation 0.15, 1.1, ([Windows.Duration][TimeSpan]::FromSeconds(0.9))
        $a.AutoReverse = $true; $a.RepeatBehavior = [Windows.Media.Animation.RepeatBehavior]::Forever; $a.BeginTime = [TimeSpan]::FromSeconds(0.37 * $k)
        $sc.BeginAnimation([Windows.Media.ScaleTransform]::ScaleXProperty, $a); $sc.BeginAnimation([Windows.Media.ScaleTransform]::ScaleYProperty, $a)
        $k++
    }
    $c
}
function Show-Credits {
    if ($S0Headless) { [void]$S.LogLines.Add('credits: ' + (@($CreditList | ForEach-Object { $_.By }) -join ', ')); return }
    if (-not $CreditList.Count) { return }
    $c = New-CreditsCard
    $c.Win.Owner = $win
    # fit the screen: the roll gives up height first (the title, the line under it and Close always show), and the card
    # is kept inside the work area wherever the loader sits
    $wa = [Windows.SystemParameters]::WorkArea
    $c.RollBox.Height = [Math]::Max(120, [Math]::Min(320, $wa.Height - 330))
    $c.Win.Add_Loaded({
        param($sender)
        $sender.MaxHeight = $wa.Height
        if ($sender.Top + $sender.ActualHeight -gt $wa.Bottom) { $sender.Top = $wa.Bottom - $sender.ActualHeight }
        if ($sender.Top -lt $wa.Top) { $sender.Top = $wa.Top }
        if ($sender.Left + $sender.ActualWidth -gt $wa.Right) { $sender.Left = $wa.Right - $sender.ActualWidth }
        if ($sender.Left -lt $wa.Left) { $sender.Left = $wa.Left }
    }.GetNewClosure())
    $c.Close.Add_Click({ $c.Win.Close() }.GetNewClosure())
    $c.Win.Add_KeyDown({ param($sender, $e) if ($e.Key -in 'Escape', 'Return', 'Space', 'C') { $sender.Close() } })
    $c.Win.Add_ContentRendered({
        # the roll: one copy's height every so many seconds, round and round; it holds still while the mouse is on it
        $h = $c.Roll.Children[0].ActualHeight
        if ($h -gt 0) {
            $a = New-Object Windows.Media.Animation.DoubleAnimation 0, (-$h), ([Windows.Duration][TimeSpan]::FromSeconds($h / 26))
            $a.RepeatBehavior = [Windows.Media.Animation.RepeatBehavior]::Forever
            $clock = $a.CreateClock(); $c.RollMove.ApplyAnimationClock([Windows.Media.TranslateTransform]::YProperty, $clock)
            $c.RollBox.Add_MouseEnter({ $clock.Controller.Pause() }.GetNewClosure())
            $c.RollBox.Add_MouseLeave({ $clock.Controller.Resume() }.GetNewClosure())
        }
        $s = New-Object Windows.Media.Animation.DoubleAnimation 0, 1, ([Windows.Duration][TimeSpan]::FromSeconds(5))
        $s.RepeatBehavior = [Windows.Media.Animation.RepeatBehavior]::Forever
        $c.SweepMove.BeginAnimation([Windows.Media.TranslateTransform]::XProperty, $s)
    }.GetNewClosure())
    [void]$c.Win.ShowDialog()
}
# a picture of the card for the tests (nothing shown)
function Save-CreditsPng([string]$Path) {
    $c = New-CreditsCard
    $root = $c.Root; $c.Win.Content = $null
    $root.Measure((New-Object Windows.Size ([double]::PositiveInfinity), ([double]::PositiveInfinity)))
    $sz = $root.DesiredSize; $root.Arrange((New-Object Windows.Rect 0, 0, $sz.Width, $sz.Height)); $root.UpdateLayout()
    $c.RollMove.Y = -330   # part way into the roll, to show it keeps going
    $bg = New-Object Windows.Controls.Grid; $bg.Background = Brush '#0D0D11'; [void]$bg.Children.Add($root)
    $bg.Measure($sz); $bg.Arrange((New-Object Windows.Rect 0, 0, $sz.Width, $sz.Height)); $bg.UpdateLayout()
    Save-Png $bg ([int]$sz.Width) ([int]$sz.Height) $Path
}

# ---- the settings (each one is a Mod-Menu -Set* switch) ----
function Get-Settings {
    $d = $S.Data
    $list = @()
    $list += @{ Key = 'screen'; Label = T 'gui_screen'; Tip = T 'gui_screen_tip'; Mode = '-SetScreen'; Values = @($d.screens); Current = [string]$d.screen
                Show = { param($v) if ($v -eq '3840x1600') { $v + ' (21:9)' } elseif ($v -eq '16:9') { '16:9 (1080p, 1440p, 4K)' } else { $v } } }
    # the game's User Interface Scale, so our HUD pieces keep their 66% size and spot (next to Screen: both are your setup)
    if ($d.uiScales) { $list += @{ Key = 'uiscale'; Label = T 'gui_uiscale'; Tip = T 'gui_uiscale_tip'; Mode = '-SetUiScale'; Values = @($d.uiScales); Current = [string]$d.uiScale; Show = { param($v) "$v%" } } }
    $list += @{ Key = 'angle'; Label = T 'gui_angle'; Tip = T 'gui_angle_tip'; Mode = '-SetAngle'; Values = @($d.angles); Current = [string]$d.angle
                Show = { param($v) if ($v -match '^\d+$') { $v + [char]0x00B0 } else { $v } } }
    $list += @{ Key = 'roads'; Label = T 'gui_roads'; Tip = T 'gui_roads_tip'; Mode = '-SetRoads'; Values = @($d.roadWidths); Current = [string]$d.roads; Show = { param($v) $v } }
    if ('VCCC-Minimap' -in $d.mods.name) {
        $list += @{ Key = 'mapart'; Label = 'Minimap background'; Mode = '-SetMapArt'
                    Tip = 'Soft road lines let the asphalt in the terrain artwork show through.'
                    Values = @('hud', 'pause', 'classic-soft'); Current = [string]$d.mapArt
                    Show = { param($v) switch ($v) {
                        'classic-soft' { 'Classic artwork + soft road lines (test)' }
                        { $_ -in 'pause', 'pause-preloaded' } { 'Pause tile artwork (test)' }
                        default { 'Classic minimap artwork' }
                    } } }
    }
    $list += @{ Key = 'marker'; Label = T 'gui_marker'; Tip = T 'gui_marker_tip'; Mode = '-SetMarker'; Values = @($d.markers); Current = [string]$d.marker; Show = { param($v) $v } }
    if ($d.compassModes) { $list += @{ Key = 'compass'; Label = T 'gui_compass'; Tip = T 'gui_compass_tip'; Mode = '-SetCompass'; Values = @($d.compassModes); Current = [string]$d.compass; Show = { param($v) $v + $(if ($v -eq 'On') { ' (' + (T 'gui_experimental') + ')' } else { '' }) } } }
    if ($d.arrowSizes) { $list += @{ Key = 'arrowsize'; Label = T 'gui_arrowsize'; Tip = T 'gui_arrowsize_tip'; Mode = '-SetArrowSize'; Values = @($d.arrowSizes); Current = [string]$d.arrowSize; Show = { param($v) $v } } }
    if ($d.wheelspins) { $list += @{ Key = 'wheelspin'; Label = T 'gui_wheelspin'; Tip = T 'gui_wheelspin_tip'; Mode = '-SetWheelspin'; Values = @($d.wheelspins); Current = [string]$d.wheelspin; Show = { param($v) $v } } }
    if ($d.layouts) { $list += @{ Key = 'layout'; Label = T 'gui_layout'; Tip = T 'gui_layout_tip'; Mode = '-SetLayout'; Values = @($d.layouts); Current = [string]$d.layout; Show = { param($v) $v } } }
    $list += @{ Key = 'night'; Label = T 'gui_night'; Tip = T 'gui_night_tip'; Mode = '-SetNight'; Values = @($d.nightModes); Current = [string]$d.night; Show = { param($v) $v } }
    $list += @{ Key = 'fx'; Label = T 'gui_fx'; Tip = T 'gui_fx_tip'; Mode = '-SetFx'; Values = @($d.fxPacks); Current = [string]$d.fx
                Show = { param($v) $v + $(if ($v -in 'Signal', 'Glint') { ' (' + (T 'gui_experimental') + ')' } else { '' }) } }
    if ($null -ne $d.fxIntensity) {
        $list += @{ Key = 'fxlevel'; Label = T 'gui_fx_level'; Tip = T 'gui_fx_level_tip'; Mode = '-SetFxIntensity'; Number = $true
                    Values = @(0..10 | ForEach-Object { [string]($_ * 10) }); Current = [string]([Math]::Round([double]$d.fxIntensity / 10) * 10); Show = { param($v) "$v%" } }
    }
    $list += @{ Key = 'event'; Label = T 'gui_event'; Tip = T 'gui_event_tip'; Mode = '-SetEventScore'; Values = @($d.eventScores); Current = [string]$d.eventScore
                Show = { param($v) $v + $(if ($v -notlike 'Vanilla*' -and $v -ne 'Game default') { ' (' + (T 'gui_experimental') + ')' } else { '' }) } }
    @($list | Where-Object { @($_.Values | Where-Object { $_ }).Count -gt 1 })
}
# a new value just waits for Apply (Refresh drops it): picking from a dropdown never changes anything by itself
function Set-SettingValue($Setting, [string]$Value) {
    Set-PendingSetting $Setting.Key $Setting.Label $Setting.Mode $Value $Setting.Current ([bool]$Setting.Number) $Setting.Show
}
function Set-PendingSetting([string]$Key, [string]$Label, [string]$Mode, [string]$Value, [string]$Current, [bool]$Number, $Show) {
    if ($Value -eq $Current) { $S.SetPending.Remove($Key) }
    else { $S.SetPending[$Key] = @{ Value = $Value; Mode = $Mode; Number = $Number; Label = $Label; From = $Current; Show = $Show } }
    if (Get-Command Update-Buttons -ErrorAction SilentlyContinue) { Update-Buttons }
}
function Find-Setting([string]$Key) { if ($S.Data) { @(Get-Settings | Where-Object { $_.Key -eq $Key })[0] } }
function Get-SettingValue($Setting) { $p = $S.SetPending[$Setting.Key]; if ($p) { $p.Value } else { $Setting.Current } }
function Get-PendingOr([string]$Key, $Current) { $p = $S.SetPending[$Key]; if ($p) { $p.Value } else { $Current } }

# ---- running Mod-Menu.ps1 modes (as in the normal window) ----
$timer = New-Object Windows.Threading.DispatcherTimer ([Windows.Threading.DispatcherPriority]::Render)   # render priority: a busy scene mustn't stall the job output
$timer.Interval = [TimeSpan]::FromMilliseconds(150)
$timer.Add_Tick({
    $c = $S.Child
    if (-not $c) { $timer.Stop(); return }
    $line = $null
    while ($c.Lines.TryDequeue([ref]$line)) { if (Read-Progress $line) { continue }; if ($null -ne $S.Out) { [void]$S.Out.Add($line) } else { Add-Log $line }; if ($null -ne $S.JobLines) { [void]$S.JobLines.Add($line) } }
    if ($c.Finished) {
        while ($c.Lines.TryDequeue([ref]$line)) { if (Read-Progress $line) { continue }; if ($null -ne $S.Out) { [void]$S.Out.Add($line) } else { Add-Log $line }; if ($null -ne $S.JobLines) { [void]$S.JobLines.Add($line) } }
        $timer.Stop()
        $S.Child = $null
        $done = $S.OnDone; $out = $S.Out
        $cel = $S.Celebrate; $jl = $S.JobLines; $close = $S.CloseOnSuccess
        $S.OnDone = $null; $S.Out = $null; $S.JobLines = $null
        Reset-Fill $false
        Set-Busy $false
        if ($S.CloseWhenDone) { $S.CloseWhenDone = $false; Close-Window; return }   # you asked to close during the install
        if ($done) { & $done $c.Code $out }
        if ($cel) {
            $sub = @($jl | Where-Object { $_ -and $_ -notmatch '^\s' -and $_ -ne (T 'gui_done') }) | Select-Object -Last 1
            Show-Toast ($c.Code -eq 0) $(if ($c.Code -eq 0) { [string]$sub } else { '' }) -Close:([bool]$close)
        }
    }
})
function Start-Mode([string]$ModeArgs, [scriptblock]$OnDone, [switch]$Capture, [string]$BusyText, [switch]$CloseOnSuccess) {
    if ($S.Child) { return }
    $S.OnDone = $OnDone
    $S.CloseOnSuccess = [bool]$CloseOnSuccess
    $S.Out = $null
    if ($Capture) { $S.Out = New-Object System.Collections.ArrayList }
    $S.Celebrate = $ModeArgs -match '^-(ApplySelection|Fix|RemoveAll)\b'
    $S.JobLines = $null
    if ($S.Celebrate) { $S.JobLines = New-Object System.Collections.ArrayList }
    Hide-RowPreview
    $S.ChildMode = $ModeArgs
    Set-Busy $true $BusyText
    Reset-Fill $true
    $S.Child = New-Object VibeChild 'powershell.exe', "-NoProfile -ExecutionPolicy Bypass -File `"$Menu`" $ModeArgs$Pass -Progress"
    $timer.Start()
}
# the loading bar every look shares with VML: the busy text's letters light up violet to teal, left to right, as far as
# the job has got (Frac 0..1); the letter at the edge fades in
function Set-FillText($Tb, [string]$Text, [double]$Frac) {
    if ($S.BusyGlyphText -ne $Text -or -not $S.BusyGlyphs) {
        $Tb.Inlines.Clear()
        $S.BusyGlyphText = $Text
        $S.BusyGlyphs = New-Object 'System.Collections.Generic.List[System.Windows.Controls.TextBlock]'
        [Windows.Automation.AutomationProperties]::SetName($Tb, $Text)
        foreach ($character in $Text.ToCharArray()) {
            $glyph = New-Object Windows.Controls.TextBlock
            $glyph.Text = [string]$character
            $glyph.FontSize = $Tb.FontSize
            $glyph.FontWeight = $Tb.FontWeight
            $glyph.FontFamily = $Tb.FontFamily
            $glyph.RenderTransform = New-Object Windows.Media.TranslateTransform
            $inline = New-Object Windows.Documents.InlineUIContainer
            $inline.BaselineAlignment = 'Baseline'
            $inline.Child = $glyph
            [void]$Tb.Inlines.Add($inline)
            $S.BusyGlyphs.Add($glyph)
        }
    }
    $n = $S.BusyGlyphs.Count
    $a = [Windows.Media.Color]::FromRgb(0xA6, 0x6B, 0xFF)
    $b = [Windows.Media.Color]::FromRgb(0x00, 0xD1, 0xC1)
    $d = [Windows.Media.Color]::FromRgb(0x78, 0x83, 0x94)
    $time = [DateTime]::UtcNow.TimeOfDay.TotalSeconds
    for ($i = 0; $i -lt $n; $i++) {
        $f = if ($n -gt 1) { $i / ($n - 1) } else { 0 }
        $lit = [Math]::Max(0, [Math]::Min(1, $Frac * $n - $i))
        $c = [Windows.Media.Color]::FromRgb([byte]($a.R + ($b.R - $a.R) * $f), [byte]($a.G + ($b.G - $a.G) * $f), [byte]($a.B + ($b.B - $a.B) * $f))
        $glyph = $S.BusyGlyphs[$i]
        $glyph.Foreground = New-Object Windows.Media.SolidColorBrush ([Windows.Media.Color]::FromRgb([byte]($d.R + ($c.R - $d.R) * $lit), [byte]($d.G + ($c.G - $d.G) * $lit), [byte]($d.B + ($c.B - $d.B) * $lit)))
        $glyph.RenderTransform.Y = 3.5 * [Math]::Sin($time * 4 - $i * 0.42)
    }
}
# Mod-Menu -Progress lines ('@@progress n/total'): the window's On-Progress (if it has one) shows them; never logged
# the bar starts dark and fills smoothly: it eases towards the last real progress tick, and while it waits for the next
# one it creeps a little further (up to 15% past it), so a long step still looks alive; it never goes backwards
$S.FillTarget = 0.0; $S.FillShown = 0.0; $S.FillTick = [DateTime]::Now
$fillTimer = New-Object Windows.Threading.DispatcherTimer ([Windows.Threading.DispatcherPriority]::Render)
$fillTimer.Interval = [TimeSpan]::FromMilliseconds(40)
$fillTimer.Add_Tick({
    $since = ([DateTime]::Now - $S.FillTick).TotalSeconds
    $goal = if ($S.FillTarget -ge 1) { 1.0 } else { [Math]::Min(0.99, $S.FillTarget + 0.15 * (1 - [Math]::Exp(-$since / 1.5))) }
    $S.FillShown = [Math]::Max($S.FillShown, $S.FillShown + ($goal - $S.FillShown) * 0.25)
    if ($S.Busy -and (Get-Command On-Progress -ErrorAction SilentlyContinue)) { On-Progress $S.FillShown }
})
function Reset-Fill([bool]$On) {
    $S.FillTarget = 0.0; $S.FillShown = 0.0; $S.FillTick = [DateTime]::Now
    if ($On) { $fillTimer.Start() } else { $fillTimer.Stop() }
}
function Read-Progress([string]$Line) {
    if ($Line -match '^@@(hint|status) (.*)$') { Set-BusyLine $Matches[1] $Matches[2].Trim(); return $true }   # what's going on, in words
    if ($Line -notmatch '^@@progress (\d+)/(\d+)$') { return $false }
    if ([int]$Matches[2] -gt 0) { $S.FillTarget = [Math]::Max($S.FillTarget, [int]$Matches[1] / [int]$Matches[2]); $S.FillTick = [DateTime]::Now }
    $true
}
# closing while a job runs: a read (the mod check, an apply's plan) is just cancelled and the window closes; an
# install / fix / remove / setting change finishes first (stopping it half way could leave game files half written),
# says so, and the window closes by itself when it's done. Returns $true when the close has to wait.
function Stop-ForClose($e) {
    if (-not $S.Child) { return $false }
    if ($S.ChildMode -match '^-(ListJson|PlanJson)\b') {
        try { $S.Child.P.Kill() } catch { }
        $S.Child = $null; $timer.Stop(); Reset-Fill $false
        return $false
    }
    $e.Cancel = $true
    if (-not $S.CloseWhenDone) {
        $S.CloseWhenDone = $true
        $t = T 'gui_close_after'; if ($t -eq 'gui_close_after') { $t = 'Finishing the changes first; the window closes by itself when they are done.' }
        Add-Log $t
    }
    $true
}
function Test-Locked { [bool]($S.Child -or $S.Confirm -or $S.DoneClose -or -not $S.Data) }
# what the action buttons may do right now
function Get-ActionState {
    $free = -not $S.Child -and $S.Data
    $running = $S.Data -and [bool]$S.Data.running
    $n = if ($S.Data) { Count-Changes } else { 0 }
    $broken = if ($S.Data) { @($S.Data.mods | Where-Object { $_.state -eq 'broken' -and -not $_.retired }).Count } else { 0 }
    $any = $S.Data -and [bool]@($S.Data.mods | Where-Object { $_.state -ne 'available' }).Count
    @{ Free = [bool]$free; Running = [bool]$running; Changes = $n; Broken = $broken
       Apply = [bool]($free -and $n -gt 0 -and -not $running); Fix = [bool]($free -and $broken -gt 0 -and -not $running)
       RemoveAll = [bool]($free -and $any -and -not $running); Profile = [bool]($free -and @($S.Data.profiles).Count -gt 0) }
}

# ---- the jobs ----
function Read-Json([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return $null }
    [IO.File]::ReadAllText($Path, [Text.Encoding]::UTF8) | ConvertFrom-Json
}
$jobPrefix = Join-Path $env:TEMP "vibecheck_$($VmlName)_$([guid]::NewGuid().ToString('N'))"
$ListFile = "${jobPrefix}_list.json"
$PlanFile = "${jobPrefix}_plan.json"
$SelectionFile = "${jobPrefix}_selection.json"
$win.Add_Closed({
    Remove-Item -LiteralPath $ListFile, $PlanFile, $SelectionFile -ErrorAction SilentlyContinue
})
function Use-Data($Data) {
    $S.Data = $Data
    $S.Text = @{}
    foreach ($prop in $S.Data.text.PSObject.Properties) { $S.Text[$prop.Name] = [string]$prop.Value }
    $S.Sel = @{}
    foreach ($g in (Get-Groups).GetEnumerator()) { $i = Get-Installed $g.Value; $S.Sel[$g.Key] = if ($i) { $i.name } else { $null } }
    $S.Theme = [string]$S.Data.theme
    Reset-Picks
    if (-not $S0Headless -and -not $KeepTitle) { $win.Title = Get-LoaderName }
    On-Data
}
function Load-Data {
    Remove-Item -LiteralPath $ListFile -ErrorAction SilentlyContinue
    Start-Mode "-ListJson -JsonOut `"$ListFile`"" {
        param($code, $out)
        $d = $null
        try { $d = Read-Json $ListFile } catch { }
        if (-not $d) { foreach ($l in $out) { Add-Log $l }; Add-Log 'Could not read the mod list.'; Show-Log $true; return }
        Use-Data $d
    } -Capture -BusyText 'LOADING...'
}
function Get-ListNow {
    # the self-test's read of the list: the same Mod-Menu call, waited for
    Remove-Item -LiteralPath $ListFile -ErrorAction SilentlyContinue
    $c = New-Object VibeChild 'powershell.exe', "-NoProfile -ExecutionPolicy Bypass -File `"$Menu`" -ListJson -JsonOut `"$ListFile`"$Pass"
    while (-not $c.Finished) { Start-Sleep -Milliseconds 100 }
    $d = Read-Json $ListFile
    if (-not $d) { $line = $null; while ($c.Lines.TryDequeue([ref]$line)) { [Console]::Out.WriteLine($line) } }
    $d
}
function Write-Selection {
    $names = @($S.Sel.Values | Where-Object { $_ })
    [IO.File]::WriteAllText($SelectionFile, ([ordered]@{ name = 'selection'; exact = $true; mods = $names } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
    $SelectionFile
}
# callbacks run later from the timer: everything they need lives in $S or a script function
function Start-ApplySelection {
    Start-Mode "-ApplySelection `"$($S.SelFile)`"" { param($c, $o) Add-Log ''; Add-Log (T 'gui_done'); Load-Data } -BusyText (T 'gui_applying') -CloseOnSuccess
}
function Start-Apply {
    Clear-Log; Show-Log $false
    Start-NextSetting
}
# the settings go first, one Mod-Menu -Set* run each (it re-bakes and reinstalls what it touches), so mods installed
# after them already carry the new values; a setting that fails stops the lot
function Start-NextSetting {
    if (-not $S.SetPending.Count) { Start-ApplyMods; return }
    $k = @($S.SetPending.Keys)[0]
    $job = $S.SetPending[$k]
    $S.SetPending.Remove($k)
    $arg = if ($job.Number) { $job.Value } else { '"' + $job.Value + '"' }
    Start-Mode "$($job.Mode) $arg" { param($c, $o) if ($c -ne 0) { $S.SetPending.Clear(); Add-Log ''; Add-Log (T 'gui_done'); Show-Toast $false ''; Load-Data } else { Start-NextSetting } } -BusyText (T 'gui_applying')
}
function Start-ApplyMods {
    if ($S.ApplyTheme) {
        Start-Mode "-SetTheme `"$($S.ApplyTheme)`"" { param($c, $o) if ($c -ne 0) { Add-Log ''; Add-Log (T 'gui_done'); Show-Toast $false ''; Load-Data } else { Start-ApplySelection } } -BusyText (T 'gui_applying')
    } else { Start-ApplySelection }
}
function Invoke-Apply {
    $S.SelFile = Write-Selection
    $S.ApplyTheme = if (Test-ThemeChange) { $S.Theme } else { $null }
    Remove-Item -LiteralPath $PlanFile -ErrorAction SilentlyContinue
    Start-Mode "-PlanJson `"$($S.SelFile)`" -JsonOut `"$PlanFile`"" {
        param($code, $out)
        $plan = $null
        try { $plan = Read-Json $PlanFile } catch { }
        if ($code -ne 0 -or -not $plan) { foreach ($l in $out) { Add-Log $l }; Show-Log $true; Show-Toast $false ''; return }
        $lines = @()
        foreach ($p in $S.SetPending.Values) {
            $from = if ($p.Show) { & $p.Show $p.From } else { $p.From }; $to = if ($p.Show) { & $p.Show $p.Value } else { $p.Value }
            $lines += '~  ' + $p.Label + ':  ' + $from + '  ->  ' + $to
        }
        foreach ($r in $plan.remove) { $lines += '-  ' + (T 'plan_remove') + '  ' + $r }
        foreach ($w in $plan.switch) { $lines += '~  ' + (T 'plan_switch') + '  ' + $w.from + '  ->  ' + $w.to }
        foreach ($i in $plan.install) { $lines += '+  ' + (T 'plan_install') + '  ' + $i.title }
        foreach ($r in $plan.reinstall) { $lines += '*  ' + (T 'plan_reinstall') + '  ' + $r }
        if ($S.ApplyTheme) { $lines += '~  ' + (T 'gui_theme') + ': ' + (Get-ThemeName $S.ApplyTheme) }
        if (-not $lines) { Add-Log (T 'gui_nothing'); return }
        Show-Confirm (T 'gui_confirm_title') ($lines -join "`n") '#FF2BD6' { Start-Apply }
    } -Capture -BusyText (T 'gui_applying')
}
function Invoke-Fix { Clear-Log; Show-Log $false; Start-Mode '-Fix' { param($c, $o) Add-Log (T 'gui_done'); Load-Data } -BusyText (T 'gui_working') -CloseOnSuccess }
function Invoke-RemoveAll {
    Show-Confirm (T 'gui_remove_all') (T 'ask_remove_all') '#FF2A2A' { Clear-Log; Show-Log $false; Start-Mode '-RemoveAll' { param($c, $o) Add-Log (T 'gui_done'); Load-Data } -BusyText (T 'gui_working') -CloseOnSuccess }
}
function Invoke-Refresh { $S.SetPending.Clear(); Load-Data }
# a profile fills the picks; nothing happens until Apply (refresh puts the list back)
function Use-Profile($p) {
    $want = @($p.desired)
    foreach ($g in (Get-Groups).GetEnumerator()) {
        $hit = @($g.Value | Where-Object { $want -contains $_.name })[0]
        $S.Sel[$g.Key] = if ($hit) { $hit.name } else { $null }
        if ($hit) { $S.Pick[$g.Key] = $hit.name }
    }
    On-Selection
    Add-Log (T 'gui_profile_loaded' $p.name)
}
function Save-CurrentProfile([string]$Name) {
    if (Test-Locked) { return }
    $Name = $Name.Trim()
    if (-not $Name) { return }
    if (@($S.Data.profiles.name) -contains $Name) {
        Add-Log (T 'gui_profile_exists' $Name)
        return
    }

    $names = @($S.Data.mods | Where-Object { -not $_.retired -and $S.Sel[$_.group] -eq $_.name } | ForEach-Object { $_.name })
    $record = [ordered]@{ name = $Name; exact = $true; mods = $names }
    $tempFile = $null
    $hash = [Security.Cryptography.SHA256]::Create()
    try {
        $directory = $S.Data.profileDirectory
        [void][IO.Directory]::CreateDirectory($directory)
        $key = [BitConverter]::ToString($hash.ComputeHash([Text.Encoding]::UTF8.GetBytes($Name.ToUpperInvariant()))).Replace('-', '')
        $targetFile = Join-Path $directory "$key.json"
        $tempFile = Join-Path $directory "$([guid]::NewGuid()).tmp"
        [IO.File]::WriteAllText($tempFile, ($record | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
        [IO.File]::Move($tempFile, $targetFile)
    }
    catch {
        Add-Log (T 'gui_profile_save_failed' $_.Exception.Message)
        return
    }
    finally {
        $hash.Dispose()
        if ($tempFile) { Remove-Item -LiteralPath $tempFile -ErrorAction SilentlyContinue }
    }

    $S.Data.profiles = @($S.Data.profiles) + [pscustomobject]@{ name = $Name; summary = ''; desired = $names }
    On-ProfilesChanged
    Add-Log (T 'gui_profile_saved' $Name)
}
function Invoke-SaveProfile {
    if (Test-Locked -or $S0Headless) { return }
    $dialog = [Windows.Markup.XamlReader]::Parse(@"
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        FontFamily="Segoe UI" FontSize="13" Background="#19191F" Foreground="#E9EBEE"
        SizeToContent="WidthAndHeight" MinWidth="360" ResizeMode="NoResize"
        ShowInTaskbar="False" WindowStartupLocation="CenterOwner"
        FocusManager.FocusedElement="{Binding ElementName=ProfileName}">
  <StackPanel Margin="18">
    <TextBlock x:Name="Label" Margin="0,0,0,8"/>
    <TextBox x:Name="ProfileName" MaxLength="80" Padding="6" Margin="0,0,0,16"/>
    <StackPanel Orientation="Horizontal" HorizontalAlignment="Right">
      <Button x:Name="Cancel" MinWidth="86" Padding="8,4" Margin="0,0,8,0" IsCancel="True"/>
      <Button x:Name="Save" MinWidth="100" Padding="8,4" IsDefault="True" IsEnabled="False"/>
    </StackPanel>
  </StackPanel>
</Window>
"@)
    $dialog.Owner = $win
    $dialog.Title = T 'gui_profile_save'
    $label = T 'gui_profile_name'
    $dialog.FindName('Label').Text = $label
    $dialog.FindName('Cancel').Content = T 'gui_cancel'
    $nameBox = $dialog.FindName('ProfileName')
    [Windows.Automation.AutomationProperties]::SetName($nameBox, $label)
    $saveButton = $dialog.FindName('Save')
    $saveButton.Content = $dialog.Title
    $nameBox.Add_TextChanged({ $saveButton.IsEnabled = -not [string]::IsNullOrWhiteSpace($nameBox.Text) })
    $saveButton.Add_Click({ $dialog.DialogResult = $true })
    if ($dialog.ShowDialog()) {
        Save-CurrentProfile $nameBox.Text
        Show-Log $true
    }
}
function Use-NextProfile {
    $ps = @($S.Data.profiles)
    if (-not $ps.Count) { return }
    $p = $ps[$S.ProfileIdx % $ps.Count]; $S.ProfileIdx++
    Use-Profile $p
}
function Open-TextMenu {
    if ($S0Headless) { Add-Log 'test: text menu'; return }
    Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$Menu`"$Pass"
}
# hand over to another installer window (the normal one by default); this one closes so only one runs
function Open-Look([string]$Script = 'Install-Gui.ps1') {
    if ($S0Headless) { Add-Log "test: open $Script"; return }
    if ($S.Child) { return }
    Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File `"$(Join-Path $PSScriptRoot $Script)`"$Pass"
    $win.Close()
}

# ---- previews: previews\<mod>.png or .jpg (a version falls back to its base), switch shared with the normal window ----
function Get-PreviewFile($r) {
    if (-not $S.Previews -or -not $r -or $r.Kind -ne 'mod') { return $null }
    $names = @()
    if ($r.Options.Count -gt 1 -and -not $r.Themes) { $names += [string]$S.Pick[$r.Key] }
    $names += $r.Base.name
    foreach ($n in $names) { foreach ($ext in '.png', '.jpg') { $f = Join-Path $PreviewDir ($n + $ext); if (Test-Path -LiteralPath $f) { return $f } } }
    $null
}
# the pop-out: hovered with the mouse it opens next to the pointer, picked with the keys it opens beside the row.
# Headless runs only note which picture it would show ($S.PopFile), since a popup is a window of its own.
. (Join-Path $PSScriptRoot 'VML.Preview.ps1')
$S.PopFile = $null
$win.Add_Deactivated({ Hide-PreviewPop })
function Show-RowPreview($r) {
    $f = if ($r -and -not (Test-Locked)) { Get-PreviewFile $r } else { $null }
    $S.PopFile = $f
    if (-not $f) { Hide-PreviewPop; return }
    if ($S0Headless) { return }
    $m = Get-RowMod $r
    Show-PreviewPop $r.Border $f (Get-Nice $m.title) (Get-FullTip $m) -AtMouse:([bool]$r.Border.IsMouseOver)
}
function Hide-RowPreview { $S.PopFile = $null; Hide-PreviewPop }
function Switch-Previews {
    $S.Previews = -not $S.Previews
    if (-not $S0Headless) {
        try { New-Item -ItemType Directory -Force (Split-Path $UiPrefs) | Out-Null; [IO.File]::WriteAllText($UiPrefs, (@{ previews = $S.Previews } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false)) } catch { }
    }
    On-PreviewChanged
    Update-Buttons
}

# ---- the game starting or closing while a window is open: Apply wakes up (or sleeps) by itself ----
$gameWatch = New-Object Windows.Threading.DispatcherTimer
$gameWatch.Interval = [TimeSpan]::FromSeconds(2)
$gameWatch.Add_Tick({
    if (-not $S.Data -or $S.Child) { return }
    $now = [bool](Get-Process -Name 'forzahorizon6' -ErrorAction SilentlyContinue)
    if ($now -ne [bool]$S.Data.running) { $S.Data.running = $now; Update-Buttons }
})
function Start-GameWatch { if (-not $S0Headless) { $gameWatch.Start() } }   # tests use the config's own game process (via Mod-Menu)

# ---- -TestKeys: press keys (and mouse stand-ins with ':') in an invisible window, then print the log ----
# The window supplies Invoke-Key (one key), Send-TestToken (a 'Thing:arg' token) and Get-TestState (extra lines).
function Start-TestKeys([double]$W, [double]$H) {
    $S.Keys = New-Object System.Collections.Queue
    foreach ($k in ($TestKeys -split ',')) { if ($k.Trim()) { $S.Keys.Enqueue($k.Trim()) } }
    $S.Feed = New-Object Windows.Threading.DispatcherTimer
    $S.Feed.Interval = [TimeSpan]::FromMilliseconds(300)
    $S.Feed.Add_Tick({
        if ($S.Child -or -not $S.Data) { return }
        if ($S.Keys.Count) {
            $k = $S.Keys.Dequeue()
            if ($k -eq 'Wait') { return }
            if ($k -match ':') { Send-TestToken $k } else { [void](Invoke-Key $k) }
            [void]$S.LogLines.Add('key ' + $k + ' -> ' + (Get-TestState 'where'))
            return
        }
        $S.Feed.Stop()
        foreach ($l in $S.LogLines) { [Console]::Out.WriteLine($l) }
        foreach ($l in @(Get-TestState 'end')) { [Console]::Out.WriteLine($l) }
        [Console]::Out.WriteLine('MUTED: ' + $S.Muted)
        $S.DoneClose = $false
        Close-Window
    })
    [void](Use-Headless $W $H)
    $S.Feed.Start()
    Load-Data
    [Windows.Threading.Dispatcher]::Run()
}
# raise the routed events a real click would, on any element
function Send-Click($El, [string]$Button = 'Left') {
    $btn = [Windows.Input.MouseButton]::$Button
    foreach ($ev in @($(if ($Button -eq 'Left') { [Windows.UIElement]::PreviewMouseLeftButtonDownEvent, [Windows.UIElement]::MouseLeftButtonDownEvent, [Windows.UIElement]::MouseLeftButtonUpEvent } else { [Windows.UIElement]::MouseRightButtonUpEvent }))) {
        $a = New-Object Windows.Input.MouseButtonEventArgs ([Windows.Input.Mouse]::PrimaryDevice), 0, $btn
        $a.RoutedEvent = $ev
        $El.RaiseEvent($a)
    }
}
function Send-Hover($El) {
    $a = New-Object Windows.Input.MouseEventArgs ([Windows.Input.Mouse]::PrimaryDevice), 0
    $a.RoutedEvent = [Windows.UIElement]::MouseEnterEvent
    $El.RaiseEvent($a)
}
