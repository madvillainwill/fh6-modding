<#
.SYNOPSIS
  The vibecheck mod installer as 2am in the passenger seat (the Tape look): a 90s car tape deck with a ViBECHECK
  mixtape in it, reels turning, the loader's name and version scrolling across the neon display, VU meters on the
  beat, streetlights sweeping over the windscreen. Square window, easy to read: section tabs, a checkbox per mod,
  a dropdown for its version, settings as dropdowns.
  Same jobs and back end as every loader: Mod-Menu.ps1's non-interactive modes, so every install still goes through
  Deploy-Mod.ps1 / Restore-Vanilla.ps1 with backups, records and checks.
  Engine: scripts\VML.Core.ps1, menu: scripts\VML.Panel.ps1, tune: scripts\music_tape.mp3 if you have one, else
  tools\make_retro_tune.py --style tape.
  Keys: Up/Down pick, Space/Enter switch, Left/Right version, Q/E section, A apply, F fix, X remove all,
  P profile, R refresh, T text menu, N normal window, M music, V previews, L log, Esc quit.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-Tape.ps1
#>
[CmdletBinding()]
param(
    [string]$ConfigPath,
    [string]$ModsPath,
    [string]$SelfTestPng,      # render the window with live data to this PNG and exit (no window, no music)
    [string]$ToastTest,        # with -SelfTestPng: show the done card ('ok' / 'fail')
    [switch]$ConfirmTest,      # with -SelfTestPng: show the confirm card with a sample plan
    [switch]$BusyTest,         # with -SelfTestPng: show the checking-mods screen (with the disable-music button)
    [string]$Tab,              # with -SelfTestPng: open this tab (0 = first)
    [string]$TestKeys,         # dummy-folder test: no window, press these keys/tokens, print the log
    [string]$SceneAt,          # with -SelfTestPng: the moment of the 22.9 s loop to draw (seconds)
    [string]$GifOut            # render the 22.9 s loop as a seamlessly looping GIF and exit (no window, no music)
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Xaml

$Root = Split-Path $PSScriptRoot -Parent
$Menu = Join-Path $PSScriptRoot 'Mod-Menu.ps1'
$Pass = ''
if ($ConfigPath) { $Pass += " -ConfigPath `"$ConfigPath`"" }
if ($ModsPath) { $Pass += " -ModsPath `"$ModsPath`"" }

# The Tape look's scene: 2am in the passenger seat, looking at a 90s car tape deck, 8 bars of 84 BPM (22.86 s),
# repeating exactly. The cassette's marker label says ViBECHECK and its reels turn; the deck's neon display scrolls
# the loader's name and version; the VU meters jump on the beat; streetlights sweep over the windscreen, city lights
# drift past out of focus, and a little ViBE air freshener swings off the mirror. Everything is a function of time.
if (-not ('TapeDeck' -as [type])) {
    $refs = @([Windows.Window].Assembly.Location, [Windows.Media.Brush].Assembly.Location, [Windows.DependencyObject].Assembly.Location, [System.Xaml.XamlSchemaContext].Assembly.Location)
    Add-Type -ReferencedAssemblies $refs -IgnoreWarnings -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Effects;
using System.Windows.Shapes;
public class TapeDeck {
    public const double Beat = 60.0 / 84, Loop = 32 * 60.0 / 84;
    Canvas scene; double W, H;
    Ellipse[] bokeh = new Ellipse[14]; double[] bokX = new double[14], bokY = new double[14]; int[] bokK = new int[14];
    Rectangle[] sweeps = new Rectangle[2];
    RotateTransform fresh = new RotateTransform(0, 0, 0);
    RotateTransform[] reels = new RotateTransform[2];
    Canvas marquee; TextBlock mq1, mq2; double mqW = 300;
    Rectangle[,] vu = new Rectangle[2, 14];
    Ellipse ambient; RotateTransform knob = new RotateTransform(0);
    Stopwatch sw = Stopwatch.StartNew(); double last = -1;

    static Color C(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
    static SolidColorBrush B(string hex) { var b = new SolidColorBrush(C(hex)); b.Freeze(); return b; }
    static double Wrap(double v, double p) { v %= p; if (v < 0) v += p; return v; }
    static double Clamp(double v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }
    static int Hash(int a, int b) { unchecked { int h = a * 73856093 ^ b * 19349663; h ^= h >> 13; h *= 0x5bd1e995; h ^= h >> 15; return h & 0x7fffffff; } }
    Rectangle Rect(Canvas into, double x, double y, double w, double h, Brush b) { var r = new Rectangle(); r.Width = w; r.Height = h; r.Fill = b; Canvas.SetLeft(r, x); Canvas.SetTop(r, y); into.Children.Add(r); return r; }
    Ellipse Oval(Canvas into, double cx, double cy, double rx, double ry, Brush b) { var e = new Ellipse(); e.Width = rx * 2; e.Height = ry * 2; e.Fill = b; Canvas.SetLeft(e, cx - rx); Canvas.SetTop(e, cy - ry); into.Children.Add(e); return e; }
    static LinearGradientBrush Grad(string a, string b, double angle) { var g = new LinearGradientBrush(C(a), C(b), angle); g.Freeze(); return g; }
    static RadialGradientBrush Glow(Color c, byte a) { var g = new RadialGradientBrush(); g.GradientStops.Add(new GradientStop(Color.FromArgb(a, c.R, c.G, c.B), 0)); g.GradientStops.Add(new GradientStop(Color.FromArgb(0, c.R, c.G, c.B), 1)); g.Freeze(); return g; }
    TextBlock Label(Canvas into, string text, double x, double y, double size, string col, string font, FontWeight wt) {
        var t = new TextBlock(); t.Text = text; t.FontSize = size; t.Foreground = B(col); t.FontFamily = new FontFamily(font); t.FontWeight = wt;
        Canvas.SetLeft(t, x); Canvas.SetTop(t, y); into.Children.Add(t); return t;
    }
    Canvas Reel(double cx, double cy, int i) {
        var c = new Canvas(); Canvas.SetLeft(c, cx); Canvas.SetTop(c, cy);
        Oval(c, 0, 0, 26, 26, B("#2B1E19"));                       // the wound tape
        Oval(c, 0, 0, 16, 16, B("#E9E4DA"));                       // the white hub
        var spokes = new Canvas(); reels[i] = new RotateTransform(0); spokes.RenderTransform = reels[i];
        for (int k = 0; k < 6; k++) { var s = new Rectangle(); s.Width = 4; s.Height = 7; s.Fill = B("#1A1820"); s.RenderTransform = new RotateTransform(k * 60, 2, 14); Canvas.SetLeft(s, -2); Canvas.SetTop(s, -14); spokes.Children.Add(s); }
        Oval(spokes, 0, 0, 5, 5, B("#1A1820"));
        c.Children.Add(spokes); scene.Children.Add(c); return c;
    }

    public TapeDeck(Canvas scene, double w, double h) {
        this.scene = scene; W = w; H = h;
        // the windscreen: night, city lights out of focus drifting by, streetlights sweeping over the glass
        Rect(scene, 0, 0, W, 130, Grad("#05060D", "#151A33", 90));
        var rnd = new Random(84);
        string[] bc = { "#FF5FD2", "#00D1C1", "#FFB347", "#A66BFF", "#FFFFFF" };
        for (int i = 0; i < bokeh.Length; i++) {
            bokX[i] = rnd.NextDouble() * W; bokY[i] = 40 + rnd.NextDouble() * 80; bokK[i] = 1 + rnd.Next(3);
            double r = 8 + rnd.NextDouble() * 16; bokeh[i] = Oval(scene, 0, bokY[i], r, r, Glow(C(bc[i % bc.Length]), (byte)(70 + rnd.Next(80))));
        }
        for (int i = 0; i < 2; i++) {
            var g = new LinearGradientBrush(); g.StartPoint = new Point(0, 0.5); g.EndPoint = new Point(1, 0.5);
            g.GradientStops.Add(new GradientStop(Color.FromArgb(0, 255, 196, 120), 0)); g.GradientStops.Add(new GradientStop(Color.FromArgb(90, 255, 210, 150), 0.5)); g.GradientStops.Add(new GradientStop(Color.FromArgb(0, 255, 196, 120), 1));
            var r = Rect(scene, 0, -40, 160, 220, g); r.RenderTransform = new SkewTransform(-30, 0); sweeps[i] = r;
        }
        // the mirror and the air freshener swinging off it
        Rect(scene, 436, 0, 8, 30, B("#0A0A10"));
        var mirror = new Rectangle(); mirror.Width = 170; mirror.Height = 26; mirror.RadiusX = mirror.RadiusY = 9; mirror.Fill = Grad("#2A2A36", "#0E0E14", 90); mirror.Stroke = B("#050508"); mirror.StrokeThickness = 2;
        Canvas.SetLeft(mirror, 355); Canvas.SetTop(mirror, 26); scene.Children.Add(mirror);
        Rect(scene, 362, 31, 156, 3, B("#3355566A"));
        var fc = new Canvas(); fc.RenderTransform = fresh; Canvas.SetLeft(fc, 500); Canvas.SetTop(fc, 50); scene.Children.Add(fc);
        Rect(fc, -0.5, 0, 1, 26, B("#CCCCCC"));
        var tag = new Rectangle(); tag.Width = 28; tag.Height = 34; tag.RadiusX = tag.RadiusY = 7; tag.Fill = Grad("#FF5FD2", "#A66BFF", 90); tag.Stroke = B("#2A1650"); tag.StrokeThickness = 1.5;
        Canvas.SetLeft(tag, -14); Canvas.SetTop(tag, 26); fc.Children.Add(tag);
        Label(fc, "ViBE", -11, 35, 10, "#FFFFFF", "Arial Black", FontWeights.Black);
        // the dashboard: soft-touch black, a stitched seam, a neon city glow on it from outside
        Rect(scene, 0, 112, W, H - 112, Grad("#1A1620", "#08070B", 90));
        ambient = Oval(scene, W / 2, 210, 380, 90, Glow(C("#FF5FD2"), 60));
        var seam = new Line(); seam.X1 = 0; seam.Y1 = 118; seam.X2 = W; seam.Y2 = 118; seam.Stroke = B("#66FF5FD2"); seam.StrokeThickness = 1.5; seam.StrokeDashArray = new DoubleCollection { 3, 3 }; scene.Children.Add(seam);
        // the deck
        var face = new Rectangle(); face.Width = 560; face.Height = 166; face.RadiusX = face.RadiusY = 8; face.Fill = Grad("#2E2B35", "#141219", 90); face.Stroke = B("#050508"); face.StrokeThickness = 3;
        Canvas.SetLeft(face, 160); Canvas.SetTop(face, 126); scene.Children.Add(face);
        Rect(scene, 166, 131, 548, 1.5, B("#55FFFFFF"));
        Label(scene, "ViBEDECK  AUTO-REVERSE", 512, 268, 9, "#8E86A8", "Bahnschrift, Segoe UI", FontWeights.SemiBold);
        // the cassette window and the tape in it
        var win = new Rectangle(); win.Width = 300; win.Height = 146; win.RadiusX = win.RadiusY = 6; win.Fill = B("#0B0A12"); win.Stroke = B("#000000"); win.StrokeThickness = 2;
        Canvas.SetLeft(win, 176); Canvas.SetTop(win, 136); scene.Children.Add(win);
        var tape = new Rectangle(); tape.Width = 280; tape.Height = 126; tape.RadiusX = tape.RadiusY = 5; tape.Fill = B("#1E1B24"); Canvas.SetLeft(tape, 186); Canvas.SetTop(tape, 146); scene.Children.Add(tape);
        Rect(scene, 202, 154, 248, 66, B("#EDE6D6"));                       // the label
        Rect(scene, 202, 154, 248, 9, B("#FF5FD2")); Rect(scene, 202, 163, 248, 5, B("#00D1C1"));
        var mark = Label(scene, "ViBECHECK", 214, 166, 36, "#1A1026", "Ink Free, Segoe Print, Comic Sans MS", FontWeights.Bold);
        mark.RenderTransform = new RotateTransform(-3);
        Label(scene, "side A  /  mod loader mix", 300, 206, 9, "#5B4A6E", "Ink Free, Segoe Print, Comic Sans MS", FontWeights.Normal);
        Rect(scene, 236, 224, 180, 46, B("#0D0C12"));                         // the tape window
        Reel(266, 247, 0); Reel(386, 247, 1);
        Rect(scene, 266, 268, 120, 2, B("#2B1E19"));                          // tape running between them
        var glass = new Polygon(); glass.Fill = B("#14FFFFFF"); glass.Points = new PointCollection { new Point(180, 140), new Point(260, 140), new Point(200, 278), new Point(180, 278) }; scene.Children.Add(glass);
        // the display (neon dot-matrix look) with the name and version scrolling through it
        var disp = new Canvas(); disp.Width = 210; disp.Height = 44; disp.ClipToBounds = true; Canvas.SetLeft(disp, 492); Canvas.SetTop(disp, 142);
        var bg = new Rectangle(); bg.Width = 210; bg.Height = 44; bg.Fill = B("#050608"); disp.Children.Add(bg);
        for (double y = 2; y < 44; y += 3) { var l = new Rectangle(); l.Width = 210; l.Height = 1; l.Fill = B("#0AFFFFFF"); Canvas.SetTop(l, y); disp.Children.Add(l); }
        marquee = new Canvas(); disp.Children.Add(marquee);
        mq1 = new TextBlock(); mq2 = new TextBlock();
        foreach (var t in new[] { mq1, mq2 }) {
            t.FontFamily = new FontFamily("Consolas"); t.FontWeight = FontWeights.Bold; t.FontSize = 22; t.Foreground = B("#FF5FD2");
            t.Effect = new DropShadowEffect { Color = C("#FF5FD2"), BlurRadius = 10, ShadowDepth = 0, Opacity = 0.9 };
            Canvas.SetTop(t, 8); marquee.Children.Add(t);
        }
        scene.Children.Add(disp);
        var frame = new Rectangle(); frame.Width = 214; frame.Height = 48; frame.Stroke = B("#000000"); frame.StrokeThickness = 2; Canvas.SetLeft(frame, 490); Canvas.SetTop(frame, 140); scene.Children.Add(frame);
        // VU meters, left and right
        for (int ch = 0; ch < 2; ch++) {
            Label(scene, ch == 0 ? "L" : "R", 494, 194 + ch * 12, 8, "#8E86A8", "Consolas", FontWeights.Bold);
            for (int k = 0; k < 14; k++) vu[ch, k] = Rect(scene, 506 + k * 13.5, 196 + ch * 12, 11, 7, B(k < 9 ? "#00D1C1" : k < 12 ? "#FFD23F" : "#FF2E7A"));
        }
        // buttons and the volume knob
        string[] btn = { "<<", "PLAY", ">>", "STOP", "EQ", "DOLBY" };
        for (int k = 0; k < btn.Length; k++) {
            var b = new Rectangle(); b.Width = 30; b.Height = 22; b.RadiusX = b.RadiusY = 4; b.Fill = Grad("#3A3644", "#1C1A22", 90); b.Stroke = B("#050508"); b.StrokeThickness = 1.5;
            Canvas.SetLeft(b, 494 + k * 33); Canvas.SetTop(b, 228); scene.Children.Add(b);
            Label(scene, btn[k], 497 + k * 33, 233, 8, k == 1 ? "#FF5FD2" : "#B8B2C8", "Bahnschrift, Segoe UI", FontWeights.SemiBold);
        }
        var kc = new Canvas(); Canvas.SetLeft(kc, 690); Canvas.SetTop(kc, 262); scene.Children.Add(kc);
        Oval(kc, 0, 0, 15, 15, Grad("#4A4656", "#18161D", 90)); var ind = new Rectangle(); ind.Width = 2; ind.Height = 9; ind.Fill = B("#FF5FD2"); Canvas.SetLeft(ind, -1); Canvas.SetTop(ind, -13); ind.RenderTransform = knob; knob.CenterX = 1; knob.CenterY = 13; kc.Children.Add(ind);
        SetBanner("ViBECHECK MOD LOADER (VML)");
    }
    public void SetBanner(string text) {
        string s = "NOW PLAYING  " + text + "   +++   ";
        mq1.Text = s; mq2.Text = s;
        var ft = new FormattedText(s, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, new Typeface(new FontFamily("Consolas"), FontStyles.Normal, FontWeights.Bold, FontStretches.Normal), 22, Brushes.White, 1.0);
        mqW = ft.WidthIncludingTrailingWhitespace;
    }

    public void Start() { CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) { double t = sw.Elapsed.TotalSeconds; double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t; Frame(t, dt); }

    public void Frame(double t, double dt) {
        double c = Wrap(t, Loop), bp = Wrap(c, Beat) / Beat;
        int beat = (int)Math.Floor(c / Beat);
        double kick = Math.Exp(-bp * 6);
        for (int i = 0; i < bokeh.Length; i++) Canvas.SetLeft(bokeh[i], Wrap(bokX[i] - c * (W + 60) * bokK[i] / Loop, W + 60) - 50);
        for (int i = 0; i < 2; i++) {   // a streetlight every two beats, sweeping right to left over the glass
            double f = Wrap(c / (2 * Beat) + i * 0.5, 1);
            Canvas.SetLeft(sweeps[i], W + 120 - f * (W + 400)); sweeps[i].Opacity = Math.Sin(Math.PI * f);
        }
        fresh.Angle = 14 * Math.Sin(2 * Math.PI * c / (4 * Beat)) + 3 * Math.Sin(2 * Math.PI * c / Beat);
        reels[0].Angle = 360 * 9 * c / Loop; reels[1].Angle = 360 * 6 * c / Loop;
        // the name scrolls a whole number of times per loop, so it never jumps
        double passes = Math.Max(1, Math.Round(Loop * 55 / mqW));
        double x = -Wrap(c * mqW * passes / Loop, mqW);
        Canvas.SetLeft(mq1, x); Canvas.SetLeft(mq2, x + mqW);
        for (int ch = 0; ch < 2; ch++) {
            double lvl = 0.42 + 0.48 * kick + 0.1 * ((Hash(beat * 4 + (int)(bp * 4), ch) % 100) / 100.0) - (ch == 1 ? 0.05 * kick : 0);
            int lit = (int)Math.Round(Clamp(lvl) * 14);
            for (int k = 0; k < 14; k++) vu[ch, k].Opacity = k < lit ? 1 : 0.12;
        }
        ambient.Opacity = 0.6 + 0.4 * kick;
        knob.Angle = -30 + 4 * kick;
    }
}
'@
}

$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="VML tape" Width="896" Height="919" MinWidth="460" MinHeight="470" WindowStartupLocation="CenterScreen"
        Background="#07040F" Foreground="#F4F1FF" FontFamily="Bahnschrift, Segoe UI" FontSize="15" UseLayoutRounding="True"
        TextOptions.TextFormattingMode="Display">
  <Window.Resources>
    <SolidColorBrush x:Key="P.Ink" Color="#F4F1FF"/>
    <SolidColorBrush x:Key="P.Dim" Color="#8E86A8"/>
    <SolidColorBrush x:Key="P.Accent" Color="#00D1C1"/>
    <SolidColorBrush x:Key="P.Change" Color="#FFD23F"/>
    <SolidColorBrush x:Key="P.Danger" Color="#FF3B3B"/>
    <LinearGradientBrush x:Key="P.RowSel" StartPoint="0,0" EndPoint="1,0">
      <GradientStop Color="#55FF2BD6" Offset="0"/>
      <GradientStop Color="#22FF8A5B" Offset="0.6"/>
      <GradientStop Color="#00FF8A5B" Offset="1"/>
    </LinearGradientBrush>
    <LinearGradientBrush x:Key="Hot" StartPoint="0,0" EndPoint="1,0">
      <GradientStop Color="#FF2BD6" Offset="0"/>
      <GradientStop Color="#FF8A5B" Offset="1"/>
    </LinearGradientBrush>
    <!-- plain, calm buttons: rounded, upright, easy to read -->
    <Style TargetType="Button">
      <Setter Property="Foreground" Value="#E6E1FA"/>
      <Setter Property="Background" Value="#1C1533"/>
      <Setter Property="BorderBrush" Value="#43357A"/>
      <Setter Property="FontWeight" Value="SemiBold"/>
      <Setter Property="FontSize" Value="13"/>
      <Setter Property="Padding" Value="14,6"/>
      <Setter Property="Margin" Value="0,0,8,0"/>
      <Setter Property="HorizontalContentAlignment" Value="Center"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="Button">
            <Border x:Name="b" Background="{TemplateBinding Background}" BorderBrush="{TemplateBinding BorderBrush}" BorderThickness="1.5" Padding="{TemplateBinding Padding}" CornerRadius="4">
              <ContentPresenter HorizontalAlignment="{TemplateBinding HorizontalContentAlignment}" VerticalAlignment="Center"/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="BorderBrush" Value="#FF2BD6"/></Trigger>
              <Trigger Property="IsEnabled" Value="False"><Setter Property="Opacity" Value="0.35"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <Style x:Key="Primary" TargetType="Button" BasedOn="{StaticResource {x:Type Button}}">
      <Setter Property="Background" Value="{StaticResource Hot}"/>
      <Setter Property="BorderBrush" Value="#FFC2F1"/>
      <Setter Property="Foreground" Value="#12061F"/>
      <Setter Property="FontWeight" Value="Bold"/>
      <Setter Property="FontSize" Value="15"/>
      <Setter Property="Padding" Value="22,7"/>
    </Style>
    <!-- the sections: a column of tabs down the left -->
    <Style x:Key="P.Tab" TargetType="Button" BasedOn="{StaticResource {x:Type Button}}">
      <Setter Property="FontSize" Value="14"/>
      <Setter Property="Padding" Value="12,8"/>
      <Setter Property="Margin" Value="0,0,0,6"/>
      <Setter Property="HorizontalAlignment" Value="Stretch"/>
      <Setter Property="HorizontalContentAlignment" Value="Left"/>
      <Setter Property="Background" Value="#14102A"/>
      <Setter Property="Foreground" Value="#C9C2E6"/>
    </Style>
    <!-- quiet switches under the sections (music, previews, log) -->
    <Style x:Key="P.Side" TargetType="Button" BasedOn="{StaticResource {x:Type Button}}">
      <Setter Property="FontSize" Value="12.5"/>
      <Setter Property="FontWeight" Value="Normal"/>
      <Setter Property="Padding" Value="10,5"/>
      <Setter Property="Margin" Value="0,4,0,0"/>
      <Setter Property="HorizontalAlignment" Value="Stretch"/>
      <Setter Property="HorizontalContentAlignment" Value="Left"/>
      <Setter Property="Background" Value="Transparent"/>
      <Setter Property="BorderBrush" Value="#2E2550"/>
      <Setter Property="Foreground" Value="#9A92BA"/>
    </Style>
    <!-- small links for the rest (refresh, text menu, the normal window, quit) -->
    <Style x:Key="P.Link" TargetType="Button" BasedOn="{StaticResource {x:Type Button}}">
      <Setter Property="FontSize" Value="12.5"/>
      <Setter Property="FontWeight" Value="Normal"/>
      <Setter Property="Padding" Value="10,4"/>
      <Setter Property="Margin" Value="0,0,6,0"/>
      <Setter Property="Background" Value="Transparent"/>
      <Setter Property="BorderBrush" Value="Transparent"/>
      <Setter Property="Foreground" Value="#9A92BA"/>
    </Style>
    <!-- what an action does, in one line under it -->
    <Style x:Key="P.Cap" TargetType="TextBlock">
      <Setter Property="FontSize" Value="11.5"/>
      <Setter Property="Foreground" Value="#8E86A8"/>
      <Setter Property="Margin" Value="2,5,0,0"/>
      <Setter Property="TextWrapping" Value="Wrap"/>
    </Style>
    <Style x:Key="P.TabOn" TargetType="Button" BasedOn="{StaticResource P.Tab}">
      <Setter Property="Background" Value="{StaticResource Hot}"/>
      <Setter Property="BorderBrush" Value="#FFC2F1"/>
      <Setter Property="Foreground" Value="#12061F"/>
      <Setter Property="FontWeight" Value="Bold"/>
    </Style>
    <Style x:Key="P.Check" TargetType="CheckBox">
      <Setter Property="Foreground" Value="#F4F1FF"/>
      <Setter Property="FontSize" Value="16"/>
      <Setter Property="FontWeight" Value="SemiBold"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="CheckBox">
            <StackPanel Orientation="Horizontal" Background="Transparent">
              <Grid Width="22" Height="22" VerticalAlignment="Center">
                <Border x:Name="box" Background="#120C24" BorderBrush="#6B5FA0" BorderThickness="2" CornerRadius="3"/>
                <Path x:Name="tick" Data="M4.5,11 L9.5,16 L17.5,6" Stroke="#12061F" StrokeThickness="3" StrokeStartLineCap="Round" StrokeEndLineCap="Round" Visibility="Collapsed"/>
              </Grid>
              <ContentPresenter x:Name="txt" Margin="12,0,0,0" VerticalAlignment="Center" TextBlock.Foreground="#B9B1D9"/>
            </StackPanel>
            <ControlTemplate.Triggers>
              <Trigger Property="IsChecked" Value="True">
                <Setter TargetName="box" Property="Background" Value="{StaticResource Hot}"/>
                <Setter TargetName="box" Property="BorderBrush" Value="#FFC2F1"/>
                <Setter TargetName="tick" Property="Visibility" Value="Visible"/>
                <Setter TargetName="txt" Property="TextBlock.Foreground" Value="#FFFFFF"/>
              </Trigger>
              <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="box" Property="BorderBrush" Value="#FF2BD6"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <ControlTemplate x:Key="ComboToggle" TargetType="ToggleButton">
      <Border x:Name="b" Background="#150F2A" BorderBrush="#4A3B7A" BorderThickness="1.5" CornerRadius="3">
        <Path HorizontalAlignment="Right" VerticalAlignment="Center" Margin="0,0,10,0" Fill="#00D1C1" Data="M0,0 L10,0 L5,6 Z"/>
      </Border>
      <ControlTemplate.Triggers>
        <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="BorderBrush" Value="#00D1C1"/></Trigger>
      </ControlTemplate.Triggers>
    </ControlTemplate>
    <Style x:Key="P.Combo" TargetType="ComboBox">
      <Setter Property="Foreground" Value="#E6E1FA"/>
      <Setter Property="Height" Value="28"/>
      <Setter Property="FontSize" Value="14"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="ComboBox">
            <Grid>
              <ToggleButton Template="{StaticResource ComboToggle}" Focusable="False" ClickMode="Press"
                            IsChecked="{Binding IsDropDownOpen, Mode=TwoWay, RelativeSource={RelativeSource TemplatedParent}}"/>
              <ContentPresenter IsHitTestVisible="False" Margin="10,0,28,0" VerticalAlignment="Center" HorizontalAlignment="Left"
                                Content="{TemplateBinding SelectionBoxItem}"/>
              <Popup IsOpen="{TemplateBinding IsDropDownOpen}" Placement="Bottom" AllowsTransparency="True" Focusable="False">
                <Border Background="#140E28" BorderBrush="#FF2BD6" BorderThickness="1.5" MinWidth="{TemplateBinding ActualWidth}" MaxHeight="320">
                  <ScrollViewer><StackPanel IsItemsHost="True"/></ScrollViewer>
                </Border>
              </Popup>
            </Grid>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <Style TargetType="ComboBoxItem">
      <Setter Property="Foreground" Value="#E6E1FA"/>
      <Setter Property="Padding" Value="10,6"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="ComboBoxItem">
            <Border x:Name="b" Background="Transparent" Padding="{TemplateBinding Padding}"><ContentPresenter/></Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsHighlighted" Value="True"><Setter TargetName="b" Property="Background" Value="#33FF2BD6"/></Trigger>
              <Trigger Property="IsSelected" Value="True"><Setter TargetName="b" Property="Background" Value="#5500D1C1"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <!-- a chequered strip for the finish-line card -->
    <DrawingBrush x:Key="Checker" TileMode="Tile" Viewport="0,0,16,16" ViewportUnits="Absolute">
      <DrawingBrush.Drawing>
        <DrawingGroup>
          <GeometryDrawing Brush="#F4F1FF"><GeometryDrawing.Geometry><RectangleGeometry Rect="0,0,16,16"/></GeometryDrawing.Geometry></GeometryDrawing>
          <GeometryDrawing Brush="#12061F"><GeometryDrawing.Geometry><GeometryGroup><RectangleGeometry Rect="0,0,8,8"/><RectangleGeometry Rect="8,8,8,8"/></GeometryGroup></GeometryDrawing.Geometry></GeometryDrawing>
        </DrawingGroup>
      </DrawingBrush.Drawing>
    </DrawingBrush>
  </Window.Resources>
  <Viewbox Stretch="Uniform">
    <Grid x:Name="Stage" Width="880" Height="880" ClipToBounds="True" Background="#07040F">
      <Grid.RowDefinitions>
        <RowDefinition Height="300"/>
        <RowDefinition Height="*"/>
        <RowDefinition Height="Auto"/>
        <RowDefinition Height="Auto"/>
        <RowDefinition Height="Auto"/>
        <RowDefinition Height="Auto"/>
      </Grid.RowDefinitions>
      <!-- the attract screen -->
      <Canvas x:Name="Scene" Grid.Row="0" ClipToBounds="True">
        <Canvas.Background><SolidColorBrush Color="#05060D"/></Canvas.Background>
      </Canvas>
      <Canvas x:Name="Logo" Grid.Row="0"/>
      <TextBlock x:Name="Presents" Grid.Row="0" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,6,0,0" FontSize="13" FontStyle="Italic" FontWeight="SemiBold" Foreground="#C9A6FF" Text="madvillainwill presents"/>
      <TextBlock x:Name="Select" Grid.Row="0" HorizontalAlignment="Center" VerticalAlignment="Bottom" Margin="0,0,0,14" FontSize="16" FontWeight="Bold" FontStyle="Italic" Foreground="#FFD23F">
        <TextBlock.Effect><DropShadowEffect Color="#000000" BlurRadius="6" ShadowDepth="0" Opacity="0.9"/></TextBlock.Effect>
      </TextBlock>
      <Border Grid.Row="0" Visibility="Collapsed" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,116,0,0" Background="#E612061F" BorderBrush="#00D1C1" BorderThickness="1.5" Padding="16,3">
        <Border.RenderTransform><SkewTransform AngleX="-14"/></Border.RenderTransform>
        <TextBlock x:Name="Sub" FontSize="15" FontWeight="Bold" FontStyle="Italic" Foreground="#F4F1FF"/>
      </Border>
      <!-- the menu: sections down the left, the list on the right -->
      <Border Grid.Row="1" Margin="18,10,18,0" Background="#F20C0818" BorderBrush="#3A2C63" BorderThickness="1.5" CornerRadius="4">
        <Grid>
          <Grid.ColumnDefinitions>
            <ColumnDefinition Width="210"/>
            <ColumnDefinition Width="*"/>
          </Grid.ColumnDefinitions>
          <Border Background="#55000000" BorderBrush="#2E2550" BorderThickness="0,0,1.5,0">
            <DockPanel Margin="12,12,12,12" LastChildFill="False">
              <StackPanel x:Name="Tabs" DockPanel.Dock="Top"/>
              <StackPanel DockPanel.Dock="Bottom">
                <Button x:Name="BtnMusic" Style="{StaticResource P.Side}"/>
                <Button x:Name="BtnPreviews" Style="{StaticResource P.Side}"/>
                <Button x:Name="BtnLog" Style="{StaticResource P.Side}"/>
              </StackPanel>
            </DockPanel>
          </Border>
          <Grid Grid.Column="1">
            <ScrollViewer x:Name="ListScroll" VerticalScrollBarVisibility="Auto" Focusable="False" Margin="6,8,6,8">
              <StackPanel x:Name="List"/>
            </ScrollViewer>
            <Border x:Name="PreviewBox" HorizontalAlignment="Right" VerticalAlignment="Bottom" Margin="0,0,14,12" Visibility="Collapsed" IsHitTestVisible="False"
                    Background="#0C0818" BorderBrush="#00D1C1" BorderThickness="1.5" Padding="3">
              <Image x:Name="PreviewImg" Width="300" Stretch="Uniform"/>
            </Border>
            <TextBox x:Name="Log" Visibility="Collapsed" Background="#F70C0818" Foreground="#E6E1FA" BorderThickness="0" IsReadOnly="True"
                     FontFamily="Consolas" FontSize="13" TextWrapping="Wrap" VerticalScrollBarVisibility="Auto" Padding="12,8" Focusable="False"/>
            <Border x:Name="BusyShade" Background="#D80C0818" Visibility="Collapsed">
              <StackPanel HorizontalAlignment="Center" VerticalAlignment="Center">
                <TextBlock x:Name="BusyText" FontSize="26" FontWeight="Bold" Foreground="#FF2BD6" HorizontalAlignment="Center"/>
                <TextBlock x:Name="BusyHint" FontSize="13" Foreground="#8E86A8" HorizontalAlignment="Center" Margin="0,10,0,0" TextWrapping="Wrap" MaxWidth="520" TextAlignment="Center"/>
                <Button x:Name="BusyMusic" Style="{StaticResource Primary}" HorizontalAlignment="Center" Margin="0,22,0,0" Visibility="Collapsed"/>
              </StackPanel>
            </Border>
          </Grid>
        </Grid>
      </Border>
      <TextBlock x:Name="Info" Grid.Row="2" Margin="24,10,24,0" Foreground="#C9C2E6" FontSize="13" TextWrapping="Wrap" MaxHeight="36" TextTrimming="CharacterEllipsis"/>
      <TextBlock x:Name="Status" Grid.Row="3" Margin="24,4,24,0" Foreground="#00D1C1" FontSize="13" TextTrimming="CharacterEllipsis"/>
      <!-- the main actions, each with a line saying what it does -->
      <Grid Grid.Row="4" Margin="24,12,24,0">
        <Grid.ColumnDefinitions>
          <ColumnDefinition Width="Auto"/>
          <ColumnDefinition Width="*"/>
          <ColumnDefinition Width="*"/>
          <ColumnDefinition Width="*"/>
        </Grid.ColumnDefinitions>
        <StackPanel Grid.Column="0" Margin="0,0,18,0" MaxWidth="230">
          <Button x:Name="BtnApply" Style="{StaticResource Primary}" HorizontalAlignment="Left"/>
          <TextBlock x:Name="CapApply" Style="{StaticResource P.Cap}"/>
        </StackPanel>
        <StackPanel Grid.Column="1" Margin="0,0,14,0">
          <Button x:Name="BtnFix" HorizontalAlignment="Left"/>
          <TextBlock x:Name="CapFix" Style="{StaticResource P.Cap}"/>
        </StackPanel>
        <StackPanel Grid.Column="2" Margin="0,0,14,0">
          <Button x:Name="BtnProfile" HorizontalAlignment="Left"/>
          <TextBlock x:Name="CapProfile" Style="{StaticResource P.Cap}"/>
        </StackPanel>
        <StackPanel Grid.Column="3">
          <Button x:Name="BtnRemoveAll" HorizontalAlignment="Left"/>
          <TextBlock x:Name="CapRemoveAll" Style="{StaticResource P.Cap}"/>
        </StackPanel>
      </Grid>
      <DockPanel Grid.Row="5" Margin="18,10,24,10" LastChildFill="False">
        <Button x:Name="BtnRefresh" Style="{StaticResource P.Link}"/>
        <Button x:Name="BtnText" Style="{StaticResource P.Link}"/>
        <Button x:Name="BtnNormal" Style="{StaticResource P.Link}"/>
        <Button x:Name="BtnQuit" Style="{StaticResource P.Link}" DockPanel.Dock="Right"/>
        <TextBlock x:Name="Keys" Margin="12,0,0,0" VerticalAlignment="Center" Foreground="#5E5680" FontSize="11.5"/>
      </DockPanel>
      <!-- the cards -->
      <Border x:Name="Shade" Grid.RowSpan="6" Background="#C8000000" Visibility="Collapsed"/>
      <Border x:Name="ConfirmCard" Grid.RowSpan="6" HorizontalAlignment="Center" VerticalAlignment="Center" Visibility="Collapsed"
              Background="#0E0A1E" BorderBrush="#FF2BD6" BorderThickness="2" Padding="26,18" MinWidth="440" MaxWidth="760">
        <StackPanel>
          <TextBlock x:Name="ConfirmHead" FontSize="26" FontWeight="Bold" Foreground="#FFFFFF" Margin="0,0,0,10"/>
          <TextBlock x:Name="ConfirmBody" FontFamily="Consolas" FontSize="13" Foreground="#E6E1FA" TextWrapping="Wrap" Margin="0,0,0,18"/>
          <StackPanel Orientation="Horizontal" HorizontalAlignment="Right">
            <Button x:Name="ConfirmNo"/>
            <Button x:Name="ConfirmYes" Style="{StaticResource Primary}"/>
          </StackPanel>
        </StackPanel>
      </Border>
      <Border x:Name="Toast" Grid.RowSpan="6" HorizontalAlignment="Center" VerticalAlignment="Center" Visibility="Collapsed" Background="#0E0A1E" BorderThickness="3">
        <Border.BorderBrush><SolidColorBrush x:Name="ToastEdge" Color="#FF2BD6"/></Border.BorderBrush>
        <StackPanel>
          <Rectangle Height="16" Fill="{StaticResource Checker}"/>
          <StackPanel Margin="34,12,34,12">
            <TextBlock x:Name="ToastText" FontSize="40" FontWeight="Bold" Foreground="#FFFFFF" HorizontalAlignment="Center"/>
            <TextBlock x:Name="ToastSub" FontSize="13" Foreground="#B9B1D9" HorizontalAlignment="Center" TextTrimming="CharacterEllipsis" MaxWidth="600"/>
            <TextBlock x:Name="ToastHint" FontSize="13" FontWeight="SemiBold" Foreground="#FFFFFF" HorizontalAlignment="Center" Margin="0,10,0,0"/>
            <TextBlock x:Name="ToastArt" FontFamily="Consolas" FontSize="9" HorizontalAlignment="Center" Margin="0,12,0,0" Visibility="Collapsed">
              <TextBlock.Foreground>
                <LinearGradientBrush StartPoint="0,0" EndPoint="1,0">
                  <GradientStop Color="#FF2BD6" Offset="0"/>
                  <GradientStop Color="#FFB347" Offset="0.5"/>
                  <GradientStop Color="#00D1C1" Offset="1"/>
                </LinearGradientBrush>
              </TextBlock.Foreground>
            </TextBlock>
          </StackPanel>
          <Rectangle Height="16" Fill="{StaticResource Checker}"/>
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
foreach ($n in 'Stage', 'Scene', 'Logo', 'Presents', 'Sub', 'Select') { $ui[$n] = $win.FindName($n) }
$icon = Join-Path $Root 'tools\launcher\vibecheck_tape.ico'   # its own icon (tools\make_loader_icons.py)
if (-not (Test-Path -LiteralPath $icon)) { $icon = Join-Path $Root 'tools\launcher\vibecheck.ico' }
if (Test-Path -LiteralPath $icon) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$icon) } catch { } }

$VmlName = 'tape'
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
. (Join-Path $PSScriptRoot 'VML.Panel.ps1')

# ---- the attract screen ----
$fx = New-Object TapeDeck $ui.Scene, 880, 300
function On-LookData {
    $fx.SetBanner((Get-LoaderName))   # the name and version ride in on the banner
    $ui.Select.Visibility = 'Collapsed'
}
$win.Add_Closing({
    param($sender, $e)
    if (Stop-ForClose $e) { return }   # a read gets cancelled; an install finishes first, then the window closes
    $fx.Stop()
    # the music fades out after the window is gone (Wait-MusicFade)
})

$ui.Keys.Text = ''
if ($SelfTestPng) {
    $d = Get-ListNow
    if (-not $d) { 'SELFTEST FAILED: no mod list'; return }
    Use-Data $d
    if ($Tab) { Show-Tab $S.TabList[[int]$Tab].Key }
    if ($Pnl.Rows.Count -gt 1) { Select-PanelRow 1 }
    Add-Log 'Self-test render.'
    if ($BusyTest) { $S.Muted = $false; Set-Busy $true 'Checking your mods...'; On-Progress 0.45 }   # the loading bar part way
    if ($ConfirmTest) { Show-Confirm (T 'gui_confirm_title') ("+  " + (T 'plan_install') + "  Minimap`n~  " + (T 'plan_switch') + "  VCCC-DarkMode  ->  VCCC-DarkMode-Silver`n-  " + (T 'plan_remove') + "  VCCC-SkillHUD") '#FF2BD6' { } }
    if ($ToastTest) { Show-Toast ($ToastTest -like 'ok*') $(if ($ToastTest -like 'ok*') { 'Minimap angle set to Top down.' } else { '' }) -Freeze -Close }
    $fx.Frame($(if ($SceneAt) { [double]$SceneAt } else { 3.0 }), 0)
    [void](Use-Headless 880 880)
    Save-Png $ui.Stage 880 880 $SelfTestPng
    "rendered $SelfTestPng"
    return
}
if ($GifOut) {
    # the whole 22.9 s loop, 20 frames a second; the scene is a pure function of time, so the last frame runs into the first
    $d = Get-ListNow
    if ($d) { Use-Data $d }
    [void](Use-Headless 880 880)
    $dir = Join-Path $env:TEMP ('vibecheck_gif_' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force $dir | Out-Null
    $fps = 21   # 21 frames a second fits the 22.86 s loop exactly (480 frames)
    for ($i = 0; $i -lt [TapeDeck]::Loop * $fps; $i++) {
        $fx.Frame($i / $fps, 1 / $fps)
        Save-Png $ui.Stage 880 880 (Join-Path $dir ('f{0:D4}.png' -f $i))
    }
    $vf = 'crop=880:300:0:0,split[a][b];[a]palettegen=max_colors=128:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4'
    & ffmpeg -v error -y -framerate $fps -i (Join-Path $dir 'f%04d.png') -vf $vf -loop 0 $GifOut
    $ok = $LASTEXITCODE -eq 0
    Remove-Item -Recurse -Force $dir -ErrorAction SilentlyContinue
    if ($ok) { "rendered $GifOut" } else { 'GIF FAILED (is ffmpeg on the PATH?)' }
    return
}
if ($TestKeys) { Start-TestKeys 880 880; return }
Start-GameWatch
$win.Add_ContentRendered({ $fx.Start(); Initialize-Music (Join-Path $PSScriptRoot 'tape_tune.wav') 'tape'; Load-Data })
[void]$win.ShowDialog()
Wait-MusicFade
