<#
.SYNOPSIS
  The vibecheck mod installer as a sunny cartoon platformer (the Bunny look): our pink bunny hops under nine
  floating blocks, each bump knocks a letter up into the ViBECHECK logo, then the loader's name and version slide in
  on a banner. Square window, easy to read: section tabs, a checkbox per mod, a dropdown for its version, settings
  as dropdowns.
  Same jobs and back end as every loader: Mod-Menu.ps1's non-interactive modes, so every install still goes through
  Deploy-Mod.ps1 / Restore-Vanilla.ps1 with backups, records and checks.
  Engine: scripts\VML.Core.ps1, menu: scripts\VML.Panel.ps1, tune: scripts\music_bunny.mp3 if you have one, else
  tools\make_retro_tune.py --style retro.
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

# The Bunny look's scene: a sunny cartoon platformer, 24 s, repeating exactly. Our pink bunny (the VML icon's)
# runs in and hops under nine floating blocks; each bump knocks a letter out, and it spins up into the ViBECHECK
# logo with a sparkle. With the word complete the logo bounces, confetti pops and the loader's name and version
# slide in on a banner; the bunny hops back and hangs out. Then the letters drop back into their blocks, the banner
# slides away and the bunny runs off, back where it came in. Everything is a function of the time in the loop.
if (-not ('BunnyHop' -as [type])) {
    $refs = @([Windows.Window].Assembly.Location, [Windows.Media.Brush].Assembly.Location, [Windows.DependencyObject].Assembly.Location, [System.Xaml.XamlSchemaContext].Assembly.Location)
    Add-Type -ReferencedAssemblies $refs -IgnoreWarnings -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Shapes;
public class BunnyHop {
    public const double Loop = 24;
    const double GY = 252, BY = 98, BS = 44, LY = 56, LS = 62, BLS = 0.46, JH = 52, PX = 3;
    const string Txt = "ViBECHECK";
    Canvas scene; double W, H;
    TranslateTransform farMove = new TranslateTransform(), nearMove = new TranslateTransform(), cloudMove = new TranslateTransform();
    double[] xb = new double[9], slotX = new double[9], slotY = new double[9], hitT = new double[9];
    TranslateTransform[] blockMove = new TranslateTransform[9]; Rectangle[] blockFace = new Rectangle[9];
    Canvas[] letters = new Canvas[9]; ScaleTransform[] lScale = new ScaleTransform[9]; RotateTransform[] lRot = new RotateTransform[9]; TranslateTransform[] lMove = new TranslateTransform[9];
    Polygon[] sparks = new Polygon[9]; ScaleTransform[] sparkScale = new ScaleTransform[9];
    Rectangle[] confetti = new Rectangle[18]; RotateTransform[] confRot = new RotateTransform[18];
    Canvas bunny; Canvas[] frames = new Canvas[5]; ScaleTransform bunnyFlip; Ellipse bunnyShadow;
    Canvas banner; Rectangle bannerBox; TextBlock bannerText; double bannerW = 360, bannerH = 32;
    Brush fullFace, emptyFace;
    Stopwatch sw = Stopwatch.StartNew(); double last = -1;

    static Color C(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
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

    // our bunny, 16 x 20 pixels, facing right: K outline, P pink, D shade, W white, E eye, R inner ear, N nose
    static readonly string[] Head = {
        "...KK....KK.....", "..KPPK..KPPK....", "..KPRK..KPRK....", "..KPRK..KPRK....", "..KPRK..KPRK....", "..KPPK..KPPK....",
        "...KPPKKPPK.....", "..KPPPPPPPPK....", ".KPPPPPPPPPPK...", ".KPPPPPPPEWPPK..", ".KPPPPPPPEEPPK..", ".KDPPPPWWWWPNK..",
        "..KDPPWWWWWPK...", "...KKPPPPPKK...." };
    static readonly string[] BlinkRows = { ".KPPPPPPPPPPPK..", ".KPPPPPPPKKPPK.." };
    static readonly string[] BodyIdle = { "..KPPWWWWPPK....", ".KPPWWWWWWPPK...", "WKPPWWWWWWPPK...", "..KPPWWWWPPK....", "..KPPKKKKPPK....", "..KKK....KKK...." };
    static readonly string[] BodyRun1 = { "..KPPWWWWPPK....", ".KPPWWWWWWPPK...", "WKPPWWWWWWPPK...", "..KPPWWWWPPK....", "...KPPK.KPPK....", "..KKK....KKK...." };
    static readonly string[] BodyRun2 = { "..KPPWWWWPPK....", ".KPPWWWWWWPPK...", "WKPPWWWWWWPPK...", "..KPPWWWWPPK....", ".KPPK.....KPPK..", "KKK........KKK.." };
    static readonly string[] BodyJump = { "..KPPWWWWPPK....", ".KPPWWWWWWPPKK..", "WKPPWWWWWWPPKPK.", "..KPPWWWWPPKKK..", "...KKPPPPKK.....", "....KKK.KKK....." };
    Canvas Sprite(string[] head, string[] body, bool blink) {
        var map = new Dictionary<char, Brush> { {'K', B("#2A1650")}, {'P', B("#FF6CCB")}, {'D', B("#E0479F")}, {'W', B("#FFFFFF")}, {'E', B("#1A1026")}, {'R', B("#FFB3E6")}, {'N', B("#FF2E7A")} };
        var rows = new List<string>(head);
        if (blink) { rows[9] = BlinkRows[0]; rows[10] = BlinkRows[1]; }
        rows.AddRange(body);
        var c = new Canvas();
        for (int y = 0; y < rows.Count; y++) {
            string row = rows[y];
            for (int x = 0; x < row.Length; x++) { Brush b; if (!map.TryGetValue(row[x], out b)) continue; Rect(c, x * PX, y * PX, PX + 0.02, PX + 0.02, b); }
        }
        c.Width = 16 * PX; c.Height = rows.Count * PX;
        return c;
    }

    public BunnyHop(Canvas scene, double w, double h) {
        this.scene = scene; W = w; H = h;
        // the sky: bright blue down to a candy-pink horizon
        var sky = new LinearGradientBrush(); sky.StartPoint = new Point(0, 0); sky.EndPoint = new Point(0, 1);
        sky.GradientStops.Add(new GradientStop(C("#4FB8FF"), 0)); sky.GradientStops.Add(new GradientStop(C("#9EDCFF"), 0.55)); sky.GradientStops.Add(new GradientStop(C("#FFE0F2"), 1));
        Rect(scene, 0, 0, W, GY, sky);
        // far hills, clouds, near hills: each a strip twice the width that slides and wraps (they move a whole strip per loop)
        var far = new Canvas(); far.RenderTransform = farMove; scene.Children.Add(far);
        var clouds = new Canvas(); clouds.RenderTransform = cloudMove; scene.Children.Add(clouds);
        var near = new Canvas(); near.RenderTransform = nearMove; scene.Children.Add(near);
        for (int copy = 0; copy < 2; copy++) {
            double o = copy * W;
            foreach (var hx in new[] { 40.0, 250, 470, 690 }) { Oval(far, o + hx, GY + 20, 150, 78, B("#A6E6BC")); Oval(far, o + hx + 20, GY + 32, 110, 54, B("#93DDAD")); }
            foreach (var cl in new[] { new[] { 70.0, 150, 1 }, new[] { 300.0, 30, 0.8 }, new[] { 520.0, 168, 1.1 }, new[] { 740.0, 46, 0.9 } }) Cloud(clouds, o + cl[0], cl[1], cl[2]);
            foreach (var hx in new[] { 140.0, 400, 640, 860 }) { Oval(near, o + hx, GY + 26, 175, 62, B("#4ECB76")); Oval(near, o + hx - 30, GY + 30, 120, 40, B("#43BC69")); }
        }
        // the ground: a grass lip with tufts, chequered dirt, a few flowers and carrot tops
        Rect(scene, 0, GY, W, H - GY, B("#B57A4B"));
        for (double y = GY + 14, r = 0; y < H; y += 12, r++) for (double x = (r % 2) * 12; x < W; x += 24) Rect(scene, x, y, 12, 12, B("#A66C41"));
        Rect(scene, 0, GY, W, 14, B("#5AD06E")); Rect(scene, 0, GY, W, 3, B("#2F9E57")); Rect(scene, 0, GY + 14, W, 2, B("#7A4B2A"));
        for (double x = 8; x < W; x += 37) { var t = new Polygon(); t.Fill = B("#2F9E57"); t.Points = new PointCollection { new Point(x, GY), new Point(x + 4, GY - 7), new Point(x + 8, GY) }; scene.Children.Add(t); }
        foreach (var fx in new[] { 60.0, 230, 395, 585, 812 }) { Rect(scene, fx, GY - 6, 2, 6, B("#2F9E57")); Oval(scene, fx + 1, GY - 8, 4, 4, B(fx % 2 == 0 ? "#FFD23F" : "#FF6CCB")); Oval(scene, fx + 1, GY - 8, 1.5, 1.5, B("#FFFFFF")); }
        foreach (var cx in new[] { 300.0, 690 }) { Rect(scene, cx - 5, GY - 7, 3, 7, B("#3FBF5A")); Rect(scene, cx, GY - 9, 3, 9, B("#3FBF5A")); Rect(scene, cx + 5, GY - 6, 3, 6, B("#3FBF5A")); Rect(scene, cx - 4, GY + 2, 13, 4, B("#FF9A2E")); }
        // the blocks, with the letters sitting in them
        fullFace = new LinearGradientBrush(C("#C29BFF"), C("#8A55F0"), 90); fullFace.Freeze();
        emptyFace = B("#5A3B96");
        for (int i = 0; i < 9; i++) {
            xb[i] = 112 + i * 82;
            hitT[i] = 1.0 + i * 1.2;
            var blk = new Canvas(); blockMove[i] = new TranslateTransform(); blk.RenderTransform = blockMove[i];
            var face = new Rectangle(); face.Width = BS; face.Height = BS; face.RadiusX = face.RadiusY = 7; face.Stroke = B("#2A1650"); face.StrokeThickness = 2.5; face.Fill = fullFace;
            blk.Children.Add(face); blockFace[i] = face;
            Rect(blk, 6, 5, BS - 20, 4, B("#66FFFFFF")); Rect(blk, 6, 5, 4, BS - 20, B("#44FFFFFF"));
            foreach (var p in new[] { new[] { 5.0, BS - 9 }, new[] { BS - 9, 5.0 }, new[] { BS - 9, BS - 9 } }) Oval(blk, p[0] + 2, p[1] + 2, 1.8, 1.8, B("#2A1650"));
            Canvas.SetLeft(blk, xb[i] - BS / 2); Canvas.SetTop(blk, BY); scene.Children.Add(blk);
        }
        // the bunny and its shadow
        bunnyShadow = Oval(scene, 0, 0, 20, 4, B("#552A1650"));
        bunny = new Canvas(); bunnyFlip = new ScaleTransform(1, 1, 8 * PX, 0); bunny.RenderTransform = bunnyFlip;
        frames[0] = Sprite(Head, BodyIdle, false); frames[1] = Sprite(Head, BodyIdle, true); frames[2] = Sprite(Head, BodyRun1, false); frames[3] = Sprite(Head, BodyRun2, false); frames[4] = Sprite(Head, BodyJump, false);
        foreach (var f in frames) bunny.Children.Add(f);
        scene.Children.Add(bunny);
        // the letters: one chunky candy letter each, laid out once for the logo; the same letter sits in its block
        var tf = new Typeface(new FontFamily("Arial Black"), FontStyles.Normal, FontWeights.Black, FontStretches.Normal);
        Func<string, FormattedText> F = s => new FormattedText(s, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, tf, LS, Brushes.White, 1.0);
        double total = F(Txt).WidthIncludingTrailingWhitespace + 8 * 3, x0 = W / 2 - total / 2, capMid = 0;
        var geos = new Geometry[9];
        for (int i = 0; i < 9; i++) { geos[i] = F(Txt.Substring(i, 1)).BuildGeometry(new Point(0, 0)); if (i != 1) capMid += (geos[i].Bounds.Top + geos[i].Bounds.Bottom) / 2 / 8; }
        var candy = new LinearGradientBrush(); candy.StartPoint = new Point(0, 0); candy.EndPoint = new Point(0, 1);
        candy.GradientStops.Add(new GradientStop(C("#FFF27A"), 0)); candy.GradientStops.Add(new GradientStop(C("#FFB347"), 0.45)); candy.GradientStops.Add(new GradientStop(C("#FF6CCB"), 1)); candy.Freeze();
        for (int i = 0; i < 9; i++) {
            double prefix = F(Txt.Substring(0, i)).WidthIncludingTrailingWhitespace + i * 3;
            var bb = geos[i].Bounds; double cx = (bb.Left + bb.Right) / 2, cy = (bb.Top + bb.Bottom) / 2;
            slotX[i] = x0 + prefix + cx; slotY[i] = LY + (cy - capMid);
            var lc = new Canvas();
            var shadow = new Path(); shadow.Data = geos[i]; shadow.Fill = B("#992A1650"); shadow.RenderTransform = new TranslateTransform(3, 4); lc.Children.Add(shadow);
            var body = new Path(); body.Data = geos[i]; body.Fill = candy; body.Stroke = B("#2A1650"); body.StrokeThickness = 4; body.StrokeLineJoin = PenLineJoin.Round; lc.Children.Add(body);
            lScale[i] = new ScaleTransform(1, 1); lRot[i] = new RotateTransform(0); lMove[i] = new TranslateTransform();
            var tg = new TransformGroup(); tg.Children.Add(new TranslateTransform(-cx, -cy)); tg.Children.Add(lScale[i]); tg.Children.Add(lRot[i]); tg.Children.Add(lMove[i]);
            lc.RenderTransform = tg; scene.Children.Add(lc); letters[i] = lc;
            sparks[i] = Star(16, 3, 4, B("#FFFFFF")); sparkScale[i] = new ScaleTransform(0, 0); sparks[i].RenderTransform = sparkScale[i]; scene.Children.Add(sparks[i]);
        }
        string[] cc = { "#FF6CCB", "#FFD23F", "#00D1C1", "#A66BFF", "#FFFFFF", "#FF9A2E" };
        for (int i = 0; i < confetti.Length; i++) { var r = new Rectangle(); r.Width = 6; r.Height = 9; r.Fill = B(cc[i % cc.Length]); confRot[i] = new RotateTransform(0, 3, 4.5); r.RenderTransform = confRot[i]; scene.Children.Add(r); confetti[i] = r; }
        // the name-and-version banner
        banner = new Canvas();
        bannerBox = new Rectangle(); bannerBox.RadiusX = bannerBox.RadiusY = 10; bannerBox.Fill = B("#F02A1650"); bannerBox.Stroke = B("#FFD23F"); bannerBox.StrokeThickness = 2.5; banner.Children.Add(bannerBox);
        bannerText = new TextBlock(); bannerText.FontFamily = new FontFamily("Bahnschrift SemiBold, Segoe UI"); bannerText.FontWeight = FontWeights.SemiBold; bannerText.FontSize = 16; bannerText.Foreground = B("#FFFFFF");
        Canvas.SetLeft(bannerText, 18); Canvas.SetTop(bannerText, 6); banner.Children.Add(bannerText);
        scene.Children.Add(banner);
        SetBanner("ViBECHECK MOD LOADER (VML)");
    }
    void Cloud(Canvas into, double x, double y, double k) {
        var shade = B("#D8EEFF"); var white = B("#FFFFFF");
        Oval(into, x + 34 * k, y + 16 * k, 46 * k, 13 * k, shade);
        Oval(into, x + 16 * k, y + 8 * k, 18 * k, 14 * k, white); Oval(into, x + 38 * k, y, 22 * k, 20 * k, white); Oval(into, x + 60 * k, y + 8 * k, 18 * k, 13 * k, white);
        Oval(into, x + 36 * k, y + 12 * k, 40 * k, 10 * k, white);
    }
    public void SetBanner(string text) {
        bannerText.Text = text;
        var ft = new FormattedText(text, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, new Typeface(bannerText.FontFamily, FontStyles.Normal, FontWeights.SemiBold, FontStretches.Normal), 16, Brushes.White, 1.0);
        bannerW = ft.WidthIncludingTrailingWhitespace + 36; bannerH = 32;
        bannerBox.Width = bannerW; bannerBox.Height = bannerH;
    }

    public void Start() { CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) { double t = sw.Elapsed.TotalSeconds; double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t; Frame(t, dt); }

    // where the bunny is: x, how high it's hopping, which way it faces, and whether it's running
    void BunnyAt(double c, out double x, out double up, out int face, out bool running) {
        up = 0; face = 1; running = true;
        if (c < hitT[0]) x = -40 + (xb[0] + 40) * c / hitT[0];
        else if (c < hitT[8]) { int k = (int)Math.Floor((c - hitT[0]) / 1.2); double f = (c - hitT[k]) / 1.2; x = xb[k] + (xb[k + 1] - xb[k]) * f; }
        else if (c < 12) x = xb[8] + (940 - xb[8]) * (c - hitT[8]) / (12 - hitT[8]);
        else if (c < 14) { x = 940; face = -1; }
        else if (c < 15.2) { x = 940 - 300 * Ease((c - 14) / 1.2); face = -1; }
        else if (c < 20.4) { x = 640; face = -1; running = false; }
        else { x = 640 - 680 * (c - 20.4) / 3.6; face = -1; }
        for (int k = 0; k < 9; k++) { double f = (c - (hitT[k] - 0.25)) / 0.5; if (f >= 0 && f <= 1) { up = JH * 4 * f * (1 - f); } }   // the hop under each block
        foreach (var hop in new[] { 16.4, 17.0 }) { double f = (c - hop) / 0.4; if (f >= 0 && f <= 1) up = 24 * 4 * f * (1 - f); }   // two happy hops by the banner
    }

    public void Frame(double t, double dt) {
        double c = Wrap(t, Loop);
        farMove.X = -Wrap(c * W / Loop, W); cloudMove.X = -Wrap(c * 2 * W / Loop, W); nearMove.X = -Wrap(c * 2 * W / Loop, W);
        // the bunny
        double bx, up; int face; bool running; BunnyAt(c, out bx, out up, out face, out running);
        int fr = up > 0.5 ? 4 : running ? 2 + (int)Math.Floor(c / 0.1) % 2 : (Wrap(c, 3) < 0.15 ? 1 : 0);
        for (int i = 0; i < 5; i++) frames[i].Visibility = i == fr ? Visibility.Visible : Visibility.Hidden;
        bunnyFlip.ScaleX = face;
        Canvas.SetLeft(bunny, bx - 8 * PX); Canvas.SetTop(bunny, GY - 20 * PX - up);
        double sh = 1 - 0.5 * up / JH; bunnyShadow.Width = 40 * sh; Canvas.SetLeft(bunnyShadow, bx - 20 * sh); Canvas.SetTop(bunnyShadow, GY - 3);
        // the letters and their blocks
        double fallStart = 21.3;
        for (int i = 0; i < 9; i++) {
            double hit = hitT[i], land = hit + 0.95, fall = fallStart + i * 0.12, back = fall + 0.55;
            blockMove[i].Y = -7 * (Pop(c, hit, 0.2) + Pop(c, back, 0.2));
            bool full = c < hit || c >= back;
            blockFace[i].Fill = full ? fullFace : emptyFace;
            double bxc = xb[i], byc = BY + BS / 2 + blockMove[i].Y, x, y, s, rot = 0;
            if (c < hit || c >= back) { x = bxc; y = byc; s = BLS; }
            else if (c < hit + 0.25) { double f = Ease((c - hit) / 0.25); x = bxc; y = byc - 34 * f; s = BLS + 0.14 * f; }
            else if (c < land) {
                double f = Ease((c - hit - 0.25) / 0.7);
                x = bxc + (slotX[i] - bxc) * f; y = (byc - 34) + (slotY[i] - (byc - 34)) * f - 46 * Math.Sin(Math.PI * f); s = BLS + 0.14 + (1 - BLS - 0.14) * f; rot = 360 * f;
            } else if (c < fall) {
                x = slotX[i]; y = slotY[i] - 2.5 * (1 + Math.Sin(2 * Math.PI * (c / 2 - i / 9.0))) - 14 * Pop(c, 11.6 + i * 0.06, 0.35); s = 1;
            } else {
                double f = (c - fall) / 0.55;
                x = slotX[i] + (bxc - slotX[i]) * Ease(f); y = slotY[i] + (byc - slotY[i]) * f * f - 22 * Math.Sin(Math.PI * f); s = 1 + (BLS - 1) * f; rot = -360 * Ease(f);
            }
            lMove[i].X = x; lMove[i].Y = y; lScale[i].ScaleX = lScale[i].ScaleY = s; lRot[i].Angle = rot;
            double sp = Pop(c, land, 0.35);
            sparkScale[i].ScaleX = sparkScale[i].ScaleY = 1.2 * sp; Canvas.SetLeft(sparks[i], slotX[i] + 18); Canvas.SetTop(sparks[i], slotY[i] - 20);
            sparks[i].Visibility = sp > 0 ? Visibility.Visible : Visibility.Hidden;
        }
        // confetti when the word is complete
        for (int i = 0; i < confetti.Length; i++) {
            double a = c - 11.6;
            if (a < 0 || a > 1.4) { confetti[i].Visibility = Visibility.Hidden; continue; }
            double ang = 2 * Math.PI * i / confetti.Length + 0.2, v = 150 + (i * 37) % 90;
            Canvas.SetLeft(confetti[i], W / 2 + Math.Cos(ang) * v * a * 1.6); Canvas.SetTop(confetti[i], LY + Math.Sin(ang) * v * a * 0.7 + 260 * a * a);
            confRot[i].Angle = 540 * a * (i % 2 == 0 ? 1 : -1); confetti[i].Opacity = Clamp((1.4 - a) / 0.4); confetti[i].Visibility = Visibility.Visible;
        }
        // the banner slides in under the blocks, holds, then slides off the other side
        double bxl;
        if (c < 12.4 || c > 21.4) { banner.Visibility = Visibility.Hidden; return; }
        if (c < 13.0) bxl = (W + 10) + ((W - bannerW) / 2 - (W + 10)) * OutBack((c - 12.4) / 0.6);
        else if (c < 20.9) bxl = (W - bannerW) / 2;
        else { double f = (c - 20.9) / 0.5; bxl = (W - bannerW) / 2 + (-bannerW - 10 - (W - bannerW) / 2) * f * f; }
        Canvas.SetLeft(banner, bxl); Canvas.SetTop(banner, 156); banner.Visibility = Visibility.Visible;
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
        <Canvas.Background><SolidColorBrush Color="#9EDCFF"/></Canvas.Background>
      </Canvas>
      <Canvas x:Name="Logo" Grid.Row="0"/>
      <TextBlock x:Name="Presents" Grid.Row="0" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,6,0,0" FontSize="13" FontStyle="Italic" FontWeight="SemiBold" Foreground="#3B1F6B" Text="madvillainwill presents"/>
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
$fx = New-Object BunnyHop $ui.Scene, 880, 300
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
    for ($i = 0; $i -lt [BunnyHop]::Loop * $fps; $i++) {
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
$win.Add_ContentRendered({ $fx.Start(); Initialize-Music (Join-Path $PSScriptRoot 'retro_tune.wav') 'retro'; Load-Data })
[void]$win.ShowDialog()
Wait-MusicFade
