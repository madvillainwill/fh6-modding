<#
.SYNOPSIS
  The vibecheck mod installer as a 16-bit rooftop run at night (the Runner look): our rabbit in a pink racing
  jacket and shades sprints across the rooftops, leaps the gaps, grinds the neon rails in a shower of sparks and
  snags the nine spinning letters of ViBECHECK, each lighting up in the corner; a billboard carries the loader's
  name and version, and STAGE CLEAR flashes before the run starts over. Square window, easy to read: sections down
  the left, a checkbox per mod, a dropdown for its version, settings as dropdowns.
  Same jobs and back end as every loader: Mod-Menu.ps1's non-interactive modes, so every install still goes through
  Deploy-Mod.ps1 / Restore-Vanilla.ps1 with backups, records and checks.
  Engine: scripts\VML.Core.ps1, menu: scripts\VML.Panel.ps1, tune: scripts\music_runner.mp3 if you have one, else
  tools\make_retro_tune.py --style pinball.
  Keys: Up/Down pick, Space/Enter switch, Left/Right version, Q/E section, A apply, F fix, X remove all,
  P profile, R refresh, T text menu, N normal window, M music, V previews, L log, Esc quit.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-Runner.ps1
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

# The Runner look's scene: a 16-bit rooftop run at night, 24 s, repeating exactly. Our rabbit in a pink racing jacket
# and shades sprints across the city's rooftops at full tilt: leaps the gaps, grinds the neon rails in a shower of
# sparks, and snags the nine spinning letters of ViBECHECK on the way, each one lighting up in the corner. A billboard
# on the longest roof carries the loader's name and version; when the last letter is in, STAGE CLEAR flashes and the
# run starts over. Everything but the text is drawn at a quarter size and blown up with hard pixel edges.
if (-not ('RooftopRun' -as [type])) {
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
public class RooftopRun {
    public const double Loop = 24;
    const double PX = 2.5; const int NW = 352, NH = 120;
    const double V = 72, L = V * Loop, RX = 96;      // run speed (native px a second), the level's length, the rabbit's screen x
    Canvas scene; double W, H;
    List<double> sx0 = new List<double>(), sx1 = new List<double>(), sy = new List<double>(); List<bool> rail = new List<bool>();
    Image level, far, mid, rabbit; BitmapSource[] rf = new BitmapSource[8];
    Canvas[] coin = new Canvas[9]; ScaleTransform[] coinSpin = new ScaleTransform[9]; double[] coinX = new double[9], coinY = new double[9], coinT = new double[9];
    Ellipse[] burst = new Ellipse[9]; TextBlock[] hudLit = new TextBlock[9]; TextBlock score, clear;
    Rectangle[] sparks = new Rectangle[12]; Canvas board; double boardX, boardY; TextBlock boardText;
    Ellipse shadow;
    Stopwatch sw = Stopwatch.StartNew(); double last = -1;
    const string Word = "ViBECHECK";

    static Color C(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
    static SolidColorBrush B(string hex) { var b = new SolidColorBrush(C(hex)); b.Freeze(); return b; }
    static double Wrap(double v, double p) { v %= p; if (v < 0) v += p; return v; }
    static double Clamp(double v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }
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

    // the rooftops: widths, gaps and heights from a fixed seed, the last gap closing the loop
    void BuildLevel() {
        var rnd = new Random(42); double x = 0; int i = 0;
        while (true) {
            double w = 70 + rnd.Next(70), g = 26 + rnd.Next(18), y = 74 + rnd.Next(18);
            bool r = (i == 3 || i == 8);
            if (r) { w = 90; y = 70; }
            if (x + w + g > L - 60) { w = L - x - 34; g = 34; sx0.Add(x); sx1.Add(x + w); sy.Add(y); rail.Add(false); break; }
            sx0.Add(x); sx1.Add(x + w); sy.Add(y); rail.Add(r); x += w + g; i++;
        }
    }
    BitmapSource LevelArt() {
        var c = new Canvas(); int n = sx0.Count; var rnd = new Random(9);
        string[] walls = { "#2A1E48", "#30224F", "#261A42", "#342656" };
        for (int copy = 0; copy < 2; copy++) {
            double o = copy * L;
            for (int i = 0; i < n; i++) {
                double x0 = o + sx0[i], x1 = o + sx1[i], y = sy[i];
                if (rail[i]) {     // a neon rail between two short posts, nothing under it
                    for (double px = x0 + 6; px < x1; px += 28) R(c, px, y + 1, 2, NH - y, B("#24183A"));
                    R(c, x0, y, x1 - x0, 1.5, B("#FF2BD6")); R(c, x0, y + 1.5, x1 - x0, 0.8, B("#7A1366"));
                    continue;
                }
                R(c, x0, y, x1 - x0, NH - y, B(walls[i % walls.Length]));
                R(c, x0, y, x1 - x0, 2, B("#5A4888")); R(c, x0 - 1, y - 1, x1 - x0 + 2, 1, B("#8A76C0"));   // the ledge
                for (double wy = y + 6; wy < NH - 2; wy += 6) for (double wx = x0 + 4; wx < x1 - 4; wx += 6) {
                    int k = rnd.Next(5); if (k == 0) R(c, wx, wy, 2, 3, B("#FFD27A")); else if (k == 1) R(c, wx, wy, 2, 3, B("#3A2C5A"));
                }
                if (i % 3 == 1) { R(c, x0 + 8, y - 8, 10, 8, B("#2C2240")); R(c, x0 + 9, y - 9, 8, 1, B("#4E3E74")); }   // a roof box
                if (i % 4 == 2) { R(c, x1 - 14, y - 16, 1, 16, B("#2C2240")); R(c, x1 - 14, y - 17, 1, 1, B("#FF3A3A")); }   // an antenna
                if (i % 2 == 0) { string[] neon = { "#00D1C1", "#A66BFF", "#FFB347" }; R(c, x0 + 3, y + 3, Math.Min(30, x1 - x0 - 6), 1, B(neon[(i / 2) % 3])); }
            }
        }
        return Pixelate(c, (int)(L + NW), NH);
    }
    static BitmapSource Skyline(int seed, string body, string win, int baseY, int minH, int maxH, int step) {
        var c = new Canvas();
        for (int k = 0; k < 2; k++) {
            var r2 = new Random(seed);
            for (int x = 0; x < NW; x += step + r2.Next(step)) {
                int h = minH + r2.Next(maxH - minH), w = step + r2.Next(step);
                R(c, k * NW + x, baseY - h, w, h + 40, B(body));
                for (int q = 0; q < w * h / 60; q++) if (r2.Next(2) == 0) R(c, k * NW + x + 1 + r2.Next(Math.Max(1, w - 2)), baseY - h + 2 + r2.Next(Math.Max(1, h - 2)), 1, 1, B(win));
            }
        }
        return Pixelate(c, NW * 2, NH);
    }
    // our rabbit, 20 x 28, facing right: tall ears, shades, pink racing jacket with a teal stripe, black pants, white kicks
    // frames 0-3 run, 4 jump up, 5 falling, 6 grind, 7 landed crouch
    static BitmapSource Rabbit(int f) {
        var c = new Canvas(); var fur = B("#F4F1FF"); var inner = B("#FF9BD8"); var blk = B("#0B0B14"); var pink = B("#FF2BD6"); var teal = B("#00D1C1"); var dk = B("#C2189F");
        double bob = (f == 1 || f == 3) ? -1 : 0, crouch = f == 7 ? 2 : (f == 6 ? 1 : 0);
        double earA = f == 4 ? 25 : (f == 5 ? -15 : (f == 6 ? 35 : 12 + (f % 2) * 8));
        foreach (double ex in new double[] { 8, 11 }) {
            var ear = new Canvas(); R(ear, -1.5, -11, 3, 11, fur); R(ear, -0.5, -9, 1, 7, inner);
            ear.RenderTransform = new RotateTransform(earA + (ex - 8) * 3); Canvas.SetLeft(ear, ex); Canvas.SetTop(ear, 8 + bob + crouch); c.Children.Add(ear);
        }
        R(c, 6, 7 + bob + crouch, 8, 7, fur); R(c, 13, 10 + bob + crouch, 2, 2, fur);            // head and snout
        R(c, 9, 9 + bob + crouch, 6, 1.6, blk); R(c, 14.5, 11 + bob + crouch, 1, 1, inner);        // shades, nose
        R(c, 6, 14 + bob + crouch, 8, 7 - crouch, pink); R(c, 6, 17 + bob, 8, 1, teal); R(c, 9, 14 + bob + crouch, 1, 4, B("#FFFFFF"));   // jacket
        if (f == 4 || f == 5) { R(c, 13, 12 + bob, 3, 2, dk); R(c, 3, 15 + bob, 3, 2, dk); }      // arms up / back
        else if (f == 6) { R(c, 13, 15, 4, 2, dk); R(c, 2, 15, 4, 2, dk); }                          // arms out for balance
        else { int a = f % 2 == 0 ? 1 : -1; R(c, 10 + a * 2, 16 + bob, 3, 2, dk); R(c, 4 - a, 16 + bob, 3, 2, dk); }
        double[] l1 = { 0, 3, 0, -3, 2, -1, 1, 0 }, l2 = { 0, -3, 0, 3, -2, 2, -1, 0 };
        double ly = 21 + bob, lh = (f == 7) ? 4 : 5;
        R(c, 7 + l1[f], ly, 2.5, lh, blk); R(c, 10.5 + l2[f], ly, 2.5, lh, blk);                     // legs
        R(c, 6.5 + l1[f], ly + lh, 4, 2, fur); R(c, 10 + l2[f], ly + lh, 4, 2, fur);                // kicks
        R(c, 3, 18 + bob, 3, 3, fur);                                                                // tail
        return Pixelate(c, 20, 28);
    }

    public RooftopRun(Canvas scene, double w, double h) {
        this.scene = scene; W = w; H = h;
        BuildLevel();
        var sky = new Canvas();
        string[] bands = { "#08051C", "#0E0828", "#160B34", "#200E40", "#2C114C", "#3C1458", "#521862", "#6A1E6A" };
        for (int i = 0; i < bands.Length; i++) R(sky, 0, i * 12, NW, 12, B(bands[i]));
        var rnd = new Random(3); for (int i = 0; i < 60; i++) R(sky, rnd.Next(NW), rnd.Next(70), 1, 1, B(rnd.Next(4) == 0 ? "#FFFFFF" : "#8A7AB8"));
        E(sky, 290, 22, 14, 14, B("#FFE6F6")); E(sky, 285, 19, 3, 3, B("#F0CDE6")); E(sky, 294, 26, 2, 2, B("#F0CDE6"));
        Show(Pixelate(sky, NW, NH), 0, 0);
        E(scene, 290 * PX, 22 * PX, 110, 110, Glow(C("#FF9BEA"), 40));
        far = Show(Skyline(17, "#1B1236", "#6A5A9A", 96, 18, 50, 14), 0, 0);
        mid = Show(Skyline(29, "#100A20", "#C9A05A", 104, 24, 46, 20), 0, 0);
        E(scene, W / 2, 98 * PX, 560, 70, Glow(C("#FF2BD6"), 30));
        level = Show(LevelArt(), 0, 0);
        // the billboard on the longest roof
        int big = 0; for (int i = 1; i < sx0.Count; i++) if (!rail[i] && sx1[i] - sx0[i] > sx1[big] - sx0[big]) big = i;
        boardX = (sx0[big] + sx1[big]) / 2; boardY = sy[big];
        board = new Canvas(); scene.Children.Add(board);
        R(board, -60, -40, 4, 40, B("#2C2240")); R(board, 56, -40, 4, 40, B("#2C2240"));
        var panel = R(board, -100, -96, 200, 58, B("#0A0614")); panel.Stroke = B("#00D1C1"); panel.StrokeThickness = 2; panel.RadiusX = panel.RadiusY = 3;
        panel.Effect = new DropShadowEffect { Color = C("#00D1C1"), BlurRadius = 12, ShadowDepth = 0, Opacity = 0.9 };
        boardText = new TextBlock(); boardText.FontFamily = new FontFamily("Bahnschrift SemiBold, Segoe UI"); boardText.FontSize = 13; boardText.Foreground = B("#E9FFFD");
        boardText.Width = 188; boardText.TextAlignment = TextAlignment.Center; boardText.TextWrapping = TextWrapping.Wrap; Canvas.SetLeft(boardText, -94); Canvas.SetTop(boardText, -88); board.Children.Add(boardText);
        // the letters float at the top of the first nine jumps
        int k = 0;
        for (int i = 0; i < sx0.Count - 1 && k < 9; i++) {
            double gx = (sx1[i] + sx0[i + 1]) / 2, gy = Math.Min(sy[i], sy[i + 1]) - JumpH(i) - 6;
            coinX[k] = gx; coinY[k] = gy; coinT[k] = Wrap(gx - RX, L) / V;
            var g = new Canvas(); coinSpin[k] = new ScaleTransform(1, 1); g.RenderTransform = coinSpin[k];
            E(g, 0, 0, 16, 16, Glow(C("#FFD23F"), 120));
            var disc = new Ellipse(); disc.Width = disc.Height = 22; disc.Fill = B("#FFD23F"); disc.Stroke = B("#8A5A10"); disc.StrokeThickness = 2; Canvas.SetLeft(disc, -11); Canvas.SetTop(disc, -11); g.Children.Add(disc);
            var t = new TextBlock(); t.Text = Word.Substring(k, 1); t.FontFamily = new FontFamily("Arial Black"); t.FontSize = 13; t.Foreground = B("#5A2A00");
            t.Measure(new Size(99, 99)); Canvas.SetLeft(t, -t.DesiredSize.Width / 2); Canvas.SetTop(t, -t.DesiredSize.Height / 2 - 0.5); g.Children.Add(t);
            scene.Children.Add(g); coin[k] = g;
            var b = new Ellipse(); b.Stroke = B("#FFE680"); b.StrokeThickness = 2; scene.Children.Add(b); burst[k] = b;
            k++;
        }
        for (int i = 0; i < 8; i++) rf[i] = Rabbit(i);
        shadow = E(scene, 0, 0, 16, 3, B("#66000000"));
        rabbit = Show(rf[0], RX - 10, 50);
        for (int i = 0; i < sparks.Length; i++) sparks[i] = R(scene, 0, 0, 4, 4, B(i % 2 == 0 ? "#FFE680" : "#FF9BEA"));
        // the HUD: letters top left, score top right, STAGE CLEAR
        for (int i = 0; i < 9; i++) {
            var dim = new TextBlock(); dim.Text = Word.Substring(i, 1); dim.FontFamily = new FontFamily("Arial Black"); dim.FontSize = 20; dim.Foreground = B("#3A2C5A");
            Canvas.SetLeft(dim, 14 + i * 22); Canvas.SetTop(dim, 26); scene.Children.Add(dim);
            var lit = new TextBlock(); lit.Text = dim.Text; lit.FontFamily = dim.FontFamily; lit.FontSize = 20; lit.Foreground = B("#FFD23F");
            lit.Effect = new DropShadowEffect { Color = C("#FF8A00"), BlurRadius = 8, ShadowDepth = 0, Opacity = 1 };
            Canvas.SetLeft(lit, 14 + i * 22); Canvas.SetTop(lit, 26); scene.Children.Add(lit); hudLit[i] = lit;
        }
        score = new TextBlock(); score.FontFamily = new FontFamily("Consolas"); score.FontWeight = FontWeights.Bold; score.FontSize = 18; score.Foreground = B("#FFFFFF");
        score.Effect = new DropShadowEffect { Color = C("#000000"), BlurRadius = 2, ShadowDepth = 1.5, Opacity = 1 };
        Canvas.SetLeft(score, W - 190); Canvas.SetTop(score, 28); scene.Children.Add(score);
        clear = new TextBlock(); clear.Text = "STAGE CLEAR!"; clear.FontFamily = new FontFamily("Arial Black"); clear.FontStyle = FontStyles.Italic; clear.FontSize = 46; clear.Foreground = B("#FFFFFF");
        clear.Effect = new DropShadowEffect { Color = C("#FF2BD6"), BlurRadius = 18, ShadowDepth = 0, Opacity = 1 };
        clear.Measure(new Size(2000, 200)); Canvas.SetLeft(clear, (W - clear.DesiredSize.Width) / 2); Canvas.SetTop(clear, 104); scene.Children.Add(clear);
        SetBanner("ViBECHECK MOD LOADER (VML)");
    }
    double JumpH(int i) { return 16 + (sx0[(i + 1) % sx0.Count] + (i + 1 == sx0.Count ? L : 0) - sx1[i]) * 0.35; }

    public void SetBanner(string text) { boardText.Text = text; }
    public void Start() { CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) { double t = sw.Elapsed.TotalSeconds; double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t; Frame(t, dt); }

    // where the rabbit is at level x: on a roof, on a rail, or in the air between two
    void Pose(double x, out double y, out int frame, out bool grind) {
        x = Wrap(x, L); int n = sx0.Count; grind = false;
        for (int i = 0; i < n; i++) {
            double a = sx0[i], b = sx1[i], na = (i + 1 < n) ? sx0[i + 1] : sx0[0] + L, ny = sy[(i + 1) % n];
            double t0 = b - 3, t1 = na + 3;
            if (x >= a + 3 && x < t0) {
                y = sy[i]; grind = rail[i];
                frame = grind ? 6 : (x - a < 8 && i > 0 ? 7 : (int)(Wrap(x, 24) / 6));
                return;
            }
            if (x >= t0 && x < t1) {
                double s = (x - t0) / (t1 - t0); y = sy[i] + (ny - sy[i]) * s - JumpH(i) * 4 * s * (1 - s);
                frame = s < 0.5 ? 4 : 5; return;
            }
        }
        // before the first roof's landing point: still landing from the last jump of the loop
        double s0 = (x + L - (sx1[n - 1] - 3)) / (sx0[0] + L + 3 - (sx1[n - 1] - 3));
        y = sy[n - 1] + (sy[0] - sy[n - 1]) * s0 - JumpH(n - 1) * 4 * s0 * (1 - s0); frame = 5;
    }

    public void Frame(double t, double dt) {
        double c = Wrap(t, Loop), off = V * c;
        Canvas.SetLeft(level, -Math.Round(Wrap(off, L)) * PX);
        Canvas.SetLeft(far, -Math.Round(Wrap(c / Loop * 2, 1) * NW) * PX);
        Canvas.SetLeft(mid, -Math.Round(Wrap(c / Loop * 6, 1) * NW) * PX);
        double y; int f; bool grind;
        Pose(off + RX, out y, out f, out grind);
        rabbit.Source = rf[f];
        Canvas.SetTop(rabbit, Math.Round(y - 28) * PX);
        Canvas.SetLeft(shadow, (RX - 3) * PX - 16); Canvas.SetTop(shadow, y * PX - 3); shadow.Opacity = (f == 4 || f == 5) ? 0 : 1;
        for (int i = 0; i < sparks.Length; i++) {
            double a = Wrap(c * 6 + i / (double)sparks.Length, 1);
            Canvas.SetLeft(sparks[i], (RX - 2 - 24 * a + (i % 3) * 3) * PX); Canvas.SetTop(sparks[i], (y - 1 - 10 * a * (1 - a) * 4 + (i % 2) * 2) * PX);
            sparks[i].Opacity = grind ? 1 - a : 0;
        }
        // letters: spin, get snagged, light up top left
        int got = 0;
        for (int k = 0; k < 9; k++) {
            if (coin[k] == null) { hudLit[k].Opacity = 0; continue; }
            double since = c - coinT[k], sxp = Wrap(coinX[k] - off, L);
            if (sxp > L - 60) sxp -= L;
            bool taken = since >= 0 && c < 23.2;
            coinSpin[k].ScaleX = 0.2 + 0.8 * Math.Abs(Math.Cos(2 * Math.PI * (c / 2.4 + k * 0.11)));
            Canvas.SetLeft(coin[k], sxp * PX); Canvas.SetTop(coin[k], (coinY[k] + Math.Sin(2 * Math.PI * c / 1.5 + k) * 1.5) * PX);
            coin[k].Opacity = taken ? 0 : 1;
            if (since >= 0 && since < 0.45) { double r = 10 + 34 * since / 0.45; burst[k].Width = burst[k].Height = r * 2; Canvas.SetLeft(burst[k], sxp * PX - r); Canvas.SetTop(burst[k], coinY[k] * PX - r); burst[k].Opacity = 1 - since / 0.45; }
            else burst[k].Opacity = 0;
            bool lit = since >= 0;
            hudLit[k].Opacity = lit ? (c > 23.2 ? (Wrap(c, 0.2) < 0.1 ? 1 : 0.3) : 1) : 0;
            if (lit) got++;
        }
        score.Text = string.Format("SCORE {0:000000}", got * 1000 + (int)(off * 10) / 50 * 50);
        clear.Opacity = c > 23.0 ? Clamp((c - 23.0) / 0.15) * (c > 23.85 ? Clamp((24 - c) / 0.15) : 1) : 0;
        double bx = Wrap(boardX - off, L); if (bx > L - 120) bx -= L;
        Canvas.SetLeft(board, bx * PX); Canvas.SetTop(board, boardY * PX);
        board.Visibility = (bx > -60 && bx < NW + 60) ? Visibility.Visible : Visibility.Hidden;
    }
}
'@
}

$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="VML runner" Width="896" Height="919" MinWidth="460" MinHeight="470" WindowStartupLocation="CenterScreen"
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
        <Canvas.Background><SolidColorBrush Color="#08051C"/></Canvas.Background>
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
$icon = Join-Path $Root 'tools\launcher\vibecheck_runner.ico'   # its own icon (tools\make_loader_icons.py)
if (-not (Test-Path -LiteralPath $icon)) { $icon = Join-Path $Root 'tools\launcher\vibecheck.ico' }
if (Test-Path -LiteralPath $icon) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$icon) } catch { } }

$VmlName = 'runner'
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
. (Join-Path $PSScriptRoot 'VML.Panel.ps1')

# ---- the attract screen ----
$fx = New-Object RooftopRun $ui.Scene, 880, 300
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
    for ($i = 0; $i -lt [RooftopRun]::Loop * $fps; $i++) {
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
$win.Add_ContentRendered({ $fx.Start(); Initialize-Music (Join-Path $PSScriptRoot 'pinball_tune.wav') 'pinball'; Load-Data })
[void]$win.ShowDialog()
Wait-MusicFade
