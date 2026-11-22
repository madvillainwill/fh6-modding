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

# the same child-process runner as the normal window: output lines land in a queue the window drains on a timer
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

$S = @{ Data = $null; Text = @{}; Sel = @{}; Pick = @{}; Theme = $null; Child = $null; OnDone = $null; Out = $null; Celebrate = $false; JobLines = $null; CloseOnSuccess = $false
        Rows = @(); Cur = -1; CurKey = $null; SetPending = [ordered]@{}; Confirm = $null; DoneClose = $false; Player = $null; Muted = $false; Busy = $false; ProfileIdx = 0; LogLines = (New-Object System.Collections.ArrayList) }
$PrefsFile = Join-Path $Root 'backups\retro.json'
try { $S.Muted = [bool](Get-Content -LiteralPath $PrefsFile -Raw | ConvertFrom-Json).muted } catch { }
# previews: the same switch and pictures as the normal window (previews\<mod>.png or .jpg, a version falls back to its base)
$UiPrefs = Join-Path $Root 'backups\ui.json'
$PreviewDir = Join-Path $Root 'previews'
$S.Previews = $false
try { $S.Previews = [bool](Get-Content -LiteralPath $UiPrefs -Raw | ConvertFrom-Json).previews } catch { }

# the tests never put a window on screen: the stage comes out of the window and gets laid out on its own
$S0Headless = [bool]($SelfTestPng -or $TestKeys)
function Use-Headless {
    $vb = $win.Content
    $win.Content = $null
    # what the window passed down (font, colour, crisp text) goes on the stage itself
    [Windows.Documents.TextElement]::SetFontFamily($vb, $win.FontFamily)
    [Windows.Documents.TextElement]::SetFontSize($vb, $win.FontSize)
    [Windows.Documents.TextElement]::SetFontWeight($vb, $win.FontWeight)
    [Windows.Documents.TextElement]::SetForeground($vb, $win.Foreground)
    [Windows.Media.TextOptions]::SetTextFormattingMode($vb, 'Display')
    [Windows.Media.TextOptions]::SetTextRenderingMode($vb, 'Aliased')
    $vb.Measure((New-Object Windows.Size 960, 680))
    $vb.Arrange((New-Object Windows.Rect 0, 0, 960, 680))
    $vb.UpdateLayout()
    $vb
}
function Close-Window {
    if ($S0Headless) { [Windows.Threading.Dispatcher]::CurrentDispatcher.InvokeShutdown() } else { $win.Close() }
}
function T([string]$Key) {
    $s = $S.Text[$Key]
    if ($null -eq $s) { return $Key }
    if ($args.Count) { try { return ($s -f $args) } catch { return $s } }
    $s
}
function Brush([string]$Hex) { New-Object Windows.Media.SolidColorBrush ([Windows.Media.ColorConverter]::ConvertFromString($Hex)) }
function New-Anim([double[]]$Values, [double[]]$Times) {
    $a = New-Object Windows.Media.Animation.DoubleAnimationUsingKeyFrames
    for ($i = 0; $i -lt $Values.Count; $i++) {
        [void]$a.KeyFrames.Add((New-Object Windows.Media.Animation.DiscreteDoubleKeyFrame $Values[$i], ([Windows.Media.Animation.KeyTime]::FromTimeSpan([TimeSpan]::FromSeconds($Times[$i])))))
    }
    $a
}

# ---- the demo bits ----
$fx = New-Object RetroFx $ui.Stars, $ui.Bars, $ui.ScrollCanvas, 960, 680, 66, 32
# always this casing: ViBECHECK MOD LOADER v4.9 (build 393); version from the VERSION file, build = commit count
function Get-LoaderName {
    $t = 'ViBECHECK MOD LOADER v' + [string]$S.Data.version
    if ($S.Data.build) { $t += ' (build ' + $S.Data.build + ')' }
    $t
}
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
# the scroller: credits for the creators some of these mods grew out of (same names as the README)
$Creators = 'HUUSTL3R, Extressado, MikeSaito, Bigdaddy2I42, TheBlackHand666, TigerHix, MadMERCY, RevoluSound Team'
function Set-Scroller {
    $t = '          ' + (T 'retro_scroll' $Creators (Get-LoaderName)) + '          '
    if ($S.ScrollText -eq $t) { return }   # same text after a reload: keep it rolling where it is
    $S.ScrollText = $t
    $fx.SetScroll($t, 22)
}

# ---- music: scripts\retro_tune.wav on loop, quiet; built by tools\make_retro_tune.py the first time ----
$Tune = Join-Path $PSScriptRoot 'retro_tune.wav'
function Save-Prefs {
    if ($S0Headless) { return }
    try {
        New-Item -ItemType Directory -Force (Split-Path $PrefsFile) | Out-Null
        [IO.File]::WriteAllText($PrefsFile, (@{ muted = $S.Muted } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
    } catch { }
}
function Start-Music {
    if ($S.Player -or -not (Test-Path -LiteralPath $Tune)) { return }
    $p = New-Object Windows.Media.MediaPlayer
    $p.Volume = if ($TestKeys) { 0 } else { 0.11 }
    if ($TestKeys) { $p.Add_MediaOpened({ Add-Log ('Music: opened, ' + [Math]::Round($S.Player.NaturalDuration.TimeSpan.TotalSeconds, 1) + ' s') }) }
    $p.Add_MediaEnded({ $S.Player.Position = [TimeSpan]::Zero; $S.Player.Play() })
    $p.Add_MediaFailed({ param($sender, $e) [void]$S.LogLines.Add('Music: ' + $e.ErrorException.Message); $ui.Log.AppendText('Music: ' + $e.ErrorException.Message + [Environment]::NewLine) })
    $p.Open([Uri]$Tune)
    $S.Player = $p
    if (-not $S.Muted) { $p.Play() }
}
function Switch-Music {
    $S.Muted = -not $S.Muted
    Save-Prefs
    if ($S.Player) { if ($S.Muted) { $S.Player.Pause() } else { $S.Player.Play() } }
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
function Initialize-Music {
    if (Test-Path -LiteralPath $Tune) { Start-Music; return }
    # no tune yet: build it in the background (needs Python + numpy); no Python = no music, nothing else changes
    try { $S.TuneBuild = New-Object VibeChild 'python', ("-I `"" + (Join-Path $Root 'tools\make_retro_tune.py') + "`" --out `"$Tune`""); $tuneTimer.Start() } catch { }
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

# ---- running Mod-Menu.ps1 modes (as in the normal window) ----
$timer = New-Object Windows.Threading.DispatcherTimer
$timer.Interval = [TimeSpan]::FromMilliseconds(150)
$timer.Add_Tick({
    $c = $S.Child
    if (-not $c) { $timer.Stop(); return }
    $line = $null
    while ($c.Lines.TryDequeue([ref]$line)) { if ($S.Out) { [void]$S.Out.Add($line) } else { Add-Log $line }; if ($S.JobLines) { [void]$S.JobLines.Add($line) } }
    if ($c.Finished) {
        while ($c.Lines.TryDequeue([ref]$line)) { if ($S.Out) { [void]$S.Out.Add($line) } else { Add-Log $line }; if ($S.JobLines) { [void]$S.JobLines.Add($line) } }
        $timer.Stop()
        $S.Child = $null
        $done = $S.OnDone; $out = $S.Out
        $cel = $S.Celebrate; $jl = $S.JobLines; $close = $S.CloseOnSuccess
        $S.OnDone = $null; $S.Out = $null; $S.JobLines = $null
        Set-Busy $false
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
    $S.Out = if ($Capture) { New-Object System.Collections.ArrayList } else { $null }
    $S.Celebrate = -not $Capture -and $ModeArgs -notmatch '^-(ListJson|PlanJson|SetTheme)\b'
    $S.JobLines = if ($S.Celebrate) { New-Object System.Collections.ArrayList } else { $null }
    Set-Busy $true $BusyText
    $S.Child = New-Object VibeChild 'powershell.exe', "-NoProfile -ExecutionPolicy Bypass -File `"$Menu`" $ModeArgs$Pass"
    $timer.Start()
}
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

# what the normal window's log turns into when a job goes through; here it sits on the success card
$DoneArt = @'
__   __                                       _          _  _  _  _                                         _
\ \ / / ___  __ _  __ _  __ _  __ _  __ _    | |__  ___ (_)(_)(_)(_)   __ __ __  ___     __ _  ___  ___  __| |
 \ V / / -_)/ _` |/ _` |/ _` |/ _` |/ _` |   | '_ \/ _ \| || || || |   \ V  V / / -_)   / _` |/ _ \/ _ \/ _` |
  |_|  \___|\__,_|\__,_|\__,_|\__,_|\__,_|   |_.__/\___/|_||_||_||_|    \_/\_/  \___|   \__, |\___/\___/\__,_|
                                                                                        |___/
'@
function Show-Toast([bool]$Ok, [string]$Sub, [switch]$Freeze, [switch]$Close) {
    $ui.ToastText.Text = if ($Ok) { T 'gui_success' } else { T 'gui_check_log' }
    $ui.ToastSub.Text = $Sub
    $ui.ToastSub.Visibility = if ($Sub) { 'Visible' } else { 'Collapsed' }
    $stay = $Ok -and $Close   # after apply / fix / remove all: right click closes, left click or Esc returns
    $ui.ToastHint.Text = T 'gui_click_close'
    $ui.ToastHint.Visibility = if ($stay) { 'Visible' } else { 'Collapsed' }
    $ui.ToastArt.Text = $DoneArt.Replace("`r", '')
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

# ---- mod data (the same rules as the normal window) ----
function Get-StateColour($m) {
    if (-not $m) { return '#5A5F66' }
    switch ($m.state) { 'installed' { '#E9EBEE' } 'broken' { if ($m.updateOnly) { '#4FC3F7' } else { '#FFB020' } } default { '#5A5F66' } }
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
function Get-ThemeName([string]$name) { (($name -split '-') | ForEach-Object { if ($_) { $_.Substring(0, 1).ToUpper() + $_.Substring(1) } }) -join ' ' }
function Set-RowSelection([string]$Key, [bool]$Themes, [string]$Base) {
    if ($Themes) { $S.Sel[$Key] = 'VCCC-LoadingScreens'; if ($S.Pick[$Key]) { $S.Theme = $S.Pick[$Key] } }
    else { $S.Sel[$Key] = if ($S.Pick[$Key]) { $S.Pick[$Key] } elseif ($Base) { $Base } else { $Key } }
}
function Reset-Picks {
    $S.Pick = @{}
    foreach ($g in (Get-Groups).GetEnumerator()) {
        $i = Get-Installed $g.Value
        $base = @($g.Value | Where-Object { $_.name -eq $g.Key })[0]
        $S.Pick[$g.Key] = if ($i) { $i.name } elseif ($base) { $base.name } else { $g.Value[0].name }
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
    $n
}
function Get-Tip($m) {
    $t = $m.description
    if ($m.hint) { $t += '  > ' + $m.hint }
    ($t -replace '\s*[\r\n]+\s*', ' ')
}

# ---- the settings rows (each one is a Mod-Menu -Set* switch) ----
function Get-Settings {
    $d = $S.Data
    $list = @()
    $list += @{ Key = 'screen'; Label = T 'gui_screen'; Tip = T 'gui_screen_tip'; Mode = '-SetScreen'; Values = @($d.screens); Current = [string]$d.screen
                Show = { param($v) $v + $(if ($v -eq '3840x1600') { ' (21:9)' } else { ' (16:9)' }) } }
    $list += @{ Key = 'angle'; Label = T 'gui_angle'; Tip = T 'gui_angle_tip'; Mode = '-SetAngle'; Values = @($d.angles); Current = [string]$d.angle
                Show = { param($v) if ($v -match '^\d+$') { $v + [char]0x00B0 } else { $v } } }
    $list += @{ Key = 'roads'; Label = T 'gui_roads'; Tip = T 'gui_roads_tip'; Mode = '-SetRoads'; Values = @($d.roadWidths); Current = [string]$d.roads; Show = { param($v) $v } }
    $list += @{ Key = 'arrows'; Label = T 'gui_arrows'; Tip = T 'gui_arrows_tip'; Mode = '-SetArrows'; Values = @($d.arrowStyles); Current = [string]$d.arrows
                Show = { param($v) $n = @{ 'Standard' = '3D'; 'Snake' = 'Snake (flat)' }[$v]; if ($n) { $n } else { $v } } }
    $list += @{ Key = 'fx'; Label = T 'gui_fx'; Tip = T 'gui_fx_tip'; Mode = '-SetFx'; Values = @($d.fxPacks); Current = [string]$d.fx
                Show = { param($v) $v + $(if ($v -in 'Signal', 'Glint') { ' (' + (T 'gui_experimental') + ')' } else { '' }) } }
    if ($null -ne $d.fxIntensity) {
        $list += @{ Key = 'fxlevel'; Label = T 'gui_fx_level'; Tip = T 'gui_fx_level_tip'; Mode = '-SetFxIntensity'; Number = $true
                    Values = @(0..10 | ForEach-Object { [string]($_ * 10) }); Current = [string]([Math]::Round([double]$d.fxIntensity / 10) * 10); Show = { param($v) "$v%" } }
    }
    $list += @{ Key = 'event'; Label = T 'gui_event'; Tip = T 'gui_event_tip'; Mode = '-SetEventScore'; Values = @($d.eventScores); Current = [string]$d.eventScore
                Show = { param($v) $v + $(if ($v -ne 'Game default') { ' (' + (T 'gui_experimental') + ')' } else { '' }) } }
    @($list | Where-Object { @($_.Values | Where-Object { $_ }).Count })
}
# a setting applies once you stop pressing for a moment, one at a time
$setTimer = New-Object Windows.Threading.DispatcherTimer
$setTimer.Interval = [TimeSpan]::FromMilliseconds(900)
$setTimer.Add_Tick({
    if ($S.Child -or $S.Confirm -or $S.DoneClose) { return }
    if (-not $S.SetPending.Count) { $setTimer.Stop(); return }
    $k = @($S.SetPending.Keys)[0]
    $job = $S.SetPending[$k]
    $S.SetPending.Remove($k)
    $arg = if ($job.Number) { $job.Value } else { '"' + $job.Value + '"' }
    Start-Mode "$($job.Mode) $arg" { param($c, $o) Load-Data } -BusyText (T 'gui_working')
})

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
            $v = if ($pending) { $pending.Value } else { $r.Setting.Current }
            $p[0].Text = '>'; $p[0].Foreground = Brush (& $ink '#A66BFF')
            Set-Runs $p[1] @($r.Setting.Label, (& $ink '#E9EBEE'), $Dots, (& $ink '#3A3F46'))
            $p[2].Text = '< ' + (& $r.Setting.Show $v) + ' >'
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
            $inst = Get-Installed $r.Members
            $have = if ($inst) { $inst.name } else { $null }
            $want = $S.Sel[$r.Key]
            $change = if ($want -ne $have) { if (-not $have) { T 'plan_install' } elseif (-not $want) { T 'plan_remove' } else { T 'plan_switch' } }
                      elseif ($r.Themes -and $want -and $S.Theme -and $S.Theme -ne $S.Data.theme) { T 'gui_theme' }
            if ($change) { $p[3].Text = '* ' + $change; $p[3].Foreground = Brush (& $ink '#FFE14D') }
            else { $p[3].Text = Get-StateText $inst; $p[3].Foreground = Brush (& $ink (Get-StateColour $inst)) }
        }
    }
}
function Build-List {
    $ui.Rows.Children.Clear()
    $S.Rows = @()
    $add = { param($r) $S.Rows += $r; [void]$ui.Rows.Children.Add($r.Border) }
    $h = New-Row 'header'; $h.Title = (T 'retro_settings').ToUpper(); & $add $h
    foreach ($st in (Get-Settings)) { $r = New-Row 'setting'; $r.Key = $st.Key; $r.Setting = $st; & $add $r }
    $groups = Get-Groups
    $order = 'menus', 'map', 'look', 'sound', 'startup', ''
    foreach ($cat in $order) {
        $mine = @($groups.GetEnumerator() | Where-Object { $b = @($_.Value | Where-Object { -not $_.variantOf })[0]; if (-not $b) { $b = $_.Value[0] }; ($b.category -eq $cat) -or ($cat -eq '' -and $order -notcontains $b.category) })
        if (-not $mine) { continue }
        $h = New-Row 'header'; $h.Title = (T ('gui_cat_' + $(if ($cat) { $cat } else { 'other' }))).ToUpper(); $h.Groups = @($mine | ForEach-Object { $_.Key }); & $add $h
        foreach ($g in $mine) {
            $members = @($g.Value)
            $base = @($members | Where-Object { $_.name -eq $g.Key })[0]
            if (-not $base) { $base = $members[0] }
            $ordered = @($base) + @($members | Where-Object { $_.name -ne $base.name })
            $r = New-Row 'mod'
            $r.Key = $g.Key; $r.Members = $members; $r.Base = $base
            $r.Themes = [bool]($g.Key -eq 'VCCC-LoadingScreens' -and @($S.Data.themes).Count)
            $opts = @()
            if ($r.Themes) { foreach ($th in @($S.Data.themes)) { $opts += @{ Tag = [string]$th; Label = Get-ThemeName $th } } }
            elseif ($members.Count -gt 1) {
                foreach ($m in $ordered) {
                    if ($m.retired -and $m.state -eq 'available') { continue }
                    $label = Get-ShortTitle $m $base
                    if ($m.experimental) { $label += ' (' + (T 'gui_experimental') + ')' }
                    if ($m.retired) { $label += ' (' + (T 'tag_retired') + ')' }
                    $opts += @{ Tag = $m.name; Label = $label; Mod = $m }
                }
            }
            $r.Options = $opts
            & $add $r
        }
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
    $ui.Info.Text = switch ($r.Kind) {
        'mod' { $m = $r.Base; if ($r.Options.Count -gt 1 -and -not $r.Themes) { $o = @($r.Options | Where-Object { $_.Tag -eq $S.Pick[$r.Key] })[0]; if ($o) { $m = $o.Mod } }; Get-Tip $m }
        'setting' { $r.Setting.Tip }
        default { '' }
    }
    Update-Preview $r
}
function Get-PreviewPath($r) {
    if ($r.Kind -ne 'mod') { return $null }
    $names = @()
    if ($r.Options.Count -gt 1 -and -not $r.Themes) { $names += [string]$S.Pick[$r.Key] }
    $names += $r.Base.name
    foreach ($n in $names) { foreach ($ext in '.png', '.jpg') { $f = Join-Path $PreviewDir ($n + $ext); if (Test-Path -LiteralPath $f) { return $f } } }
    $null
}
function Update-Preview($r) {
    $f = if ($S.Previews -and $r) { Get-PreviewPath $r } else { $null }
    if (-not $f) { $ui.PreviewBox.Visibility = 'Collapsed'; return }
    try {
        $bi = New-Object Windows.Media.Imaging.BitmapImage
        $bi.BeginInit(); $bi.UriSource = New-Object Uri $f; $bi.CacheOption = 'OnLoad'; $bi.DecodePixelWidth = 320; $bi.EndInit()
        $ui.PreviewImg.Source = $bi
        $ui.PreviewBox.Visibility = 'Visible'
    } catch { $ui.PreviewBox.Visibility = 'Collapsed' }
}
function Switch-Previews {
    $S.Previews = -not $S.Previews
    if (-not $S0Headless) {
        try { New-Item -ItemType Directory -Force (Split-Path $UiPrefs) | Out-Null; [IO.File]::WriteAllText($UiPrefs, (@{ previews = $S.Previews } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false)) } catch { }
    }
    if ($S.Cur -ge 0) { Update-Preview $S.Rows[$S.Cur] }
    Update-Buttons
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
        $pending = $S.SetPending[$r.Key]
        $now = if ($pending) { $pending.Value } else { $r.Setting.Current }
        $i = [Array]::IndexOf($vals, $now)
        $i = if ($What -eq 'prev') { ($i - 1 + $vals.Count) % $vals.Count } else { ($i + 1) % $vals.Count }
        if ($vals[$i] -eq $r.Setting.Current) { $S.SetPending.Remove($r.Key) }
        else { $S.SetPending[$r.Key] = @{ Value = $vals[$i]; Mode = $r.Setting.Mode; Number = [bool]$r.Setting.Number } }
        $setTimer.Stop(); $setTimer.Start()
        Paint-Row $r
        return
    }
    # a mod row: toggle switches it on/off, next/prev pick the version (remembered while off)
    if ($What -eq 'toggle') {
        if ($S.Sel[$r.Key]) { $S.Sel[$r.Key] = $null } else { Set-RowSelection $r.Key $r.Themes $r.Base.name }
    } else {
        if ($r.Options.Count -lt 2) { if ($What -eq 'next' -and -not $S.Sel[$r.Key]) { Set-RowSelection $r.Key $r.Themes $r.Base.name } elseif ($What -eq 'prev' -and $S.Sel[$r.Key]) { $S.Sel[$r.Key] = $null }; Paint-Row $r; Update-Counts; Update-Buttons; return }
        $tags = @($r.Options | ForEach-Object { $_.Tag })
        $i = [Array]::IndexOf($tags, [string]$S.Pick[$r.Key])
        $i = if ($What -eq 'prev') { ($i - 1 + $tags.Count) % $tags.Count } else { ($i + 1) % $tags.Count }
        $S.Pick[$r.Key] = $tags[$i]
        if ($r.Themes -and $S.Sel[$r.Key]) { $S.Theme = $tags[$i] }
        if ($S.Sel[$r.Key]) { Set-RowSelection $r.Key $r.Themes $r.Base.name }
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
    if (-not $S.BarItems) { return }
    $free = -not $S.Child -and $S.Data
    $running = $S.Data -and [bool]$S.Data.running
    $n = if ($S.Data) { Count-Changes } else { 0 }
    $broken = if ($S.Data) { @($S.Data.mods | Where-Object { $_.state -eq 'broken' -and -not $_.retired }).Count } else { 0 }
    $any = $S.Data -and [bool]@($S.Data.mods | Where-Object { $_.state -ne 'available' }).Count
    Set-BarItem 'A' $(if ($n) { T 'gui_apply_n' $n } else { T 'gui_apply' }) ($free -and $n -gt 0 -and -not $running)
    Set-BarItem 'F' (T 'gui_fix' $broken) ($free -and $broken -gt 0 -and -not $running)
    Set-BarItem 'X' (T 'gui_remove_all') ($free -and $any -and -not $running)
    Set-BarItem 'P' (T 'gui_profile') ($free -and @($S.Data.profiles).Count -gt 0)
    Set-BarItem 'R' (T 'gui_refresh') (-not $S.Child)
    Set-BarItem 'T' (T 'gui_advanced') $true
    Set-BarItem 'N' (T 'retro_normal') (-not $S.Child)
    Set-BarItem 'M' $(if ($S.Muted) { T 'retro_music_off' } else { T 'retro_music_on' }) $true
    Set-BarItem 'V' ((T 'gui_previews') + $(if ($S.Previews) { ' [X]' } else { ' [ ]' })) $true
    Set-BarItem 'L' (T 'gui_log') $true
    Set-BarItem 'ESC' (T 'retro_quit') (-not $S.Child)
    if ($running) { $ui.Status.Text = T 'gui_game_running'; $ui.Status.Foreground = Brush '#FF2A2A' }
}
function Test-Locked { [bool]($S.Child -or $S.Confirm -or $S.DoneClose -or -not $S.Data) }

# ---- the jobs ----
function Read-Json([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return $null }
    [IO.File]::ReadAllText($Path, [Text.Encoding]::UTF8) | ConvertFrom-Json
}
$ListFile = Join-Path $env:TEMP 'vibecheck_retro_list.json'
$PlanFile = Join-Path $env:TEMP 'vibecheck_retro_plan.json'
function Use-Data($Data) {
    $S.Data = $Data
    $S.Text = @{}
    foreach ($p in $S.Data.text.PSObject.Properties) { $S.Text[$p.Name] = [string]$p.Value }
    Draw-Logo ([string]$S.Data.version) ([string]$S.Data.build)
    $win.Title = Get-LoaderName
    Set-Scroller
    $ui.Keys.Text = T 'retro_keys'
    $S.Sel = @{}
    foreach ($g in (Get-Groups).GetEnumerator()) { $i = Get-Installed $g.Value; $S.Sel[$g.Key] = if ($i) { $i.name } else { $null } }
    $S.Theme = [string]$S.Data.theme
    Reset-Picks
    Build-List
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
function Write-Selection {
    $names = @($S.Sel.Values | Where-Object { $_ })
    $f = Join-Path $env:TEMP 'vibecheck_retro_selection.json'
    [IO.File]::WriteAllText($f, ([ordered]@{ name = 'selection'; exact = $true; mods = $names } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
    $f
}
# callbacks run later from the timer: everything they need lives in $S or a script function
function Start-ApplySelection {
    Start-Mode "-ApplySelection `"$($S.SelFile)`"" { param($c, $o) Add-Log ''; Add-Log (T 'gui_done'); Load-Data } -BusyText (T 'gui_working') -CloseOnSuccess
}
function Start-Apply {
    Clear-Log; Show-Log $false
    if ($S.ApplyTheme) {
        Start-Mode "-SetTheme `"$($S.ApplyTheme)`"" { param($c, $o) if ($c -ne 0) { Add-Log ''; Add-Log (T 'gui_done'); Show-Toast $false ''; Load-Data } else { Start-ApplySelection } } -BusyText (T 'gui_working')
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
        if (-not $plan) { foreach ($l in $out) { Add-Log $l }; Show-Log $true; return }
        $lines = @()
        foreach ($r in $plan.remove) { $lines += '-  ' + (T 'plan_remove') + '  ' + $r }
        foreach ($w in $plan.switch) { $lines += '~  ' + (T 'plan_switch') + '  ' + $w.from + '  ->  ' + $w.to }
        foreach ($i in $plan.install) { $lines += '+  ' + (T 'plan_install') + '  ' + $i.title }
        foreach ($r in $plan.reinstall) { $lines += '*  ' + (T 'plan_reinstall') + '  ' + $r }
        if ($S.ApplyTheme) { $lines += '~  ' + (T 'gui_theme') + ': ' + (Get-ThemeName $S.ApplyTheme) }
        if (-not $lines) { Add-Log (T 'gui_nothing'); return }
        Show-Confirm (T 'gui_confirm_title') ($lines -join "`n") '#FF2BD6' { Start-Apply }
    } -Capture -BusyText (T 'gui_checking')
}
function Invoke-Hotkey([string]$Key) {
    $item = $S.BarItems[$Key]
    if ($item -and -not $item.IsEnabled) { return }
    switch ($Key) {
        'A' { Invoke-Apply }
        'F' { Clear-Log; Show-Log $false; Start-Mode '-Fix' { param($c, $o) Add-Log (T 'gui_done'); Load-Data } -BusyText (T 'gui_working') -CloseOnSuccess }
        'X' { Show-Confirm (T 'gui_remove_all') (T 'ask_remove_all') '#FF2A2A' { Clear-Log; Show-Log $false; Start-Mode '-RemoveAll' { param($c, $o) Add-Log (T 'gui_done'); Load-Data } -BusyText (T 'gui_working') -CloseOnSuccess } }
        'P' {
            # each press loads the next profile into the list; nothing happens until Apply (R puts the list back)
            $ps = @($S.Data.profiles)
            $p = $ps[$S.ProfileIdx % $ps.Count]; $S.ProfileIdx++
            $want = @($p.desired)
            foreach ($g in (Get-Groups).GetEnumerator()) {
                $hit = @($g.Value | Where-Object { $want -contains $_.name })[0]
                $S.Sel[$g.Key] = if ($hit) { $hit.name } else { $null }
                if ($hit) { $S.Pick[$g.Key] = $hit.name }
            }
            foreach ($r in $S.Rows) { Paint-Row $r }
            Select-Row $S.Cur $false
            Update-Counts; Update-Buttons
            Add-Log (T 'gui_profile_loaded' $p.name)
        }
        'R' { $S.SetPending.Clear(); Load-Data }
        'T' { if ($S0Headless) { Add-Log 'test: text menu'; return }; Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$Menu`"$Pass" }
        'N' { if ($S0Headless) { Add-Log 'test: normal window'; return }; Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File `"$(Join-Path $PSScriptRoot 'Install-Gui.ps1')`"$Pass"; $win.Close() }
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

$ui.Keys.Text = ''
if ($SelfTestPng) {
    Remove-Item -LiteralPath $ListFile -ErrorAction SilentlyContinue
    $c = New-Object VibeChild 'powershell.exe', "-NoProfile -ExecutionPolicy Bypass -File `"$Menu`" -ListJson -JsonOut `"$ListFile`"$Pass"
    while (-not $c.Finished) { Start-Sleep -Milliseconds 100 }
    $d = Read-Json $ListFile
    if (-not $d) { 'SELFTEST FAILED: no mod list'; $line = $null; while ($c.Lines.TryDequeue([ref]$line)) { $line }; return }
    Use-Data $d
    Move-Cursor 1 9
    Add-Log 'Self-test render.'
    $fx.SetScrollPos(40)
    if ($ConfirmTest) { Show-Confirm (T 'gui_confirm_title') ("+  " + (T 'plan_install') + "  Minimap`n~  " + (T 'plan_switch') + "  VCCC-DarkMode  ->  VCCC-DarkMode-Silver`n-  " + (T 'plan_remove') + "  VCCC-SkillHUD") '#FF2BD6' { } }
    if ($ToastTest) { Show-Toast ($ToastTest -like 'ok*') $(if ($ToastTest -like 'ok*') { 'Minimap angle set to Top down.' } else { '' }) -Freeze -Close }
    $fx.Frame(1.7, 0)
    $vb = Use-Headless
    [Windows.Threading.Dispatcher]::CurrentDispatcher.Invoke([Action] {}, [Windows.Threading.DispatcherPriority]::ApplicationIdle)
    $vb.UpdateLayout()
    $st = $ui.Stage
    $bmp = New-Object Windows.Media.Imaging.RenderTargetBitmap 960, 680, 96, 96, ([Windows.Media.PixelFormats]::Pbgra32)
    $bmp.Render($st)
    $enc = New-Object Windows.Media.Imaging.PngBitmapEncoder
    $enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($bmp))
    $fs = [IO.File]::Create($SelfTestPng); $enc.Save($fs); $fs.Close()
    "rendered $SelfTestPng"
    return
}
# the game starting or closing while the window is open: Apply wakes up (or sleeps) by itself
$gameWatch = New-Object Windows.Threading.DispatcherTimer
$gameWatch.Interval = [TimeSpan]::FromSeconds(2)
$gameWatch.Add_Tick({
    if (-not $S.Data -or $S.Child) { return }
    $now = [bool](Get-Process -Name 'forzahorizon6' -ErrorAction SilentlyContinue)
    if ($now -ne [bool]$S.Data.running) {
        $S.Data.running = $now
        if (-not $now) { $ui.Status.Text = '' }
        Update-Buttons
    }
})
if (-not $S0Headless) { $gameWatch.Start() }   # tests use the config's own game process (via Mod-Menu), not the real game
if ($TestKeys) {
    # feed one key every 300 ms whenever the window is free; when they're all in, print the log and close
    $S.Keys = New-Object System.Collections.Queue
    # mouse stand-ins: the same routed events a real click raises, on a row, its version column or a bar item
    function Send-TestMouse([string]$Token) {
        $what, $arg = $Token -split ':', 2
        $el = switch ($what) { 'Bar' { $S.BarItems[$arg] } 'Ver' { $S.Rows[[int]$arg].Parts[2] } 'RVer' { $S.Rows[[int]$arg].Parts[2] } default { $S.Rows[[int]$arg].Border } }
        if ($what -eq 'Hover') {
            $a = New-Object Windows.Input.MouseEventArgs ([Windows.Input.Mouse]::PrimaryDevice), 0
            $a.RoutedEvent = [Windows.UIElement]::MouseEnterEvent
        } else {
            $btn = if ($what -eq 'RVer') { [Windows.Input.MouseButton]::Right } else { [Windows.Input.MouseButton]::Left }
            $a = New-Object Windows.Input.MouseButtonEventArgs ([Windows.Input.Mouse]::PrimaryDevice), 0, $btn
            $a.RoutedEvent = if ($what -eq 'RVer') { [Windows.UIElement]::MouseRightButtonUpEvent } else { [Windows.UIElement]::MouseLeftButtonUpEvent }
        }
        $el.RaiseEvent($a)
    }
    foreach ($k in ($TestKeys -split ',')) { if ($k.Trim()) { $S.Keys.Enqueue($k.Trim()) } }
    $feed = New-Object Windows.Threading.DispatcherTimer
    $feed.Interval = [TimeSpan]::FromMilliseconds(300)
    $feed.Add_Tick({
        if ($S.Child -or -not $S.Data -or $setTimer.IsEnabled) { return }
        if ($S.Keys.Count) { $k = $S.Keys.Dequeue(); if ($k -match ':') { Send-TestMouse $k } elseif ($k -ne 'Wait') { [void](Invoke-Key $k) }; if ($k -ne 'Wait') { [void]$S.LogLines.Add(('key {0} -> row {1} ({2})' -f $k, $S.Cur, $S.Rows[$S.Cur].Key)) }; return }
        $feed.Stop()
        foreach ($l in $S.LogLines) { [Console]::Out.WriteLine($l) }
        [Console]::Out.WriteLine('TOAST: ' + $(if ($ui.Toast.Visibility -eq 'Visible') { $ui.ToastText.Text } else { '-' }))
        [Console]::Out.WriteLine('MUTED: ' + $S.Muted)
        [Console]::Out.WriteLine('PREVIEW: ' + $ui.PreviewBox.Visibility)
        $S.DoneClose = $false
        Close-Window
    })
    # no window and no music here: the tune gets checked as a file (python -I tools/make_retro_tune.py --out <wav>)
    [void](Use-Headless)
    $feed.Start()
    Load-Data
    [Windows.Threading.Dispatcher]::Run()
    return
}
$win.Add_ContentRendered({ $fx.Start(); Initialize-Music; Load-Data })
[void]$win.ShowDialog()
