<#
.SYNOPSIS
  The vibecheck mod installer as the VIP room of an 80s club after midnight (the Bunny look): a round velvet
  corner booth with ViBECHECK in gold letters round its front, the host and three bunny hostesses as 16-bit sprites,
  a mirror ball, candles, and the loader's name and version in neon under the VIP sign. Square window, easy to read:
  sections down the left, a checkbox per mod, a dropdown for its version, settings as dropdowns.
  Same jobs and back end as every loader: Mod-Menu.ps1's non-interactive modes, so every install still goes through
  Deploy-Mod.ps1 / Restore-Vanilla.ps1 with backups, records and checks.
  Engine: scripts\VML.Core.ps1, menu: scripts\VML.Panel.ps1, tune: scripts\music_bunny.mp3 if you have one, else
  tools\make_retro_tune.py --style tape.
  Keys: Up/Down pick, Space/Enter switch, Left/Right version, Q/E section, A apply, F fix, X remove all,
  P profile, R refresh, T text menu, N normal window, M music, V previews, L log, Esc quit.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-Bunny.ps1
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

# The Bunny look's scene: the VIP room of an 80s club after midnight, 24 s, repeating exactly. A big round corner
# booth in tufted velvet with ViBECHECK in gold letters wrapped around its front; the host in his captain's hat and
# smoking jacket in the middle, three bunny hostesses (ears, collars, cuffs) on either side, champagne on the table,
# candles flickering. A mirror ball throws spots round the walls, the VIP neon buzzes, and the loader's name and
# version glow under it. The people are 16-bit sprites: drawn small, then blown up with hard pixel edges.
if (-not ('LoungeVIP' -as [type])) {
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
public class LoungeVIP {
    public const double Loop = 24;
    const double PXS = 2.5;                 // how much the sprites are blown up
    Canvas scene; double W, H;
    Image[] people = new Image[4]; BitmapSource[][] frames = new BitmapSource[4][];
    Ellipse[] spots = new Ellipse[10]; double[] spotR = new double[10], spotA = new double[10], spotY = new double[10];
    RotateTransform ballFacets = new RotateTransform(0);
    Rectangle[] candles = new Rectangle[3]; Ellipse[] candleGlow = new Ellipse[3];
    Ellipse[] smoke = new Ellipse[3];
    TextBlock vip, ver; Canvas vipSign;
    Stopwatch sw = Stopwatch.StartNew(); double last = -1;

    static Color C(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
    static SolidColorBrush B(string hex) { var b = new SolidColorBrush(C(hex)); b.Freeze(); return b; }
    static double Wrap(double v, double p) { v %= p; if (v < 0) v += p; return v; }
    static double Clamp(double v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }
    static double Pop(double c, double t0, double len) { double d = c - t0; return (d < 0 || d > len) ? 0 : Math.Sin(Math.PI * d / len); }
    static int Hash(int a, int b) { unchecked { int h = a * 73856093 ^ b * 19349663; h ^= h >> 13; h *= 0x5bd1e995; h ^= h >> 15; return h & 0x7fffffff; } }
    static Rectangle R(Canvas into, double x, double y, double w, double h, Brush b) { var r = new Rectangle(); r.Width = w; r.Height = h; r.Fill = b; Canvas.SetLeft(r, x); Canvas.SetTop(r, y); into.Children.Add(r); return r; }
    static Ellipse E(Canvas into, double cx, double cy, double rx, double ry, Brush b) { var e = new Ellipse(); e.Width = rx * 2; e.Height = ry * 2; e.Fill = b; Canvas.SetLeft(e, cx - rx); Canvas.SetTop(e, cy - ry); into.Children.Add(e); return e; }
    static Polygon P(Canvas into, Brush b, params double[] xy) { var p = new Polygon(); p.Fill = b; var pc = new PointCollection(); for (int i = 0; i + 1 < xy.Length; i += 2) pc.Add(new Point(xy[i], xy[i + 1])); p.Points = pc; into.Children.Add(p); return p; }
    static LinearGradientBrush G(string a, string b, double ang) { var g = new LinearGradientBrush(C(a), C(b), ang); g.Freeze(); return g; }
    static RadialGradientBrush Glow(Color c, byte a) { var g = new RadialGradientBrush(); g.GradientStops.Add(new GradientStop(Color.FromArgb(a, c.R, c.G, c.B), 0)); g.GradientStops.Add(new GradientStop(Color.FromArgb(0, c.R, c.G, c.B), 1)); g.Freeze(); return g; }

    // draw small, render small, show big with nearest-neighbour: a real low-res sprite
    static BitmapSource Pixelate(Canvas art, int w, int h) {
        art.Width = w; art.Height = h;
        art.Measure(new Size(w, h)); art.Arrange(new Rect(0, 0, w, h)); art.UpdateLayout();
        var rtb = new RenderTargetBitmap(w, h, 96, 96, PixelFormats.Pbgra32); rtb.Render(art); rtb.Freeze(); return rtb;
    }
    // a bunny hostess from the waist up, 40 x 58: hair, ears on a band, collar and bow tie, satin corset, cuffs, a glass
    static BitmapSource Hostess(string hair, string skin, int frame) {
        var c = new Canvas(); var sk = B(skin); var hr = B(hair); var blk = B("#0B0710"); var pink = B("#FF9AD5"); var wht = B("#F4F1FF");
        bool blink = frame == 1, twitch = frame == 2, sip = frame == 3, wave = frame == 4;
        E(c, 20, 20, 10, 12, hr);                                                       // hair behind
        var ear1 = new Canvas(); R(ear1, -3, -18, 6, 18, blk); R(ear1, -1.5, -15, 3, 12, pink); ear1.RenderTransform = new RotateTransform(twitch ? -26 : -12); Canvas.SetLeft(ear1, 15); Canvas.SetTop(ear1, 9); c.Children.Add(ear1);
        var ear2 = new Canvas(); R(ear2, -3, -18, 6, 18, blk); R(ear2, -1.5, -15, 3, 12, pink); ear2.RenderTransform = new RotateTransform(10); Canvas.SetLeft(ear2, 25); Canvas.SetTop(ear2, 9); c.Children.Add(ear2);
        R(c, 12, 8, 16, 2, blk);                                                        // the band
        E(c, 20, 19, 7, 8.5, sk);                                                       // face
        P(c, hr, 12.5, 16, 14, 10, 20, 8, 26, 10, 27.5, 16, 24, 13, 18, 13);            // fringe
        if (blink) { R(c, 15.5, 19, 3, 1, blk); R(c, 21.5, 19, 3, 1, blk); } else { R(c, 16, 18, 2, 2.4, blk); R(c, 22, 18, 2, 2.4, blk); R(c, 16.5, 18.2, 0.8, 0.8, wht); R(c, 22.5, 18.2, 0.8, 0.8, wht); }
        R(c, 18.5, 23.5, 3, 1.2, B("#E0477F"));                                         // lips
        E(c, 15.5, 21.5, 1.4, 0.8, B("#55FF6F9A")); E(c, 24.5, 21.5, 1.4, 0.8, B("#55FF6F9A"));
        R(c, 18, 27, 4, 3, sk);                                                         // neck
        R(c, 16.5, 28.5, 7, 2, wht); P(c, blk, 18, 29.5, 20, 30.5, 22, 29.5, 22, 31.5, 20, 30.5, 18, 31.5);   // collar, bow tie
        E(c, 11, 34, 5, 4, sk); E(c, 29, 34, 5, 4, sk);                                 // shoulders
        P(c, sk, 13, 33, 27, 33, 26, 38, 14, 38);                                       // chest
        P(c, blk, 12.5, 39, 15, 36.5, 20, 38, 25, 36.5, 27.5, 39, 26, 58, 14, 58);      // the corset
        R(c, 17, 40, 1, 16, B("#33FFFFFF"));                                            // satin sheen
        // arms: one down, the other with a glass (raised to sip, or up in a wave)
        P(c, sk, 6, 34, 10, 34, 11, 50, 7, 50); R(c, 6, 47, 5, 3, wht);
        if (wave) { P(c, sk, 30, 34, 34, 33, 36, 18, 32, 18); R(c, 31.5, 21, 5, 3, wht); E(c, 34, 16, 2.5, 2.8, sk); }
        else if (sip) { P(c, sk, 30, 34, 34, 34, 28, 26, 25, 28); R(c, 25, 26, 4, 3, wht); P(c, B("#AAE8F2FF"), 22, 18, 26, 18, 25, 23, 23, 23); R(c, 23.6, 23, 0.8, 3, B("#AAE8F2FF")); }
        else { P(c, sk, 30, 34, 34, 34, 36, 48, 32, 48); R(c, 31, 45, 5, 3, wht); P(c, B("#AAE8F2FF"), 32, 36, 38, 36, 36.5, 42, 33.5, 42); R(c, 34.6, 42, 0.8, 4, B("#AAE8F2FF")); R(c, 33, 46, 4, 0.8, B("#AAE8F2FF")); E(c, 35, 38, 2, 1, B("#88FFD86B")); }
        return Pixelate(c, 40, 58);
    }
    // the host, 44 x 62: captain's hat, grey hair, smoking jacket with black lapels, pipe
    static BitmapSource Host(int frame) {
        var c = new Canvas(); var sk = B("#E8B48C"); var blk = B("#0B0710"); var wht = B("#F4F1FF");
        bool blink = frame == 1, puff = frame == 2;
        E(c, 22, 21, 9, 10, B("#B9B6C4"));                                              // grey hair at the sides
        E(c, 22, 21, 7.5, 9, sk);                                                       // face
        R(c, 13, 8, 18, 6, wht); P(c, wht, 13, 8, 15, 4, 29, 4, 31, 8);                // hat crown
        R(c, 11, 13, 22, 2.5, blk); R(c, 20, 6, 4, 3, B("#FFD23F"));                    // brim, badge
        if (blink) { R(c, 17.5, 19.5, 3, 1, blk); R(c, 23.5, 19.5, 3, 1, blk); } else { R(c, 18, 18.5, 2, 2.2, blk); R(c, 24, 18.5, 2, 2.2, blk); }
        R(c, 19, 25, 6, 1.2, B("#9A5A4A"));                                             // a knowing smile
        P(c, B("#5A3A22"), 25, 25, 31, 24, 32, 22, 34, 22, 34, 26, 29, 27);             // the pipe
        if (puff) E(c, 34, 20, 2, 1.5, B("#CCE8E0F0"));
        R(c, 19, 29, 6, 3, sk);                                                         // neck
        P(c, B("#6A0F2E"), 6, 62, 8, 36, 16, 31, 28, 31, 36, 36, 38, 62);               // the smoking jacket
        P(c, B("#14070C"), 16, 31, 22, 48, 28, 31, 25, 31, 22, 40, 19, 31);             // lapels
        P(c, wht, 19, 31, 22, 40, 25, 31);                                              // shirt
        R(c, 21, 33, 2, 2, blk);                                                        // a cravat knot
        R(c, 8, 44, 30, 2, B("#33FFD86B"));                                             // the belt's sheen
        return Pixelate(c, 44, 62);
    }

    public LoungeVIP(Canvas scene, double w, double h) {
        this.scene = scene; W = w; H = h;
        // the room: deep purple walls, neon strips, velvet curtains at the sides
        R(scene, 0, 0, W, H, G("#0E0418", "#2A0B3A", 90));
        foreach (var x in new[] { 150.0, 730 }) { var t = R(scene, x, 20, 4, 200, B("#FF5FD2")); t.Effect = new DropShadowEffect { Color = C("#FF5FD2"), BlurRadius = 18, ShadowDepth = 0, Opacity = 1 }; }
        foreach (var x in new[] { 170.0, 710 }) { var t = R(scene, x, 40, 3, 170, B("#00D1C1")); t.Effect = new DropShadowEffect { Color = C("#00D1C1"), BlurRadius = 14, ShadowDepth = 0, Opacity = 0.9 }; }
        for (int side = 0; side < 2; side++)
            for (int k = 0; k < 7; k++) { double x = side == 0 ? k * 18 : W - 126 + k * 18; R(scene, x, 0, 18, H, G(k % 2 == 0 ? "#3A0A22" : "#5A1030", "#1A0410", 0)); }
        // mirror ball spots on the walls (drawn before the booth so they land on the wall)
        var rnd = new Random(69);
        for (int i = 0; i < spots.Length; i++) { spotR[i] = 120 + rnd.NextDouble() * 260; spotA[i] = rnd.NextDouble() * Math.PI * 2; spotY[i] = 30 + rnd.NextDouble() * 140; spots[i] = E(scene, 0, 0, 3 + rnd.NextDouble() * 3, 2.5 + rnd.NextDouble() * 2, Glow(C(i % 3 == 0 ? "#FF9AD5" : i % 3 == 1 ? "#9AF4FF" : "#FFFFFF"), 220)); }
        // the VIP neon and the version under it
        vipSign = new Canvas(); Canvas.SetLeft(vipSign, 0); Canvas.SetTop(vipSign, 0); scene.Children.Add(vipSign);
        vip = new TextBlock(); vip.Text = "VIP"; vip.FontFamily = new FontFamily("Segoe Script, Brush Script MT"); vip.FontSize = 40; vip.FontWeight = FontWeights.Bold; vip.Foreground = B("#FFC2F1");
        vip.Effect = new DropShadowEffect { Color = C("#FF2BD6"), BlurRadius = 22, ShadowDepth = 0, Opacity = 1 }; Canvas.SetLeft(vip, 404); Canvas.SetTop(vip, 22); vipSign.Children.Add(vip);
        ver = new TextBlock(); ver.FontFamily = new FontFamily("Bahnschrift SemiBold, Segoe UI"); ver.FontSize = 13; ver.Foreground = B("#BFFBFF");
        ver.Effect = new DropShadowEffect { Color = C("#00D1C1"), BlurRadius = 12, ShadowDepth = 0, Opacity = 1 }; Canvas.SetTop(ver, 78); vipSign.Children.Add(ver);
        // the mirror ball
        var ball = new Canvas(); Canvas.SetLeft(ball, 250); Canvas.SetTop(ball, 34); scene.Children.Add(ball);
        R(ball, -0.5, -40, 1, 22, B("#666070"));
        E(ball, 0, 0, 18, 18, G("#D8D6E6", "#55526A", 90));
        var fac = new Canvas(); fac.RenderTransform = ballFacets; fac.Clip = new EllipseGeometry(new Point(0, 0), 18, 18); ball.Children.Add(fac);
        for (int i = -4; i <= 4; i++) for (int j = -4; j <= 4; j++) if ((i + j) % 2 == 0) R(fac, i * 4.5 - 2, j * 4.5 - 2, 4, 4, B("#88FFFFFF"));
        // the booth: tufted velvet back, the people, the seat's front with ViBECHECK in gold round it, the table
        var back = new Ellipse(); back.Width = 560; back.Height = 300; back.Fill = G("#8A1A44", "#3A0718", 90); Canvas.SetLeft(back, 160); Canvas.SetTop(back, 118); scene.Children.Add(back);
        for (int row = 0; row < 3; row++) for (int k = -7; k <= 7; k++) { double a = k * 0.19, x = 440 + 250 * Math.Sin(a), y = 150 + row * 26 + 60 * (1 - Math.Cos(a)); E(scene, x, y, 2.2, 2.2, B("#2A0412")); }
        string[] hairs = { "#F2D27A", "#1A1018", "#FF7AC8" }; string[] skins = { "#F2C2A4", "#C98A62", "#F5D3BE" };
        double[] px = { 300, 372, 540 }; double[] pys = { 150, 140, 146 };
        for (int i = 0; i < 3; i++) {
            frames[i] = new BitmapSource[5];
            for (int f = 0; f < 5; f++) frames[i][f] = Hostess(hairs[i], skins[i], f);
            people[i] = new Image(); people[i].Source = frames[i][0]; people[i].Width = 40 * PXS; people[i].Height = 58 * PXS;
            RenderOptions.SetBitmapScalingMode(people[i], BitmapScalingMode.NearestNeighbor);
            Canvas.SetLeft(people[i], px[i] - 20 * PXS); Canvas.SetTop(people[i], pys[i]); scene.Children.Add(people[i]);
        }
        frames[3] = new BitmapSource[3]; for (int f = 0; f < 3; f++) frames[3][f] = Host(f);
        people[3] = new Image(); people[3].Source = frames[3][0]; people[3].Width = 44 * PXS; people[3].Height = 62 * PXS;
        RenderOptions.SetBitmapScalingMode(people[3], BitmapScalingMode.NearestNeighbor);
        Canvas.SetLeft(people[3], 456 - 22 * PXS); Canvas.SetTop(people[3], 128); scene.Children.Add(people[3]);
        for (int i = 0; i < 3; i++) smoke[i] = E(scene, 0, 0, 5, 3, B("#55E8E0F0"));
        // the seat's front: a curved band across the bottom (lowest in the middle, nearest us), gold letters along it
        Func<double, double> top = x => 232 + 26 * (1 - Math.Pow((x - 440) / 275, 2));
        var front = new Polygon(); front.Fill = G("#6A1030", "#2A0412", 90); front.Stroke = B("#C9A24A"); front.StrokeThickness = 2;
        var fp = new PointCollection(); for (double x = 160; x <= 720; x += 10) fp.Add(new Point(x, top(x))); fp.Add(new Point(720, 302)); fp.Add(new Point(160, 302));
        front.Points = fp; scene.Children.Add(front);
        var piping = new Polyline(); var pp = new PointCollection(); for (double x = 166; x <= 714; x += 10) pp.Add(new Point(x, top(x) + 6)); piping.Points = pp; piping.Stroke = B("#55C9A24A"); piping.StrokeThickness = 1; scene.Children.Add(piping);
        string word = "ViBECHECK";
        for (int i = 0; i < word.Length; i++) {
            double x = 440 + (i - 4) * 56, slope = -2 * 26 * (x - 440) / (275.0 * 275.0), ang = Math.Atan(slope) * 180 / Math.PI;
            var t = new TextBlock(); t.Text = word.Substring(i, 1); t.FontFamily = new FontFamily("Arial Black"); t.FontSize = 28; t.Foreground = G("#FFF1B8", "#C9922A", 90);
            t.Effect = new DropShadowEffect { Color = C("#000000"), BlurRadius = 2, ShadowDepth = 1.5, Opacity = 0.9 };
            t.RenderTransform = new RotateTransform(ang, 10, 16); Canvas.SetLeft(t, x - 10); Canvas.SetTop(t, top(x) + 4); scene.Children.Add(t);
        }
        // a little side table on the right: black lacquer, chrome rim, champagne in a bucket, candles
        E(scene, 650, 228, 52, 10, B("#C8C8D4")); E(scene, 650, 227, 50, 9, G("#24202C", "#07050A", 90));
        R(scene, 632, 198, 20, 26, G("#D8D6E6", "#6A6880", 0)); R(scene, 637, 184, 5, 16, B("#1E4A2A")); R(scene, 636, 180, 7, 6, B("#E8C25A"));
        for (int i = 0; i < 3; i++) {
            double cx = 660 + i * 11;
            R(scene, cx, 212 + (i == 1 ? -3 : 0), 4, 14 + (i == 1 ? 3 : 0), B("#F4F1FF"));
            candleGlow[i] = E(scene, cx + 2, 207 + (i == 1 ? -3 : 0), 11, 11, Glow(C("#FFB347"), 160));
            candles[i] = R(scene, cx + 0.5, 203 + (i == 1 ? -3 : 0), 3, 7, B("#FFD27A"));
        }
        SetBanner("ViBECHECK MOD LOADER (VML)");
    }
    public void SetBanner(string text) {
        ver.Text = text;
        var ft = new FormattedText(text, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, new Typeface(ver.FontFamily, FontStyles.Normal, FontWeights.SemiBold, FontStretches.Normal), 13, Brushes.White, 1.0);
        Canvas.SetLeft(ver, W / 2 - ft.WidthIncludingTrailingWhitespace / 2);
    }

    public void Start() { CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) { double t = sw.Elapsed.TotalSeconds; double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t; Frame(t, dt); }

    // which frame each person shows: blinks every 4 s (each at their own moment), an ear twitch, a sip, a wave, the host's puffs
    int FrameFor(int who, double c) {
        if (who == 3) {
            if (Wrap(c - 1.3, 4) < 0.14) return 1;
            foreach (var p in new[] { 3.0, 13.0, 20.0 }) if (c >= p && c < p + 0.9) return 2;
            return 0;
        }
        double off = who * 1.37;
        if (Wrap(c - off, 4) < 0.14) return 1;
        if (who == 0 && c >= 6 && c < 7.4) return 3;
        if (who == 2 && c >= 15 && c < 16.4) return 3;
        if (who == 1 && c >= 10 && c < 11.8) return (int)Math.Floor((c - 10) / 0.3) % 2 == 0 ? 4 : 0;
        if (who == 1 && c >= 19 && c < 19.5) return 2;
        if (who == 2 && c >= 2.2 && c < 2.6) return 2;
        if (who == 0 && c >= 21 && c < 21.4) return 2;
        return 0;
    }

    public void Frame(double t, double dt) {
        double c = Wrap(t, Loop);
        for (int i = 0; i < 4; i++) people[i].Source = frames[i][FrameFor(i, c)];
        // gentle breathing: a pixel of bob, out of step
        for (int i = 0; i < 3; i++) Canvas.SetTop(people[i], new[] { 150.0, 140, 146 }[i] + Math.Round(Math.Sin(2 * Math.PI * (c / 3 + i * 0.3))) * 1);
        ballFacets.Angle = 360 * c / 6;
        for (int i = 0; i < spots.Length; i++) {
            double a = spotA[i] + 2 * Math.PI * c / 12;
            Canvas.SetLeft(spots[i], 440 + spotR[i] * Math.Cos(a)); Canvas.SetTop(spots[i], spotY[i] + 10 * Math.Sin(a * 2));
            spots[i].Opacity = 0.5 + 0.5 * Math.Abs(Math.Sin(a * 1.5));
        }
        // the neon buzzes: two stutters a loop
        double stutter = Math.Max(Pop(c, 9.3, 0.25), Pop(c, 17.8, 0.18));
        vip.Opacity = stutter > 0 && (Hash((int)(c * 30), 7) % 3 == 0) ? 0.25 : 1;
        // smoke rings from the host's pipe after each puff
        for (int i = 0; i < 3; i++) {
            double a = c - new[] { 3.6, 13.6, 20.6 }[i];
            if (a < 0 || a > 2.4) { smoke[i].Visibility = Visibility.Hidden; continue; }
            smoke[i].Visibility = Visibility.Visible; smoke[i].Width = 10 + 14 * a; smoke[i].Height = 6 + 8 * a;
            Canvas.SetLeft(smoke[i], 500 + 10 * a - smoke[i].Width / 2); Canvas.SetTop(smoke[i], 178 - 26 * a); smoke[i].Opacity = 0.7 * (1 - a / 2.4);
        }
        for (int i = 0; i < 3; i++) {
            double f = 0.75 + 0.25 * ((Hash((int)Math.Floor(c * 10), i) % 100) / 100.0);
            candles[i].Opacity = f; candleGlow[i].Opacity = 0.6 + 0.4 * f;
        }
    }
}
'@
}

$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="VML bunny" Width="896" Height="919" MinWidth="460" MinHeight="470" WindowStartupLocation="CenterScreen"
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
        <Canvas.Background><SolidColorBrush Color="#0E0418"/></Canvas.Background>
      </Canvas>
      <Canvas x:Name="Logo" Grid.Row="0"/>
      <TextBlock x:Name="Presents" Grid.Row="0" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,6,0,0" FontSize="13" FontStyle="Italic" FontWeight="SemiBold" Foreground="#FFC2F1" Text="madvillainwill presents"/>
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
$icon = Join-Path $Root 'tools\launcher\vibecheck_bunny.ico'   # its own icon (tools\make_loader_icons.py)
if (-not (Test-Path -LiteralPath $icon)) { $icon = Join-Path $Root 'tools\launcher\vibecheck.ico' }
if (Test-Path -LiteralPath $icon) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$icon) } catch { } }

$VmlName = 'bunny'
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
. (Join-Path $PSScriptRoot 'VML.Panel.ps1')

# ---- the attract screen ----
$fx = New-Object LoungeVIP $ui.Scene, 880, 300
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
    $fx.Frame($(if ($SceneAt) { [double]$SceneAt } else { 15.0 }), 0)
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
    for ($i = 0; $i -lt [LoungeVIP]::Loop * $fps; $i++) {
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
