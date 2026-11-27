<#
.SYNOPSIS
  The vibecheck mod installer as a night drive (the NiGHTDRiVE look): out of the city at 3am, up a winding touge in
  the rain with nothing but the headlights, through a tunnel and over a suspension bridge, where the Supra takes
  off into the dark. The same square window as ViBECiTY (Install-Retro.ps1): section tabs, a checkbox per mod, a
  dropdown for its version, settings as dropdowns, VIBUNNY on the bar, music (M mutes it).
  Same jobs and back end as the normal window (Install-Gui.ps1): Mod-Menu.ps1's non-interactive modes, so every
  install still goes through Deploy-Mod.ps1 / Restore-Vanilla.ps1 with backups, records and checks.
  Engine: scripts\VML.Core.ps1, menu: scripts\VML.Panel.ps1. Your own song: scripts\music_nightdrive.mp3 (else the shared one).
  Keys: Up/Down pick, Space/Enter switch, Left/Right version, Q/E section, A apply, F fix, X remove all,
  P profile, R refresh, T text menu, N normal window, M music, V previews, L log, Esc quit.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-NightDrive.ps1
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
    [string]$SceneAt,          # with -SelfTestPng: the moment of the 72 s run to draw (seconds)
    [string]$SongAt,           # with -SelfTestPng: dance the logo to the song's cues at this song time (seconds)
    [string]$GifOut            # render the 40 s run as a looping GIF and exit (no window, no music)
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Xaml

$Root = Split-Path $PSScriptRoot -Parent
$Menu = Join-Path $PSScriptRoot 'Mod-Menu.ps1'
$Pass = ''
if ($ConfigPath) { $Pass += " -ConfigPath `"$ConfigPath`"" }
if ($ModsPath) { $Pass += " -ModsPath `"$ModsPath`"" }

# The NiGHTDRiVE scene: 40 s, then round again. The camera follows the red Supra (the picture from
# tools\make_retro_cars.py) out of the city's last blocks and street lamps, up a winding mountain road in the drizzle
# where only the headlights show the way (guardrail reflectors, chevron boards on the tight bends, a car coming the
# other way, the valley's lights spread out below as it climbs), through a tunnel of sodium lamps and strip lights,
# and out onto a suspension bridge over the bay. There the Supra backfires and takes off into the dark while the
# camera rolls to a stop, and the picture fades to black for the cut back to the city. The road is drawn in slices
# (curves and hills like an old arcade racer); everything is a function of the time in the loop.
if (-not ('NightRun' -as [type])) {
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
public class NightRun {
    public const double Loop = 72;
    const double ZC = 1.0, CS = 0.5;                       // how far ahead of the camera the car sits, how big it is
    const double SEG = 0.3, Z0 = 0.5, FAR = 30; const int NSEG = 100;   // the road in slices, out to depth 30
    const double TUN_H = 300;                              // the tunnel's height (px at depth 1)
    Canvas scene; double W, H, horizon, baseY, CAMH;
    class Tread { public Rectangle[] L; public double Sp; }
    List<Tread> treadA = new List<Tread>();
    List<TranslateTransform> letterMove = new List<TranslateTransform>(); TranslateTransform logoJump = new TranslateTransform();
    SolidColorBrush edge; TranslateTransform shine; double logoW; Color[] cycle;
    MediaPlayer player; double[] noteT = new double[0]; int[] noteL = new int[0]; double[] kickT = new double[0];
    double lastPos = -1, lastMoved = -10;
    Stopwatch sw = Stopwatch.StartNew(); double last = -1;

    // ---- the run: speed keys (time in the loop, depth units a second); the camera's distance is their integral ----
    // city 0-8.5, touge 8.5-24.6, tunnel 24.6-29.4, bridge after 30.4; the car takes off at 33.5 while the camera
    // rolls to a stop, and the picture goes to black for the cut back to the city
    static readonly double[] VT = { 0, 7, 9.5, 23, 24.5, 29.5, 31, 33.5, 37.5, 40 };
    static readonly double[] VV = { 3.0, 3.2, 3.6, 3.6, 5.4, 5.0, 4.0, 3.8, 0, 0 };
    // after the forward run (to 37.5) the camera waits for the RX-7, backs up with it the whole way to just short of the
    // city start (39-68), stands while the RX-7 takes off past it, then rolls forward again as the Supra comes back in
    // (70-72) and reaches the start, at cruising speed, exactly as the loop comes round
    const double T_STOP = 37.5, T_R0 = 39, T_R1 = 68, T_GO = 70, S_BACK = -3;
    static double Dist(double t) {
        if (t >= T_STOP) {
            double sEnd = DistKeys(T_STOP);
            if (t < T_R0) return sEnd;
            if (t < T_R1) return sEnd + (S_BACK - sEnd) * Ease((t - T_R0) / (T_R1 - T_R0));
            if (t < T_GO) return S_BACK;
            return S_BACK + 0.75 * (t - T_GO) * (t - T_GO);
        }
        return DistKeys(t);
    }
    static double DistKeys(double t) {
        double s = 0;
        for (int i = 0; i + 1 < VT.Length; i++) {
            double a = VT[i], b = VT[i + 1]; if (t <= a) break;
            double e = Math.Min(t, b), v1 = VV[i] + (VV[i + 1] - VV[i]) * (e - a) / (b - a);
            s += (VV[i] + v1) / 2 * (e - a);
        }
        return s;
    }
    static double Speed(double t) {
        if (t >= T_STOP) return 0;
        for (int i = 0; i + 1 < VT.Length; i++) if (t < VT[i + 1]) return VV[i] + (VV[i + 1] - VV[i]) * (t - VT[i]) / (VT[i + 1] - VT[i]);
        return 0;
    }
    static readonly double S_TOUGE = Dist(8.5), S_TUN_A = Dist(24.6), S_TUN_B = Dist(29.4), S_BRIDGE = Dist(30.4);
    const double T_LAUNCH = 33.5;

    // ---- the road's shape along its length: where its middle runs sideways (X), how high (E), how wide (HW) ----
    static double Sm(double a, double b, double s) { return Ease((s - a) / (b - a)); }
    static double EnvT(double s) { return Sm(S_TOUGE, S_TOUGE + 8, s) * (1 - Sm(S_TUN_A - 10, S_TUN_A - 1, s)); }
    static double X(double s) {
        double u = s - S_TOUGE;
        double x = EnvT(s) * 720 * Math.Sin(2 * Math.PI * u / 34);   // the touge: long, wide sweepers
        x += Sm(S_TUN_A - 2, S_TUN_A + 8, s) * (1 - Sm(S_TUN_B - 8, S_TUN_B, s)) * 220 * Math.Sin(2 * Math.PI * (s - S_TUN_A) / 25);   // the tunnel bends a little
        x += Sm(S_BRIDGE, S_BRIDGE + 10, s) * 260 * Math.Sin(2 * Math.PI * (s - S_BRIDGE) / 60);   // the bridge sweeps out over the water
        return x;
    }
    static double E(double s) {
        double climb = 260 * Sm(S_TOUGE, S_TUN_A, s);                                   // up the mountain
        double bumps = EnvT(s) * 26 * Math.Sin(2 * Math.PI * (s - S_TOUGE) / 19);         // gentle crests and dips
        double down = -140 * Sm(S_TUN_A + 4, S_TUN_B, s);                                 // down through the tunnel to the bridge
        return climb + bumps + down;
    }
    static double HW(double s) { return 500 - 80 * Sm(S_TOUGE - 4, S_TOUGE + 2, s) + 20 * Sm(S_TUN_A - 2, S_TUN_A, s) + 20 * Sm(S_TUN_B, S_BRIDGE, s); }   // two lanes each way
    static double DX(double s) { return (X(s + 0.05) - X(s - 0.05)) / 0.1; }
    static double DDX(double s) { return (X(s + 0.1) - 2 * X(s) + X(s - 0.1)) / 0.01; }
    static double DE(double s) { return (E(s + 0.05) - E(s - 0.05)) / 0.1; }
    static int Zone(double s) { return s < S_TOUGE ? 0 : (s < S_TUN_A ? 1 : (s < S_TUN_B ? 2 : 3)); }   // city, touge, tunnel, bridge

    // the camera: where it is, which way it points (the road's slope there), and the projection
    double s0, X0, dX0, E0, dE0, camLat;
    double PX(double d, double xs, double lat) { return W / 2 + (xs + lat - X0 - camLat - dX0 * d) / d; }
    // the car's line: the middle of the inner left lane, steady (it never drifts towards the oncoming lanes)
    static double CarLat(double s) { return -HW(s) * 0.25; }
    double PY(double d, double es, double h) { return horizon + (CAMH - (es + h - E0 - dE0 * d * 0.85)) / d; }

    // ---- what's on screen ----
    Rectangle abyss, haze, fade; Polygon farHills, nearHills; TranslateTransform farMove = new TranslateTransform(), nearMove = new TranslateTransform();
    Canvas valley, bay; TranslateTransform valleyMove = new TranslateTransform(), bayMove = new TranslateTransform(); List<Rectangle> valleyDots = new List<Rectangle>(); List<int> valleySeed = new List<int>();
    Ellipse moon, moonHalo; Rectangle[] clouds = new Rectangle[5]; double[] cloudX = new double[5], cloudY = new double[5];
    Polygon[] gnd = new Polygon[NSEG], road = new Polygon[NSEG], edL = new Polygon[NSEG], edR = new Polygon[NSEG], mid = new Polygon[NSEG];
    Polygon[] wallL = new Polygon[NSEG], wallR = new Polygon[NSEG], roof = new Polygon[NSEG], stripL = new Polygon[NSEG], stripR = new Polygon[NSEG];
    Polygon[] railL = new Polygon[NSEG], railR = new Polygon[NSEG], laneL = new Polygon[NSEG], laneR = new Polygon[NSEG], mid2 = new Polygon[NSEG];
    SolidColorBrush[] gndB = new SolidColorBrush[NSEG], roadB = new SolidColorBrush[NSEG], edB = new SolidColorBrush[NSEG], midB = new SolidColorBrush[NSEG], wallB = new SolidColorBrush[NSEG], roofB = new SolidColorBrush[NSEG], railB = new SolidColorBrush[NSEG];
    double[] ex = new double[NSEG + 1], ey = new double[NSEG + 1], ehw = new double[NSEG + 1], ed = new double[NSEG + 1], es = new double[NSEG + 1];
    // roadside things, each kind a pool reused as the road scrolls
    class Pool { public List<FrameworkElement> Items = new List<FrameworkElement>(); public int Used; }
    Pool bld = new Pool(), lampP = new Pool(), lampPool = new Pool(), lampWet = new Pool(), postP = new Pool(), chevP = new Pool(), tunLamp = new Pool(), tunGlow = new Pool(), hangP = new Pool(), legP = new Pool(), beamP = new Pool(), towerLight = new Pool();
    double[] bldS, bldLat, bldW, bldH; int[] bldPic; ImageBrush[] facades;
    double[] chevS, chevSide;
    Polyline[] cable = new Polyline[2]; Path portal; Polygon portalRock;
    double[] towerS;
    // the car and its light
    Canvas carA; ScaleTransform aScale; RotateTransform aRoll; double aW, aH;
    Ellipse aGlowL, aGlowR, aHaloL, aHaloR, wetL, wetR, beamGlow; Polygon beam; LinearGradientBrush beamBrush;
    Canvas flame; ScaleTransform flameScale; Rectangle[] smoke = new Rectangle[12];
    Ellipse[] oncoming = new Ellipse[4];
    // the yellow RX-7: back out of the far end of the bridge as the Supra takes off, past us with a flare
    Canvas carB; ScaleTransform bScale; double bW, bH, bFix = 1; Ellipse bLampL, bLampR, bPool, bFlare; Polygon bStar; ScaleTransform bStarSize = new ScaleTransform(1, 1);
    const double RX_T0 = 35.3, RX_V = 8.6;
    Rectangle[] rain = new Rectangle[70]; double[] rainX = new double[70], rainY = new double[70];

    public NightRun(Canvas scene, double w, double h, double horizon, BitmapSource supra, BitmapSource rx7) {
        this.scene = scene; W = w; H = h; this.horizon = horizon; baseY = h - 8; CAMH = baseY - horizon;
        cycle = new Color[] { C("#3FE0D0"), C("#9FB8FF"), C("#FFB45A"), C("#E8ECFF"), C("#7A6BFF") };
        // the sky: deep blue-black, a little lighter low down where the haze catches far-off light
        string[] sky = { "#010208", "#02040C", "#040712", "#060A18", "#080D1F", "#0B1126", "#0E152D", "#121A35" };
        for (int i = 0; i < sky.Length; i++) { var r = Rect(scene, 0, Math.Round(H * 0.62 * i / sky.Length), W, Math.Ceiling(H * 0.62 / sky.Length) + 1, B(sky[i])); Panel.SetZIndex(r, 0); }
        // a thin moon behind drifting cloud
        moonHalo = Glow(Color.FromArgb(55, 170, 190, 255)); moonHalo.Width = moonHalo.Height = 110; Panel.SetZIndex(moonHalo, 1);
        moon = new Ellipse(); moon.Width = moon.Height = 26; moon.Fill = B("#C9D4F2"); scene.Children.Add(moon); Panel.SetZIndex(moon, 1);
        var bite = new Ellipse(); bite.Width = bite.Height = 24; bite.Fill = B("#040712"); scene.Children.Add(bite); Panel.SetZIndex(bite, 1); moonBite = bite;
        var cr = new Random(31);
        for (int i = 0; i < clouds.Length; i++) {
            clouds[i] = new Rectangle(); clouds[i].Width = 160 + cr.NextDouble() * 220; clouds[i].Height = 6 + cr.NextDouble() * 9; clouds[i].RadiusX = clouds[i].RadiusY = 6;
            var cb = new LinearGradientBrush(); cb.StartPoint = new Point(0, 0); cb.EndPoint = new Point(0, 1);
            cb.GradientStops.Add(new GradientStop(Color.FromArgb(150, 40, 50, 86), 0)); cb.GradientStops.Add(new GradientStop(Color.FromArgb(220, 8, 11, 26), 1));
            clouds[i].Fill = cb; cloudX[i] = cr.NextDouble() * W * 1.4; cloudY[i] = 10 + cr.NextDouble() * 70;
            scene.Children.Add(clouds[i]); Panel.SetZIndex(clouds[i], 2);
        }
        // below the horizon: the dark drop off the mountain, with the city's lights spread out down in the valley
        abyss = new Rectangle(); abyss.Width = W; abyss.Height = H;
        var ab = new LinearGradientBrush(); ab.StartPoint = new Point(0, 0); ab.EndPoint = new Point(0, 1);
        ab.GradientStops.Add(new GradientStop(C("#0A0F22"), 0)); ab.GradientStops.Add(new GradientStop(C("#03050C"), 0.25)); ab.GradientStops.Add(new GradientStop(C("#010205"), 1));
        abyss.Fill = ab; scene.Children.Add(abyss); Panel.SetZIndex(abyss, 3);
        valley = new Canvas(); valley.RenderTransform = valleyMove; scene.Children.Add(valley); Panel.SetZIndex(valley, 4);
        var vr = new Random(44); string[] vcol = { "#FFB45A", "#FFD08A", "#9FD8FF", "#FF8A5B", "#E8ECFF" };
        for (int i = 0; i < 260; i++) {
            double depth = Math.Pow(vr.NextDouble(), 0.6);   // more lights far off, packed near the horizon
            var r = Rect(valley, vr.NextDouble() * W * 2, depth, depth < 0.4 ? 1 : 1.6, depth < 0.4 ? 1 : 1.4, B(vcol[vr.Next(vcol.Length)]));
            valleyDots.Add(r); valleySeed.Add(vr.Next(100000)); r.Tag = depth;
        }
        // the far hills, two ridges; they swing as the road turns (they're far enough to sit at the vanishing point)
        farHills = Ridge(new Random(5), 26, 70, "#0B1024"); farHills.RenderTransform = farMove; scene.Children.Add(farHills); Panel.SetZIndex(farHills, 5);
        nearHills = Ridge(new Random(9), 14, 46, "#060915"); nearHills.RenderTransform = nearMove; scene.Children.Add(nearHills); Panel.SetZIndex(nearHills, 6);
        // the city across the bay, at the far end of the bridge
        bay = new Canvas(); bay.RenderTransform = bayMove; scene.Children.Add(bay); Panel.SetZIndex(bay, 7);
        var br = new Random(77); string[] bcol = { "#FFC27A", "#9FD8FF", "#C9A6FF", "#FF7AD8" };
        for (double x = 0; x < W * 2; ) {
            double bw = 8 + br.NextDouble() * 22, bh = 8 + br.NextDouble() * 46;
            var b = Rect(bay, x, -bh, bw + 0.5, bh, B("#0A0D1C"));
            for (double wy = -bh + 3; wy < -2; wy += 4) for (double wx = x + 2; wx < x + bw - 1; wx += 3) if (br.NextDouble() < 0.16) Rect(bay, wx, wy, 1.2, 1.2, B(bcol[br.Next(bcol.Length)]));
            x += bw + br.NextDouble() * 5;
        }
        haze = new Rectangle(); haze.Width = W; haze.Height = 44;
        var hz = new LinearGradientBrush(); hz.StartPoint = new Point(0, 0); hz.EndPoint = new Point(0, 1);
        hz.GradientStops.Add(new GradientStop(Color.FromArgb(0, 30, 40, 80), 0)); hz.GradientStops.Add(new GradientStop(Color.FromArgb(90, 40, 52, 96), 0.5)); hz.GradientStops.Add(new GradientStop(Color.FromArgb(0, 30, 40, 80), 1));
        haze.Fill = hz; scene.Children.Add(haze); Panel.SetZIndex(haze, 8);
        // the road, one slice at a time (each slice: ground, tarmac, edge lines, middle line, tunnel walls/roof/strip lights, rails)
        for (int k = 0; k < NSEG; k++) {
            gnd[k] = Poly(gndB[k] = new SolidColorBrush()); road[k] = Poly(roadB[k] = new SolidColorBrush());
            edB[k] = new SolidColorBrush(); edL[k] = Poly(edB[k]); edR[k] = Poly(edB[k]); mid[k] = Poly(midB[k] = new SolidColorBrush());
            wallB[k] = new SolidColorBrush(); wallL[k] = Poly(wallB[k]); wallR[k] = Poly(wallB[k]); roof[k] = Poly(roofB[k] = new SolidColorBrush());
            stripL[k] = Poly(B("#FF9A3C")); stripR[k] = Poly(B("#FF9A3C"));
            railB[k] = new SolidColorBrush(); railL[k] = Poly(railB[k]); railR[k] = Poly(railB[k]);
            laneL[k] = Poly(edB[k]); laneR[k] = Poly(edB[k]); mid2[k] = Poly(midB[k]);
        }
        // the city: blocks of flats both sides, a few windows still lit at this hour
        facades = new ImageBrush[4];
        for (int i = 0; i < facades.Length; i++) { facades[i] = new ImageBrush(Facade(new Random(100 + i))); facades[i].Stretch = Stretch.Fill; facades[i].Freeze(); }
        var rb = new Random(12); var ls = new List<double>(); var ll = new List<double>(); var lw = new List<double>(); var lh = new List<double>(); var lp = new List<int>();
        for (int side = -1; side <= 1; side += 2)
            for (double s = -9 + (side > 0 ? 1.1 : 0); s < S_TOUGE - 2; s += 2.2 + rb.NextDouble() * 1.4) {
                double bw = 200 + rb.NextDouble() * 160; ls.Add(s); ll.Add(side * (580 + bw / 2 + rb.NextDouble() * 50)); lw.Add(bw); lh.Add(260 + rb.NextDouble() * 420); lp.Add(rb.Next(4));
            }
        bldS = ls.ToArray(); bldLat = ll.ToArray(); bldW = lw.ToArray(); bldH = lh.ToArray(); bldPic = lp.ToArray();
        // chevron boards on the outside of the touge's tight bends
        var cs = new List<double>(); var cd = new List<double>();
        double prev = 0;
        for (double s = S_TOUGE + 6; s < S_TUN_A - 6; s += 0.25) {
            double k0 = DDX(s - 0.25), k1 = DDX(s), k2 = DDX(s + 0.25);
            if (Math.Abs(k1) > 15 && Math.Abs(k1) >= Math.Abs(k0) && Math.Abs(k1) >= Math.Abs(k2) && s - prev > 6) { cs.Add(s); cd.Add(Math.Sign(k1)); prev = s; }
        }
        chevS = cs.ToArray(); chevSide = cd.ToArray();
        towerS = new[] { S_BRIDGE + 7, S_BRIDGE + 31 };
        for (int i = 0; i < 2; i++) { cable[i] = new Polyline(); cable[i].Stroke = B("#7C8BB8"); cable[i].StrokeThickness = 1.4; scene.Children.Add(cable[i]); }
        // the mountain the tunnel goes into: a black ridge against the sky, lit orange round the mouth by its two lamps
        portalRock = new Polygon(); scene.Children.Add(portalRock);
        var rf = new RadialGradientBrush(); rf.GradientOrigin = new Point(0.5, 0.95); rf.Center = new Point(0.5, 0.95); rf.RadiusX = 0.35; rf.RadiusY = 0.6;
        rf.GradientStops.Add(new GradientStop(C("#2A1C12"), 0)); rf.GradientStops.Add(new GradientStop(C("#0A0B12"), 0.55)); rf.GradientStops.Add(new GradientStop(C("#03040A"), 1));
        portalRock.Fill = rf;
        portalLamp[0] = Glow(Color.FromArgb(230, 255, 180, 90)); portalLamp[1] = Glow(Color.FromArgb(230, 255, 180, 90));
        var jr = new Random(61); for (int i = 0; i < ridgeJag.Length; i++) ridgeJag[i] = jr.NextDouble();
        portal = new Path(); portal.Stroke = B("#FF9A3C"); portal.StrokeThickness = 2; scene.Children.Add(portal);
        portal.Effect = new DropShadowEffect { Color = C("#FF8A2A"), BlurRadius = 10, ShadowDepth = 0, Opacity = 0.9 };
        // the car (the picture when we have it, else nothing: no stand-in drawn), its lights and their reflections in the wet road
        beamBrush = new LinearGradientBrush(); beamBrush.MappingMode = BrushMappingMode.Absolute;
        beamBrush.GradientStops.Add(new GradientStop(Color.FromArgb(80, 230, 236, 255), 0)); beamBrush.GradientStops.Add(new GradientStop(Color.FromArgb(0, 200, 210, 255), 1));
        beam = new Polygon(); beam.Fill = beamBrush; scene.Children.Add(beam);
        beamGlow = Glow(Color.FromArgb(60, 220, 228, 255));
        wetL = Glow(Color.FromArgb(150, 255, 30, 40)); wetR = Glow(Color.FromArgb(150, 255, 30, 40));
        if (supra != null) {
            carA = Pic(supra, out aW, out aH);
            WavyDecal(carA, aW, aH);
            treadA.Add(AddTread(carA, supra, 0.0, 0.77, 0.09, 0.995)); treadA.Add(AddTread(carA, supra, 0.91, 0.77, 1.0, 0.995));
            aScale = new ScaleTransform(1, 1); aRoll = new RotateTransform(0, aW / 2, aH);
            var tg = new TransformGroup(); tg.Children.Add(aRoll); tg.Children.Add(aScale); carA.RenderTransform = tg; scene.Children.Add(carA);
        }
        if (rx7 != null) {
            bPool = Glow(Color.FromArgb(150, 255, 240, 190));
            carB = Pic(rx7, out bW, out bH); bScale = new ScaleTransform(1, 1); carB.RenderTransform = bScale; scene.Children.Add(carB);
            if (carA != null) bFix = (aW / bW) * 0.97;   // the same real size as the Supra
            bLampL = Glow(Color.FromArgb(235, 255, 250, 225)); bLampR = Glow(Color.FromArgb(235, 255, 250, 225));
            bFlare = Glow(Color.FromArgb(230, 255, 252, 236)); bStar = Star(0, 0, 80, 3.5, 4, B("#FFFFFF")); bStar.RenderTransform = bStarSize; scene.Children.Add(bStar);
        }
        aHaloL = Glow(Color.FromArgb(140, 255, 30, 40)); aHaloR = Glow(Color.FromArgb(140, 255, 30, 40));
        aGlowL = Glow(Color.FromArgb(235, 255, 46, 52)); aGlowR = Glow(Color.FromArgb(235, 255, 46, 52));
        flame = new Canvas();
        flame.Children.Add(Star(50, 50, 50, 22, 10, B("#FF6A1A"))); flame.Children.Add(Star(50, 50, 32, 15, 8, B("#FFD23A"))); flame.Children.Add(Star(50, 50, 13, 7, 6, B("#DDF4FF")));
        flameScale = new ScaleTransform(1, 1, 50, 50); flame.RenderTransform = flameScale; scene.Children.Add(flame);
        for (int i = 0; i < smoke.Length; i++) { smoke[i] = new Rectangle(); smoke[i].Fill = B("#8C93AE"); smoke[i].RadiusX = smoke[i].RadiusY = 4; scene.Children.Add(smoke[i]); }
        // one car coming the other way on the mountain, then one on the bridge: just their lights, it's dark
        for (int i = 0; i < oncoming.Length; i++) oncoming[i] = Glow(Color.FromArgb(230, 250, 248, 235));
        // a fine drizzle, which is why the road shines
        var rr = new Random(3);
        for (int i = 0; i < rain.Length; i++) { rain[i] = Rect(scene, 0, 0, 1, 7 + rr.NextDouble() * 6, B("#8F9CC8")); rainX[i] = rr.NextDouble() * W; rainY[i] = rr.NextDouble() * H; Panel.SetZIndex(rain[i], 4000); rain[i].Opacity = 0.1 + rr.NextDouble() * 0.16; }
        fade = Rect(scene, 0, 0, W, H, B("#000000")); Panel.SetZIndex(fade, 5000);
    }
    Ellipse moonBite; Ellipse[] portalLamp = new Ellipse[2]; double[] ridgeJag = new double[13]; SolidColorBrush reflAmber = B("#FFB040"), reflWhite = B("#F4F4FF");
    Polygon Poly(Brush b) { var p = new Polygon(); p.Fill = b; p.Points = new PointCollection(new[] { new Point(), new Point(), new Point(), new Point() }); p.Visibility = Visibility.Hidden; scene.Children.Add(p); return p; }
    static void Quad(Polygon p, double x0, double y0, double x1, double y1, double x2, double y2, double x3, double y3, int z) {
        var pc = p.Points; pc[0] = new Point(x0, y0); pc[1] = new Point(x1, y1); pc[2] = new Point(x2, y2); pc[3] = new Point(x3, y3);
        Panel.SetZIndex(p, z); if (p.Visibility != Visibility.Visible) p.Visibility = Visibility.Visible;
    }
    static void Hide(UIElement e) { if (e.Visibility != Visibility.Hidden) e.Visibility = Visibility.Hidden; }
    Polygon Ridge(Random rnd, double minH, double maxH, string col) {
        var p = new Polygon(); p.Fill = B(col); var pc = new PointCollection(); double h = (minH + maxH) / 2;
        pc.Add(new Point(0, 0));
        for (double x = 0; x <= W * 3; x += 18) { h += (rnd.NextDouble() - 0.5) * 22; h = Math.Max(minH, Math.Min(maxH, h)); pc.Add(new Point(x, -h)); }
        pc.Add(new Point(W * 3, 0)); p.Points = pc; return p;
    }
    // a block of flats at night: dark face, rows of windows, most out, a few warm or TV-blue
    static BitmapSource Facade(Random rnd) {
        var dv = new DrawingVisual();
        using (var g = dv.RenderOpen()) {
            g.DrawRectangle(new SolidColorBrush(C("#0A0B14")), null, new Rect(0, 0, 64, 128));
            g.DrawRectangle(new SolidColorBrush(C("#11131F")), null, new Rect(0, 0, 64, 3));
            string[] on = { "#FFC27A", "#FFB45A", "#9FD8FF", "#E8D8B0" };
            for (int y = 8; y < 124; y += 9) for (int x = 4; x < 60; x += 8) {
                double p = rnd.NextDouble(); var col = p < 0.13 ? C(on[rnd.Next(on.Length)]) : (p < 0.3 ? C("#1A1C2C") : C("#10121C"));
                g.DrawRectangle(new SolidColorBrush(col), null, new Rect(x, y, 5, 5));
            }
        }
        var bmp = new RenderTargetBitmap(64, 128, 96, 96, PixelFormats.Pbgra32); bmp.Render(dv); bmp.Freeze(); return bmp;
    }
    // a pool element: the next free one, made the first time it's needed
    T Take<T>(Pool p, Func<T> make) where T : FrameworkElement {
        if (p.Used >= p.Items.Count) { var e = make(); scene.Children.Add(e); p.Items.Add(e); }
        var it = (T)p.Items[p.Used++]; if (it.Visibility != Visibility.Visible) it.Visibility = Visibility.Visible; return it;
    }
    static void EndPool(Pool p) { for (int i = p.Used; i < p.Items.Count; i++) Hide(p.Items[i]); p.Used = 0; }
    Canvas MakeLamp(bool cool) {
        var c = new Canvas();
        var pole = new Rectangle(); pole.Width = 6; pole.Height = 170; pole.Fill = B("#06070E"); Canvas.SetLeft(pole, -3); Canvas.SetTop(pole, -170); c.Children.Add(pole);
        var arm = new Rectangle(); arm.Width = 34; arm.Height = 5; arm.Fill = B("#06070E"); Canvas.SetTop(arm, -170); c.Children.Add(arm);
        Color a = cool ? Color.FromRgb(200, 228, 255) : Color.FromRgb(255, 170, 80);
        var halo = new Ellipse(); halo.Width = 150; halo.Height = 100; var hb = new RadialGradientBrush();
        hb.GradientStops.Add(new GradientStop(Color.FromArgb(80, a.R, a.G, a.B), 0)); hb.GradientStops.Add(new GradientStop(Color.FromArgb(0, a.R, a.G, a.B), 1)); halo.Fill = hb;
        Canvas.SetTop(halo, -216); c.Children.Add(halo);
        var head = new Ellipse(); head.Width = 56; head.Height = 34; var gb = new RadialGradientBrush();
        gb.GradientStops.Add(new GradientStop(Color.FromArgb(250, 255, 240, 210), 0)); gb.GradientStops.Add(new GradientStop(Color.FromArgb(150, a.R, a.G, a.B), 0.35)); gb.GradientStops.Add(new GradientStop(Color.FromArgb(0, a.R, a.G, a.B), 1)); head.Fill = gb;
        Canvas.SetTop(head, -184); c.Children.Add(head);
        c.RenderTransform = new ScaleTransform(1, 1); c.Tag = new FrameworkElement[] { arm, halo, head };
        return c;
    }
    Ellipse MakeGlowE(Color col) { var e = new Ellipse(); var g = new RadialGradientBrush(); g.GradientStops.Add(new GradientStop(col, 0)); g.GradientStops.Add(new GradientStop(Color.FromArgb(0, col.R, col.G, col.B), 1)); e.Fill = g; return e; }
    Ellipse MakeWet(Color col) {   // a light's reflection in the wet road: a tall soft streak under it, coming towards us
        var e = new Ellipse(); var g = new LinearGradientBrush(); g.StartPoint = new Point(0, 0); g.EndPoint = new Point(0, 1);
        g.GradientStops.Add(new GradientStop(Color.FromArgb(0, col.R, col.G, col.B), 0)); g.GradientStops.Add(new GradientStop(Color.FromArgb(120, col.R, col.G, col.B), 0.3)); g.GradientStops.Add(new GradientStop(Color.FromArgb(0, col.R, col.G, col.B), 1));
        e.Fill = g; return e;
    }
    Canvas MakeChevron() {
        var c = new Canvas(); var board = new Rectangle(); board.Width = 70; board.Height = 40; board.Fill = B("#0B0B10"); board.Stroke = B("#E9EBEE"); board.StrokeThickness = 2; c.Children.Add(board);
        for (int i = 0; i < 3; i++) { var a = new Polygon(); a.Fill = B("#F4F1E6"); a.Points = new PointCollection { new Point(10 + i * 18, 8), new Point(24 + i * 18, 20), new Point(10 + i * 18, 32), new Point(16 + i * 18, 32), new Point(30 + i * 18, 20), new Point(16 + i * 18, 8) }; c.Children.Add(a); }
        var post = new Rectangle(); post.Width = 5; post.Height = 40; post.Fill = B("#20222C"); Canvas.SetLeft(post, 32.5); Canvas.SetTop(post, 40); c.Children.Add(post);
        c.RenderTransform = new TransformGroup(); return c;
    }

    public void Start() { CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) { double t = sw.Elapsed.TotalSeconds; double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t; Frame(t, dt); }
    static double Pop(double c, double t0, double len) { double d = c - t0; return (d < 0 || d > len) ? 0 : Math.Sin(Math.PI * d / len); }
    static double Bounce(double d) { if (d < 0 || d > 0.45) return 0; return d < 0.05 ? d / 0.05 : Math.Exp(-(d - 0.05) / 0.09); }
    // how far the car is ahead of the camera: steady, then it launches away while the camera stops
    static double CarAhead(double c) {
        if (c < T_LAUNCH) return ZC;
        if (c < T_GO) return ZC + 1.6 * Math.Pow(c - T_LAUNCH, 2.3);
        double f = (c - T_GO) / (Loop - T_GO); return ZC - 0.62 * Math.Pow(1 - f, 3);   // rolling back in from behind the camera
    }
    // the RX-7's distance ahead of the camera: out of the far end of the bridge, up to us, along with us all the way back,
    // then off past us into the city
    static double RxAhead(double c) {
        if (c < RX_T0) return -1;
        if (c < 38.8) return Hermite((c - RX_T0) / (38.8 - RX_T0), 28, 1.15, -RX_V * (38.8 - RX_T0), 0);
        if (c < 67.8) return 1.15 + 0.04 * Math.Sin((c - 38.8) * 2 * Math.PI / 7.25);
        double f = (c - 67.8) / 1.4; return 1.15 - 0.9 * f * f;
    }
    // which car the camera rides with: the Supra (left lane) forward, the RX-7 (right lane) on the way back
    double CamLatAt(double c, double sCam) {
        double sup = CarLat(sCam + ZC) * 0.8, rx = HW(sCam + 1.15) * 0.25 * 0.8;
        double w = Ease((c - 37.6) / 1.6) * (1 - Ease((c - 68.2) / 1.6));
        return sup + (rx - sup) * w;
    }
    // the headlights' reach on the road: bright just ahead of the car, gone by ~7 slices of depth out
    static double Head(double d, double dc) { return d < dc ? 0.35 : Math.Exp(-(d - dc) / 4.5); }

    public void Frame(double t, double dt) {
        double c = Wrap(t, Loop);
        s0 = Dist(c); X0 = X(s0); E0 = E(s0);
        // a chase cam aimed straight at the car (the line from here to it), so the car holds its spot on screen and the road
        // and the world swing round it; it sits a touch left of the middle, in its lane
        dX0 = (X(s0 + ZC) - X0) / ZC; dE0 = (E(s0 + ZC) - E0) / ZC / 0.85;
        camLat = CamLatAt(c, s0);
        int zone0 = Zone(s0 + 0.2);
        double hOff = 0.85 * dE0, vpx = -dX0;   // where the vanishing point sits: the camera pitches with the hills and turns with the road
        double hz = horizon + hOff;
        lastC = c; LoungeAt(c); KanaAt(c);
        if (ticker != null && tickerW > 0) Canvas.SetLeft(ticker, -Wrap(c * Math.Max(1, Math.Round(30 * Loop / tickerW)) * tickerW / Loop, tickerW));
        // ---- the sky and the far things ----
        int beat = (int)Math.Floor(c / 1.5);   // 48 beats a loop
        double mx = 92 + vpx * 0.25;
        Canvas.SetLeft(moon, mx); Canvas.SetTop(moon, 34 + hOff * 0.3); Canvas.SetLeft(moonBite, mx + 7); Canvas.SetTop(moonBite, 30 + hOff * 0.3);
        Canvas.SetLeft(moonHalo, mx - 42); Canvas.SetTop(moonHalo, -8 + hOff * 0.3);
        for (int i = 0; i < clouds.Length; i++) { Canvas.SetLeft(clouds[i], Wrap(cloudX[i] + c * W * 1.4 / Loop + vpx * 0.25, W * 1.4) - 300); Canvas.SetTop(clouds[i], cloudY[i] + hOff * 0.3); }
        Canvas.SetTop(abyss, hz); haze.Visibility = Visibility.Visible; Canvas.SetTop(haze, hz - 22);
        farMove.X = Wrap(vpx * 0.9, W) - W; farMove.Y = hz; nearMove.X = Wrap(vpx, W) - W; nearMove.Y = hz + 1;
        // valley lights show once we're up the mountain (the higher, the further below the horizon they spread)
        double up = Clamp((E0 - 40) / 160) * (zone0 == 1 ? 1 : 0);
        valley.Opacity = up; valleyMove.X = Wrap(vpx, W) - W; valleyMove.Y = hz + 3;
        if (up > 0) for (int i = 0; i < valleyDots.Count; i++) {
            var r = valleyDots[i]; Canvas.SetTop(r, Math.Round(2 + (double)r.Tag * (6 + E0 * 0.09)));
            r.Opacity = (Hash(valleySeed[i], beat) % 7 == 0) ? 0.35 : 1;
        }
        double bayOn = Clamp((s0 - (S_TUN_B - 4)) / 6) * (zone0 == 2 ? 0.4 : 1);
        bay.Opacity = bayOn; bayMove.X = Wrap(vpx + 140, W) - W; bayMove.Y = hz + 1;
        // ---- the road: edges first (depth, screen spot, width), then each slice from far to near ----
        double startS = s0 + Z0;
        long baseIdx = (long)Math.Floor(startS / SEG);
        for (int k = 0; k <= NSEG; k++) {
            double s = k == 0 ? startS : (baseIdx + k) * SEG, d = s - s0;
            double xs = X(s), e = E(s), hw = HW(s);
            ed[k] = d; es[k] = s; ex[k] = PX(d, xs, 0); ey[k] = PY(d, e, 0); ehw[k] = hw / d;
        }
        double dCar = CarAhead(c), sCar = s0 + dCar, dB = RxAhead(c);
        for (int k = 0; k < NSEG; k++) {
            int ka = k, kb = k + 1;
            double dm = (ed[ka] + ed[kb]) / 2, sm = (es[ka] + es[kb]) / 2;
            int zn = Zone(sm), zi = 3000 - (int)(dm * 90);
            bool odd = ((baseIdx + k) & 1) == 0;
            double fog = Clamp((dm - 5) / (FAR - 6)), head = Head(dm, dCar) * (c < T_LAUNCH + 1.5 ? 1 : Clamp(1 - (c - T_LAUNCH - 1.5) / 2));
            if (dB > 0) head = Math.Max(head, dm < dB ? 0.25 + 0.55 * dm / dB : 0.12 * Math.Exp(-(dm - dB)));   // the RX-7 lights the road between it and us
            if (c >= T_GO) head = Math.Max(head, Head(dm, dCar));
            double lamp = 0;
            if (zn == 0 && sm < S_TOUGE - 1) lamp = Math.Max(0, 1 - Math.Abs(Wrap(sm + 1.5, 3.0) - 1.5) / 1.2) * 0.55;   // pools under the lamps (every 3)
            if (zn == 3 && sm > S_BRIDGE + 0.5) lamp = Math.Max(0, 1 - Math.Abs(Wrap(sm, 3.0) - 1.5) / 1.2) * 0.45;
            double xa = ex[ka], ya = ey[ka], wa = ehw[ka], xb = ex[kb], yb = ey[kb], wb = ehw[kb];
            // ground: full width in the city and over the water, a shoulder strip on the mountain (the drop shows past it)
            Color gc;
            if (zn == 0) gc = Lerp(Lerp(odd ? C("#0C0D16") : C("#0B0C14"), C("#2A1E14"), lamp * 0.7), C("#080B18"), fog);
            else if (zn == 1) gc = Lerp(Lerp(odd ? C("#0A0C10") : C("#08090D"), C("#2A2E3A"), head * 0.45), C("#05070F"), fog);
            else if (zn == 3) { double wv = 0.5 + 0.5 * Math.Sin(sm * 4.1 + c * 2 * Math.PI / 2.5); gc = Lerp(Lerp(C("#03060F"), C("#07102A"), wv), C("#080B18"), fog * 0.8); }
            else gc = C("#120D08");
            gndB[k].Color = gc;
            if (zn == 2) Hide(gnd[k]);
            else if (zn == 1) { double ga = wa * 2.1, gb2 = wb * 2.1; Quad(gnd[k], xa - ga, ya, xa + ga, ya, xb + gb2, yb, xb - gb2, yb, zi); }
            else Quad(gnd[k], -10, ya, W + 10, ya, W + 10, yb, -10, yb, zi);
            // tarmac: wet and dark, lit by the lamps or the headlights
            Color rc = Lerp(odd ? C("#15172A") : C("#121426"), C("#3A2C1E"), lamp);
            if (zn == 2) rc = Lerp(odd ? C("#2A2016") : C("#251C13"), C("#4A3520"), 0.4);
            rc = Lerp(rc, C("#4C5268"), head * 0.65);
            roadB[k].Color = Lerp(rc, zn == 2 ? C("#1A130C") : C("#090C1A"), fog);
            Quad(road[k], xa - wa, ya, xa + wa, ya, xb + wb, yb, xb - wb, yb, zi + 1);
            // edge lines: white, they catch the light
            double vis = Clamp(Math.Max(Math.Max(head * 1.4, lamp * 1.2), zn == 2 ? 0.8 : 0.18)) * (1 - fog);
            edB[k].Color = Color.FromArgb((byte)(255 * vis), 210, 214, 230);
            if (vis > 0.02) {
                double la = wa * 0.06, lb = wb * 0.06, ia = wa * 0.92, ib = wb * 0.92;
                Quad(edL[k], xa - ia - la, ya, xa - ia, ya, xb - ib, yb, xb - ib - lb, yb, zi + 2);
                Quad(edR[k], xa + ia, ya, xa + ia + la, ya, xb + ib + lb, yb, xb + ib, yb, zi + 2);
            } else { Hide(edL[k]); Hide(edR[k]); }
            // the middle: a double amber line; dashed white lines between the two lanes each way
            if (vis > 0.02) {
                midB[k].Color = Color.FromArgb((byte)(255 * vis), 255, 176, 64);
                double ma = Math.Max(0.5, wa * 0.012), mb = Math.Max(0.5, wb * 0.012), ga = wa * 0.022, gb = wb * 0.022;
                Quad(mid[k], xa - ga - ma, ya, xa - ga + ma, ya, xb - gb + mb, yb, xb - gb - mb, yb, zi + 3);
                Quad(mid2[k], xa + ga - ma, ya, xa + ga + ma, ya, xb + gb + mb, yb, xb + gb - mb, yb, zi + 3);
                if (odd) {
                    double la2 = Math.Max(0.5, wa * 0.014), lb2 = Math.Max(0.5, wb * 0.014);
                    Quad(laneL[k], xa - wa * 0.5 - la2, ya, xa - wa * 0.5 + la2, ya, xb - wb * 0.5 + lb2, yb, xb - wb * 0.5 - lb2, yb, zi + 3);
                    Quad(laneR[k], xa + wa * 0.5 - la2, ya, xa + wa * 0.5 + la2, ya, xb + wb * 0.5 + lb2, yb, xb + wb * 0.5 - lb2, yb, zi + 3);
                } else { Hide(laneL[k]); Hide(laneR[k]); }
            } else { Hide(mid[k]); Hide(mid2[k]); Hide(laneL[k]); Hide(laneR[k]); }
            // the tunnel: walls, roof and the orange strip lights along both walls
            if (zn == 2) {
                double ta = ya - TUN_H / ed[ka], tb = yb - TUN_H / ed[kb], wxa = wa * 1.18, wxb = wb * 1.18;
                bool band = Math.Floor(sm / 0.6) % 2 == 0;
                Color wcol = Lerp(band ? C("#2C2216") : C("#261D13"), C("#0E0A06"), fog);
                wallB[k].Color = wcol; roofB[k].Color = Lerp(band ? C("#1E170F") : C("#1A140D"), C("#0A0704"), fog);
                Quad(wallL[k], xa - wxa, ya, xa - wxa, ta, xb - wxb, tb, xb - wxb, yb, zi + 4);
                Quad(wallR[k], xa + wxa, ya, xa + wxa, ta, xb + wxb, tb, xb + wxb, yb, zi + 4);
                Quad(roof[k], xa - wxa, ta, xa + wxa, ta, xb + wxb, tb, xb - wxb, tb, zi + 4);
                double sa = ya - 150 / ed[ka], sb = yb - 150 / ed[kb], ha = 7 / ed[ka], hb = 7 / ed[kb];
                Quad(stripL[k], xa - wxa, sa, xa - wxa, sa - ha, xb - wxb, sb - hb, xb - wxb, sb, zi + 5);
                Quad(stripR[k], xa + wxa, sa, xa + wxa, sa - ha, xb + wxb, sb - hb, xb + wxb, sb, zi + 5);
                stripL[k].Opacity = stripR[k].Opacity = 1 - fog * 0.7;
            } else { Hide(wallL[k]); Hide(wallR[k]); Hide(roof[k]); Hide(stripL[k]); Hide(stripR[k]); }
            // rails: the touge's guardrail (only in the headlights), the bridge's teal-lit top rail
            if ((zn == 1 || zn == 3) && dm < 20) {
                double ra = wa * 1.1, rbb = wb * 1.1, top = zn == 1 ? 34 : 60, th = zn == 1 ? 9 : 5;
                double t0a = ya - top / ed[ka], t0b = yb - top / ed[kb], t1a = ya - (top - th) / ed[ka], t1b = yb - (top - th) / ed[kb];
                double rv = zn == 1 ? Clamp(head * 1.3 + 0.05) : 0.9;
                railB[k].Color = zn == 1 ? Color.FromArgb((byte)(255 * rv * (1 - fog)), 150, 156, 172) : Color.FromArgb((byte)(255 * rv * (1 - fog)), 63, 224, 208);
                Quad(railL[k], xa - ra, t0a, xa - ra, t1a, xb - rbb, t1b, xb - rbb, t0b, zi + 6);
                Quad(railR[k], xa + ra, t0a, xa + ra, t1a, xb + rbb, t1b, xb + rbb, t0b, zi + 6);
            } else { Hide(railL[k]); Hide(railR[k]); }
        }
        // ---- things along the road (each a function of where it stands) ----
        double sFar = s0 + FAR;
        // the city's blocks
        for (int i = 0; i < bldS.Length; i++) {
            double d = bldS[i] - s0; if (d < Z0 + 0.05 || d > FAR) continue;
            var r = Take(bld, () => new Rectangle());
            double sc = 1 / d, bw = bldW[i] * sc, bh = bldH[i] * sc, x = PX(d, X(bldS[i]), bldLat[i]), y = PY(d, E(bldS[i]), 0);
            r.Width = bw; r.Height = bh; ((Rectangle)r).Fill = facades[bldPic[i]]; Canvas.SetLeft(r, x - bw / 2); Canvas.SetTop(r, y - bh);
            r.Opacity = 1 - Clamp((d - 8) / (FAR - 8)) * 0.85; Panel.SetZIndex(r, 3000 - (int)(d * 90) + 7);
        }
        EndPool(bld);
        // street lamps in the city (sodium) and on the bridge (cool white), with a pool and a wet streak under each
        for (double s = Math.Ceiling((s0 + Z0) / 1.5) * 1.5; s < sFar; s += 1.5) {
            int zn = Zone(s); bool city = zn == 0 && s < S_TOUGE - 1, brg = zn == 3 && s > S_BRIDGE + 0.5;
            if (!city && !brg) continue;
            int n = (int)Math.Round(s / 1.5); if (city && n % 2 != 0) continue; if (brg && n % 2 == 0) continue;   // every 3 units, staggered sides
            double side = ((n / 2) % 2 == 0) ? -1 : 1, d = s - s0, sc = 1 / d, xs = X(s), e = E(s), lat = side * (HW(s) + (brg ? 40 : 30));
            var lp = Take(lampP, () => MakeLamp(brg)); var parts = (FrameworkElement[])lp.Tag;
            if (side < 0) { Canvas.SetLeft(parts[0], 0); Canvas.SetLeft(parts[1], -40); Canvas.SetLeft(parts[2], 6); } else { Canvas.SetLeft(parts[0], -34); Canvas.SetLeft(parts[1], -110); Canvas.SetLeft(parts[2], -62); }
            var st = (ScaleTransform)lp.RenderTransform; st.ScaleX = st.ScaleY = sc;
            double x = PX(d, xs, lat), y = PY(d, e, 0); Canvas.SetLeft(lp, x); Canvas.SetTop(lp, y);
            double op = 1 - Clamp((d - 12) / (FAR - 12)); lp.Opacity = op; Panel.SetZIndex(lp, 3000 - (int)(d * 90) + 8);
            Color lc = brg ? Color.FromRgb(190, 220, 255) : Color.FromRgb(255, 170, 80);
            var pool = Take(lampPool, () => MakeGlowE(Color.FromArgb(110, 255, 190, 120)));
            double pw = 300 * sc, ph = 70 * sc, px = PX(d, xs, lat - side * 60);
            pool.Width = pw; pool.Height = ph; Canvas.SetLeft(pool, px - pw / 2); Canvas.SetTop(pool, y - ph * 0.55); pool.Opacity = op * (brg ? 0.4 : 0.6); Panel.SetZIndex(pool, 3000 - (int)(d * 90) + 4);
            var wet = Take(lampWet, () => MakeWet(lc));
            double ww = 26 * sc, wh = 150 * sc, wx = PX(d, xs, lat - side * 34);
            wet.Width = ww; wet.Height = wh; Canvas.SetLeft(wet, wx - ww / 2); Canvas.SetTop(wet, y - wh * 0.15); wet.Opacity = op * 0.8; Panel.SetZIndex(wet, 3000 - (int)(d * 90) + 4);
        }
        EndPool(lampP); EndPool(lampPool); EndPool(lampWet);
        // the guardrail posts on the mountain, each with a reflector that lights up in the headlights
        for (double s = Math.Ceiling((s0 + Z0) / 0.6) * 0.6; s < Math.Min(sFar, s0 + 20); s += 0.6) {
            if (Zone(s) != 1) continue;
            double d = s - s0, sc = 1 / d, xs = X(s), e = E(s), hw = HW(s) * 1.1, hd = Head(d, dCar);
            for (int side = -1; side <= 1; side += 2) {
                var p = Take(postP, () => { var r = new Rectangle(); r.Fill = B("#2A2D38"); return r; });
                double pw = Math.Max(1, 6 * sc), ph = 34 * sc, x = PX(d, xs, side * hw), y = PY(d, e, 0);
                p.Width = pw; p.Height = ph; Canvas.SetLeft(p, x - pw / 2); Canvas.SetTop(p, y - ph); p.Opacity = Clamp(hd * 1.5 + 0.08) * (1 - Clamp((d - 10) / 10)); Panel.SetZIndex(p, 3000 - (int)(d * 90) + 6);
                var rf = Take(postP, () => { var r = new Rectangle(); return r; });
                ((Rectangle)rf).Fill = side < 0 ? reflAmber : reflWhite;
                double rs = Math.Max(1, 5 * sc); rf.Width = rs; rf.Height = rs; Canvas.SetLeft(rf, x - rs / 2); Canvas.SetTop(rf, y - ph * 0.8); rf.Opacity = Clamp(hd * 2.2) * (1 - Clamp((d - 14) / 6)); Panel.SetZIndex(rf, 3000 - (int)(d * 90) + 7);
            }
        }
        EndPool(postP);
        // chevron boards on the outside of the tight bends
        for (int i = 0; i < chevS.Length; i++) {
            double d = chevS[i] - s0; if (d < Z0 + 0.1 || d > 22) continue;
            var cv = Take(chevP, () => MakeChevron());
            double sc = 1 / d, side = -chevSide[i], x = PX(d, X(chevS[i]), side * (HW(chevS[i]) * 1.1 + 40)), y = PY(d, E(chevS[i]), 0);
            var tg = (TransformGroup)cv.RenderTransform; tg.Children.Clear(); tg.Children.Add(new ScaleTransform(chevSide[i] < 0 ? -sc : sc, sc, 35, 80));
            Canvas.SetLeft(cv, x - 35); Canvas.SetTop(cv, y - 80); cv.Opacity = Clamp(Head(d, dCar) * 2 + 0.06) * (1 - Clamp((d - 16) / 6)); Panel.SetZIndex(cv, 3000 - (int)(d * 90) + 7);
        }
        EndPool(chevP);
        // tunnel: lamps down the middle of the roof
        for (double s = Math.Ceiling((s0 + Z0) / 0.7) * 0.7; s < sFar; s += 0.7) {
            if (Zone(s) != 2 || s < S_TUN_A + 0.3) continue;
            double d = s - s0, sc = 1 / d, x = PX(d, X(s), 0), y = PY(d, E(s), 0) - TUN_H * sc + 4 * sc;
            var lp = Take(tunLamp, () => { var r = new Rectangle(); r.Fill = B("#FFD9A0"); return r; });
            double lw = 46 * sc, lh = 7 * sc; lp.Width = lw; lp.Height = lh; Canvas.SetLeft(lp, x - lw / 2); Canvas.SetTop(lp, y); double op = 1 - Clamp((d - 14) / 14); lp.Opacity = op;
            Panel.SetZIndex(lp, 3000 - (int)(d * 90) + 8);
            var g = Take(tunGlow, () => MakeGlowE(Color.FromArgb(150, 255, 170, 80)));
            double gw = 190 * sc, gh = 80 * sc; g.Width = gw; g.Height = gh; Canvas.SetLeft(g, x - gw / 2); Canvas.SetTop(g, y + lh / 2 - gh / 2); g.Opacity = op; Panel.SetZIndex(g, 3000 - (int)(d * 90) + 7);
        }
        EndPool(tunLamp); EndPool(tunGlow);
        // the tunnel mouth: a rock face round an arch, lamps over it, while it's ahead of us
        double dp = S_TUN_A - s0;
        if (dp > Z0 && dp < FAR) {
            double sc = 1 / dp, x = PX(dp, X(S_TUN_A), 0), y = PY(dp, E(S_TUN_A), 0), hw = HW(S_TUN_A) * 1.18 * sc, top = y - TUN_H * sc, ow = (HW(S_TUN_A) + 1600) * sc, oh = y - (TUN_H + 700) * sc;
            var rp = new PointCollection { new Point(x - ow, y), new Point(x - hw, y), new Point(x - hw, top), new Point(x + hw, top), new Point(x + hw, y), new Point(x + ow, y) };
            for (int i = 0; i < ridgeJag.Length; i++) {   // the ridge line, right to left: high over the mouth, falling away to the sides
                double rfr = 1 - (double)i / (ridgeJag.Length - 1), px = x - ow + 2 * ow * rfr, mid = 1 - Math.Abs(2 * rfr - 1);
                rp.Add(new Point(px, y - (TUN_H + 260 + 520 * mid + 160 * ridgeJag[i]) * sc));
            }
            rp[0] = new Point(x - ow, H + 40); rp[5] = new Point(x + ow, H + 40);   // the mountain runs down off the bottom of the frame (no floating face)
            rp.Insert(1, new Point(x - hw * 1.6, H + 40)); rp.Insert(1, new Point(x - hw * 1.6, y)); rp.Insert(7, new Point(x + hw * 1.6, y)); rp.Insert(8, new Point(x + hw * 1.6, H + 40));
            portalRock.Points = rp;
            for (int i = 0; i < 2; i++) {
                var pl = portalLamp[i]; double ls = Math.Max(4, 70 * sc);
                pl.Width = ls; pl.Height = ls * 0.6; Canvas.SetLeft(pl, x + (i == 0 ? -hw * 0.6 : hw * 0.6) - ls / 2); Canvas.SetTop(pl, top - 30 * sc - ls * 0.3);
                pl.Opacity = Clamp((FAR - dp) / 5); pl.Visibility = Visibility.Visible; Panel.SetZIndex(pl, 3000 - (int)(dp * 90) + 11);
            }
            var arch = new PathGeometry(); var f = new PathFigure(); f.StartPoint = new Point(x - hw, y); f.Segments.Add(new PolyLineSegment(new[] { new Point(x - hw, top), new Point(x + hw, top), new Point(x + hw, y) }, true)); arch.Figures.Add(f);
            portal.Data = arch; portal.StrokeThickness = Math.Max(1, 7 * sc);
            double op = Clamp((FAR - dp) / 5); portalRock.Opacity = op; portal.Opacity = op;
            portalRock.Visibility = portal.Visibility = Visibility.Visible;
            Panel.SetZIndex(portalRock, 3000 - (int)(dp * 90) + 9); Panel.SetZIndex(portal, 3000 - (int)(dp * 90) + 10);
        } else { Hide(portalRock); Hide(portal); Hide(portalLamp[0]); Hide(portalLamp[1]); }
        // the bridge: two towers (legs, cross beams, red lights), main cables and the hangers down to the deck
        for (int i = 0; i < towerS.Length; i++) {
            double d = towerS[i] - s0; if (d < Z0 + 0.1 || d > FAR) continue;
            double sc = 1 / d, xs = X(towerS[i]), e = E(towerS[i]), hw = HW(towerS[i]) + 50, y = PY(d, e, 0), op = 1 - Clamp((d - 14) / (FAR - 14)) * 0.7;
            for (int side = -1; side <= 1; side += 2) {
                var leg = Take(legP, () => { var r = new Rectangle(); r.Fill = B("#141A30"); return r; });
                double lw = 30 * sc, lh = 950 * sc, x = PX(d, xs, side * hw);
                leg.Width = lw; leg.Height = lh; Canvas.SetLeft(leg, x - lw / 2); Canvas.SetTop(leg, y - lh); leg.Opacity = op; Panel.SetZIndex(leg, 3000 - (int)(d * 90) + 9);
                var rl = Take(towerLight, () => MakeGlowE(Color.FromArgb(240, 255, 40, 50)));
                double rs = Math.Max(4, 26 * sc); rl.Width = rl.Height = rs; Canvas.SetLeft(rl, x - rs / 2); Canvas.SetTop(rl, y - lh - rs / 2); rl.Opacity = op * ((Wrap(c, 2) < 0.5) ? 1 : 0.2); Panel.SetZIndex(rl, 3000 - (int)(d * 90) + 10);
            }
            foreach (double bh in new[] { 640.0, 900.0 }) {
                var bm = Take(beamP, () => { var r = new Rectangle(); r.Fill = B("#141A30"); return r; });
                double xl = PX(d, xs, -hw), xr = PX(d, xs, hw), bt = 26 * sc;
                bm.Width = Math.Max(1, xr - xl); bm.Height = bt; Canvas.SetLeft(bm, xl); Canvas.SetTop(bm, y - bh * sc); bm.Opacity = op; Panel.SetZIndex(bm, 3000 - (int)(d * 90) + 9);
            }
        }
        EndPool(legP); EndPool(beamP); EndPool(towerLight);
        for (int side = 0; side < 2; side++) {
            double sgn = side == 0 ? -1 : 1; var pts = new PointCollection(); bool any = false;
            for (double s = Math.Max(s0 + Z0, S_BRIDGE - 2); s < Math.Min(sFar, towerS[1] + 26); s += 0.5) {
                double hgt = CableH(s); if (hgt < 0) continue;
                double d = s - s0; pts.Add(new Point(PX(d, X(s), sgn * (HW(s) + 50)), PY(d, E(s), hgt))); any = true;
            }
            cable[side].Points = pts; cable[side].Visibility = any ? Visibility.Visible : Visibility.Hidden; Panel.SetZIndex(cable[side], 2600);
        }
        for (double s = Math.Ceiling((s0 + Z0) / 1.2) * 1.2; s < Math.Min(sFar, s0 + 22); s += 1.2) {
            double hgt = CableH(s); if (hgt < 40) continue;
            double d = s - s0, sc = 1 / d, xs = X(s), e = E(s);
            for (int side = -1; side <= 1; side += 2) {
                var hg = Take(hangP, () => { var r = new Rectangle(); r.Fill = B("#56628C"); return r; });
                double x = PX(d, xs, side * (HW(s) + 50)), yb = PY(d, e, 0), yt = PY(d, e, hgt);
                hg.Width = Math.Max(0.7, 2.5 * sc); hg.Height = Math.Max(1, yb - yt); Canvas.SetLeft(hg, x); Canvas.SetTop(hg, yt); hg.Opacity = 0.7 * (1 - Clamp((d - 10) / 12)); Panel.SetZIndex(hg, 3000 - (int)(d * 90) + 8);
            }
        }
        EndPool(hangP);
        // ---- the car ----
        double vNow = Speed(c), brake = Clamp((vNow - Speed(c + 0.6)) * 2.5);
        double kc = DDX(sCar), kAhead = DDX(sCar + 2.5);
        brake = Math.Max(brake, Clamp((Math.Abs(kAhead) - Math.Abs(kc) - 4) / 10) * EnvT(sCar));
        if (carA != null && dCar > FAR) { foreach (var e in new UIElement[] { carA, aGlowL, aGlowR, aHaloL, aHaloR, wetL, wetR, beam, beamGlow, flame }) Hide(e); foreach (var r in smoke) Hide(r); }
        else if (carA != null) {
            double lat = CarLat(sCar);
            double s = CS / dCar, x = PX(dCar, X(sCar), lat) - aW * s / 2, yb = PY(dCar, E(sCar), 0);
            aScale.ScaleX = aScale.ScaleY = s; aRoll.Angle = Math.Max(-2.5, Math.Min(2.5, -kc * 0.1));   // a little body lean into the sweeper
            Canvas.SetLeft(carA, x); Canvas.SetTop(carA, yb - aH * s);
            double vis = Clamp((FAR - dCar) / 6); carA.Opacity = vis; carA.Visibility = Visibility.Visible;
            int zi = 3000 - (int)(dCar * 90) + 20; Panel.SetZIndex(carA, zi);
            Roll(treadA, s0 * 3 + (c >= T_LAUNCH ? 1.6 * Math.Pow(c - T_LAUNCH, 2.3) * 3 : 0));
            double br = 0.75 + 0.25 * brake, ly = yb - aH * s * (1 - 0.413);
            double gw = aW * s * 0.34 * (0.85 + 0.25 * br), gh = aH * s * 0.2 * (0.85 + 0.25 * br);
            foreach (var g in new[] { aGlowL, aGlowR }) { g.Width = gw; g.Height = gh; g.Opacity = vis * br; g.Visibility = Visibility.Visible; Panel.SetZIndex(g, zi + 2); }
            Canvas.SetLeft(aGlowL, x + aW * s * 0.27 - gw / 2); Canvas.SetTop(aGlowL, ly - gh / 2); Canvas.SetLeft(aGlowR, x + aW * s * 0.73 - gw / 2); Canvas.SetTop(aGlowR, ly - gh / 2);
            foreach (var g in new[] { aHaloL, aHaloR }) { g.Width = gw * 2.1; g.Height = gh * 2.6; g.Opacity = vis * br; g.Visibility = Visibility.Visible; Panel.SetZIndex(g, zi + 1); }
            Canvas.SetLeft(aHaloL, x + aW * s * 0.27 - gw * 1.05); Canvas.SetTop(aHaloL, ly - gh * 1.3); Canvas.SetLeft(aHaloR, x + aW * s * 0.73 - gw * 1.05); Canvas.SetTop(aHaloR, ly - gh * 1.3);
            // the tail lights in the wet road under the car, streaking down towards us (not in the dry tunnel)
            double wetOn = Zone(sCar) == 2 ? 0.25 : 1;
            foreach (var g in new[] { wetL, wetR }) { g.Width = gw * 0.9; g.Height = gh * 4.2; g.Opacity = vis * br * 0.6 * wetOn; g.Visibility = Visibility.Visible; Panel.SetZIndex(g, zi - 1); }
            Canvas.SetLeft(wetL, x + aW * s * 0.27 - gw * 0.45); Canvas.SetTop(wetL, yb - gh * 0.6); Canvas.SetLeft(wetR, x + aW * s * 0.73 - gw * 0.45); Canvas.SetTop(wetR, yb - gh * 0.6);
            // the headlights on the road ahead of it
            double cx0 = x + aW * s / 2, hl = c < T_LAUNCH + 2 ? 1 : Clamp(1 - (c - T_LAUNCH - 2) / 1.5);
            var bp = new PointCollection(); double yTop = yb;
            for (int j = 0; j <= 6; j++) { double dj = dCar + 0.15 + j * 1.0, sj = s0 + dj; double xj = PX(dj, X(sj), lat - (j + 1) * kc * 0.0), yj = PY(dj, E(sj), 0); bp.Add(new Point(xj - (60 + j * 30) / dj, yj)); yTop = Math.Min(yTop, yj); }
            for (int j = 6; j >= 0; j--) { double dj = dCar + 0.15 + j * 1.0, sj = s0 + dj; double xj = PX(dj, X(sj), lat), yj = PY(dj, E(sj), 0); bp.Add(new Point(xj + (60 + j * 30) / dj, yj)); }
            beam.Points = bp; beamBrush.StartPoint = new Point(0, yb - aH * s * 0.5); beamBrush.EndPoint = new Point(0, yTop); beam.Opacity = hl * vis * (Zone(sCar) == 2 ? 0.4 : 1); beam.Visibility = Visibility.Visible; Panel.SetZIndex(beam, zi - 2);
            double bgw = aW * s * 2.6, bgh = aH * s * 0.9; beamGlow.Width = bgw; beamGlow.Height = bgh; Canvas.SetLeft(beamGlow, cx0 - bgw / 2); Canvas.SetTop(beamGlow, yb - aH * s * 0.75 - bgh / 2); beamGlow.Opacity = hl * vis * 0.8; beamGlow.Visibility = Visibility.Visible; Panel.SetZIndex(beamGlow, zi - 3);
            // tyre smoke when it's hanging out on the bends (each puff a function of when it left the tyre)
            for (int k = 0; k < smoke.Length; k++) {
                double age = Wrap(c + k * 0.9 / smoke.Length, 0.9), born = c - age, sb = Dist(Wrap(born, Loop)) + ZC;
                double amt = EnvT(sb) * Clamp((Math.Abs(DDX(sb)) - 14) / 10) * (born < 0 ? 0 : 1);
                var r = smoke[k];
                if (amt < 0.05 || c >= T_LAUNCH) { Hide(r); continue; }
                double side = (k % 2 == 0) ? -1 : 1, sz = (8 + 40 * age) * s * 2.2;
                r.Width = r.Height = Math.Round(sz); r.Opacity = 0.28 * amt * (1 - age / 0.9) * Math.Min(1, age * 8);
                Canvas.SetLeft(r, x + aW * s * (side < 0 ? 0.08 : 0.92) - sz / 2 + side * 30 * age * s * 2.2); Canvas.SetTop(r, yb - sz / 2 - 20 * age * s * 2.2);
                Panel.SetZIndex(r, zi + 3); r.Visibility = Visibility.Visible;
            }
            // the launch: backfires at the line and at each shift
            double fp = Math.Max(Math.Max(Pop(c, T_LAUNCH, 0.14), 0.8 * Pop(c, T_LAUNCH + 0.17, 0.12)), Math.Max(0.5 * Pop(c, T_LAUNCH + 1.3, 0.1), 0.45 * Pop(c, T_LAUNCH + 2.2, 0.1)));
            if (fp > 0) {
                double fsz = aW * s * 0.34 * (0.6 + 0.4 * fp) / 100;
                flameScale.ScaleX = flameScale.ScaleY = fsz; flame.Opacity = vis * Math.Min(1, fp * 1.6); flame.Visibility = Visibility.Visible;
                Canvas.SetLeft(flame, x + aW * s * 0.195 - 50); Canvas.SetTop(flame, yb - aH * s * 0.21 - 50); Panel.SetZIndex(flame, zi + 4);
            } else Hide(flame);
        }
        // ---- the cars coming the other way: a pair of headlights rounding the bends, then one on the bridge ----
        for (int k = 0; k < 2; k++) {
            if (k == 0 || carB != null) { Hide(oncoming[k * 2]); Hide(oncoming[k * 2 + 1]); continue; }   // no lights without a car
            double t0 = k == 0 ? 13.5 : 30.5, so = (k == 0 ? Dist(19) : Dist(36)) + 2 - (c - t0) * 4.5;
            double d = so - s0;
            for (int j = 0; j < 2; j++) {
                var g = oncoming[k * 2 + j];
                if (c < t0 || d < Z0 + 0.2 || d > FAR) { Hide(g); continue; }
                double sc = 1 / d, lat = HW(so) * 0.25 + (j == 0 ? -40 : 40), x = PX(d, X(so), lat), y = PY(d, E(so), 26), gs = Math.Max(3, 70 * sc);
                g.Width = gs; g.Height = gs * 0.7; Canvas.SetLeft(g, x - gs / 2); Canvas.SetTop(g, y - gs * 0.35); g.Opacity = Clamp((FAR - d) / 8) * (Zone(so) == 2 ? 0 : 1); g.Visibility = Visibility.Visible;
                Panel.SetZIndex(g, 3000 - (int)(d * 90) + 12);
            }
        }
        // ---- the RX-7: out of the far end of the bridge in the oncoming lanes, past the camera with a flare ----
        if (carB != null) {
            double d = dB, sB = s0 + d;
            if (d < 0.42 || d > FAR) { carB.Visibility = bLampL.Visibility = bLampR.Visibility = bPool.Visibility = bFlare.Visibility = bStar.Visibility = Visibility.Hidden; }
            else {
                double s = CS * bFix / d, x = PX(d, X(sB), HW(sB) * 0.25) - bW * s / 2, yb = PY(d, E(sB), 0), vis = Clamp((FAR - d) / 5);
                bScale.ScaleX = bScale.ScaleY = s; Canvas.SetLeft(carB, x); Canvas.SetTop(carB, yb - bH * s); carB.Opacity = vis; carB.Visibility = Visibility.Visible;
                int zi = 3000 - (int)(d * 90) + 20; Panel.SetZIndex(carB, zi);
                double lw = bW * s * 0.4, lh = bH * s * 0.32, ly = yb - bH * s * 0.68;
                foreach (var g in new[] { bLampL, bLampR }) { g.Width = lw; g.Height = lh; g.Opacity = vis; g.Visibility = Visibility.Visible; Panel.SetZIndex(g, zi + 1); }
                Canvas.SetLeft(bLampL, x + bW * s * 0.25 - lw / 2); Canvas.SetTop(bLampL, ly - lh / 2); Canvas.SetLeft(bLampR, x + bW * s * 0.75 - lw / 2); Canvas.SetTop(bLampR, ly - lh / 2);
                double pw = bW * s * 2.2, ph = bH * s * 0.7; bPool.Width = pw; bPool.Height = ph; Canvas.SetLeft(bPool, x + bW * s / 2 - pw / 2); Canvas.SetTop(bPool, yb - ph * 0.45); bPool.Opacity = vis * 0.8; bPool.Visibility = Visibility.Visible; Panel.SetZIndex(bPool, zi - 1);
                double fl = Clamp((1.0 - d) / 0.55);   // the lights flare as it goes past us (not while it leads the way back)
                if (fl > 0) {
                    double fs = 60 + 260 * fl, fxp = x + bW * s * 0.5, fyp = ly;
                    bFlare.Width = fs; bFlare.Height = fs * 0.7; Canvas.SetLeft(bFlare, fxp - fs / 2); Canvas.SetTop(bFlare, fyp - fs * 0.35); bFlare.Opacity = fl; bFlare.Visibility = Visibility.Visible; Panel.SetZIndex(bFlare, 3700);
                    bStarSize.ScaleX = bStarSize.ScaleY = 0.4 + 1.2 * fl; Canvas.SetLeft(bStar, fxp); Canvas.SetTop(bStar, fyp); bStar.Opacity = fl; bStar.Visibility = Visibility.Visible; Panel.SetZIndex(bStar, 3701);
                } else { bFlare.Visibility = bStar.Visibility = Visibility.Hidden; }
            }
        }
        // ---- the drizzle (gone in the tunnel), and the fade to black for the cut back to the city ----
        double rainOn = zone0 == 2 ? 0 : 1;
        for (int i = 0; i < rain.Length; i++) {
            var r = rain[i]; if (rainOn == 0) { Hide(r); continue; }
            r.Visibility = Visibility.Visible;
            Canvas.SetLeft(r, Wrap(rainX[i] - c * W * 2 / Loop, W)); Canvas.SetTop(r, Wrap(rainY[i] + c * H * 60 / Loop, H));
        }
        fade.Opacity = 0;   // one unbroken loop (the RX-7 drives it back, the Supra rolls in from behind)
        // ---- the logo: edge colours cycle, a shine every 8 s, the colour band slides; letters dance to the song ----
        if (edge != null) {
            double p = Wrap(c * cycle.Length / 8, cycle.Length); int a = (int)p;   // 8 s round the colours: divides the 40 s loop
            edge.Color = Lerp(cycle[a], cycle[(a + 1) % cycle.Length], p - a);
            shine.X = (-1.2 + (Wrap(c, 8) / 1.6) * 2.4) * logoW;
            sweepMove.X = Wrap(c, 8) / 8 * sweepP;
            Dance(t, c);
            for (int i = 0; i < letterMove.Count; i++) {   // a slow wave through the letters (4 s, divides the loop)
                double ph = 2 * Math.PI * (c / 4 - i / (double)letterMove.Count);
                letterMove[i].Y += 2.5 * Math.Sin(ph); letterMove[i].X = 1.0 * Math.Sin(ph + Math.PI / 2);
            }
        }
    }
    // the main cables: from the deck at the bridge's start up to the first tower, a sag between the towers, down after
    double CableH(double s) {
        double a = towerS[0], b = towerS[1], top = 900;
        if (s < S_BRIDGE || s > b + 24) return -1;
        if (s <= a) return 60 + (top - 60) * Math.Pow((s - S_BRIDGE) / (a - S_BRIDGE), 1.6);
        if (s <= b) { double u = (s - a) / (b - a); return 90 + (top - 90) * Math.Pow(2 * u - 1, 2); }
        return 60 + (top - 60) * Math.Pow(1 - (s - b) / 24, 1.6);
    }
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
    public void SetTicker(TextBlock tb, double width) { ticker = tb; tickerW = width; }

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
        Title="NiGHTDRiVE" Width="896" Height="919" MinWidth="460" MinHeight="470" WindowStartupLocation="CenterScreen"
        Background="#03050A" Foreground="#EEF3FF" FontFamily="Bahnschrift, Segoe UI" FontSize="15" UseLayoutRounding="True"
        TextOptions.TextFormattingMode="Display">
  <Window.Resources>
    <SolidColorBrush x:Key="P.Ink" Color="#EEF3FF"/>
    <SolidColorBrush x:Key="P.Dim" Color="#7D8BA6"/>
    <SolidColorBrush x:Key="P.Accent" Color="#FFB45A"/>
    <SolidColorBrush x:Key="P.Change" Color="#FFD23F"/>
    <SolidColorBrush x:Key="P.Danger" Color="#FF3B3B"/>
    <LinearGradientBrush x:Key="P.RowSel" StartPoint="0,0" EndPoint="1,0">
      <GradientStop Color="#553FE0D0" Offset="0"/>
      <GradientStop Color="#224D7CFF" Offset="0.6"/>
      <GradientStop Color="#004D7CFF" Offset="1"/>
    </LinearGradientBrush>
    <LinearGradientBrush x:Key="Hot" StartPoint="0,0" EndPoint="1,0">
      <GradientStop Color="#3FE0D0" Offset="0"/>
      <GradientStop Color="#4D7CFF" Offset="1"/>
    </LinearGradientBrush>
    <!-- plain, calm buttons: rounded, upright, easy to read -->
    <Style TargetType="Button">
      <Setter Property="Foreground" Value="#DDE6F6"/>
      <Setter Property="Background" Value="#0F1828"/>
      <Setter Property="BorderBrush" Value="#283C64"/>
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
              <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="BorderBrush" Value="#3FE0D0"/></Trigger>
              <Trigger Property="IsEnabled" Value="False"><Setter Property="Opacity" Value="0.35"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <Style x:Key="Primary" TargetType="Button" BasedOn="{StaticResource {x:Type Button}}">
      <Setter Property="Background" Value="{StaticResource Hot}"/>
      <Setter Property="BorderBrush" Value="#C2F6EF"/>
      <Setter Property="Foreground" Value="#031014"/>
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
      <Setter Property="Background" Value="#0B1322"/>
      <Setter Property="Foreground" Value="#B6C3DC"/>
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
      <Setter Property="BorderBrush" Value="#1C2A46"/>
      <Setter Property="Foreground" Value="#8898B6"/>
    </Style>
    <!-- small links for the rest (refresh, text menu, the normal window, quit) -->
    <Style x:Key="P.Link" TargetType="Button" BasedOn="{StaticResource {x:Type Button}}">
      <Setter Property="FontSize" Value="12.5"/>
      <Setter Property="FontWeight" Value="Normal"/>
      <Setter Property="Padding" Value="10,4"/>
      <Setter Property="Margin" Value="0,0,6,0"/>
      <Setter Property="Background" Value="Transparent"/>
      <Setter Property="BorderBrush" Value="Transparent"/>
      <Setter Property="Foreground" Value="#8898B6"/>
    </Style>
    <!-- what an action does, in one line under it -->
    <Style x:Key="P.Cap" TargetType="TextBlock">
      <Setter Property="FontSize" Value="11.5"/>
      <Setter Property="Foreground" Value="#7D8BA6"/>
      <Setter Property="Margin" Value="2,5,0,0"/>
      <Setter Property="TextWrapping" Value="Wrap"/>
    </Style>
    <Style x:Key="P.TabOn" TargetType="Button" BasedOn="{StaticResource P.Tab}">
      <Setter Property="Background" Value="{StaticResource Hot}"/>
      <Setter Property="BorderBrush" Value="#C2F6EF"/>
      <Setter Property="Foreground" Value="#031014"/>
      <Setter Property="FontWeight" Value="Bold"/>
    </Style>
    <Style x:Key="P.Check" TargetType="CheckBox">
      <Setter Property="Foreground" Value="#EEF3FF"/>
      <Setter Property="FontSize" Value="16"/>
      <Setter Property="FontWeight" Value="SemiBold"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="CheckBox">
            <StackPanel Orientation="Horizontal" Background="Transparent">
              <Grid Width="22" Height="22" VerticalAlignment="Center">
                <Border x:Name="box" Background="#09111E" BorderBrush="#4D6896" BorderThickness="2" CornerRadius="3"/>
                <Path x:Name="tick" Data="M4.5,11 L9.5,16 L17.5,6" Stroke="#031014" StrokeThickness="3" StrokeStartLineCap="Round" StrokeEndLineCap="Round" Visibility="Collapsed"/>
              </Grid>
              <ContentPresenter x:Name="txt" Margin="12,0,0,0" VerticalAlignment="Center" TextBlock.Foreground="#AEBCD6"/>
            </StackPanel>
            <ControlTemplate.Triggers>
              <Trigger Property="IsChecked" Value="True">
                <Setter TargetName="box" Property="Background" Value="{StaticResource Hot}"/>
                <Setter TargetName="box" Property="BorderBrush" Value="#C2F6EF"/>
                <Setter TargetName="tick" Property="Visibility" Value="Visible"/>
                <Setter TargetName="txt" Property="TextBlock.Foreground" Value="#FFFFFF"/>
              </Trigger>
              <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="box" Property="BorderBrush" Value="#3FE0D0"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <ControlTemplate x:Key="ComboToggle" TargetType="ToggleButton">
      <Border x:Name="b" Background="#0B1424" BorderBrush="#2A4270" BorderThickness="1.5" CornerRadius="3">
        <Path HorizontalAlignment="Right" VerticalAlignment="Center" Margin="0,0,10,0" Fill="#FFB45A" Data="M0,0 L10,0 L5,6 Z"/>
      </Border>
      <ControlTemplate.Triggers>
        <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="BorderBrush" Value="#FFB45A"/></Trigger>
      </ControlTemplate.Triggers>
    </ControlTemplate>
    <Style x:Key="P.Combo" TargetType="ComboBox">
      <Setter Property="Foreground" Value="#DDE6F6"/>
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
                <Border Background="#0A1322" BorderBrush="#3FE0D0" BorderThickness="1.5" MinWidth="{TemplateBinding ActualWidth}" MaxHeight="320">
                  <ScrollViewer><StackPanel IsItemsHost="True"/></ScrollViewer>
                </Border>
              </Popup>
            </Grid>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <Style TargetType="ComboBoxItem">
      <Setter Property="Foreground" Value="#DDE6F6"/>
      <Setter Property="Padding" Value="10,6"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="ComboBoxItem">
            <Border x:Name="b" Background="Transparent" Padding="{TemplateBinding Padding}"><ContentPresenter/></Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsHighlighted" Value="True"><Setter TargetName="b" Property="Background" Value="#333FE0D0"/></Trigger>
              <Trigger Property="IsSelected" Value="True"><Setter TargetName="b" Property="Background" Value="#55FFB45A"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <!-- a chequered strip for the finish-line card -->
    <DrawingBrush x:Key="Checker" TileMode="Tile" Viewport="0,0,16,16" ViewportUnits="Absolute">
      <DrawingBrush.Drawing>
        <DrawingGroup>
          <GeometryDrawing Brush="#EEF3FF"><GeometryDrawing.Geometry><RectangleGeometry Rect="0,0,16,16"/></GeometryDrawing.Geometry></GeometryDrawing>
          <GeometryDrawing Brush="#031014"><GeometryDrawing.Geometry><GeometryGroup><RectangleGeometry Rect="0,0,8,8"/><RectangleGeometry Rect="8,8,8,8"/></GeometryGroup></GeometryDrawing.Geometry></GeometryDrawing>
        </DrawingGroup>
      </DrawingBrush.Drawing>
    </DrawingBrush>
  </Window.Resources>
  <Viewbox Stretch="Uniform">
    <Grid x:Name="Stage" Width="880" Height="880" ClipToBounds="True" Background="#03050A">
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
        <Canvas.Background><SolidColorBrush Color="#020308"/></Canvas.Background>
      </Canvas>
      <!-- two text rails down the sky's right edge, like the club site's -->
      <Canvas x:Name="Kana" Grid.Row="0" IsHitTestVisible="False"/>
      <Canvas x:Name="Logo" Grid.Row="0"/>
      <TextBlock x:Name="Presents" Grid.Row="0" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="320,1,0,0" FontSize="13" FontStyle="Italic" Foreground="#C2F6EF" Text="madvillainwill presents"/>
      <TextBlock x:Name="Select" Grid.Row="0" HorizontalAlignment="Right" VerticalAlignment="Bottom" Margin="0,0,12,28" FontSize="11" Foreground="#8898B6" IsHitTestVisible="False">
        <TextBlock.Effect><DropShadowEffect Color="#000000" BlurRadius="6" ShadowDepth="0" Opacity="0.9"/></TextBlock.Effect>
      </TextBlock>
      <!-- the version bar, like the bar VIBUNNY lies on at vibecheckcarclub.net, in night blues; naito doraibu (night
           drive) in katakana at the far end -->
      <Grid x:Name="BarHolder" Grid.Row="0" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="240,94,0,0">
      <Border x:Name="SubBox" Padding="14,4,12,4">
        <Border.Background>
          <LinearGradientBrush StartPoint="0,0" EndPoint="1,0">
            <GradientStop Color="#14324A" Offset="0"/>
            <GradientStop Color="#18285A" Offset="0.55"/>
            <GradientStop Color="#261F5E" Offset="1"/>
          </LinearGradientBrush>
        </Border.Background>
        <Border.Effect><DropShadowEffect Color="#3FE0D0" BlurRadius="16" ShadowDepth="0" Opacity="0.55"/></Border.Effect>
        <StackPanel Orientation="Horizontal">
          <TextBlock x:Name="Sub" FontFamily="Consolas" FontSize="13" FontWeight="Bold" Foreground="#FFFFFF" VerticalAlignment="Center"/>
          <TextBlock FontFamily="Yu Gothic UI, Meiryo UI, MS Gothic" FontSize="11" FontWeight="Bold" Foreground="#CFF8F2" Margin="26,0,0,0" VerticalAlignment="Center" Text="&#x30CA;&#x30A4;&#x30C8;&#x30C9;&#x30E9;&#x30A4;&#x30D6;"/>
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
      <Border x:Name="Since" Grid.Row="0" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="772,4,0,0" BorderBrush="#FFB45A" BorderThickness="2" CornerRadius="3" Padding="6,1" Background="#B3050A12" IsHitTestVisible="False">
        <Border.RenderTransform><RotateTransform Angle="-9"/></Border.RenderTransform>
        <Border.Effect><DropShadowEffect Color="#3FE0D0" BlurRadius="10" ShadowDepth="0" Opacity="0.9"/></Border.Effect>
        <TextBlock FontFamily="Consolas" FontSize="11" FontWeight="Bold" Foreground="#C2F6EF" Text="SiNCE '22"/>
      </Border>
      <!-- the club site's ticker along the bottom of the scene: teal edges, spaced mono lettering, pink stars -->
      <Border x:Name="TickerBar" Grid.Row="0" VerticalAlignment="Bottom" Height="22" Background="#D904080E" BorderBrush="#FFB45A" BorderThickness="0,1,0,1" IsHitTestVisible="False">
        <Canvas x:Name="Ticker" ClipToBounds="True"/>
      </Border>
      <!-- the menu: sections down the left, the list on the right -->
      <Border Grid.Row="1" Margin="18,10,18,0" Background="#F2070C16" BorderBrush="#22344F" BorderThickness="1.5" CornerRadius="4">
        <Grid>
          <Grid.ColumnDefinitions>
            <ColumnDefinition Width="210"/>
            <ColumnDefinition Width="*"/>
          </Grid.ColumnDefinitions>
          <Border Background="#55000000" BorderBrush="#1C2A46" BorderThickness="0,0,1.5,0">
            <DockPanel Margin="12,12,12,12" LastChildFill="False">
              <StackPanel x:Name="Tabs" DockPanel.Dock="Top"/>
              <StackPanel DockPanel.Dock="Bottom">
                <Button x:Name="BtnMusic" Style="{StaticResource P.Side}"/>
                <Button x:Name="BtnPreviews" Style="{StaticResource P.Side}"/>
                <Button x:Name="BtnLog" Style="{StaticResource P.Side}"/>
                <Button x:Name="BtnCredits" Style="{StaticResource P.Side}"/>
              </StackPanel>
            </DockPanel>
          </Border>
          <Grid Grid.Column="1">
            <ScrollViewer x:Name="ListScroll" VerticalScrollBarVisibility="Auto" Focusable="False" Margin="6,8,6,8">
              <StackPanel x:Name="List"/>
            </ScrollViewer>
            <Border x:Name="PreviewBox" HorizontalAlignment="Right" VerticalAlignment="Bottom" Margin="0,0,14,12" Visibility="Collapsed" IsHitTestVisible="False"
                    Background="#070C16" BorderBrush="#FFB45A" BorderThickness="1.5" Padding="3">
              <Image x:Name="PreviewImg" Width="300" Stretch="Uniform"/>
            </Border>
            <TextBox x:Name="Log" Visibility="Collapsed" Background="#F7070C16" Foreground="#DDE6F6" BorderThickness="0" IsReadOnly="True"
                     FontFamily="Consolas" FontSize="13" TextWrapping="Wrap" VerticalScrollBarVisibility="Auto" Padding="12,8" Focusable="False"/>
            <Border x:Name="BusyShade" Background="#D8070C16" Visibility="Collapsed">
              <StackPanel HorizontalAlignment="Center" VerticalAlignment="Center">
                <TextBlock x:Name="BusyText" FontSize="26" FontWeight="Bold" Foreground="#3FE0D0" HorizontalAlignment="Center"/>
                <TextBlock x:Name="BusyHint" FontSize="13" Foreground="#7D8BA6" HorizontalAlignment="Center" Margin="0,10,0,0" TextWrapping="Wrap" MaxWidth="520" TextAlignment="Center"/>
                <Button x:Name="BusyMusic" Style="{StaticResource Primary}" HorizontalAlignment="Center" Margin="0,22,0,0" Visibility="Collapsed"/>
              </StackPanel>
            </Border>
          </Grid>
        </Grid>
      </Border>
      <TextBlock x:Name="Info" Grid.Row="2" Margin="24,10,24,0" Foreground="#B6C3DC" FontSize="13" TextWrapping="Wrap" MaxHeight="36" TextTrimming="CharacterEllipsis"/>
      <TextBlock x:Name="Status" Grid.Row="3" Margin="24,4,24,0" Foreground="#FFB45A" FontSize="13" TextTrimming="CharacterEllipsis"/>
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
        <TextBlock x:Name="Keys" Margin="12,0,0,0" VerticalAlignment="Center" Foreground="#4A5A7A" FontSize="11.5"/>
      </DockPanel>
      <!-- the cards -->
      <Border x:Name="Shade" Grid.RowSpan="6" Background="#C8000000" Visibility="Collapsed"/>
      <Border x:Name="ConfirmCard" Grid.RowSpan="6" HorizontalAlignment="Center" VerticalAlignment="Center" Visibility="Collapsed"
              Background="#080D18" BorderBrush="#3FE0D0" BorderThickness="2" Padding="26,18" MinWidth="440" MaxWidth="760">
        <StackPanel>
          <TextBlock x:Name="ConfirmHead" FontSize="26" FontWeight="Bold" Foreground="#FFFFFF" Margin="0,0,0,10"/>
          <TextBlock x:Name="ConfirmBody" FontFamily="Consolas" FontSize="13" Foreground="#DDE6F6" TextWrapping="Wrap" Margin="0,0,0,18"/>
          <StackPanel Orientation="Horizontal" HorizontalAlignment="Right">
            <Button x:Name="ConfirmNo"/>
            <Button x:Name="ConfirmYes" Style="{StaticResource Primary}"/>
          </StackPanel>
        </StackPanel>
      </Border>
      <Border x:Name="Toast" Grid.RowSpan="6" HorizontalAlignment="Center" VerticalAlignment="Center" Visibility="Collapsed" Background="#080D18" BorderThickness="3">
        <Border.BorderBrush><SolidColorBrush x:Name="ToastEdge" Color="#3FE0D0"/></Border.BorderBrush>
        <StackPanel>
          <Rectangle Height="16" Fill="{StaticResource Checker}"/>
          <StackPanel Margin="34,12,34,12">
            <TextBlock x:Name="ToastText" FontSize="40" FontWeight="Bold" Foreground="#FFFFFF" HorizontalAlignment="Center"/>
            <TextBlock x:Name="ToastSub" FontSize="13" Foreground="#AEBCD6" HorizontalAlignment="Center" TextTrimming="CharacterEllipsis" MaxWidth="600"/>
            <TextBlock x:Name="ToastHint" FontSize="13" FontWeight="SemiBold" Foreground="#FFFFFF" HorizontalAlignment="Center" Margin="0,10,0,0"/>
            <TextBlock x:Name="ToastArt" FontFamily="Consolas" FontSize="11" LineHeight="12" LineStackingStrategy="BlockLineHeight" HorizontalAlignment="Center" Margin="0,12,0,0" Visibility="Collapsed">
              <TextBlock.Foreground>
                <LinearGradientBrush StartPoint="0,0" EndPoint="1,0">
                  <GradientStop Color="#3FE0D0" Offset="0"/>
                  <GradientStop Color="#FFB45A" Offset="0.5"/>
                  <GradientStop Color="#FFB45A" Offset="1"/>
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
$icon = Join-Path $Root 'tools\launcher\vibecheck_nightdrive.ico'   # its own icon when there is one, else ViBECiTY's
if (-not (Test-Path -LiteralPath $icon)) { $icon = Join-Path $Root 'tools\launcher\vibecheck_retro.ico' }
if (-not (Test-Path -LiteralPath $icon)) { $icon = Join-Path $Root 'tools\launcher\vibecheck.ico' }
if (Test-Path -LiteralPath $icon) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$icon) } catch { } }

$VmlName = 'nightdrive'
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
. (Join-Path $PSScriptRoot 'VML.Panel.ps1')
$ArtColors = '#3FE0D0', '#4D7CFF', '#FFB45A'   # the done card's shimmer in the night's colours

# ---- the attract screen ----
# the car: the Supra picture from tools\make_retro_cars.py (local only); without it the road runs empty
function Read-Pic([string]$Name) {
    $f = Join-Path (Join-Path $PSScriptRoot 'retro_cars') $Name
    if (-not (Test-Path -LiteralPath $f)) { return $null }
    try { $bi = New-Object Windows.Media.Imaging.BitmapImage; $bi.BeginInit(); $bi.UriSource = New-Object Uri $f; $bi.CacheOption = 'OnLoad'; $bi.EndInit(); $bi.Freeze(); $bi } catch { $null }
}
# the song's cues (scripts\music_nightdrive.json, tools\make_music_cues.py): the logo dances to them once the music plays
function Read-MusicCues {
    $cf = Join-Path $PSScriptRoot 'music_nightdrive.json'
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
    if ($S.TunePath -notlike '*music_nightdrive.mp3') { return }   # the cues belong to this look's own song
    Read-MusicCues
    $fx.SetMusic($S.Player, $script:CueNotes, $script:CueLetters, $script:CueKicks, $script:CueBeatP, $script:CueBeatPh)
}
# VIBUNNY, the club mascot, lounging on the box under the logo: her picture from tools\make_vibunny.py (smooth, the
# user's own art, local only); without it the header just shows the box.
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
    $items = 'NiGHTDRiVE', 'CiTY LiGHTS iN THE MiRROR', 'TOUGE AT 3AM', 'RAiN ON THE GLASS', 'ONE MORE RUN', 'VIBECHECKCARCLUB.NET', 'MOD LOADER (VML)'
    $tb = New-Object Windows.Controls.TextBlock
    $tb.FontFamily = New-Object Windows.Media.FontFamily 'Consolas'; $tb.FontSize = 12; $tb.FontWeight = 'Bold'
    for ($copy = 0; $copy -lt 2; $copy++) {
        foreach ($it in $items) {
            $r = New-Object Windows.Documents.Run (($it.ToCharArray() -join ' ') + '   '); $r.Foreground = Brush '#9FB0CC'; [void]$tb.Inlines.Add($r)
            $r = New-Object Windows.Documents.Run ($star + '   '); $r.Foreground = Brush '#FFB45A'; [void]$tb.Inlines.Add($r)
        }
    }
    $tb.Measure((New-Object Windows.Size ([double]::PositiveInfinity), ([double]::PositiveInfinity)))
    [Windows.Controls.Canvas]::SetTop($tb, 2)
    $ui.Ticker.Children.Clear(); [void]$ui.Ticker.Children.Add($tb)
    $Fx.SetTicker($tb, $tb.DesiredSize.Width / 2)
}
# the run (one version; it plays the same every time round)
function New-Scene {
    if ($script:fx) { $script:fx.Stop() }
    $ui.Scene.Children.Clear()
    $script:fx = New-Object NightRun $ui.Scene, 880, 300, 160, (Read-Pic 'supra_rear.png'), (Read-Pic 'rx7_front.png')
    $script:fx.BuildLogo($ui.Logo, 'ViBECHECK', 'Arial Black', 62, 600, 14)
    Add-Vibunny $script:fx
    New-Ticker $script:fx
    # the rails: NiGHTDRiVE on its side in teal, "night drive / vibe check" in blue katakana; a block every 12 s
    $script:fx.SetKana($ui.Kana, 12)
    $dot = [string][char]0x30FB
    $kana = -join [char[]](0x30CA, 0x30A4, 0x30C8, 0x30C9, 0x30E9, 0x30A4, 0x30D6, 0x30FB, 0x30D0, 0x30A4, 0x30D6, 0x30C1, 0x30A7, 0x30C3, 0x30AF, 0x30FB)
    $script:fx.AddKana($ui.Kana, 845, 36, 214, ('NiGHTDRiVE  ' + $dot + '  VIBECHECK  ' + $dot + '  '), $true, 'Consolas', 11, '#3FE0D0', 0.5)
    $script:fx.AddKana($ui.Kana, 861, 36, 214, $kana, $false, 'Yu Gothic UI, Meiryo UI, MS Gothic', 11, '#7FA2FF', 0.55)
    if ($S.Player) { On-MusicStarted }
    $ui.Select.Text = ''
}
New-Scene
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
    if ($BusyTest) { $S.Muted = $false; Set-Busy $true 'Checking your mods...'; On-Progress 0.45 }   # the loading bar part way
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
    # the whole 40 s run, 20 frames a second; the scene is a pure function of time, so the last frame runs into the first
    $d = Get-ListNow
    if ($d) { Use-Data $d }
    [void](Use-Headless 880 880)
    $dir = Join-Path $env:TEMP ('vibecheck_gif_' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force $dir | Out-Null
    $fps = 20
    for ($i = 0; $i -lt [NightRun]::Loop * $fps; $i++) {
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
