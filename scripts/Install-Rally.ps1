<#
.SYNOPSIS
  The vibecheck mod installer as a 90s arcade rally stage at sunset (the Rally look): a chase cam behind our own
  boxy rally hatch hanging its tail out through dirt corners, dust off the rear wheels, chevron boards, hills sliding
  with the bends, rev lights and a speed readout in the corner, and a checkpoint gantry that sweeps overhead with the
  loader's name and version on its banner. Square window, easy to read: sections down the left, a checkbox per mod,
  a dropdown for its version, settings as dropdowns.
  Same jobs and back end as every loader: Mod-Menu.ps1's non-interactive modes, so every install still goes through
  Deploy-Mod.ps1 / Restore-Vanilla.ps1 with backups, records and checks.
  Engine: scripts\VML.Core.ps1, menu: scripts\VML.Panel.ps1, tune: scripts\music_rally.mp3 if you have one, else
  tools\make_retro_tune.py --style rally.
  Keys: Up/Down pick, Space/Enter switch, Left/Right version, Q/E section, A apply, F fix, X remove all,
  P profile, R refresh, T text menu, N normal window, M music, V previews, L log, Esc quit.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-Rally.ps1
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

# The Rally look's scene: a 90s arcade rally stage at sunset, 24 s, repeating exactly. Chase cam behind our own boxy
# rally hatch (white with pink and teal stripes) sliding through dirt corners: the road bends left and right, the
# hills slide the other way, the car hangs its tail out and throws dust, chevron boards point round the corners, and a
# checkpoint gantry sweeps overhead twice a loop with the loader's name and version on its banner. A speedo and rev
# lights sit in the corner like the old cabinets. The stage is a closed loop, so a 24 s GIF repeats seamlessly.
if (-not ('RallyStage' -as [type])) {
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
public class RallyStage {
    public const double Loop = 24;
    const double D = 48;                       // the stage length the car covers in one loop (depth units)
    Canvas scene; double W, H, horizon = 120, baseY; double[] xs = new double[401];
    Rectangle[] ground, road, edgeL, edgeR, rutL, rutR; int rows;
    TranslateTransform farMove = new TranslateTransform(), nearMove = new TranslateTransform();
    Canvas[] posts = new Canvas[24]; double[] postS = new double[24]; int[] postSide = new int[24]; ScaleTransform[] postScale = new ScaleTransform[24];
    Canvas gantry; ScaleTransform gScale = new ScaleTransform(1, 1); TextBlock gText;
    Canvas car; RotateTransform carRot = new RotateTransform(0, 75, 100); Ellipse carShadow;
    Ellipse[] dust = new Ellipse[14];
    Rectangle[] rev = new Rectangle[12]; TextBlock speedo;
    SolidColorBrush edge; TranslateTransform shine; Color[] cycle;
    Stopwatch sw = Stopwatch.StartNew(); double last = -1;

    static Color C(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
    static SolidColorBrush B(string hex) { var b = new SolidColorBrush(C(hex)); b.Freeze(); return b; }
    static double Wrap(double v, double p) { v %= p; if (v < 0) v += p; return v; }
    static double Clamp(double v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }
    static Color Lerp(Color a, Color b, double f) { f = Clamp(f); return Color.FromRgb((byte)(a.R + (b.R - a.R) * f), (byte)(a.G + (b.G - a.G) * f), (byte)(a.B + (b.B - a.B) * f)); }
    static Rectangle R(Canvas into, double x, double y, double w, double h, Brush b) { var r = new Rectangle(); r.Width = w; r.Height = h; r.Fill = b; Canvas.SetLeft(r, x); Canvas.SetTop(r, y); into.Children.Add(r); return r; }
    static Ellipse E(Canvas into, double cx, double cy, double rx, double ry, Brush b) { var e = new Ellipse(); e.Width = rx * 2; e.Height = ry * 2; e.Fill = b; Canvas.SetLeft(e, cx - rx); Canvas.SetTop(e, cy - ry); into.Children.Add(e); return e; }
    static Polygon P(Canvas into, Brush b, params double[] xy) { var p = new Polygon(); p.Fill = b; var pc = new PointCollection(); for (int i = 0; i + 1 < xy.Length; i += 2) pc.Add(new Point(xy[i], xy[i + 1])); p.Points = pc; into.Children.Add(p); return p; }
    static LinearGradientBrush G(string a, string b, double ang) { var g = new LinearGradientBrush(C(a), C(b), ang); g.Freeze(); return g; }

    // how hard the road bends at a point on the stage: two sine waves that fit the loop exactly (so it never jumps)
    static double Curve(double s) { return 0.9 * Math.Sin(2 * Math.PI * s / (D / 2)) + 0.45 * Math.Sin(2 * Math.PI * s / (D / 3) + 1.1); }
    // the bend's running total (its integral), for the hills sliding the other way; also periodic
    static double Heading(double s) { return -0.9 * (D / 2) / (2 * Math.PI) * Math.Cos(2 * Math.PI * s / (D / 2)) - 0.45 * (D / 3) / (2 * Math.PI) * Math.Cos(2 * Math.PI * s / (D / 3) + 1.1); }

    public RallyStage(Canvas scene, double w, double h) {
        this.scene = scene; W = w; H = h; baseY = h - 8;
        cycle = new Color[] { C("#FF2BD6"), C("#FFB347"), C("#FFF07A"), C("#00D1C1"), C("#A66BFF") };
        // a sunset sky, a big sun, two layers of hills that slide as the road bends
        string[] sky = { "#1B0B3A", "#2E0F4A", "#4A1454", "#6E1C58", "#9A2C52", "#C8484A", "#E8703E", "#F7A04A" };
        for (int i = 0; i < sky.Length; i++) R(scene, 0, Math.Round(horizon * i / sky.Length), W, Math.Ceiling(horizon / sky.Length) + 1, B(sky[i]));
        var sun = new Ellipse(); sun.Width = sun.Height = 120; sun.Fill = G("#FFF2A8", "#FF7A3C", 90); Canvas.SetLeft(sun, 380); Canvas.SetTop(sun, horizon - 70); scene.Children.Add(sun);
        for (int k = 0; k < 4; k++) R(scene, 380, horizon - 30 + k * 7, 120, 2 + k, B(sky[5 + Math.Min(2, k / 2)]));
        var far = new Canvas(); far.RenderTransform = farMove; scene.Children.Add(far);
        var near = new Canvas(); near.RenderTransform = nearMove; scene.Children.Add(near);
        var rnd = new Random(1995);
        for (int copy = -1; copy <= 1; copy++) {
            double o = copy * W;
            for (double x = -40; x < W + 40; x += 70 + rnd.NextDouble() * 60) { double hh = 26 + rnd.NextDouble() * 34; P(far, B("#5A2A5E"), o + x - 80, horizon, o + x, horizon - hh, o + x + 90, horizon); }
            for (double x = -40; x < W + 40; x += 110 + rnd.NextDouble() * 80) { double hh = 16 + rnd.NextDouble() * 22; P(near, B("#2E1838"), o + x - 110, horizon, o + x - 20, horizon - hh, o + x + 30, horizon - hh * 0.8, o + x + 120, horizon); }
        }
        // the stage: dirt road strips from the horizon down, grass either side
        rows = (int)((H - horizon) / 2);
        ground = new Rectangle[rows]; road = new Rectangle[rows]; rutL = new Rectangle[rows]; rutR = new Rectangle[rows]; edgeL = new Rectangle[rows]; edgeR = new Rectangle[rows];
        for (int i = 0; i < rows; i++) {
            double y = horizon + i * 2;
            ground[i] = R(scene, 0, y, W, 2.2, null); road[i] = R(scene, 0, y, 0, 2.2, null);
            edgeL[i] = R(scene, 0, y, 0, 2.2, B("#5E4630")); edgeR[i] = R(scene, 0, y, 0, 2.2, B("#5E4630"));
            rutL[i] = R(scene, 0, y, 0, 2.2, B("#33000000")); rutR[i] = R(scene, 0, y, 0, 2.2, B("#33000000"));
        }
        // roadside: chevron boards and marker posts at fixed spots on the stage
        for (int i = 0; i < posts.Length; i++) {
            postS[i] = i * D / posts.Length; postSide[i] = (i % 2 == 0) ? -1 : 1;
            var c = new Canvas(); postScale[i] = new ScaleTransform(1, 1); c.RenderTransform = postScale[i];
            if (i % 4 == 1) {   // a chevron board
                R(c, -3, -60, 6, 60, B("#1A1A20"));
                var board = R(c, -40, -96, 80, 36, B("#FFD23F")); board.Stroke = B("#1A1A20"); board.StrokeThickness = 2;
                for (int k = 0; k < 3; k++) P(c, B("#1A1A20"), -26 + k * 22, -92, -14 + k * 22, -78, -26 + k * 22, -64, -18 + k * 22, -64, -6 + k * 22, -78, -18 + k * 22, -92);
            } else {            // a red and white marker post, or a pine
                if (i % 4 == 3) { P(c, B("#1E3A24"), -26, 0, 0, -90, 26, 0); P(c, B("#2C5232"), -18, -30, 0, -110, 18, -30); R(c, -3, 0, 6, 8, B("#3A2414")); }
                else { R(c, -4, -50, 8, 50, B("#F4F1FF")); R(c, -4, -50, 8, 10, B("#E8303C")); R(c, -4, -30, 8, 6, B("#E8303C")); }
            }
            scene.Children.Add(c); posts[i] = c;
        }
        // the checkpoint gantry: two pillars and a banner across the road (built at depth 1, scaled as it comes)
        gantry = new Canvas(); gantry.RenderTransform = gScale;
        R(gantry, -330, -270, 18, 270, B("#1A1A24")); R(gantry, 312, -270, 18, 270, B("#1A1A24"));
        var ban = R(gantry, -340, -282, 680, 46, B("#12061F")); ban.Stroke = B("#FFD23F"); ban.StrokeThickness = 3;
        R(gantry, -340, -240, 680, 10, B("#F4F1FF")); for (int k = 0; k < 68; k++) R(gantry, -340 + k * 10, -240 + (k % 2) * 5, 5, 5, B("#12061F"));
        gText = new TextBlock(); gText.FontFamily = new FontFamily("Bahnschrift SemiBold, Segoe UI"); gText.FontWeight = FontWeights.Bold; gText.FontSize = 24; gText.Foreground = B("#FFF07A");
        Canvas.SetTop(gText, -276); gantry.Children.Add(gText);
        scene.Children.Add(gantry);
        // the dust, then the car over it
        for (int i = 0; i < dust.Length; i++) dust[i] = E(scene, 0, 0, 10, 8, B("#C8A878"));
        carShadow = E(scene, 0, 0, 80, 10, B("#661A0E06"));
        car = BuildCar(); car.RenderTransform = carRot; scene.Children.Add(car);
        // the arcade HUD: rev lights and a speed readout, bottom right
        var hud = new Canvas(); Canvas.SetLeft(hud, W - 190); Canvas.SetTop(hud, H - 44); Panel.SetZIndex(hud, 3000); scene.Children.Add(hud);
        for (int i = 0; i < rev.Length; i++) { rev[i] = R(hud, i * 13, 0, 10, 10, B(i < 7 ? "#00D1C1" : i < 10 ? "#FFD23F" : "#FF2E4A")); }
        speedo = new TextBlock(); speedo.FontFamily = new FontFamily("Consolas"); speedo.FontWeight = FontWeights.Bold; speedo.FontSize = 20; speedo.Foreground = B("#FFFFFF");
        speedo.Effect = new DropShadowEffect { Color = C("#000000"), BlurRadius = 3, ShadowDepth = 1.5, Opacity = 0.9 };
        Canvas.SetLeft(speedo, 0); Canvas.SetTop(speedo, 12); hud.Children.Add(speedo);
        SetBanner("ViBECHECK MOD LOADER (VML)");
    }
    // our rally hatch from behind, 150 x 110: white with pink and teal stripes, roof vent, mud flaps, a wing on the roof
    Canvas BuildCar() {
        var c = new Canvas(); c.Width = 150; c.Height = 110;
        R(c, 4, 78, 30, 30, B("#0B0B10")); R(c, 116, 78, 30, 30, B("#0B0B10"));          // tyres
        var body = new Polygon(); body.Fill = G("#FFFFFF", "#C9CCD8", 90); body.Stroke = B("#1A1A24"); body.StrokeThickness = 2;
        body.Points = new PointCollection { new Point(10, 96), new Point(8, 62), new Point(24, 46), new Point(30, 20), new Point(120, 20), new Point(126, 46), new Point(142, 62), new Point(140, 96) };
        c.Children.Add(body);
        P(c, B("#1A1F33"), 36, 26, 114, 26, 120, 46, 30, 46);                             // rear window
        R(c, 42, 30, 26, 2, B("#55FFFFFF"));
        var vt = new TextBlock(); vt.Text = "ViBECHECK"; vt.FontFamily = new FontFamily("Arial Black"); vt.FontSize = 9; vt.Foreground = B("#FF5FD2"); Canvas.SetLeft(vt, 49); Canvas.SetTop(vt, 35); c.Children.Add(vt);
        P(c, B("#FF2BD6"), 8, 70, 142, 64, 142, 70, 8, 76);                               // the stripes
        P(c, B("#00D1C1"), 8, 78, 142, 72, 142, 76, 8, 82);
        R(c, 14, 56, 22, 8, B("#FF2E3A")); R(c, 114, 56, 22, 8, B("#FF2E3A"));            // tail lights
        R(c, 56, 84, 38, 10, B("#F4F1FF")); var plate = new TextBlock(); plate.Text = "VBC"; plate.FontFamily = new FontFamily("Consolas"); plate.FontSize = 8; plate.FontWeight = FontWeights.Bold; plate.Foreground = B("#12061F"); Canvas.SetLeft(plate, 67); Canvas.SetTop(plate, 84); c.Children.Add(plate);
        R(c, 26, 14, 98, 6, B("#1A1A24")); R(c, 60, 10, 30, 6, B("#2A2A34"));             // roof wing and vent
        R(c, 12, 96, 20, 12, B("#1A1A20")); R(c, 118, 96, 20, 12, B("#1A1A20"));          // mud flaps
        R(c, 98, 96, 8, 5, B("#3A3A44"));                                                 // exhaust
        return c;
    }
    public void SetBanner(string text) {
        gText.Text = text;
        var ft = new FormattedText(text, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, new Typeface(gText.FontFamily, FontStyles.Normal, FontWeights.Bold, FontStretches.Normal), 24, Brushes.White, 1.0);
        Canvas.SetLeft(gText, -ft.WidthIncludingTrailingWhitespace / 2);
    }
    // the chrome logo (same family as the Retro look's)
    public void BuildLogo(Canvas into, string text, string fontFamily, double size, double x, double y) {
        into.Children.Clear();
        var tf = new Typeface(new FontFamily(fontFamily), FontStyles.Italic, FontWeights.Black, FontStretches.Normal);
        var ft = new FormattedText(text, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, tf, size, Brushes.White, 1.0);
        var geo = ft.BuildGeometry(new Point(0, 0)); double w = ft.WidthIncludingTrailingWhitespace;
        var skew = new SkewTransform(-14, 0);
        var shadow = new Path(); shadow.Data = geo; shadow.Fill = B("#1A0533"); shadow.RenderTransform = skew; Canvas.SetLeft(shadow, x - w / 2 + 5); Canvas.SetTop(shadow, y + 5);
        var chrome = new LinearGradientBrush(); chrome.StartPoint = new Point(0, 0); chrome.EndPoint = new Point(0, 1);
        chrome.GradientStops.Add(new GradientStop(C("#FFFFFF"), 0)); chrome.GradientStops.Add(new GradientStop(C("#FFE9B8"), 0.38));
        chrome.GradientStops.Add(new GradientStop(C("#8A2C1C"), 0.5)); chrome.GradientStops.Add(new GradientStop(C("#FF7A3C"), 0.66)); chrome.GradientStops.Add(new GradientStop(C("#FFD23F"), 1));
        edge = new SolidColorBrush(cycle[0]);
        var body = new Path(); body.Data = geo; body.Fill = chrome; body.Stroke = edge; body.StrokeThickness = 3; body.StrokeLineJoin = PenLineJoin.Round; body.RenderTransform = skew; Canvas.SetLeft(body, x - w / 2); Canvas.SetTop(body, y);
        var sh = new LinearGradientBrush(); sh.StartPoint = new Point(0, 0); sh.EndPoint = new Point(1, 0.3);
        sh.GradientStops.Add(new GradientStop(Color.FromArgb(0, 255, 255, 255), 0.40)); sh.GradientStops.Add(new GradientStop(Color.FromArgb(200, 255, 255, 255), 0.5)); sh.GradientStops.Add(new GradientStop(Color.FromArgb(0, 255, 255, 255), 0.60));
        shine = new TranslateTransform(-1.2, 0); sh.RelativeTransform = shine;
        var gloss = new Path(); gloss.Data = geo; gloss.Fill = sh; gloss.RenderTransform = skew; Canvas.SetLeft(gloss, x - w / 2); Canvas.SetTop(gloss, y);
        into.Children.Add(shadow); into.Children.Add(body); into.Children.Add(gloss);
    }

    public void Start() { CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) { double t = sw.Elapsed.TotalSeconds; double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t; Frame(t, dt); }
    double Y(double z) { return horizon + (baseY - horizon) / z; }
    double ScreenX(double z) { double f = Math.Min(z, 99.9) / 0.25; int k = (int)f; double xw = xs[k] + (xs[k + 1] - xs[k]) * (f - k); return W / 2 + 300 * xw / z; }

    public void Frame(double t, double dt) {
        double c = Wrap(t, Loop), pos = D * c / Loop;
        // the road: integrate the bends ahead (world units, 0.25 a step) and project; 300 px per unit at depth 1
        double slope = 0; xs[0] = 0;
        for (int k = 1; k < xs.Length; k++) { slope += 0.13 * Curve(pos + k * 0.25) * 0.25; xs[k] = xs[k - 1] + slope * 0.25; }
        double[] cx = new double[rows];
        for (int i = 0; i < rows; i++) cx[i] = ScreenX((baseY - horizon) / ((i + 1) * 2.0));
        double shift = 0;
        Color gA = C("#3E6B2E"), gB = C("#365F28"), rA = C("#8A6A4A"), rB = C("#7E6044"), haze = C("#8A4A5A");
        for (int i = 0; i < rows; i++) {
            double dy = (i + 1) * 2, z = (baseY - horizon) / dy;
            bool odd = Math.Floor((z + pos) / 0.6) % 2 == 0;
            double fog = Math.Min(1, 0.05 * z), hw = 300 / z, mid = cx[i] - shift;
            ground[i].Fill = new SolidColorBrush(Lerp(odd ? gA : gB, haze, fog));
            road[i].Fill = new SolidColorBrush(Lerp(odd ? rA : rB, haze, fog)); road[i].Width = hw * 2; Canvas.SetLeft(road[i], mid - hw);
            double ew = Math.Max(0.8, 8 / z);
            edgeL[i].Width = ew; Canvas.SetLeft(edgeL[i], mid - hw); edgeR[i].Width = ew; Canvas.SetLeft(edgeR[i], mid + hw - ew);
            double rw = hw * 0.14; rutL[i].Width = rutR[i].Width = rw; Canvas.SetLeft(rutL[i], mid - hw * 0.52 - rw / 2); Canvas.SetLeft(rutR[i], mid + hw * 0.52 - rw / 2);
        }
        double head = Heading(pos);
        farMove.X = Wrap(head * 40, W) - W; nearMove.X = Wrap(head * 70, W) - W;
        // roadside things, and the gantry twice a loop
        Func<double, double> roadX = z => ScreenX(z);
        for (int i = 0; i < posts.Length; i++) {
            double z = Wrap(postS[i] - pos, D) + 0.3;
            if (z > 30) { posts[i].Visibility = Visibility.Hidden; continue; }
            double s = 1.5 / z; postScale[i].ScaleX = postScale[i].ScaleY = s;
            Canvas.SetLeft(posts[i], roadX(z) + postSide[i] * 250 * s); Canvas.SetTop(posts[i], Y(z));
            posts[i].Opacity = Clamp((30 - z) / 4); posts[i].Visibility = Visibility.Visible; Panel.SetZIndex(posts[i], (int)(1000 - z * 10));
        }
        double gz = Math.Min(Wrap(D * 0.25 - pos, D / 2), D / 2) + 0.25;
        if (gz > 24) gantry.Visibility = Visibility.Hidden;
        else {
            gScale.ScaleX = gScale.ScaleY = 1 / gz; Canvas.SetLeft(gantry, roadX(gz)); Canvas.SetTop(gantry, Y(gz));
            gantry.Opacity = Clamp((24 - gz) / 4); gantry.Visibility = Visibility.Visible; Panel.SetZIndex(gantry, (int)(1000 - gz * 10));
        }
        // the car: slides with the bend (tail out, nose in), throws dust
        double bend = Curve(pos + 1.2), slide = Math.Sin(2 * Math.PI * c / 6) * 6;
        double carX = W / 2 - 75 - bend * 34 + slide, carY = baseY - 110 + Math.Abs(Math.Sin(2 * Math.PI * c / 0.4)) * 1.2;
        carRot.Angle = -bend * 7; Canvas.SetLeft(car, carX); Canvas.SetTop(car, carY); Panel.SetZIndex(car, 2000);
        Canvas.SetLeft(carShadow, carX - 5); Canvas.SetTop(carShadow, baseY - 12); Panel.SetZIndex(carShadow, 1999);
        for (int i = 0; i < dust.Length; i++) {
            double age = Wrap(c * 2.5 + i / (double)dust.Length, 1), side = (i % 2 == 0) ? 1 : -1;
            double sz = 8 + 46 * age, ox = (side > 0 ? 130 : 20) + side * (14 + 60 * age) + bend * 30 * age;
            dust[i].Width = sz * 1.3; dust[i].Height = sz; dust[i].Opacity = 0.42 * (1 - age) * Clamp(Math.Abs(bend) + 0.3);
            Canvas.SetLeft(dust[i], carX + ox - sz * 0.65); Canvas.SetTop(dust[i], baseY - 20 - sz * 0.5 + 18 * age); Panel.SetZIndex(dust[i], 2001);
        }
        // the HUD: speed rides the bends, the rev lights with it
        double kmh = 178 + 22 * Math.Cos(2 * Math.PI * pos / (D / 2)) - 10 * Math.Abs(bend);
        speedo.Text = string.Format("{0:0} KM/H   5TH", kmh);
        int lit = (int)Math.Round(Clamp((kmh - 140) / 70) * rev.Length);
        for (int i = 0; i < rev.Length; i++) rev[i].Opacity = i < lit ? 1 : 0.15;
        if (edge != null) {
            double p = Wrap(c * cycle.Length / 6, cycle.Length); int a = (int)p;
            edge.Color = Lerp(cycle[a], cycle[(a + 1) % cycle.Length], p - a);
            shine.X = -1.2 + (Wrap(c, 6) / 1.4) * 2.4;
        }
    }
}
'@
}

$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="VML rally" Width="896" Height="919" MinWidth="460" MinHeight="470" WindowStartupLocation="CenterScreen"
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
        <Canvas.Background><SolidColorBrush Color="#12061F"/></Canvas.Background>
      </Canvas>
      <Canvas x:Name="Logo" Grid.Row="0"/>
      <TextBlock x:Name="Presents" Grid.Row="0" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,6,0,0" FontSize="13" FontStyle="Italic" FontWeight="SemiBold" Foreground="#FFD23F" Text="madvillainwill presents"/>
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
$icon = Join-Path $Root 'tools\launcher\vibecheck_rally.ico'   # its own icon (tools\make_loader_icons.py)
if (-not (Test-Path -LiteralPath $icon)) { $icon = Join-Path $Root 'tools\launcher\vibecheck.ico' }
if (Test-Path -LiteralPath $icon) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$icon) } catch { } }

$VmlName = 'rally'
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
. (Join-Path $PSScriptRoot 'VML.Panel.ps1')

# ---- the attract screen ----
$fx = New-Object RallyStage $ui.Scene, 880, 300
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
    for ($i = 0; $i -lt [RallyStage]::Loop * $fps; $i++) {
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
$win.Add_ContentRendered({ $fx.Start(); Initialize-Music (Join-Path $PSScriptRoot 'rally_tune.wav') 'rally'; Load-Data })
[void]$win.ShowDialog()
Wait-MusicFade
