<#
.SYNOPSIS
  The vibecheck mod installer as a slow night cruise towards a neon city (the ViBECiTY look, once called Retro): a lit skyline, sodium
  lamps, a red Supra pulling away into the lights and a yellow RX-7 coming out of them, a chrome ViBECHECK with a
  palette-cycling edge, and music (M mutes it). Square window, easy to read: section tabs, a checkbox per
  mod, a dropdown for its version, settings as dropdowns.
  Same jobs and back end as the normal window (Install-Gui.ps1): Mod-Menu.ps1's non-interactive modes, so every
  install still goes through Deploy-Mod.ps1 / Restore-Vanilla.ps1 with backups, records and checks.
  Engine: scripts\VML.Core.ps1, menu: scripts\VML.Panel.ps1, tune: tools\make_retro_tune.py --style glitch (shared by every installer window).
  Keys: Up/Down pick, Space/Enter switch, Left/Right version, Q/E section, A apply, F fix, X remove all,
  P profile, R refresh, T text menu, N normal window, M music, V previews, L log, Esc quit.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-Retro.ps1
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
    [string]$SceneAt,          # with -SelfTestPng: the moment of the 36 s loop to draw (seconds)
    [string]$Scene,            # which version of the scene: city / close / desert / alt (default: the last one picked)
    [string]$SongAt,           # with -SelfTestPng: dance the logo to the song's cues at this song time (seconds)
    [string]$GifOut            # render the 36 s night cruise as a seamlessly looping GIF and exit (no window, no music)
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Xaml

$Root = Split-Path $PSScriptRoot -Parent
$Menu = Join-Path $PSScriptRoot 'Mod-Menu.ps1'
$Pass = ''
if ($ConfigPath) { $Pass += " -ConfigPath `"$ConfigPath`"" }
if ($ModsPath) { $Pass += " -ModsPath `"$ModsPath`"" }

# The Retro look's scene: a night cruise towards a neon city, 36 s, repeating exactly. The camera chases the red
# Supra (from behind) while the skyline rises out of the horizon; both roll to a stop, the turbo spools (the car
# shakes, a few puffs), it backfires and launches off into the city lights. A glint at the far end, and the yellow
# RX-7 comes out of the city towards us (pop-ups up).
# The camera backs up with the RX-7 for a while (the city sinks again), the RX-7 takes off past us, and the Supra
# rolls back in from behind as the camera turns forward again. Every part is a function of the time in the loop
# (the camera travels as far forward as back), so a 36 s GIF loops seamlessly. They drive on the left.
# The ViBECHECK letters dance to the song when it has cues (tools\make_music_cues.py): each synth note bounces a
# letter (low notes left, high right), each kick drum makes the whole logo jump; without cues they ripple gently.
if (-not ('CityCruise' -as [type])) {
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
public class CityCruise {
    // VIBUNNY (the club mascot, the user's own art, smooth like the cars: tools\make_vibunny.py) standing on the bridge's
    // sidewalk on our right, to scale with the road; the camera passes her and backs away from her like everything else
    Image roadside; BitmapSource[] roadFrames; double roadFps = 12; const double ROAD_AT = 12.75;
    // the bridge: a sidewalk each side, a railing with a neon top rail, water below with the city's reflection rippling
    // in it, the moon's glitter, and neon glints scattered on the water
    Rectangle[] sideL, sideR, reflL, reflR; ImageBrush[] reflBL, reflBR; BitmapSource cityPic; const int REFL = 26;
    Polygon[] rails = new Polygon[4]; Rectangle[] posts; double[] postSide; const int POSTS = 40; const double POST_GAP = 0.3, POST_FAR = POSTS * 0.3 / 2;
    Rectangle[] moonGlint = new Rectangle[10]; Rectangle[] glints = new Rectangle[36]; double[] glintZ = new double[36], glintL = new double[36], glintPh = new double[36];
    bool bridge;
    // the road: the bridge is four lanes (the two heroes in the inner ones, traffic in the outer ones); the desert road two
    double HWR = 300, LANE = 120, RAILX = 336;
    Rectangle[] laneL, laneR;
    // the tunnel at the near end of the bridge (world depth TUN_A..TUN_B): the camera drives through it at the start of
    // the loop, lights streaking overhead, and bursts out onto the bridge; it backs through it again with the RX-7
    const double TUN_A = 1.6, TUN_B = 5.2, TUN_H = 330; const int TUN_K = 36;
    Polygon[] tWallL = new Polygon[TUN_K], tWallR = new Polygon[TUN_K], tRoof = new Polygon[TUN_K];
    Rectangle[] tLamp = new Rectangle[30]; Ellipse[] tLampGlow = new Ellipse[30], tFloor = new Ellipse[10]; Path portal, portalNeon;
    bool InTunnel(double worldZ) { return bridge && worldZ >= TUN_A && worldZ <= TUN_B; }
    public const double Loop = 36;
    const double CH = 9, TR = 8.5, ZF = 0.88;   // how long the camera chases the Supra, how long it backs up with the RX-7, how close it follows
    const double V = 1.0;                       // camera cruising speed (depth units a second)
    const double U = 10.75 / 10.25;             // its reversing speed: as far back as forward each loop
    Canvas scene; double W, H, horizon, baseY;
    Rectangle[] stars; double[] starPh;
    List<Rectangle> windows = new List<Rectangle>(); List<int> winSeed = new List<int>();
    List<Rectangle> neon = new List<Rectangle>(); Rectangle beacon, cityGlow;
    Canvas farCity, midCity; ScaleTransform farScale, midScale; TranslateTransform farMove, midMove;
    Rectangle[] road, edgeL, edgeR, dash, ground; int rows;
    Canvas[] lamps; int[] lampSide; Ellipse[] lampPool; const int LAMPS = 8; const double LAMP_GAP = 1.5, LAMP_FAR = LAMPS * 1.5;
    Canvas carA, carB; ScaleTransform aScale, bScale; double aW, aH, bW, bH;
    string variant = "city"; double CS = 0.47;   // which version of the scene, and how big the cars are
    Color gA0 = C("#0C0A16"), gB0 = C("#0E0B1A"), rA0 = C("#1A1626"), rB0 = C("#1E192C"), haze0 = C("#3B1258");
    Rectangle skyFlash; Polygon bolt;
    Ellipse aGlowL, aGlowR, aHaloL, aHaloR, aUnder, bPool, bLampL, bLampR, glintGlow;
    Canvas flame; ScaleTransform flameScale; Rectangle[] puffs = new Rectangle[4]; Rectangle[] dust = new Rectangle[12];
    class Tread { public Rectangle[] L; public double Sp; }
    List<Tread> treadA = new List<Tread>(), treadB = new List<Tread>(); double bFix = 1;
    Polygon glint; ScaleTransform glintScale; double supraX, supraY; Polygon flareStar; ScaleTransform flareStarSize = new ScaleTransform(1, 1);
    Rectangle flareStreak; Ellipse flareCore; Ellipse[] flareGhosts = new Ellipse[4];
    List<TranslateTransform> letterMove = new List<TranslateTransform>(); TranslateTransform logoJump = new TranslateTransform();
    SolidColorBrush edge; TranslateTransform shine; double logoW; Color[] cycle;
    MediaPlayer player; double[] noteT = new double[0]; int[] noteL = new int[0]; double[] kickT = new double[0];
    double lastPos = -1, lastMoved = -10;
    Stopwatch sw = Stopwatch.StartNew(); double last = -1;

    static Color C(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
    static SolidColorBrush B(string hex) { var b = new SolidColorBrush(C(hex)); b.Freeze(); return b; }
    static Color Lerp(Color a, Color b, double f) { if (f < 0) f = 0; if (f > 1) f = 1; return Color.FromRgb((byte)(a.R + (b.R - a.R) * f), (byte)(a.G + (b.G - a.G) * f), (byte)(a.B + (b.B - a.B) * f)); }
    Rectangle Rect(Canvas into, double x, double y, double w, double h, Brush b) { var r = new Rectangle(); r.Width = w; r.Height = h; r.Fill = b; Canvas.SetLeft(r, x); Canvas.SetTop(r, y); into.Children.Add(r); return r; }
    static int Hash(int a, int b) { unchecked { int h = a * 73856093 ^ b * 19349663; h ^= h >> 13; h *= 0x5bd1e995; h ^= h >> 15; return h & 0x7fffffff; } }
    static double Wrap(double v, double p) { v %= p; if (v < 0) v += p; return v; }
    static double Clamp(double v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }
    static double Ease(double f) { f = Clamp(f); return f * f * (3 - 2 * f); }
    static double Hermite(double x, double p0, double p1, double m0, double m1) {
        double x2 = x * x, x3 = x2 * x;
        return (2 * x3 - 3 * x2 + 1) * p0 + (x3 - 2 * x2 + x) * m0 + (-2 * x3 + 3 * x2) * p1 + (x3 - x2) * m1;
    }

    // our own fallback cars (pixel grids, mirrored halves) for when the picture cars aren't there
    static string[] RearHalf = {
        "...........KKKKKKKKK", "..........KBBBBBBBBB", ".........KBGHGGGGGGG", "........KBGGHGGGGGGG", ".......KBBGGGGGGGGGG",
        "KKKKKKKKKKKKKKKKKKKK", "KSSSSSSSSSSSSSSSSSSS", "KKKKKBKKKKKKKKKKKKKK", ".KLLLLLLLLLLLLLLLLLL", "KBrRRrBrRRrBBBBBBBBB",
        "KBRWRRBRWRRBBBKKKKKK", "KBRRRRBRRRRBBBKWWWWW", "KBrRRrBrRRrBBBKWWWWW", "KBBBBBBBBBBBBBKKKKKK", "KSSSSSSSSSSSSSSSSSSS",
        "KSSSEEESSSSSSSSSSSSS", ".KDDDDKKKKKKKKKKKKKK", ".KDDDD..............", "..DDD..............." };
    static string[] FrontHalf = {
        "...........KKKKKKKKK", "..........KGGGGGGGGG", ".........KGHGGGGGGGG", "........KGGHGGGGGGGG", ".......KBBBBBBBBBBBB",
        ".....KKBBBBBBBBBBBBB", "KKKKKBLLLLLLLLLLLLLL", "KYYYKBBBBBBBBBBBBBBB", "KYWYKBBBKKKKKKKKKKKK", "KYYYKBBBKSKSKSKSKSKS",
        "KBBBBBBBKKKKKKKKKKKK", "KSSSSSSSSSSSSSSSSSSS", "KSSOOOSSSSSSSSKKKKKK", ".KDDDDKKKKKKKKKWWWWW", ".KDDDD..............", "..DDD..............." };
    static Canvas Pixels(string[] rows, Dictionary<char, Brush> map, double px, bool mirror) {
        var c = new Canvas(); int w = 0;
        for (int y = 0; y < rows.Length; y++) {
            string row = rows[y];
            if (mirror) { char[] rev = row.ToCharArray(); Array.Reverse(rev); row = row + new string(rev); }
            w = Math.Max(w, row.Length);
            for (int x = 0; x < row.Length; x++) { Brush b; if (!map.TryGetValue(row[x], out b)) continue; var r = new Rectangle(); r.Width = px + 0.02; r.Height = px + 0.02; r.Fill = b; Canvas.SetLeft(r, x * px); Canvas.SetTop(r, y * px); c.Children.Add(r); }
        }
        c.Width = w * px; c.Height = rows.Length * px;
        return c;
    }

    public CityCruise(Canvas scene, double w, double h, double horizon, BitmapSource supra, BitmapSource rx7) : this(scene, w, h, horizon, supra, rx7, "city") { }
    public CityCruise(Canvas scene, double w, double h, double horizon, BitmapSource supra, BitmapSource rx7, string variant) {
        this.variant = variant ?? "city";
        if (this.variant == "close") { horizon = 168; CS = 0.6; }   // the camera up a bit: more road, bigger cars, the decals read
        bool desert = this.variant == "desert";
        this.scene = scene; W = w; H = h; this.horizon = horizon; baseY = h - 8;
        if (desert) { gA0 = C("#140C0A"); gB0 = C("#170E0B"); rA0 = C("#1C1618"); rB0 = C("#211A1C"); haze0 = C("#5A2A1E"); }
        cycle = new Color[] { C("#FF2BD6"), C("#FFB347"), C("#FFF07A"), C("#00D1C1"), C("#A66BFF") };
        string[] sky = desert ? new[] { "#03030A", "#07061A", "#0F0A28", "#1C0E34", "#33113A", "#55163A", "#7A2236", "#A03A2E" }
                              : new[] { "#04030C", "#07051A", "#0C0826", "#130B33", "#1C0E40", "#2A104C", "#3B1258", "#521663" };
        for (int i = 0; i < sky.Length; i++) Rect(scene, 0, Math.Round(horizon * i / sky.Length), W, Math.Ceiling(horizon / sky.Length) + 1, B(sky[i]));
        var rnd = new Random(2077);
        stars = new Rectangle[40]; starPh = new double[40];
        for (int i = 0; i < stars.Length; i++) { double s = (i % 5 == 0) ? 2 : 1; stars[i] = Rect(scene, Math.Round(rnd.NextDouble() * W), Math.Round(rnd.NextDouble() * horizon * 0.55), s, s, Brushes.White); starPh[i] = rnd.Next(8); }
        if (desert) {   // a big low moon over the mesas, no bite out of it
            var dh = new Ellipse(); dh.Width = dh.Height = 140; var dhb = new RadialGradientBrush(); dhb.GradientStops.Add(new GradientStop(Color.FromArgb(90, 255, 140, 90), 0)); dhb.GradientStops.Add(new GradientStop(Color.FromArgb(0, 255, 120, 80), 1)); dh.Fill = dhb;
            Canvas.SetLeft(dh, 640); Canvas.SetTop(dh, 30); scene.Children.Add(dh);
            var dm = new Ellipse(); dm.Width = dm.Height = 58; dm.Fill = new LinearGradientBrush(C("#FFD9A8"), C("#FF8A5B"), 90); Canvas.SetLeft(dm, 681); Canvas.SetTop(dm, 71); scene.Children.Add(dm);
        }
        var halo = new Ellipse(); halo.Width = halo.Height = 90;
        var hb = new RadialGradientBrush(); hb.GradientStops.Add(new GradientStop(Color.FromArgb(70, 230, 200, 255), 0)); hb.GradientStops.Add(new GradientStop(Color.FromArgb(0, 230, 200, 255), 1)); halo.Fill = hb;
        Canvas.SetLeft(halo, 70); Canvas.SetTop(halo, 14); scene.Children.Add(halo);
        if (desert) halo.Visibility = Visibility.Collapsed;
        var moon = new Ellipse(); moon.Width = moon.Height = 34; if (desert) moon.Visibility = Visibility.Collapsed; moon.Fill = B("#F2E8FF"); Canvas.SetLeft(moon, 98); Canvas.SetTop(moon, 42); scene.Children.Add(moon);
        var bite = new Ellipse(); bite.Width = bite.Height = 30; bite.Fill = B("#0C0826"); if (desert) bite.Visibility = Visibility.Collapsed; Canvas.SetLeft(bite, 108); Canvas.SetTop(bite, 36); scene.Children.Add(bite);
        cityGlow = new Rectangle(); cityGlow.Width = W; cityGlow.Height = 120;
        var gb = new LinearGradientBrush(); gb.StartPoint = new Point(0, 0); gb.EndPoint = new Point(0, 1);
        if (desert) { gb.GradientStops.Add(new GradientStop(Color.FromArgb(0, 255, 110, 60), 0)); gb.GradientStops.Add(new GradientStop(Color.FromArgb(110, 255, 110, 60), 1)); }
        else { gb.GradientStops.Add(new GradientStop(Color.FromArgb(0, 255, 60, 170), 0)); gb.GradientStops.Add(new GradientStop(Color.FromArgb(70, 255, 90, 190), 0.55)); gb.GradientStops.Add(new GradientStop(Color.FromArgb(185, 255, 120, 200), 1)); }
        cityGlow.Fill = gb; Canvas.SetTop(cityGlow, horizon - 120); scene.Children.Add(cityGlow);
        // the skyline in two layers; they rise out of the horizon as the camera nears (the near one more)
        farCity = new Canvas(); midCity = new Canvas(); scene.Children.Add(farCity); scene.Children.Add(midCity);
        if (desert) {   // mesas and buttes instead of a skyline, the near ones darker, a few cactus silhouettes
            Mesas(farCity, rnd, B("#2A1430"), 30, 70);
            Mesas(midCity, rnd, B("#12080F"), 44, 96);
            foreach (var cx in new[] { 90.0, 260, 610, 790 }) Cactus(midCity, cx, horizon, 0.8 + rnd.NextDouble() * 0.5);
        } else {
        Skyline(farCity, rnd, B("#21163F"), 26, 96, 16, 40, new[] { "#6E54A8", "#5A4890" }, 0.18, 2);
        Skyline(midCity, rnd, B("#0E0A22"), 30, 120, 22, 54, new[] { "#FF6FD8", "#5EF2FF", "#FFE07A", "#C9A6FF" }, 0.3, 3);
        // the city blooms: a soft glow off the near skyline's lights and edges, fainter off the far one
        midCity.Effect = new DropShadowEffect { Color = C("#FF7AD8"), BlurRadius = 16, ShadowDepth = 0, Opacity = 0.8 };
        farCity.Effect = new DropShadowEffect { Color = C("#B08CFF"), BlurRadius = 10, ShadowDepth = 0, Opacity = 0.55 };
        }
        var tower = new Polygon(); tower.Fill = B("#0A0718"); if (desert) tower.Visibility = Visibility.Collapsed;
        double tx = W * 0.66;
        tower.Points = new PointCollection { new Point(tx - 14, horizon), new Point(tx - 6, horizon - 120), new Point(tx - 2, horizon - 150), new Point(tx + 2, horizon - 150), new Point(tx + 6, horizon - 120), new Point(tx + 14, horizon) };
        midCity.Children.Add(tower);
        if (!desert) for (int i = 0; i < 6; i++) Rect(midCity, tx - 5 + i % 2 * 6, horizon - 110 + i * 16, 4, 2, B("#5EF2FF"));
        if (desert) beacon = new Rectangle(); else { for (int i = 0; i < 6; i++) { } beacon = Rect(midCity, tx - 2, horizon - 156, 4, 4, B("#FF2A3A")); }
        farScale = new ScaleTransform(1, 1, W / 2, horizon); farMove = new TranslateTransform();
        midScale = new ScaleTransform(1, 1, W / 2, horizon); midMove = new TranslateTransform();
        var fg = new TransformGroup(); fg.Children.Add(farScale); fg.Children.Add(farMove); farCity.RenderTransform = fg;
        var mg = new TransformGroup(); mg.Children.Add(midScale); mg.Children.Add(midMove); midCity.RenderTransform = mg;
        // heat lightning far off over the desert: the sky flashes, now and then a bolt
        skyFlash = Rect(scene, 0, 0, W, horizon, B("#FFE2D2")); skyFlash.Opacity = 0;
        bolt = new Polygon(); bolt.Fill = B("#FFF4EA"); bolt.Points = new PointCollection { new Point(300, 0), new Point(312, 0), new Point(296, 40), new Point(310, 40), new Point(284, 96), new Point(294, 52), new Point(280, 52) };
        bolt.Opacity = 0; scene.Children.Add(bolt);
        if (!desert) { skyFlash.Visibility = Visibility.Collapsed; bolt.Visibility = Visibility.Collapsed; }
        bridge = !desert;
        if (bridge) { HWR = 300; LANE = 120; RAILX = HWR * 1.1 + 6; }   // two lanes: a lonely road
        if (bridge) {   // the water: a dark bay under the bridge, glassier than the old verge
            gA0 = C("#060A1E"); gB0 = C("#081028");
            // a picture of the skyline (as it stands when the camera's close) to mirror in the water
            foreach (var layer in new[] { farCity, midCity }) { layer.Width = W; layer.Height = H; layer.Measure(new Size(W, H)); layer.Arrange(new Rect(0, 0, W, H)); }
            var shot = new RenderTargetBitmap((int)W, (int)Math.Ceiling(horizon) + 2, 96, 96, PixelFormats.Pbgra32);
            shot.Render(farCity); shot.Render(midCity); shot.Freeze(); cityPic = shot;
        }
        // the boulevard (drawn over the bottom of the city, so a sinking skyline goes behind it)
        rows = (int)((H - horizon) / 2);
        ground = new Rectangle[rows]; road = new Rectangle[rows]; edgeL = new Rectangle[rows]; edgeR = new Rectangle[rows]; dash = new Rectangle[rows];
        for (int i = 0; i < rows; i++) {
            double y = horizon + i * 2;
            ground[i] = Rect(scene, 0, y, W, 2.2, null); road[i] = Rect(scene, 0, y, 0, 2.2, null);
            edgeL[i] = Rect(scene, 0, y, 0, 2.2, B("#C9C2E6")); edgeR[i] = Rect(scene, 0, y, 0, 2.2, B("#C9C2E6")); dash[i] = Rect(scene, 0, y, 0, 2.2, B("#E8E2F6"));
        }
        if (bridge) {
            sideL = new Rectangle[rows]; sideR = new Rectangle[rows]; laneL = new Rectangle[rows]; laneR = new Rectangle[rows];
            for (int i = 0; i < rows; i++) { double y = horizon + i * 2; laneL[i] = Rect(scene, 0, y, 0, 2.2, B("#C9C2E6")); laneR[i] = Rect(scene, 0, y, 0, 2.2, B("#C9C2E6")); }
            for (int i = 0; i < rows; i++) { double y = horizon + i * 2; sideL[i] = Rect(scene, 0, y, 0, 2.2, null); sideR[i] = Rect(scene, 0, y, 0, 2.2, null); }
            // the reflection: one strip a row near the horizon, either side of the bridge, each slid by its own ripple
            reflL = new Rectangle[REFL]; reflR = new Rectangle[REFL]; reflBL = new ImageBrush[REFL]; reflBR = new ImageBrush[REFL];
            for (int k = 0; k < REFL; k++) {
                double y = horizon + k * 2;
                reflBL[k] = new ImageBrush(cityPic); reflBL[k].ViewboxUnits = BrushMappingMode.Absolute; reflBL[k].Stretch = Stretch.Fill;
                reflBR[k] = new ImageBrush(cityPic); reflBR[k].ViewboxUnits = BrushMappingMode.Absolute; reflBR[k].Stretch = Stretch.Fill;
                reflL[k] = Rect(scene, 0, y, 0, 2.2, reflBL[k]); reflR[k] = Rect(scene, 0, y, 0, 2.2, reflBR[k]);
            }
            // the moon's glitter, straight down from it on the far water
            for (int k = 0; k < moonGlint.Length; k++) moonGlint[k] = Rect(scene, 0, horizon + 3 + k * 4.2, 0, 1.6, B("#B8A6F0"));
            // neon glints on the water either side
            var gr = new Random(9);
            string[] glintCols = { "#FF6FD8", "#5EF2FF", "#C9A6FF", "#FFE07A" };
            for (int k = 0; k < glints.Length; k++) {
                glintZ[k] = gr.NextDouble() * 14; glintL[k] = (k % 2 == 0 ? -1 : 1) * (RAILX + 60 + gr.NextDouble() * 700); glintPh[k] = gr.Next(8);
                glints[k] = Rect(scene, 0, 0, 0, 1.6, B(glintCols[k % glintCols.Length]));
            }
            // the railing: posts each side, a mid rail and a neon top rail
            posts = new Rectangle[POSTS]; postSide = new double[POSTS];
            for (int k = 0; k < POSTS; k++) { posts[k] = Rect(scene, 0, 0, 0, 0, B("#3A3352")); postSide[k] = k % 2 == 0 ? -1 : 1; }
            for (int k = 0; k < 4; k++) {
                rails[k] = new Polygon(); rails[k].Fill = k < 2 ? B("#4A4266") : B("#FF4FD0"); Panel.SetZIndex(rails[k], 900 + k);
                if (k >= 2) rails[k].Effect = new DropShadowEffect { Color = Color.FromRgb(255, 43, 214), BlurRadius = 10, ShadowDepth = 0, Opacity = 0.9 };
                scene.Children.Add(rails[k]);
            }
            for (int k = 0; k < TUN_K; k++) {
                tWallL[k] = new Polygon(); tWallR[k] = new Polygon(); tRoof[k] = new Polygon();
                scene.Children.Add(tWallL[k]); scene.Children.Add(tWallR[k]); scene.Children.Add(tRoof[k]);
            }
            for (int k = 0; k < tLampGlow.Length; k++) { tLampGlow[k] = Glow(Color.FromArgb(k < 10 ? (byte)170 : (byte)140, 255, 170, 80)); }
            for (int k = 0; k < tFloor.Length; k++) { tFloor[k] = Glow(Color.FromArgb(110, 255, 180, 100)); }
            for (int k = 0; k < tLamp.Length; k++) tLamp[k] = Rect(scene, 0, 0, 0, 0, B(k < 10 ? "#FFD9A0" : "#FF9A40"));
            portal = new Path(); portal.Fill = B("#1E1830"); scene.Children.Add(portal);
            portalNeon = new Path(); portalNeon.Stroke = B("#FF4FD0"); portalNeon.StrokeThickness = 3; scene.Children.Add(portalNeon);
            portalNeon.Effect = new DropShadowEffect { Color = Color.FromRgb(255, 43, 214), BlurRadius = 12, ShadowDepth = 0, Opacity = 0.95 };
        }
        if (bridge) {
        }
        lamps = new Canvas[LAMPS]; lampSide = new int[LAMPS]; lampPool = new Ellipse[LAMPS];
        for (int i = 0; i < LAMPS; i++) {
            var c = new Canvas();
            var pole = new Rectangle(); pole.Width = 6; pole.Height = 170; pole.Fill = B("#0A0816"); Canvas.SetLeft(pole, -3); Canvas.SetTop(pole, -170); c.Children.Add(pole);
            var arm = new Rectangle(); arm.Width = 34; arm.Height = 5; arm.Fill = B("#0A0816"); Canvas.SetTop(arm, -170); c.Children.Add(arm);
            if (desert) { pole.Width = 4; pole.Height = 150; Canvas.SetTop(pole, -150); arm.Width = 44; arm.Height = 4; Canvas.SetTop(arm, -140); }   // telegraph poles out here, no lamps
            var lg = new Ellipse(); lg.Width = 70; lg.Height = 46; if (desert) lg.Visibility = Visibility.Collapsed;
            var rg = new RadialGradientBrush(); rg.GradientStops.Add(new GradientStop(Color.FromArgb(240, 255, 214, 140), 0)); rg.GradientStops.Add(new GradientStop(Color.FromArgb(110, 255, 150, 60), 0.35)); rg.GradientStops.Add(new GradientStop(Color.FromArgb(0, 255, 120, 40), 1));
            var halo2 = new Ellipse(); halo2.Width = 170; halo2.Height = 110; if (desert) halo2.Visibility = Visibility.Collapsed;
            var h2 = new RadialGradientBrush(); h2.GradientStops.Add(new GradientStop(Color.FromArgb(95, 255, 190, 120), 0)); h2.GradientStops.Add(new GradientStop(Color.FromArgb(0, 255, 150, 90), 1)); halo2.Fill = h2;
            Canvas.SetTop(halo2, -220); c.Children.Add(halo2);
            lg.Fill = rg; Canvas.SetTop(lg, -188); c.Children.Add(lg);
            lampSide[i] = (i % 2 == 0) ? -1 : 1;
            if (desert) Canvas.SetLeft(arm, -22);
            else if (lampSide[i] < 0) { Canvas.SetLeft(arm, 0); Canvas.SetLeft(lg, 0); Canvas.SetLeft(halo2, -50); } else { Canvas.SetLeft(arm, -34); Canvas.SetLeft(lg, -70); Canvas.SetLeft(halo2, -120); }
            var pool = new Ellipse(); var pb2 = new RadialGradientBrush(); pb2.GradientStops.Add(new GradientStop(Color.FromArgb(120, 255, 190, 120), 0)); pb2.GradientStops.Add(new GradientStop(Color.FromArgb(0, 255, 150, 80), 1)); pool.Fill = pb2;
            if (desert) pool.Visibility = Visibility.Collapsed;
            scene.Children.Add(pool); lampPool[i] = pool;
            c.RenderTransform = new ScaleTransform(1, 1);
            scene.Children.Add(c); lamps[i] = c;
        }
        // the cars: the pictures when we have them, else our pixel ones
        if (desert) supra = null;   // the black interceptor drives this one
        if (desert) carA = Interceptor(out aW, out aH);
        else if (supra != null) carA = Pic(supra, out aW, out aH);
        else { carA = Pixels(RearHalf, Map("#B0121E", "#E0303C"), 4, true); aW = carA.Width; aH = carA.Height; }
        if (rx7 != null) carB = Pic(rx7, out bW, out bH);
        else { carB = Pixels(FrontHalf, Map("#F6C412", "#FFE070"), 4, true); bW = carB.Width; bH = carB.Height; }
        // the Supra's red underglow on the road, the tail lights' soft halo and their hot glow
        aUnder = new Ellipse();
        var ub = new RadialGradientBrush(); ub.GradientStops.Add(new GradientStop(Color.FromArgb(245, 255, 24, 48), 0)); ub.GradientStops.Add(new GradientStop(Color.FromArgb(140, 255, 20, 60), 0.5)); ub.GradientStops.Add(new GradientStop(Color.FromArgb(0, 255, 20, 60), 1));
        aUnder.Fill = ub; scene.Children.Add(aUnder);
        aHaloL = Glow(Color.FromArgb(140, 255, 30, 40)); aHaloR = Glow(Color.FromArgb(140, 255, 30, 40));
        aGlowL = Glow(Color.FromArgb(235, 255, 46, 52)); aGlowR = Glow(Color.FromArgb(235, 255, 46, 52));
        bPool = new Ellipse();
        var pb = new RadialGradientBrush(); pb.GradientStops.Add(new GradientStop(Color.FromArgb(150, 255, 240, 190), 0)); pb.GradientStops.Add(new GradientStop(Color.FromArgb(0, 255, 230, 160), 1)); bPool.Fill = pb;
        scene.Children.Add(bPool);
        bLampL = Glow(Color.FromArgb(230, 255, 250, 220)); bLampR = Glow(Color.FromArgb(230, 255, 250, 220));
        if (supra != null) WavyDecal(carA, aW, aH);   // vibe / check / car / club, white, on the rear window
        if (supra != null) { treadA.Add(AddTread(carA, supra, 0.0, 0.77, 0.09, 0.995)); treadA.Add(AddTread(carA, supra, 0.91, 0.77, 1.0, 0.995)); }
        if (rx7 != null) { treadB.Add(AddTread(carB, rx7, 0.03, 0.66, 0.085, 0.95)); treadB.Add(AddTread(carB, rx7, 0.915, 0.66, 0.97, 0.95)); }
        if ((supra != null || desert) && rx7 != null) bFix = (aW / bW) * 0.97;   // same real-world size as the Supra (an FD is a hair narrower)
        if (rx7 != null) Banner(carB, bW, bH);         // the club's site as a windshield banner
        aScale = new ScaleTransform(1, 1); carA.RenderTransform = aScale; scene.Children.Add(carA);
        bScale = new ScaleTransform(1, 1); carB.RenderTransform = bScale; scene.Children.Add(carB);
        // the backfire: an orange burst with a yellow middle and a blue-white core, 100 px across at scale 1
        flame = new Canvas();
        flame.Children.Add(Star(50, 50, 50, 22, 10, B("#FF6A1A")));
        flame.Children.Add(Star(50, 50, 32, 15, 8, B("#FFD23A")));
        flame.Children.Add(Star(50, 50, 13, 7, 6, B("#DDF4FF")));
        flameScale = new ScaleTransform(1, 1, 50, 50); flame.RenderTransform = flameScale; scene.Children.Add(flame);
        for (int i = 0; i < puffs.Length; i++) { puffs[i] = new Rectangle(); puffs[i].Fill = B("#9A93B0"); scene.Children.Add(puffs[i]); }
        for (int i = 0; i < dust.Length; i++) { dust[i] = new Rectangle(); dust[i].Fill = B("#A396B4"); dust[i].RadiusX = dust[i].RadiusY = 3; scene.Children.Add(dust[i]); }
        // the glint far down the road before the RX-7 shows up
        glintGlow = Glow(Color.FromArgb(200, 255, 250, 230));
        glint = Star(0, 0, 14, 1.8, 4, B("#FFFFFF")); glintScale = new ScaleTransform(1, 1); glint.RenderTransform = glintScale; scene.Children.Add(glint);
        // the lens flare when the RX-7's lights pass the camera: a long cool streak, a hot core and colour ghosts
        flareStreak = new Rectangle();
        var fs = new LinearGradientBrush(); fs.StartPoint = new Point(0, 0.5); fs.EndPoint = new Point(1, 0.5);
        fs.GradientStops.Add(new GradientStop(Color.FromArgb(0, 150, 200, 255), 0)); fs.GradientStops.Add(new GradientStop(Color.FromArgb(210, 210, 235, 255), 0.5)); fs.GradientStops.Add(new GradientStop(Color.FromArgb(0, 150, 200, 255), 1));
        flareStreak.Fill = fs; scene.Children.Add(flareStreak); flareStreak.Visibility = Visibility.Hidden;
        flareStar = Star(0, 0, 70, 3.5, 4, B("#FFFFFF")); flareStar.RenderTransform = flareStarSize; flareStar.Visibility = Visibility.Hidden; scene.Children.Add(flareStar);
        flareCore = Glow(Color.FromArgb(240, 255, 252, 235));
        string[] gc = { "#A66BFF", "#00D1C1", "#FFB347", "#FF6FD8" };
        for (int i = 0; i < 4; i++) { var cc = C(gc[i]); flareGhosts[i] = Glow(Color.FromArgb(110, cc.R, cc.G, cc.B)); }
        BuildWelcome();
    }
    Dictionary<char, Brush> Map(string body, string light) {
        return new Dictionary<char, Brush> { {'K', B("#08080E")}, {'B', B(body)}, {'L', B(light)}, {'G', B("#121626")}, {'H', B("#6F8FC8")}, {'S', B("#141418")},
            {'R', B("#FF2E2E")}, {'r', B("#7A0A14")}, {'W', B("#FCFCFC")}, {'E', B("#33343C")}, {'D', B("#121216")}, {'Y', B("#FFF6C8")}, {'O', B("#FFB347")} };
    }
    // text bent along a wave, the stacked lowercase sticker look: each line's outline is flattened and every point rides a sine
    static Geometry Wavy(string text, double size, double amp, double waves, double phase, out double width) {
        var tf = new Typeface(new FontFamily("Arial"), FontStyles.Normal, FontWeights.Bold, FontStretches.Normal);
        var ft = new FormattedText(text, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, tf, size, Brushes.White, 1.0);
        double w = ft.WidthIncludingTrailingWhitespace; width = w;
        var flat = ft.BuildGeometry(new Point(0, 0)).GetFlattenedPathGeometry(0.02, ToleranceType.Absolute);
        var outG = new PathGeometry(); outG.FillRule = flat.FillRule;
        Func<Point, Point> bend = p => new Point(p.X, p.Y + amp * Math.Sin(2 * Math.PI * waves * p.X / w + phase));
        foreach (var fig in flat.Figures) {
            var nf = new PathFigure(); nf.IsClosed = fig.IsClosed; nf.IsFilled = true; nf.StartPoint = bend(fig.StartPoint);
            var pts = new PointCollection();
            foreach (var seg in fig.Segments) {
                var pl = seg as PolyLineSegment; if (pl != null) { foreach (var p in pl.Points) pts.Add(bend(p)); continue; }
                var ln = seg as LineSegment; if (ln != null) pts.Add(bend(ln.Point));
            }
            nf.Segments.Add(new PolyLineSegment(pts, true)); outG.Figures.Add(nf);
        }
        return outG;
    }
    // the sticker: four wavy lines stacked on the rear window, clipped to the glass so it never spills onto the paint
    void WavyDecal(Canvas car, double w, double h) {
        string[] lines = { "vibe", "check", "car", "club" };
        double top = h * 0.128, size = h * 0.047, step = size * 0.8;
        var stk = new Canvas();
        for (int i = 0; i < lines.Length; i++) {
            double lw; var g = Wavy(lines[i], size, size * 0.12, 1.5, i * 0.9, out lw);
            var path = new Path(); path.Data = g; path.Fill = B("#F4F4F8"); path.Opacity = 0.93;
            path.RenderTransform = new ScaleTransform(1.6, 1);   // chunky, wide letters
            Canvas.SetLeft(path, w * 0.5 - lw * 0.8); Canvas.SetTop(path, top + i * step - size * 0.18);
            stk.Children.Add(path);
        }
        var glass = new PathFigure(); glass.StartPoint = new Point(w * 0.307, h * 0.118); glass.IsClosed = true;
        glass.Segments.Add(new PolyLineSegment(new[] { new Point(w * 0.70, h * 0.118), new Point(w * 0.787, h * 0.276), new Point(w * 0.22, h * 0.276) }, true));
        var clip = new PathGeometry(); clip.Figures.Add(glass); stk.Clip = clip;
        car.Children.Add(stk);
    }
    // the club's site as a windshield banner: a black strip across the top of the glass with white letters,
    // a thin pink edge under it, clipped to the windscreen so it never spills onto the paint
    void Banner(Canvas car, double w, double h) {
        double y0 = h * 0.126, y1 = h * 0.204, x0 = w * 0.29, x1 = w * 0.71;
        var band = new Canvas();
        var strip = new Rectangle(); strip.Width = w; strip.Height = y1 - y0; strip.Fill = B("#F2060609"); Canvas.SetTop(strip, y0); band.Children.Add(strip);
        var edge = new Rectangle(); edge.Width = w; edge.Height = Math.Max(1, h * 0.008); edge.Fill = B("#FF2BD6"); Canvas.SetTop(edge, y1 - edge.Height); band.Children.Add(edge);
        var tf = new Typeface(new FontFamily("Impact"), FontStyles.Normal, FontWeights.Normal, FontStretches.Normal);
        var ft = new FormattedText("ViBECHECKCARCLUB.NET", CultureInfo.InvariantCulture, FlowDirection.LeftToRight, tf, 40, Brushes.White, 1.0);
        var g = ft.BuildGeometry(new Point(0, 0)); var bb = g.Bounds;
        double k = Math.Min((x1 - x0) * 0.94 / bb.Width, (y1 - y0) * 0.72 / bb.Height);
        var tg = new TransformGroup(); tg.Children.Add(new TranslateTransform(-bb.Left, -bb.Top)); tg.Children.Add(new ScaleTransform(k, k));
        tg.Children.Add(new TranslateTransform(w * 0.5 - bb.Width * k / 2, (y0 + y1 - edge.Height) / 2 - bb.Height * k / 2));
        var path = new Path(); path.Data = g; path.Fill = B("#FFFFFF"); path.RenderTransform = tg; band.Children.Add(path);
        var glass = new PathFigure(); glass.StartPoint = new Point(w * 0.30, h * 0.118); glass.IsClosed = true;
        glass.Segments.Add(new PolyLineSegment(new[] { new Point(w * 0.70, h * 0.118), new Point(w * 0.73, h * 0.26), new Point(w * 0.268, h * 0.26) }, true));
        var clip = new PathGeometry(); clip.Figures.Add(glass); band.Clip = clip;
        car.Children.Add(band);
    }
    // tread lines over a tyre that scroll as the car rolls; the picture's own alpha masks them to the rubber
    Tread AddTread(Canvas car, BitmapSource pic, double fx0, double fy0, double fx1, double fy1) {
        double w = car.Width, h = car.Height, x0 = w * fx0, y0 = h * fy0, tw = w * (fx1 - fx0), th = h * (fy1 - fy0);
        var c = new Canvas(); c.Width = tw; c.Height = th; c.ClipToBounds = true;
        var mask = new ImageBrush(TyreMask(pic)); mask.ViewboxUnits = BrushMappingMode.Absolute; mask.Stretch = Stretch.Fill;
        mask.Viewbox = new Rect(x0 * pic.PixelWidth / w, y0 * pic.PixelHeight / h, tw * pic.PixelWidth / w, th * pic.PixelHeight / h);
        c.OpacityMask = mask;
        var t = new Tread(); t.Sp = Math.Max(3, th / 7); int n = (int)Math.Ceiling(th / t.Sp) + 2; t.L = new Rectangle[n * 2];
        for (int i = 0; i < n; i++) {
            var dark = new Rectangle(); dark.Width = tw; dark.Height = t.Sp * 0.38; dark.Fill = new SolidColorBrush(Color.FromArgb(150, 0, 0, 0)); c.Children.Add(dark);
            var lite = new Rectangle(); lite.Width = tw; lite.Height = t.Sp * 0.14; lite.Fill = new SolidColorBrush(Color.FromArgb(45, 255, 255, 255)); c.Children.Add(lite);
            t.L[i * 2] = dark; t.L[i * 2 + 1] = lite;
        }
        Canvas.SetLeft(c, x0); Canvas.SetTop(c, y0); car.Children.Add(c);
        return t;
    }
    static void Roll(List<Tread> ts, double phase) {
        double f = phase - Math.Floor(phase);
        foreach (var t in ts)
            for (int i = 0; i < t.L.Length / 2; i++) {
                double top = (i - 1) * t.Sp + (1 - f) * t.Sp;   // phase up = the lines climb (a rear face rolling away); down = they fall (a front face coming at us)
                Canvas.SetTop(t.L[i * 2], top); Canvas.SetTop(t.L[i * 2 + 1], top + t.Sp * 0.5);
            }
    }
    // a dust puff at a tyre: grows, drifts out and up, fades over a second
    void Puff(Rectangle r, double age, double tx, double ty, double side, double s, int z) {
        if (age < 0 || age >= 1) { r.Visibility = Visibility.Hidden; return; }
        double sz = (5 + 16 * age) * s * 2.2;
        r.Width = r.Height = Math.Round(sz); r.Opacity = 0.32 * (1 - age) * Math.Min(1, age * 8);
        Canvas.SetLeft(r, tx - sz / 2 + side * (4 + 34 * age) * s * 2.2); Canvas.SetTop(r, ty - sz / 2 - (2 + 16 * age) * s * 2.2);
        Panel.SetZIndex(r, z); r.Visibility = Visibility.Visible;
    }
    // the lens flare from a light at (lx, ly): a streak through it, a core on it, ghosts mirrored through the middle of the frame
    void Flare(double f, double lx, double ly) {
        if (f <= 0.01) { flareStreak.Visibility = flareCore.Visibility = flareStar.Visibility = Visibility.Hidden; foreach (var g in flareGhosts) g.Visibility = Visibility.Hidden; return; }
        double sw = W * 1.5, sh = 3 + 9 * f;
        flareStarSize.ScaleX = flareStarSize.ScaleY = 0.4 + 0.9 * f; flareStar.Opacity = f; Canvas.SetLeft(flareStar, lx); Canvas.SetTop(flareStar, ly);
        double cs = 30 + 90 * f;
        flareCore.Width = cs; flareCore.Height = cs * 0.8; flareCore.Opacity = f; Canvas.SetLeft(flareCore, lx - cs / 2); Canvas.SetTop(flareCore, ly - cs * 0.4);
        double cx = W / 2, cy = H / 2;
        double[] at = { 0.6, 1.0, 1.45, 1.85 }, size = { 22, 12, 34, 16 };
        for (int i = 0; i < 4; i++) {
            double gx = lx + (cx - lx) * at[i] * 2 / 2 * 2, gy = ly + (cy - ly) * at[i] * 2 / 2 * 2, gs = size[i] * (0.7 + f);
            var g = flareGhosts[i]; g.Width = g.Height = gs; g.Opacity = f * 0.9;
            Canvas.SetLeft(g, gx - gs / 2); Canvas.SetTop(g, gy - gs / 2); g.Visibility = Visibility.Visible; Panel.SetZIndex(g, 3000);
        }
        flareCore.Visibility = flareStar.Visibility = Visibility.Visible; Panel.SetZIndex(flareCore, 3002); Panel.SetZIndex(flareStar, 3003);
    }
    static Polygon Star(double cx, double cy, double rOut, double rIn, int points, Brush fill) {
        var p = new Polygon(); p.Fill = fill; var pc = new PointCollection();
        for (int i = 0; i < points * 2; i++) { double r = (i % 2 == 0) ? rOut : rIn, a = Math.PI * i / points - Math.PI / 2; pc.Add(new Point(cx + r * Math.Cos(a), cy + r * Math.Sin(a))); }
        p.Points = pc; return p;
    }
    Canvas Pic(BitmapSource b, out double w, out double h) {
        var c = new Canvas(); var im = new Image(); im.Source = b; im.Width = b.PixelWidth; im.Height = b.PixelHeight; im.Stretch = Stretch.Fill;
        RenderOptions.SetBitmapScalingMode(im, BitmapScalingMode.HighQuality);
        c.Children.Add(im); w = b.PixelWidth; h = b.PixelHeight; c.Width = w; c.Height = h; return c;
    }
    Ellipse Glow(Color col) {
        var e = new Ellipse(); var g = new RadialGradientBrush();
        g.GradientStops.Add(new GradientStop(col, 0)); g.GradientStops.Add(new GradientStop(Color.FromArgb(0, col.R, col.G, col.B), 1));
        e.Fill = g; scene.Children.Add(e); return e;
    }
    void Mesas(Canvas into, Random rnd, Brush body, double minH, double maxH) {
        double x = -60;
        while (x < W + 60) {
            double w = 90 + rnd.NextDouble() * 160, h = minH + rnd.NextDouble() * (maxH - minH), lip = 10 + rnd.NextDouble() * 18;
            var p = new Polygon(); p.Fill = body;
            p.Points = new PointCollection { new Point(x, horizon), new Point(x + lip, horizon - h), new Point(x + w - lip, horizon - h), new Point(x + w, horizon) };
            into.Children.Add(p);
            x += w * (0.55 + rnd.NextDouble() * 0.5);
        }
    }
    void Cactus(Canvas into, double x, double yb, double k) {
        var b = B("#07040A");
        Rect(into, x - 3 * k, yb - 34 * k, 6 * k, 34 * k, b);
        Rect(into, x - 12 * k, yb - 24 * k, 4 * k, 12 * k, b); Rect(into, x - 12 * k, yb - 16 * k, 10 * k, 4 * k, b);
        Rect(into, x + 8 * k, yb - 28 * k, 4 * k, 12 * k, b); Rect(into, x + 2 * k, yb - 20 * k, 10 * k, 4 * k, b);
    }
    // our own mean wedge, seen from behind: black, low and wide, a full-width red light bar, twin pipes
    Canvas Interceptor(out double w, out double h) {
        var c = new Canvas(); w = 320; h = 200; c.Width = w; c.Height = h;
        var body = new Polygon(); body.Fill = new LinearGradientBrush(C("#1B1B24"), C("#050508"), 90); body.Stroke = B("#2E2E3C"); body.StrokeThickness = 2;
        body.Points = new PointCollection { new Point(18, 172), new Point(8, 120), new Point(40, 92), new Point(100, 74), new Point(220, 74), new Point(280, 92), new Point(312, 120), new Point(302, 172) };
        c.Children.Add(body);
        var glass = new Polygon(); glass.Fill = new LinearGradientBrush(C("#2A2F48"), C("#0A0B14"), 90); glass.Points = new PointCollection { new Point(104, 78), new Point(216, 78), new Point(246, 100), new Point(74, 100) }; c.Children.Add(glass);
        Rect(c, 112, 82, 60, 2, B("#55FFFFFF"));
        var wing = new Rectangle(); wing.Width = 300; wing.Height = 8; wing.Fill = B("#0A0A10"); wing.Stroke = B("#2E2E3C"); wing.StrokeThickness = 1.5; Canvas.SetLeft(wing, 10); Canvas.SetTop(wing, 62); c.Children.Add(wing);
        Rect(c, 40, 66, 8, 30, B("#0A0A10")); Rect(c, 272, 66, 8, 30, B("#0A0A10"));
        var bar = new Rectangle(); bar.Width = 256; bar.Height = 12; bar.RadiusX = 3; bar.RadiusY = 3; Canvas.SetLeft(bar, 32); Canvas.SetTop(bar, 112);
        var lb = new LinearGradientBrush(); lb.StartPoint = new Point(0, 0); lb.EndPoint = new Point(1, 0);
        lb.GradientStops.Add(new GradientStop(C("#FF1E2E"), 0)); lb.GradientStops.Add(new GradientStop(C("#FF5A5A"), 0.5)); lb.GradientStops.Add(new GradientStop(C("#FF1E2E"), 1));
        bar.Fill = lb; c.Children.Add(bar);
        Rect(c, 34, 113, 252, 2, B("#88FFFFFF"));
        Rect(c, 128, 132, 64, 18, B("#E8E8EE")); Rect(c, 128, 132, 64, 18, B("#00000000"));
        var plate = new TextBlock(); plate.Text = "VBC 86"; plate.FontFamily = new FontFamily("Consolas"); plate.FontWeight = FontWeights.Bold; plate.FontSize = 12; plate.Foreground = B("#12061F"); Canvas.SetLeft(plate, 138); Canvas.SetTop(plate, 133); c.Children.Add(plate);
        foreach (var px in new[] { 70.0, 230 }) { var pipe = new Ellipse(); pipe.Width = 22; pipe.Height = 12; pipe.Fill = B("#2A2A30"); pipe.Stroke = B("#9A9AA8"); pipe.StrokeThickness = 2; Canvas.SetLeft(pipe, px); Canvas.SetTop(pipe, 150); c.Children.Add(pipe); }
        Rect(c, 0, 168, 46, 30, B("#060608")); Rect(c, 274, 168, 46, 30, B("#060608"));   // the fat rear tyres
        Rect(c, 6, 174, 34, 3, B("#22FFFFFF")); Rect(c, 280, 174, 34, 3, B("#22FFFFFF"));
        var vt = new TextBlock(); vt.Text = "ViBECHECK"; vt.FontFamily = new FontFamily("Arial Black"); vt.FontSize = 9; vt.Foreground = B("#55FFFFFF"); Canvas.SetLeft(vt, 131); Canvas.SetTop(vt, 98); c.Children.Add(vt);
        return c;
    }
    void Skyline(Canvas into, Random rnd, Brush body, double minH, double maxH, double minW, double maxW, string[] lit, double density, double win) {
        double x = -40;
        while (x < W + 40) {
            double bw = Math.Round(minW + rnd.NextDouble() * (maxW - minW)), bh = Math.Round(minH + rnd.NextDouble() * (maxH - minH));
            Rect(into, x, horizon - bh, bw + 1, bh, body);
            for (double wy = horizon - bh + 4; wy < horizon - 3; wy += win + 3)
                for (double wx = x + 3; wx < x + bw - 2; wx += win + 2)
                    if (rnd.NextDouble() < density) { var r = Rect(into, wx, wy, win, win, B(lit[rnd.Next(lit.Length)])); windows.Add(r); winSeed.Add(rnd.Next(100000)); }
            if (rnd.NextDouble() < 0.18 && bh > 50) { var n = Rect(into, x + bw - 2, horizon - bh + 10, 4, Math.Min(30, bh - 20), B(lit[rnd.Next(lit.Length)])); neon.Add(n); }
            x += bw + Math.Round(rnd.NextDouble() * 6);
        }
    }

    // the chrome logo, one letter at a time so each can bounce: shadow, chrome fill, palette-cycling edge, a shine sweep
    TranslateTransform sweepMove = new TranslateTransform(); double sweepP = 1;
    public void BuildLogo(Canvas into, string text, string fontFamily, double size, double x, double y) {
        into.Children.Clear(); letterMove.Clear();
        var tf = new Typeface(new FontFamily(fontFamily), FontStyles.Italic, FontWeights.Black, FontStretches.Normal);
        Func<string, FormattedText> F = s => new FormattedText(s, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, tf, size, Brushes.White, 1.0);
        var whole = F(text); logoW = whole.WidthIncludingTrailingWhitespace;
        var bounds = whole.BuildGeometry(new Point(0, 0)).Bounds;
        var chrome = new LinearGradientBrush(); chrome.MappingMode = BrushMappingMode.Absolute; chrome.StartPoint = new Point(0, bounds.Top); chrome.EndPoint = new Point(0, bounds.Bottom);
        chrome.GradientStops.Add(new GradientStop(C("#FFFFFF"), 0)); chrome.GradientStops.Add(new GradientStop(C("#CDE7FF"), 0.38));
        chrome.GradientStops.Add(new GradientStop(C("#3A2C8C"), 0.5)); chrome.GradientStops.Add(new GradientStop(C("#8A5CFF"), 0.66));
        chrome.GradientStops.Add(new GradientStop(C("#FF8AE8"), 1));
        edge = new SolidColorBrush(cycle[0]);
        shine = new TranslateTransform(-1.2 * logoW, 0);
        var all = new Canvas(); all.RenderTransform = logoJump; into.Children.Add(all);
        double x0 = x - logoW / 2;
        // the colour band repeats every sweepP across the word and slides one band along every 6 s
        sweepP = Math.Round(logoW * 0.6);
        var mask = new LinearGradientBrush(); mask.MappingMode = BrushMappingMode.Absolute; mask.StartPoint = new Point(0, bounds.Top); mask.EndPoint = new Point(0, bounds.Bottom);
        mask.GradientStops.Add(new GradientStop(Color.FromArgb(0, 0, 0, 0), 0.47)); mask.GradientStops.Add(new GradientStop(Color.FromArgb(200, 0, 0, 0), 0.58)); mask.GradientStops.Add(new GradientStop(Color.FromArgb(200, 0, 0, 0), 1));
        for (int i = 0; i < text.Length; i++) {
            double lx = F(text.Substring(0, i)).WidthIncludingTrailingWhitespace;
            var geo = F(text.Substring(i, 1)).BuildGeometry(new Point(0, 0));
            var move = new TranslateTransform(); letterMove.Add(move);
            var tg = new TransformGroup(); tg.Children.Add(new SkewTransform(-14, 0)); tg.Children.Add(move);
            var shadow = new Path(); shadow.Data = geo; shadow.Fill = B("#1A0533"); shadow.RenderTransform = tg;
            Canvas.SetLeft(shadow, x0 + lx + 5); Canvas.SetTop(shadow, y + 5);
            var body = new Path(); body.Data = geo; body.Fill = chrome; body.Stroke = edge; body.StrokeThickness = 3; body.StrokeLineJoin = PenLineJoin.Round; body.RenderTransform = tg;
            Canvas.SetLeft(body, x0 + lx); Canvas.SetTop(body, y);
            var sh = new LinearGradientBrush(); sh.MappingMode = BrushMappingMode.Absolute; sh.StartPoint = new Point(0, 0); sh.EndPoint = new Point(logoW, logoW * 0.3);
            sh.GradientStops.Add(new GradientStop(Color.FromArgb(0, 255, 255, 255), 0.40)); sh.GradientStops.Add(new GradientStop(Color.FromArgb(200, 255, 255, 255), 0.5));
            sh.GradientStops.Add(new GradientStop(Color.FromArgb(0, 255, 255, 255), 0.60));
            var st = new TransformGroup(); st.Children.Add(shine); st.Children.Add(new TranslateTransform(-lx, 0)); sh.Transform = st;
            var gloss = new Path(); gloss.Data = geo; gloss.Fill = sh; gloss.RenderTransform = tg;
            Canvas.SetLeft(gloss, x0 + lx); Canvas.SetTop(gloss, y);
            var sw = new LinearGradientBrush(); sw.MappingMode = BrushMappingMode.Absolute; sw.StartPoint = new Point(0, 0); sw.EndPoint = new Point(sweepP, 0); sw.SpreadMethod = GradientSpreadMethod.Repeat;
            sw.GradientStops.Add(new GradientStop(C("#4D8BFF"), 0)); sw.GradientStops.Add(new GradientStop(C("#9B5CFF"), 0.25)); sw.GradientStops.Add(new GradientStop(C("#FF4FD8"), 0.5));
            sw.GradientStops.Add(new GradientStop(C("#2FE6D0"), 0.75)); sw.GradientStops.Add(new GradientStop(C("#4D8BFF"), 1));
            var swt = new TransformGroup(); swt.Children.Add(sweepMove); swt.Children.Add(new TranslateTransform(-lx, 0)); sw.Transform = swt;
            var band = new Path(); band.Data = geo; band.Fill = sw; band.OpacityMask = mask; band.RenderTransform = tg;
            Canvas.SetLeft(band, x0 + lx); Canvas.SetTop(band, y);
            all.Children.Add(shadow); all.Children.Add(body); all.Children.Add(band); all.Children.Add(gloss);
        }
    }
    // the song and its cues (times in song seconds); letters = which letter each note bounces
    double beatP = 0, beatPh = 0;   // the song's beat grid (seconds a beat, where the first one falls)
    public void SetMusic(MediaPlayer p, double[] notes, int[] letters, double[] kicks, double period, double phase) {
        player = p; noteT = notes ?? new double[0]; noteL = letters ?? new int[0]; kickT = kicks ?? new double[0]; beatP = period; beatPh = phase;
    }

    Image lounge; BitmapSource[][] loungePoses; double[] loungeSink, loungeSpot; double loungeFps = 12, barX = -1, barY = -1, barW = 0;
    Image[] ghost = new Image[3]; Polygon[] spark = new Polygon[6]; ScaleTransform[] sparkSize = new ScaleTransform[6];
    TextBlock ticker; double tickerW;
    // traffic: the same two pictures in other paints, Supras going our way in the outer left lane, RX-7s coming at us in
    // the outer right one. Each runs round a 44-unit stretch of bridge a whole number of times a loop, so it repeats.
    List<Canvas> tCar = new List<Canvas>(); List<ScaleTransform> tScale = new List<ScaleTransform>();
    List<double> tP0 = new List<double>(), tV = new List<double>(), tLat = new List<double>(), tW = new List<double>(), tH = new List<double>(), tS = new List<double>();
    const double TRAFFIC_SPAN = 44;
    public void SetTraffic(BitmapSource[] away, BitmapSource[] oncoming) {
        if (!bridge) return;
        for (int k = 0; away != null && k < away.Length; k++) AddTraffic(away[k], 5 + k * TRAFFIC_SPAN / away.Length, TRAFFIC_SPAN * 2 / Loop, -HWR * 0.75, CS);
        for (int k = 0; oncoming != null && k < oncoming.Length; k++) AddTraffic(oncoming[k], 3 + k * TRAFFIC_SPAN / oncoming.Length, -TRAFFIC_SPAN * 3 / Loop, HWR * 0.75, CS * bFix);
    }
    void AddTraffic(BitmapSource pic, double p0, double v, double lat, double scale) {
        if (pic == null) return;
        double w, h; var c = Pic(pic, out w, out h); var st = new ScaleTransform(1, 1); c.RenderTransform = st; c.Visibility = Visibility.Hidden;
        scene.Children.Add(c); tCar.Add(c); tScale.Add(st); tP0.Add(p0); tV.Add(v); tLat.Add(lat); tW.Add(w); tH.Add(h); tS.Add(scale);
    }
    public void SetTicker(TextBlock tb, double width) { ticker = tb; tickerW = width; }

    // the welcome sign: 16-bit pixel letters (a 5x7 font, each pixel a block with a dark shadow), each row its own
    // colour like an old console title; the letters pop in one by one as the camera stops, then blink out
    static readonly Dictionary<char, string> PixFont = new Dictionary<char, string> {
        {'W', "#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#"}, {'E', "#####|#....|#....|####.|#....|#....|#####"}, {'L', "#....|#....|#....|#....|#....|#....|#####"},
        {'C', ".###.|#...#|#....|#....|#....|#...#|.###."}, {'O', ".###.|#...#|#...#|#...#|#...#|#...#|.###."}, {'M', "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#"},
        {'T', "#####|..#..|..#..|..#..|..#..|..#..|..#.."}, {'V', "#...#|#...#|#...#|#...#|#...#|.#.#.|..#.."}, {'i', "..#..|.....|.##..|..#..|..#..|..#..|.###."},
        {'B', "####.|#...#|#...#|####.|#...#|#...#|####."}, {'Y', "#...#|#...#|.#.#.|..#..|..#..|..#..|..#.."}
    };
    List<Canvas> welcome = new List<Canvas>(); List<ScaleTransform> welcomeSize = new List<ScaleTransform>();
    void PixLine(string text, double px, double x0, double y0, string[] rowCols) {
        double x = x0;
        foreach (char ch in text) {
            string g; if (!PixFont.TryGetValue(ch, out g)) { x += px * 4; continue; }
            var lc = new Canvas(); var sc = new ScaleTransform(0, 0, px * 2.5, px * 3.5); lc.RenderTransform = sc;
            string[] rows = g.Split('|');
            for (int pass = 0; pass < 2; pass++)
                for (int ry = 0; ry < 7; ry++) for (int rx = 0; rx < 5; rx++) {
                    if (rows[ry][rx] != '#') continue;
                    var r = new Rectangle(); r.Width = px + 0.3; r.Height = px + 0.3;
                    r.Fill = pass == 0 ? B("#12061F") : B(rowCols[ry]);
                    Canvas.SetLeft(r, rx * px + (pass == 0 ? px * 0.6 : 0)); Canvas.SetTop(r, ry * px + (pass == 0 ? px * 0.6 : 0)); lc.Children.Add(r);
                }
            Canvas.SetLeft(lc, x); Canvas.SetTop(lc, y0); Panel.SetZIndex(lc, 3600); lc.Visibility = Visibility.Hidden;
            scene.Children.Add(lc); welcome.Add(lc); welcomeSize.Add(sc);
            x += px * 6;
        }
    }
    void BuildWelcome() {
        PixLine("WELCOME TO", 3, 26, 118, new[] { "#FFFFFF", "#E6F7FF", "#BDEFFF", "#8FE3FF", "#5ED3F2", "#3FBCE0", "#2A9BC4" });
        PixLine("ViBECiTY", 5, 26, 146, new[] { "#FFE6FA", "#FFB3EC", "#FF7ADB", "#FF4FD8", "#D64BEA", "#A35CFF", "#7A5CFF" });
    }
    void WelcomeAt(double c) {
        for (int i = 0; i < welcome.Count; i++) {
            double t0 = 9.6 + i * 0.07, d = c - t0;
            bool on = d >= 0 && c < 19.2 && !(c > 18.4 && Math.Floor(c * 8) % 2 == 0);   // pops in, holds, blinks out
            if (!on) { if (welcome[i].Visibility != Visibility.Hidden) welcome[i].Visibility = Visibility.Hidden; continue; }
            double k = d < 0.12 ? d / 0.12 * 1.25 : (d < 0.22 ? 1.25 - (d - 0.12) / 0.1 * 0.25 : 1);
            welcomeSize[i].ScaleX = welcomeSize[i].ScaleY = k; welcome[i].Visibility = Visibility.Visible;
        }
    }

    // side rails like the club site's: letters stacked down a clipped strip (Latin turned sideways, or katakana
    // upright), copies stacked so it wraps, fading out at both ends; each rail scrolls down one block every period
    List<TranslateTransform> kanaMove = new List<TranslateTransform>(); List<double> kanaH = new List<double>(); double kanaPeriod = 12;
    public void SetKana(Canvas into, double period) { into.Children.Clear(); kanaMove.Clear(); kanaH.Clear(); kanaPeriod = period; }
    public void AddKana(Canvas into, double x, double top, double height, string text, bool sideways, string font, double size, string colour, double opacity) {
        var strip = new Canvas(); strip.ClipToBounds = true; strip.Height = height; strip.IsHitTestVisible = false; strip.Opacity = opacity;
        Canvas.SetLeft(strip, x); Canvas.SetTop(strip, top);
        var fade = new LinearGradientBrush(); fade.StartPoint = new Point(0, 0); fade.EndPoint = new Point(0, 1);
        fade.GradientStops.Add(new GradientStop(Color.FromArgb(0, 0, 0, 0), 0)); fade.GradientStops.Add(new GradientStop(Colors.Black, 0.15));
        fade.GradientStops.Add(new GradientStop(Colors.Black, 0.85)); fade.GradientStops.Add(new GradientStop(Color.FromArgb(0, 0, 0, 0), 1));
        strip.OpacityMask = fade;
        var ink = new SolidColorBrush((Color)ColorConverter.ConvertFromString(colour)); ink.Freeze();
        Func<TextBlock> make = () => {
            var tb = new TextBlock(); tb.FontFamily = new FontFamily(font); tb.FontSize = size; tb.FontWeight = FontWeights.Bold; tb.Foreground = ink;
            if (sideways) { tb.Text = text; tb.LayoutTransform = new RotateTransform(90); }
            else {
                var sb = new System.Text.StringBuilder();
                for (int i = 0; i < text.Length; i++) { if (i > 0) sb.Append('\n'); sb.Append(text[i]); }
                tb.Text = sb.ToString(); tb.TextAlignment = TextAlignment.Center;
                tb.LineStackingStrategy = LineStackingStrategy.BlockLineHeight; tb.LineHeight = Math.Round(size * 1.18);
            }
            return tb;
        };
        var probe = make(); probe.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));
        double h = probe.DesiredSize.Height; if (h < 1) return;
        var stack = new StackPanel(); var mv = new TranslateTransform(0, -h); stack.RenderTransform = mv;
        int copies = (int)Math.Ceiling(height / h) + 2;
        for (int i = 0; i < copies; i++) stack.Children.Add(i == 0 ? probe : make());
        strip.Width = probe.DesiredSize.Width; strip.Children.Add(stack); into.Children.Add(strip);
        kanaMove.Add(mv); kanaH.Add(h);
    }
    void KanaAt(double t) {
        for (int i = 0; i < kanaMove.Count; i++) kanaMove[i].Y = Math.Round(-kanaH[i] + (t % kanaPeriod) / kanaPeriod * kanaH[i]);
    }
    // her poses share the loop, each at its own spot on the bar. At each change she pulls the club site's trick: the
    // old pose splits into fading copies that drag off towards the new spot and dissolve, while the new pose fades in
    // with a few sparkles round her
    public void SetLounge(Image target, Canvas fx, BitmapSource[][] poses, double[] sink, double[] spot, double fps) {
        if (target == null || poses == null || poses.Length == 0) return;
        lounge = target; loungePoses = poses; loungeSink = sink; loungeSpot = spot; loungeFps = fps;
        if (fx == null) return;
        for (int k = 0; k < ghost.Length; k++) {
            var g = new Image(); g.Stretch = Stretch.Fill; g.IsHitTestVisible = false; g.Opacity = 0;
            RenderOptions.SetBitmapScalingMode(g, BitmapScalingMode.HighQuality);
            fx.Children.Add(g); ghost[k] = g;
        }
        var glow = new DropShadowEffect(); glow.Color = C("#FF4FD8"); glow.BlurRadius = 8; glow.ShadowDepth = 0; glow.Opacity = 0.9; glow.Freeze();
        for (int k = 0; k < spark.Length; k++) {
            var st = Star(0, 0, k % 3 == 0 ? 10 : 6.5, 1.3, 4, B("#FFFFFF")); sparkSize[k] = new ScaleTransform(0, 0);
            st.RenderTransform = sparkSize[k]; st.Opacity = 0; st.IsHitTestVisible = false; st.Effect = glow;
            fx.Children.Add(st); spark[k] = st;
        }
    }
    public void SetLoungeAnchor(double x, double y, double w) { barX = x; barY = y; barW = w; LoungeAt(lastC); }   // the bar: its left, its top, its width
    public void SetLoungeSpot(int i, double f) { if (loungeSpot != null && i < loungeSpot.Length) { loungeSpot[i] = f; LoungeAt(lastC); } }   // where a pose sits along the bar (0..1)
    double lastC;
    // where the sparkles sit round her (fractions of her picture: across from her middle, up from her feet), and when
    // each one goes off after the change
    static readonly double[] SparkX = { -0.38, 0.30, 0.05, 0.42, -0.12, 0.0 }, SparkY = { 0.85, 0.95, 0.35, 0.45, 1.05, 0.6 }, SparkAt = { 0.12, 0.22, 0.34, 0.46, 0.58, 0.05 };
    void LoungeAt(double c) {
        if (lounge == null || barX < 0) return;
        int n = loungePoses.Length; double slot = Loop / n; int pi = Math.Min(n - 1, (int)(c / slot)); double local = c - pi * slot;
        var frs = loungePoses[pi]; var fr = frs[(int)(Wrap(local, frs.Length / loungeFps) * loungeFps) % frs.Length];
        double lw = fr.PixelWidth, lh = fr.PixelHeight, cx = barX + barW * loungeSpot[pi];
        lounge.Source = fr; lounge.Width = lw; lounge.Height = lh;
        lounge.Margin = new Thickness(Math.Round(cx - lw / 2), Math.Round(barY - lh + loungeSink[pi]), 0, 0);
        lounge.Opacity = n < 2 ? 1 : Clamp((local - 0.05) / 0.4);   // fully there right up to the change, then fades in at the new spot
        if (ghost[0] == null || n < 2) return;
        // the afterimage: the old pose's last frame, three copies easing apart towards the new spot as they fade
        int prev = (pi + n - 1) % n; var pf = loungePoses[prev];
        var gfr = pf[(int)(Wrap(slot - 0.001, pf.Length / loungeFps) * loungeFps) % pf.Length];
        double gw = gfr.PixelWidth, gh = gfr.PixelHeight, ox = barX + barW * loungeSpot[prev], dir = cx >= ox ? 1 : -1, u = local / 0.8;
        for (int k = 0; k < ghost.Length; k++) {
            var g = ghost[k];
            if (u >= 1) { if (g.Opacity != 0) g.Opacity = 0; continue; }
            double e = 1 - (1 - u) * (1 - u);
            g.Source = gfr; g.Width = gw; g.Height = gh;
            g.Margin = new Thickness(Math.Round(ox - gw / 2 + dir * (k + 1) * 28 * e), Math.Round(barY - gh + loungeSink[prev]), 0, 0);
            g.Opacity = (0.62 - 0.16 * k) * (1 - u) * (1 - u * 0.3);
        }
        // the sparkles: four round her new spot, two along the trail
        for (int k = 0; k < spark.Length; k++) {
            double f = Pop(local, SparkAt[k], 0.45);
            var st = spark[k];
            if (f <= 0) { if (st.Opacity != 0) st.Opacity = 0; continue; }
            double sx = k < 4 ? cx + lw * SparkX[k] : ox + dir * (k - 2) * 26, sy = k < 4 ? barY - lh * SparkY[k] : barY - gh * SparkY[k];
            Canvas.SetLeft(st, Math.Round(sx)); Canvas.SetTop(st, Math.Round(sy));
            sparkSize[k].ScaleX = sparkSize[k].ScaleY = f; st.Opacity = f;
        }
    }
    public void SetRoadside(BitmapSource[] frames, double fps) {
        if (frames == null || frames.Length == 0) return;
        roadFrames = frames; roadFps = fps;
        roadside = new Image(); roadside.Stretch = Stretch.Fill; roadside.Source = frames[0];
        RenderOptions.SetBitmapScalingMode(roadside, BitmapScalingMode.HighQuality);
        scene.Children.Add(roadside);
    }
    // the dark parts of a car picture only (its tyres): the tread lines are masked to these, so they never run onto the paint
    static Dictionary<BitmapSource, BitmapSource> tyreMasks = new Dictionary<BitmapSource, BitmapSource>();
    static BitmapSource TyreMask(BitmapSource pic) {
        BitmapSource m;
        if (tyreMasks.TryGetValue(pic, out m)) return m;
        var src = new FormatConvertedBitmap(pic, PixelFormats.Bgra32, null, 0);
        int w = src.PixelWidth, h = src.PixelHeight; var px = new byte[w * h * 4]; src.CopyPixels(px, w * 4, 0);
        for (int i = 0; i < px.Length; i += 4) {
            double lum = 0.11 * px[i] + 0.59 * px[i + 1] + 0.3 * px[i + 2];
            byte a = (byte)(px[i + 3] > 128 && lum < 62 ? 255 : 0);
            px[i] = px[i + 1] = px[i + 2] = 0; px[i + 3] = a;
        }
        m = BitmapSource.Create(w, h, pic.DpiX, pic.DpiY, PixelFormats.Bgra32, null, px, w * 4); m.Freeze();
        tyreMasks[pic] = m; return m;
    }
    // walls and roof in depth slices from the nearest visible point to the far portal, panels banded so they rush past,
    // lamps down the middle of the roof and along the walls, and the portal's face (with a neon edge) while we're outside
    void Tunnel(double travel) {
        double zn = Math.Max(0.45, TUN_A - travel), zf = Math.Min(34, TUN_B - travel), wx = HWR * 1.15;
        bool any = zf > zn;
        for (int k = 0; k < TUN_K; k++) {
            if (!any) { tWallL[k].Visibility = tWallR[k].Visibility = tRoof[k].Visibility = Visibility.Hidden; continue; }
            double za = zn * Math.Pow(zf / zn, (double)k / TUN_K), zb = zn * Math.Pow(zf / zn, (double)(k + 1) / TUN_K), zm = (za + zb) / 2;
            double fog = Math.Min(1, 0.05 * zm); bool band = Math.Floor((zm + travel) / 0.22) % 2 == 0;
            var wc = new SolidColorBrush(Lerp(band ? C("#2A2340") : C("#221C35"), C("#0C0916"), fog));
            var rc = new SolidColorBrush(Lerp(band ? C("#1C1730") : C("#181428"), C("#0A0814"), fog));
            double xa = W / 2 + wx / za, xb = W / 2 + wx / zb, xla = W / 2 - wx / za, xlb = W / 2 - wx / zb;
            double ga = Y(za), gb = Y(zb), ta = Y(za) - TUN_H / za, tb = Y(zb) - TUN_H / zb;
            tWallL[k].Points = new PointCollection { new Point(xla, ga), new Point(xlb, gb), new Point(xlb, tb), new Point(xla, ta) };
            tWallR[k].Points = new PointCollection { new Point(xa, ga), new Point(xb, gb), new Point(xb, tb), new Point(xa, ta) };
            tRoof[k].Points = new PointCollection { new Point(xla, ta), new Point(xlb, tb), new Point(xb, tb), new Point(xa, ta) };
            tWallL[k].Fill = tWallR[k].Fill = wc; tRoof[k].Fill = rc;
            int zi = Math.Max(1, (int)(2000 - zm * 100) - 30);
            foreach (var pg in new[] { tWallL[k], tWallR[k], tRoof[k] }) { pg.Visibility = Visibility.Visible; Panel.SetZIndex(pg, zi); }
        }
        // lamps: 10 down the roof's middle, 10 along each wall at shoulder height, every 0.36 of depth
        for (int k = 0; k < tLamp.Length; k++) {
            int row = k % 10, kind = k / 10;
            double z = 0.45 + Wrap(TUN_A + row * 0.36 - travel - 0.45, 3.6);
            bool on = any && InTunnel(z + travel) && z >= 0.45;
            var lp = tLamp[k];
            if (!on) { lp.Visibility = Visibility.Hidden; tLampGlow[k].Visibility = Visibility.Hidden; if (kind == 0) tFloor[row].Visibility = Visibility.Hidden; continue; }
            double lw = (kind == 0 ? 46 : 8) / z, lh = (kind == 0 ? 7 : 26) / z;
            double lx = kind == 0 ? W / 2 - lw / 2 : (kind == 1 ? W / 2 - wx / z + 2 / z : W / 2 + wx / z - lw - 2 / z);
            double ly = kind == 0 ? Y(z) - TUN_H / z + 4 / z : Y(z) - 170 / z;
            lp.Width = lw; lp.Height = lh; Canvas.SetLeft(lp, lx); Canvas.SetTop(lp, ly); lp.Visibility = Visibility.Visible;
            lp.Opacity = Clamp((34 - z) / 6); Panel.SetZIndex(lp, (int)(2000 - z * 100) - 20);
            {   // the glow round the lamp
                var g = tLampGlow[k]; double gw = (kind == 0 ? 170 : 70) / z, gh = (kind == 0 ? 80 : 110) / z;
                g.Width = gw; g.Height = gh; Canvas.SetLeft(g, lx + lw / 2 - gw / 2); Canvas.SetTop(g, ly + lh / 2 - gh / 2); g.Opacity = lp.Opacity; g.Visibility = Visibility.Visible;
                Panel.SetZIndex(g, (int)(2000 - z * 100) - 21);
            }
            if (kind == 0) {   // and the pool it throws on the road below
                var fp = tFloor[row]; double fw = 320 / z, fh = 70 / z;
                fp.Width = fw; fp.Height = fh; Canvas.SetLeft(fp, W / 2 - fw / 2); Canvas.SetTop(fp, Y(z) - fh * 0.6); fp.Opacity = lp.Opacity * 0.8; fp.Visibility = Visibility.Visible;
                Panel.SetZIndex(fp, (int)(2000 - z * 100) - 22);
            }
        }
        // the portal's face, while it's still ahead of us
        double zp = TUN_A - travel;
        if (zp > 0.45 && zp < 34) {
            double hx = wx / zp, ox = (wx + 560) / zp, gY = Y(zp), top = gY - (TUN_H + 230) / zp, hole = gY - TUN_H / zp;
            var face = new PathGeometry(); face.FillRule = FillRule.EvenOdd;
            face.Figures.Add(Quad(W / 2 - ox, gY, W / 2 + ox, top));
            face.Figures.Add(Quad(W / 2 - hx, gY, W / 2 + hx, hole));
            portal.Data = face; portal.Visibility = Visibility.Visible;
            var edge = new PathGeometry(); var ef = new PathFigure(); ef.StartPoint = new Point(W / 2 - hx, gY); ef.IsClosed = false;
            ef.Segments.Add(new PolyLineSegment(new[] { new Point(W / 2 - hx, hole), new Point(W / 2 + hx, hole), new Point(W / 2 + hx, gY) }, true));
            edge.Figures.Add(ef); portalNeon.Data = edge; portalNeon.StrokeThickness = Math.Max(1, 9 / zp); portalNeon.Visibility = Visibility.Visible;
            double fade = Clamp((34 - zp) / 5);
            portal.Opacity = fade; portalNeon.Opacity = fade;
            Panel.SetZIndex(portal, (int)(2000 - zp * 100) - 25); Panel.SetZIndex(portalNeon, (int)(2000 - zp * 100) - 24);
        } else { portal.Visibility = Visibility.Hidden; portalNeon.Visibility = Visibility.Hidden; }
    }
    static PathFigure Quad(double x0, double y0, double x1, double y1) {
        var f = new PathFigure(); f.StartPoint = new Point(x0, y0); f.IsClosed = true;
        f.Segments.Add(new PolyLineSegment(new[] { new Point(x1, y0), new Point(x1, y1), new Point(x0, y1) }, true));
        return f;
    }
    public void Start() { CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) { double t = sw.Elapsed.TotalSeconds; double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t; Frame(t, dt); }

    // distance covered in [t0, min(c, t0+T)] while the speed eases from a to b
    static double Seg(double c, double t0, double T, double a, double b) {
        double x = Clamp((c - t0) / T);
        return T * (a * x + (b - a) * (x * x * x - x * x * x * x / 2));
    }
    // how far the camera is down the road: cruise 0-6, stop 6-7.5, still, back up with the RX-7 19-28, forward 28-30
    static double Travel(double c) {
        return Seg(c, 0, CH, V, V) + Seg(c, CH, 1.5, V, 0) + Seg(c, 22, 1.5, 0, -U) + Seg(c, 23.5, TR, -U, -U) + Seg(c, 32, 2, -U, 0) + Seg(c, 34, 2, 0, V);
    }
    double Y(double z) { return horizon + (baseY - horizon) / z; }
    // the cars' moves were written for a 30 s loop; this maps the 36 s loop's time onto them (the chase and the
    // backing-up stretch longer, everything else keeps its pace)
    static double Old(double c) {
        if (c < CH) return c * 6 / CH;
        if (c < 23.5) return c - 3;
        if (c < 32) return 20.5 + (c - 23.5) * 5.5 / TR;
        return c - 6;
    }
    static double Pop(double c, double t0, double len) { double d = c - t0; return (d < 0 || d > len) ? 0 : Math.Sin(Math.PI * d / len); }
    static double Bounce(double d) { if (d < 0 || d > 0.45) return 0; return d < 0.05 ? d / 0.05 : Math.Exp(-(d - 0.05) / 0.09); }

    public void Frame(double t, double dt) {
        double c = Wrap(t, Loop), travel = Travel(c);
        if (ticker != null && tickerW > 0) Canvas.SetLeft(ticker, -Wrap(c * Math.Max(1, Math.Round(40 * Loop / tickerW)) * tickerW / Loop, tickerW));
        for (int k = 0; k < tCar.Count; k++) {
            double z = Wrap(tP0[k] + tV[k] * c, TRAFFIC_SPAN) - travel;
            if (z < 0.55 || z > 32) { tCar[k].Visibility = Visibility.Hidden; continue; }
            double s2 = tS[k] / z;
            tScale[k].ScaleX = tScale[k].ScaleY = s2;
            Canvas.SetLeft(tCar[k], W / 2 + tLat[k] / z - tW[k] * s2 / 2); Canvas.SetTop(tCar[k], Y(z) - tH[k] * s2);
            tCar[k].Opacity = Clamp((32 - z) / 4) * Clamp((z - 0.55) / 0.3); tCar[k].Visibility = Visibility.Visible;
            Panel.SetZIndex(tCar[k], (int)(2000 - z * 100));
        }
        lastC = c; LoungeAt(c); KanaAt(c); WelcomeAt(c);
        int beat = (int)Math.Floor(c / 1.5);   // 20 beats a loop: twinkles and flickers change on the beat
        for (int i = 0; i < stars.Length; i++) stars[i].Opacity = ((beat + (int)starPh[i]) % 4 == 0) ? 0.3 : 1;
        for (int i = 0; i < windows.Count; i++) windows[i].Opacity = (Hash(winSeed[i], beat) % 9 == 0) ? 0.15 : 1;
        for (int i = 0; i < neon.Count; i++) neon[i].Opacity = (Hash(i, (int)Math.Floor(c * 4)) % 7 == 0) ? 0.25 : 1;
        beacon.Opacity = (Wrap(c, 1.5) < 0.4) ? 1 : 0.15;
        if (variant == "desert") {   // heat lightning: two flickers a loop, one with a bolt (both inside the 36 s loop)
            double fl = Math.Max(Math.Max(Pop(c, 5.2, 0.12), 0.7 * Pop(c, 5.42, 0.1)), Math.Max(0.8 * Pop(c, 22.6, 0.14), 0.5 * Pop(c, 22.85, 0.08)));
            skyFlash.Opacity = 0.22 * fl; bolt.Opacity = c > 22.55 && c < 22.95 ? fl : 0;
        }
        // the city rises as the camera nears it and sinks as it backs off (the near layer moves more)
        double rise = Ease((travel + 1) / 10.75), sway = Math.Sin(c * Math.PI * 2 / 6), o = Old(c);
        midScale.ScaleX = midScale.ScaleY = 0.9 + 0.14 * rise; midMove.X = Math.Round(-sway * 3); midMove.Y = Math.Round((1 - rise) * 95);
        farScale.ScaleX = farScale.ScaleY = 0.95 + 0.06 * rise; farMove.X = Math.Round(-sway * 1.5); farMove.Y = Math.Round((1 - rise) * 45);
        cityGlow.Opacity = 0.45 + 0.55 * rise;
        // the road
        Color gA = gA0, gB = gB0, rA = rA0, rB = rB0, haze = haze0;
        for (int i = 0; i < rows; i++) {
            double dy = (i + 1) * 2, z = (baseY - horizon) / dy;
            bool odd = (Math.Floor((z + travel) / 0.5) % 2) == 0;
            double fog = Math.Min(1, 0.06 * z), hw = HWR / z, cx = W / 2;
            ground[i].Fill = new SolidColorBrush(Lerp(odd ? gA : gB, haze, fog));
            road[i].Fill = new SolidColorBrush(Lerp(odd ? rA : rB, haze, fog)); road[i].Width = hw * 2; Canvas.SetLeft(road[i], cx - hw);
            double ew = Math.Max(0.8, 6 / z);
            edgeL[i].Width = ew; Canvas.SetLeft(edgeL[i], cx - hw); edgeL[i].Opacity = 1 - fog;
            edgeR[i].Width = ew; Canvas.SetLeft(edgeR[i], cx + hw - ew); edgeR[i].Opacity = 1 - fog;
            double dw = Math.Max(0.6, 5 / z);
            dash[i].Width = odd ? dw : 0; Canvas.SetLeft(dash[i], cx - dw / 2); dash[i].Opacity = 1 - fog;
            if (bridge) {
                // ripples on the water: the stripes run with the camera like the road's, and shimmer
                double wv = 0.5 + 0.5 * Math.Sin(z * 5.3 + travel * 5.3 + 2 * Math.PI * c / 3);
                bool tun = InTunnel(z + travel);
                ground[i].Fill = new SolidColorBrush(tun ? Lerp(C("#14101E"), C("#0A0812"), fog) : Lerp(Lerp(gA, gB, wv), haze, fog * 0.8));
                double lw = Math.Max(0.6, 4 / z);   // the lane lines, dashed like the middle
                bool fourLanes = HWR > 300;
                laneL[i].Width = odd && fourLanes ? lw : 0; Canvas.SetLeft(laneL[i], cx - hw / 2 - lw / 2); laneL[i].Opacity = 0.85 * (1 - fog);
                laneR[i].Width = odd && fourLanes ? lw : 0; Canvas.SetLeft(laneR[i], cx + hw / 2 - lw / 2); laneR[i].Opacity = 0.85 * (1 - fog);
                double sw = hw * 0.1;   // the sidewalk, out to the railing
                sideL[i].Width = sw; Canvas.SetLeft(sideL[i], cx - hw - sw); sideR[i].Width = sw; Canvas.SetLeft(sideR[i], cx + hw);
                var sc = new SolidColorBrush(Lerp(odd ? C("#2A2438") : C("#262033"), haze, fog));
                sideL[i].Fill = sc; sideR[i].Fill = sc;
                if (i < REFL) {   // the skyline upside down in the water, broken up by the ripples
                    double D = midMove.Y, rip = (1.6 + i * 0.75) * Math.Sin(2 * Math.PI * c / 1.5 + i * 0.9) + midMove.X;
                    double srcY = Math.Max(0, Math.Min(horizon - 1, horizon - 1.5 - i * 1.7 - D));
                    double xl = cx - hw - sw, xr = cx + hw + sw;
                    reflL[i].Width = Math.Max(0, xl); reflBL[i].Viewbox = new Rect(rip, srcY, Math.Max(1, xl), 1.5);
                    reflR[i].Width = Math.Max(0, W - xr); Canvas.SetLeft(reflR[i], xr); reflBR[i].Viewbox = new Rect(xr + rip, srcY, Math.Max(1, W - xr), 1.5);
                    double ro = 0.66 * (1 - (double)i / REFL) * Clamp(rise * 1.5) * (0.85 + 0.15 * Math.Sin(2 * Math.PI * c / 2 + i));
                    if (tun) ro = 0;
                    reflL[i].Opacity = ro; reflR[i].Opacity = ro;
                }
            }
        }
        if (bridge) {
            for (int k = 0; k < moonGlint.Length; k++) {   // the moon's glitter (the moon's at infinity, so it stays put)
                double gw = (10 - k * 0.5) * (0.5 + 0.5 * Math.Sin(2 * Math.PI * c / 2 + k * 1.7));
                moonGlint[k].Width = Math.Max(0, gw); Canvas.SetLeft(moonGlint[k], 115 - gw / 2 + 2 * Math.Sin(2 * Math.PI * c / 3 + k)); moonGlint[k].Opacity = 0.55 * (1 - k / 12.0);
            }
            for (int k = 0; k < glints.Length; k++) {      // neon glints sliding past on the water
                double z = 0.7 + Wrap(glintZ[k] - travel, 14);
                double gx = W / 2 + glintL[k] / z, gy = Y(z), gw = Math.Max(1, 9 / z);
                glints[k].Width = gw; Canvas.SetLeft(glints[k], gx - gw / 2); Canvas.SetTop(glints[k], gy);
                bool on = ((int)Math.Floor(c * 2) + (int)glintPh[k]) % 4 != 0;
                glints[k].Opacity = on && !InTunnel(z + travel) ? Clamp((14 - z) / 3) * 0.8 : 0;
            }
            // the railing: posts at a steady spacing, and the rails as bands through their tops (thicker up close)
            for (int k = 0; k < POSTS; k++) {
                double z = 0.45 + Wrap((k / 2) * POST_GAP - travel, POST_FAR);
                double s2 = 1 / z, px = W / 2 + postSide[k] * RAILX * s2, pw = Math.Max(1, 5 * s2), ph = 70 * s2;
                posts[k].Width = pw; posts[k].Height = ph; Canvas.SetLeft(posts[k], px - pw / 2); Canvas.SetTop(posts[k], Y(z) - ph);
                posts[k].Opacity = InTunnel(z + travel) ? 0 : Clamp((POST_FAR - z) / 2); Panel.SetZIndex(posts[k], (int)(2000 - z * 100));
            }
            for (int k = 0; k < 4; k++) {
                double side = k % 2 == 0 ? -1 : 1, top = k < 2 ? 40 : 72, th = k < 2 ? 4 : 6;
                var pts = new PointCollection();
                double r0 = Math.Max(0.45, InTunnel(0.45 + travel) || travel + 0.45 < TUN_B ? TUN_B - travel : 0.45);   // the railing starts where the tunnel ends
                if (r0 > 14) { rails[k].Points = new PointCollection(); continue; }
                for (double z = r0; z <= 14; z *= 1.12) pts.Add(new Point(W / 2 + side * RAILX / z, Y(z) - top / z));
                for (double z = 14; z >= r0; z /= 1.12) pts.Add(new Point(W / 2 + side * RAILX / z, Y(z) - (top - th) / z));
                rails[k].Points = pts;
            }
            Tunnel(travel);
            // VIBUNNY on the sidewalk, to scale (her picture's height = about 1.9 m with the ears, like the cars' scale)
            if (roadside != null) {
                double z = ROAD_AT - travel;
                if (z < 0.5 || z > 30) roadside.Visibility = Visibility.Hidden;
                else {
                    var fr = roadFrames[(int)(Wrap(c, roadFrames.Length / roadFps) * roadFps) % roadFrames.Length];
                    double hh = 152 * (CS / 0.47) / z, ww = hh * fr.PixelWidth / fr.PixelHeight;
                    roadside.Source = fr; roadside.Width = ww; roadside.Height = hh;
                    Canvas.SetLeft(roadside, W / 2 + HWR * 1.05 / z - ww / 2); Canvas.SetTop(roadside, Y(z) - hh);
                    roadside.Opacity = Clamp((30 - z) / 6); roadside.Visibility = Visibility.Visible;
                    Panel.SetZIndex(roadside, (int)(2000 - z * 100) + 1);
                }
            }
        }
        for (int i = 0; i < LAMPS; i++) {
            double z = 0.55 + Wrap(i * LAMP_GAP - travel, LAMP_FAR);
            double s = 1 / z, x = W / 2 + lampSide[i] * (bridge ? RAILX : 340) * s;
            var st = (ScaleTransform)lamps[i].RenderTransform; st.ScaleX = s; st.ScaleY = s;
            Canvas.SetLeft(lamps[i], x); Canvas.SetTop(lamps[i], Y(z));
            lamps[i].Opacity = InTunnel(z + travel) ? 0 : Math.Max(0, Math.Min(1, (LAMP_FAR - z) / 2));
            if (lampPool[i] != null && variant != "desert") {   // the pool of light it throws on the road
                var pl = lampPool[i]; double pw = 330 * s, ph = 84 * s;
                pl.Width = pw; pl.Height = ph; Canvas.SetLeft(pl, W / 2 + lampSide[i] * ((bridge ? RAILX : 340) - 40) * s - pw / 2); Canvas.SetTop(pl, Y(z) - ph * 0.55);
                pl.Opacity = lamps[i].Opacity * 0.6; Panel.SetZIndex(pl, (int)(2000 - z * 100) - 3);
            }
            Panel.SetZIndex(lamps[i], (int)(2000 - z * 100));
        }
        // ---- the Supra: chased 0-6, both stop 6-7.5, turbo spools 7.5-9, backfires and launches 9-16.5, back from behind 28-30
        double za = -1, shakeX = 0, shakeY = 0;
        // the camera eases to a stop (o 6-7.5) while the car rolls on at cruising speed, then launches at o 9
        if (o < 6) za = ZF;
        else if (o < 7.5) { double x = (o - 6) / 1.5; za = ZF + 1.5 * V * (x - (x - (x * x * x - x * x * x * x / 2))); }
        else if (o < 9) za = ZF + 0.75 * V + (o - 7.5) * V;
        else if (o < 16.5) { double f = (o - 9) / 7.5; za = ZF + 2.25 * V + (o - 9) * V + 45 * Math.Pow(f, 2.2); shakeY = 2.0 * Pop(o, 9, 0.3); }
        else if (o >= 27) { double f = (o - 27) / 3; za = ZF - 0.55 * Math.Pow(1 - f, 3); }   // back from behind, passing the RX-7 at the camera
        if (za > 0) {
            double s = CS / za, lat = -LANE / za + (o < 6 ? sway * 5 / za : 0);
            double x = W / 2 + lat - aW * s / 2 + shakeX, yb = Y(za) + shakeY;
            aScale.ScaleX = s; aScale.ScaleY = s;
            Canvas.SetLeft(carA, x); Canvas.SetTop(carA, yb - aH * s);
            double vis = Clamp((34 - za) / 4);
            carA.Opacity = vis; carA.Visibility = Visibility.Visible;
            // tail lights always lit, brighter and wider on the brakes (6-9 s)
            double brake = 0.8 + 0.2 * Pop(o, 9, 0.5), ly = yb - aH * s * (1 - (variant == "desert" ? 0.59 : 0.413));   // the interceptor's light bar sits lower
            double gw = aW * s * 0.34 * (0.85 + 0.25 * brake), gh = aH * s * 0.2 * (0.85 + 0.25 * brake);
            foreach (var g in new[] { aGlowL, aGlowR }) { g.Width = gw; g.Height = gh; g.Opacity = vis * brake; g.Visibility = Visibility.Visible; }
            Canvas.SetLeft(aGlowL, x + aW * s * 0.27 - gw / 2); Canvas.SetTop(aGlowL, ly - gh / 2);
            Canvas.SetLeft(aGlowR, x + aW * s * 0.73 - gw / 2); Canvas.SetTop(aGlowR, ly - gh / 2);
            foreach (var g in new[] { aHaloL, aHaloR }) { g.Width = gw * 2.1; g.Height = gh * 2.6; g.Opacity = vis * brake; g.Visibility = Visibility.Visible; }
            Canvas.SetLeft(aHaloL, x + aW * s * 0.27 - gw * 1.05); Canvas.SetTop(aHaloL, ly - gh * 1.3);
            Canvas.SetLeft(aHaloR, x + aW * s * 0.73 - gw * 1.05); Canvas.SetTop(aHaloR, ly - gh * 1.3);
            // the underglow: a red pool under the car that breathes a little (3 s, fits the loop)
            double uw = aW * s * 1.5, uh = aH * s * 0.44;
            aUnder.Width = uw; aUnder.Height = uh; aUnder.Opacity = vis * (0.85 + 0.15 * Math.Sin(2 * Math.PI * c / 3)); aUnder.Visibility = Visibility.Visible;
            Canvas.SetLeft(aUnder, x + aW * s / 2 - uw / 2); Canvas.SetTop(aUnder, yb - uh * 0.72);
            int zi = (int)(2000 - za * 100); Panel.SetZIndex(aUnder, zi - 1); Panel.SetZIndex(carA, zi);
            Panel.SetZIndex(aHaloL, zi + 1); Panel.SetZIndex(aHaloR, zi + 1); Panel.SetZIndex(aGlowL, zi + 2); Panel.SetZIndex(aGlowR, zi + 2);
            // exhaust: spool puffs, then the backfire pops (two at launch, one at each shift)
            double ex = x + aW * s * 0.195, ey = yb - aH * s * 0.21;
            double fp = Math.Max(Math.Max(Pop(o, 9.0, 0.18), 0.9 * Pop(o, 9.22, 0.16)), Math.Max(Math.Max(0.7 * Pop(o, 10.6, 0.14), 0.6 * Pop(o, 11.9, 0.12)), 0.5 * Pop(o, 13.2, 0.12)));
            Roll(treadA, (travel + za) * 3);
            supraX = x + aW * s * 0.62; supraY = Math.Max(30, yb - aH * s * 0.86);   // the glint catches the top of the car (its spoiler), which is in frame even up close
            if (fp > 0) {
                double fsz = aW * s * 0.5 * (0.6 + 0.4 * fp) / 100;   // a backfire you can see from back here
                flameScale.ScaleX = flameScale.ScaleY = fsz; flame.Opacity = vis * Math.Min(1, fp * 1.6); flame.Visibility = Visibility.Visible;
                Canvas.SetLeft(flame, ex - 50); Canvas.SetTop(flame, ey - 50); Panel.SetZIndex(flame, zi + 2);
            } else flame.Visibility = Visibility.Hidden;
            for (int k = 0; k < puffs.Length; k++) {
                double l = o - 9.05 - k * 0.2;   // exhaust smoke as it launches
                if (l >= 0 && l < 0.9) {
                    double ps = (5 + 9 * l) * s * 2;
                    puffs[k].Width = puffs[k].Height = Math.Round(ps); puffs[k].Opacity = 0.5 * (1 - l / 0.9);
                    Canvas.SetLeft(puffs[k], ex - ps / 2 + (k % 2 == 0 ? -1 : 1) * 10 * l * s * 2); Canvas.SetTop(puffs[k], ey - ps / 2 - 28 * l * s * 2);
                    Panel.SetZIndex(puffs[k], zi + 1); puffs[k].Visibility = Visibility.Visible;
                } else puffs[k].Visibility = Visibility.Hidden;
            }
            for (int k = 0; k < dust.Length; k++) {   // the launch kicks up dust at both rear tyres
                double side = (k % 2 == 0) ? -1 : 1;
                Puff(dust[k], (o - 9 - k * 0.28) / 1.0, x + aW * s * (side < 0 ? 0.05 : 0.95), yb - aH * s * 0.03, side, s, zi + 1);
            }
        } else {
            carA.Visibility = aGlowL.Visibility = aGlowR.Visibility = aHaloL.Visibility = aHaloR.Visibility = aUnder.Visibility = flame.Visibility = Visibility.Hidden;
            foreach (var p in puffs) p.Visibility = Visibility.Hidden;
            if (o < 26) foreach (var d in dust) d.Visibility = Visibility.Hidden;
        }
        // ---- the glint, then the RX-7: out of the city 12.3-19, the camera backs up with it 19-26, it takes off past us
        double gp = Pop(o, 13.9, 0.9);   // the twinkle as the two cars cross far down the road (depth ~22)
        double gp2 = Pop(o, 27.25, 0.9);  // and one off the Supra's tail lights as it rolls back into view
        if (gp2 > 0 && supraX > 0) gp = gp2 * 1.6;
        if (gp > 0) {
            double gx = gp2 > 0 && supraX > 0 ? supraX : W / 2, gy = gp2 > 0 && supraX > 0 ? supraY : Y(22) - 4;
            glintScale.ScaleX = glintScale.ScaleY = gp; Canvas.SetLeft(glint, gx); Canvas.SetTop(glint, gy);
            glintGlow.Width = glintGlow.Height = 30 * gp; Canvas.SetLeft(glintGlow, gx - 15 * gp); Canvas.SetTop(glintGlow, gy - 15 * gp);
            glint.Visibility = glintGlow.Visibility = Visibility.Visible; int gz = gp2 > 0 ? 3400 : 1900; Panel.SetZIndex(glint, gz); Panel.SetZIndex(glintGlow, gz - 1);   // the Supra's one sits over the car
        } else glint.Visibility = glintGlow.Visibility = Visibility.Hidden;
        double zb = -1, bx = 0, flash = 0;
        if (o >= 12.3 && o < 19) zb = Hermite((o - 12.3) / 6.7, 40, ZF + 0.75 * U, -10 * 6.7, -U * 6.7);
        else if (o >= 19 && o < 20.5) { double x = (o - 19) / 1.5; zb = ZF + 0.75 * U - U * 1.5 * (x - (x * x * x - x * x * x * x / 2)); }
        else if (o >= 20.5 && o < 26) { double ph = Math.Sin(2 * Math.PI * (o - 20.5) / 5.5); zb = ZF + 0.05 * ph; bx = 6 * ph; }
        else if (o >= 26 && o < 27.7) { double f = (o - 26) / 1.7; zb = ZF - 0.6 * f * f; bx = 80 * f * f; flash = Pop(o, 26, 0.5); }
        if (zb > 0) {
            double s = CS * bFix / zb, lat = LANE / zb + bx;
            double x = W / 2 + lat - bW * s / 2, yb = Y(zb);
            bScale.ScaleX = s; bScale.ScaleY = s;
            Canvas.SetLeft(carB, x); Canvas.SetTop(carB, yb - bH * s);
            double vis = Clamp((34 - zb) / 4);
            carB.Opacity = vis; carB.Visibility = Visibility.Visible;
            double pw = bW * s * 1.5, ph = bH * s * 0.5;
            bPool.Width = pw; bPool.Height = ph; Canvas.SetLeft(bPool, x + bW * s / 2 - pw / 2); Canvas.SetTop(bPool, yb - ph * 0.35); bPool.Opacity = vis; bPool.Visibility = Visibility.Visible;
            double lw = bW * s * 0.38 * (1 + 0.8 * flash), lh = bH * s * 0.3 * (1 + 0.8 * flash);
            foreach (var g in new[] { bLampL, bLampR }) { g.Width = lw; g.Height = lh; g.Opacity = vis; g.Visibility = Visibility.Visible; }
            Canvas.SetLeft(bLampL, x + bW * s * 0.25 - lw / 2); Canvas.SetTop(bLampL, yb - bH * s * 0.68 - lh / 2);
            Canvas.SetLeft(bLampR, x + bW * s * 0.75 - lw / 2); Canvas.SetTop(bLampR, yb - bH * s * 0.68 - lh / 2);
            int zi = (int)(2000 - zb * 100); Panel.SetZIndex(bPool, zi - 1); Panel.SetZIndex(carB, zi); Panel.SetZIndex(bLampL, zi + 1); Panel.SetZIndex(bLampR, zi + 1);
            Roll(treadB, (travel + zb) * 3);
            double fl = (o >= 25.8 && o < 27.7) ? vis * Clamp((1.25 - zb) / 0.75) * Clamp((27.7 - o) / 0.35) : 0;
            Flare(fl, x + bW * s * 0.5, yb - bH * s * 0.68);
            if (o >= 26) for (int k = 0; k < dust.Length; k++) {   // dust off its tyres as it takes off past us
                double side = (k % 2 == 0) ? -1 : 1;
                Puff(dust[k], (o - 26 - k * 0.12) / 0.8, x + bW * s * (side < 0 ? 0.06 : 0.94), yb - bH * s * 0.05, side, s, zi + 1);
            }
        } else {
            Flare(0, 0, 0);
            carB.Visibility = bPool.Visibility = bLampL.Visibility = bLampR.Visibility = Visibility.Hidden;
            if (o >= 26) foreach (var d in dust) d.Visibility = Visibility.Hidden;
        }
        // ---- the logo: edge colours cycle, a shine every 6 s; letters dance to the song (or ripple without one)
        if (edge != null) {
            double p = Wrap(c * cycle.Length / 6, cycle.Length); int a = (int)p;   // 6 s round the colours: divides the 36 s loop
            edge.Color = Lerp(cycle[a], cycle[(a + 1) % cycle.Length], p - a);
            shine.X = (-1.2 + (Wrap(c, 6) / 1.4) * 2.4) * logoW;
            sweepMove.X = Wrap(c, 6) / 6 * sweepP;
            Dance(t, c);
            for (int i = 0; i < letterMove.Count; i++) {   // a wave rolls through the letters (3 s, divides the loop)
                double ph = 2 * Math.PI * (c / 3 - i / (double)letterMove.Count);
                letterMove[i].Y += 3.5 * Math.Sin(ph); letterMove[i].X = 1.5 * Math.Sin(ph + Math.PI / 2);
            }
        }
    }
    void Dance(double t, double c) {
        int n = letterMove.Count;
        double song = -1;
        if (player != null && noteT.Length > 0) {
            double pos = player.Position.TotalSeconds;
            if (Math.Abs(pos - lastPos) > 0.0001) lastMoved = t;
            lastPos = pos;
            if (t - lastMoved < 0.5) song = pos;     // playing (muted = paused = it stops moving)
        }
        if (song < 0) {
            for (int i = 0; i < n; i++) letterMove[i].Y = -2.5 * (1 + Math.Sin(2 * Math.PI * (c / 2 - i / (double)n)));
            logoJump.Y = 0;
            return;
        }
        ApplySong(song);
    }
    public void DanceAt(double song) { if (letterMove.Count > 0) ApplySong(song); }
    void ApplySong(double song) {
        int n = letterMove.Count;
        var amp = new double[n];
        int j = Array.BinarySearch(noteT, song); if (j < 0) j = ~j;
        for (int k = j - 1; k >= 0 && song - noteT[k] < 0.45; k--) {
            int l = Math.Min(n - 1, Math.Max(0, noteL[k]));
            amp[l] = Math.Max(amp[l], Bounce(song - noteT[k]));
        }
        // the steady pulse: every beat bounces the next letter along (a wave in time) and bobs the whole logo a little,
        // so it keeps time where the drums drop out; a kick makes the whole logo jump properly
        double onBeat = 0;
        if (beatP > 0.1) {
            double b = Math.Floor((song - beatPh) / beatP), sinceBeat = song - (beatPh + b * beatP);
            int wl = (int)(((b % n) + n) % n);
            onBeat = Bounce(sinceBeat);
            amp[wl] = Math.Max(amp[wl], 0.55 * onBeat);
        }
        for (int i = 0; i < n; i++) letterMove[i].Y = -11 * amp[i];
        double jump = 0;
        int q = Array.BinarySearch(kickT, song); if (q < 0) q = ~q;
        if (q > 0) jump = Bounce(song - kickT[q - 1]);
        logoJump.Y = -8 * Math.Max(jump, 0.3 * onBeat);
    }
}
'@
}

$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="ViBECiTY" Width="896" Height="919" MinWidth="460" MinHeight="470" WindowStartupLocation="CenterScreen"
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
      <Setter Property="Padding" Value="16,8"/>
      <Setter Property="Margin" Value="0,0,6,0"/>
      <Setter Property="HorizontalContentAlignment" Value="Center"/>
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
        <Canvas.Background><SolidColorBrush Color="#04030C"/></Canvas.Background>
      </Canvas>
      <!-- two text rails down the sky's right edge, like the club site's -->
      <Canvas x:Name="Kana" Grid.Row="0" IsHitTestVisible="False"/>
      <Canvas x:Name="Logo" Grid.Row="0"/>
      <TextBlock x:Name="Presents" Grid.Row="0" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="320,1,0,0" FontSize="13" FontStyle="Italic" Foreground="#FFC2F1" Text="madvillainwill presents"/>
      <TextBlock x:Name="Select" Grid.Row="0" HorizontalAlignment="Right" VerticalAlignment="Bottom" Margin="0,0,12,28" FontSize="11" Foreground="#B0A6D6" IsHitTestVisible="False">
        <TextBlock.Effect><DropShadowEffect Color="#000000" BlurRadius="6" ShadowDepth="0" Opacity="0.9"/></TextBlock.Effect>
      </TextBlock>
      <!-- the version bar, like the bar VIBUNNY lies on at vibecheckcarclub.net: pink into purple, spaced mono letters,
           doriftorabo (drift lab) in katakana at the far end -->
      <Grid x:Name="BarHolder" Grid.Row="0" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="240,94,0,0">
      <Border x:Name="SubBox" Padding="14,4,12,4">
        <Border.Background>
          <LinearGradientBrush StartPoint="0,0" EndPoint="1,0">
            <GradientStop Color="#FF3FB4" Offset="0"/>
            <GradientStop Color="#C04BE8" Offset="0.55"/>
            <GradientStop Color="#8F55FF" Offset="1"/>
          </LinearGradientBrush>
        </Border.Background>
        <Border.Effect><DropShadowEffect Color="#FF2BD6" BlurRadius="16" ShadowDepth="0" Opacity="0.55"/></Border.Effect>
        <StackPanel Orientation="Horizontal">
          <TextBlock x:Name="Sub" FontFamily="Consolas" FontSize="13" FontWeight="Bold" Foreground="#FFFFFF" VerticalAlignment="Center"/>
          <TextBlock FontFamily="Yu Gothic UI, Meiryo UI, MS Gothic" FontSize="11" FontWeight="Bold" Foreground="#FFE6FA" Margin="26,0,0,0" VerticalAlignment="Center" Text="&#x30C9;&#x30EA;&#x30D5;&#x30C8;&#x30FB;&#x30E9;&#x30DC;"/>
        </StackPanel>
      </Border>
        <!-- VIBUNNY lying on it (her picture from tools\make_vibunny.py, when it's there), placed from the bar's own corner
             so she stays on it whatever the window does -->
        <Canvas IsHitTestVisible="False">
          <Image x:Name="Lounge" Stretch="Fill" IsHitTestVisible="False" Visibility="Collapsed"/>
          <Canvas x:Name="LoungeFx" IsHitTestVisible="False"/>
        </Canvas>
      </Grid>
      <!-- SiNCE '22, the neon tag from the club site, tilted on the logo's corner -->
      <Border x:Name="Since" Grid.Row="0" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="768,16,0,0" BorderBrush="#FF4FB0" BorderThickness="2" CornerRadius="3" Padding="6,1" Background="#B30A0614" IsHitTestVisible="False">
        <Border.RenderTransform><RotateTransform Angle="-9"/></Border.RenderTransform>
        <Border.Effect><DropShadowEffect Color="#FF2BD6" BlurRadius="10" ShadowDepth="0" Opacity="0.9"/></Border.Effect>
        <TextBlock FontFamily="Consolas" FontSize="11" FontWeight="Bold" Foreground="#FFC2F1" Text="SiNCE '22"/>
      </Border>
      <!-- the club site's ticker along the bottom of the scene: teal edges, spaced mono lettering, pink stars -->
      <Border x:Name="TickerBar" Grid.Row="0" VerticalAlignment="Bottom" Height="22" Background="#D9080510" BorderBrush="#00D1C1" BorderThickness="0,1,0,1" IsHitTestVisible="False">
        <Canvas x:Name="Ticker" ClipToBounds="True"/>
      </Border>
      <!-- the menu: sections in tabs across the top, the list under them; Tools holds the occasional stuff -->
      <Border Grid.Row="1" Margin="18,10,18,0" Background="#F20C0818" BorderBrush="#3A2C63" BorderThickness="1.5" CornerRadius="4">
        <Grid>
          <Grid.RowDefinitions>
            <RowDefinition Height="Auto"/>
            <RowDefinition Height="*"/>
          </Grid.RowDefinitions>
          <Border Background="#55000000" BorderBrush="#2E2550" BorderThickness="0,0,0,1.5" CornerRadius="3,3,0,0" Padding="9,8">
            <WrapPanel x:Name="Tabs" KeyboardNavigation.TabNavigation="Continue"/>
          </Border>
          <Grid Grid.Row="1">
            <ScrollViewer x:Name="ListScroll" VerticalScrollBarVisibility="Auto" Focusable="False" Margin="6,8,6,8">
              <StackPanel x:Name="List"/>
            </ScrollViewer>
            <ScrollViewer x:Name="ToolsPanel" Visibility="Collapsed" VerticalScrollBarVisibility="Auto" Focusable="False">
              <Grid Margin="16,10,16,12">
                <Grid.ColumnDefinitions>
                  <ColumnDefinition Width="*"/>
                  <ColumnDefinition Width="*"/>
                </Grid.ColumnDefinitions>
                <StackPanel Margin="0,0,18,0">
                  <Button x:Name="BtnProfile" Style="{StaticResource P.Side}"/>
                  <TextBlock x:Name="CapProfile" Style="{StaticResource P.Cap}" Margin="10,3,0,8"/>
                  <Button x:Name="BtnSaveProfile" Style="{StaticResource P.Side}" IsEnabled="False"/>
                  <Button x:Name="BtnFix" Style="{StaticResource P.Side}" Margin="0,12,0,0"/>
                  <TextBlock x:Name="CapFix" Style="{StaticResource P.Cap}" Margin="10,3,0,8"/>
                  <Button x:Name="BtnRemoveAll" Style="{StaticResource P.Side}" Foreground="#F29AC8" Margin="0,12,0,0"/>
                  <TextBlock x:Name="CapRemoveAll" Style="{StaticResource P.Cap}" Margin="10,3,0,8"/>
                </StackPanel>
                <StackPanel Grid.Column="1" Margin="8,0,0,0">
                  <Button x:Name="BtnMusic" Style="{StaticResource P.Side}"/>
                  <Button x:Name="BtnPreviews" Style="{StaticResource P.Side}"/>
                  <Button x:Name="BtnLog" Style="{StaticResource P.Side}"/>
                  <Button x:Name="BtnCredits" Style="{StaticResource P.Side}"/>
                  <Button x:Name="BtnText" Style="{StaticResource P.Side}" Margin="0,12,0,0"/>
                  <Button x:Name="BtnNormal" Style="{StaticResource P.Side}"/>
                  <Button x:Name="BtnQuit" Style="{StaticResource P.Side}"/>
                  <TextBlock x:Name="Keys" Margin="10,12,0,0" Foreground="#8E86A8" FontSize="11.5" TextWrapping="Wrap"/>
                </StackPanel>
              </Grid>
            </ScrollViewer>
            <Border x:Name="PreviewBox" HorizontalAlignment="Right" VerticalAlignment="Bottom" Margin="0,0,14,12" Visibility="Collapsed" IsHitTestVisible="False"
                    Background="#0C0818" BorderBrush="#00D1C1" BorderThickness="1.5" Padding="3">
              <Image x:Name="PreviewImg" Width="300" Stretch="Uniform"/>
            </Border>
            <DockPanel x:Name="LogPanel" Visibility="Collapsed" Background="#F70C0818" Margin="2">
              <Button x:Name="LogClose" DockPanel.Dock="Top" HorizontalAlignment="Right" Margin="8"/>
              <TextBox x:Name="Log" Visibility="Collapsed" Background="#F70C0818" Foreground="#E6E1FA" BorderThickness="0" IsReadOnly="True"
                       FontFamily="Consolas" FontSize="13" TextWrapping="Wrap" VerticalScrollBarVisibility="Auto" Padding="12,8" Focusable="False"/>
            </DockPanel>
            <Border x:Name="BusyShade" Background="#D80C0818" Visibility="Collapsed">
              <StackPanel HorizontalAlignment="Center" VerticalAlignment="Center">
                <TextBlock x:Name="BusyText" FontSize="26" FontWeight="Bold" Foreground="#FF2BD6" HorizontalAlignment="Center"/>
                <TextBlock x:Name="BusyStep" HorizontalAlignment="Center" Margin="12,8,12,0" FontSize="12.5" Foreground="#00D1C1" MaxWidth="520" TextTrimming="CharacterEllipsis" Visibility="Collapsed"/>
                <TextBlock x:Name="BusyHint" FontSize="13" Foreground="#8E86A8" HorizontalAlignment="Center" Margin="0,10,0,0" TextWrapping="Wrap" MaxWidth="520" TextAlignment="Center"/>
                <TextBlock x:Name="BusyVer" HorizontalAlignment="Center" Margin="0,6,0,0" FontFamily="Consolas" FontSize="10.5" Foreground="#6A6288" Visibility="Collapsed"/>
                <Button x:Name="BusyMusic" Style="{StaticResource Primary}" HorizontalAlignment="Center" Margin="0,22,0,0" Visibility="Collapsed"/>
              </StackPanel>
            </Border>
          </Grid>
        </Grid>
      </Border>
      <!-- the one main action, with what's going on beside it -->
      <Grid Grid.Row="2" Margin="24,12,24,14" MinHeight="42">
        <Grid.ColumnDefinitions>
          <ColumnDefinition Width="*"/>
          <ColumnDefinition Width="Auto"/>
        </Grid.ColumnDefinitions>
        <StackPanel Margin="0,0,20,0" VerticalAlignment="Center">
          <TextBlock x:Name="Info" Foreground="#C9C2E6" FontSize="13" TextWrapping="Wrap" MaxHeight="36" TextTrimming="CharacterEllipsis"/>
          <TextBlock x:Name="Status" Margin="0,3,0,0" Foreground="#00D1C1" FontSize="13" TextTrimming="CharacterEllipsis"/>
        </StackPanel>
        <StackPanel Grid.Column="1" Orientation="Horizontal" VerticalAlignment="Center">
          <Button x:Name="BtnRefresh" VerticalAlignment="Center" MinHeight="38" Padding="16,0" Margin="0,0,10,0" Content="Refresh"/>
          <Button x:Name="BtnApply" Style="{StaticResource Primary}" MinHeight="38"/>
          <TextBlock x:Name="CapApply" Style="{StaticResource P.Cap}" Visibility="Collapsed"/>
        </StackPanel>
      </Grid>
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
            <TextBlock x:Name="ToastArt" FontFamily="Consolas" FontSize="11" LineHeight="12" LineStackingStrategy="BlockLineHeight" HorizontalAlignment="Center" Margin="0,12,0,0" Visibility="Collapsed">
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
foreach ($n in 'Stage', 'Scene', 'Logo', 'Presents', 'Sub', 'Select', 'SubBox', 'Lounge', 'Ticker', 'LoungeFx', 'Kana') { $ui[$n] = $win.FindName($n) }
$icon = Join-Path $Root 'tools\launcher\vibecheck_retro.ico'   # its own icon (tools\make_loader_icons.py)
if (-not (Test-Path -LiteralPath $icon)) { $icon = Join-Path $Root 'tools\launcher\vibecheck.ico' }
if (Test-Path -LiteralPath $icon) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$icon) } catch { } }

$VmlName = 'retro'
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
. (Join-Path $PSScriptRoot 'VML.Panel.ps1')

# ---- the attract screen ----
# the two cars: the pictures from tools\make_retro_cars.py when they're there (local only), else our pixel ones
function Read-Pic([string]$Name) {
    $f = Join-Path (Join-Path $PSScriptRoot 'retro_cars') $Name
    if (-not (Test-Path -LiteralPath $f)) { return $null }
    try { $bi = New-Object Windows.Media.Imaging.BitmapImage; $bi.BeginInit(); $bi.UriSource = New-Object Uri $f; $bi.CacheOption = 'OnLoad'; $bi.EndInit(); $bi.Freeze(); $bi } catch { $null }
}
# the song's cues (scripts\music_retro.json, tools\make_music_cues.py): the logo dances to them once the music plays
function Read-MusicCues {
    $cf = Join-Path $PSScriptRoot 'music_retro.json'
    if (-not $S.MusicCues -and (Test-Path -LiteralPath $cf)) { try { $S.MusicCues = Get-Content -LiteralPath $cf -Raw | ConvertFrom-Json } catch { } }
    $c = $S.MusicCues
    $script:CueNotes = [double[]]@(); $script:CueLetters = [int[]]@(); $script:CueKicks = [double[]]@(); $script:CueBeatP = 0.0; $script:CueBeatPh = 0.0
    if (-not $c) { return }
    if ($c.beat) { $script:CueBeatP = [double]$c.beat.period; $script:CueBeatPh = [double]$c.beat.phase }
    $script:CueNotes = [double[]]@($c.notes | ForEach-Object { $_[0] })
    $script:CueLetters = [int[]]@($c.notes | ForEach-Object { $_[1] })
    $script:CueKicks = [double[]]@($c.kicks)
}
function On-MusicStarted {
    if ($S.TunePath -notlike '*music_retro.mp3') { return }   # the cues belong to this look's own song
    Read-MusicCues
    $fx.SetMusic($S.Player, $script:CueNotes, $script:CueLetters, $script:CueKicks, $script:CueBeatP, $script:CueBeatPh)
}
# VIBUNNY, the club mascot, lounging on the box under the logo: her picture from tools\make_vibunny.py (smooth, the
# user's own art, local only); without it the header just shows the box. (CityCruise.SetRoadside can stand her on the
# bridge's sidewalk instead, from the peace_art frames.)
function Read-Frames([string]$Pose) {
    $pd = Join-Path (Join-Path $PSScriptRoot 'vibunny') $Pose
    if (-not (Test-Path -LiteralPath $pd)) { return $null }
    $frames = New-Object 'System.Collections.Generic.List[Windows.Media.Imaging.BitmapSource]'
    foreach ($f in (Get-ChildItem -LiteralPath $pd -Filter '*.png' | Sort-Object Name)) {
        try { $bi = New-Object Windows.Media.Imaging.BitmapImage; $bi.BeginInit(); $bi.UriSource = New-Object Uri $f.FullName; $bi.CacheOption = 'OnLoad'; $bi.EndInit(); $bi.Freeze(); $frames.Add($bi) } catch { }
    }
    if ($frames.Count) { , $frames.ToArray() } else { $null }
}
function Place-Lounge {
    # she lies on the bar's top edge (the scene moves her between poses)
    if ($ui.Lounge.Visibility -ne 'Visible' -or -not $ui.SubBox.ActualWidth -or -not $script:fx) { return }
    $script:fx.SetLoungeAnchor(0, 0, $ui.SubBox.ActualWidth)   # she shares the bar's corner
    # lying down, her ears stand up in the logo's V: the V opens at x 417 on the logo, her ears sit 61 px left of her
    # middle; worked out from where the bar is now, so a resized window keeps them there
    $p = $ui.SubBox.TranslatePoint((New-Object Windows.Point 0, 0), $ui.Logo)
    $f = (417 + 61 - $p.X) / $ui.SubBox.ActualWidth
    if ($f -gt 0.1 -and $f -lt 0.45) { $script:fx.SetLoungeSpot(0, $f) }
}
function Add-Vibunny($Fx) {
    $poses = New-Object 'System.Collections.Generic.List[Windows.Media.Imaging.BitmapSource[]]'
    $sinks = New-Object 'System.Collections.Generic.List[double]'
    foreach ($pose in @(@('lie_art', 8), @('sit_art', 6), @('kneel_wink_art', 5))) {
        $frames = Read-Frames $pose[0]
        if ($frames) { $poses.Add($frames); $sinks.Add($pose[1]) }
    }
    if (-not $poses.Count) { return }
    [Windows.Media.RenderOptions]::SetBitmapScalingMode($ui.Lounge, 'HighQuality')
    $ui.Lounge.Visibility = 'Visible'; $ui.LoungeFx.Children.Clear()
    $Fx.SetLounge($ui.Lounge, $ui.LoungeFx, $poses.ToArray(), $sinks.ToArray(), [double[]]@(0.25, 0.8, 0.5)[0..($poses.Count - 1)], 12)
    Place-Lounge
}
$ui.SubBox.Add_SizeChanged({ Place-Lounge })
$win.Add_SizeChanged({ Place-Lounge })
function New-Ticker($Fx) {
    $star = [string][char]0x2605
    $items = 'WELCOME TO THE ViBECHECK CAR CLUB', 'FH6 DRiFT & CRUiSE', 'SiLENT CRUiSES ON + OFF ROAD', 'ALWAYS #RWD', 'TANDEMS', 'VIBECHECKCARCLUB.NET', 'MOD LOADER (VML)'
    $tb = New-Object Windows.Controls.TextBlock
    $tb.FontFamily = New-Object Windows.Media.FontFamily 'Consolas'; $tb.FontSize = 12; $tb.FontWeight = 'Bold'
    for ($copy = 0; $copy -lt 2; $copy++) {
        foreach ($it in $items) {
            $r = New-Object Windows.Documents.Run (($it.ToCharArray() -join ' ') + '   '); $r.Foreground = Brush '#C9C2E6'; [void]$tb.Inlines.Add($r)
            $r = New-Object Windows.Documents.Run ($star + '   '); $r.Foreground = Brush '#FF4FB0'; [void]$tb.Inlines.Add($r)
        }
    }
    $tb.Measure((New-Object Windows.Size ([double]::PositiveInfinity), ([double]::PositiveInfinity)))
    [Windows.Controls.Canvas]::SetTop($tb, 2)
    $ui.Ticker.Children.Clear(); [void]$ui.Ticker.Children.Add($tb)
    $Fx.SetTicker($tb, $tb.DesiredSize.Width / 2)
}
# the scene: the close-up, always (the other versions stay in the scene code, unused)
$script:SceneName = 'close'
function New-Scene([string]$Name) {
    if ($script:fx) { $script:fx.Stop() }
    $ui.Scene.Children.Clear()
    $a = if ($Name -eq 'alt') { Read-Pic 'supra_rear_black.png' } else { Read-Pic 'supra_rear.png' }
    $b = if ($Name -eq 'alt') { Read-Pic 'rx7_front_white.png' } else { Read-Pic 'rx7_front.png' }
    if (-not $a) { $a = Read-Pic 'supra_rear.png' }; if (-not $b) { $b = Read-Pic 'rx7_front.png' }
    $script:fx = New-Object CityCruise $ui.Scene, 880, 300, 190, $a, $b, $Name
    $script:fx.BuildLogo($ui.Logo, 'ViBECHECK', 'Arial Black', 62, 600, 14)   # smaller and off to the right, so the skyline shows
    Add-Vibunny $script:fx
    New-Ticker $script:fx
    # the rails: VIBECHECK on its side in pink, "vibe check / drift" in violet katakana; a block every 12 s (divides the loop)
    $script:fx.SetKana($ui.Kana, 12)
    $dot = [string][char]0x30FB
    $kana = -join [char[]](0x30D0, 0x30A4, 0x30D6, 0x30C1, 0x30A7, 0x30C3, 0x30AF, 0x30FB, 0x30C9, 0x30EA, 0x30D5, 0x30C8, 0x30FB)
    $script:fx.AddKana($ui.Kana, 845, 36, 214, ('VIBECHECK  ' + $dot + '  CAR CLUB  ' + $dot + '  '), $true, 'Consolas', 11, '#FF4FD8', 0.55)
    $script:fx.AddKana($ui.Kana, 861, 36, 214, $kana, $false, 'Yu Gothic UI, Meiryo UI, MS Gothic', 11, '#B48CFF', 0.6)
    if ($S.Player) { On-MusicStarted }
    $ui.Select.Text = ''
}
New-Scene $script:SceneName
# SELECT YOUR MODS blinks like an insert-coin line
$selBlink = New-Object Windows.Threading.DispatcherTimer
$selBlink.Interval = [TimeSpan]::FromMilliseconds(600)
$selBlink.Add_Tick({ $ui.Select.Opacity = if ($ui.Select.Opacity -gt 0.5) { 0.15 } else { 1 } })
# the bar's words from the start (the mod data takes a while), so it's already full width when she lies on it:
# the same version and build the data brings later
$vbVer = Join-Path $Root 'VERSION'
$vbVer = if (Test-Path -LiteralPath $vbVer) { ([IO.File]::ReadAllText($vbVer)).Trim() } else { '' }
$vbBuild = ''
if (Test-Path -LiteralPath (Join-Path $Root '.git')) { try { $vbBuild = "$(& git -C $Root rev-list --count HEAD 2>$null)".Trim() } catch { } }
if ($vbVer) { $ui.Sub.Text = 'MOD LOADER (VML) v' + $vbVer + $(if ($vbBuild -match '^\d+$') { ' (BUiLD ' + $vbBuild + ')' } else { '' }) }
function On-LookData {
    $ui.Sub.Text = ((Get-LoaderName) -replace '^ViBECHECK ', '').ToUpper().Replace('(VML) V', '(VML) v').Replace('(BUILD', '(BUiLD')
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
    if ($BusyTest) { $S.Muted = $false; Set-Busy $true 'Checking your mods...'; On-Progress 0.45; foreach ($l in '@@status Checking Minimap (7 of 18)', "@@hint Heads up: each time it opens, the app checks every installed mod file against its backup of the game's originals, so it knows what is up to date and what a game update changed. More mods = a longer check.") { [void](Read-Progress $l) } }   # the loading bar part way
    if ($ConfirmTest) { Show-Confirm (T 'gui_confirm_title') ("+  " + (T 'plan_install') + "  Minimap`n~  " + (T 'plan_switch') + "  VCCC-DarkMode  ->  VCCC-DarkMode-Silver`n-  " + (T 'plan_remove') + "  VCCC-SkillHUD") '#FF2BD6' { } }
    if ($ToastTest) { Show-Toast ($ToastTest -like 'ok*') $(if ($ToastTest -like 'ok*') { 'Minimap angle set to Top down.' } else { '' }) -Freeze -Close }
    $fx.Frame($(if ($SceneAt) { [double]$SceneAt } else { 3.0 }), 0)
    if ($SongAt) { Read-MusicCues; $fx.SetMusic($null, $script:CueNotes, $script:CueLetters, $script:CueKicks, $script:CueBeatP, $script:CueBeatPh); $fx.DanceAt([double]$SongAt) }
    [void](Use-Headless 880 880)
    Save-Png $ui.Stage 880 880 $SelfTestPng
    "rendered $SelfTestPng"
    return
}
if ($GifOut) {
    # the whole 36 s loop, 20 frames a second; the scene is a pure function of time, so the last frame runs into the first
    $d = Get-ListNow
    if ($d) { Use-Data $d }
    [void](Use-Headless 880 880)
    $dir = Join-Path $env:TEMP ('vibecheck_gif_' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force $dir | Out-Null
    $fps = 20
    for ($i = 0; $i -lt [CityCruise]::Loop * $fps; $i++) {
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
$win.Add_ContentRendered({ $fx.Start(); Initialize-Music (Join-Path $PSScriptRoot 'retro_glitch.wav') 'glitch'; Load-Data })
[void]$win.ShowDialog()
Wait-MusicFade
