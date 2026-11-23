<#
.SYNOPSIS
  The vibecheck mod installer as a little tropical island seen from above (the Island look): a tiny pink car laps
  the island road picking up the ViBECHECK letters, each one spinning up into the logo, then the loader's name and
  version slide in on a banner. Square window, easy to read: section tabs, a checkbox per mod, a dropdown for its
  version, settings as dropdowns.
  Same jobs and back end as every loader: Mod-Menu.ps1's non-interactive modes, so every install still goes through
  Deploy-Mod.ps1 / Restore-Vanilla.ps1 with backups, records and checks.
  Engine: scripts\VML.Core.ps1, menu: scripts\VML.Panel.ps1, tune: scripts\music_island.mp3 if you have one, else
  tools\make_retro_tune.py --style island.
  Keys: Up/Down pick, Space/Enter switch, Left/Right version, Q/E section, A apply, F fix, X remove all,
  P profile, R refresh, T text menu, N normal window, M music, V previews, L log, Esc quit.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-Island.ps1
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
    [string]$Scene,            # night (default) / day; default is the last one picked
    [string]$GifOut            # render the 24 s loop as a seamlessly looping GIF and exit (no window, no music)
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Xaml

$Root = Split-Path $PSScriptRoot -Parent
$Menu = Join-Path $PSScriptRoot 'Mod-Menu.ps1'
$Pass = ''
if ($ConfigPath) { $Pass += " -ConfigPath `"$ConfigPath`"" }
if ($ModsPath) { $Pass += " -ModsPath `"$ModsPath`"" }

# The Island look's scene, seen from straight above, 24 s, repeating exactly: a little tropical island in a bright
# sea with a road looping round it. A tiny pink car does two laps; on the first it picks up the ViBECHECK letters
# lying on the road, each one spinning up into the logo. With the word complete, confetti, and the loader's name and
# version slide in on a banner; on the second lap the road's empty, then the letters drop back onto their spots.
# Boats circle, waves drift, palms sway a touch. Everything is a function of the time in the loop.
if (-not ('IslandRun' -as [type])) {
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
public class IslandRun {
    // night (the default): the same island after dark, every colour swapped through this table, plus a neon kerb,
    // street lamps along the road, the moon on the water and the car's headlights
    public static bool Night = true;
    static readonly Dictionary<string, string> NightMap = new Dictionary<string, string> {
        { "#1C9FD0", "#050B1E" }, { "#2EC4D6", "#0A1832" }, { "#88FFFFFF", "#5500D1C1" }, { "#99FFFFFF", "#5500D1C1" },
        { "#7FE3E6", "#0C2A3C" }, { "#F4D79E", "#2A2036" }, { "#5AD06E", "#0E2418" }, { "#4CC765", "#12301E" },
        { "#3FC7DD", "#062A3A" }, { "#3FBF6A", "#1A5A3A" }, { "#2F9E57", "#12402A" }, { "#8A5A2B", "#3A2418" },
        { "#B07A40", "#5A3A24" }, { "#3326A06E", "#44000000" }, { "#F4F0FA", "#FF2BD6" }, { "#5A5470", "#141020" },
        { "#DDFFFFFF", "#DD00D1C1" }
    };
    public const double Loop = 24;
    const double CX = 440, CY = 194, LY = 50, LS = 58, PS = 0.5, LAP = 12;
    const int M = 720;
    const string Txt = "ViBECHECK";
    Canvas scene; double W, H;
    double[] px = new double[M + 1], py = new double[M + 1], cum = new double[M + 1]; double L;
    double[] spot = new double[9], slotX = new double[9], slotY = new double[9];
    Canvas[] letters = new Canvas[9]; ScaleTransform[] lScale = new ScaleTransform[9]; RotateTransform[] lRot = new RotateTransform[9]; TranslateTransform[] lMove = new TranslateTransform[9];
    Ellipse[] lShadow = new Ellipse[9];
    Polygon[] sparks = new Polygon[9]; ScaleTransform[] sparkScale = new ScaleTransform[9];
    Rectangle[] confetti = new Rectangle[18]; RotateTransform[] confRot = new RotateTransform[18];
    Rectangle[] waves = new Rectangle[34]; double[] waveX = new double[34], waveY = new double[34];
    Canvas car; RotateTransform carRot = new RotateTransform(); Ellipse[] trail = new Ellipse[10];
    Canvas[] boats = new Canvas[2]; RotateTransform[] boatRot = new RotateTransform[2];
    List<RotateTransform> palmSway = new List<RotateTransform>();
    Canvas banner; Rectangle bannerBox; TextBlock bannerText; double bannerW = 360;
    Stopwatch sw = Stopwatch.StartNew(); double last = -1;

    static Color C(string hex) { string m; if (Night && NightMap.TryGetValue(hex.ToUpperInvariant(), out m)) hex = m; return (Color)ColorConverter.ConvertFromString(hex); }
    static RadialGradientBrush Glow(string hex, byte a) { var c = (Color)ColorConverter.ConvertFromString(hex); var g = new RadialGradientBrush(); g.GradientStops.Add(new GradientStop(Color.FromArgb(a, c.R, c.G, c.B), 0)); g.GradientStops.Add(new GradientStop(Color.FromArgb(0, c.R, c.G, c.B), 1)); g.Freeze(); return g; }
    static SolidColorBrush B(string hex) { var b = new SolidColorBrush(C(hex)); b.Freeze(); return b; }
    static double Wrap(double v, double p) { v %= p; if (v < 0) v += p; return v; }
    static double Clamp(double v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }
    static double Ease(double f) { f = Clamp(f); return f * f * (3 - 2 * f); }
    static double Pop(double c, double t0, double len) { double d = c - t0; return (d < 0 || d > len) ? 0 : Math.Sin(Math.PI * d / len); }
    static double OutBack(double f) { f = Clamp(f); double c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.Pow(f - 1, 3) + c1 * Math.Pow(f - 1, 2); }
    Rectangle Rect(Canvas into, double x, double y, double w, double h, Brush b) { var r = new Rectangle(); r.Width = w; r.Height = h; r.Fill = b; Canvas.SetLeft(r, x); Canvas.SetTop(r, y); into.Children.Add(r); return r; }
    Ellipse Oval(Canvas into, double cx, double cy, double rx, double ry, Brush b) { var e = new Ellipse(); e.Width = rx * 2; e.Height = ry * 2; e.Fill = b; Canvas.SetLeft(e, cx - rx); Canvas.SetTop(e, cy - ry); into.Children.Add(e); return e; }
    static Polygon Star(double r, double ri, int n, Brush fill) {
        var p = new Polygon(); p.Fill = fill; var pc = new PointCollection();
        for (int i = 0; i < n * 2; i++) { double rr = (i % 2 == 0) ? r : ri, a = Math.PI * i / n - Math.PI / 2; pc.Add(new Point(rr * Math.Cos(a), rr * Math.Sin(a))); }
        p.Points = pc; return p;
    }
    // the road's centre line: a lopsided loop round the middle of the island
    static Point Curve(double th) { return new Point(CX + 300 * Math.Cos(th) + 36 * Math.Sin(2 * th), CY + 58 * Math.Sin(th) + 12 * Math.Cos(3 * th)); }
    Polygon Blob(double sx, double sy, Brush fill) {
        var p = new Polygon(); p.Fill = fill; var pc = new PointCollection();
        for (int i = 0; i < M; i += 4) pc.Add(new Point(CX + (px[i] - CX) * sx, CY + (py[i] - CY) * sy));
        p.Points = pc; scene.Children.Add(p); return p;
    }
    // a point on the road by distance (0..1 of a lap), and which way it heads
    void At(double f, out double x, out double y, out double ang) {
        double s = Wrap(f, 1) * L; int lo = 0, hi = M;
        while (hi - lo > 1) { int mid = (lo + hi) / 2; if (cum[mid] <= s) lo = mid; else hi = mid; }
        double k = (s - cum[lo]) / Math.Max(1e-9, cum[lo + 1] - cum[lo]);
        x = px[lo] + (px[lo + 1] - px[lo]) * k; y = py[lo] + (py[lo + 1] - py[lo]) * k;
        ang = Math.Atan2(py[lo + 1] - py[lo], px[lo + 1] - px[lo]) * 180 / Math.PI;
    }
    void Palm(double x, double y, double size) {
        Oval(scene, x + 6, y + 5, 15 * size, 6 * size, B("#3326A06E"));
        var c = new Canvas(); var sway = new RotateTransform(0); palmSway.Add(sway);
        var tg = new TransformGroup(); tg.Children.Add(sway); tg.Children.Add(new TranslateTransform(x, y)); c.RenderTransform = tg;
        for (int i = 0; i < 7; i++) {
            var leaf = new Ellipse(); leaf.Width = 22 * size; leaf.Height = 7 * size; leaf.Fill = B(i % 2 == 0 ? "#2F9E57" : "#3FBF6A");
            leaf.RenderTransform = new RotateTransform(i * 360.0 / 7, 0, 3.5 * size); Canvas.SetLeft(leaf, 0); Canvas.SetTop(leaf, -3.5 * size); c.Children.Add(leaf);
        }
        Oval(c, 0, 0, 4 * size, 4 * size, B("#8A5A2B")); Oval(c, -1, -1, 1.5 * size, 1.5 * size, B("#B07A40"));
        scene.Children.Add(c);
    }

    public IslandRun(Canvas scene, double w, double h) {
        this.scene = scene; W = w; H = h;
        for (int i = 0; i <= M; i++) { var p = Curve(2 * Math.PI * i / M); px[i] = p.X; py[i] = p.Y; if (i > 0) cum[i] = cum[i - 1] + Math.Sqrt(Math.Pow(px[i] - px[i - 1], 2) + Math.Pow(py[i] - py[i - 1], 2)); }
        L = cum[M];
        // the sea, its drifting wave lines, two boats
        var sea = new LinearGradientBrush(); sea.StartPoint = new Point(0, 0); sea.EndPoint = new Point(0, 1);
        sea.GradientStops.Add(new GradientStop(C("#1C9FD0"), 0)); sea.GradientStops.Add(new GradientStop(C("#2EC4D6"), 1));
        Rect(scene, 0, 0, W, H, sea);
        var rnd = new Random(7);
        if (Night) { Oval(scene, 760, 40, 26, 26, Glow("#FFF2D8", 255)); Oval(scene, 760, 40, 90, 70, Glow("#C9A6FF", 60)); for (int k = 0; k < 6; k++) Rect(scene, 735 + (k % 2) * 8, 78 + k * 14, 50 - k * 6, 2, B("#66FFF2D8")); }
        for (int i = 0; i < waves.Length; i++) { waveX[i] = rnd.NextDouble() * W; waveY[i] = 12 + rnd.NextDouble() * (H - 24); waves[i] = Rect(scene, 0, waveY[i], 10 + rnd.Next(10), 2, B("#88FFFFFF")); }
        for (int b = 0; b < 2; b++) {
            var bc = new Canvas(); boatRot[b] = new RotateTransform();
            var hull = new Ellipse(); hull.Width = 22; hull.Height = 9; hull.Fill = B("#FFFFFF"); hull.Stroke = B("#2A1650"); hull.StrokeThickness = 1.5; Canvas.SetLeft(hull, -11); Canvas.SetTop(hull, -4.5); bc.Children.Add(hull);
            var sail = new Polygon(); sail.Fill = B(b == 0 ? "#FF6CCB" : "#FFD23F"); sail.Points = new PointCollection { new Point(-6, -1), new Point(6, -1), new Point(0, -11) }; bc.Children.Add(sail);
            var wake = new Rectangle(); wake.Width = 16; wake.Height = 2; wake.Fill = B("#99FFFFFF"); Canvas.SetLeft(wake, -28); Canvas.SetTop(wake, -1); bc.Children.Add(wake);
            bc.RenderTransform = boatRot[b]; scene.Children.Add(bc); boats[b] = bc;
        }
        // the island: shallows, beach, grass; a pond in the middle
        Blob(1.30, 1.72, B("#7FE3E6")); Blob(1.21, 1.55, B("#F4D79E")); Blob(1.15, 1.40, B("#5AD06E"));
        Oval(scene, CX, CY, 70, 22, B("#F4D79E")); Oval(scene, CX, CY, 62, 18, B("#3FC7DD")); Oval(scene, CX - 18, CY - 5, 16, 4, B("#88FFFFFF"));
        foreach (var gp in new[] { new[] { 300.0, 196 }, new[] { 590.0, 200 }, new[] { 200.0, 210 }, new[] { 690.0, 186 } }) Oval(scene, gp[0], gp[1], 34, 12, B("#4CC765"));
        // a beach umbrella and a towel on the sand
        Rect(scene, 92, 252, 22, 12, B("#00D1C1")); Rect(scene, 92, 255, 22, 2, B("#FFFFFF"));
        var umb = new Canvas(); for (int i = 0; i < 8; i++) { var seg = new Polygon(); seg.Fill = B(i % 2 == 0 ? "#FF6CCB" : "#FFFFFF"); double a0 = i * Math.PI / 4, a1 = (i + 1) * Math.PI / 4; seg.Points = new PointCollection { new Point(0, 0), new Point(16 * Math.Cos(a0), 16 * Math.Sin(a0)), new Point(16 * Math.Cos(a1), 16 * Math.Sin(a1)) }; umb.Children.Add(seg); }
        Canvas.SetLeft(umb, 130); Canvas.SetTop(umb, 248); scene.Children.Add(umb);
        // the road: a pale kerb under dark asphalt, a dashed white line down the middle
        var pts = new PointCollection(); for (int i = 0; i <= M; i += 3) pts.Add(new Point(px[i], py[i]));
        var kerb = new Polyline(); kerb.Points = pts; kerb.Stroke = B("#F4F0FA"); kerb.StrokeThickness = 32; kerb.StrokeLineJoin = PenLineJoin.Round; scene.Children.Add(kerb);
        var road = new Polyline(); road.Points = pts; road.Stroke = B("#5A5470"); road.StrokeThickness = 26; road.StrokeLineJoin = PenLineJoin.Round; scene.Children.Add(road);
        if (Night) {
            kerb.Effect = new DropShadowEffect { Color = (Color)ColorConverter.ConvertFromString("#FF2BD6"), BlurRadius = 14, ShadowDepth = 0, Opacity = 0.9 };
            for (int i = 0; i < M; i += M / 14) Oval(scene, px[i], py[i], 46, 34, Glow("#FFB45A", 46));   // street lamps
        }
        var line = new Polyline(); line.Points = pts; line.Stroke = B("#DDFFFFFF"); line.StrokeThickness = 2; line.StrokeDashArray = new DoubleCollection { 4, 5 }; scene.Children.Add(line);
        foreach (var p in new[] { new[] { 250.0, 196, 1.0 }, new[] { 620.0, 192, 1.1 }, new[] { 360.0, 214, 0.8 }, new[] { 520.0, 176, 0.85 }, new[] { 96.0, 160, 1.1 }, new[] { 822.0, 196, 1.0 } }) Palm(p[0], p[1], p[2]);
        // the car's sparkle trail and the car itself (pointing along +x, turned with the road)
        for (int i = 0; i < trail.Length; i++) { trail[i] = Oval(scene, 0, 0, 2.5, 2.5, B("#FFFFFF")); }
        car = new Canvas();
        if (Night) { var beam = new Polygon(); beam.Points = new PointCollection { new Point(16, -6), new Point(70, -22), new Point(70, 22), new Point(16, 6) }; var bg = new LinearGradientBrush(Color.FromArgb(110, 255, 240, 200), Color.FromArgb(0, 255, 240, 200), 0); bg.Freeze(); beam.Fill = bg; car.Children.Add(beam); Oval(car, 0, 0, 30, 20, Glow("#FF2BD6", 90)); Oval(car, -18, 0, 10, 9, Glow("#FF2030", 170)); }
        Rect(car, -16, -11, 34, 22, B("#33000000"));   // its shadow, a touch offset
        foreach (var wp in new[] { new[] { -12.0, -11 }, new[] { 6.0, -11 }, new[] { -12.0, 7 }, new[] { 6.0, 7 } }) Rect(car, wp[0], wp[1], 8, 4, B("#1A1026"));
        var body = new Rectangle(); body.Width = 34; body.Height = 18; body.RadiusX = body.RadiusY = 6; body.Fill = B("#FF6CCB"); body.Stroke = B("#2A1650"); body.StrokeThickness = 2; Canvas.SetLeft(body, -17); Canvas.SetTop(body, -9); car.Children.Add(body);
        Rect(car, -6, -7, 12, 14, B("#E0479F")); Rect(car, 6, -7, 5, 14, B("#1A1026")); Rect(car, -11, -6, 4, 12, B("#1A1026"));
        Rect(car, 14, -8, 3, 4, B("#FFF6C8")); Rect(car, 14, 4, 3, 4, B("#FFF6C8")); Rect(car, -17, -8, 2, 4, B("#FF2E2E")); Rect(car, -17, 4, 2, 4, B("#FF2E2E"));
        Rect(car, -4, -1, 8, 2, B("#FFFFFF"));   // a racing stripe on the roof
        car.RenderTransform = carRot; scene.Children.Add(car);
        // the letters: candy letters lying on the road, then in the logo
        var tf = new Typeface(new FontFamily("Arial Black"), FontStyles.Normal, FontWeights.Black, FontStretches.Normal);
        Func<string, FormattedText> F = s => new FormattedText(s, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, tf, LS, Brushes.White, 1.0);
        double total = F(Txt).WidthIncludingTrailingWhitespace + 8 * 3, x0 = W / 2 - total / 2, capMid = 0;
        var geos = new Geometry[9];
        for (int i = 0; i < 9; i++) { geos[i] = F(Txt.Substring(i, 1)).BuildGeometry(new Point(0, 0)); if (i != 1) capMid += (geos[i].Bounds.Top + geos[i].Bounds.Bottom) / 2 / 8; }
        var candy = new LinearGradientBrush(); candy.StartPoint = new Point(0, 0); candy.EndPoint = new Point(0, 1);
        candy.GradientStops.Add(new GradientStop(C("#FFFFFF"), 0)); candy.GradientStops.Add(new GradientStop(C("#7CF4FF"), 0.45)); candy.GradientStops.Add(new GradientStop(C("#FF6CCB"), 1)); candy.Freeze();
        for (int i = 0; i < 9; i++) {
            spot[i] = 0.04 + i * 0.1;
            double prefix = F(Txt.Substring(0, i)).WidthIncludingTrailingWhitespace + i * 3;
            var bb = geos[i].Bounds; double cx = (bb.Left + bb.Right) / 2, cy = (bb.Top + bb.Bottom) / 2;
            slotX[i] = x0 + prefix + cx; slotY[i] = LY + (cy - capMid);
            lShadow[i] = Oval(scene, 0, 0, 12, 4, B("#552A1650"));
            var lc = new Canvas();
            var shadow = new Path(); shadow.Data = geos[i]; shadow.Fill = B("#992A1650"); shadow.RenderTransform = new TranslateTransform(3, 4); lc.Children.Add(shadow);
            var lb = new Path(); lb.Data = geos[i]; lb.Fill = candy; lb.Stroke = B("#2A1650"); lb.StrokeThickness = 4; lb.StrokeLineJoin = PenLineJoin.Round; lc.Children.Add(lb);
            lScale[i] = new ScaleTransform(1, 1); lRot[i] = new RotateTransform(0); lMove[i] = new TranslateTransform();
            var tg = new TransformGroup(); tg.Children.Add(new TranslateTransform(-cx, -cy)); tg.Children.Add(lScale[i]); tg.Children.Add(lRot[i]); tg.Children.Add(lMove[i]);
            lc.RenderTransform = tg; scene.Children.Add(lc); letters[i] = lc;
            sparks[i] = Star(16, 3, 4, B("#FFFFFF")); sparkScale[i] = new ScaleTransform(0, 0); sparks[i].RenderTransform = sparkScale[i]; scene.Children.Add(sparks[i]);
        }
        string[] cc = { "#FF6CCB", "#FFD23F", "#00D1C1", "#A66BFF", "#FFFFFF", "#FF9A2E" };
        for (int i = 0; i < confetti.Length; i++) { var r = new Rectangle(); r.Width = 6; r.Height = 9; r.Fill = B(cc[i % cc.Length]); confRot[i] = new RotateTransform(0, 3, 4.5); r.RenderTransform = confRot[i]; scene.Children.Add(r); confetti[i] = r; }
        banner = new Canvas();
        bannerBox = new Rectangle(); bannerBox.RadiusX = bannerBox.RadiusY = 10; bannerBox.Fill = B("#F02A1650"); bannerBox.Stroke = B("#7CF4FF"); bannerBox.StrokeThickness = 2.5; banner.Children.Add(bannerBox);
        bannerText = new TextBlock(); bannerText.FontFamily = new FontFamily("Bahnschrift SemiBold, Segoe UI"); bannerText.FontWeight = FontWeights.SemiBold; bannerText.FontSize = 16; bannerText.Foreground = B("#FFFFFF");
        Canvas.SetLeft(bannerText, 18); Canvas.SetTop(bannerText, 6); banner.Children.Add(bannerText);
        scene.Children.Add(banner);
        SetBanner("ViBECHECK MOD LOADER (VML)");
    }
    public void SetBanner(string text) {
        bannerText.Text = text;
        var ft = new FormattedText(text, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, new Typeface(bannerText.FontFamily, FontStyles.Normal, FontWeights.SemiBold, FontStretches.Normal), 16, Brushes.White, 1.0);
        bannerW = ft.WidthIncludingTrailingWhitespace + 36; bannerBox.Width = bannerW; bannerBox.Height = 32;
    }

    public void Start() { CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) { double t = sw.Elapsed.TotalSeconds; double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t; Frame(t, dt); }

    public void Frame(double t, double dt) {
        double c = Wrap(t, Loop);
        for (int i = 0; i < waves.Length; i++) Canvas.SetLeft(waves[i], Wrap(waveX[i] + (i % 2 == 0 ? 1 : -1) * c * W / Loop, W + 20) - 20);
        for (int b = 0; b < 2; b++) {
            double a = 2 * Math.PI * c / Loop * (b == 0 ? 1 : -2) + b * 2.2;
            double bx = CX + 405 * Math.Cos(a), by = CY + 122 * Math.Sin(a), dir = b == 0 ? 1 : -1;
            boatRot[b].Angle = Math.Atan2(122 * Math.Cos(a) * dir * (b == 0 ? 1 : 2), -405 * Math.Sin(a) * dir * (b == 0 ? 1 : 2)) * 180 / Math.PI;
            Canvas.SetLeft(boats[b], bx); Canvas.SetTop(boats[b], by);
        }
        foreach (var sway in palmSway) sway.Angle = 4 * Math.Sin(2 * Math.PI * c / 3);
        // the car: two laps a loop
        double cx, cy, ang; At(c / LAP, out cx, out cy, out ang);
        carRot.Angle = ang; Canvas.SetLeft(car, cx); Canvas.SetTop(car, cy);
        for (int i = 0; i < trail.Length; i++) {
            double tx, ty, ta; At(c / LAP - (i + 1) * 0.006, out tx, out ty, out ta);
            Canvas.SetLeft(trail[i], tx - 2.5); Canvas.SetTop(trail[i], ty - 2.5); trail[i].Opacity = 0.55 * (1 - i / (double)trail.Length);
        }
        // the letters: on the road until the car reaches them, up into the logo, back down near the end
        for (int i = 0; i < 9; i++) {
            double sx, sy, sa; At(spot[i], out sx, out sy, out sa);
            double hit = spot[i] * LAP, land = hit + 0.95, fall = 21.3 + i * 0.12, back = fall + 0.6, x, y, s, rot = 0, onRoad = 0;
            if (c < hit || c >= back) { x = sx; y = sy - 6 - 3 * Math.Abs(Math.Sin(2 * Math.PI * (c / 1.5 + i / 9.0))); s = PS; onRoad = 1; }
            else if (c < hit + 0.25) { double f = Ease((c - hit) / 0.25); x = sx; y = sy - 6 - 30 * f; s = PS + 0.1 * f; }
            else if (c < land) {
                double f = Ease((c - hit - 0.25) / 0.7);
                x = sx + (slotX[i] - sx) * f; y = (sy - 36) + (slotY[i] - (sy - 36)) * f - 40 * Math.Sin(Math.PI * f); s = PS + 0.1 + (1 - PS - 0.1) * f; rot = 360 * f;
            } else if (c < fall) {
                x = slotX[i]; y = slotY[i] - 2.5 * (1 + Math.Sin(2 * Math.PI * (c / 2 - i / 9.0))) - 14 * Pop(c, 11.1 + i * 0.06, 0.35); s = 1;
            } else {
                double f = (c - fall) / 0.6;
                x = slotX[i] + (sx - slotX[i]) * Ease(f); y = slotY[i] + (sy - 6 - slotY[i]) * f * f - 24 * Math.Sin(Math.PI * f); s = 1 + (PS - 1) * f; rot = -360 * Ease(f);
                onRoad = f * f;
            }
            lMove[i].X = x; lMove[i].Y = y; lScale[i].ScaleX = lScale[i].ScaleY = s; lRot[i].Angle = rot;
            Canvas.SetLeft(lShadow[i], sx - 12); Canvas.SetTop(lShadow[i], sy - 4); lShadow[i].Opacity = onRoad;
            double sp = Pop(c, land, 0.35);
            sparkScale[i].ScaleX = sparkScale[i].ScaleY = 1.2 * sp; Canvas.SetLeft(sparks[i], slotX[i] + 17); Canvas.SetTop(sparks[i], slotY[i] - 19);
            sparks[i].Visibility = sp > 0 ? Visibility.Visible : Visibility.Hidden;
        }
        for (int i = 0; i < confetti.Length; i++) {
            double a = c - 11.1;
            if (a < 0 || a > 1.4) { confetti[i].Visibility = Visibility.Hidden; continue; }
            double ang2 = 2 * Math.PI * i / confetti.Length + 0.2, v = 150 + (i * 37) % 90;
            Canvas.SetLeft(confetti[i], W / 2 + Math.Cos(ang2) * v * a * 1.6); Canvas.SetTop(confetti[i], LY + Math.Sin(ang2) * v * a * 0.7 + 260 * a * a);
            confRot[i].Angle = 540 * a * (i % 2 == 0 ? 1 : -1); confetti[i].Opacity = Clamp((1.4 - a) / 0.4); confetti[i].Visibility = Visibility.Visible;
        }
        double bxl;
        if (c < 11.6 || c > 21.1) { banner.Visibility = Visibility.Hidden; return; }
        if (c < 12.2) bxl = (W + 10) + ((W - bannerW) / 2 - (W + 10)) * OutBack((c - 11.6) / 0.6);
        else if (c < 20.6) bxl = (W - bannerW) / 2;
        else { double f = (c - 20.6) / 0.5; bxl = (W - bannerW) / 2 + (-bannerW - 10 - (W - bannerW) / 2) * f * f; }
        Canvas.SetLeft(banner, bxl); Canvas.SetTop(banner, 260); banner.Visibility = Visibility.Visible;
    }
}
'@
}

$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="VML island" Width="896" Height="919" MinWidth="460" MinHeight="470" WindowStartupLocation="CenterScreen"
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
        <Canvas.Background><SolidColorBrush Color="#2EC4D6"/></Canvas.Background>
      </Canvas>
      <Canvas x:Name="Logo" Grid.Row="0"/>
      <TextBlock x:Name="Presents" Grid.Row="0" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,6,0,0" FontSize="13" FontStyle="Italic" FontWeight="SemiBold" Foreground="#FFFFFF" Text="madvillainwill presents"/>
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
$icon = Join-Path $Root 'tools\launcher\vibecheck_island.ico'   # its own icon (tools\make_loader_icons.py)
if (-not (Test-Path -LiteralPath $icon)) { $icon = Join-Path $Root 'tools\launcher\vibecheck.ico' }
if (Test-Path -LiteralPath $icon) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$icon) } catch { } }

$VmlName = 'island'
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
. (Join-Path $PSScriptRoot 'VML.Panel.ps1')

# ---- the attract screen ----
$Scenes = 'night', 'day'
$SceneFile = Join-Path $Root 'backups\island_scene.txt'
$script:SceneName = if ($Scene -and $Scenes -contains $Scene) { $Scene } else { try { (Get-Content -LiteralPath $SceneFile -Raw -ErrorAction Stop).Trim() } catch { 'night' } }
if ($Scenes -notcontains $script:SceneName) { $script:SceneName = 'night' }
function New-Scene([string]$Name) {
    if ($script:fx) { $script:fx.Stop() }
    $ui.Scene.Children.Clear()
    [IslandRun]::Night = ($Name -eq 'night')
    $script:fx = New-Object IslandRun $ui.Scene, 880, 300
    if ($S.Data) { $script:fx.SetBanner((Get-LoaderName)) }
}
function Switch-Scene {
    $i = [Array]::IndexOf($Scenes, $script:SceneName)
    $script:SceneName = $Scenes[($i + 1) % $Scenes.Count]
    if (-not $S0Headless) { try { [IO.File]::WriteAllText($SceneFile, $script:SceneName) } catch { } }
    New-Scene $script:SceneName
    $script:fx.Start()
}
New-Scene $script:SceneName
function On-LookData {
    $fx.SetBanner((Get-LoaderName))   # the name and version ride in on the banner
    $ui.Select.Visibility = 'Collapsed'
}
$ui.Scene.Add_MouseLeftButtonUp({ if (-not $S.Confirm -and -not $S.DoneClose) { Switch-Scene } })
$ui.Scene.Cursor = 'Hand'
$win.Add_KeyDown({ param($sender, $e) if ($e.Key -eq 'S' -and -not $S.Confirm -and -not $S.DoneClose -and -not $S.Child) { Switch-Scene } })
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
    $fx.Frame($(if ($SceneAt) { [double]$SceneAt } else { 6.0 }), 0)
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
    for ($i = 0; $i -lt [IslandRun]::Loop * $fps; $i++) {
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
$win.Add_ContentRendered({ $fx.Start(); Initialize-Music (Join-Path $PSScriptRoot 'island_tune.wav') 'island'; Load-Data })
[void]$win.ShowDialog()
Wait-MusicFade
