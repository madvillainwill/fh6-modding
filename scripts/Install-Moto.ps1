<#
.SYNOPSIS
  The vibecheck mod installer as a night run on an elevated highway, side on (the Moto look): our rider in a pink
  jacket on a black sport bike holds the middle while the city streams past in layers, a rival on a teal bike draws
  level, our rider pops a wheelie and the rival drops back, and overhead gantry signs carry the loader's name and
  version. Chunky pixels, sharp text. Square window, easy to read: sections down the left, a checkbox per mod,
  a dropdown for its version, settings as dropdowns.
  Same jobs and back end as every loader: Mod-Menu.ps1's non-interactive modes, so every install still goes through
  Deploy-Mod.ps1 / Restore-Vanilla.ps1 with backups, records and checks.
  Engine: scripts\VML.Core.ps1, menu: scripts\VML.Panel.ps1, tune: scripts\music_moto.mp3 if you have one, else
  tools\make_retro_tune.py --style nightdrive.
  Keys: Up/Down pick, Space/Enter switch, Left/Right version, Q/E section, A apply, F fix, X remove all,
  P profile, R refresh, T text menu, N normal window, M music, V previews, L log, Esc quit.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-Moto.ps1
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
    [string]$SceneAt,          # with -SelfTestPng: the moment of the 24 s loop to draw (seconds)
    [string]$GifOut            # render the 24 s loop as a seamlessly looping GIF and exit (no window, no music)
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Xaml

$Root = Split-Path $PSScriptRoot -Parent
$Menu = Join-Path $PSScriptRoot 'Mod-Menu.ps1'
$Pass = ''
if ($ConfigPath) { $Pass += " -ConfigPath `"$ConfigPath`"" }
if ($ModsPath) { $Pass += " -ModsPath `"$ModsPath`"" }

# The Moto look's scene: a night run on an elevated highway, side on, 24 s, repeating exactly. Our rider in a pink
# jacket on a black sport bike holds the middle of the screen while the city streams past in four layers: far towers,
# nearer towers with neon, the highway deck with lamp posts, and a guardrail rushing by up front. A rival on a teal
# bike draws level, the two run side by side, our rider pops a wheelie and the rival drops back. Overhead gantry signs
# carry the loader's name and version. Everything but the text is drawn at a quarter size and blown up with hard
# pixel edges; every layer scrolls a whole number of tiles per loop, so it repeats seamlessly.
if (-not ('MotoRun' -as [type])) {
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
using System.Windows.Media.Imaging;
using System.Windows.Shapes;
public class MotoRun {
    public const double Loop = 24;
    const double PX = 2.5; const int NW = 352, NH = 120, DECK = 92;
    Canvas scene; double W, H;
    Image[] layer = new Image[4]; int[] laps = { 1, 4, 30, 48 };      // tiles per loop for far, mid, deck, rail
    Image me, rival; RotateTransform meRot = new RotateTransform(), rivalRot = new RotateTransform();
    BitmapSource[] meF = new BitmapSource[2], rivalF = new BitmapSource[2];
    Canvas gantry; TextBlock gText; Rectangle[] streaks = new Rectangle[10];
    Ellipse meTail, rivalTail;
    Stopwatch sw = Stopwatch.StartNew(); double last = -1;

    static Color C(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
    static SolidColorBrush B(string hex) { var b = new SolidColorBrush(C(hex)); b.Freeze(); return b; }
    static double Wrap(double v, double p) { v %= p; if (v < 0) v += p; return v; }
    static double Clamp(double v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }
    static double Ease(double v) { v = Clamp(v); return v * v * (3 - 2 * v); }
    static Rectangle R(Canvas into, double x, double y, double w, double h, Brush b) { var r = new Rectangle(); r.Width = w; r.Height = h; r.Fill = b; Canvas.SetLeft(r, x); Canvas.SetTop(r, y); into.Children.Add(r); return r; }
    static Ellipse E(Canvas into, double cx, double cy, double rx, double ry, Brush b) { var e = new Ellipse(); e.Width = rx * 2; e.Height = ry * 2; e.Fill = b; Canvas.SetLeft(e, cx - rx); Canvas.SetTop(e, cy - ry); into.Children.Add(e); return e; }
    static Polygon P(Canvas into, Brush b, params double[] xy) { var p = new Polygon(); p.Fill = b; var pc = new PointCollection(); for (int i = 0; i + 1 < xy.Length; i += 2) pc.Add(new Point(xy[i], xy[i + 1])); p.Points = pc; into.Children.Add(p); return p; }
    static RadialGradientBrush Glow(Color c, byte a) { var g = new RadialGradientBrush(); g.GradientStops.Add(new GradientStop(Color.FromArgb(a, c.R, c.G, c.B), 0)); g.GradientStops.Add(new GradientStop(Color.FromArgb(0, c.R, c.G, c.B), 1)); g.Freeze(); return g; }
    static BitmapSource Pixelate(Canvas art, int w, int h) {
        art.Width = w; art.Height = h;
        art.Measure(new Size(w, h)); art.Arrange(new Rect(0, 0, w, h)); art.UpdateLayout();
        var rtb = new RenderTargetBitmap(w, h, 96, 96, PixelFormats.Pbgra32); rtb.Render(art); rtb.Freeze(); return rtb;
    }
    Image Show(BitmapSource b, double nx, double ny) {
        var im = new Image(); im.Source = b; im.Width = b.PixelWidth * PX; im.Height = b.PixelHeight * PX; im.Stretch = Stretch.Fill;
        RenderOptions.SetBitmapScalingMode(im, BitmapScalingMode.NearestNeighbor);
        Canvas.SetLeft(im, nx * PX); Canvas.SetTop(im, ny * PX); scene.Children.Add(im); return im;
    }

    // each scrolling layer is two tiles side by side (704 wide) so it can slide one tile and wrap
    static BitmapSource Far() {
        var c = new Canvas(); var rnd = new Random(11);
        for (int k = 0; k < 2; k++) {
            var r2 = new Random(11);
            for (int x = 0; x < NW; x += 14 + r2.Next(10)) {
                int h = 20 + r2.Next(34), w = 10 + r2.Next(12);
                R(c, k * NW + x, 70 - h, w, h + 10, B("#1C1236"));
                for (int q = 0; q < 5; q++) if (r2.Next(3) == 0) R(c, k * NW + x + 2 + r2.Next(Math.Max(1, w - 4)), 72 - h + r2.Next(h), 1, 1, B("#7A5AA8"));
            }
        }
        return Pixelate(c, NW * 2, NH);
    }
    static BitmapSource Mid() {
        var c = new Canvas();
        string[] neon = { "#FF2BD6", "#00D1C1", "#A66BFF", "#FFB347" };
        for (int k = 0; k < 2; k++) {
            var r2 = new Random(23);
            for (int x = 0; x < NW; x += 30 + r2.Next(20)) {
                int h = 30 + r2.Next(36), w = 20 + r2.Next(16), o = k * NW + x;
                R(c, o, 84 - h, w, h + 10, B("#140C24")); R(c, o, 84 - h, w, 1, B("#2A1E44"));
                for (int yy = 86 - h; yy < 84; yy += 4) for (int xx = 2; xx < w - 2; xx += 4) if (r2.Next(4) == 0) R(c, o + xx, yy, 2, 2, B(r2.Next(3) == 0 ? "#FFD27A" : "#3A2C5A"));
                if (r2.Next(2) == 0) { var col = B(neon[r2.Next(neon.Length)]); R(c, o + 3, 88 - h, w - 6, 2, col); }
                if (r2.Next(3) == 0) { R(c, o + w / 2, 78 - h, 1, 6, B("#2A1E44")); R(c, o + w / 2, 77 - h, 1, 1, B("#FF3A3A")); }
            }
        }
        return Pixelate(c, NW * 2, NH);
    }
    static BitmapSource Deck() {
        var c = new Canvas();
        for (int k = 0; k < 2; k++) {
            int o = k * NW;
            R(c, o, DECK, NW, 4, B("#2A2636")); R(c, o, DECK + 4, NW, 1, B("#4A4560"));          // the road surface edge
            R(c, o, DECK + 5, NW, 14, B("#120E1C"));                                              // the deck's side
            for (int x = 0; x < NW; x += 22) R(c, o + x, DECK + 6, 10, 1, B("#3A3550"));       // panel joints
            for (int x = 0; x < NW; x += 44) { R(c, o + x + 6, DECK + 19, 8, 12, B("#0E0B16")); }   // pillars under
            for (int x = 0; x < NW; x += 88) {                                                     // lamp posts on the far side
                R(c, o + x + 40, DECK - 40, 1.5f, 40, B("#3A3448")); R(c, o + x + 40, DECK - 40, 9, 1.5f, B("#3A3448"));
                R(c, o + x + 46, DECK - 39, 4, 1, B("#FFE6A0"));
            }
            for (int x = 0; x < NW; x += 11) R(c, o + x, DECK - 6, 1, 6, B("#2C2838"));         // far rail posts
            R(c, o, DECK - 6, NW, 1, B("#3A3448"));
        }
        return Pixelate(c, NW * 2, NH);
    }
    static BitmapSource Rail() {
        var c = new Canvas();
        for (int k = 0; k < 2; k++) {
            int o = k * NW;
            R(c, o, DECK + 4, NW, 2, B("#8A8AA0")); R(c, o, DECK + 7, NW, 1, B("#5A5A70"));
            for (int x = 0; x < NW; x += 22) R(c, o + x, DECK + 4, 2, 16, B("#1A1826"));
        }
        return Pixelate(c, NW * 2, NH);
    }
    // a sport bike and rider, 40 x 26, facing right; two wheel frames
    static BitmapSource Bike(string jacket, string paint, string helmet, int f) {
        var c = new Canvas(); var blk = B("#0B0B10"); var rim = B("#6A6A80");
        foreach (double wx in new double[] { 8, 32 }) {
            E(c, wx, 20, 5.5, 5.5, blk); E(c, wx, 20, 3, 3, rim); E(c, wx, 20, 1.6, 1.6, blk);
            if (f == 0) { R(c, wx - 3, 19.5, 6, 1, blk); } else { R(c, wx - 0.5, 17, 1, 6, blk); }
        }
        P(c, B(paint), 10, 14, 30, 11, 36, 15, 30, 18, 12, 18);                 // fairing and tank
        P(c, blk, 6, 13, 16, 12, 16, 15, 6, 16);                                 // tail and seat
        R(c, 3, 13, 3, 2, B("#FF2030"));                                         // tail light
        R(c, 34, 14, 3, 1.5f, B("#FFF6D8"));                                     // headlight
        R(c, 12, 17, 16, 2, B("#2A2A34")); R(c, 6, 18, 8, 1.5f, B("#4A4A58"));  // engine and pipe
        P(c, B(jacket), 14, 12, 20, 4, 26, 5, 24, 11, 18, 13);                   // rider tucked in
        R(c, 14, 12, 7, 4, B("#15151C")); R(c, 18, 15, 4, 4, B("#15151C"));      // legs
        E(c, 25, 4, 3.6, 3.4, B(helmet)); R(c, 25, 3, 3.5, 1.5f, B("#1A1F33")); // helmet and visor
        R(c, 25, 7, 6, 1.5f, B(jacket));                                         // arm to the bars
        return Pixelate(c, 40, 26);
    }

    public MotoRun(Canvas scene, double w, double h) {
        this.scene = scene; W = w; H = h;
        var sky = new Canvas();
        string[] bands = { "#07041A", "#0C0624", "#130830", "#1B0B3A", "#260E46", "#341150", "#46145A", "#5C1A62" };
        for (int i = 0; i < bands.Length; i++) R(sky, 0, i * 11, NW, 11, B(bands[i]));
        var rnd = new Random(5); for (int i = 0; i < 50; i++) R(sky, rnd.Next(NW), rnd.Next(60), 1, 1, B(rnd.Next(4) == 0 ? "#FFFFFF" : "#8A7AB8"));
        E(sky, 270, 18, 13, 13, B("#F4E9FF")); E(sky, 265, 15, 3, 3, B("#DCCDF2")); E(sky, 274, 22, 2, 2, B("#DCCDF2")); E(sky, 276, 13, 1.5, 1.5, B("#DCCDF2"));
        R(sky, 0, 88, NW, 32, B("#0A0614"));
        Show(Pixelate(sky, NW, NH), 0, 0);
        E(scene, 270 * PX, 18 * PX, 110, 110, Glow(C("#C9A6FF"), 40));
        E(scene, W / 2, 75 * PX, 520, 60, Glow(C("#FF2BD6"), 38));               // the city's glow on the haze
        layer[0] = Show(Far(), 0, 0); layer[1] = Show(Mid(), 0, 0); layer[2] = Show(Deck(), 0, 0);
        // the gantry over the road, carrying the loader's name
        gantry = new Canvas(); scene.Children.Add(gantry);
        R(gantry, 0, 0, 8, (DECK - 2) * PX, B("#1A1826")); R(gantry, 470, 0, 8, (DECK - 2) * PX, B("#1A1826"));
        var sg = R(gantry, -10, 22, 498, 40, B("#0A3A2A")); sg.Stroke = B("#F4F1FF"); sg.StrokeThickness = 2; sg.RadiusX = sg.RadiusY = 3;
        gText = new TextBlock(); gText.FontFamily = new FontFamily("Bahnschrift SemiBold, Segoe UI"); gText.FontSize = 19; gText.Foreground = B("#F4F1FF");
        gText.Width = 498; gText.TextAlignment = TextAlignment.Center; Canvas.SetLeft(gText, -10); Canvas.SetTop(gText, 30); gantry.Children.Add(gText);
        for (int i = 0; i < 2; i++) { meF[i] = Bike("#FF5FC8", "#16161E", "#F4F1FF", i); rivalF[i] = Bike("#2A2E38", "#00D1C1", "#101018", i); }
        rivalTail = E(scene, 0, 0, 40, 14, Glow(C("#FF2030"), 120)); meTail = E(scene, 0, 0, 40, 14, Glow(C("#FF2030"), 120));
        rival = Show(rivalF[0], 0, DECK - 24); rival.RenderTransformOrigin = new Point(0.2, 0.8); rival.RenderTransform = rivalRot;
        me = Show(meF[0], 120, DECK - 24); me.RenderTransformOrigin = new Point(0.2, 0.8); me.RenderTransform = meRot;
        for (int i = 0; i < streaks.Length; i++) streaks[i] = R(scene, 0, 0, 60, 1.5, B("#55FFFFFF"));
        layer[3] = Show(Rail(), 0, 0);
        SetBanner("ViBECHECK MOD LOADER (VML)");
    }

    public void SetBanner(string text) { gText.Text = text; }
    public void Start() { CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) { double t = sw.Elapsed.TotalSeconds; double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t; Frame(t, dt); }

    public void Frame(double t, double dt) {
        double c = Wrap(t, Loop);
        for (int i = 0; i < 4; i++) {
            double off = Wrap(c / Loop * laps[i], 1) * NW;
            Canvas.SetLeft(layer[i], -Math.Round(off) * PX);
        }
        int wf = (int)(Wrap(c, 0.1) / 0.05);
        // our rider: a gentle sway, a wheelie from 11 to 13.4 s
        double wh = Ease((c - 11.0) / 0.5) * (1 - Ease((c - 12.9) / 0.5));
        meRot.Angle = -16 * wh; me.Source = meF[wf];
        double mx = 120 + 4 * Math.Sin(2 * Math.PI * c / 6);
        Canvas.SetLeft(me, Math.Round(mx) * PX); Canvas.SetTop(me, (DECK - 24 + (Wrap(c, 0.4) < 0.2 ? 0 : 0.4)) * PX);
        // the rival: draws level from behind (3-8 s), runs side by side, drops back after the wheelie
        double rx = -50 + 140 * Ease((c - 3) / 5) - 160 * Ease((c - 13.8) / 4);
        rival.Source = rivalF[wf]; rivalRot.Angle = 0;
        Canvas.SetLeft(rival, Math.Round(rx) * PX); Canvas.SetTop(rival, (DECK - 27) * PX); rival.Opacity = rx > -45 ? 1 : 0;
        Canvas.SetLeft(meTail, mx * PX - 30); Canvas.SetTop(meTail, (DECK - 12) * PX - 14);
        Canvas.SetLeft(rivalTail, rx * PX - 30); Canvas.SetTop(rivalTail, (DECK - 15) * PX - 14); rivalTail.Opacity = rival.Opacity;
        // the gantry comes past twice a loop, at road speed
        double roadSpeed = laps[2] * NW / Loop * PX;              // px a second
        double gx = W + 40 - Wrap(c - 2, 12) * roadSpeed;
        Canvas.SetLeft(gantry, gx); gantry.Visibility = gx > -520 ? Visibility.Visible : Visibility.Hidden;
        // speed streaks in the air
        for (int i = 0; i < streaks.Length; i++) {
            double a = Wrap(c * 3 + i * 0.37, 1);
            Canvas.SetLeft(streaks[i], W - a * (W + 120)); Canvas.SetTop(streaks[i], 40 + (i * 53) % 170);
            streaks[i].Opacity = Math.Sin(Math.PI * a) * 0.6;
        }
    }
}
'@
}

$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="VML moto" Width="896" Height="919" MinWidth="460" MinHeight="470" WindowStartupLocation="CenterScreen"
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
        <Canvas.Background><SolidColorBrush Color="#07041A"/></Canvas.Background>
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
$icon = Join-Path $Root 'tools\launcher\vibecheck_moto.ico'   # its own icon (tools\make_loader_icons.py)
if (-not (Test-Path -LiteralPath $icon)) { $icon = Join-Path $Root 'tools\launcher\vibecheck.ico' }
if (Test-Path -LiteralPath $icon) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$icon) } catch { } }

$VmlName = 'moto'
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
. (Join-Path $PSScriptRoot 'VML.Panel.ps1')

# ---- the attract screen ----
$fx = New-Object MotoRun $ui.Scene, 880, 300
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
    $fx.Frame($(if ($SceneAt) { [double]$SceneAt } else { 9.0 }), 0)
    [void](Use-Headless 880 880)
    Save-Png $ui.Stage 880 880 $SelfTestPng
    "rendered $SelfTestPng"
    return
}
if ($GifOut) {
    # the whole 24 s loop, 20 frames a second; the scene is a pure function of time, so the last frame runs into the first
    $d = Get-ListNow
    if ($d) { Use-Data $d }
    [void](Use-Headless 880 880)
    $dir = Join-Path $env:TEMP ('vibecheck_gif_' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force $dir | Out-Null
    $fps = 20
    for ($i = 0; $i -lt [MotoRun]::Loop * $fps; $i++) {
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
$win.Add_ContentRendered({ $fx.Start(); Initialize-Music (Join-Path $PSScriptRoot 'nightdrive_tune.wav') 'nightdrive'; Load-Data })
[void]$win.ShowDialog()
Wait-MusicFade
