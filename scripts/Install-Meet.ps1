<#
.SYNOPSIS
  The vibecheck mod installer as a late-night car meet under the overpass (the Meet look): the club's cars roll in
  and park in a row, the crowd wanders in, the black coupe in the middle lights up a burnout while every phone
  flashes, then red and blue lights wash the lot and everyone scatters. The loader's name and version hang on the
  banner. Chunky pixels, sharp text. Square window, easy to read: sections down the left, a checkbox per mod,
  a dropdown for its version, settings as dropdowns.
  Same jobs and back end as every loader: Mod-Menu.ps1's non-interactive modes, so every install still goes through
  Deploy-Mod.ps1 / Restore-Vanilla.ps1 with backups, records and checks.
  Engine: scripts\VML.Core.ps1, menu: scripts\VML.Panel.ps1, tune: scripts\music_meet.mp3 if you have one, else
  tools\make_retro_tune.py --style garage.
  Keys: Up/Down pick, Space/Enter switch, Left/Right version, Q/E section, A apply, F fix, X remove all,
  P profile, R refresh, T text menu, N normal window, M music, V previews, L log, Esc quit.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-Meet.ps1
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

# The Meet look's scene: a late-night car meet in a parking lot under the overpass, 24 s, repeating exactly. Five of
# the club's cars roll in one by one and park in a row, the crowd wanders in, and the black coupe in the middle lights
# up a burnout while every phone in the lot flashes. Then red and blue lights wash over everything, the cars peel out
# one after another and the crowd scatters, leaving an empty lot for the next meet. The loader's name and version are
# on the banner hung from the overpass. Everything but the text is drawn at a quarter size with hard pixel edges.
if (-not ('CarMeet' -as [type])) {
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
public class CarMeet {
    public const double Loop = 24;
    const double PX = 2.5; const int NW = 352, NH = 120, GROUND = 102;
    Canvas scene; double W, H;
    static readonly double[] Slot = { 26, 88, 150, 212, 274 };
    static readonly double[] Arrive = { 0.8, 2.4, 4.0, 5.6, 7.2 }, Leave = { 18.9, 19.5, 18.6, 19.2, 19.8 };
    Image[] cars = new Image[5]; BitmapSource[,] carF = new BitmapSource[5, 2]; Ellipse[] tails = new Ellipse[5], beams = new Ellipse[5];
    Image[] people = new Image[9]; BitmapSource[,] pplF = new BitmapSource[9, 2]; double[] pplX = new double[9]; Rectangle[] flash = new Rectangle[9];
    Ellipse[] smoke = new Ellipse[18]; Ellipse redWash, blueWash; TextBlock bannerText;
    Stopwatch sw = Stopwatch.StartNew(); double last = -1;

    static Color C(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
    static SolidColorBrush B(string hex) { var b = new SolidColorBrush(C(hex)); b.Freeze(); return b; }
    static double Wrap(double v, double p) { v %= p; if (v < 0) v += p; return v; }
    static double Clamp(double v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }
    static double Ease(double v) { v = Clamp(v); return v * v * (3 - 2 * v); }
    static Rectangle R(Canvas into, double x, double y, double w, double h, Brush b) { var r = new Rectangle(); r.Width = Math.Max(0, w); r.Height = Math.Max(0, h); r.Fill = b; Canvas.SetLeft(r, x); Canvas.SetTop(r, y); into.Children.Add(r); return r; }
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

    static BitmapSource Lot() {
        var c = new Canvas(); var rnd = new Random(12);
        string[] sky = { "#07051A", "#0C0824", "#130B2E", "#1A0E38" };
        for (int i = 0; i < 4; i++) R(c, 0, i * 10, NW, 10, B(sky[i]));
        for (int i = 0; i < 30; i++) R(c, rnd.Next(NW), rnd.Next(26), 1, 1, B("#8A7AB8"));
        for (int x = 0; x < NW; x += 22) { int h = 10 + rnd.Next(26); R(c, x, 58 - h, 20, h, B("#160F2A")); for (int k = 0; k < 4; k++) if (rnd.Next(2) == 0) R(c, x + 2 + rnd.Next(16), 60 - h + rnd.Next(h - 2), 1, 1, B("#C9A05A")); }
        // the overpass across the top, its pillars down to the lot
        R(c, 0, 14, NW, 10, B("#2A2438")); R(c, 0, 14, NW, 2, B("#3E3650")); R(c, 0, 24, NW, 2, B("#16121E"));
        for (int x = 0; x < NW; x += 10) R(c, x, 11, 1, 3, B("#3E3650"));
        foreach (int px in new[] { 60, 300 }) { R(c, px, 26, 12, 60, B("#221C2E")); R(c, px, 26, 2, 60, B("#2E2840")); }
        // the corner store on the left: lit window, neon 24/7
        R(c, 0, 52, 44, 36, B("#241A30")); R(c, 4, 64, 36, 18, B("#FFE2A8")); R(c, 4, 64, 36, 2, B("#FFF4D8"));
        for (int k = 0; k < 5; k++) R(c, 6 + k * 7, 70, 4, 10, B("#D8B878"));
        R(c, 8, 56, 26, 5, B("#120814"));
        // the lot: kerb, wheel stops, a lamp post or three
        R(c, 0, 86, NW, 2, B("#3A3446")); R(c, 0, 88, NW, NH - 88, B("#1A1724"));
        for (int x = 0; x < NW; x += 31) R(c, x + 6, 96, 18, 1, B("#2C2838"));
        foreach (int lx in new[] { 120, 240, 340 }) { R(c, lx, 34, 2, 54, B("#2A2A36")); R(c, lx - 6, 33, 12, 2, B("#3A3A48")); R(c, lx - 4, 35, 8, 1, B("#FFE6A0")); }
        return Pixelate(c, NW, NH);
    }
    // side-on cars, 48 x 18, facing left: coupe / hatch / wagon / fastback / pickup, two wheel frames
    static BitmapSource Car(string body, string trim, int kind, int f) {
        var c = new Canvas(); var blk = B("#0B0B10"); var glass = B("#1A1F33");
        double roofF = kind == 1 ? 12 : 14, roofB = kind == 2 ? 40 : (kind == 4 ? 26 : 34), roofY = kind == 3 ? 5 : 4;
        R(c, 2, 9, 44, 6, B(body));
        P(c, B(body), roofF - 2, 9, roofF, roofY, roofB, roofY, roofB + (kind == 3 ? 8 : 4), 9);
        P(c, glass, roofF + 1, 9, roofF + 2, roofY + 1.5, (roofF + roofB) / 2 - 1, roofY + 1.5, (roofF + roofB) / 2 - 1, 9);
        P(c, glass, (roofF + roofB) / 2 + 1, 9, (roofF + roofB) / 2 + 1, roofY + 1.5, roofB - 1, roofY + 1.5, roofB + 2, 9);
        if (kind == 4) { R(c, 27, 6, 19, 3, B(body)); R(c, 27, 6, 19, 1, B(trim)); }
        R(c, 2, 12, 44, 1, B(trim));                                   // the stripe
        R(c, 1, 10, 2, 2, B("#FFF6D8")); R(c, 45, 10, 2, 2, B("#FF2030"));   // headlight, tail light
        R(c, 2, 15, 44, 1, B("#0E0E14"));
        foreach (double wx in new double[] { 10, 38 }) {
            E(c, wx, 15, 3.6, 3.6, blk); E(c, wx, 15, 2, 2, B("#8A8AA0")); E(c, wx, 15, 0.8, 0.8, blk);
            if (f == 0) R(c, wx - 2, 14.6, 4, 0.8, blk); else R(c, wx - 0.4, 13, 0.8, 4, blk);
        }
        return Pixelate(c, 48, 19);
    }
    static BitmapSource Person(string top, string skin, bool hood, int f) {
        var c = new Canvas(); var blk = B("#121018");
        R(c, 2, 1, 3, 3, B(skin)); if (hood) R(c, 1.5, 0.5, 4, 1.5, B(top)); else R(c, 2, 0.5, 3, 1, B("#1A1210"));
        R(c, 1.5, 4, 4, 5, B(top));
        if (f == 0) { R(c, 2, 9, 1.4, 5, blk); R(c, 3.8, 9, 1.4, 5, blk); } else { R(c, 1, 9, 1.4, 5, blk); R(c, 4.6, 9, 1.4, 5, blk); }
        R(c, 5, 5, 1.5, 1, B(skin));                                   // the arm holding a phone up
        return Pixelate(c, 8, 14);
    }

    public CarMeet(Canvas scene, double w, double h) {
        this.scene = scene; W = w; H = h;
        Show(Lot(), 0, 0);
        foreach (int lx in new[] { 120, 240, 340 }) E(scene, (lx + 1) * PX, 70 * PX, 90, 120, Glow(C("#FFB45A"), 50));
        E(scene, 22 * PX, 72 * PX, 90, 60, Glow(C("#FFE2A8"), 50));
        var neon = new TextBlock(); neon.Text = "24/7"; neon.FontFamily = new FontFamily("Arial Black"); neon.FontSize = 11; neon.Foreground = B("#00D1C1");
        neon.Effect = new DropShadowEffect { Color = C("#00D1C1"), BlurRadius = 10, ShadowDepth = 0, Opacity = 1 }; Canvas.SetLeft(neon, 30); Canvas.SetTop(neon, 56 * PX - 2); scene.Children.Add(neon);
        // the banner under the overpass
        var ban = new Border(); ban.Background = B("#E60A0614"); ban.BorderBrush = B("#FF2BD6"); ban.BorderThickness = new Thickness(2); ban.CornerRadius = new CornerRadius(3); ban.Padding = new Thickness(14, 3, 14, 4);
        ban.Effect = new DropShadowEffect { Color = C("#FF2BD6"), BlurRadius = 12, ShadowDepth = 0, Opacity = 0.8 };
        var sp = new StackPanel();
        var t1 = new TextBlock(); t1.Text = "ViBECHECK CAR CLUB  -  MEET TONIGHT"; t1.FontFamily = new FontFamily("Arial Black"); t1.FontSize = 13; t1.Foreground = B("#FFFFFF"); t1.HorizontalAlignment = HorizontalAlignment.Center; sp.Children.Add(t1);
        bannerText = new TextBlock(); bannerText.FontFamily = new FontFamily("Bahnschrift SemiBold, Segoe UI"); bannerText.FontSize = 12; bannerText.Foreground = B("#FF9BEA"); bannerText.HorizontalAlignment = HorizontalAlignment.Center; sp.Children.Add(bannerText);
        ban.Child = sp; ban.Width = 380; Canvas.SetLeft(ban, (W - 380) / 2); Canvas.SetTop(ban, 26 * PX + 4); scene.Children.Add(ban);
        // the crowd stands behind the row of cars
        string[] tops = { "#FF2BD6", "#2A2E38", "#00D1C1", "#F4F1FF", "#A66BFF", "#3A3446", "#FFB347", "#1E1A26", "#5A2236" };
        string[] skins = { "#E8B48C", "#8A5A3C", "#C99A72", "#F0C8A0", "#6A4430" };
        for (int i = 0; i < 9; i++) {
            pplX[i] = 18 + i * 36 + (i % 2) * 8;
            for (int f = 0; f < 2; f++) pplF[i, f] = Person(tops[i], skins[i % skins.Length], i % 3 == 1, f);
            people[i] = Show(pplF[i, 0], pplX[i], GROUND - 21);
            flash[i] = R(scene, 0, 0, 5, 5, B("#FFFFFF"));
        }
        string[][] paint = { new[] { "#F4F1FF", "#FF2BD6" }, new[] { "#2B3A55", "#00D1C1" }, new[] { "#2C2C3A", "#FF2BD6" }, new[] { "#7A1B4E", "#F4F1FF" }, new[] { "#4A4E57", "#FFB347" } };
        int[] kinds = { 0, 1, 3, 2, 4 };
        for (int k = 0; k < 5; k++) {
            for (int f = 0; f < 2; f++) carF[k, f] = Car(paint[k][0], paint[k][1], kinds[k], f);
            beams[k] = E(scene, 0, 0, 70, 16, Glow(C("#FFF0C8"), 70));
            tails[k] = E(scene, 0, 0, 18, 10, Glow(C("#FF2030"), 160));
            cars[k] = Show(carF[k, 0], 400, GROUND - 17);
        }
        for (int i = 0; i < smoke.Length; i++) smoke[i] = E(scene, 0, 0, 10, 10, B("#C8C4D8"));
        redWash = E(scene, 0, H / 2, 420, 260, Glow(C("#FF1A2E"), 120)); blueWash = E(scene, W, H / 2, 420, 260, Glow(C("#1A5AFF"), 120));
        SetBanner("ViBECHECK MOD LOADER (VML)");
    }

    public void SetBanner(string text) { bannerText.Text = text; }
    public void Start() { CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) { double t = sw.Elapsed.TotalSeconds; double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t; Frame(t, dt); }

    public void Frame(double t, double dt) {
        double c = Wrap(t, Loop);
        bool burn = c > 10.5 && c < 15.5;
        for (int k = 0; k < 5; k++) {
            // roll in from the right and ease into the slot; peel out to the left when the lights come
            double x, speed;
            double a = (c - Arrive[k]) / 2.2, l = (c - Leave[k]) / 1.4;
            if (c < Arrive[k]) { x = 400; speed = 0; }
            else if (c < Leave[k]) { double e = Ease(a); x = 380 + (Slot[k] - 380) * (1 - (1 - Clamp(a)) * (1 - Clamp(a))); speed = a < 1 ? 1 - a : 0; }
            else { x = Slot[k] - 420 * l * l; speed = 1; }
            bool spin = speed > 0.05 || (k == 2 && burn);
            cars[k].Source = carF[k, spin ? (int)(Wrap(c, 0.08) / 0.04) : 0];
            double shake = (k == 2 && burn) ? (Wrap(c, 0.1) < 0.05 ? 0.4 : -0.4) : 0;
            Canvas.SetLeft(cars[k], Math.Round(x + shake) * PX); Canvas.SetTop(cars[k], (GROUND - 17 + (k == 2 && burn ? 0.4 : 0)) * PX);
            Canvas.SetLeft(beams[k], (x - 18) * PX - 70); Canvas.SetTop(beams[k], (GROUND - 6) * PX - 16);
            Canvas.SetLeft(tails[k], (x + 46) * PX - 18); Canvas.SetTop(tails[k], (GROUND - 6) * PX - 10);
            beams[k].Opacity = x < 360 ? 1 : 0; tails[k].Opacity = x < 360 ? (speed > 0 && c < Leave[k] ? 1 : 0.5) : 0;
        }
        // the burnout: smoke pours off the middle car's rear wheel and rolls up and back
        for (int i = 0; i < smoke.Length; i++) {
            double age = Wrap(c * 1.5 + i / (double)smoke.Length, 1);
            double born = c - age / 1.5 * 1.0;
            double on = (born > 10.5 && born < 15.5) ? 1 : 0;
            double r = 5 + 30 * age;
            smoke[i].Width = r * 2.2; smoke[i].Height = r * 2;
            Canvas.SetLeft(smoke[i], (Slot[2] + 40 + 30 * age) * PX - r * 1.1 + (i % 3) * 6); Canvas.SetTop(smoke[i], (GROUND - 2 - 16 * age) * PX - r);
            smoke[i].Opacity = on * 0.55 * (1 - age);
        }
        // the crowd: walks in, watches, holds phones up for the burnout, scatters when the lights come
        for (int i = 0; i < 9; i++) {
            double inT = 6.0 + i * 0.35, outT = 18.4 + (i % 4) * 0.2;
            double x;
            if (c < inT) { x = -20; }
            else if (c < inT + 1.6) { x = -20 + (pplX[i] + 20) * Ease((c - inT) / 1.6); }
            else if (c < outT) { x = pplX[i]; }
            else { x = pplX[i] - 260 * Clamp((c - outT) / 2.0); }
            bool walk = (c >= inT && c < inT + 1.6) || c >= outT;
            people[i].Source = pplF[i, walk ? (int)(Wrap(c, 0.4) / 0.2) : 0];
            Canvas.SetLeft(people[i], Math.Round(x) * PX); people[i].Opacity = x > -12 ? 1 : 0;
            double ph = Wrap(c * 1.7 + i * 0.37, 1);
            bool fl = burn && ph < 0.07;
            Canvas.SetLeft(flash[i], (x + 5.5) * PX - 2.5); Canvas.SetTop(flash[i], (GROUND - 16) * PX - 2.5); flash[i].Opacity = fl ? 1 : 0;
        }
        // red and blue
        double cop = Clamp((c - 18.0) / 0.3) * (1 - Clamp((c - 22.4) / 0.8));
        bool redOn = Wrap(c, 0.5) < 0.25;
        redWash.Opacity = cop * (redOn ? 1 : 0.15); blueWash.Opacity = cop * (redOn ? 0.15 : 1);
    }
}
'@
}

$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="VML meet" Width="896" Height="919" MinWidth="460" MinHeight="470" WindowStartupLocation="CenterScreen"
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
        <Canvas.Background><SolidColorBrush Color="#07051A"/></Canvas.Background>
      </Canvas>
      <Canvas x:Name="Logo" Grid.Row="0"/>
      <TextBlock x:Name="Presents" Grid.Row="0" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,6,0,0" FontSize="13" FontStyle="Italic" FontWeight="SemiBold" Foreground="#FF9BEA" Text="madvillainwill presents"/>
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
$icon = Join-Path $Root 'tools\launcher\vibecheck_meet.ico'   # its own icon (tools\make_loader_icons.py)
if (-not (Test-Path -LiteralPath $icon)) { $icon = Join-Path $Root 'tools\launcher\vibecheck.ico' }
if (Test-Path -LiteralPath $icon) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$icon) } catch { } }

$VmlName = 'meet'
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
. (Join-Path $PSScriptRoot 'VML.Panel.ps1')

# ---- the attract screen ----
$fx = New-Object CarMeet $ui.Scene, 880, 300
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
    $fx.Frame($(if ($SceneAt) { [double]$SceneAt } else { 13.0 }), 0)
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
    for ($i = 0; $i -lt [CarMeet]::Loop * $fps; $i++) {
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
$win.Add_ContentRendered({ $fx.Start(); Initialize-Music (Join-Path $PSScriptRoot 'garage_tune.wav') 'garage'; Load-Data })
[void]$win.ShowDialog()
Wait-MusicFade
