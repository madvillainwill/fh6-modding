<#
.SYNOPSIS
  The vibecheck mod installer as a window: tabs in VML and folding sections in Seasons, a dropdown
  where a mod comes in versions, an on/off switch where it doesn't. Apply shows the plan and asks once.
  Everything runs through Mod-Menu.ps1's non-interactive modes (-ListJson / -PlanJson / -ApplySelection /
  -Fix / -RemoveAll / -Set*), so installs still go through Deploy-Mod.ps1 / Restore-Vanilla.ps1
  with backups, records and every safety check. The engine (jobs, data rules, apply, profiles, the loading bar,
  previews) is scripts\VML.Core.ps1, shared with the other looks; this file is just the window. The text menu (Mod-Menu.ps1) stays as the advanced view.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI); all words come from
  Mod-Menu.ps1's text table, translated through scripts\lang.
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-Gui.ps1
#>
[CmdletBinding()]
param(
    [string]$ConfigPath,
    [string]$ModsPath,
    [string]$SelfTestPng,      # render the window with live data to this PNG and exit (no clicks, no installs)
    [string]$ExpandSection,    # with -SelfTestPng: open this section (base / options / hud)
    [string]$TipFor,           # with -SelfTestPng: render that mod's hover tip instead of the window (previews on)
    [string]$LookFor,          # with -SelfTestPng: render the Looks dropdown's pop-out card for that look (e.g. rally)
    [string]$ToastTest,        # with -SelfTestPng: show the done card frozen ('ok' / 'fail'), or animated ('okanim' / 'failanim')
    [string]$Season,           # with -SelfTestPng: draw this season (winter / autumn / spring / summer) instead of the saved pick
    [string]$CreditsPng,       # render the credits card to this PNG and exit (nothing shown)
    [switch]$BusyTest,         # with -SelfTestPng: show the checking-mods screen (the cycling vibe check)
    [string]$Look,             # 'seasons' = VML-Seasons (Install-Seasons.ps1 passes it); empty = VML, with the sine scroller along the bottom
    [string]$TestKeys          # dummy-folder test: no window; click through these tokens (Btn:<name>, Switch:<mod>, Pick:<mod>:<i>, Profile:<i>), print the log
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Xaml

$Root = Split-Path $PSScriptRoot -Parent
$Menu = Join-Path $PSScriptRoot 'Mod-Menu.ps1'
$Pass = ''
if ($ConfigPath) { $Pass += " -ConfigPath `"$ConfigPath`"" }
if ($ModsPath) { $Pass += " -ModsPath `"$ModsPath`"" }


# the seasons' particles (snow, leaves, showers, fireworks) run every frame, so they live in C#
if (-not ('SeasonFx' -as [type])) {
    $refs = @([Windows.Window].Assembly.Location, [Windows.Media.Brush].Assembly.Location, [Windows.DependencyObject].Assembly.Location, [System.Xaml.XamlSchemaContext].Assembly.Location)
    Add-Type -ReferencedAssemblies $refs -IgnoreWarnings -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Shapes;
// the normal window's seasons: particles over the window (snow, leaves, rain and petals, fireworks) and a few things
// behind it (a vignette, the summer night sky). Every frame in C#: a PowerShell handler at 60 fps would eat a core.
public class SeasonFx {
    Canvas back, front; double W, H; Random rnd = new Random(7);
    public string Season = "";
    Stopwatch sw = Stopwatch.StartNew(); double last = -1, T = 0;
    class Pt { public Shape S; public double X, Y, VX, VY, Age, Life, Size, Ph, Rot, VRot, Amp, Dep, A0, Flip; public int Kind; public bool On; public ScaleTransform Sc; public RotateTransform Ro; public SolidColorBrush Br; public GradientStop G0, G1, G2; public Color Col; }
    List<Pt> flakes = new List<Pt>(), leaves = new List<Pt>(), drops = new List<Pt>(), rings = new List<Pt>(), beads = new List<Pt>(), petals = new List<Pt>(), sparks = new List<Pt>(), rockets = new List<Pt>(), flashes = new List<Pt>();
    List<Rectangle> stars = new List<Rectangle>(); List<double> starX = new List<double>(), starY = new List<double>(), starPh = new List<double>();
    Rectangle vignette, sky, tint, drift; double nextLaunch = 0.2, nextBolt = 7, boltAt = -10, tintAt = -10; Color tintCol = Colors.White;
    static Color C(string h) { return (Color)ColorConverter.ConvertFromString(h); }
    static Color A(Color c, byte a) { return Color.FromArgb(a, c.R, c.G, c.B); }
    double R(double a, double b) { return a + rnd.NextDouble() * (b - a); }

    public SeasonFx(Canvas back, Canvas front, double w, double h) { this.back = back; this.front = front; W = Math.Max(200, w); H = Math.Max(200, h); }
    public void Start() { CompositionTarget.Rendering -= OnFrame; CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) { double t = sw.Elapsed.TotalSeconds; double dt = last < 0 ? 0 : Math.Min(0.05, t - last); last = t; Frame(dt); }
    // a headless picture: run the effect for a while so it's in full swing
    public void Warm(double seconds) { for (double t = 0; t < seconds; t += 1.0 / 30) Frame(1.0 / 30); }
    public void SetSize(double w, double h) {
        if (w < 50 || h < 50) return;
        double ow = W, oh = H; W = w; H = h;
        foreach (var l in new[] { flakes, leaves, drops, petals }) foreach (var p in l) { p.X *= W / ow; p.Y *= H / oh; }
        Layout();
    }
    void Layout() {
        foreach (var r in new[] { vignette, sky, tint }) if (r != null) { r.Width = W; r.Height = H; }
        if (drift != null) { drift.Width = W; Canvas.SetTop(drift, H - drift.Height); }
        for (int i = 0; i < stars.Count; i++) { Canvas.SetLeft(stars[i], starX[i] * W); Canvas.SetTop(stars[i], starY[i] * H); }
    }
    Rectangle Full(Canvas into, Brush b) { var r = new Rectangle(); r.Width = W; r.Height = H; r.Fill = b; r.IsHitTestVisible = false; into.Children.Add(r); return r; }
    RadialGradientBrush Vig(Color edge) {
        var g = new RadialGradientBrush(); g.RadiusX = 0.75; g.RadiusY = 0.75;
        g.GradientStops.Add(new GradientStop(A(edge, 0), 0.55)); g.GradientStops.Add(new GradientStop(edge, 1)); return g;
    }
    static RadialGradientBrush Soft(Color c) {
        var g = new RadialGradientBrush(); g.GradientStops.Add(new GradientStop(c, 0)); g.GradientStops.Add(new GradientStop(A(c, (byte)(c.A * 0.55)), 0.45)); g.GradientStops.Add(new GradientStop(A(c, 0), 1)); g.Freeze(); return g;
    }

    public void SetSeason(string name) {
        Season = name ?? "";
        back.Children.Clear(); front.Children.Clear();
        foreach (var l in new[] { flakes, leaves, drops, rings, beads, petals, sparks, rockets, flashes }) l.Clear();
        stars.Clear(); starX.Clear(); starY.Clear(); starPh.Clear(); vignette = sky = tint = drift = null;
        rnd = new Random(7); T = 0; nextLaunch = 0.2; nextBolt = 7; boltAt = -10; tintAt = -10;
        if (Season == "winter") BuildWinter();
        else if (Season == "autumn") BuildAutumn();
        else if (Season == "spring") BuildSpring();
        else if (Season == "summer") BuildSummer();
        Layout();
    }

    // ---- winter: snow in three depths (the near flakes big and soft, like out of focus), frost round the edges, a drift ----
    void BuildWinter() {
        vignette = Full(front, Vig(Color.FromArgb(70, 150, 205, 255)));
        var dg = new LinearGradientBrush(); dg.StartPoint = new Point(0, 0); dg.EndPoint = new Point(0, 1);
        dg.GradientStops.Add(new GradientStop(Color.FromArgb(0, 235, 245, 255), 0)); dg.GradientStops.Add(new GradientStop(Color.FromArgb(70, 235, 245, 255), 1));
        drift = new Rectangle(); drift.Height = 26; drift.Fill = dg; front.Children.Add(drift);
        RadialGradientBrush small = Soft(Color.FromArgb(235, 255, 255, 255)), big = Soft(Color.FromArgb(120, 230, 242, 255));
        for (int i = 0; i < 240; i++) {
            var p = new Pt(); p.Dep = i < 22 ? 1.25 : R(0.2, 1);
            p.Size = i < 22 ? R(14, 26) : 2.4 + 6.5 * p.Dep * p.Dep;
            var e = new Ellipse(); e.Width = e.Height = p.Size; e.Fill = i < 22 ? big : small; e.IsHitTestVisible = false; p.S = e;
            p.X = R(0, W); p.Y = R(-H, H); p.VY = 16 + 58 * Math.Min(1, p.Dep) * (i < 22 ? 1.3 : 1); p.Ph = R(0, 6.28); p.Amp = R(6, 26); p.VRot = R(0.5, 1.3);
            p.A0 = i < 22 ? 0.55 : 0.3 + 0.7 * p.Dep;
            front.Children.Add(e); flakes.Add(p);
        }
    }
    // ---- autumn: leaves tumbling down (a maple and a plain leaf, flipping over as they turn), gusts now and then ----
    static Geometry maple = Geometry.Parse("M0,-10 L2,-6 L6,-8.5 L5,-3 L10,-2.5 L6,1 L8,5 L3,4 L1,9 L0,6.5 L-1,9 L-3,4 L-8,5 L-6,1 L-10,-2.5 L-5,-3 L-6,-8.5 L-2,-6 Z");
    static Geometry plain = Geometry.Parse("M0,-10 C6,-6 6.5,5 0,10 C-6.5,5 -6,-6 0,-10 Z");
    void BuildAutumn() {
        vignette = Full(front, Vig(Color.FromArgb(70, 255, 120, 40)));
        string[] cols = { "#E2572B", "#F0912E", "#F6C244", "#B4401F", "#C9702A", "#8E5A2B", "#FF7A3A" };
        for (int i = 0; i < 46; i++) {
            var p = new Pt(); p.Dep = R(0.45, 1);
            var path = new Path(); path.Data = (i % 3 == 0) ? plain : maple;
            var c = C(cols[rnd.Next(cols.Length)]);
            var g = new LinearGradientBrush(); g.StartPoint = new Point(0, 0); g.EndPoint = new Point(1, 1);
            g.GradientStops.Add(new GradientStop(Lerp(c, Colors.White, 0.18), 0)); g.GradientStops.Add(new GradientStop(c, 0.5)); g.GradientStops.Add(new GradientStop(Lerp(c, Colors.Black, 0.35), 1));
            path.Fill = g; path.Stroke = new SolidColorBrush(Lerp(c, Colors.Black, 0.5)); path.StrokeThickness = 0.6; path.IsHitTestVisible = false;
            p.Size = R(0.9, 1.9) * (0.65 + 0.6 * p.Dep);
            p.Sc = new ScaleTransform(p.Size, p.Size); p.Ro = new RotateTransform(R(0, 360));
            var tg = new TransformGroup(); tg.Children.Add(p.Sc); tg.Children.Add(p.Ro); path.RenderTransform = tg;
            p.S = path; p.X = R(0, W); p.Y = R(-H, H); p.VY = R(26, 58) * (0.6 + 0.5 * p.Dep); p.Amp = R(30, 80); p.VRot = R(-110, 110); p.Ph = R(0, 6.28); p.Flip = R(1.2, 3.2);
            p.A0 = 0.55 + 0.4 * p.Dep; path.Opacity = p.A0;
            front.Children.Add(path); leaves.Add(p);
        }
    }
    static Color Lerp(Color a, Color b, double f) { return Color.FromArgb(a.A, (byte)(a.R + (b.R - a.R) * f), (byte)(a.G + (b.G - a.G) * f), (byte)(a.B + (b.B - a.B) * f)); }
    // ---- spring: a shower slanting down, rings where it lands, beads running down the glass, blossom drifting, a far flash ----
    void BuildSpring() {
        vignette = Full(front, Vig(Color.FromArgb(55, 120, 220, 190)));
        tint = Full(front, new SolidColorBrush(Color.FromArgb(255, 220, 230, 255))); tint.Opacity = 0;
        for (int i = 0; i < 130; i++) {
            var p = new Pt(); p.Dep = R(0.3, 1);
            var ln = new Line(); ln.Stroke = new SolidColorBrush(Color.FromArgb((byte)(60 + 110 * p.Dep), 170, 205, 255)); ln.StrokeThickness = p.Dep > 0.8 ? 1.4 : 1; ln.IsHitTestVisible = false;
            p.S = ln; p.X = R(0, W); p.Y = R(-H, H); p.VY = R(620, 980) * (0.7 + 0.4 * p.Dep); p.VX = -0.14 * p.VY; p.Size = R(10, 22) * (0.6 + 0.6 * p.Dep);
            front.Children.Add(ln); drops.Add(p);
        }
        for (int i = 0; i < 26; i++) { var p = new Pt(); var e = new Ellipse(); e.Stroke = new SolidColorBrush(Color.FromArgb(150, 190, 220, 255)); e.StrokeThickness = 1; e.IsHitTestVisible = false; e.Visibility = Visibility.Hidden; p.S = e; front.Children.Add(e); rings.Add(p); }
        for (int i = 0; i < 12; i++) {
            var p = new Pt(); var e = new Ellipse(); var g = new RadialGradientBrush(); g.GradientOrigin = new Point(0.35, 0.3);
            g.GradientStops.Add(new GradientStop(Color.FromArgb(200, 255, 255, 255), 0)); g.GradientStops.Add(new GradientStop(Color.FromArgb(60, 170, 205, 255), 0.5)); g.GradientStops.Add(new GradientStop(Color.FromArgb(110, 40, 60, 90), 1));
            e.Fill = g; e.IsHitTestVisible = false; e.Visibility = Visibility.Hidden; p.S = e; p.Age = -R(0, 6); front.Children.Add(e); beads.Add(p);
        }
        string[] pc = { "#FFB7D5", "#FFD6E7", "#FF9EC7", "#FFE3EE" };
        for (int i = 0; i < 22; i++) {
            var p = new Pt(); var e = new Ellipse(); e.Width = R(9, 14); e.Height = e.Width * 0.62; e.Fill = new SolidColorBrush(C(pc[rnd.Next(pc.Length)])); e.IsHitTestVisible = false;
            p.Sc = new ScaleTransform(1, 1, e.Width / 2, e.Height / 2); p.Ro = new RotateTransform(R(0, 360), e.Width / 2, e.Height / 2);
            var tg = new TransformGroup(); tg.Children.Add(p.Sc); tg.Children.Add(p.Ro); e.RenderTransform = tg;
            p.S = e; p.X = R(0, W); p.Y = R(-H, H); p.VY = R(22, 40); p.Amp = R(40, 90); p.VRot = R(-80, 80); p.Ph = R(0, 6.28); p.Flip = R(1.5, 3); p.A0 = R(0.6, 0.95);
            front.Children.Add(e); petals.Add(p);
        }
    }
    // ---- summer: a night sky behind the window (stars), fireworks over it: rockets with trails, bursts in five styles ----
    static readonly string[] FW = { "#FF2BD6", "#3FE0D0", "#FFC93C", "#A66BFF", "#FF5E5E", "#FFFFFF", "#7CFF8A" };
    void BuildSummer() {
        var sg = new LinearGradientBrush(); sg.StartPoint = new Point(0, 0); sg.EndPoint = new Point(0, 1);
        sg.GradientStops.Add(new GradientStop(C("#05061C"), 0)); sg.GradientStops.Add(new GradientStop(C("#0A0B24"), 0.45)); sg.GradientStops.Add(new GradientStop(C("#0D0D11"), 1));
        sky = Full(back, sg);
        for (int i = 0; i < 140; i++) {
            var r = new Rectangle(); double s = rnd.NextDouble() < 0.15 ? 2 : 1; r.Width = r.Height = s; r.Fill = Brushes.White; r.IsHitTestVisible = false;
            back.Children.Add(r); stars.Add(r); starX.Add(R(0, 1)); starY.Add(Math.Pow(R(0, 1), 1.4) * 0.7); starPh.Add(R(0, 6.28));
        }
        tint = Full(back, new SolidColorBrush(Colors.White)); tint.Opacity = 0;
        for (int i = 0; i < 900; i++) { var p = new Pt(); var e = new Ellipse(); p.Br = new SolidColorBrush(Colors.White); var rg = new RadialGradientBrush(); p.G0 = new GradientStop(Colors.White, 0); p.G1 = new GradientStop(Colors.White, 0.32); p.G2 = new GradientStop(Color.FromArgb(0, 255, 255, 255), 1); rg.GradientStops.Add(p.G0); rg.GradientStops.Add(p.G1); rg.GradientStops.Add(p.G2); e.Fill = rg; e.IsHitTestVisible = false; e.Visibility = Visibility.Hidden; p.S = e; front.Children.Add(e); sparks.Add(p); }
        for (int i = 0; i < 8; i++) { var p = new Pt(); var e = new Ellipse(); e.Width = e.Height = 4; e.Fill = Soft(Color.FromArgb(255, 255, 236, 200)); e.IsHitTestVisible = false; e.Visibility = Visibility.Hidden; p.S = e; front.Children.Add(e); rockets.Add(p); }
        for (int i = 0; i < 8; i++) { var p = new Pt(); var e = new Ellipse(); p.Br = null; e.IsHitTestVisible = false; e.Visibility = Visibility.Hidden; p.S = e; front.Children.Add(e); flashes.Add(p); }
    }
    Pt Free(List<Pt> l) { foreach (var p in l) if (!p.On) return p; return null; }
    void Spark(double x, double y, double vx, double vy, double life, double size, Color c, int kind) {
        var p = Free(sparks); if (p == null) return;
        p.On = true; p.X = x; p.Y = y; p.VX = vx; p.VY = vy; p.Age = 0; p.Life = life; p.Size = size * 2.2; p.Kind = kind; p.Col = c;
        p.G0.Color = Colors.White; p.G1.Color = c; p.G2.Color = A(c, 0);
        p.S.Width = p.S.Height = size; p.S.Visibility = Visibility.Visible;
    }
    void Launch() {
        var p = Free(rockets); if (p == null) return;
        double k = Math.Min(W, H) / 760, ty = R(0.1, 0.42) * H;
        p.On = true; p.X = R(0.12, 0.88) * W; p.Y = H + 4; p.VX = R(-30, 30) * k; p.VY = -Math.Sqrt(2 * 230 * (H - ty)); p.Age = 0; p.Kind = rnd.Next(5);
        p.Br = new SolidColorBrush(C(FW[rnd.Next(FW.Length)])); p.S.Visibility = Visibility.Visible;
    }
    void Burst(double x, double y, int kind, Color c) {
        double k = Math.Min(W, H) / 760;
        Color c2 = C(FW[rnd.Next(FW.Length)]);
        int n = kind == 1 ? 56 : (kind == 2 ? 96 : 84);
        for (int i = 0; i < n; i++) {
            double a = 2 * Math.PI * i / n + R(-0.05, 0.05), sp;
            if (kind == 1) sp = 230 * k;                                 // a clean ring
            else if (kind == 2) sp = R(70, 170) * k;                     // a gold willow, slow and drooping
            else sp = R(90, 250) * k;                                    // a peony
            Color cc = kind == 2 ? C("#FFC93C") : (kind == 3 && i % 2 == 0 ? c2 : c);
            double life = kind == 2 ? R(2.2, 3.0) : R(1.1, 1.9);
            Spark(x, y, Math.Cos(a) * sp, Math.Sin(a) * sp, life, kind == 2 ? 3.0 : 3.8, cc, kind);
        }
        if (kind == 4) for (int i = 0; i < 30; i++) { double a = R(0, 6.28), sp = R(30, 110) * k; Spark(x, y, Math.Cos(a) * sp, Math.Sin(a) * sp, R(0.9, 1.5), 2, Colors.White, 4); }
        var f = Free(flashes);
        if (f != null) { f.On = true; f.X = x; f.Y = y; f.Age = 0; f.Life = 0.38; ((Ellipse)f.S).Fill = Soft(A(c, 200)); f.Size = 300 * k; f.S.Visibility = Visibility.Visible; }
        tintCol = c; tintAt = T;
    }

    public void Frame(double dt) {
        T += dt;
        if (Season == "winter") {
            double wind = 10 + 14 * Math.Sin(T * 0.23);
            foreach (var p in flakes) {
                double d = Math.Min(1, p.Dep);
                p.Y += p.VY * dt; p.X += wind * d * dt;
                if (p.Y > H + 24) { p.Y = -24; p.X = R(0, W); }
                if (p.X > W + 24) p.X -= W + 48; else if (p.X < -24) p.X += W + 48;
                Canvas.SetLeft(p.S, p.X + Math.Sin(T * p.VRot + p.Ph) * p.Amp - p.Size / 2); Canvas.SetTop(p.S, p.Y - p.Size / 2);
                p.S.Opacity = p.A0 * (0.82 + 0.18 * Math.Sin(T * 2.7 + p.Ph * 3));
            }
        } else if (Season == "autumn") {
            double gust = Math.Pow(Math.Max(0, Math.Sin(T * 0.31 - 1)), 4) * 140;   // a gust every 20 s or so
            foreach (var p in leaves) {
                p.Y += p.VY * dt; p.X += (14 + gust) * p.Dep * dt;
                if (p.Y > H + 30) { p.Y = -30; p.X = R(-40, W); }
                if (p.X > W + 30) p.X -= W + 60;
                p.Ro.Angle += (p.VRot + gust * 1.5 * Math.Sign(p.VRot)) * dt;
                p.Sc.ScaleX = p.Size * Math.Cos(T * p.Flip + p.Ph);                      // turning over as it falls
                Canvas.SetLeft(p.S, p.X + Math.Sin(T * 0.8 + p.Ph) * p.Amp); Canvas.SetTop(p.S, p.Y + Math.Sin(T * 1.6 + p.Ph) * 6);
            }
        } else if (Season == "spring") {
            foreach (var p in drops) {
                p.Y += p.VY * dt; p.X += p.VX * dt;
                if (p.Y > H + 20) {
                    if (rnd.NextDouble() < 0.35) { var r = Free(rings); if (r != null) { r.On = true; r.X = p.X; r.Y = H - R(4, H * 0.3); r.Age = 0; r.Life = R(0.35, 0.6); r.Size = R(10, 22); r.S.Visibility = Visibility.Visible; } }
                    p.Y = R(-60, -10); p.X = R(0, W * 1.15);
                }
                var ln = (Line)p.S; double k = p.Size / p.VY;
                ln.X1 = p.X; ln.Y1 = p.Y; ln.X2 = p.X - p.VX * k; ln.Y2 = p.Y - p.VY * k;
            }
            foreach (var r in rings) {
                if (!r.On) continue;
                r.Age += dt; double f = r.Age / r.Life;
                if (f >= 1) { r.On = false; r.S.Visibility = Visibility.Hidden; continue; }
                double w = r.Size * (0.2 + f), h = w * 0.35;
                r.S.Width = w; r.S.Height = h; Canvas.SetLeft(r.S, r.X - w / 2); Canvas.SetTop(r.S, r.Y - h / 2); r.S.Opacity = 1 - f;
            }
            foreach (var b in beads) {   // a drop lands on the glass, sits, then runs down
                b.Age += dt;
                if (b.Age < 0) continue;
                if (!b.On) { b.On = true; b.X = R(0.03, 0.97) * W; b.Y = R(0.05, 0.6) * H; b.Size = R(4, 8); b.VY = 0; b.S.Width = b.Size; b.S.Height = b.Size * 1.15; b.S.Visibility = Visibility.Visible; }
                if (b.Age > 1.2) { b.VY += 90 * dt; b.Y += b.VY * dt; }
                Canvas.SetLeft(b.S, b.X - b.Size / 2); Canvas.SetTop(b.S, b.Y); b.S.Opacity = Math.Min(1, b.Age * 4);
                if (b.Y > H + 10) { b.On = false; b.S.Visibility = Visibility.Hidden; b.Age = -R(1, 5); }
            }
            foreach (var p in petals) {
                p.Y += p.VY * dt; p.X += 12 * dt;
                if (p.Y > H + 20) { p.Y = -20; p.X = R(0, W); }
                if (p.X > W + 20) p.X -= W + 40;
                p.Ro.Angle += p.VRot * dt; p.Sc.ScaleY = Math.Cos(T * p.Flip + p.Ph);
                Canvas.SetLeft(p.S, p.X + Math.Sin(T * 0.7 + p.Ph) * p.Amp); Canvas.SetTop(p.S, p.Y); p.S.Opacity = p.A0;
            }
            nextBolt -= dt;
            if (nextBolt <= 0) { boltAt = T; nextBolt = R(9, 17); }
            double bt = T - boltAt;   // far-off lightning: two quick flickers
            tint.Opacity = bt < 0 ? 0 : 0.10 * Math.Max(Pulse(bt, 0, 0.12), 0.7 * Pulse(bt, 0.18, 0.22));
        } else if (Season == "summer") {
            for (int i = 0; i < stars.Count; i++) stars[i].Opacity = 0.35 + 0.65 * (0.5 + 0.5 * Math.Sin(T * (1.3 + (i % 5) * 0.4) + starPh[i]));
            nextLaunch -= dt;
            if (nextLaunch <= 0) {
                Launch();
                if (rnd.NextDouble() < 0.2) { Launch(); Launch(); }   // now and then a volley
                nextLaunch = R(0.35, 1.0);
            }
            foreach (var p in rockets) {
                if (!p.On) continue;
                p.Age += dt; p.VY += 230 * dt; p.X += p.VX * dt; p.Y += p.VY * dt;
                Canvas.SetLeft(p.S, p.X - 2); Canvas.SetTop(p.S, p.Y - 2);
                if (rnd.NextDouble() < 0.8) Spark(p.X + R(-1, 1), p.Y + R(0, 3), R(-12, 12), R(10, 40), R(0.25, 0.5), 1.6, Color.FromRgb(255, 214, 160), 9);   // the trail
                if (p.VY > -40) { p.On = false; p.S.Visibility = Visibility.Hidden; Burst(p.X, p.Y, p.Kind, p.Br.Color); }
            }
            double drag = Math.Exp(-1.5 * dt);
            foreach (var p in sparks) {
                if (!p.On) continue;
                p.Age += dt; double f = p.Age / p.Life;
                if (f >= 1) { p.On = false; p.S.Visibility = Visibility.Hidden; continue; }
                p.VX *= drag; p.VY *= drag; p.VY += (p.Kind == 2 ? 70 : 55) * dt; p.X += p.VX * dt; p.Y += p.VY * dt;
                double op = f < 0.45 ? 1 : Math.Pow((1 - f) / 0.55, 1.4);   // full bright, then it dies away
                p.G0.Color = Lerp(Color.FromArgb(255, 255, 255, 255), p.Col, Math.Min(1, f * 2.2));   // white hot, cooling to its colour
                if ((p.Kind == 4 || p.Kind == 0) && f > 0.6 && rnd.NextDouble() < 0.45) op *= 0.15;   // crackle at the end
                p.S.Opacity = op; double sz = p.Size * (1 - 0.4 * f);
                p.S.Width = p.S.Height = sz; Canvas.SetLeft(p.S, p.X - sz / 2); Canvas.SetTop(p.S, p.Y - sz / 2);
            }
            foreach (var p in flashes) {
                if (!p.On) continue;
                p.Age += dt; double f = p.Age / p.Life;
                if (f >= 1) { p.On = false; p.S.Visibility = Visibility.Hidden; continue; }
                double s = p.Size * (0.6 + 0.6 * f); p.S.Width = p.S.Height = s; Canvas.SetLeft(p.S, p.X - s / 2); Canvas.SetTop(p.S, p.Y - s / 2); p.S.Opacity = 1 - f;
            }
            double tt = T - tintAt;   // the sky lights up in the burst's colour for a moment
            if (tint != null) { ((SolidColorBrush)tint.Fill).Color = tintCol; tint.Opacity = tt < 0 || tt > 0.6 ? 0 : 0.12 * (1 - tt / 0.6); }
        }
    }
    static double Pulse(double t, double t0, double len) { double d = t - t0; return (d < 0 || d > len) ? 0 : Math.Sin(Math.PI * d / len); }
}
// the sine scroller from the old trainer look: letters riding a wave along the bottom, colours sweeping through
public class SineScroller {
    Canvas c; List<TextBlock> chars = new List<TextBlock>(); List<double> charX = new List<double>(); List<SolidColorBrush> brush = new List<SolidColorBrush>();
    double textW, x0, last = -1; Stopwatch sw = Stopwatch.StartNew();
    readonly List<Polygon> sparkles = new List<Polygon>();
    static readonly Color[] sweep = { Color.FromRgb(0x4D, 0x8B, 0xFF), Color.FromRgb(0x9B, 0x5C, 0xFF), Color.FromRgb(0xFF, 0x4F, 0xD8), Color.FromRgb(0x2F, 0xE6, 0xD0) };
    public double Speed = 115;
    public bool WarmPalette = false;
    static readonly Color[] warm = { Color.FromRgb(255, 196, 87), Color.FromRgb(255, 108, 111), Color.FromRgb(255, 121, 199), Color.FromRgb(255, 230, 160) };
    public SineScroller(Canvas canvas) { c = canvas; }
    Color Cycle(double pos) {
        Color[] palette = WarmPalette ? warm : sweep;
        pos -= Math.Floor(pos); double p = pos * palette.Length; int i = (int)p; double f = p - i; Color a = palette[i % palette.Length], b = palette[(i + 1) % palette.Length];
        return Color.FromRgb((byte)(a.R + (b.R - a.R) * f), (byte)(a.G + (b.G - a.G) * f), (byte)(a.B + (b.B - a.B) * f));
    }
    public void SetText(string text, double size) {
        c.Children.Clear(); chars.Clear(); charX.Clear(); brush.Clear(); sparkles.Clear();
        for (int i = 0; i < 12; i++) {
            double sparkleSize = i % 3 == 0 ? 4 : 2.5;
            var star = new Polygon {
                Fill = new SolidColorBrush(i % 3 == 0 ? Color.FromRgb(255, 235, 174) : Color.FromRgb(191, 241, 255)),
                Points = new PointCollection { new Point(sparkleSize, 0), new Point(sparkleSize * 1.25, sparkleSize * 0.75),
                    new Point(sparkleSize * 2, sparkleSize), new Point(sparkleSize * 1.25, sparkleSize * 1.25),
                    new Point(sparkleSize, sparkleSize * 2), new Point(sparkleSize * 0.75, sparkleSize * 1.25),
                    new Point(0, sparkleSize), new Point(sparkleSize * 0.75, sparkleSize * 0.75) },
                IsHitTestVisible = false
            };
            sparkles.Add(star); c.Children.Add(star);
        }
        var ff = new FontFamily(WarmPalette ? "Arial Black" : "Consolas");
        var weight = WarmPalette ? FontWeights.Black : FontWeights.Bold;
        var style = WarmPalette ? FontStyles.Italic : FontStyles.Normal;
        var tf = new Typeface(ff, style, weight, FontStretches.Normal); double x = 0;
        foreach (char ch in text) {
            var tb = new TextBlock(); tb.Text = ch.ToString(); tb.FontFamily = ff; tb.FontWeight = weight; tb.FontStyle = style; tb.FontSize = size;
            var b = new SolidColorBrush(Colors.White); tb.Foreground = b; tb.Visibility = Visibility.Collapsed;
            var ft = new FormattedText(ch.ToString(), System.Globalization.CultureInfo.InvariantCulture, FlowDirection.LeftToRight, tf, size, Brushes.White, 1.0);
            chars.Add(tb); charX.Add(x); brush.Add(b); x += ft.WidthIncludingTrailingWhitespace; c.Children.Add(tb);
        }
        textW = x; x0 = c.ActualWidth > 0 ? c.ActualWidth : 1100;
    }
    public void SetPos(double x) { x0 = x; }
    public void Start() { CompositionTarget.Rendering -= OnFrame; CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) { double t = sw.Elapsed.TotalSeconds; double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t; Frame(t, dt); }
    public void Frame(double t, double dt) {
        if (chars.Count == 0) return;
        double W = c.ActualWidth > 0 ? c.ActualWidth : 1100, H = c.ActualHeight > 0 ? c.ActualHeight : 40;
        x0 -= Speed * dt; if (x0 < -textW) x0 = W;
        for (int i = 0; i < sparkles.Count; i++) {
            double phase = (t * 0.55 + i * 0.173) % 1.0;
            double x = (i * 103.0 + t * (WarmPalette ? 12 : -9)) % (W + 16);
            if (x < 0) x += W + 16;
            Canvas.SetLeft(sparkles[i], Math.Round(x - 8));
            Canvas.SetTop(sparkles[i], (double)(2 + (i * 17 % Math.Max(1, (int)H - 8))));
            sparkles[i].Opacity = 0.8 * Math.Pow(Math.Sin(Math.PI * phase), 6);
        }
        for (int i = 0; i < chars.Count; i++) {
            double x = x0 + charX[i]; var tb = chars[i];
            if (x < -40 || x > W + 4) { if (tb.Visibility != Visibility.Collapsed) tb.Visibility = Visibility.Collapsed; continue; }
            tb.Visibility = Visibility.Visible;
            Canvas.SetLeft(tb, Math.Round(x)); Canvas.SetTop(tb, Math.Round((H - tb.FontSize * 1.2) / 2 + Math.Sin(x * 0.018 + t * 3.2) * 7));
            brush[i].Color = Cycle(x / 700.0 - t * 0.125);
        }
    }
}
'@
}

$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="VML - Simple mods" Width="1120" Height="760" MinWidth="720" MinHeight="520" WindowStartupLocation="CenterScreen" ResizeMode="CanResize"
        Background="#0D0D11" Foreground="#E9EBEE" FontFamily="Segoe UI" FontSize="13" UseLayoutRounding="True">
  <Window.Resources>
    <SolidColorBrush x:Key="Line" Color="#26FFFFFF"/>
    <SolidColorBrush x:Key="Dim" Color="#8C939C"/>
    <SolidColorBrush x:Key="Pink" Color="#FF2BD6"/>
    <SolidColorBrush x:Key="Panel" Color="#15151B"/>
    <Style TargetType="Button">
      <Setter Property="Foreground" Value="#E9EBEE"/>
      <Setter Property="Background" Value="#1C1C24"/>
      <Setter Property="BorderBrush" Value="{StaticResource Line}"/>
      <Setter Property="Padding" Value="14,7"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="Button">
            <Border x:Name="b" Background="{TemplateBinding Background}" BorderBrush="{TemplateBinding BorderBrush}" BorderThickness="1" Padding="{TemplateBinding Padding}">
              <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="BorderBrush" Value="#99FFFFFF"/></Trigger>
              <Trigger Property="IsEnabled" Value="False"><Setter Property="Opacity" Value="0.35"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <Style x:Key="Primary" TargetType="Button" BasedOn="{StaticResource {x:Type Button}}">
      <Setter Property="Background" Value="#FF2BD6"/>
      <Setter Property="Foreground" Value="#0D0D11"/>
      <Setter Property="BorderBrush" Value="#FF2BD6"/>
      <Setter Property="FontWeight" Value="Bold"/>
    </Style>
    <Style x:Key="Switch" TargetType="CheckBox">
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="CheckBox">
            <Grid Width="44" Height="22" Background="Transparent">
              <Border x:Name="track" CornerRadius="11" Background="#2A2A33" BorderBrush="{StaticResource Line}" BorderThickness="1"/>
              <Ellipse x:Name="knob" Width="16" Height="16" Fill="#8C939C" HorizontalAlignment="Left" Margin="3,0,0,0"/>
            </Grid>
            <ControlTemplate.Triggers>
              <Trigger Property="IsChecked" Value="True">
                <Setter TargetName="track" Property="Background" Value="#E9EBEE"/>
                <Setter TargetName="knob" Property="Fill" Value="#0D0D11"/>
                <Setter TargetName="knob" Property="HorizontalAlignment" Value="Right"/>
                <Setter TargetName="knob" Property="Margin" Value="0,0,3,0"/>
              </Trigger>
              <Trigger Property="IsEnabled" Value="False"><Setter Property="Opacity" Value="0.35"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <ControlTemplate x:Key="ComboToggle" TargetType="ToggleButton">
      <Border x:Name="b" Background="#1C1C24" BorderBrush="{StaticResource Line}" BorderThickness="1">
        <Path HorizontalAlignment="Right" VerticalAlignment="Center" Margin="0,0,10,0" Fill="#C8CDD3" Data="M0,0 L8,0 L4,5 Z"/>
      </Border>
      <ControlTemplate.Triggers>
        <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="BorderBrush" Value="#99FFFFFF"/></Trigger>
      </ControlTemplate.Triggers>
    </ControlTemplate>
    <Style TargetType="ComboBox">
      <Setter Property="Foreground" Value="#E9EBEE"/>
      <Setter Property="Height" Value="28"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="ComboBox">
            <Grid>
              <ToggleButton Template="{StaticResource ComboToggle}" Focusable="False" ClickMode="Press"
                            IsChecked="{Binding IsDropDownOpen, Mode=TwoWay, RelativeSource={RelativeSource TemplatedParent}}"/>
              <ContentPresenter IsHitTestVisible="False" Margin="10,0,26,0" VerticalAlignment="Center" HorizontalAlignment="Left"
                                Content="{TemplateBinding SelectionBoxItem}" ContentTemplate="{TemplateBinding SelectionBoxItemTemplate}"/>
              <Popup IsOpen="{TemplateBinding IsDropDownOpen}" Placement="Bottom" AllowsTransparency="True" Focusable="False" PopupAnimation="Fade">
                <Border Background="#17171D" BorderBrush="#55FFFFFF" BorderThickness="1" MinWidth="{TemplateBinding ActualWidth}" MaxHeight="320">
                  <ScrollViewer><StackPanel IsItemsHost="True"/></ScrollViewer>
                </Border>
              </Popup>
            </Grid>
            <ControlTemplate.Triggers>
              <Trigger Property="IsEnabled" Value="False"><Setter Property="Opacity" Value="0.35"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <Style TargetType="ComboBoxItem">
      <Setter Property="Foreground" Value="#E9EBEE"/>
      <Setter Property="Padding" Value="10,6"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="ComboBoxItem">
            <Border x:Name="b" Background="Transparent" Padding="{TemplateBinding Padding}"><ContentPresenter/></Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsHighlighted" Value="True"><Setter TargetName="b" Property="Background" Value="#2A2A33"/></Trigger>
              <Trigger Property="IsSelected" Value="True"><Setter TargetName="b" Property="Background" Value="#33FF2BD6"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <Style TargetType="Expander">
      <Setter Property="Foreground" Value="#E9EBEE"/>
      <Setter Property="Margin" Value="0,0,0,6"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="Expander">
            <Border Background="{StaticResource Panel}" BorderBrush="{StaticResource Line}" BorderThickness="1">
              <DockPanel>
                <ToggleButton DockPanel.Dock="Top" IsChecked="{Binding IsExpanded, Mode=TwoWay, RelativeSource={RelativeSource TemplatedParent}}" Cursor="Hand">
                  <ToggleButton.Template>
                    <ControlTemplate TargetType="ToggleButton">
                      <Border Background="Transparent" Padding="14,9">
                        <DockPanel>
                          <Path x:Name="arrow" DockPanel.Dock="Right" VerticalAlignment="Center" Fill="#8C939C" Data="M0,0 L10,0 L5,6 Z"/>
                          <ContentPresenter Content="{Binding Header, RelativeSource={RelativeSource AncestorType=Expander}}"/>
                        </DockPanel>
                      </Border>
                      <ControlTemplate.Triggers>
                        <Trigger Property="IsChecked" Value="True"><Setter TargetName="arrow" Property="Data" Value="M0,6 L10,6 L5,0 Z"/></Trigger>
                      </ControlTemplate.Triggers>
                    </ControlTemplate>
                  </ToggleButton.Template>
                </ToggleButton>
                <ContentPresenter x:Name="body" Visibility="Collapsed" Margin="14,0,14,10"/>
              </DockPanel>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsExpanded" Value="True"><Setter TargetName="body" Property="Visibility" Value="Visible"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <Style TargetType="ToolTip">
      <Setter Property="Background" Value="#17171D"/>
      <Setter Property="Foreground" Value="#E9EBEE"/>
      <Setter Property="BorderBrush" Value="#55FFFFFF"/>
      <Setter Property="MaxWidth" Value="420"/>
      <Setter Property="Padding" Value="10,8"/>
    </Style>
  </Window.Resources>
  <Grid Margin="22,18,22,16">
    <Grid.RowDefinitions>
      <RowDefinition Height="Auto"/>
      <RowDefinition Height="Auto"/>
      <RowDefinition Height="5*" MinHeight="200"/>
      <RowDefinition Height="Auto"/>
      <RowDefinition x:Name="LogRow" Height="*" MinHeight="70"/>
      <RowDefinition Height="Auto"/>
    </Grid.RowDefinitions>
    <!-- the season: what's behind the window (the summer night sky) and what falls over it (see SeasonFx) -->
    <Canvas x:Name="FxBack" Grid.RowSpan="6" Margin="-22,-18,-22,-16" IsHitTestVisible="False" ClipToBounds="True"/>
    <Grid Grid.Row="0" Margin="0,0,0,12">
      <Grid.RowDefinitions>
        <RowDefinition Height="Auto"/>
        <RowDefinition Height="Auto"/>
      </Grid.RowDefinitions>
      <DockPanel Grid.Row="0">
        <StackPanel x:Name="HeadButtons" DockPanel.Dock="Right" Orientation="Horizontal" VerticalAlignment="Center" Visibility="Hidden">
          <Button x:Name="BtnMusic" Margin="0,0,8,0"/>
          <ComboBox x:Name="Looks" Width="130" Margin="0,0,8,0" VerticalAlignment="Center"/>
          <Button x:Name="BtnRefresh" Margin="0,0,8,0" Content="Refresh"/>
          <Button x:Name="BtnText"/>
        </StackPanel>
        <DockPanel VerticalAlignment="Center" LastChildFill="True">
          <!-- /// ViBECHECK /// with www.vibecheckcarclub.net under it, stretched to the same width -->
          <Grid DockPanel.Dock="Left" VerticalAlignment="Center" Margin="45,0,0,28">
            <Grid.RowDefinitions>
              <RowDefinition Height="Auto"/>
              <RowDefinition Height="Auto"/>
            </Grid.RowDefinitions>
            <!-- the club sign's marquee: dim bulbs all the way round, a lit run hopping from bulb to bulb -->
            <Rectangle x:Name="MarqueeDim" Grid.RowSpan="2" Margin="-11,-6,-11,-4" RadiusX="5" RadiusY="5" Stroke="#4DFF2BD6" StrokeThickness="2.2" StrokeDashArray="0 2.6" StrokeDashCap="Round" IsHitTestVisible="False"/>
            <Rectangle x:Name="Marquee" Grid.RowSpan="2" Margin="-11,-6,-11,-4" RadiusX="5" RadiusY="5" Stroke="#FFE3F9" StrokeThickness="2.2" StrokeDashArray="0 10.4" StrokeDashCap="Round" IsHitTestVisible="False">
              <Rectangle.Effect><DropShadowEffect Color="#FF2BD6" BlurRadius="7" ShadowDepth="0" Opacity="1"/></Rectangle.Effect>
            </Rectangle>
            <StackPanel x:Name="TitleRow" Orientation="Horizontal" HorizontalAlignment="Left">
              <TextBlock Text="///" FontSize="34" FontWeight="Black" FontStyle="Italic" Foreground="#FF2BD6" Margin="0,0,10,0"/>
              <TextBlock x:Name="TitleWord" Text="ViBECHECK" FontSize="34" FontWeight="Black" FontStyle="Italic" Foreground="#FFFFFF"/>
              <TextBlock Text="///" FontSize="34" FontWeight="Black" FontStyle="Italic" Foreground="#FF2BD6" Margin="10,0,0,0"/>
            </StackPanel>
            <UniformGrid x:Name="SiteRow" Grid.Row="1" Rows="1" HorizontalAlignment="Left" Margin="0,-1,0,0">
              <TextBlock Text="w" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="w" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="w" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="." HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="v" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="i" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="b" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="e" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="c" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="h" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="e" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="c" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="k" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="c" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="a" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="r" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="c" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="l" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="u" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="b" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="." HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="n" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="e" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
              <TextBlock Text="t" HorizontalAlignment="Center" FontSize="11" FontWeight="SemiBold" Foreground="{StaticResource Dim}"/>
            </UniformGrid>
            <Canvas Grid.RowSpan="2" Panel.ZIndex="1" Width="0" Height="0" HorizontalAlignment="Left" VerticalAlignment="Top" IsHitTestVisible="False">
              <Image x:Name="Bunny" Canvas.Left="-39" Canvas.Top="-14" Width="79" Height="90" Stretch="Uniform" Visibility="Collapsed"/>
              <Image x:Name="BunnyLeft" Canvas.Left="182" Canvas.Top="7" Width="154" Height="77" Stretch="Uniform" Visibility="Collapsed"/>
            </Canvas>
          </Grid>
          <TextBlock x:Name="Sub" Visibility="Collapsed"/>
          <Viewbox Margin="22,0,8,0" MaxWidth="430" MaxHeight="66" Stretch="Uniform" IsHitTestVisible="False">
            <TextBlock x:Name="BusyWord" FontFamily="Consolas" FontSize="8" LineHeight="8" LineStackingStrategy="BlockLineHeight" Foreground="{StaticResource Dim}"/>
          </Viewbox>
        </DockPanel>
      </DockPanel>
      <!-- label + dropdown pairs; they wrap as pairs when the window is narrow -->
      <WrapPanel x:Name="SettingsRow" Grid.Row="1" Orientation="Horizontal" Margin="0,12,0,-6" Visibility="Hidden">
        <StackPanel Orientation="Horizontal" Margin="0,0,16,6">
          <TextBlock x:Name="ScreenLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
          <ComboBox x:Name="Screen" Width="140"/>
        </StackPanel>
        <StackPanel Orientation="Horizontal" Margin="0,0,16,6">
          <TextBlock x:Name="UiScaleLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
          <ComboBox x:Name="UiScale" Width="70"/>
        </StackPanel>
        <StackPanel Orientation="Horizontal" Margin="0,0,16,6">
          <TextBlock x:Name="AngleLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
          <ComboBox x:Name="Angle" Width="110"/>
        </StackPanel>
        <StackPanel Orientation="Horizontal" Margin="0,0,16,6">
          <TextBlock x:Name="RoadsLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
          <ComboBox x:Name="Roads" Width="90"/>
        </StackPanel>
        <StackPanel Orientation="Horizontal" Margin="0,0,16,6">
          <TextBlock x:Name="MarkerLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
          <ComboBox x:Name="Marker" Width="130"/>
        </StackPanel>
        <StackPanel Orientation="Horizontal" Margin="0,0,16,6">
          <TextBlock x:Name="LayoutLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0" Visibility="Collapsed"/>
          <ComboBox x:Name="Layout" Width="100" Visibility="Collapsed"/>
        </StackPanel>
        <StackPanel Orientation="Horizontal" Margin="0,0,16,6">
          <TextBlock x:Name="CompassLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
          <ComboBox x:Name="Compass" Width="120"/>
        </StackPanel>
        <StackPanel Orientation="Horizontal" Margin="0,0,16,6">
          <TextBlock x:Name="ArrowSizeLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
          <ComboBox x:Name="ArrowSize" Width="140"/>
        </StackPanel>
        <StackPanel Orientation="Horizontal" Margin="0,0,16,6">
          <TextBlock x:Name="NightLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
          <ComboBox x:Name="Night" Width="110"/>
        </StackPanel>
        <StackPanel Orientation="Horizontal" Margin="0,0,16,6">
          <TextBlock x:Name="WheelspinLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
          <ComboBox x:Name="Wheelspin" Width="150"/>
        </StackPanel>
        <!-- the window's season: just the look, it changes on the spot (no Apply) -->
        <StackPanel Orientation="Horizontal" Margin="0,0,0,6">
          <TextBlock x:Name="SeasonLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
          <ComboBox x:Name="Season" Width="96"/>
        </StackPanel>
      </WrapPanel>
    </Grid>
    <Border x:Name="Banner" Grid.Row="1" Background="#33FF2A2A" BorderBrush="#99FF2A2A" BorderThickness="1" Padding="12,8" Margin="0,0,0,10" Visibility="Collapsed">
      <TextBlock x:Name="BannerText" TextWrapping="Wrap"/>
    </Border>
    <!-- the list and the buttons share the top; drag the bar under the buttons to give the log more or less room -->
    <Grid Grid.Row="2">
      <Grid.RowDefinitions>
        <RowDefinition Height="*"/>
        <RowDefinition Height="Auto"/>
      </Grid.RowDefinitions>
      <Grid Grid.Row="0">
        <ScrollViewer x:Name="LegacyList" VerticalScrollBarVisibility="Auto"><StackPanel x:Name="Sections"/></ScrollViewer>
        <TabControl x:Name="MainTabs" Visibility="Collapsed" Background="#15151B" BorderBrush="{StaticResource Line}" Padding="0">
          <TabControl.Resources>
            <Style TargetType="TabItem">
              <Setter Property="Foreground" Value="#B6BDCA"/>
              <Setter Property="Template">
                <Setter.Value>
                  <ControlTemplate TargetType="TabItem">
                    <Border x:Name="TabFrame" Background="#191920" BorderBrush="{StaticResource Line}" BorderThickness="0,0,0,2" Padding="16,9" Margin="0,0,3,0">
                      <ContentPresenter ContentSource="Header" RecognizesAccessKey="True"/>
                    </Border>
                    <ControlTemplate.Triggers>
                      <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="TabFrame" Property="Background" Value="#252530"/></Trigger>
                      <Trigger Property="IsSelected" Value="True">
                        <Setter Property="Foreground" Value="#FFFFFF"/>
                        <Setter TargetName="TabFrame" Property="BorderBrush" Value="{StaticResource Pink}"/>
                      </Trigger>
                    </ControlTemplate.Triggers>
                  </ControlTemplate>
                </Setter.Value>
              </Setter>
            </Style>
          </TabControl.Resources>
          <TabItem x:Name="BaseTab" Header="_Game mods">
            <ScrollViewer VerticalScrollBarVisibility="Auto"><StackPanel x:Name="BaseRows" Margin="16,10"/></ScrollViewer>
          </TabItem>
          <TabItem x:Name="OptionsTab" Header="_Customization">
            <ScrollViewer VerticalScrollBarVisibility="Auto"><StackPanel x:Name="OptionRows" Margin="16,10"/></ScrollViewer>
          </TabItem>
          <TabItem x:Name="ToolsTab" Header="_Tools">
            <ScrollViewer VerticalScrollBarVisibility="Auto"><StackPanel x:Name="ToolsPage" Margin="16,12"/></ScrollViewer>
          </TabItem>
        </TabControl>
        <StackPanel HorizontalAlignment="Center" VerticalAlignment="Center" IsHitTestVisible="False">
          <StackPanel x:Name="Busy" Orientation="Horizontal" HorizontalAlignment="Center"/>
                    <TextBlock x:Name="BusyStep" HorizontalAlignment="Center" Margin="12,8,12,0" FontSize="12.5" Foreground="#00D1C1" MaxWidth="520" TextTrimming="CharacterEllipsis" Visibility="Collapsed"/>
                    <TextBlock x:Name="BusyHint" HorizontalAlignment="Center" Margin="12,12,12,0" Foreground="#AEB6C6" FontSize="13" MaxWidth="420" TextWrapping="Wrap" TextAlignment="Center" Visibility="Collapsed"/>
                    <TextBlock x:Name="BusyVer" HorizontalAlignment="Center" Margin="0,6,0,0" FontFamily="Consolas" FontSize="10.5" Foreground="#6E7685" Visibility="Collapsed"/>
        </StackPanel>
        <Button x:Name="BtnNoMusic" Style="{StaticResource Primary}" HorizontalAlignment="Center" VerticalAlignment="Center" Margin="0,120,0,0" Visibility="Collapsed"/>
      </Grid>
      <DockPanel x:Name="ApplyFooter" Grid.Row="1" Margin="0,10,0,4">
        <Button x:Name="BtnApply" DockPanel.Dock="Right" Style="{StaticResource Primary}" MinWidth="170" VerticalAlignment="Top"/>
        <WrapPanel x:Name="ToolButtons" Orientation="Horizontal">
          <ComboBox x:Name="Profiles" Width="210" Margin="0,0,8,6"/>
          <Button x:Name="BtnSaveProfile" Margin="0,0,8,6" IsEnabled="False"/>
          <Button x:Name="BtnFix" Margin="0,0,8,6"/>
          <Button x:Name="BtnRemoveAll" Margin="0,0,8,6"/>
          <Button x:Name="BtnCredits" Margin="0,0,8,6"/>
          <StackPanel Orientation="Horizontal" Margin="8,0,8,6">
            <TextBlock x:Name="PreviewLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
            <CheckBox x:Name="PreviewToggle" Style="{StaticResource Switch}" VerticalAlignment="Center"/>
          </StackPanel>
        </WrapPanel>
      </DockPanel>
    </Grid>
    <GridSplitter x:Name="LogSplitter" Grid.Row="3" Height="10" HorizontalAlignment="Stretch" VerticalAlignment="Center" ResizeBehavior="PreviousAndNext"
                  ResizeDirection="Rows" Background="Transparent" Cursor="SizeNS" ToolTip="Drag to resize the log" Focusable="False">
      <GridSplitter.Template>
        <ControlTemplate TargetType="GridSplitter">
          <Border Background="Transparent">
            <Border Width="48" Height="3" CornerRadius="1.5" Background="#40FFFFFF" HorizontalAlignment="Center" VerticalAlignment="Center"/>
          </Border>
        </ControlTemplate>
      </GridSplitter.Template>
    </GridSplitter>
    <ContentControl x:Name="HudHolder" Grid.Row="0" Visibility="Collapsed">
      <Border x:Name="HudOptions" BorderBrush="{StaticResource Line}" BorderThickness="0,1,0,0" Margin="0,6,0,2" Padding="22,8,0,0">
        <WrapPanel>
          <TextBlock x:Name="HudOptionsLabel" Foreground="#E9EBEE" FontWeight="SemiBold" VerticalAlignment="Center" Margin="0,0,16,6"/>
            <StackPanel Orientation="Horizontal" Margin="8,0,8,6">
              <TextBlock x:Name="FxLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
              <ComboBox x:Name="Fx" Width="110" Margin="0,0,14,0"/>
              <TextBlock x:Name="FxLevelLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
              <Slider x:Name="FxLevel" Width="120" Minimum="0" Maximum="100" TickFrequency="10" IsSnapToTickEnabled="True" VerticalAlignment="Center" Margin="0,0,6,0"/>
              <TextBlock x:Name="FxLevelValue" Foreground="{StaticResource Dim}" VerticalAlignment="Center" MinWidth="36"/>
            </StackPanel>
            <StackPanel Orientation="Horizontal" Margin="8,0,8,6">
              <TextBlock x:Name="EventLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
              <ComboBox x:Name="EventScore" Width="190"/>
            </StackPanel>
        </WrapPanel>
      </Border>
    </ContentControl>
    <Border x:Name="LogPanel" Grid.Row="4" Background="#0A0A0D" BorderBrush="{StaticResource Line}" BorderThickness="1">
      <Grid>
        <TextBox x:Name="Log" Background="Transparent" Foreground="#E9EBEE" BorderThickness="0" IsReadOnly="True" FontFamily="Consolas" FontSize="13"
                 VerticalScrollBarVisibility="Auto" TextWrapping="Wrap" HorizontalScrollBarVisibility="Disabled" Padding="10,8"/>
        <!-- what the log turns into when a job goes through: violet to teal, shrinks to fit a narrow window -->
        <Viewbox x:Name="DoneArt" Visibility="Collapsed" Stretch="Uniform" StretchDirection="DownOnly" Margin="12,8" IsHitTestVisible="False">
          <TextBlock x:Name="DoneArtText" FontFamily="Consolas" FontSize="13" LineHeight="14" LineStackingStrategy="BlockLineHeight">
            <TextBlock.Foreground>
              <LinearGradientBrush StartPoint="0,0" EndPoint="1,0">
                <GradientStop Color="#A66BFF" Offset="0"/>
                <GradientStop Color="#00D1C1" Offset="1"/>
              </LinearGradientBrush>
            </TextBlock.Foreground>
          </TextBlock>
        </Viewbox>
      </Grid>
    </Border>
    <!-- the "it's done" card: pops up in the middle of the window when a job finishes (Show-Toast); on success the
         window dims behind it until the click that closes it -->
    <!-- VML's sine scroller along the bottom (the old trainer's), off in VML-Seasons -->
    <StackPanel Grid.Row="5" Margin="-22,6,-22,-12" IsHitTestVisible="False">
      <Canvas x:Name="LoaderScrollCanvas" Height="42" ClipToBounds="True"/>
      <Canvas x:Name="ScrollCanvas" Height="40" ClipToBounds="True"/>
    </StackPanel>
    <Canvas x:Name="FxFront" Grid.RowSpan="6" Margin="-22,-18,-22,-16" IsHitTestVisible="False" ClipToBounds="True"/>
    <Border x:Name="DoneShade" Grid.RowSpan="6" Margin="-22,-18,-22,-16" Background="#B3000000" Opacity="0" IsHitTestVisible="False"/>
    <Grid x:Name="Toast" Grid.RowSpan="6" HorizontalAlignment="Center" VerticalAlignment="Center" IsHitTestVisible="False" Opacity="0" RenderTransformOrigin="0.5,0.5">
      <Grid.RenderTransform><ScaleTransform ScaleX="1" ScaleY="1"/></Grid.RenderTransform>
      <Canvas x:Name="ToastSparks" HorizontalAlignment="Center" VerticalAlignment="Center" Width="0" Height="0"/>
      <Border x:Name="ToastCard" Background="#F2000000" BorderBrush="#FF2BD6" BorderThickness="2" CornerRadius="4" Padding="34,10,34,12">
        <Border.Effect><DropShadowEffect Color="#FF2BD6" BlurRadius="26" ShadowDepth="0" Opacity="0.9"/></Border.Effect>
        <Grid ClipToBounds="True">
          <StackPanel HorizontalAlignment="Center">
            <TextBlock x:Name="ToastText" FontSize="30" FontWeight="Black" FontStyle="Italic" Foreground="#FFFFFF" HorizontalAlignment="Center"/>
            <TextBlock x:Name="ToastSub" Foreground="#B3FFFFFF" FontSize="12" HorizontalAlignment="Center" TextTrimming="CharacterEllipsis" MaxWidth="420"/>
            <TextBlock x:Name="ToastHint" Foreground="#FFFFFF" FontSize="13" FontWeight="SemiBold" HorizontalAlignment="Center" Margin="0,8,0,0" Visibility="Collapsed"/>
          </StackPanel>
          <Rectangle x:Name="ToastShine" Width="46" HorizontalAlignment="Left" Margin="-60,-20,0,-20" RenderTransformOrigin="0.5,0.5">
            <Rectangle.Fill>
              <LinearGradientBrush StartPoint="0,0" EndPoint="1,0">
                <GradientStop Color="#00FFFFFF" Offset="0"/>
                <GradientStop Color="#99FFFFFF" Offset="0.5"/>
                <GradientStop Color="#00FFFFFF" Offset="1"/>
              </LinearGradientBrush>
            </Rectangle.Fill>
            <Rectangle.RenderTransform>
              <TransformGroup><SkewTransform AngleX="-20"/><TranslateTransform X="0"/></TransformGroup>
            </Rectangle.RenderTransform>
          </Rectangle>
        </Grid>
      </Border>
    </Grid>
  </Grid>
</Window>
'@

$win = [Windows.Markup.XamlReader]::Parse($xaml)
# never taller or wider than the screen it opens on (minus the taskbar), or small or scaled screens push the
# buttons off the bottom. The window resizes, and the list and the log share whatever room there is.
$work = [Windows.SystemParameters]::WorkArea
$win.Height = [Math]::Max($win.MinHeight, [Math]::Min($win.Height, $work.Height - 24))
$win.Width = [Math]::Max($win.MinWidth, [Math]::Min($win.Width, $work.Width - 24))
$ui = @{}
foreach ($n in 'PreviewLabel', 'PreviewToggle', 'HudHolder', 'HudOptions', 'HudOptionsLabel', 'EventLabel', 'EventScore', 'Fx', 'FxLabel', 'FxLevel', 'FxLevelLabel', 'FxLevelValue', 'Angle', 'AngleLabel', 'Roads', 'RoadsLabel', 'Marker', 'MarkerLabel', 'Layout', 'LayoutLabel', 'Night', 'NightLabel', 'Screen', 'ScreenLabel', 'UiScale', 'UiScaleLabel', 'BtnRefresh', 'Looks', 'BtnMusic', 'BtnNoMusic', 'BtnText', 'Sub', 'Banner', 'BannerText', 'Sections', 'Busy', 'BtnApply', 'Profiles', 'BtnSaveProfile', 'BtnFix', 'BtnRemoveAll', 'Log', 'Toast', 'ToastSparks', 'ToastCard', 'ToastText', 'ToastSub', 'ToastHint', 'DoneShade', 'DoneArt', 'DoneArtText', 'BusyHint', 'BusyVer', 'BusyStep', 'BusyWord', 'ToastShine', 'TitleRow', 'SiteRow', 'HeadButtons', 'SettingsRow', 'Bunny', 'BunnyLeft', 'Marquee', 'TitleWord', 'MarqueeDim', 'FxBack', 'FxFront', 'Season', 'SeasonLabel', 'Compass', 'CompassLabel', 'ArrowSize', 'ArrowSizeLabel', 'Wheelspin', 'WheelspinLabel', 'BtnCredits', 'ScrollCanvas', 'LoaderScrollCanvas', 'LegacyList', 'MainTabs', 'BaseTab', 'OptionsTab', 'ToolsTab', 'BaseRows', 'OptionRows', 'ToolsPage', 'ToolButtons', 'ApplyFooter', 'LogRow', 'LogSplitter', 'LogPanel') { $ui[$n] = $win.FindName($n) }
# The two existing VIBUNNY poses frame the header sign.
$script:BunnyPoses = @()
foreach ($entry in @(@('lie_art', $ui.BunnyLeft), @('kneel_wink_art', $ui.Bunny))) {
    $directory = Join-Path (Join-Path $PSScriptRoot 'vibunny') $entry[0]
    $frames = New-Object 'System.Collections.Generic.List[Windows.Media.Imaging.BitmapSource]'
    if (Test-Path -LiteralPath $directory) {
        foreach ($file in (Get-ChildItem -LiteralPath $directory -Filter '*.png' | Sort-Object Name)) {
            try {
                $bitmap = New-Object Windows.Media.Imaging.BitmapImage
                $bitmap.BeginInit(); $bitmap.UriSource = New-Object Uri $file.FullName
                $bitmap.CacheOption = 'OnLoad'; $bitmap.EndInit(); $bitmap.Freeze()
                $frames.Add($bitmap)
            } catch { }
        }
    }
    if ($frames.Count) {
        $target = $entry[1]
        [Windows.Media.RenderOptions]::SetBitmapScalingMode($target, 'HighQuality')
        $target.Source = $frames[0]; $target.Visibility = 'Visible'
        $script:BunnyPoses += @{ Target = $target; Frames = $frames.ToArray() }
    }
}
function Set-BunnyFrame([double]$Seconds) {
    if (-not $script:BunnyPoses.Count) { return }
    $slotLength = 5.0
    $slot = [int][Math]::Floor($Seconds / $slotLength)
    $local = $Seconds - $slot * $slotLength
    $active = $slot % $script:BunnyPoses.Count
    $opacity = [Math]::Min(1.0, [Math]::Min($local / 0.5, ($slotLength - $local) / 0.5))
    for ($index = 0; $index -lt $script:BunnyPoses.Count; $index++) {
        $pose = $script:BunnyPoses[$index]
        $pose.Target.Opacity = if ($index -eq $active) { [Math]::Max(0.0, $opacity) } else { 0.0 }
        if ($index -eq $active) {
            $frame = [int][Math]::Floor($Seconds * 12) % $pose.Frames.Length
            if ($pose.Target.Source -ne $pose.Frames[$frame]) { $pose.Target.Source = $pose.Frames[$frame] }
        }
    }
}
if ($script:BunnyPoses.Count) {
    Set-BunnyFrame 0.5
    if (-not ($SelfTestPng -or $TestKeys)) {
        $script:BunnyClock = [Diagnostics.Stopwatch]::StartNew()
        $script:BunnyTimer = New-Object Windows.Threading.DispatcherTimer
        $script:BunnyTimer.Interval = [TimeSpan]::FromMilliseconds(40)
        $script:BunnyTimer.Add_Tick({ Set-BunnyFrame $script:BunnyClock.Elapsed.TotalSeconds })
        $script:BunnyTimer.Start()
    }
}
# ---- the club site's sign, in the header: marquee bulbs, a letter that blinks out now and then, and a word of the
# line next to it that scrambles into katakana and back ----
# each letter of ViBECHECK gets its own brush so one can flicker on its own
$script:TitleInk = @()
$vbWord = $ui.TitleWord.Text; $ui.TitleWord.Text = ''
foreach ($vbCh in $vbWord.ToCharArray()) {
    $vbInk = New-Object Windows.Media.SolidColorBrush ([Windows.Media.Colors]::White)
    $vbRun = New-Object Windows.Documents.Run ([string]$vbCh); $vbRun.Foreground = $vbInk
    [void]$ui.TitleWord.Inlines.Add($vbRun); $script:TitleInk += $vbInk
}
$script:SignRnd = New-Object Random 23
function Start-Flicker([int]$i) {   # a dying neon tube: off, on, off for a beat, back on
    $k = New-Object Windows.Media.Animation.DoubleAnimationUsingKeyFrames
    foreach ($f in @(@(0, 0.12), @(0.05, 1), @(0.11, 0.12), @(0.28, 0.12), @(0.33, 1), @(0.4, 0.3), @(0.44, 1))) {
        [void]$k.KeyFrames.Add((New-Object Windows.Media.Animation.DiscreteDoubleKeyFrame $f[1], ([Windows.Media.Animation.KeyTime]::FromTimeSpan([TimeSpan]::FromSeconds($f[0])))))
    }
    $script:TitleInk[$i].BeginAnimation([Windows.Media.Brush]::OpacityProperty, $k)
}
# the scramble: letters turn into katakana left to right, then come back left to right (Step 0..Len+10)
function Get-Scramble([string]$Text, [int]$At, [int]$Len, [int]$Step) {
    $c = $Text.ToCharArray()
    for ($j = 0; $j -lt $Len; $j++) { if ($Step -ge $j -and $Step -lt 10 + $j) { $c[$At + $j] = [char](0x30A2 + $script:SignRnd.Next(0, 0x51)) } }
    -join $c
}
$script:Scr = @{ Base = $null; Set = $null; At = 0; Len = 0; Step = 0 }
function Start-Scramble {
    $t = [string]$ui.Sub.Text
    $words = @([regex]::Matches($t, '[A-Za-z]{3,}'))
    if (-not $words.Count) { return }
    $w = $words[$script:SignRnd.Next(0, $words.Count)]
    $script:Scr.Base = $t; $script:Scr.Set = $t; $script:Scr.At = $w.Index; $script:Scr.Len = $w.Length; $script:Scr.Step = 0
    $script:ScrTimer.Start()
}
if (-not ($SelfTestPng -or $TestKeys)) {
    # the lit bulbs hop one bulb on every 0.15 s (the dash pattern is a lit bulb then three dark ones)
    $mq = New-Object Windows.Media.Animation.DoubleAnimationUsingKeyFrames
    for ($q = 0; $q -lt 4; $q++) { [void]$mq.KeyFrames.Add((New-Object Windows.Media.Animation.DiscreteDoubleKeyFrame (-2.6 * $q), ([Windows.Media.Animation.KeyTime]::FromTimeSpan([TimeSpan]::FromSeconds(0.15 * $q))))) }
    $mq.Duration = New-Object Windows.Duration ([TimeSpan]::FromSeconds(0.6)); $mq.RepeatBehavior = [Windows.Media.Animation.RepeatBehavior]::Forever
    $ui.Marquee.BeginAnimation([Windows.Shapes.Shape]::StrokeDashOffsetProperty, $mq)
    $script:ScrTimer = New-Object Windows.Threading.DispatcherTimer
    $script:ScrTimer.Interval = [TimeSpan]::FromMilliseconds(45)
    $script:ScrTimer.Add_Tick({
        $z = $script:Scr
        if ([string]$ui.Sub.Text -ne $z.Set) { $script:ScrTimer.Stop(); return }   # new text came in: it wins
        $z.Step++
        $z.Set = if ($z.Step -ge $z.Len + 10) { $z.Base } else { Get-Scramble $z.Base $z.At $z.Len $z.Step }
        $ui.Sub.Text = $z.Set
        if ($z.Step -ge $z.Len + 10) { $script:ScrTimer.Stop() }
    })
    # every few seconds one or the other: a letter flickers (more often), or a word scrambles
    $script:SignTimer = New-Object Windows.Threading.DispatcherTimer
    $script:SignTimer.Interval = [TimeSpan]::FromSeconds(4)
    $script:SignTimer.Add_Tick({
        if ($script:SignRnd.Next(0, 3) -eq 0) { if (-not $script:ScrTimer.IsEnabled) { Start-Scramble } }
        else { Start-Flicker ($script:SignRnd.Next(0, $script:TitleInk.Count)) }
        $script:SignTimer.Interval = [TimeSpan]::FromSeconds(3 + $script:SignRnd.NextDouble() * 4)
    })
    $script:SignTimer.Start()
}
# ---- the season: four looks for this window, each with its own particles and accent colour ----
# winter = snow and frost, autumn = falling leaves, spring = a shower with blossom, summer = fireworks over a night sky.
# Your pick is kept in backups\vml_season.txt; with none, it follows the calendar.
$SeasonFile = Join-Path (Split-Path $PSScriptRoot -Parent) 'backups\vml_season.txt'
$SeasonList = 'winter', 'autumn', 'spring', 'summer'
$SeasonLook = @{
    winter = @{ Accent = '#7FD8FF'; Back = '#0B0F15' }
    autumn = @{ Accent = '#FF8A2A'; Back = '#110D0B' }
    spring = @{ Accent = '#5FE3A1'; Back = '#0B100E' }
    summer = @{ Accent = '#FFC93C'; Back = '#0A0A14' }
}
function Get-SeasonPick {
    if ($Season -and $SeasonList -contains $Season) { return $Season }
    try { $v = ([IO.File]::ReadAllText($SeasonFile)).Trim(); if ($SeasonList -contains $v) { return $v } } catch { }
    $m = (Get-Date).Month
    if ($m -in 12, 1, 2) { 'winter' } elseif ($m -in 3, 4, 5) { 'spring' } elseif ($m -in 6, 7, 8) { 'summer' } else { 'autumn' }
}
$script:SeasonFx = New-Object SeasonFx $ui.FxBack, $ui.FxFront, $win.Width, $win.Height
function Set-Season([string]$Name) {
    $look = $SeasonLook[$Name]
    $acc = [Windows.Media.ColorConverter]::ConvertFromString($look.Accent)
    $script:SeasonFx.SetSeason($Name)
    if ($ui.FxFront.ActualWidth -gt 0) { $script:SeasonFx.SetSize($ui.FxFront.ActualWidth, $ui.FxFront.ActualHeight) }
    # the title's slashes and the sign's bulbs take the season's colour
    $ui.TitleRow.Children[0].Foreground = New-Object Windows.Media.SolidColorBrush $acc
    $ui.TitleRow.Children[2].Foreground = New-Object Windows.Media.SolidColorBrush $acc
    $ui.MarqueeDim.Stroke = New-Object Windows.Media.SolidColorBrush ([Windows.Media.Color]::FromArgb(0x4D, $acc.R, $acc.G, $acc.B))
    $ui.Marquee.Effect.Color = $acc
    $win.Background = New-Object Windows.Media.SolidColorBrush ([Windows.Media.ColorConverter]::ConvertFromString($look.Back))
    $script:SeasonNow = $Name
}
$ui.FxFront.Add_SizeChanged({ $script:SeasonFx.SetSize($ui.FxFront.ActualWidth, $ui.FxFront.ActualHeight) })
function Fill-Seasons {
    $S.SeasonLoading = $true
    $ui.Season.Items.Clear()
    $now = Get-SeasonPick
    foreach ($n in $SeasonList) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = T "gui_season_$n"; if ($it.Content -eq "gui_season_$n") { $it.Content = (Get-Culture).TextInfo.ToTitleCase($n) }
        $it.Tag = $n; [void]$ui.Season.Items.Add($it)
        if ($n -eq $now) { $ui.Season.SelectedItem = $it }
    }
    $ui.Season.ToolTip = T 'gui_season_tip'; $ui.SeasonLabel.ToolTip = $ui.Season.ToolTip
    $ui.SeasonLabel.Text = T 'gui_season'; if ($ui.SeasonLabel.Text -eq 'gui_season') { $ui.SeasonLabel.Text = 'Season' }
    $S.SeasonLoading = $false
}
$ui.Season.Add_SelectionChanged({
    if ($S.SeasonLoading -or -not $ui.Season.SelectedItem) { return }
    $n = [string]$ui.Season.SelectedItem.Tag
    if (-not ($SelfTestPng -or $TestKeys)) { try { New-Item -ItemType Directory -Force (Split-Path $SeasonFile) | Out-Null; [IO.File]::WriteAllText($SeasonFile, $n) } catch { } }
    Set-Season $n   # just the look: it changes on the spot, nothing to apply
})
$IsSeasons = $Look -eq 'seasons'
$Classic = $false   # the old one-list layout; every look uses the top tabs now (Seasons only adds the weather)
if ($IsSeasons) {
    $win.Title = 'VML-Seasons'
    # the season pick lives in the header now (the old settings strip is gone)
    $seasonPair = $ui.Season.Parent
    [void]$seasonPair.Parent.Children.Remove($seasonPair)
    $seasonPair.Margin = '0,0,12,0'; $seasonPair.VerticalAlignment = 'Center'
    [Windows.Controls.DockPanel]::SetDock($seasonPair, 'Right')
    $ui.HeadButtons.Parent.Children.Insert(0, $seasonPair)   # beside the title, where the head buttons were
    $ui.ScrollCanvas.Visibility = 'Collapsed'
    $ui.LoaderScrollCanvas.Visibility = 'Collapsed'
    Set-Season (Get-SeasonPick)
} else {
    $ui.Season.Visibility = 'Collapsed'; $ui.SeasonLabel.Visibility = 'Collapsed'
    $script:Scroller = New-Object SineScroller $ui.ScrollCanvas
    $script:LoaderScroller = New-Object SineScroller $ui.LoaderScrollCanvas
    $script:LoaderScroller.WarmPalette = $true
    $script:LoaderScroller.Speed = 75
}
# real glyph outlines for a TextBlock's font: advance width, the whole ink box, and the ink of the bottom 2 px
# (where an italic letter's foot sits; the layout box is off by the slant, which is what threw the header off)
function Get-Ink($tb) {
    $tf = New-Object Windows.Media.Typeface $tb.FontFamily, $tb.FontStyle, $tb.FontWeight, $tb.FontStretch
    $ft = New-Object Windows.Media.FormattedText $tb.Text, ([Globalization.CultureInfo]::InvariantCulture), ([Windows.FlowDirection]::LeftToRight), $tf, $tb.FontSize, ([Windows.Media.Brushes]::White)
    $geo = $ft.BuildGeometry((New-Object Windows.Point 0, 0))
    $all = $geo.Bounds
    $band = New-Object Windows.Media.RectangleGeometry (New-Object Windows.Rect $all.Left, ($all.Bottom - 2), $all.Width, 2)
    $foot = [Windows.Media.Geometry]::Combine($geo, $band, [Windows.Media.GeometryCombineMode]::Intersect, $null).Bounds
    @{ Advance = $ft.WidthIncludingTrailingWhitespace; Ink = $all; Foot = $foot }
}
# header: the title's feet start on the same edge as everything below it, and the site line runs exactly from the
# first slash's foot to the last one's (letters sit centred in equal slots, so solve slot width + offset for that)
$ui.TitleRow.Add_SizeChanged({
    $tk = $ui.TitleRow.Children; $sk = $ui.SiteRow.Children; $n = $sk.Count
    if ($n -lt 2 -or $tk.Count -lt 1) { return }
    try {
        $first = $tk[0]; $last = $tk[$tk.Count - 1]
        $o = New-Object Windows.Point 0, 0
        $fa = Get-Ink $first; $la = Get-Ink $last
        $shift = -($first.TranslatePoint($o, $ui.TitleRow).X + $fa.Foot.Left)
        $ui.TitleRow.Margin = New-Object Windows.Thickness $shift, 0, 0, 0
        $x1 = $shift + $last.TranslatePoint($o, $ui.TitleRow).X + $la.Foot.Right
        $a = Get-Ink $sk[0]; $z = Get-Ink $sk[$n - 1]
        $c = ($x1 - ($a.Advance - $z.Advance) / 2 - $z.Ink.Right + $a.Ink.Left) / ($n - 1)
        $ui.SiteRow.Width = $c * $n
        $ui.SiteRow.Margin = New-Object Windows.Thickness (-($c - $a.Advance) / 2 - $a.Ink.Left), -1, 0, 0
    } catch { }
})
$icon = Join-Path $Root 'tools\launcher\vibecheck.ico'   # tracked (the 256 px png is a local build output)
if (Test-Path -LiteralPath $icon) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$icon) } catch { } }

# the engine every installer window shares (jobs, data rules, apply, profiles, loading bar, previews); VML keeps its
# darker off-dots, smooth animations and its short title bar
$VmlName = 'vml'
$StateOffColour = '#3A3F46'
$LinearAnims = $true
$KeepTitle = $true
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
$S.Expanded = $null; $S.Controls = @(); $S.ScreenLoading = $false

function Add-Log([string]$Line) {
    Show-DoneArt $false   # anything new to say brings the log back
    $ui.Log.AppendText($Line + [Environment]::NewLine)
    $ui.Log.ScrollToEnd()
}

function Show-DoneArt([bool]$On) {
    if (-not $ui.DoneArt) { return }
    if ($On) {
        $acc = if ($script:SeasonNow) { $SeasonLook[$script:SeasonNow].Accent } else { '#FF2BD6' }
        $script:ArtColors = $acc, '#A66BFF', $acc, '#3FE0D0'   # the season's colour shimmering through
        $ui.DoneArtText.Text = $DoneArt; Start-ArtShimmer $ui.DoneArtText
    }
    $ui.DoneArt.Visibility = if ($On) { 'Visible' } else { 'Collapsed' }
    $ui.Log.Visibility = if ($On) { 'Hidden' } else { 'Visible' }
}

# ---- loading text: each letter zooms in and out, one after the other, violet to teal ----
# the progress bar: Mod-Menu -Progress prints '@@progress n/total'; the letters light up left to right as it climbs
# (they start dark and creep along even for a job that sends none)
function On-Progress([double]$Frac) { if ($ui.Busy.Children.Count) { Set-BusyProgress $Frac } }   # the core's loading bar
function Set-BusyProgress([double]$Frac) {
    $kids = @($ui.Busy.Children)
    $n = $kids.Count
    for ($i = 0; $i -lt $n; $i++) {
        $t = $kids[$i]
        $lit = [Math]::Max(0, [Math]::Min(1, $Frac * $n - $i))   # 0 dark .. 1 lit; the letter at the edge fades in
        $c = [Windows.Media.Color]$t.Tag; $d = [Windows.Media.Color]::FromRgb(0x3A, 0x3F, 0x46)
        $t.Foreground = New-Object Windows.Media.SolidColorBrush ([Windows.Media.Color]::FromRgb([byte]($d.R + ($c.R - $d.R) * $lit), [byte]($d.G + ($c.G - $d.G) * $lit), [byte]($d.B + ($c.B - $d.B) * $lit)))
    }
}
function Set-BusyText([string]$Text) {
    $ui.Busy.Children.Clear()
    # installs and removals can take a while: say so under the letters
    $ui.BusyHint.Text = if ($Text -eq (T 'gui_applying')) { T 'gui_apply_backups' } else { T 'gui_patience' }
    $ui.BusyHint.Visibility = if ($Text -and $Text -in @((T 'gui_working'), (T 'gui_applying'))) { 'Visible' } else { 'Collapsed' }
    Reset-Fill ([bool]$Text)
    Set-BusyVersion ([bool]$Text)
    if (-not $Text) { return }
    $a = [Windows.Media.Color]::FromRgb(0xA6, 0x6B, 0xFF); $b = [Windows.Media.Color]::FromRgb(0x00, 0xD1, 0xC1)
    $n = [Math]::Max(1, $Text.Length - 1)
    for ($i = 0; $i -lt $Text.Length; $i++) {
        $f = $i / $n
        $c = [Windows.Media.Color]::FromRgb([byte]($a.R + ($b.R - $a.R) * $f), [byte]($a.G + ($b.G - $a.G) * $f), [byte]($a.B + ($b.B - $a.B) * $f))
        $t = New-Object Windows.Controls.TextBlock
        $t.Text = [string]$Text[$i]
        $t.FontSize = 22; $t.FontWeight = 'Black'; $t.FontStyle = 'Italic'
        $t.Foreground = New-Object Windows.Media.SolidColorBrush $c
        $t.Tag = $c   # its colour when lit (Set-BusyProgress dims the letters the bar hasn't reached)
        $motion = New-Object Windows.Media.TranslateTransform
        $t.RenderTransform = $motion
        [void]$ui.Busy.Children.Add($t)
        $wave = New-Object Windows.Media.Animation.DoubleAnimation -3.5, 3.5, ([Windows.Duration][TimeSpan]::FromSeconds(0.8))
        $wave.AutoReverse = $true
        $wave.RepeatBehavior = [Windows.Media.Animation.RepeatBehavior]::Forever
        $wave.BeginTime = [TimeSpan]::FromSeconds(0.06 * $i)
        $wave.EasingFunction = New-Object Windows.Media.Animation.SineEase
        $motion.BeginAnimation([Windows.Media.TranslateTransform]::YProperty, $wave)
    }
    Set-BusyProgress 0   # dark until the job gets going
}

# ---- our own yes/no card instead of the stock Windows box: dark glass, glowing edge, window dimmed behind ----
function Show-Confirm([string]$Title, [string]$Body, [string]$Accent = '#FF2BD6', [scriptblock]$OnYes) {
    if ($S0Headless) { [void]$S.LogLines.Add("confirm: $Title | " + ($Body -replace "`n", ' / ')); if ($OnYes) { & $OnYes; return }; return $true }
    $x = @"
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        WindowStyle="None" AllowsTransparency="True" Background="Transparent" SizeToContent="WidthAndHeight" ResizeMode="NoResize"
        ShowInTaskbar="False" WindowStartupLocation="CenterOwner" FontFamily="Segoe UI" FontSize="13" Foreground="#E9EBEE">
  <Border x:Name="Card" Margin="30" Background="#F20D0D11" BorderBrush="$Accent" BorderThickness="2" CornerRadius="4" Padding="28,18,28,18" MinWidth="380">
    <Border.Effect><DropShadowEffect Color="$Accent" BlurRadius="26" ShadowDepth="0" Opacity="0.9"/></Border.Effect>
    <StackPanel>
      <TextBlock x:Name="Head" FontSize="24" FontWeight="Black" FontStyle="Italic" Foreground="#FFFFFF" Margin="0,0,0,10"/>
      <TextBlock x:Name="Body" FontFamily="Consolas" FontSize="13" TextWrapping="Wrap" MaxWidth="620" Margin="0,0,0,18"/>
      <StackPanel Orientation="Horizontal" HorizontalAlignment="Right">
        <Button x:Name="No" MinWidth="110" Margin="0,0,10,0" IsCancel="True"/>
        <Button x:Name="Yes" MinWidth="130" IsDefault="True"/>
      </StackPanel>
    </StackPanel>
  </Border>
</Window>
"@
    $d = [Windows.Markup.XamlReader]::Parse($x)
    $d.Resources = $win.Resources   # our button looks
    $d.Owner = $win
    $d.FindName('Head').Text = $Title
    $d.FindName('Body').Text = $Body
    $no = $d.FindName('No'); $yes = $d.FindName('Yes')
    $no.Content = T 'gui_cancel'; $yes.Content = T 'gui_ok'
    $yes.Style = $win.FindResource('Primary')
    if ($Accent -ne '#FF2BD6') { $yes.Background = Brush $Accent; $yes.BorderBrush = Brush $Accent }
    $yes.Add_Click({ $d.DialogResult = $true })
    $d.FindName('Card').Add_MouseLeftButtonDown({ try { $d.DragMove() } catch { } })
    $ui.DoneShade.BeginAnimation([Windows.UIElement]::OpacityProperty, (New-Anim @($ui.DoneShade.Opacity, 0.85) @(0, 0.15)))
    $r = $d.ShowDialog()
    $ui.DoneShade.BeginAnimation([Windows.UIElement]::OpacityProperty, (New-Anim @(0.85, 0) @(0, 0.2)))
    if ($OnYes) { if ($r) { & $OnYes }; return }
    [bool]$r
}

# the loading screen's word: "vibe check" in every language the loader speaks, each in block letters like the done
# screen's ViBECHECK, shimmering; drawn once, then cycled
$BusyLangs = @(
    @('VIBECHECK', 'Arial Black'),
    @('CHEQUEO DE VIBRA', 'Arial Black'),
    @('CHECAGEM DE VIBE', 'Arial Black'),
    @((-join [char[]](0x0043, 0x004F, 0x004E, 0x0054, 0x0052, 0x00D4, 0x004C, 0x0045, 0x0020, 0x0044, 0x0045, 0x0053, 0x0020, 0x0056, 0x0049, 0x0042, 0x0045, 0x0053)), 'Arial Black'),
    @('STIMMUNGSCHECK', 'Arial Black'),
    @('CONTROLLO VIBE', 'Arial Black'),
    @((-join [char[]](0x0056, 0x0130, 0x0042, 0x0045, 0x0020, 0x004B, 0x004F, 0x004E, 0x0054, 0x0052, 0x004F, 0x004C, 0x00DC)), 'Arial Black'),
    @('SPRAWDZANIE VIBE', 'Arial Black'),
    @((-join [char[]](0x041F, 0x0420, 0x041E, 0x0412, 0x0415, 0x0420, 0x041A, 0x0410, 0x0020, 0x0412, 0x0410, 0x0419, 0x0411, 0x0410)), 'Arial Black'),
    @((-join [char[]](0x30D0, 0x30A4, 0x30D6, 0x30C1, 0x30A7, 0x30C3, 0x30AF)), 'Yu Gothic UI'),
    @((-join [char[]](0xBC14, 0xC774, 0xBE0C, 0xCCB4, 0xD06C)), 'Malgun Gothic'),
    @((-join [char[]](0x6C1B, 0x56F4, 0x68C0, 0x67E5)), 'Microsoft YaHei')
)
function Get-BusyWord([int]$I) {
    if (-not $script:BusyArt) { $script:BusyArt = @{} }
    $i = $I % $BusyLangs.Count
    if (-not $script:BusyArt.ContainsKey($i)) { $script:BusyArt[$i] = Get-TextArt $BusyLangs[$i][0] $BusyLangs[$i][1] 15 }
    $script:BusyArt[$i]
}
function Set-BusyWord([bool]$On) {
    if (-not $script:WordTimer) {
        $script:WordI = 0
        $script:WordTimer = New-Object Windows.Threading.DispatcherTimer ([Windows.Threading.DispatcherPriority]::Render)
        $script:WordTimer.Interval = [TimeSpan]::FromSeconds(2.8)
        $script:WordTimer.Add_Tick({
            $fadeOut = New-Object Windows.Media.Animation.DoubleAnimation 1, 0, ([Windows.Duration][TimeSpan]::FromSeconds(0.2))
            $fadeOut.Add_Completed({
                if (-not $script:WordTimer.IsEnabled) { return }
                $script:WordI++
                $ui.BusyWord.Text = Get-BusyWord $script:WordI
                $fadeIn = New-Object Windows.Media.Animation.DoubleAnimation 0, 1, ([Windows.Duration][TimeSpan]::FromSeconds(0.3))
                $ui.BusyWord.BeginAnimation([Windows.UIElement]::OpacityProperty, $fadeIn)
            })
            $ui.BusyWord.BeginAnimation([Windows.UIElement]::OpacityProperty, $fadeOut)
        })
    }
    if (-not $script:WordTimer.IsEnabled) {
        $script:WordI = 0
        $ui.BusyWord.Text = Get-BusyWord 0
        $ui.BusyWord.Opacity = 1
        Start-ArtShimmer $ui.BusyWord
        if (-not $S0Headless) { $script:WordTimer.Start() }
    }
}

function Set-Busy([bool]$On, [string]$What) {
    Hide-PreviewPop
    foreach ($b in 'BtnApply', 'BtnFix', 'BtnRemoveAll', 'BtnRefresh', 'Looks', 'Profiles', 'BtnSaveProfile', 'Screen', 'UiScale', 'Angle', 'Roads', 'Marker', 'Layout', 'Compass', 'ArrowSize', 'Wheelspin', 'Night', 'Fx', 'FxLevel', 'EventScore') { $ui[$b].IsEnabled = -not $On }
    # a row's version dropdown only wakes up again when its switch is on
    foreach ($c in $S.Controls) { $c.IsEnabled = -not $On -and -not ($c.Tag -is [hashtable] -and $c.Tag.Switch -and -not $c.Tag.Switch.IsChecked) }
    $S.Busy = $On
    Set-BusyWord $On
    if ($On) { Set-BusyText $What } else { Set-BusyText ''; Update-Buttons }
}

# ---- "it's done" card: SUCCESS! with a pop, a shine sweep and sparks; CHECK THE LOG in red when a job stopped part way ----
function Show-Toast([bool]$Ok, [string]$Sub, [switch]$Freeze, [switch]$Close) {
    $accent = if ($Ok) { '#FF2BD6' } else { '#FF2A2A' }
    $ui.ToastText.Text = if ($Ok) { T 'gui_success' } else { T 'gui_check_log' }
    $ui.ToastSub.Text = $Sub
    $ui.ToastSub.Visibility = if ($Sub) { 'Visible' } else { 'Collapsed' }
    $ui.ToastHint.Text = T 'gui_click_close'
    $stay = $Ok -and $Close   # a setting change just fades, so the next click doesn't close the window
    $ui.ToastHint.Visibility = if ($stay) { 'Visible' } else { 'Collapsed' }
    $ui.ToastCard.BorderBrush = Brush $accent
    $ui.ToastCard.Effect.Color = [Windows.Media.ColorConverter]::ConvertFromString($accent)
    $ui.ToastSparks.Children.Clear()
    $scale = $ui.Toast.RenderTransform
    $shine = $ui.ToastShine.RenderTransform.Children[1]
    if ($Freeze) {   # self-test: the card at full size with the sparks part way out
        $ui.Toast.Opacity = 1
        if ($stay) { $ui.DoneShade.Opacity = 1 }
    } else {
        # after an apply / fix / remove all, success stays up: left click closes the window (so it's gone before
        # Forza starts), right click or Esc keeps it open. Setting changes and CHECK THE LOG fade so you can carry on.
        $S.DoneClose = $stay
        $fade = if ($stay) { New-Anim @(0, 1) @(0, 0.12) } else { New-Anim @(0, 1, 1, 0) @(0, 0.12, 2.6, 3.1) }
        $ui.Toast.BeginAnimation([Windows.UIElement]::OpacityProperty, $fade)
        if ($stay) { $ui.DoneShade.BeginAnimation([Windows.UIElement]::OpacityProperty, (New-Anim @(0, 1) @(0, 0.2))) }
        $pop = New-Anim @(0.6, 1.08, 1) @(0, 0.18, 0.32)
        $scale.BeginAnimation([Windows.Media.ScaleTransform]::ScaleXProperty, $pop)
        $scale.BeginAnimation([Windows.Media.ScaleTransform]::ScaleYProperty, $pop)
        $shine.BeginAnimation([Windows.Media.TranslateTransform]::XProperty, (New-Anim @(0, 0, 560) @(0, 0.25, 0.85)))
    }
    if (-not $Ok) { return }
    Show-DoneArt $true
    $n = 18
    for ($i = 0; $i -lt $n; $i++) {
        $ang = (2 * [Math]::PI * $i / $n) + (($i % 3) * 0.11)
        $dist = 120 + (($i * 37) % 70)
        $size = 3 + ($i % 3)
        $d = New-Object Windows.Shapes.Ellipse
        $d.Width = $size; $d.Height = $size
        $d.Fill = Brush $(if ($i % 2) { '#FFFFFF' } else { '#FF2BD6' })
        [Windows.Controls.Canvas]::SetLeft($d, -$size / 2); [Windows.Controls.Canvas]::SetTop($d, -$size / 2)
        $tr = New-Object Windows.Media.TranslateTransform
        $d.RenderTransform = $tr
        [void]$ui.ToastSparks.Children.Add($d)
        $dx = [Math]::Cos($ang) * $dist * 1.6; $dy = [Math]::Sin($ang) * $dist * 0.55
        if ($Freeze) { $tr.X = $dx * 0.6; $tr.Y = $dy * 0.6; $d.Opacity = 0.8; continue }
        $tr.BeginAnimation([Windows.Media.TranslateTransform]::XProperty, (New-Anim @(0, 0, $dx) @(0, 0.1, 0.9)))
        $tr.BeginAnimation([Windows.Media.TranslateTransform]::YProperty, (New-Anim @(0, 0, $dy, ($dy + 14)) @(0, 0.1, 0.9, 1.2)))
        $d.BeginAnimation([Windows.UIElement]::OpacityProperty, (New-Anim @(0, 1, 1, 0) @(0, 0.1, 0.5, 1.2)))
    }
}

# success card up: left click closes the window, right click (or Esc) drops the card and you're back in the menu
function Hide-DoneCard {
    $S.DoneClose = $false
    $ui.Toast.BeginAnimation([Windows.UIElement]::OpacityProperty, (New-Anim @($ui.Toast.Opacity, 0) @(0, 0.3)))
    $ui.DoneShade.BeginAnimation([Windows.UIElement]::OpacityProperty, (New-Anim @($ui.DoneShade.Opacity, 0) @(0, 0.3)))
}
$win.Add_PreviewMouseDown({
    param($sender, $e)
    if (-not $S.DoneClose) { return }
    $e.Handled = $true
    if ($e.ChangedButton -eq 'Left') { $win.Close() } else { Hide-DoneCard }
})
$win.Add_PreviewKeyDown({
    param($sender, $e)
    if ($S.DoneClose -and $e.Key -eq 'Escape') { $e.Handled = $true; Hide-DoneCard }
})

# ---- the list ----
# ---- preview pictures: previews\<mod folder>.png (or .jpg); with the switch on they pop out on hover (VML.Preview.ps1) ----
# The pictures stay out of Git for now (previews\ is ignored). A version without its own picture uses its base's.
function Get-PreviewPath($m, $base) {
    $names = @($m.name)
    if ($base -and $base.name -ne $m.name) { $names += $base.name }
    foreach ($n in $names) {
        foreach ($ext in '.png', '.jpg') {
            $p = Join-Path $PreviewDir ($n + $ext)
            if (Test-Path -LiteralPath $p) { return $p }
        }
    }
    $null
}
function New-Bitmap([string]$Path, [int]$Width) {
    $bi = New-Object Windows.Media.Imaging.BitmapImage
    $bi.BeginInit(); $bi.UriSource = New-Object Uri $Path; $bi.CacheOption = 'OnLoad'
    if ($Width) { $bi.DecodePixelWidth = $Width }   # small decode for the tip; the viewer loads it full size
    $bi.EndInit()
    $bi
}
function New-Tip($m, $base, [string]$Prefix) {
    $text = Get-FullTip $m
    if ($Prefix) { $text = $Prefix + "`n" + $text }
    $text
}
# a version in a dropdown with a picture pops it out beside the item; the rest get the plain tip
function Set-Tip($Element, $m, $base, [string]$Prefix) {
    $pv = if ($S.Previews) { Get-PreviewPath $m $base } else { $null }
    if ($pv) {
        $Element.Resources['vmlpop'] = @{ File = $pv; Title = (Get-Nice $m.title); Text = (New-Tip $m $base $Prefix) }
        $Element.Add_MouseEnter({ param($sender) $d = $sender.Resources['vmlpop']; Show-PreviewPop $sender $d.File $d.Title $d.Text })
        $Element.Add_MouseLeave({ Hide-PreviewPop })
        return
    }
    $Element.ToolTip = New-Tip $m $base $Prefix
    [Windows.Controls.ToolTipService]::SetShowDuration($Element, 60000)
}
# the whole row: the picture of the version picked in its dropdown (or the mod's own) pops out next to the mouse
function Get-RowPreview($d) {
    $pick = $S.Pick[$d.Key]
    $m = @($d.Members | Where-Object { $_.name -eq $pick })[0]
    if (-not $m) { $m = $d.Base }
    $f = Get-PreviewPath $m $d.Base
    if ($f) { @{ File = $f; Title = (Get-Nice $m.title); Text = (Get-FullTip $m) } } else { $null }
}
function Add-RowPreview($Row, $key, $members, $base) {
    $Row.Background = [Windows.Media.Brushes]::Transparent   # so the gaps between the parts count as the row too
    $Row.Resources['vmlrow'] = @{ Key = $key; Members = $members; Base = $base }
    $Row.Add_MouseEnter({ param($sender) if ($S.Child) { return }; $p = Get-RowPreview $sender.Resources['vmlrow']; if ($p) { Show-PreviewPop $sender $p.File $p.Title $p.Text -AtMouse -Hint (T 'gui_preview_click') } })
    $Row.Add_MouseLeave({ Hide-PreviewPop })
}
function Show-PreviewWindow([string]$Path) {
    # the big view: dark window over the installer, picture fitted to it; click or Esc closes it
    $w = New-Object Windows.Window
    $w.WindowStyle = 'None'; $w.ResizeMode = 'NoResize'; $w.ShowInTaskbar = $false
    $w.Background = Brush '#F2050508'; $w.Owner = $win; $w.WindowStartupLocation = 'CenterOwner'
    $wa = [Windows.SystemParameters]::WorkArea
    $w.Width = [Math]::Round($wa.Width * 0.85); $w.Height = [Math]::Round($wa.Height * 0.85)
    $im = New-Object Windows.Controls.Image
    try { $im.Source = New-Bitmap $Path 0 } catch { return }
    $im.Stretch = 'Uniform'; $im.Margin = '14'
    $w.Content = $im
    $w.Add_MouseLeftButtonUp({ param($sender) $sender.Close() })
    $w.Add_KeyDown({ param($sender, $e) if ($e.Key -eq 'Escape') { $sender.Close() } })
    [void]$w.ShowDialog()
}
# Main VML presents one supported version of each game mod.
$mainVariants = @{
    'VCCC-DarkMode' = 'VCCC-DarkMode-Silver'
    'VCCC-Minimap' = 'VCCC-Minimap'
    'VCCC-Speedo' = 'VCCC-Speedo-Minimal'
    'AtmosphereMax' = 'AtmosphereMax-Lite'
    'VCCC-LoadingLogo' = 'VCCC-LoadingLogo'
    'VCCC-StartScreenVideo' = 'VCCC-StartScreenVideo'
}
$mainNames = @{
    'VCCC-DarkMode' = 'gui_simple_black_ice'
    'VCCC-Minimap' = 'gui_simple_minimap'
    'VCCC-Speedo' = 'gui_simple_speedo'
    'AtmosphereMax' = 'gui_simple_atmosphere'
    'VCCC-LoadingLogo' = 'gui_simple_spinner'
}
$customizationGroups = @('SilentStartMenu','VCCC-NoTransmissionWhine','Revolusound','VCCC-LoadingScreens','VCCC-LoadingLogo','VCCC-StartScreenVideo','VCCC-Splash')
if (-not $Classic) {
    $ui.LegacyList.Visibility = 'Collapsed'
    $ui.SettingsRow.Visibility = 'Collapsed'
    $ui.ApplyFooter.LastChildFill = $false
    $ui.LogSplitter.Visibility = 'Collapsed'
    $ui.LogRow.MinHeight = 0
    $ui.LogRow.Height = [Windows.GridLength]::new(0)
    foreach ($panel in $ui.HeadButtons, $ui.ToolButtons, $ui.LogPanel) {
        [void]$panel.Parent.Children.Remove($panel)
        [void]$ui.ToolsPage.Children.Add($panel)
    }
    $ui.HeadButtons.HorizontalAlignment = 'Left'
    $ui.HeadButtons.Margin = '0,0,0,12'
    $ui.LogPanel.Margin = '0,8,0,0'
    $ui.LogPanel.Height = 145
    [void]$ui.HeadButtons.Children.Remove($ui.BtnRefresh)   # Refresh sits beside Apply
    $ui.BtnRefresh.Margin = '0,0,10,0'; $ui.BtnRefresh.MinWidth = 100; $ui.BtnRefresh.VerticalAlignment = 'Stretch'
    [Windows.Controls.DockPanel]::SetDock($ui.BtnRefresh, 'Right')
    $ui.ApplyFooter.Children.Insert(1, $ui.BtnRefresh)
    $logGrip = New-LogGrip $ui.LogPanel 80 {
        $sv = $ui.ToolsPage.Parent
        $sv.ActualHeight - $ui.LogPanel.TranslatePoint((New-Object Windows.Point 0, 0), $ui.ToolsPage).Y - 30
    }
    [void]$ui.ToolsPage.Children.Add($logGrip)
}

function Normalize-MainSelection {
    $mods = @($S.Data.mods | Where-Object { -not $_.retired })
    foreach ($key in $mainVariants.Keys) {
        $fixed = $mainVariants[$key]
        if ($key -eq 'VCCC-DarkMode' -and $S.Sel[$key] -eq 'VCCC-QuickWheelspins') { continue }   # stock menus + quick spins is its own pick
        if ($S.Sel[$key] -and $fixed -in $mods.name) { $S.Sel[$key] = $fixed }
    }
    if ($S.Sel['VCCC-Minimap'] -eq 'VCCC-Minimap' -and 'VCCC-DarkMode-Silver' -in $mods.name) {
        $S.Sel['VCCC-DarkMode'] = 'VCCC-DarkMode-Silver'
    }

    if ($S.Sel['VCCC-Minimap'] -eq 'VCCC-Minimap' -and $S.Data.customHudReady -eq $false) {
        $S.SetPending['customhud'] = @{
            Label = (T 'gui_simple_minimap'); Mode = '-SetCustomHud'; From = (T 'gui_simple_previous_hud')
            Value = 'Classic'; Show = { param($value) if ($value -eq 'Classic') { T 'gui_simple_classic_amber' } else { $value } }
        }
    } else { $S.SetPending.Remove('customhud') }
}

function Get-UiTweaksChoice {
    if ($S.Sel['VCCC-DarkMode'] -eq 'VCCC-QuickWheelspins') { return 2 }
    if ($S.Sel['VCCC-DarkMode']) {
        if ((Get-PendingOr 'wheelspin' $S.Data.wheelspin) -eq 'Quick') { return 1 }
        return 0
    }
    3
}

function Add-MainChoice($Parent, [string]$Key, [string]$Label, $Choices, [int]$Index, $Installed, [string]$Tip) {
    $row = New-Object Windows.Controls.DockPanel
    $row.Height = 30; $row.Margin = '0,2,0,2'
    $dot = New-Object Windows.Shapes.Ellipse
    $dot.Width = 9; $dot.Height = 9; $dot.Margin = '0,0,13,0'; $dot.VerticalAlignment = 'Center'
    $dot.Fill = Brush (Get-StateColour $Installed); $dot.ToolTip = Get-StateText $Installed
    [Windows.Controls.DockPanel]::SetDock($dot, 'Left')
    [void]$row.Children.Add($dot)
    $box = New-Object Windows.Controls.ComboBox
    $box.Width = 320; $box.VerticalAlignment = 'Center'
    $box.ToolTip = $Tip
    $box.Tag = @{ Key = $Key }
    [Windows.Automation.AutomationProperties]::SetName($box, $Label)
    foreach ($item in $Choices) { [void]$box.Items.Add($item) }
    $box.SelectedIndex = $Index
    [Windows.Controls.DockPanel]::SetDock($box, 'Right')
    [void]$row.Children.Add($box)
    $text = New-Text $Label '#E9EBEE' 13 'SemiBold'
    $text.ToolTip = $Tip
    [void]$row.Children.Add($text)
    [void]$Parent.Children.Add($row)
    $S.Controls += $box
    $box
}

$weatherChoices = @('VCCC-Weather','VCCC-Weather-NoDrivatars','VCCC-Weather-Drivatars','')
function Add-MainModChoices($Parent) {
    $groups = Get-Groups
    if ($groups.Contains('VCCC-DarkMode') -and 'VCCC-QuickWheelspins' -in @($groups['VCCC-DarkMode']).name) {
        $installed = Get-Installed @($groups['VCCC-DarkMode'])
        $uiTweaks = Add-MainChoice $Parent 'UiTweaks' 'UI Tweaks' @('Dark Glass','Dark Glass with Quick Wheelspins','Only Quick Wheelspins','Vanilla') (Get-UiTweaksChoice) $installed 'The custom minimap uses Black Ice. Choosing a stock menu option turns off the custom minimap.'
        $uiTweaks.Add_SelectionChanged({
            param($sender)
            if ($script:SyncingMainChoices -or $sender.SelectedIndex -lt 0) { return }
            $pick = $sender.SelectedIndex
            $S.Sel['VCCC-DarkMode'] = switch ($pick) { 0 { 'VCCC-DarkMode-Silver' } 1 { 'VCCC-DarkMode-Silver' } 2 { 'VCCC-QuickWheelspins' } default { $null } }
            if ($pick -ge 2) {
                $S.Sel['VCCC-Minimap'] = $null
                $S.SetPending.Remove('wheelspin')
            } else {
                Set-SettingValue (Find-Setting 'wheelspin') $(if ($pick -eq 1) { 'Quick' } else { 'Vanilla (full spin)' })
            }
            Normalize-MainSelection
            foreach ($control in $S.Controls | Where-Object { $_.Tag.Key -eq 'VCCC-Minimap' }) {
                if ($control -is [Windows.Controls.CheckBox]) { $control.IsChecked = [bool]$S.Sel['VCCC-Minimap'] }
            }
            Update-Buttons
        })
    }
    if ($groups.Contains('VCCC-Weather') -and ($weatherChoices[0..2] | Where-Object { $_ -notin $S.Data.mods.name }).Count -eq 0) {
        $pick = [array]::IndexOf($weatherChoices, [string]$S.Sel['VCCC-Weather'])
        if ($pick -lt 0) { $pick = 3 }
        $weatherBox = Add-MainChoice $Parent 'RealWorld' 'Real-world modifiers' @('Turn off drivatars + Enable photo mode weather','Turn off drivatars only','Enable photo mode weather only','Vanilla') $pick (Get-Installed $groups['VCCC-Weather']) 'Weather control lets photo mode weather stick in free roam.'
        $weatherBox.Add_SelectionChanged({
            param($sender)
            if ($sender.SelectedIndex -lt 0) { return }
            $S.Sel['VCCC-Weather'] = if ($sender.SelectedIndex -lt 3) { $weatherChoices[$sender.SelectedIndex] } else { $null }
            Update-Buttons
        })
    }
}

function Add-MainMapArtwork($Parent) {
    if ('VCCC-Minimap' -notin $S.Data.mods.name) { return }
    $setting = Find-Setting 'mapart'
    $choices = @($setting.Values | ForEach-Object { & $setting.Show $_ })
    $current = Get-SettingValue $setting
    if ($current -eq 'pause-preloaded') { $current = 'pause' }
    $selected = [array]::IndexOf($setting.Values, $current)
    $installed = if ($S.Data.mapArt -ne 'hud') {
        Get-Installed ((Get-Groups)['VCCC-Minimap'])
    }
    $box = Add-MainChoice $Parent 'MapArtwork' $setting.Label $choices $selected $installed $setting.Tip
    $box.Add_SelectionChanged({
        param($sender)
        if ($sender.SelectedIndex -lt 0) { return }
        $art = Find-Setting 'mapart'
        Set-SettingValue $art $art.Values[$sender.SelectedIndex]
    })
}

function Update-Buttons {
    if (-not $S.Data) { return }
    $ui.BtnSaveProfile.IsEnabled = -not $S.Child
    $ui.Banner.Visibility = if ($S.Data.running) { 'Visible' } else { 'Collapsed' }
    $n = Count-Changes
    $broken = @($S.Data.mods | Where-Object { $_.state -eq 'broken' -and -not $_.retired }).Count
    # nothing switched but updates waiting: the main button installs them, so UPDATE READY always has a button on this tab
    $ui.BtnApply.Content = if ($n) { T 'gui_apply_n' $n } elseif ($broken) { T 'gui_update_n' $broken } else { T 'gui_apply' }
    $ui.BtnFix.Content = T 'gui_fix' $broken
    $running = [bool]$S.Data.running
    $ui.BtnApply.IsEnabled = (($n -gt 0) -or ($broken -gt 0)) -and -not $running -and -not $S.Child
    $ui.BtnFix.IsEnabled = ($broken -gt 0) -and -not $running -and -not $S.Child -and ($Classic -or $n -eq 0)
    if (-not $Classic) { $ui.BtnFix.ToolTip = if ($n -gt 0) { T 'gui_simple_fix_after_apply' } else { $null } }
    $ui.BtnRemoveAll.IsEnabled = -not $running -and -not $S.Child -and [bool]@($S.Data.mods | Where-Object { $_.state -ne 'available' }).Count
    foreach ($e in $ui.Sections.Children) {
        if ($e.Tag -is [hashtable]) { $e.Tag.Label.Text = T 'gui_on_count' @($e.Tag.Groups | Where-Object { $S.Sel[$_] }).Count }
    }
    foreach ($pr in @(@('screen', 'ScreenLabel', 'gui_screen'), @('uiscale', 'UiScaleLabel', 'gui_uiscale'), @('angle', 'AngleLabel', 'gui_angle'), @('roads', 'RoadsLabel', 'gui_roads'), @('marker', 'MarkerLabel', 'gui_marker'), @('layout', 'LayoutLabel', 'gui_layout'), @('compass', 'CompassLabel', 'gui_compass'), @('arrowsize', 'ArrowSizeLabel', 'gui_arrowsize'), @('wheelspin', 'WheelspinLabel', 'gui_wheelspin'), @('night', 'NightLabel', 'gui_night'), @('fx', 'FxLabel', 'gui_fx'), @('fxlevel', 'FxLevelLabel', 'gui_fx_level'), @('event', 'EventLabel', 'gui_event'))) {
        $lb = $ui[$pr[1]]; if (-not $lb) { continue }
        $on = [bool]$S.SetPending[$pr[0]]
        $lb.Text = (T $pr[2]) + $(if ($on) { ' *' } else { '' })
        $lb.Foreground = if ($on) { $win.FindResource('Pink') } else { $win.FindResource('Dim') }
    }
}

function New-Text([string]$Text, [string]$Colour = '#E9EBEE', [double]$Size = 13, [string]$Weight = 'Normal') {
    $tb = New-Object Windows.Controls.TextBlock
    $tb.Text = $Text; $tb.Foreground = Brush $Colour; $tb.FontSize = $Size; $tb.FontWeight = $Weight
    $tb.VerticalAlignment = 'Center'
    $tb
}
function New-Pill([string]$Text, [string]$Colour) {
    $b = New-Object Windows.Controls.Border
    $b.BorderBrush = Brush $Colour; $b.BorderThickness = 1; $b.Padding = '6,1'; $b.Margin = '8,0,0,0'; $b.VerticalAlignment = 'Center'
    $b.Child = New-Text $Text.ToUpper() $Colour 10 'SemiBold'
    $b
}

function Build-List {
    Hide-PreviewPop
    $ui.Sections.Children.Clear()
    if (-not $Classic) {
        $ui.BaseRows.Children.Clear()
        $ui.OptionRows.Children.Clear()
    }
    $S.Controls = @()
    # base mods (plain on/off), mods with options (a dropdown), then the HUD settings strip in a section of its own
    $rows = @(Get-ModRows)
    $categories = if ($Classic) { 'base', 'options', 'hud' } else { 'game', 'customization' }
    foreach ($cat in $categories) {
        $mine = @($rows | Where-Object {
            if ($Classic) { $_.Category -eq $cat }
            else { ($_.Key -in $customizationGroups) -eq ($cat -eq 'customization') }
        } | ForEach-Object { [pscustomobject]@{ Key = $_.Key; Value = $_.Members } })
        if (-not $mine -and $cat -notin 'hud', 'customization') { continue }
        if ($cat -eq 'game') {
            $priority = 'VCCC-Minimap', 'VCCC-DarkMode', 'VCCC-SkillHUD', 'VCCC-Speedo'
            $mine = @(foreach ($key in $priority) { $mine | Where-Object Key -eq $key }) +
                @($mine | Where-Object { $_.Key -notin $priority })
        }
        $exp = New-Object Windows.Controls.Expander
        $head = New-Object Windows.Controls.DockPanel
        $title = New-Text $(if ($cat -eq 'hud') { (T 'gui_hud_options').ToUpper() } else { (T ("gui_cat_" + $cat)).ToUpper() }) '#FFFFFF' 14 'Bold'
        $summary = New-Text '' '#8C939C' 12
        $summary.Margin = '14,0,0,0'
        [void]$head.Children.Add($title); [void]$head.Children.Add($summary)
        $exp.Header = $head
        $body = New-Object Windows.Controls.StackPanel
        if (-not $Classic -and $cat -eq 'game') { Add-MainModChoices $body }
        if ($cat -in 'customization', 'hud') { Add-MainMapArtwork $body }
        foreach ($g in $mine) {
            if (-not $Classic) {
                if ($g.Key -eq 'VCCC-DarkMode' -and 'VCCC-QuickWheelspins' -in $S.Data.mods.name) { continue }
                if ($g.Key -eq 'VCCC-Weather' -and 'VCCC-Weather-Drivatars' -in $S.Data.mods.name -and 'VCCC-Weather-NoDrivatars' -in $S.Data.mods.name) { continue }
            }
            $members = @($g.Value)
            $base = @($members | Where-Object { $_.name -eq $g.Key })[0]
            if (-not $base) { $base = $members[0] }
            $ordered = @($base) + @($members | Where-Object { $_.name -ne $base.name })
            if (-not $Classic -and $mainVariants.ContainsKey($g.Key)) {
                $fixed = $mainVariants[$g.Key]
                $base = @($members | Where-Object { $_.name -eq $fixed })[0]
                if (-not $base) { continue }
            }
            $row = New-Object Windows.Controls.Grid
            $row.Margin = '0,2,0,2'; $row.Height = 30
            $controlWidth = if ($Classic) { 290 } else { 44 }
            foreach ($w in 22, 0, 0, $controlWidth) {
                $cd = New-Object Windows.Controls.ColumnDefinition
                $cd.Width = if ($w -eq 0) { [Windows.GridLength]::Auto } else { New-Object Windows.GridLength $w }
                [void]$row.ColumnDefinitions.Add($cd)
            }
            $row.ColumnDefinitions[1].Width = New-Object Windows.GridLength 1, ([Windows.GridUnitType]::Star)
            $dot = New-Object Windows.Shapes.Ellipse
            $dot.Width = 9; $dot.Height = 9; $dot.HorizontalAlignment = 'Left'; $dot.VerticalAlignment = 'Center'
            $inst = Get-Installed $members
            $dot.Fill = Brush (Get-StateColour $inst)
            $dot.ToolTip = Get-StateText $inst
            $rowTitle = if (-not $Classic -and $mainNames.ContainsKey($g.Key)) { T $mainNames[$g.Key] } else { Get-Nice $base.title }
            $name = New-Text $rowTitle '#E9EBEE' 13 'SemiBold'
            # with a picture: click the name for the big view
            $pv = if ($S.Previews) { Get-PreviewPath $base $base } else { $null }
            if ($S.Previews) { Add-RowPreview $row $g.Key $members $base }
            if (-not $pv) { $name.ToolTip = New-Tip $base $base ''; [Windows.Controls.ToolTipService]::SetShowDuration($name, 60000) }
            if (-not $Classic) {
                if ($g.Key -eq 'VCCC-Minimap') { $name.ToolTip = T 'gui_simple_minimap_tip' }
                if ($g.Key -eq 'VCCC-DarkMode') { $name.ToolTip = T 'gui_simple_black_ice_tip' }
            }
            if ($pv) {
                $name.Cursor = 'Hand'; $name.Tag = $pv
                $name.Add_MouseLeftButtonUp({ param($sender) if ($sender.Tag) { Show-PreviewWindow ([string]$sender.Tag) } })
            }
            $tags = New-Object Windows.Controls.StackPanel
            $tags.Orientation = 'Horizontal'; $tags.Margin = '0,0,12,0'
            if ($members.Count -eq 1 -and $base.retired) { [void]$tags.Children.Add((New-Pill (T 'tag_retired') '#8C939C')) }
            if ($members.Count -eq 1 -and $base.experimental) { [void]$tags.Children.Add((New-Pill (T 'gui_experimental') '#FF2BD6')) }
            if ($inst -and $inst.state -eq 'broken') { [void]$tags.Children.Add((New-Pill (Get-StateText $inst) (Get-StateColour $inst))) }
            [Windows.Controls.Grid]::SetColumn($name, 1); [Windows.Controls.Grid]::SetColumn($tags, 2)
            [void]$row.Children.Add($dot); [void]$row.Children.Add($name); [void]$row.Children.Add($tags)
            $key = $g.Key
            # every row gets the same on/off switch; rows with versions (or loading themes) get a dropdown of those
            # next to it. The dropdown only says which version, never "off", and it remembers the pick while off.
            $sw = New-Object Windows.Controls.CheckBox
            $sw.Style = $win.FindResource('Switch')
            $sw.HorizontalAlignment = 'Right'; $sw.VerticalAlignment = 'Center'
            $sw.IsChecked = [bool]$S.Sel[$key]
            [Windows.Automation.AutomationProperties]::SetName($sw, $rowTitle)
            $cb = $null
            $themes = ($key -eq 'VCCC-LoadingScreens' -and @($S.Data.themes).Count)
            if ($Classic -and ($themes -or $members.Count -gt 1)) {
                $cb = New-Object Windows.Controls.ComboBox
                $cb.Width = if ($Classic) { 210 } else { 258 }; $cb.Margin = '0,0,12,0'; $cb.VerticalAlignment = 'Center'
                if ($themes) {
                    foreach ($th in @($S.Data.themes)) {
                        $it = New-Object Windows.Controls.ComboBoxItem
                        $it.Content = Get-ThemeName $th; $it.Tag = [string]$th; Set-Tip $it $base $base (T 'gui_theme')
                        [void]$cb.Items.Add($it)
                    }
                } else {
                    foreach ($m in $ordered) {
                        if ($m.retired -and $m.state -eq 'available') { continue }
                        $it = New-Object Windows.Controls.ComboBoxItem
                        $label = Get-ShortTitle $m $base
                        if ($m.experimental) { $label += '  (' + (T 'gui_experimental') + ')' }
                        if ($m.retired) { $label += '  (' + (T 'tag_retired') + ')' }
                        $it.Content = $label; $it.Tag = $m.name; Set-Tip $it $m $base ''
                        [void]$cb.Items.Add($it)
                    }
                }
                $cb.SelectedIndex = 0
                for ($i = 0; $i -lt $cb.Items.Count; $i++) { if ($cb.Items[$i].Tag -eq $S.Pick[$key]) { $cb.SelectedIndex = $i } }
                $cb.IsEnabled = [bool]$sw.IsChecked
                $cb.Tag = @{ Key = $key; Switch = $sw; Themes = [bool]$themes }
                $cb.Add_DropDownClosed({ Hide-PreviewPop })
                $cb.Add_SelectionChanged({
                    param($sender)
                    $k = $sender.Tag.Key
                    $S.Pick[$k] = $sender.SelectedItem.Tag
                    if ($sender.Tag.Switch.IsChecked) { Set-RowSelection $k $sender.Tag.Themes }
                    Update-Buttons
                })
            }
            $sw.Tag = @{ Key = $key; Combo = $cb; Themes = [bool]$themes; Base = $base.name }
            $sw.Add_Click({
                param($sender)
                $k = $sender.Tag.Key
                if (-not $Classic) {
                    if ($sender.IsChecked) {
                        $pick = $sender.Tag.Base
                        if (-not $mainVariants.ContainsKey($k) -and $S.Pick[$k] -and -not $sender.Tag.Themes) { $pick = $S.Pick[$k] }
                        $S.Sel[$k] = $pick
                    } else {
                        $S.Sel[$k] = $null
                        if ($k -eq 'VCCC-DarkMode') { $S.Sel['VCCC-Minimap'] = $null; $S.SetPending.Remove('wheelspin') }
                    }
                    Normalize-MainSelection
                    foreach ($control in $S.Controls | Where-Object { $_ -is [Windows.Controls.CheckBox] -and $_ -ne $sender }) {
                        $control.IsChecked = [bool]$S.Sel[$control.Tag.Key]
                    }
                    $script:SyncingMainChoices = $true
                    try {
                        foreach ($control in $S.Controls | Where-Object { $_.Tag.Key -eq 'UiTweaks' }) {
                            $control.SelectedIndex = Get-UiTweaksChoice
                        }
                    } finally { $script:SyncingMainChoices = $false }
                } elseif ($sender.IsChecked) { Set-RowSelection $k $sender.Tag.Themes $sender.Tag.Base } else { $S.Sel[$k] = $null }
                if ($sender.Tag.Combo) { $sender.Tag.Combo.IsEnabled = [bool]$sender.IsChecked }
                Update-Buttons
            })
            $ctl = New-Object Windows.Controls.StackPanel
            $ctl.Orientation = 'Horizontal'; $ctl.HorizontalAlignment = 'Right'
            if ($cb) { [void]$ctl.Children.Add($cb) }
            [void]$ctl.Children.Add($sw)
            [Windows.Controls.Grid]::SetColumn($ctl, 3)
            [void]$row.Children.Add($ctl)
            $S.Controls += $sw
            if ($cb) { $S.Controls += $cb }
            [void]$body.Children.Add($row)
        }
        if (-not $Classic) {
            $target = if ($cat -eq 'game') { $ui.BaseRows } else { $ui.OptionRows }
            [void]$target.Children.Add($body)
            continue
        }
        if ($cat -eq 'hud') {
            # the HUD settings get their own section; move the strip here (it keeps its handlers)
            $ui.HudHolder.Content = $null
            $p = $ui.HudOptions.Parent
            if ($p -is [Windows.Controls.Panel]) { [void]$p.Children.Remove($ui.HudOptions) }
            [void]$body.Children.Add($ui.HudOptions)
            $ui.HudOptionsLabel.Visibility = 'Collapsed'   # the section title already says it
        }
        $exp.Content = $body
        # header summary: how many of this section are on, and which version where there's a choice
        $catGroups = @($mine | ForEach-Object { $_.Key })
        if ($cat -ne 'hud') { $exp.Tag = @{ Groups = $catGroups; Label = $summary } }
        # one section open at a time keeps the window from scrolling
        $exp.Add_Expanded({ param($sender) foreach ($e in $ui.Sections.Children) { if ($e -ne $sender) { $e.IsExpanded = $false } }; $S.Expanded = $sender.Header.Children[0].Text })
        if ($S.Expanded -and $title.Text -eq $S.Expanded) { $exp.IsExpanded = $true }
        [void]$ui.Sections.Children.Add($exp)
    }
    Update-Buttons
}


# ---- the window's side of the engine (VML.Core.ps1 calls these) ----
function Clear-Log { $ui.Log.Clear() }
function Show-Log([bool]$On) {
    if (-not $On) { return }
    Show-DoneArt $false
    if (-not $Classic) { $ui.MainTabs.Visibility = 'Visible'; $ui.MainTabs.SelectedItem = $ui.ToolsTab }
    if (-not $S.Data) {   # the list didn't come: say so, and keep the header usable
        Set-BusyText 'Could not read the mod list (see the log).'
        $ui.BtnRefresh.Content = 'Refresh'; Fill-Looks; $ui.BtnText.Content = 'Text menu'; $ui.HeadButtons.Visibility = 'Visible'
    }
}
function On-Data {
    $ui.Sub.Text = Get-LoaderName
    if (-not $Classic) {
        $ui.BaseTab.Header = '_' + (T 'gui_simple_game')
        $ui.OptionsTab.Header = '_' + (T 'gui_simple_customization')
        $ui.ToolsTab.Header = '_' + (T 'gui_tools')
        Normalize-MainSelection
        $ui.MainTabs.Visibility = 'Visible'
    }
    if ($IsSeasons -and -not $ui.Season.Items.Count) { Fill-Seasons }
    if ($script:Scroller) {
        $scrollText = T 'retro_scroll' $Creators (Get-LoaderName)
        $separator = $scrollText.IndexOf('***')
        if ($separator -ge 0) { $scrollText = $scrollText.Substring($separator) }
        $lastSeparator = $scrollText.LastIndexOf('***')
        if ($lastSeparator -gt 0) {
            $previousSeparator = $scrollText.LastIndexOf('***', $lastSeparator - 1)
            if ($previousSeparator -ge 0) {
                $scrollText = $scrollText.Substring(0, $previousSeparator + 3) + '   stay sidewayz   ' + $scrollText.Substring($lastSeparator)
            }
        }
        $script:Scroller.SetText(('          ' + $scrollText + '          '), 22)
    }
    if ($script:LoaderScroller) { $script:LoaderScroller.SetText(('     madvillainwill presents.... ' + (Get-LoaderName) + '     '), 24) }
    if ($Classic) { Fill-Screens } else {
        $ui.PreviewLabel.Text = T 'gui_previews'
        $ui.PreviewToggle.IsChecked = [bool]$S.Previews
    }
    $ui.BtnRefresh.Content = T 'gui_refresh'
    Fill-Looks
    $ui.BtnText.Content = T 'gui_advanced'
    $ui.HeadButtons.Visibility = 'Visible'
    $ui.BtnRemoveAll.Content = T 'gui_remove_all'
    $ui.BtnCredits.Content = T 'credits_button'; $ui.BtnCredits.ToolTip = T 'credits_sub'
    $ui.BannerText.Text = T 'gui_game_running'
    $ui.BtnSaveProfile.Content = T 'gui_profile_save'
    Fill-Profiles
    Build-List
}
function Fill-Profiles {
    $ui.Profiles.Items.Clear()
    $ph = New-Object Windows.Controls.ComboBoxItem
    $ph.Content = T 'gui_profile'; $ph.Tag = $null
    [void]$ui.Profiles.Items.Add($ph)
    foreach ($p in $S.Data.profiles) {
        if (-not $Classic -and $p.name -in 'best', '4.9Final', 'everything', 'known-good') { continue }
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = $p.name; $it.Tag = $p; $it.ToolTip = $p.summary
        [void]$ui.Profiles.Items.Add($it)
    }
    $ui.Profiles.SelectedIndex = 0
}
function On-ProfilesChanged { Fill-Profiles }
function On-Selection {
    if (-not $Classic) {
        $S.SetPending.Remove('wheelspin')
        Normalize-MainSelection
    }
    Build-List
}
function On-PreviewChanged { $ui.PreviewToggle.IsChecked = [bool]$S.Previews; Build-List }   # the tips are built with the rows

# hover text for one dropdown entry: opt_<setting>_<value as a slug> ('Car day/night' -> opt_marker_car_day_night); no text, no tip
function Set-OptTip($Item, [string]$Setting, [string]$Value) {
    $k = 'opt_' + $Setting + '_' + (($Value.ToLower() -replace '[^a-z0-9]+', '_').Trim('_'))
    if ($S.Text[$k]) { $Item.ToolTip = $S.Text[$k] }
}
function Fill-Screens {
    # the screen dropdown at the top: 21:9 vs 16:9 is all that changes (where the telemetry table sits)
    $S.ScreenLoading = $true
    $ui.ScreenLabel.Text = T 'gui_screen'
    if ($Classic) { $ui.SettingsRow.Visibility = 'Visible' }
    $ui.ScreenLabel.ToolTip = T 'gui_screen_tip'; $ui.Screen.ToolTip = T 'gui_screen_tip'
    $ui.Screen.Items.Clear()
    foreach ($scr in @($S.Data.screens)) {   # not $s: PowerShell names ignore case, $s IS $S
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = $(if ($scr -eq '3840x1600') { $scr + '  (21:9)' } elseif ($scr -eq '16:9') { '16:9  (1080p, 1440p, 4K)' } else { $scr }); $it.Tag = [string]$scr
        Set-OptTip $it 'screen' $scr; [void]$ui.Screen.Items.Add($it)
        if ($scr -eq (Get-PendingOr 'screen' $S.Data.screen)) { $ui.Screen.SelectedItem = $it }
    }
    # the game's UI scale next to it (same guard)
    $ui.UiScaleLabel.Text = T 'gui_uiscale'
    $ui.UiScaleLabel.ToolTip = T 'gui_uiscale_tip'; $ui.UiScale.ToolTip = T 'gui_uiscale_tip'
    $ui.UiScale.Items.Clear()
    foreach ($us in @($S.Data.uiScales)) {
        if (-not $us) { continue }
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$us + '%'; $it.Tag = [string]$us
        [void]$ui.UiScale.Items.Add($it)
        if ($us -eq (Get-PendingOr 'uiscale' $S.Data.uiScale)) { $ui.UiScale.SelectedItem = $it }
    }
    # the angle dropdown next to it (same guard: filling the list mustn't count as a pick)
    $ui.AngleLabel.Text = T 'gui_angle'
    $ui.AngleLabel.ToolTip = T 'gui_angle_tip'; $ui.Angle.ToolTip = T 'gui_angle_tip'
    $ui.Angle.Items.Clear()
    foreach ($ang in @($S.Data.angles)) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = $(if ($ang -match '^\d+$') { $ang + [char]0x00B0 } else { $ang }); $it.Tag = [string]$ang
        Set-OptTip $it 'angle' $ang; [void]$ui.Angle.Items.Add($it)
        if ($ang -eq (Get-PendingOr 'angle' $S.Data.angle)) { $ui.Angle.SelectedItem = $it }
    }
    # road width next to it (same guard)
    $ui.RoadsLabel.Text = T 'gui_roads'
    $ui.RoadsLabel.ToolTip = T 'gui_roads_tip'; $ui.Roads.ToolTip = T 'gui_roads_tip'
    $ui.Roads.Items.Clear()
    foreach ($rw in @($S.Data.roadWidths)) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$rw; $it.Tag = [string]$rw
        Set-OptTip $it 'roads' $rw; [void]$ui.Roads.Items.Add($it)
        if ($rw -eq (Get-PendingOr 'roads' $S.Data.roads)) { $ui.Roads.SelectedItem = $it }
    }
    # marker and map at night next to it (same guard); the arrows dropdown is gone (the vanilla player file has no styles)
    $ui.MarkerLabel.Text = T 'gui_marker'
    $ui.MarkerLabel.ToolTip = T 'gui_marker_tip'; $ui.Marker.ToolTip = T 'gui_marker_tip'
    $ui.Marker.Items.Clear()
    foreach ($mk in @($S.Data.markers)) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$mk; $it.Tag = [string]$mk
        Set-OptTip $it 'marker' $mk; [void]$ui.Marker.Items.Add($it)
        if ($mk -eq (Get-PendingOr 'marker' $S.Data.marker)) { $ui.Marker.SelectedItem = $it }
    }
    $ui.LayoutLabel.Text = T 'gui_layout'
    $ui.LayoutLabel.ToolTip = T 'gui_layout_tip'; $ui.Layout.ToolTip = T 'gui_layout_tip'
    $ui.Layout.Items.Clear()
    foreach ($ly in @($S.Data.layouts)) {
        if (-not $ly) { continue }
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$ly; $it.Tag = [string]$ly
        Set-OptTip $it 'layout' $ly; [void]$ui.Layout.Items.Add($it)
        if ($ly -eq (Get-PendingOr 'layout' $S.Data.layout)) { $ui.Layout.SelectedItem = $it }
    }
    # the compass strip (experimental) and the other players' arrow size (same guard)
    $ui.CompassLabel.Text = T 'gui_compass'
    $ui.CompassLabel.ToolTip = T 'gui_compass_tip'; $ui.Compass.ToolTip = T 'gui_compass_tip'
    $ui.Compass.Items.Clear()
    foreach ($cm in @($S.Data.compassModes)) {
        if (-not $cm) { continue }
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$cm + $(if ($cm -eq 'On') { '  (' + (T 'gui_experimental') + ')' } else { '' }); $it.Tag = [string]$cm
        Set-OptTip $it 'compass' $cm; [void]$ui.Compass.Items.Add($it)
        if ($cm -eq (Get-PendingOr 'compass' $S.Data.compass)) { $ui.Compass.SelectedItem = $it }
    }
    $ui.ArrowSizeLabel.Text = T 'gui_arrowsize'
    $ui.ArrowSizeLabel.ToolTip = T 'gui_arrowsize_tip'; $ui.ArrowSize.ToolTip = T 'gui_arrowsize_tip'
    $ui.ArrowSize.Items.Clear()
    foreach ($as in @($S.Data.arrowSizes)) {
        if (-not $as) { continue }
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$as; $it.Tag = [string]$as
        Set-OptTip $it 'arrowsize' $as; [void]$ui.ArrowSize.Items.Add($it)
        if ($as -eq (Get-PendingOr 'arrowsize' $S.Data.arrowSize)) { $ui.ArrowSize.SelectedItem = $it }
    }
    # wheelspins (baked into the menu themes)
    $ui.WheelspinLabel.Text = T 'gui_wheelspin'
    $ui.WheelspinLabel.ToolTip = T 'gui_wheelspin_tip'; $ui.Wheelspin.ToolTip = T 'gui_wheelspin_tip'
    $ui.Wheelspin.Items.Clear()
    foreach ($ws in @($S.Data.wheelspins)) {
        if (-not $ws) { continue }
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$ws; $it.Tag = [string]$ws
        Set-OptTip $it 'wheelspin' $ws; [void]$ui.Wheelspin.Items.Add($it)
        if ($ws -eq (Get-PendingOr 'wheelspin' $S.Data.wheelspin)) { $ui.Wheelspin.SelectedItem = $it }
    }
    $ui.NightLabel.Text = T 'gui_night'
    $ui.NightLabel.ToolTip = T 'gui_night_tip'; $ui.Night.ToolTip = T 'gui_night_tip'
    $ui.Night.Items.Clear()
    foreach ($nm in @($S.Data.nightModes)) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$nm; $it.Tag = [string]$nm
        Set-OptTip $it 'night' $nm; [void]$ui.Night.Items.Add($it)
        if ($nm -eq (Get-PendingOr 'night' $S.Data.night)) { $ui.Night.SelectedItem = $it }
    }
    $ui.HudOptionsLabel.Text = T 'gui_hud_options'
    $ui.PreviewLabel.Text = T 'gui_previews'
    $ui.PreviewLabel.ToolTip = T 'gui_previews_tip'; $ui.PreviewToggle.ToolTip = T 'gui_previews_tip'
    $ui.PreviewToggle.IsChecked = [bool]$S.Previews
    # HUD effects: pack dropdown and intensity slider (same guard)
    $ui.FxLabel.Text = T 'gui_fx'
    $ui.FxLabel.ToolTip = T 'gui_fx_tip'; $ui.Fx.ToolTip = T 'gui_fx_tip'
    $ui.Fx.Items.Clear()
    foreach ($p in @($S.Data.fxPacks)) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$p; $it.Tag = [string]$p
        Set-OptTip $it 'fx' $p; [void]$ui.Fx.Items.Add($it)
        if ($p -eq (Get-PendingOr 'fx' $S.Data.fx)) { $ui.Fx.SelectedItem = $it }
    }
    $ui.FxLevelLabel.Text = T 'gui_fx_level'
    $ui.FxLevelLabel.ToolTip = T 'gui_fx_level_tip'; $ui.FxLevel.ToolTip = T 'gui_fx_level_tip'
    if ($null -ne $S.Data.fxIntensity) { $ui.FxLevel.Value = [double](Get-PendingOr 'fxlevel' $S.Data.fxIntensity) }
    $ui.FxLevelValue.Text = ('{0}%' -f [int]$ui.FxLevel.Value)
    # event score spot (same guard)
    $ui.EventLabel.Text = T 'gui_event'
    $ui.EventLabel.ToolTip = T 'gui_event_tip'; $ui.EventScore.ToolTip = T 'gui_event_tip'
    $ui.EventScore.Items.Clear()
    foreach ($e in @($S.Data.eventScores)) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$e + $(if ($e -notlike 'Vanilla*' -and $e -ne 'Game default') { '  (' + (T 'gui_experimental') + ')' } else { '' }); $it.Tag = [string]$e
        Set-OptTip $it 'event' $e; [void]$ui.EventScore.Items.Add($it)
        if ($e -eq (Get-PendingOr 'event' $S.Data.eventScore)) { $ui.EventScore.SelectedItem = $it }
    }
    # a dropdown with one choice isn't a choice: hide it and its label (the minimap angle is Vanilla only now)
    foreach ($pair in @('Screen', 'ScreenLabel'), @('UiScale', 'UiScaleLabel'), @('Angle', 'AngleLabel'), @('Roads', 'RoadsLabel'), @('Marker', 'MarkerLabel'), @('Layout', 'LayoutLabel'), @('Compass', 'CompassLabel'), @('ArrowSize', 'ArrowSizeLabel'), @('Wheelspin', 'WheelspinLabel'), @('Night', 'NightLabel'), @('Fx', 'FxLabel'), @('EventScore', 'EventLabel')) {
        $v = if ($ui[$pair[0]].Items.Count -gt 1) { 'Visible' } else { 'Collapsed' }
        $ui[$pair[0]].Visibility = $v; $ui[$pair[1]].Visibility = $v
        if (-not $Classic -and $pair[0] -ne 'Fx' -and $pair[0] -ne 'EventScore') { $ui[$pair[0]].Parent.Visibility = $v }
    }
    $S.ScreenLoading = $false
}


$ui.BtnApply.Add_Click({ if ((Count-Changes) -eq 0) { Invoke-Fix } else { Invoke-Apply } })
$ui.BtnFix.Add_Click({ Invoke-Fix })
$ui.BtnRemoveAll.Add_Click({ Invoke-RemoveAll })
$ui.BtnCredits.Add_Click({ Show-Credits })
$ui.BtnRefresh.Add_Click({ Invoke-Refresh })
$ui.PreviewToggle.Add_Click({ if ([bool]$ui.PreviewToggle.IsChecked -ne [bool]$S.Previews) { Switch-Previews } })
# every dropdown only queues its value; Apply runs them (Refresh drops them)
function Set-DropPick([string]$Key, $Combo) {
    if ($S.ScreenLoading -or -not $Combo.IsEnabled -or -not $Combo.SelectedItem) { return }
    $set = Find-Setting $Key
    if ($set) { Set-SettingValue $set ([string]$Combo.SelectedItem.Tag) }
}
$ui.EventScore.Add_SelectionChanged({ Set-DropPick 'event' $ui.EventScore })
$ui.Fx.Add_SelectionChanged({ Set-DropPick 'fx' $ui.Fx })
$ui.Angle.Add_SelectionChanged({ Set-DropPick 'angle' $ui.Angle })
$ui.Roads.Add_SelectionChanged({ Set-DropPick 'roads' $ui.Roads })
$ui.UiScale.Add_SelectionChanged({ Set-DropPick 'uiscale' $ui.UiScale })
$ui.Marker.Add_SelectionChanged({ Set-DropPick 'marker' $ui.Marker })
$ui.Layout.Add_SelectionChanged({ Set-DropPick 'layout' $ui.Layout })
$ui.Compass.Add_SelectionChanged({ Set-DropPick 'compass' $ui.Compass })
$ui.ArrowSize.Add_SelectionChanged({ Set-DropPick 'arrowsize' $ui.ArrowSize })
$ui.Wheelspin.Add_SelectionChanged({ Set-DropPick 'wheelspin' $ui.Wheelspin })
$ui.Night.Add_SelectionChanged({ Set-DropPick 'night' $ui.Night })
$ui.Screen.Add_SelectionChanged({ Set-DropPick 'screen' $ui.Screen })
# the effects slider: the exact value, queued like the dropdowns
$ui.FxLevel.Add_ValueChanged({
    $ui.FxLevelValue.Text = ('{0}%' -f [int]$ui.FxLevel.Value)
    if ($S.ScreenLoading -or $null -eq $S.Data.fxIntensity) { return }
    Set-PendingSetting 'fxlevel' (T 'gui_fx_level') '-SetFxIntensity' ([string][int]$ui.FxLevel.Value) ([string][int]$S.Data.fxIntensity) $true { param($v) "$v%" }
})
# the other looks (VML-Seasons or VML, ViBECiTY = Install-Retro, NiGHTDRiVE = Install-NightDrive): same jobs, same back end; this window closes so only one installer runs
# no music in the normal window (the other looks keep it), so no music buttons either
$ui.BtnMusic.Visibility = 'Collapsed'; $ui.BtnNoMusic.Visibility = 'Collapsed'
function Fill-Looks {
    $S.LooksLoading = $true
    $ui.Looks.Items.Clear()
    foreach ($l in @(@('gui_looks', $null), $(if ($IsSeasons) { , @('gui_vml', 'Install-Gui.ps1') } else { , @('gui_seasons', 'Install-Seasons.ps1') }), @('gui_retro', 'Install-Retro.ps1'), @('gui_nightdrive', 'Install-NightDrive.ps1'))) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = T $l[0]; $it.Tag = $l[1]
        if (-not $S.Text[$l[0]]) { $it.Content = @{ gui_looks = 'Looks'; gui_vml = 'VML'; gui_seasons = 'VML-Seasons'; gui_retro = 'ViBECiTY'; gui_nightdrive = 'NiGHTDRiVE' }[$l[0]] }
        if ($l[1]) {
            # hover a look: its picture (scripts\looks\<name>.jpg, tools\make_look_thumbs.ps1) pops out beside it
            $nm = $l[0] -replace '^gui_'
            $pic = Join-Path $PSScriptRoot "looks\$nm.jpg"
            $txt = $S.Text["opt_looks_$nm"]
            if (Test-Path -LiteralPath $pic) {
                $it.Resources['vmlpop'] = @{ File = $pic; Title = [string]$it.Content; Text = $txt }
                $it.Add_MouseEnter({ param($sender) $d = $sender.Resources['vmlpop']; Show-PreviewPop $sender $d.File $d.Title $d.Text })
                $it.Add_MouseLeave({ Hide-PreviewPop })
            } elseif ($txt) { $it.ToolTip = $txt }
        }
        [void]$ui.Looks.Items.Add($it)
    }
    $ui.Looks.SelectedIndex = 0
    $S.LooksLoading = $false
}
$ui.Looks.Add_DropDownClosed({ Hide-PreviewPop })
$ui.Looks.Add_SelectionChanged({
    if ($S.LooksLoading -or -not $ui.Looks.SelectedItem -or -not $ui.Looks.SelectedItem.Tag) { return }
    if ($S.Child) { $ui.Looks.SelectedIndex = 0; return }
    Open-Look ([string]$ui.Looks.SelectedItem.Tag)
})
$ui.BtnText.Add_Click({ Open-TextMenu })
$ui.BtnSaveProfile.Add_Click({ Invoke-SaveProfile })
$ui.Profiles.Add_SelectionChanged({
    $p = $ui.Profiles.SelectedItem.Tag
    if (-not $p) { return }
    Use-Profile $p   # fills the list (and the dropdowns); nothing happens until Apply
    $ui.Profiles.SelectedIndex = 0
})

$ui.BtnApply.Content = 'Apply changes'
Set-BusyText 'Checking your mods...'
Set-BusyWord $true
if ($CreditsPng) { Save-CreditsPng $CreditsPng; "rendered $CreditsPng"; return }
if ($SelfTestPng) {
    $d = Get-ListNow
    if (-not $d) { 'SELFTEST FAILED: no mod list'; return }
    Use-Data $d
    Set-BusyText ''
    if ($BusyTest) { $ui.Sections.Visibility = 'Hidden'; Set-Busy $true 'LOADING...'; $script:WordI = 3; $ui.BusyWord.Text = Get-BusyWord 3; foreach ($l in '@@status Checking Minimap (7 of 18)', "@@hint Heads up: each time it opens, the app checks every installed mod file against its backup of the game's originals, so it knows what is up to date and what a game update changed. More mods = a longer check.") { [void](Read-Progress $l) } }
    if ($env:VML_FXTEST) {
        $script:TitleInk[5].Opacity = 0.12
        $m = [regex]::Match([string]$ui.Sub.Text, 'LOADER'); if ($m.Success) { $ui.Sub.Text = Get-Scramble $ui.Sub.Text $m.Index $m.Length 6 }
        $ui.Marquee.StrokeDashOffset = -2.6
    }
    if ($ExpandSection -and -not $Classic) {
        $tabName = @{ base = 'BaseTab'; game = 'BaseTab'; options = 'OptionsTab'; customization = 'OptionsTab'; tools = 'ToolsTab' }[$ExpandSection]
        if ($tabName) { $ui.MainTabs.SelectedItem = $ui[$tabName] }
    }
    if ($ExpandSection -and $Classic) { $want = if ($ExpandSection -eq 'hud') { (T 'gui_hud_options').ToUpper() } else { (T "gui_cat_$ExpandSection").ToUpper() }; foreach ($e in $ui.Sections.Children) { if ($e.Header.Children[0].Text -eq $want) { $e.IsExpanded = $true } } }
    if ($ToastTest -like 'ok*') { $ui.Log.Text = "  Reinstalled 'VCCC-DarkMode-Silver' (1 of 95 files written).`r`nDone." }
    if ($ToastTest) { Show-Toast ($ToastTest -like 'ok*') $(if ($ToastTest -like 'ok*') { 'Minimap angle set to Top down.' } else { '' }) -Freeze:($ToastTest -notlike '*anim') -Close }   # 'okanim' / 'failanim': run the real animations
    if ($LookFor) {
        # the Looks card, drawn on its own (a popup can't be captured in a window shot)
        $it = @($ui.Looks.Items | Where-Object { $_.Resources['vmlpop'] -and $_.Resources['vmlpop'].File -like "*\$LookFor.jpg" })[0]
        if (-not $it) { "SELFTEST FAILED: no card for $LookFor"; return }
        $d = $it.Resources['vmlpop']; $tip = New-PreviewCard; Set-PreviewCard $tip $d.File $d.Title $d.Text ''
        $TipFor = '-'
    }
    if ($TipFor) {
        $S.Previews = $true
        $m = @($S.Data.mods | Where-Object name -eq $TipFor)[0]
        $b = if ($m.variantOf) { @($S.Data.mods | Where-Object name -eq $m.variantOf)[0] } else { $m }
        # a popup can't be captured in a window shot, so draw the pop-out card itself (or the plain tip without a picture)
        $f = if ($LookFor) { $null } else { Get-PreviewPath $m $b }
        if ($LookFor) { } elseif ($f) { $tip = New-PreviewCard; Set-PreviewCard $tip $f (Get-Nice $m.title) (Get-FullTip $m) (T 'gui_preview_click') }
        else {
            $tip = New-Object Windows.Controls.Border
            $tip.Background = Brush '#F0202024'; $tip.BorderBrush = Brush '#40FFFFFF'; $tip.BorderThickness = '1'; $tip.Padding = '10'
            $tb = New-Text (New-Tip $m $b '') '#E9EBEE' 12; $tb.TextWrapping = 'Wrap'; $tb.MaxWidth = 440; $tip.Child = $tb
        }
        $win.Background = Brush '#1A1A1E'
        $win.Content = $tip
        $win.SizeToContent = 'WidthAndHeight'
    }
    $win.Left = -10000; $win.ShowInTaskbar = $false; $win.Show()
    $win.UpdateLayout()
    [Windows.Threading.Dispatcher]::CurrentDispatcher.Invoke([Action] {}, [Windows.Threading.DispatcherPriority]::ApplicationIdle)
    if ($IsSeasons -and -not ($TipFor -or $LookFor)) { $script:SeasonFx.SetSize($ui.FxFront.ActualWidth, $ui.FxFront.ActualHeight); $script:SeasonFx.Warm(4.2); $win.UpdateLayout() }
    if ($script:Scroller) { $win.UpdateLayout(); $script:Scroller.SetPos(40); $script:Scroller.Frame(1.0, 0); $script:LoaderScroller.SetPos(40); $script:LoaderScroller.Frame(1.0, 0); $win.UpdateLayout() }   # the season in full swing
    $c = $win.Content
    $bmp = New-Object Windows.Media.Imaging.RenderTargetBitmap ([int]$win.ActualWidth), ([int]$win.ActualHeight), 96, 96, ([Windows.Media.PixelFormats]::Pbgra32)
    $vis = New-Object Windows.Media.DrawingVisual
    $dc = $vis.RenderOpen(); $dc.DrawRectangle($win.Background, $null, (New-Object Windows.Rect 0, 0, $win.ActualWidth, $win.ActualHeight)); $dc.Close()
    $bmp.Render($vis); $bmp.Render($c)
    $enc = New-Object Windows.Media.Imaging.PngBitmapEncoder
    $enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($bmp))
    $fs = [IO.File]::Create($SelfTestPng); $enc.Save($fs); $fs.Close()
    $win.Close()
    "rendered $SelfTestPng"
    return
}
# set things up while playing, quit, hit Apply: the core notices the game closing (or starting) by itself, so Apply
# comes back without a refresh and your picks stay put (the banner follows in Update-Buttons)
Start-GameWatch
# ---- -TestKeys (dummy folder only): click through the window without showing it, then print what happened ----
function Invoke-Key([string]$K) { $false }
function Send-TestToken([string]$Token) {
    $kind, $a, $b = $Token -split ':', 3
    switch ($kind) {
        'Btn' { if ($ui[$a].IsEnabled) { $ui[$a].RaiseEvent((New-Object Windows.RoutedEventArgs ([Windows.Controls.Primitives.ButtonBase]::ClickEvent))) } }
        'Choice' { foreach ($c in $S.Controls) { if ($c.Tag.Key -eq $a -and $c -is [Windows.Controls.ComboBox]) { $c.SelectedIndex = [int]$b } } }
        'Tab' { if (-not $Classic) { $ui.MainTabs.SelectedIndex = [int]$a } }
        'Switch' { foreach ($c in $S.Controls) { if ($c.Tag -is [hashtable] -and $c.Tag.Key -eq $a -and $c -is [Windows.Controls.Primitives.ToggleButton]) { $c.IsChecked = -not $c.IsChecked; $c.RaiseEvent((New-Object Windows.RoutedEventArgs ([Windows.Controls.Primitives.ButtonBase]::ClickEvent))) } } }
        'Pick' { foreach ($c in $S.Controls) { if ($c -is [Windows.Controls.ComboBox] -and $c.Tag.Key -eq $a) { $c.SelectedIndex = [int]$b } } }
        'Profile' { $ui.Profiles.SelectedIndex = [int]$a }
        'SaveProfile' { Save-CurrentProfile $a }
        'Set' { $ui[$a].SelectedIndex = [int]$b; [void]$S.LogLines.Add('queued: ' + (@($S.SetPending.Keys) -join ', ') + ' | ' + $ui.BtnApply.Content + ' | ' + ($ui[$a + 'Label'].Text)) }   # Set:<dropdown>:<i>, e.g. Set:Marker:2
    }
}
function Get-TestState([string]$What) {
    if ($What -ne 'end') { return ('Apply enabled: ' + $ui.BtnApply.IsEnabled) }
    'SEL: ' + ((@($S.Sel.GetEnumerator() | Sort-Object Key | ForEach-Object { "$($_.Key)=$($_.Value)" })) -join ' ')
    'INSTALLED: ' + ((@($S.Data.mods | Where-Object { $_.state -ne 'available' } | ForEach-Object { $_.name })) -join ' ')
    'APPLY: ' + $ui.BtnApply.Content + ' (' + $ui.BtnApply.IsEnabled + ')'
    'TOAST: ' + $(if ($ui.Toast.Opacity -gt 0) { $ui.ToastText.Text + ' ' + $ui.ToastSub.Text } else { '-' })
    foreach ($l in @($ui.Log.Text -split "`r?`n" | Where-Object { $_ }) | Select-Object -Last 6) { 'LOG: ' + $l }
}
if ($TestKeys) { Start-TestKeys 980 760; return }
$win.Add_ContentRendered({ if ($IsSeasons) { $script:SeasonFx.SetSize($ui.FxFront.ActualWidth, $ui.FxFront.ActualHeight); $script:SeasonFx.Start() }; if ($script:Scroller) { $script:Scroller.Start() }; if ($script:LoaderScroller) { $script:LoaderScroller.Start() }; Set-BusyWord $true; Load-Data })   # no music in the normal window (the other looks keep it)
[void]$win.ShowDialog()
