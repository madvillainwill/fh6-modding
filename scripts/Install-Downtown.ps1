<#
.SYNOPSIS
  The vibecheck mod installer as a city grid at 2am seen from the top of the tallest building (the Downtown look):
  two of our own coupes run the blocks in tandem, sliding every corner with tyre smoke and skid marks, picking up
  the nine letters of ViBECHECK off the road so they light up one by one on a big rooftop neon. Streetlight pools,
  flickering rooftop signs, a helicopter searchlight, and the loader's name and version on a billboard. Square
  window, easy to read: sections down the left, a checkbox per mod, a dropdown for its version, settings as dropdowns.
  Same jobs and back end as every loader: Mod-Menu.ps1's non-interactive modes, so every install still goes through
  Deploy-Mod.ps1 / Restore-Vanilla.ps1 with backups, records and checks.
  Engine: scripts\VML.Core.ps1, menu: scripts\VML.Panel.ps1, tune: scripts\music_downtown.mp3 if you have one, else
  tools\make_retro_tune.py --style garage.
  Keys: Up/Down pick, Space/Enter switch, Left/Right version, Q/E section, A apply, F fix, X remove all,
  P profile, R refresh, T text menu, N normal window, M music, V previews, L log, Esc quit.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-Downtown.ps1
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

# The Downtown look's scene: a city grid at 2am seen from the roof of the tallest building, 24 s, repeating exactly.
# Two of our own coupes run the blocks in tandem (hot pink leads, gunmetal chases a car length behind), sliding every
# corner with tyre smoke and fading skid marks. The nine letters of ViBECHECK glow on the road along the first lap;
# the leader picks them up one by one and they light up on the big rooftop neon, the second lap is a victory lap, and
# the letters drift back in before the loop starts over. Streetlight pools, rooftop signs that flicker, a helicopter
# searchlight sweeping the streets, and the loader's name and version on a billboard.
if (-not ('DowntownRun' -as [type])) {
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
public class DowntownRun {
    public const double Loop = 24;
    const double Laps = 2, Gap = 74, Corner = 30;
    static readonly double[] RX = { 60, 300, 560, 800 }, RY = { 40, 150, 260 };   // road centre lines
    const double RW = 34;                                                          // road width
    Canvas scene; double W, H;
    List<double> px = new List<double>(), py = new List<double>(), pa = new List<double>(); double L;
    double[] cornerS, cornerTurn;
    Canvas[] cars = new Canvas[2]; RotateTransform[] carRot = new RotateTransform[2];
    Path[,] skid = new Path[2, 6]; Ellipse[,] smoke = new Ellipse[2, 16];
    Canvas[] letters = new Canvas[9]; ScaleTransform[] letterScale = new ScaleTransform[9]; Ellipse[] burst = new Ellipse[9];
    TextBlock[] signLit = new TextBlock[9]; double[] letterS = new double[9];
    TextBlock bill; Ellipse search; List<FrameworkElement> flick = new List<FrameworkElement>(); List<double> flickSeed = new List<double>();
    Stopwatch sw = Stopwatch.StartNew(); double last = -1;
    const string Word = "ViBECHECK";

    static Color C(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
    static SolidColorBrush B(string hex) { var b = new SolidColorBrush(C(hex)); b.Freeze(); return b; }
    static double Wrap(double v, double p) { v %= p; if (v < 0) v += p; return v; }
    static double Clamp(double v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }
    static Rectangle R(Canvas into, double x, double y, double w, double h, Brush b) { var r = new Rectangle(); r.Width = Math.Max(0, w); r.Height = Math.Max(0, h); r.Fill = b; Canvas.SetLeft(r, x); Canvas.SetTop(r, y); into.Children.Add(r); return r; }
    static Ellipse E(Canvas into, double cx, double cy, double rx, double ry, Brush b) { var e = new Ellipse(); e.Width = rx * 2; e.Height = ry * 2; e.Fill = b; Canvas.SetLeft(e, cx - rx); Canvas.SetTop(e, cy - ry); into.Children.Add(e); return e; }
    static RadialGradientBrush Glow(Color c, double a) { var g = new RadialGradientBrush(); g.GradientStops.Add(new GradientStop(Color.FromArgb((byte)(255 * a), c.R, c.G, c.B), 0)); g.GradientStops.Add(new GradientStop(Color.FromArgb(0, c.R, c.G, c.B), 1)); g.Freeze(); return g; }
    static TextBlock Txt(Canvas into, string s, double size, string col, double x, double y, string font) {
        var t = new TextBlock(); t.Text = s; t.FontSize = size; t.FontFamily = new FontFamily(font); t.FontWeight = FontWeights.Bold; t.Foreground = B(col);
        Canvas.SetLeft(t, x); Canvas.SetTop(t, y); into.Children.Add(t); return t;
    }

    public DowntownRun(Canvas scene, double w, double h) {
        this.scene = scene; W = w; H = h;
        BuildPath();
        R(scene, 0, 0, W, H, B("#0D0C14"));                                      // asphalt everywhere, blocks on top
        var rnd = new Random(2026);
        double[] bx = { -10, RX[0] + RW / 2, RX[1] + RW / 2, RX[2] + RW / 2, RX[3] + RW / 2 }, bx2 = { RX[0] - RW / 2, RX[1] - RW / 2, RX[2] - RW / 2, RX[3] - RW / 2, W + 10 };
        double[] by = { -10, RY[0] + RW / 2, RY[1] + RW / 2, RY[2] + RW / 2 }, by2 = { RY[0] - RW / 2, RY[1] - RW / 2, RY[2] - RW / 2, H + 10 };
        for (int i = 0; i < bx.Length; i++) for (int j = 0; j < by.Length; j++) Block(bx[i], by[j], bx2[i], by2[j], i, j, rnd);
        // road paint: dashed centre lines, crossings at the junctions
        foreach (double y in RY) for (double x = 0; x < W; x += 22) if (!NearJunction(x + 5, y, true)) R(scene, x, y - 0.75, 10, 1.5, B("#4A4560"));
        foreach (double x in RX) for (double y = 0; y < H; y += 22) if (!NearJunction(x, y + 5, false)) R(scene, x - 0.75, y, 1.5, 10, B("#4A4560"));
        foreach (double x in RX) foreach (double y in RY) {
            for (int k = 0; k < 5; k++) { R(scene, x - RW / 2 + 3 + k * 6.4, y - RW / 2 - 6, 3.4, 5, B("#2E2A3A")); R(scene, x - RW / 2 + 3 + k * 6.4, y + RW / 2 + 1, 3.4, 5, B("#2E2A3A")); }
            E(scene, x, y, 70, 60, Glow(C("#FFB45A"), 0.16));                    // a sodium pool at every junction
        }
        // the skid marks and smoke sit on the road, under the cars
        for (int c = 0; c < 2; c++) for (int k = 0; k < 6; k++) { var p = new Path(); p.Stroke = B("#000000"); p.StrokeThickness = 2.2; p.Opacity = 0.55 * (1 - k / 6.0); scene.Children.Add(p); skid[c, k] = p; }
        // the letters waiting on the road
        for (int k = 0; k < 9; k++) {
            letterS[k] = L * (0.07 + k * 0.095);
            var g = new Canvas(); letterScale[k] = new ScaleTransform(1, 1); g.RenderTransform = letterScale[k];
            E(g, 0, 0, 18, 18, Glow(C("#FF2BD6"), 0.55));
            var ring = new Ellipse(); ring.Width = ring.Height = 20; ring.Stroke = B("#FF9BEA"); ring.StrokeThickness = 1.5; Canvas.SetLeft(ring, -10); Canvas.SetTop(ring, -10); g.Children.Add(ring);
            var t = Txt(g, Word.Substring(k, 1), 14, "#FFFFFF", 0, 0, "Arial Black"); t.Measure(new Size(99, 99)); Canvas.SetLeft(t, -t.DesiredSize.Width / 2); Canvas.SetTop(t, -t.DesiredSize.Height / 2 - 0.5);
            int i = Index(letterS[k]); Canvas.SetLeft(g, px[i]); Canvas.SetTop(g, py[i]); scene.Children.Add(g); letters[k] = g;
            var b = new Ellipse(); b.Stroke = B("#FF9BEA"); b.StrokeThickness = 2; scene.Children.Add(b); burst[k] = b;
        }
        for (int c = 0; c < 2; c++) for (int k = 0; k < 16; k++) smoke[c, k] = E(scene, 0, 0, 5, 5, B("#B8B4C8"));
        cars[1] = Car("#4A4E57", "#00D1C1"); cars[0] = Car("#FF2BD6", "#FFFFFF");   // chaser first, so the leader draws on top
        for (int c = 0; c < 2; c++) { carRot[c] = new RotateTransform(); var tg = new TransformGroup(); tg.Children.Add(new ScaleTransform(1.35, 1.35)); tg.Children.Add(carRot[c]); cars[c].RenderTransform = tg; }
        scene.Children.Remove(cars[0]); scene.Children.Add(cars[0]);
        search = E(scene, 0, 0, 70, 52, Glow(C("#DDE8FF"), 0.20));               // the helicopter's searchlight
        SetBanner("ViBECHECK MOD LOADER (VML)");
    }

    bool NearJunction(double x, double y, bool horiz) {
        foreach (double jx in RX) foreach (double jy in RY) if (Math.Abs(x - jx) < RW / 2 + 8 && Math.Abs(y - jy) < RW / 2 + 8) return true;
        return false;
    }

    // a city block: sidewalk, two to four rooftops, AC units, water tanks, skylights; two blocks carry the big signs
    void Block(double x0, double y0, double x1, double y1, int i, int j, Random rnd) {
        if (x1 - x0 < 6 || y1 - y0 < 6) return;
        R(scene, x0, y0, x1 - x0, y1 - y0, B("#2A2634"));
        double sx0 = x0 + 4, sy0 = y0 + 4, sx1 = x1 - 4, sy1 = y1 - 4;
        string[] roofs = { "#17141F", "#1C1826", "#141220", "#201B2B", "#181622" };
        int n = 2 + rnd.Next(3); double cut = sx0;
        for (int k = 0; k < n; k++) {
            double nx = k == n - 1 ? sx1 : cut + (sx1 - sx0) / n * (0.7 + rnd.NextDouble() * 0.6);
            nx = Math.Min(nx, sx1);
            var r = R(scene, cut, sy0, nx - cut - 1.5, sy1 - sy0, B(roofs[rnd.Next(roofs.Length)])); r.Stroke = B("#2E2940"); r.StrokeThickness = 1;
            for (int a = 0; a < 2 + rnd.Next(3); a++) {
                double ax = cut + 5 + rnd.NextDouble() * Math.Max(1, nx - cut - 20), ay = sy0 + 5 + rnd.NextDouble() * Math.Max(1, sy1 - sy0 - 18);
                if (rnd.Next(4) == 0) { var tk = E(scene, ax + 5, ay + 5, 5, 5, B("#26222F")); tk.Stroke = B("#3A3448"); tk.StrokeThickness = 1; }
                else { var ac = R(scene, ax, ay, 9, 7, B("#2C2838")); ac.Stroke = B("#3E3850"); ac.StrokeThickness = 0.8; }
            }
            if (rnd.Next(3) == 0) { var sl = R(scene, cut + 4, sy1 - 9, Math.Max(6, (nx - cut) * 0.3), 4, B("#3A3557")); flick.Add(sl); flickSeed.Add(rnd.NextDouble() * 6); }
            cut = nx;
        }
        string[] signs = { "MOTEL", "24H", "CLUB", "TACOS", "VBC", "OPEN" };
        string[] cols = { "#FF2BD6", "#00D1C1", "#A66BFF", "#FFB347", "#FF2BD6", "#00D1C1" };
        bool big = (i == 1 && j == 2), board = (i == 3 && j == 1);
        if (big) {        // the big rooftop neon: ViBECHECK, lit one letter at a time
            var panel = R(scene, sx0 + 4, sy0 + 10, sx1 - sx0 - 8, sy1 - sy0 - 20, B("#0A0910")); panel.Stroke = B("#3A2F55"); panel.StrokeThickness = 1.5; panel.RadiusX = panel.RadiusY = 3;
            double cw = (sx1 - sx0 - 24) / 9;
            for (int k = 0; k < 9; k++) {
                var dim = Txt(scene, Word.Substring(k, 1), 26, "#2B2140", 0, 0, "Arial Black"); dim.Measure(new Size(99, 99));
                double lx = sx0 + 12 + cw * k + (cw - dim.DesiredSize.Width) / 2, ly = (sy0 + sy1) / 2 - dim.DesiredSize.Height / 2;
                Canvas.SetLeft(dim, lx); Canvas.SetTop(dim, ly);
                var lit = Txt(scene, Word.Substring(k, 1), 26, "#FFE6FA", lx, ly, "Arial Black");
                lit.Effect = new DropShadowEffect { Color = C("#FF2BD6"), BlurRadius = 14, ShadowDepth = 0, Opacity = 1 };
                signLit[k] = lit;
            }
        } else if (board) {   // the billboard with the loader's name and version
            var panel = R(scene, sx0 + 4, sy0 + 12, sx1 - sx0 - 8, sy1 - sy0 - 24, B("#0A0910")); panel.Stroke = B("#00D1C1"); panel.StrokeThickness = 1.5; panel.RadiusX = panel.RadiusY = 3;
            panel.Effect = new DropShadowEffect { Color = C("#00D1C1"), BlurRadius = 10, ShadowDepth = 0, Opacity = 0.8 };
            bill = Txt(scene, "", 11, "#E9FFFD", 0, 0, "Bahnschrift SemiBold, Segoe UI"); bill.TextAlignment = TextAlignment.Center; bill.Width = sx1 - sx0 - 16; bill.TextWrapping = TextWrapping.Wrap;
            Canvas.SetLeft(bill, sx0 + 8); Canvas.SetTop(bill, (sy0 + sy1) / 2 - 15);
        } else if (x1 - x0 > 80 && y1 - y0 > 50 && rnd.Next(5) < 3) {
            int s = rnd.Next(signs.Length);
            var t = Txt(scene, signs[s], 13, "#FFFFFF", sx0 + 8 + rnd.NextDouble() * Math.Max(1, sx1 - sx0 - 70), sy0 + 6 + rnd.NextDouble() * Math.Max(1, sy1 - sy0 - 30), "Arial Black");
            t.Effect = new DropShadowEffect { Color = C(cols[s]), BlurRadius = 10, ShadowDepth = 0, Opacity = 1 };
            t.Foreground = B(cols[s]); flick.Add(t); flickSeed.Add(rnd.NextDouble() * 6);
        }
        // parked cars along the kerb, now and then
        for (int k = 0; k < 3; k++) {
            if (rnd.Next(3) > 0 || x1 - x0 < 60) continue;
            double cx = x0 + 14 + rnd.NextDouble() * (x1 - x0 - 40);
            bool top = rnd.Next(2) == 0;
            if ((top && y0 < 0) || (!top && y1 > H)) continue;
            string[] pc = { "#3A3F4A", "#5A2236", "#2B3A55", "#4E4A3A" };
            var car = R(scene, cx, top ? y0 - 8 : y1 + 1, 18, 7, B(pc[rnd.Next(pc.Length)])); car.RadiusX = car.RadiusY = 2;
            R(scene, cx + 5, top ? y0 - 7 : y1 + 2, 6, 5, B("#15151C"));
        }
    }

    // our coupe from above, 34 x 16, facing +x: body, glass, roof, lights, a headlight beam and a tail glow
    Canvas Car(string body, string stripe) {
        var c = new Canvas();
        var beam = new Polygon(); beam.Points = new PointCollection { new Point(16, -4), new Point(62, -16), new Point(62, 16), new Point(16, 4) };
        var bg = new LinearGradientBrush(Color.FromArgb(90, 255, 240, 200), Color.FromArgb(0, 255, 240, 200), 0); bg.Freeze(); beam.Fill = bg; c.Children.Add(beam);
        E(c, 0, 0, 26, 16, Glow(C(stripe == "#FFFFFF" ? "#FF2BD6" : "#00D1C1"), 0.45));   // underglow
        E(c, -16, 0, 9, 8, Glow(C("#FF2030"), 0.7));
        var sh = R(c, -16, -7, 34, 16, B("#66000000")); sh.RadiusX = sh.RadiusY = 4; Canvas.SetLeft(sh, -15); Canvas.SetTop(sh, -6);
        var b = R(c, -17, -8, 34, 16, B(body)); b.RadiusX = b.RadiusY = 4; b.Stroke = B("#0A0A10"); b.StrokeThickness = 1;
        R(c, -17, -1, 34, 2, B(stripe));
        var ws = R(c, 3, -6, 6, 12, B("#151A2E")); ws.RadiusX = 1.5; ws.RadiusY = 1.5;
        var roof = R(c, -7, -6, 10, 12, B(body)); roof.Stroke = B("#33000000"); roof.StrokeThickness = 0.8;
        R(c, -11, -6, 4, 12, B("#151A2E"));
        R(c, 15, -7, 2, 3, B("#FFF6D8")); R(c, 15, 4, 2, 3, B("#FFF6D8"));
        R(c, -17, -7, 1.5, 3, B("#FF2030")); R(c, -17, 4, 1.5, 3, B("#FF2030"));
        scene.Children.Add(c); return c;
    }

    // the route: road centre lines with rounded corners, sampled every pixel
    void BuildPath() {
        double[,] pts = { { RX[0], RY[0] }, { RX[2], RY[0] }, { RX[2], RY[1] }, { RX[3], RY[1] }, { RX[3], RY[2] }, { RX[1], RY[2] }, { RX[1], RY[1] }, { RX[0], RY[1] } };
        int n = pts.GetLength(0); var raw = new List<Point>(); var turns = new List<double>(); var cornerIdx = new List<int>();
        for (int i = 0; i < n; i++) {
            Point a = new Point(pts[(i + n - 1) % n, 0], pts[(i + n - 1) % n, 1]), p = new Point(pts[i, 0], pts[i, 1]), b = new Point(pts[(i + 1) % n, 0], pts[(i + 1) % n, 1]);
            Vector din = p - a; din.Normalize(); Vector dout = b - p; dout.Normalize();
            Point s = p - din * Corner, e = p + dout * Corner, ctr = p - din * Corner + dout * Corner;
            double a0 = Math.Atan2(s.Y - ctr.Y, s.X - ctr.X), a1 = Math.Atan2(e.Y - ctr.Y, e.X - ctr.X), d = a1 - a0;
            while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI;
            for (int k = 0; k <= 12; k++) { double an = a0 + d * k / 12; raw.Add(new Point(ctr.X + Corner * Math.Cos(an), ctr.Y + Corner * Math.Sin(an))); if (k == 6) cornerIdx.Add(raw.Count - 1); }
            turns.Add(din.X * dout.Y - din.Y * dout.X);
        }
        raw.Add(raw[0]);
        // resample by length
        var cum = new List<double> { 0 }; for (int i = 1; i < raw.Count; i++) cum.Add(cum[i - 1] + (raw[i] - raw[i - 1]).Length);
        L = cum[cum.Count - 1];
        cornerS = new double[n]; cornerTurn = turns.ToArray();
        for (int i = 0; i < n; i++) cornerS[i] = cum[cornerIdx[i]];
        int seg = 0;
        for (double s = 0; s < L; s += 1) {
            while (cum[seg + 1] < s) seg++;
            double f = (s - cum[seg]) / Math.Max(1e-9, cum[seg + 1] - cum[seg]);
            px.Add(raw[seg].X + (raw[seg + 1].X - raw[seg].X) * f); py.Add(raw[seg].Y + (raw[seg + 1].Y - raw[seg].Y) * f);
        }
        int m = px.Count;
        for (int i = 0; i < m; i++) { int a = (i + m - 3) % m, b = (i + 3) % m; pa.Add(Math.Atan2(py[b] - py[a], px[b] - px[a]) * 180 / Math.PI); }
    }
    int Index(double s) { return (int)Wrap(Math.Round(s), px.Count); }
    // how far the car is hung out: it starts sliding just before each corner and holds it on the way out
    double Slip(double s) {
        double v = 0;
        for (int i = 0; i < cornerS.Length; i++) {
            double d = Wrap(s - cornerS[i] + L / 2, L) - L / 2, u = (d - 18) / 46;
            v += cornerTurn[i] * Math.Exp(-u * u);
        }
        return v;
    }
    double Speed { get { return L * Laps / Loop; } }

    public void SetBanner(string text) { if (bill != null) bill.Text = text; }
    public void Start() { CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) { double t = sw.Elapsed.TotalSeconds; double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t; Frame(t, dt); }

    Point Rear(double s, double side) {
        int i = Index(s); double ang = (pa[i] + Slip(s) * 34) * Math.PI / 180;
        return new Point(px[i] - Math.Cos(ang) * 17 - Math.Sin(ang) * side, py[i] - Math.Sin(ang) * 17 + Math.Cos(ang) * side);
    }

    public void Frame(double t, double dt) {
        double c = Wrap(t, Loop), v = Speed;
        for (int k = 0; k < 2; k++) {
            double s = v * c - k * Gap; int i = Index(s); double slip = Slip(s);
            Canvas.SetLeft(cars[k], px[i]); Canvas.SetTop(cars[k], py[i]);
            carRot[k].Angle = pa[i] + slip * 34 + Math.Sin(2 * Math.PI * c / 0.5 + k) * 0.6;
            // skid marks: the rear wheels' track over the last 3 s wherever the car was sliding, oldest faintest
            for (int b = 0; b < 6; b++) {
                var geo = new StreamGeometry();
                using (var g = geo.Open()) {
                    for (int side = -1; side <= 1; side += 2) {
                        bool open = false;
                        for (int q = 0; q <= 25; q++) {
                            double age = (b * 25 + q) * 0.02, ss = s - v * age;
                            if (Math.Abs(Slip(ss)) < 0.35) { open = false; continue; }
                            Point p = Rear(ss, side * 8);
                            if (!open) { g.BeginFigure(p, false, false); open = true; } else g.LineTo(p, true, false);
                        }
                    }
                }
                geo.Freeze(); skid[k, b].Data = geo;
            }
            // tyre smoke: puffs left behind the rear wheels, swelling and fading
            for (int q = 0; q < 16; q++) {
                double age = Wrap(c * 8 + q / 16.0 * 8, 8) / 8 * 1.2, ss = s - v * age, amt = Math.Abs(Slip(ss));
                Point p = Rear(ss, (q % 2 == 0 ? 8 : -8));
                double r = 5 + 20 * age;
                smoke[k, q].Width = smoke[k, q].Height = r * 2; Canvas.SetLeft(smoke[k, q], p.X - r); Canvas.SetTop(smoke[k, q], p.Y - r - 6 * age);
                smoke[k, q].Opacity = Clamp((amt - 0.2) * 1.5) * 0.6 * (1 - age / 1.2);
            }
        }
        // the letters: picked up on the first lap, light up on the sign, drift back in for the next loop
        double sLead = v * c, back = Clamp((c - 22.4) / 1.0);
        for (int k = 0; k < 9; k++) {
            double tk = letterS[k] / v, since = c - tk;
            bool taken = since >= 0 && c < 22.4;
            double pulse = 1 + 0.08 * Math.Sin(2 * Math.PI * (c / 1.5 + k / 9.0));
            if (!taken) { letters[k].Opacity = since < 0 ? 1 : back; letterScale[k].ScaleX = letterScale[k].ScaleY = pulse * (since < 0 ? 1 : 0.6 + 0.4 * back); }
            else { double f = Clamp(since / 0.25); letters[k].Opacity = 1 - f; letterScale[k].ScaleX = letterScale[k].ScaleY = 1 + 0.9 * f; }
            double bf = since >= 0 && since < 0.6 ? since / 0.6 : -1; int i = Index(letterS[k]);
            if (bf < 0) burst[k].Opacity = 0;
            else { double r = 10 + 40 * bf; burst[k].Width = burst[k].Height = r * 2; Canvas.SetLeft(burst[k], px[i] - r); Canvas.SetTop(burst[k], py[i] - r); burst[k].Opacity = 1 - bf; }
            if (signLit[k] != null) signLit[k].Opacity = since < 0 ? 0 : (c < 22.4 ? Clamp(since / 0.2) * (0.9 + 0.1 * Math.Sin(2 * Math.PI * c * 2 + k)) : 1 - Clamp((c - 22.4) / 0.4));
        }
        // rooftop signs flicker now and then; the searchlight sweeps
        for (int i = 0; i < flick.Count; i++) {
            double ph = Wrap(c + flickSeed[i] * 4, 6);
            flick[i].Opacity = (ph > 5.1 && ph < 5.35) || (ph > 5.5 && ph < 5.6) ? 0.25 : 0.95;
        }
        double sx = W / 2 + 330 * Math.Sin(2 * Math.PI * c / 24), sy = H / 2 + 95 * Math.Sin(2 * Math.PI * c / 8 + 0.7);
        Canvas.SetLeft(search, sx - 70); Canvas.SetTop(search, sy - 52);
    }
}
'@
}

$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="VML downtown" Width="896" Height="919" MinWidth="460" MinHeight="470" WindowStartupLocation="CenterScreen"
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
        <Canvas.Background><SolidColorBrush Color="#0D0C14"/></Canvas.Background>
      </Canvas>
      <Canvas x:Name="Logo" Grid.Row="0"/>
      <TextBlock x:Name="Presents" Grid.Row="0" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,6,0,0" FontSize="13" FontStyle="Italic" FontWeight="SemiBold" Foreground="#00D1C1" Text="madvillainwill presents"/>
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
$icon = Join-Path $Root 'tools\launcher\vibecheck_downtown.ico'   # its own icon (tools\make_loader_icons.py)
if (-not (Test-Path -LiteralPath $icon)) { $icon = Join-Path $Root 'tools\launcher\vibecheck.ico' }
if (Test-Path -LiteralPath $icon) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$icon) } catch { } }

$VmlName = 'downtown'
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
. (Join-Path $PSScriptRoot 'VML.Panel.ps1')

# ---- the attract screen ----
$fx = New-Object DowntownRun $ui.Scene, 880, 300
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
    for ($i = 0; $i -lt [DowntownRun]::Loop * $fps; $i++) {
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
