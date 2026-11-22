<#
.SYNOPSIS
  The vibecheck mod installer dressed up as an old-school game trainer: starfield, raster bars, a bobbing
  pixel logo, a sine scroller along the bottom and a chiptune on loop (M mutes it). Same jobs as the normal
  window (Install-Gui.ps1), same back end: Mod-Menu.ps1's non-interactive modes (-ListJson / -PlanJson /
  -ApplySelection / -Fix / -RemoveAll / -Set*), so every install still goes through Deploy-Mod.ps1 and
  Restore-Vanilla.ps1 with backups, records and checks.
  Keys: Up/Down pick a row, Space/Enter switch a mod on or off (or step a setting), Left/Right pick the
  version or the setting's value, A apply, F fix, X remove all, P profile, R refresh, T text menu,
  N normal window, M music, L log, Esc quit. The mouse works too.
  The tune is built by tools\make_retro_tune.py into scripts\retro_tune.wav (gitignored) on first launch.
  The engine (Mod-Menu runs, data, settings, music, tests) is shared with the other looks: scripts\VML.Core.ps1.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI); words come from
  Mod-Menu.ps1's text table, translated through scripts\lang.
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-Retro.ps1
#>
[CmdletBinding()]
param(
    [string]$ConfigPath,
    [string]$ModsPath,
    [string]$SelfTestPng,      # render the window with live data to this PNG and exit (no clicks, no installs, no music)
    [string]$ToastTest,        # with -SelfTestPng: show the done card ('ok' / 'fail')
    [switch]$ConfirmTest,      # with -SelfTestPng: show the confirm card with a sample plan
    [string]$TestKeys          # dummy-folder test: run off screen, press these keys ('Down,Space,A,Return'; 'Wait' = a beat), print the log, close
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Xaml

$Root = Split-Path $PSScriptRoot -Parent
$Menu = Join-Path $PSScriptRoot 'Mod-Menu.ps1'
$Pass = ''
if ($ConfigPath) { $Pass += " -ConfigPath `"$ConfigPath`"" }
if ($ModsPath) { $Pass += " -ModsPath `"$ModsPath`"" }

# The demo effects run every frame, so they live in C#: a PowerShell handler at 60 fps would eat a core.
# Stars drift left in three layers, raster bars swing behind the logo (front/back by their phase), the logo's
# letters bob one after the other with their rows colour-cycling, and the scroller rides a sine wave.
if (-not ('RetroFx' -as [type])) {
    $refs = @([Windows.Window].Assembly.Location, [Windows.Media.Brush].Assembly.Location, [Windows.DependencyObject].Assembly.Location, [System.Xaml.XamlSchemaContext].Assembly.Location)
    Add-Type -ReferencedAssemblies $refs -IgnoreWarnings -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Shapes;
public class RetroFx {
    Canvas stars, bars, scroll;
    double W, barMid, barAmp, scrollH;
    Rectangle[] starR; double[] sx, sv;
    Rectangle[] barR;
    List<FrameworkElement> letters = new List<FrameworkElement>();
    SolidColorBrush[] rowBrush = new SolidColorBrush[7];
    Color[] palette;
    List<TextBlock> chars = new List<TextBlock>();
    List<double> charX = new List<double>();
    List<SolidColorBrush> charBrush = new List<SolidColorBrush>();
    double textW, scrollX, last = -1;
    Stopwatch sw = Stopwatch.StartNew();
    public double ScrollSpeed = 115;

    // 5x7 pixel font, rows top to bottom; anything missing draws as a gap
    static Dictionary<char, string> Font = new Dictionary<char, string> {
        {'A', ".###.|#...#|#...#|#####|#...#|#...#|#...#"}, {'B', "####.|#...#|#...#|####.|#...#|#...#|####."},
        {'C', ".###.|#...#|#....|#....|#....|#...#|.###."}, {'D', "####.|#...#|#...#|#...#|#...#|#...#|####."},
        {'E', "#####|#....|#....|####.|#....|#....|#####"}, {'H', "#...#|#...#|#...#|#####|#...#|#...#|#...#"},
        {'I', ".###.|..#..|..#..|..#..|..#..|..#..|.###."}, {'K', "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#"},
        {'L', "#....|#....|#....|#....|#....|#....|#####"}, {'M', "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#"},
        {'O', ".###.|#...#|#...#|#...#|#...#|#...#|.###."}, {'R', "####.|#...#|#...#|####.|#.#..|#..#.|#...#"},
        {'U', "#...#|#...#|#...#|#...#|#...#|#...#|.###."}, {'V', "#...#|#...#|#...#|#...#|#...#|.#.#.|..#.."},
        {'i', "..#..|.....|.##..|..#..|..#..|..#..|.###."}, {'v', ".....|.....|#...#|#...#|#...#|.#.#.|..#.."},
        {'0', ".###.|#...#|#..##|#.#.#|##..#|#...#|.###."}, {'1', "..#..|.##..|..#..|..#..|..#..|..#..|.###."},
        {'2', ".###.|#...#|....#|...#.|..#..|.#...|#####"}, {'3', "#####|...#.|..#..|...#.|....#|#...#|.###."},
        {'4', "...#.|..##.|.#.#.|#..#.|#####|...#.|...#."}, {'5', "#####|#....|####.|....#|....#|#...#|.###."},
        {'6', "..##.|.#...|#....|####.|#...#|#...#|.###."}, {'7', "#####|....#|...#.|..#..|.#...|.#...|.#..."},
        {'8', ".###.|#...#|#...#|.###.|#...#|#...#|.###."}, {'9', ".###.|#...#|#...#|.####|....#|...#.|.##.."},
        {'.', ".....|.....|.....|.....|.....|.##..|.##.."}, {'(', "...#.|..#..|.#...|.#...|.#...|..#..|...#."},
        {')', ".#...|..#..|...#.|...#.|...#.|..#..|.#..."},
        {'a', ".....|.....|.###.|....#|.####|#...#|.####"}, {'b', "#....|#....|####.|#...#|#...#|#...#|####."},
        {'d', "....#|....#|.####|#...#|#...#|#...#|.####"}, {'e', ".....|.....|.###.|#...#|#####|#....|.###."},
        {'l', ".##..|..#..|..#..|..#..|..#..|..#..|.###."}, {'m', ".....|.....|##.#.|#.#.#|#.#.#|#.#.#|#.#.#"},
        {'n', ".....|.....|####.|#...#|#...#|#...#|#...#"}, {'p', ".....|.....|####.|#...#|####.|#....|#...."},
        {'r', ".....|.....|#.##.|##..#|#....|#....|#...."}, {'s', ".....|.....|.####|#....|.###.|....#|####."},
        {'t', ".#...|.#...|####.|.#...|.#...|.#..#|..##."}, {'u', ".....|.....|#...#|#...#|#...#|#..##|.##.#"},
        {'w', ".....|.....|#...#|#...#|#.#.#|#.#.#|.#.#."}
    };

    static Color C(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
    static Color Lerp(Color a, Color b, double f) {
        return Color.FromRgb((byte)(a.R + (b.R - a.R) * f), (byte)(a.G + (b.G - a.G) * f), (byte)(a.B + (b.B - a.B) * f));
    }
    Color Cycle(double pos) {
        pos = pos - Math.Floor(pos);
        double p = pos * palette.Length; int i = (int)p;
        return Lerp(palette[i % palette.Length], palette[(i + 1) % palette.Length], p - i);
    }

    public RetroFx(Canvas stars, Canvas bars, Canvas scroll, double w, double h, double barMid, double barAmp) {
        this.stars = stars; this.bars = bars; this.scroll = scroll; W = w; this.barMid = barMid; this.barAmp = barAmp;
        palette = new Color[] { C("#FFFFFF"), C("#FF8AE8"), C("#FF2BD6"), C("#A66BFF"), C("#00D1C1"), C("#A66BFF"), C("#FF2BD6"), C("#FF8AE8") };
        for (int r = 0; r < 7; r++) rowBrush[r] = new SolidColorBrush(palette[r]);
        var rnd = new Random(7);
        int n = 150;
        starR = new Rectangle[n]; sx = new double[n]; sv = new double[n];
        double[] speed = { 14, 38, 95 }; string[] col = { "#4A4F58", "#9AA0A8", "#FFFFFF" };
        for (int i = 0; i < n; i++) {
            int layer = i % 3;
            var r = new Rectangle();
            r.Width = layer == 2 ? 2 : 1; r.Height = r.Width;
            r.Fill = new SolidColorBrush(C(col[layer]));
            sx[i] = rnd.NextDouble() * W; sv[i] = speed[layer] * (0.8 + rnd.NextDouble() * 0.4);
            Canvas.SetTop(r, Math.Floor(rnd.NextDouble() * h)); Canvas.SetLeft(r, Math.Floor(sx[i]));
            stars.Children.Add(r); starR[i] = r;
        }
        string[] bc = { "#FF2BD6", "#A66BFF", "#00D1C1", "#FF2BD6", "#A66BFF", "#00D1C1" };
        barR = new Rectangle[bc.Length];
        for (int i = 0; i < bc.Length; i++) {
            var g = new LinearGradientBrush(); g.StartPoint = new Point(0, 0); g.EndPoint = new Point(0, 1);
            Color c = C(bc[i]);
            g.GradientStops.Add(new GradientStop(Color.FromArgb(0, c.R, c.G, c.B), 0));
            g.GradientStops.Add(new GradientStop(c, 0.3));
            g.GradientStops.Add(new GradientStop(Lerp(c, Colors.White, 0.75), 0.5));
            g.GradientStops.Add(new GradientStop(c, 0.7));
            g.GradientStops.Add(new GradientStop(Color.FromArgb(0, c.R, c.G, c.B), 1));
            var r = new Rectangle(); r.Width = W; r.Height = 14; r.Fill = g;
            bars.Children.Add(r); barR[i] = r;
        }
    }

    // pixel text into a canvas: one small canvas per letter (so the logo's letters can bob), a dark shadow under
    // each pixel; animated = the rows take the colour-cycling brushes, else one fixed brush. Returns the width.
    public double DrawPixelText(Canvas into, string text, double px, double x0, double y0, bool animated, Brush fixedBrush, Brush shadow) {
        double x = x0;
        foreach (char ch in text) {
            string g;
            if (!Font.TryGetValue(ch, out g)) { x += px * 4; continue; }
            var lc = new Canvas(); lc.RenderTransform = new TranslateTransform();
            string[] rows = g.Split('|');
            for (int pass = 0; pass < 2; pass++) {
                for (int ry = 0; ry < 7; ry++) {
                    for (int rx = 0; rx < 5; rx++) {
                        if (rows[ry][rx] != '#') continue;
                        var r = new Rectangle(); r.Width = px; r.Height = px;
                        if (pass == 0) {
                            if (shadow == null) continue;
                            r.Fill = shadow; Canvas.SetLeft(r, rx * px + Math.Max(1, px * 0.3)); Canvas.SetTop(r, ry * px + Math.Max(1, px * 0.3));
                        } else {
                            r.Fill = animated ? (Brush)rowBrush[ry] : fixedBrush; Canvas.SetLeft(r, rx * px); Canvas.SetTop(r, ry * px);
                        }
                        lc.Children.Add(r);
                    }
                }
            }
            Canvas.SetLeft(lc, x); Canvas.SetTop(lc, y0);
            into.Children.Add(lc);
            if (animated) letters.Add(lc);
            x += px * 6;
        }
        return x - x0 - px;
    }
    public static double PixelWidth(string text, double px) {
        double w = 0;
        foreach (char ch in text) w += Font.ContainsKey(ch) ? px * 6 : px * 4;
        return w - px;
    }
    public void ClearLogo(Canvas logo) { logo.Children.Clear(); letters.Clear(); }

    public void SetScroll(string text, double size) {
        scroll.Children.Clear(); chars.Clear(); charX.Clear(); charBrush.Clear();
        scrollH = scroll.Height;
        var tf = new Typeface(new FontFamily("Consolas"), FontStyles.Normal, FontWeights.Bold, FontStretches.Normal);
        double x = 0;
        foreach (char ch in text) {
            var tb = new TextBlock(); tb.Text = ch.ToString(); tb.FontFamily = tf.FontFamily; tb.FontWeight = FontWeights.Bold; tb.FontSize = size;
            var b = new SolidColorBrush(Colors.White); tb.Foreground = b;
            TextOptions.SetTextRenderingMode(tb, TextRenderingMode.Aliased);
            tb.Visibility = Visibility.Collapsed;
            var ft = new FormattedText(ch.ToString(), CultureInfo.InvariantCulture, FlowDirection.LeftToRight, tf, size, Brushes.White, 1.0);
            chars.Add(tb); charX.Add(x); charBrush.Add(b);
            x += ft.WidthIncludingTrailingWhitespace;
            scroll.Children.Add(tb);
        }
        textW = x; scrollX = W;
    }
    public void SetScrollPos(double x) { scrollX = x; }

    public void Start() { CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) {
        double t = sw.Elapsed.TotalSeconds;
        double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t;
        Frame(t, dt);
    }

    public void Frame(double t, double dt) {
        for (int i = 0; i < starR.Length; i++) {
            sx[i] -= sv[i] * dt; if (sx[i] < 0) sx[i] += W;
            Canvas.SetLeft(starR[i], Math.Floor(sx[i]));
        }
        for (int i = 0; i < barR.Length; i++) {
            double ph = t * 1.6 - i * 0.42;
            Canvas.SetTop(barR[i], Math.Round(barMid + Math.Sin(ph) * barAmp - 7));
            Panel.SetZIndex(barR[i], (int)(Math.Cos(ph) * 100));
            barR[i].Opacity = 0.35 + 0.4 * (Math.Cos(ph) + 1) / 2;
        }
        for (int i = 0; i < letters.Count; i++) ((TranslateTransform)letters[i].RenderTransform).Y = Math.Round(Math.Sin(t * 2.6 + i * 0.55) * 5);
        for (int r = 0; r < 7; r++) rowBrush[r].Color = Cycle(r / 14.0 + t * 0.22);
        if (chars.Count == 0) return;
        scrollX -= ScrollSpeed * dt;
        if (scrollX < -textW) scrollX = W;
        for (int i = 0; i < chars.Count; i++) {
            double x = scrollX + charX[i];
            var tb = chars[i];
            if (x < -40 || x > W + 4) { if (tb.Visibility != Visibility.Collapsed) tb.Visibility = Visibility.Collapsed; continue; }
            tb.Visibility = Visibility.Visible;
            Canvas.SetLeft(tb, Math.Round(x));
            Canvas.SetTop(tb, Math.Round((scrollH - 26) / 2 + Math.Sin(x * 0.018 + t * 3.2) * 7));
            charBrush[i].Color = Cycle(x / 900.0 - t * 0.15);
        }
    }
}
'@
}

$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="VML retro" Width="976" Height="719" MinWidth="500" MinHeight="380" WindowStartupLocation="CenterScreen"
        Background="#000000" Foreground="#E9EBEE" FontFamily="Consolas" FontSize="15" FontWeight="Bold" UseLayoutRounding="True"
        TextOptions.TextFormattingMode="Display" TextOptions.TextRenderingMode="Aliased">
  <Viewbox Stretch="Uniform">
    <Grid x:Name="Stage" Width="960" Height="680" ClipToBounds="True" Background="#000000">
      <Grid.RowDefinitions>
        <RowDefinition Height="136"/>
        <RowDefinition Height="*"/>
        <RowDefinition Height="22"/>
        <RowDefinition Height="22"/>
        <RowDefinition Height="Auto"/>
        <RowDefinition Height="20"/>
        <RowDefinition Height="46"/>
      </Grid.RowDefinitions>
      <Canvas x:Name="Stars" Grid.RowSpan="7"/>
      <Canvas x:Name="Bars" Grid.Row="0"/>
      <Canvas x:Name="Logo" Grid.Row="0"/>
      <!-- the menu: a double frame, pink outside, violet inside -->
      <Border Grid.Row="1" Margin="30,0,30,4" BorderBrush="#FF2BD6" BorderThickness="2" Background="#D8000004">
        <Border BorderBrush="#A66BFF" BorderThickness="1" Margin="3">
          <Grid>
            <ScrollViewer x:Name="Scroller" VerticalScrollBarVisibility="Hidden" Focusable="False" Margin="6,6,6,6">
              <StackPanel x:Name="Rows"/>
            </ScrollViewer>
            <Border x:Name="PreviewBox" HorizontalAlignment="Right" VerticalAlignment="Bottom" Margin="0,0,10,10" Visibility="Collapsed"
                    Background="#000004" BorderBrush="#A66BFF" BorderThickness="1" Padding="3" IsHitTestVisible="False">
              <Image x:Name="PreviewImg" Width="320" Stretch="Uniform"/>
            </Border>
            <TextBox x:Name="Log" Visibility="Collapsed" Background="#F2000004" Foreground="#E9EBEE" BorderThickness="0" IsReadOnly="True"
                     FontFamily="Consolas" FontSize="13" FontWeight="Normal" TextWrapping="Wrap" VerticalScrollBarVisibility="Auto" Padding="10,8" Focusable="False"/>
            <Border x:Name="BusyShade" Background="#C0000004" Visibility="Collapsed">
              <StackPanel HorizontalAlignment="Center" VerticalAlignment="Center">
                <TextBlock x:Name="BusyText" FontSize="24" Foreground="#FF2BD6" HorizontalAlignment="Center"/>
                <TextBlock x:Name="BusyHint" FontSize="13" FontWeight="Normal" Foreground="#8C939C" HorizontalAlignment="Center" Margin="0,12,0,0" TextWrapping="Wrap" MaxWidth="640" TextAlignment="Center"/>
              </StackPanel>
            </Border>
          </Grid>
        </Border>
      </Border>
      <TextBlock x:Name="Info" Grid.Row="2" Margin="36,0,36,0" Foreground="#8C939C" FontWeight="Normal" FontSize="13" VerticalAlignment="Center" TextTrimming="CharacterEllipsis"/>
      <TextBlock x:Name="Status" Grid.Row="3" Margin="36,0,36,0" Foreground="#00D1C1" FontSize="13" VerticalAlignment="Center" TextTrimming="CharacterEllipsis"/>
      <WrapPanel x:Name="Bar" Grid.Row="4" HorizontalAlignment="Center" Margin="30,4,30,2"/>
      <TextBlock x:Name="Keys" Grid.Row="5" HorizontalAlignment="Center" Foreground="#5A5F66" FontWeight="Normal" FontSize="12" VerticalAlignment="Center"/>
      <Canvas x:Name="ScrollCanvas" Grid.Row="6" Height="46" ClipToBounds="True"/>
      <!-- the cards: the confirm (Enter / Esc) and the done card; the shade dims everything behind them -->
      <Border x:Name="Shade" Grid.RowSpan="7" Background="#C8000000" Visibility="Collapsed"/>
      <Border x:Name="ConfirmCard" Grid.RowSpan="7" HorizontalAlignment="Center" VerticalAlignment="Center" Visibility="Collapsed"
              Background="#000004" BorderBrush="#FF2BD6" BorderThickness="2" Padding="3" MinWidth="440" MaxWidth="820">
        <Border BorderBrush="#A66BFF" BorderThickness="1" Padding="22,14,22,14">
          <StackPanel>
            <TextBlock x:Name="ConfirmHead" FontSize="24" Foreground="#FFFFFF" Margin="0,0,0,10"/>
            <TextBlock x:Name="ConfirmBody" FontSize="13" FontWeight="Normal" Foreground="#E9EBEE" TextWrapping="Wrap" Margin="0,0,0,16"/>
            <StackPanel Orientation="Horizontal" HorizontalAlignment="Right">
              <TextBlock x:Name="ConfirmNo" Foreground="#8C939C" Margin="0,0,26,0" Cursor="Hand"/>
              <TextBlock x:Name="ConfirmYes" Foreground="#000000" Background="#FF2BD6" Padding="10,3" Cursor="Hand"/>
            </StackPanel>
          </StackPanel>
        </Border>
      </Border>
      <Border x:Name="Toast" Grid.RowSpan="7" HorizontalAlignment="Center" VerticalAlignment="Center" Visibility="Collapsed"
              Background="#000004" BorderThickness="3" Padding="34,12,34,14">
        <Border.BorderBrush><SolidColorBrush x:Name="ToastEdge" Color="#FF2BD6"/></Border.BorderBrush>
        <StackPanel>
          <TextBlock x:Name="ToastText" FontSize="34" Foreground="#FFFFFF" HorizontalAlignment="Center"/>
          <TextBlock x:Name="ToastSub" FontSize="13" FontWeight="Normal" Foreground="#B3FFFFFF" HorizontalAlignment="Center" TextTrimming="CharacterEllipsis" MaxWidth="560"/>
          <TextBlock x:Name="ToastHint" FontSize="13" Foreground="#FFFFFF" HorizontalAlignment="Center" Margin="0,10,0,0"/>
          <TextBlock x:Name="ToastArt" FontSize="9" FontWeight="Normal" TextOptions.TextRenderingMode="Grayscale" HorizontalAlignment="Center" Margin="0,12,0,0" Visibility="Collapsed">
            <TextBlock.Foreground>
              <LinearGradientBrush StartPoint="0,0" EndPoint="1,0">
                <GradientStop Color="#A66BFF" Offset="0"/>
                <GradientStop Color="#00D1C1" Offset="1"/>
              </LinearGradientBrush>
            </TextBlock.Foreground>
          </TextBlock>
        </StackPanel>
      </Border>
    </Grid>
  </Viewbox>
</Window>
'@

$win = [Windows.Markup.XamlReader]::Parse($xaml)
$work = [Windows.SystemParameters]::WorkArea
$win.Height = [Math]::Max($win.MinHeight, [Math]::Min($win.Height, $work.Height - 24))
$win.Width = [Math]::Max($win.MinWidth, [Math]::Min($win.Width, $work.Width - 24))
$ui = @{}
foreach ($n in 'Stage', 'Stars', 'Bars', 'Logo', 'Scroller', 'Rows', 'Log', 'BusyShade', 'BusyText', 'BusyHint', 'Info', 'Status', 'Bar', 'Keys', 'ScrollCanvas', 'Shade', 'ConfirmCard', 'ConfirmHead', 'ConfirmBody', 'ConfirmNo', 'ConfirmYes', 'Toast', 'ToastEdge', 'ToastText', 'ToastSub', 'ToastHint', 'ToastArt', 'PreviewBox', 'PreviewImg') { $ui[$n] = $win.FindName($n) }
$icon = Join-Path $Root 'tools\launcher\vibecheck.ico'
if (Test-Path -LiteralPath $icon) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$icon) } catch { } }

# the engine all the extra looks share: Mod-Menu runs, data rules, settings, music, previews, tests
$VmlName = 'retro'
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
$S.Rows = @(); $S.Cur = -1; $S.CurKey = $null

# ---- the demo bits ----
$fx = New-Object RetroFx $ui.Stars, $ui.Bars, $ui.ScrollCanvas, 960, 680, 66, 32
function Draw-Logo([string]$Version, [string]$Build) {
    if ($S.LogoFor -eq "$Version/$Build") { return }   # a reload doesn't redraw (or restart) the logo
    $S.LogoFor = "$Version/$Build"
    $fx.ClearLogo($ui.Logo)
    # reads top to bottom: madvillainwill presents / ViBECHECK / MOD LOADER v4.9 (build 393)
    $top = 'madvillainwill presents'
    $w0 = [RetroFx]::PixelWidth($top, 3)
    [void]$fx.DrawPixelText($ui.Logo, $top, 3, [Math]::Round((960 - $w0) / 2), 3, $false, (Brush '#A66BFF'), (Brush '#2A0A3A'))
    $px = 10; $word = 'ViBECHECK'
    $w = [RetroFx]::PixelWidth($word, $px)
    [void]$fx.DrawPixelText($ui.Logo, $word, $px, [Math]::Round((960 - $w) / 2), 34, $true, $null, (Brush '#2A0A3A'))
    $sub = (Get-LoaderName) -replace '^ViBECHECK ', ''
    $w2 = [RetroFx]::PixelWidth($sub, 3)
    [void]$fx.DrawPixelText($ui.Logo, $sub, 3, [Math]::Round((960 - $w2) / 2), 112, $false, (Brush '#E9EBEE'), (Brush '#3A0F4F'))
}
function Set-Scroller {
    $t = '          ' + (T 'retro_scroll' $Creators (Get-LoaderName)) + '          '
    if ($S.ScrollText -eq $t) { return }   # same text after a reload: keep it rolling where it is
    $S.ScrollText = $t
    $fx.SetScroll($t, 22)
}

# ---- the log: the status line shows the last line, L opens the whole thing ----
function Add-Log([string]$Line) {
    [void]$S.LogLines.Add($Line)
    $ui.Log.AppendText($Line + [Environment]::NewLine)
    $ui.Log.ScrollToEnd()
    if ($Line.Trim() -and -not $S.Busy) { $ui.Status.Text = $Line.Trim(); $ui.Status.Foreground = Brush '#00D1C1' }
}
function Clear-Log { $ui.Log.Clear() }
function Show-Log([bool]$On) { $ui.Log.Visibility = if ($On) { 'Visible' } else { 'Collapsed' }; Update-Buttons }

$cursorOn = $true
$blink = New-Object Windows.Threading.DispatcherTimer
$blink.Interval = [TimeSpan]::FromMilliseconds(420)
$blink.Add_Tick({
    $script:cursorOn = -not $script:cursorOn
    if ($S.Busy) { $ui.BusyText.Text = $S.BusyWhat + $(if ($script:cursorOn) { ' ' + [char]0x2588 } else { '  ' }) }
})
function Set-Busy([bool]$On, [string]$What) {
    $S.Busy = $On
    $S.BusyWhat = $What
    $ui.BusyShade.Visibility = if ($On) { 'Visible' } else { 'Collapsed' }
    $ui.BusyText.Text = $What
    $ui.BusyHint.Text = if ($What -and $What -eq (T 'gui_working')) { T 'gui_patience' } else { '' }
    if ($On) { $blink.Start() } else { $blink.Stop() }
    Update-Buttons
}

# ---- the cards ----
function Show-Confirm([string]$Title, [string]$Body, [string]$Accent, [scriptblock]$OnYes) {
    $S.Confirm = $OnYes
    $ui.ConfirmHead.Text = $Title
    $ui.ConfirmBody.Text = $Body
    $ui.ConfirmNo.Text = '[ESC] ' + (T 'gui_cancel')
    $ui.ConfirmYes.Text = '[ENTER] ' + (T 'gui_ok')
    $ui.ConfirmCard.BorderBrush = Brush $Accent
    $ui.ConfirmYes.Background = Brush $Accent
    $ui.Shade.Visibility = 'Visible'; $ui.ConfirmCard.Visibility = 'Visible'
}
function Close-Confirm([bool]$Yes) {
    $go = $S.Confirm
    $S.Confirm = $null
    $ui.ConfirmCard.Visibility = 'Collapsed'; $ui.Shade.Visibility = 'Collapsed'
    if ($Yes -and $go) { & $go }
}
$ui.ConfirmYes.Add_MouseLeftButtonUp({ Close-Confirm $true })
$ui.ConfirmNo.Add_MouseLeftButtonUp({ Close-Confirm $false })

function Show-Toast([bool]$Ok, [string]$Sub, [switch]$Freeze, [switch]$Close) {
    $ui.ToastText.Text = if ($Ok) { T 'gui_success' } else { T 'gui_check_log' }
    $ui.ToastSub.Text = $Sub
    $ui.ToastSub.Visibility = if ($Sub) { 'Visible' } else { 'Collapsed' }
    $stay = $Ok -and $Close   # after apply / fix / remove all: right click closes, left click or Esc returns
    $ui.ToastHint.Text = T 'gui_click_close'
    $ui.ToastHint.Visibility = if ($stay) { 'Visible' } else { 'Collapsed' }
    $ui.ToastArt.Text = $DoneArt
    $ui.ToastArt.Visibility = if ($Ok) { 'Visible' } else { 'Collapsed' }
    $ui.Toast.Visibility = 'Visible'
    $ui.Toast.BeginAnimation([Windows.UIElement]::OpacityProperty, $null); $ui.Toast.Opacity = 1
    if ($stay) { $ui.Shade.Visibility = 'Visible' }
    # the edge flashes through the palette, like a trainer's "ACTIVATED"
    $cols = if ($Ok) { '#FF2BD6', '#A66BFF', '#00D1C1', '#FFFFFF' } else { '#FF2A2A', '#7A0000' }
    $anim = New-Object Windows.Media.Animation.ColorAnimationUsingKeyFrames
    for ($i = 0; $i -lt $cols.Count; $i++) {
        [void]$anim.KeyFrames.Add((New-Object Windows.Media.Animation.DiscreteColorKeyFrame ([Windows.Media.ColorConverter]::ConvertFromString($cols[$i])), ([Windows.Media.Animation.KeyTime]::FromTimeSpan([TimeSpan]::FromSeconds(0.12 * $i)))))
    }
    $anim.Duration = [TimeSpan]::FromSeconds(0.12 * $cols.Count)
    $anim.RepeatBehavior = [Windows.Media.Animation.RepeatBehavior]::Forever
    if ($Freeze) { $ui.ToastEdge.Color = [Windows.Media.ColorConverter]::ConvertFromString($cols[0]) } else { $ui.ToastEdge.BeginAnimation([Windows.Media.SolidColorBrush]::ColorProperty, $anim) }
    if ($Freeze) { return }
    $S.DoneClose = $stay
    if (-not $stay) {
        # a setting change or a stop part way: the card goes by itself; a stop opens the log
        $ui.Toast.BeginAnimation([Windows.UIElement]::OpacityProperty, (New-Anim @(1, 0.66, 0.33, 0) @(2.4, 2.55, 2.7, 2.85)))
        $hide = New-Object Windows.Threading.DispatcherTimer
        $hide.Interval = [TimeSpan]::FromSeconds(2.9)
        $hide.Add_Tick({ param($sender) $sender.Stop(); if (-not $S.DoneClose) { $ui.Toast.Visibility = 'Collapsed' } })
        $hide.Start()
        if (-not $Ok) { Show-Log $true }
    }
}
function Hide-DoneCard {
    $S.DoneClose = $false
    $ui.Toast.Visibility = 'Collapsed'; $ui.Shade.Visibility = 'Collapsed'
}

# ---- the menu rows ----
function New-Tb([string]$Colour, [double]$Size = 15) {
    $tb = New-Object Windows.Controls.TextBlock
    $tb.Foreground = Brush $Colour; $tb.FontSize = $Size; $tb.VerticalAlignment = 'Center'
    $tb.TextWrapping = 'NoWrap'
    $tb
}
function New-Row([string]$Kind) {
    $g = New-Object Windows.Controls.Grid
    $g.Height = 22
    foreach ($w in 42, -1, 270, 190) {
        $cd = New-Object Windows.Controls.ColumnDefinition
        $cd.Width = if ($w -lt 0) { New-Object Windows.GridLength 1, ([Windows.GridUnitType]::Star) } else { New-Object Windows.GridLength $w }
        [void]$g.ColumnDefinitions.Add($cd)
    }
    $parts = @()
    for ($i = 0; $i -lt 4; $i++) {
        $tb = New-Tb '#E9EBEE'
        [Windows.Controls.Grid]::SetColumn($tb, $i)
        if ($i -eq 0) { $tb.Margin = '8,0,0,0' }
        if ($i -eq 3) { $tb.Margin = '12,0,8,0' }
        [void]$g.Children.Add($tb); $parts += $tb
    }
    $b = New-Object Windows.Controls.Border
    $b.Child = $g; $b.Background = Brush '#00000000'; $b.Cursor = 'Hand'
    $r = @{ Kind = $Kind; Border = $b; Parts = $parts; Index = $S.Rows.Count }
    $b.Tag = $r
    $b.Add_MouseEnter({ param($sender) if ($sender.Tag.Kind -ne 'header' -and -not (Test-Locked)) { Select-Row $sender.Tag.Index $false } })
    $b.Add_MouseLeftButtonUp({ param($sender) if (-not (Test-Locked)) { Invoke-Row $sender.Tag 'toggle' } })
    # the version / value column: left click steps forward, right click back
    $parts[2].Add_MouseLeftButtonUp({ param($sender, $e) $e.Handled = $true; if (-not (Test-Locked)) { Invoke-Row $sender.Parent.Parent.Tag 'next' } })
    $parts[2].Add_MouseRightButtonUp({ param($sender, $e) $e.Handled = $true; if (-not (Test-Locked)) { Invoke-Row $sender.Parent.Parent.Tag 'prev' } })
    $r
}
function Set-Runs($tb, $runs) {
    # $runs = text, colour, text, colour...
    $tb.Inlines.Clear()
    for ($i = 0; $i -lt $runs.Count; $i += 2) {
        $run = New-Object Windows.Documents.Run ([string]$runs[$i])
        $run.Foreground = Brush $runs[$i + 1]
        [void]$tb.Inlines.Add($run)
    }
}
$Dots = ' ' + ('.' * 120)
function Paint-Row($r) {
    $sel = ($r.Index -eq $S.Cur)
    $ink = { param($c) if ($sel) { '#000000' } else { $c } }
    $p = $r.Parts
    if ($sel) {
        $g = New-Object Windows.Media.LinearGradientBrush
        $g.StartPoint = '0,0'; $g.EndPoint = '1,0'
        [void]$g.GradientStops.Add((New-Object Windows.Media.GradientStop ([Windows.Media.ColorConverter]::ConvertFromString('#FF2BD6')), 0))
        [void]$g.GradientStops.Add((New-Object Windows.Media.GradientStop ([Windows.Media.ColorConverter]::ConvertFromString('#A66BFF')), 0.6))
        [void]$g.GradientStops.Add((New-Object Windows.Media.GradientStop ([Windows.Media.ColorConverter]::ConvertFromString('#00D1C1')), 1))
        $r.Border.Background = $g
    } else { $r.Border.Background = Brush '#00000000' }
    switch ($r.Kind) {
        'header' {
            $p[0].Text = ''
            Set-Runs $p[1] @(('== ' + $r.Title + ' =='), '#00D1C1', $(if ($r.OnText) { '   ' + $r.OnText } else { '' }), '#5A5F66')
            $p[2].Text = ''; $p[3].Text = ''
        }
        'setting' {
            $pending = $S.SetPending[$r.Key]
            $p[0].Text = '>'; $p[0].Foreground = Brush (& $ink '#A66BFF')
            Set-Runs $p[1] @($r.Setting.Label, (& $ink '#E9EBEE'), $Dots, (& $ink '#3A3F46'))
            $p[2].Text = '< ' + (& $r.Setting.Show (Get-SettingValue $r.Setting)) + ' >'
            $p[2].Foreground = Brush (& $ink '#00D1C1')
            $p[3].Text = if ($pending) { '* ' + (T 'gui_working').Split('.')[0] } else { '' }
            $p[3].Foreground = Brush (& $ink '#FFE14D')
        }
        'mod' {
            $on = [bool]$S.Sel[$r.Key]
            $p[0].Text = if ($on) { '[X]' } else { '[ ]' }
            $p[0].Foreground = Brush (& $ink $(if ($on) { '#FF2BD6' } else { '#5A5F66' }))
            $tag = ''
            if ($r.Members.Count -eq 1 -and $r.Base.experimental) { $tag = ' (' + (T 'gui_experimental') + ')' }
            if ($r.Members.Count -eq 1 -and $r.Base.retired) { $tag = ' (' + (T 'tag_retired') + ')' }
            Set-Runs $p[1] @((Get-Nice $r.Base.title), (& $ink $(if ($on) { '#FFFFFF' } else { '#B0B5BC' })), $tag, (& $ink '#FF2BD6'), $Dots, (& $ink '#3A3F46'))
            if ($r.Options.Count -gt 1) {
                $o = @($r.Options | Where-Object { $_.Tag -eq $S.Pick[$r.Key] })[0]
                if (-not $o) { $o = $r.Options[0] }
                $p[2].Text = '< ' + $o.Label + ' >'
                $p[2].Foreground = Brush (& $ink $(if ($on) { '#00D1C1' } else { '#3E6F6B' }))
            } else { $p[2].Text = '' }
            # what Apply would do to it, else its state
            $change = Get-RowChange $r
            if ($change) { $p[3].Text = '* ' + $change; $p[3].Foreground = Brush (& $ink '#FFE14D') }
            else { $inst = Get-Installed $r.Members; $p[3].Text = Get-StateText $inst; $p[3].Foreground = Brush (& $ink (Get-StateColour $inst)) }
        }
    }
}
function Build-List {
    $ui.Rows.Children.Clear()
    $S.Rows = @()
    $add = { param($r) $S.Rows += $r; [void]$ui.Rows.Children.Add($r.Border) }
    $h = New-Row 'header'; $h.Title = (T 'retro_settings').ToUpper(); & $add $h
    foreach ($st in (Get-Settings)) { $r = New-Row 'setting'; $r.Key = $st.Key; $r.Setting = $st; & $add $r }
    $lastCat = $null
    foreach ($m in (Get-ModRows)) {
        if ($m.Category -ne $lastCat) {
            $lastCat = $m.Category
            $h = New-Row 'header'; $h.Title = (Get-CategoryTitle $m.Category).ToUpper(); $h.Cat = $m.Category; $h.Groups = @(); & $add $h
            $head = $h
        }
        $head.Groups += $m.Key
        $r = New-Row 'mod'
        foreach ($k in 'Key', 'Members', 'Base', 'Themes', 'Options', 'Category') { $r[$k] = $m[$k] }
        & $add $r
    }
    $S.Cur = -1
    $want = 0
    for ($i = 0; $i -lt $S.Rows.Count; $i++) { if ($S.Rows[$i].Kind -ne 'header') { if (-not $want) { $want = $i }; if ($S.CurKey -and $S.Rows[$i].Key -eq $S.CurKey) { $want = $i; break } } }
    foreach ($r in $S.Rows) { Paint-Row $r }
    Select-Row $want $true
    Update-Counts
    Update-Buttons
}
function Update-Counts {
    foreach ($r in $S.Rows) {
        if ($r.Kind -eq 'header' -and $r.Groups) { $r.OnText = T 'gui_on_count' @($r.Groups | Where-Object { $S.Sel[$_] }).Count; Paint-Row $r }
    }
}
function Select-Row([int]$i, [bool]$Scroll) {
    if ($i -lt 0 -or $i -ge $S.Rows.Count) { return }
    $old = $S.Cur
    $S.Cur = $i
    if ($old -ge 0 -and $old -lt $S.Rows.Count) { Paint-Row $S.Rows[$old] }
    $r = $S.Rows[$i]
    Paint-Row $r
    $S.CurKey = $r.Key
    if ($Scroll) { $r.Border.BringIntoView() }
    $ui.Info.Text = switch ($r.Kind) { 'mod' { Get-Tip (Get-RowMod $r) } 'setting' { $r.Setting.Tip } default { '' } }
    Update-Preview $r
}
function Update-Preview($r) {
    $f = Get-PreviewFile $r
    if (-not $f) { $ui.PreviewBox.Visibility = 'Collapsed'; return }
    try { $ui.PreviewImg.Source = New-PreviewBitmap $f 320; $ui.PreviewBox.Visibility = 'Visible' } catch { $ui.PreviewBox.Visibility = 'Collapsed' }
}
function Move-Cursor([int]$Dir, [int]$Steps = 1) {
    $i = $S.Cur
    for ($k = 0; $k -lt $Steps; $k++) {
        $j = $i
        do { $j += $Dir } while ($j -ge 0 -and $j -lt $S.Rows.Count -and $S.Rows[$j].Kind -eq 'header')
        if ($j -lt 0 -or $j -ge $S.Rows.Count) { break }
        $i = $j
    }
    if ($i -ne $S.Cur) { Select-Row $i $true }
    # at the top, show the settings header too
    if ($Dir -lt 0 -and $i -le 1) { $ui.Scroller.ScrollToTop() }
}
function Invoke-Row($r, [string]$What) {
    if (-not $r -or $r.Kind -eq 'header') { return }
    if ($r.Index -ne $S.Cur) { Select-Row $r.Index $false }
    if ($r.Kind -eq 'setting') {
        $vals = @($r.Setting.Values | ForEach-Object { [string]$_ })
        $i = [Array]::IndexOf($vals, [string](Get-SettingValue $r.Setting))
        $i = if ($What -eq 'prev') { ($i - 1 + $vals.Count) % $vals.Count } else { ($i + 1) % $vals.Count }
        Set-SettingValue $r.Setting $vals[$i]
        Paint-Row $r
        return
    }
    # a mod row: toggle switches it on/off, next/prev pick the version (remembered while off)
    if ($What -eq 'toggle') { Set-RowOn $r (-not $S.Sel[$r.Key]) }
    elseif ($r.Options.Count -lt 2) { if ($What -eq 'next') { Set-RowOn $r $true } else { Set-RowOn $r $false } }
    else {
        $tags = @($r.Options | ForEach-Object { $_.Tag })
        $i = [Array]::IndexOf($tags, [string]$S.Pick[$r.Key])
        $i = if ($What -eq 'prev') { ($i - 1 + $tags.Count) % $tags.Count } else { ($i + 1) % $tags.Count }
        Set-RowPick $r $tags[$i]
    }
    Paint-Row $r
    Select-Row $r.Index $false   # the info line follows the picked version
    Update-Counts
    Update-Buttons
}

# ---- the hotkey bar ----
$BarKeys = 'A', 'F', 'X', 'P', 'R', 'T', 'N', 'M', 'V', 'L', 'ESC'
$S.BarItems = @{}
foreach ($k in $BarKeys) {
    $tb = New-Tb '#E9EBEE' 13
    $tb.Margin = '0,0,16,4'; $tb.Cursor = 'Hand'; $tb.Tag = $k
    $tb.Add_MouseEnter({ param($sender) if ($sender.IsEnabled) { $sender.Background = Brush '#33FF2BD6' } })
    $tb.Add_MouseLeave({ param($sender) $sender.Background = $null })
    $tb.Add_MouseLeftButtonUp({ param($sender) if (-not $S.Confirm -and -not $S.DoneClose) { Invoke-Hotkey $sender.Tag } })
    [void]$ui.Bar.Children.Add($tb)
    $S.BarItems[$k] = $tb
}
function Set-BarItem([string]$Key, [string]$Label, [bool]$On) {
    $tb = $S.BarItems[$Key]
    Set-Runs $tb @(('[' + $Key + '] '), $(if ($On) { '#FF2BD6' } else { '#3A3F46' }), $Label, $(if ($On) { '#E9EBEE' } else { '#4A4F58' }))
    $tb.IsEnabled = $On
}
function Update-Buttons {
    if (-not $S.BarItems -or -not $S.BarItems.Count) { return }
    $a = Get-ActionState
    Set-BarItem 'A' $(if ($a.Changes) { T 'gui_apply_n' $a.Changes } else { T 'gui_apply' }) $a.Apply
    Set-BarItem 'F' (T 'gui_fix' $a.Broken) $a.Fix
    Set-BarItem 'X' (T 'gui_remove_all') $a.RemoveAll
    Set-BarItem 'P' (T 'gui_profile') $a.Profile
    Set-BarItem 'R' (T 'gui_refresh') (-not $S.Child)
    Set-BarItem 'T' (T 'gui_advanced') $true
    Set-BarItem 'N' (T 'retro_normal') (-not $S.Child)
    Set-BarItem 'M' $(if ($S.Muted) { T 'retro_music_off' } else { T 'retro_music_on' }) $true
    Set-BarItem 'V' ((T 'gui_previews') + $(if ($S.Previews) { ' [X]' } else { ' [ ]' })) $true
    Set-BarItem 'L' (T 'gui_log') $true
    Set-BarItem 'ESC' (T 'retro_quit') (-not $S.Child)
    if ($a.Running) { $ui.Status.Text = T 'gui_game_running'; $ui.Status.Foreground = Brush '#FF2A2A' }
    elseif ($ui.Status.Text -eq (T 'gui_game_running')) { $ui.Status.Text = '' }
}

# ---- the core's hooks ----
function On-Data {
    Draw-Logo ([string]$S.Data.version) ([string]$S.Data.build)
    Set-Scroller
    $ui.Keys.Text = T 'retro_keys'
    Build-List
}
function On-Selection {
    foreach ($r in $S.Rows) { Paint-Row $r }
    Select-Row $S.Cur $false
    Update-Counts; Update-Buttons
}
function On-PreviewChanged { if ($S.Cur -ge 0) { Update-Preview $S.Rows[$S.Cur] } }

function Invoke-Hotkey([string]$Key) {
    $item = $S.BarItems[$Key]
    if ($item -and -not $item.IsEnabled) { return }
    switch ($Key) {
        'A' { Invoke-Apply }
        'F' { Invoke-Fix }
        'X' { Invoke-RemoveAll }
        'P' { Use-NextProfile }   # each press loads the next profile into the list (R puts it back)
        'R' { Invoke-Refresh }
        'T' { Open-TextMenu }
        'N' { Open-Look 'Install-Gui.ps1' }
        'M' { Switch-Music }
        'L' { Show-Log ($ui.Log.Visibility -ne 'Visible') }
        'V' { Switch-Previews }
        'ESC' { if ($ui.Log.Visibility -eq 'Visible') { Show-Log $false } else { Close-Window } }
    }
}

# ---- keyboard and mouse ----
# one key press, from the keyboard or from -TestKeys; returns whether the window used it
function Invoke-Key([string]$k) {
    if ($S.Confirm) { if ($k -eq 'Return' -or $k -eq 'Space') { Close-Confirm $true } elseif ($k -eq 'Escape') { Close-Confirm $false }; return $true }
    if ($S.DoneClose) { if ($k -eq 'Escape' -or $k -eq 'Return' -or $k -eq 'Space') { Hide-DoneCard }; return $true }
    if ($k -eq 'M') { Switch-Music; return $true }
    if ($k -eq 'L') { Invoke-Hotkey 'L'; return $true }
    if ($k -eq 'V') { Switch-Previews; return $true }
    if ($ui.Log.Visibility -eq 'Visible' -and $k -eq 'Escape') { Show-Log $false; return $true }
    if ($S.Child -or -not $S.Data) { return $true }
    $cur = if ($S.Cur -ge 0) { $S.Rows[$S.Cur] } else { $null }
    switch ($k) {
        'Up' { Move-Cursor -1 }
        'Down' { Move-Cursor 1 }
        'PageUp' { Move-Cursor -1 12 }
        'PageDown' { Move-Cursor 1 12 }
        'Home' { Move-Cursor -1 999 }
        'End' { Move-Cursor 1 999 }
        'Left' { Invoke-Row $cur 'prev' }
        'Right' { Invoke-Row $cur 'next' }
        'Space' { Invoke-Row $cur 'toggle' }
        'Return' { Invoke-Row $cur 'toggle' }
        'Escape' { Invoke-Hotkey 'ESC' }
        'Q' { Invoke-Hotkey 'ESC' }
        default { if ($k -in 'A', 'F', 'X', 'P', 'R', 'T', 'N') { Invoke-Hotkey $k } else { return $false } }
    }
    $true
}
$win.Add_PreviewKeyDown({
    param($sender, $e)
    $k = [string]$e.Key
    if ($k -eq 'System') { $k = [string]$e.SystemKey }
    $e.Handled = [bool](Invoke-Key $k)
})
$win.Add_PreviewMouseDown({
    param($sender, $e)
    if (-not $S.DoneClose) { return }
    $e.Handled = $true
    if ($e.ChangedButton -eq 'Right') { Close-Window } else { Hide-DoneCard }
})
$win.Add_Closing({
    param($sender, $e)
    if ($S.Child) { $e.Cancel = $true; return }   # never walk away from a running install
    $fx.Stop()
    if ($S.Player) { try { $S.Player.Stop(); $S.Player.Close() } catch { } }
})

# ---- the tests' hooks (-TestKeys): mouse stand-ins and what to print ----
function Send-TestToken([string]$Token) {
    $what, $arg = $Token -split ':', 2
    switch ($what) {
        'Bar' { Send-Click $S.BarItems[$arg] }
        'Ver' { Send-Click $S.Rows[[int]$arg].Parts[2] }
        'RVer' { Send-Click $S.Rows[[int]$arg].Parts[2] 'Right' }
        'Hover' { Send-Hover $S.Rows[[int]$arg].Border }
        default { Send-Click $S.Rows[[int]$arg].Border }
    }
}
function Get-TestState([string]$When) {
    if ($When -eq 'where') { return ('row {0} ({1})' -f $S.Cur, $S.Rows[$S.Cur].Key) }
    'TOAST: ' + $(if ($ui.Toast.Visibility -eq 'Visible') { $ui.ToastText.Text } else { '-' })
    'PREVIEW: ' + $ui.PreviewBox.Visibility
}

$ui.Keys.Text = ''
if ($SelfTestPng) {
    $d = Get-ListNow
    if (-not $d) { 'SELFTEST FAILED: no mod list'; return }
    Use-Data $d
    Move-Cursor 1 9
    Add-Log 'Self-test render.'
    $fx.SetScrollPos(40)
    if ($ConfirmTest) { Show-Confirm (T 'gui_confirm_title') ("+  " + (T 'plan_install') + "  Minimap`n~  " + (T 'plan_switch') + "  VCCC-DarkMode  ->  VCCC-DarkMode-Silver`n-  " + (T 'plan_remove') + "  VCCC-SkillHUD") '#FF2BD6' { } }
    if ($ToastTest) { Show-Toast ($ToastTest -like 'ok*') $(if ($ToastTest -like 'ok*') { 'Minimap angle set to Top down.' } else { '' }) -Freeze -Close }
    $fx.Frame(1.7, 0)
    [void](Use-Headless 960 680)
    Save-Png $ui.Stage 960 680 $SelfTestPng
    "rendered $SelfTestPng"
    return
}
if ($TestKeys) { Start-TestKeys 960 680; return }
Start-GameWatch
$win.Add_ContentRendered({ $fx.Start(); Initialize-Music (Join-Path $PSScriptRoot 'retro_tune.wav') 'retro'; Load-Data })
[void]$win.ShowDialog()
