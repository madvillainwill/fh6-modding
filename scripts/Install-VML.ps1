<#
.SYNOPSIS
  VML, the vibecheck mod loader, dressed as a classic cracktro / trainer: a borderless skinned window with its own
  title strip, copper bars swinging behind the logo, CRT scanlines over the lot, an 8-bit tandem drift up top (two
  R34s sliding through a sunset, tyre smoke and all, a banner plane and a beach buggy now and then), a bobbing pixel logo, a sine scroller along the bottom and a chiptune on loop (M mutes it). Same jobs as the normal
  window (Install-Gui.ps1), same back end: Mod-Menu.ps1's non-interactive modes (-ListJson / -PlanJson /
  -ApplySelection / -Fix / -RemoveAll / -Set*), so every install still goes through Deploy-Mod.ps1 and
  Restore-Vanilla.ps1 with backups, records and checks.
  Keys: Up/Down pick a row, Space/Enter switch a mod on or off (or step a setting), Left/Right pick the
  version or the setting's value, A apply, F fix, X remove all, P profile, R refresh, T text menu,
  N VML-Seasons (the clean window with the seasons), M music, L log, C credits, Esc quit. Drag the top to move it.
  The tune (the same one every installer window plays) is built by tools\make_retro_tune.py --style glitch into
  scripts\retro_glitch.wav (gitignored) on first launch.
  The engine (Mod-Menu runs, data, settings, music, tests) is shared with the other looks: scripts\VML.Core.ps1.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI); words come from
  Mod-Menu.ps1's text table, translated through scripts\lang.
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-VML.ps1
#>
[CmdletBinding()]
param(
    [string]$ConfigPath,
    [string]$ModsPath,
    [string]$SelfTestPng,      # render the window with live data to this PNG and exit (no clicks, no installs, no music)
    [string]$ToastTest,        # with -SelfTestPng: show the done card ('ok' / 'fail')
    [switch]$ConfirmTest,      # with -SelfTestPng: show the confirm card with a sample plan
    [switch]$BusyTest,         # with -SelfTestPng: show the checking-mods screen (with the disable-music button)
    [string]$GifOut,           # render a seamlessly looping 16 s GIF of the header animation with ffmpeg and exit (no window, no music)
    [string]$TestKeys          # dummy-folder test: run off screen, press these keys ('Down,Space,A,Return'; 'Wait' = a beat), print the log, close
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Xaml

$Root = Split-Path $PSScriptRoot -Parent
$Menu = Join-Path $PSScriptRoot 'Mod-Menu.ps1'
$Pass = ''
if ($ConfigPath) { $Pass += " -ConfigPath `"$ConfigPath`"" }
if ($ModsPath) { $Pass += " -ModsPath `"$ModsPath`"" }

# The demo effects run every frame, so they live in C#: a PowerShell handler at 60 fps would eat a core.
# Stars drift left in three layers, raster bars swing behind the logo (front/back by their phase), the logo's
# letters bob one after the other with their rows colour-cycling, and the scroller rides a sine wave.
if (-not ('RetroFx' -as [type])) {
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
public class RetroFx {
    Canvas stars, bars, scroll;
    double W, barMid, barAmp, scrollH;
    Rectangle[] starR; double[] sx, sv;
    Rectangle[] barR;
    List<FrameworkElement> letters = new List<FrameworkElement>();
    SolidColorBrush[] rowBrush = new SolidColorBrush[7];
    Color[] palette;
    List<TextBlock> chars = new List<TextBlock>();
    List<double> charX = new List<double>();
    List<SolidColorBrush> charBrush = new List<SolidColorBrush>();
    double textW, scrollX, last = -1;
    Stopwatch sw = Stopwatch.StartNew();
    public double ScrollSpeed = 115;

    // 5x7 pixel font, rows top to bottom; anything missing draws as a gap
    static Dictionary<char, string> Font = new Dictionary<char, string> {
        {'A', ".###.|#...#|#...#|#####|#...#|#...#|#...#"}, {'B', "####.|#...#|#...#|####.|#...#|#...#|####."},
        {'C', ".###.|#...#|#....|#....|#....|#...#|.###."}, {'D', "####.|#...#|#...#|#...#|#...#|#...#|####."},
        {'E', "#####|#....|#....|####.|#....|#....|#####"}, {'H', "#...#|#...#|#...#|#####|#...#|#...#|#...#"},
        {'I', ".###.|..#..|..#..|..#..|..#..|..#..|.###."}, {'K', "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#"},
        {'L', "#....|#....|#....|#....|#....|#....|#####"}, {'M', "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#"},
        {'O', ".###.|#...#|#...#|#...#|#...#|#...#|.###."}, {'R', "####.|#...#|#...#|####.|#.#..|#..#.|#...#"},
        {'U', "#...#|#...#|#...#|#...#|#...#|#...#|.###."}, {'V', "#...#|#...#|#...#|#...#|#...#|.#.#.|..#.."},
        {'i', "..#..|.....|.##..|..#..|..#..|..#..|.###."}, {'v', ".....|.....|#...#|#...#|#...#|.#.#.|..#.."},
        {'0', ".###.|#...#|#..##|#.#.#|##..#|#...#|.###."}, {'1', "..#..|.##..|..#..|..#..|..#..|..#..|.###."},
        {'2', ".###.|#...#|....#|...#.|..#..|.#...|#####"}, {'3', "#####|...#.|..#..|...#.|....#|#...#|.###."},
        {'4', "...#.|..##.|.#.#.|#..#.|#####|...#.|...#."}, {'5', "#####|#....|####.|....#|....#|#...#|.###."},
        {'6', "..##.|.#...|#....|####.|#...#|#...#|.###."}, {'7', "#####|....#|...#.|..#..|.#...|.#...|.#..."},
        {'8', ".###.|#...#|#...#|.###.|#...#|#...#|.###."}, {'9', ".###.|#...#|#...#|.####|....#|...#.|.##.."},
        {'.', ".....|.....|.....|.....|.....|.##..|.##.."}, {'(', "...#.|..#..|.#...|.#...|.#...|..#..|...#."},
        {')', ".#...|..#..|...#.|...#.|...#.|..#..|.#..."},
        {'a', ".....|.....|.###.|....#|.####|#...#|.####"}, {'b', "#....|#....|####.|#...#|#...#|#...#|####."},
        {'d', "....#|....#|.####|#...#|#...#|#...#|.####"}, {'e', ".....|.....|.###.|#...#|#####|#....|.###."},
        {'l', ".##..|..#..|..#..|..#..|..#..|..#..|.###."}, {'m', ".....|.....|##.#.|#.#.#|#.#.#|#.#.#|#.#.#"},
        {'n', ".....|.....|####.|#...#|#...#|#...#|#...#"}, {'p', ".....|.....|####.|#...#|####.|#....|#...."},
        {'r', ".....|.....|#.##.|##..#|#....|#....|#...."}, {'s', ".....|.....|.####|#....|.###.|....#|####."},
        {'t', ".#...|.#...|####.|.#...|.#...|.#..#|..##."}, {'u', ".....|.....|#...#|#...#|#...#|#..##|.##.#"},
        {'w', ".....|.....|#...#|#...#|#.#.#|#.#.#|.#.#."}
    };

    static Color C(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
    static Color Lerp(Color a, Color b, double f) {
        return Color.FromRgb((byte)(a.R + (b.R - a.R) * f), (byte)(a.G + (b.G - a.G) * f), (byte)(a.B + (b.B - a.B) * f));
    }
    Color Cycle(double pos) { return Cycle(palette, pos); }
    static Color Cycle(Color[] pal, double pos) {
        pos = pos - Math.Floor(pos);
        double p = pos * pal.Length; int i = (int)p;
        return Lerp(pal[i % pal.Length], pal[(i + 1) % pal.Length], p - i);
    }
    // the scroller's colours: the sweep through the headline on the club site
    static readonly Color[] sweep = { C("#4D8BFF"), C("#9B5CFF"), C("#FF4FD8"), C("#2FE6D0") };

    public RetroFx(Canvas stars, Canvas bars, Canvas scroll, double w, double h, double barMid, double barAmp) {
        this.stars = stars; this.bars = bars; this.scroll = scroll; W = w; this.barMid = barMid; this.barAmp = barAmp;
        palette = new Color[] { C("#FFFFFF"), C("#FF8AE8"), C("#FF2BD6"), C("#A66BFF"), C("#00D1C1"), C("#A66BFF"), C("#FF2BD6"), C("#FF8AE8") };
        for (int r = 0; r < 7; r++) rowBrush[r] = new SolidColorBrush(palette[r]);
        var rnd = new Random(7);
        int n = 150;
        starR = new Rectangle[n]; sx = new double[n]; sv = new double[n];
        double[] speed = { 14, 38, 95 }; string[] col = { "#4A4F58", "#9AA0A8", "#FFFFFF" };
        for (int i = 0; i < n; i++) {
            int layer = i % 3;
            var r = new Rectangle();
            r.Width = layer == 2 ? 2 : 1; r.Height = r.Width;
            r.Fill = new SolidColorBrush(C(col[layer]));
            sx[i] = rnd.NextDouble() * W; sv[i] = speed[layer] * (0.8 + rnd.NextDouble() * 0.4);
            Canvas.SetTop(r, Math.Floor(rnd.NextDouble() * h)); Canvas.SetLeft(r, Math.Floor(sx[i]));
            stars.Children.Add(r); starR[i] = r;
        }
        string[] bc = { "#FF2BD6", "#A66BFF", "#00D1C1", "#FF2BD6", "#A66BFF", "#00D1C1" };
        barR = new Rectangle[bc.Length];
        for (int i = 0; i < bc.Length; i++) {
            var g = new LinearGradientBrush(); g.StartPoint = new Point(0, 0); g.EndPoint = new Point(0, 1);
            Color c = C(bc[i]);
            g.GradientStops.Add(new GradientStop(Color.FromArgb(0, c.R, c.G, c.B), 0));
            g.GradientStops.Add(new GradientStop(c, 0.3));
            g.GradientStops.Add(new GradientStop(Lerp(c, Colors.White, 0.75), 0.5));
            g.GradientStops.Add(new GradientStop(c, 0.7));
            g.GradientStops.Add(new GradientStop(Color.FromArgb(0, c.R, c.G, c.B), 1));
            var r = new Rectangle(); r.Width = W; r.Height = 14; r.Fill = g;
            bars.Children.Add(r); barR[i] = r;
        }
    }

    // pixel text into a canvas: one small canvas per letter (so the logo's letters can bob), a dark shadow under
    // each pixel; animated = the rows take the colour-cycling brushes, else one fixed brush. Returns the width.
    public double DrawPixelText(Canvas into, string text, double px, double x0, double y0, bool animated, Brush fixedBrush, Brush shadow) {
        double x = x0;
        foreach (char ch in text) {
            string g;
            if (!Font.TryGetValue(ch, out g)) { x += px * 4; continue; }
            var lc = new Canvas(); lc.RenderTransform = new TranslateTransform();
            string[] rows = g.Split('|');
            for (int pass = 0; pass < 2; pass++) {
                for (int ry = 0; ry < 7; ry++) {
                    for (int rx = 0; rx < 5; rx++) {
                        if (rows[ry][rx] != '#') continue;
                        var r = new Rectangle(); r.Width = px; r.Height = px;
                        if (pass == 0) {
                            if (shadow == null) continue;
                            r.Fill = shadow; Canvas.SetLeft(r, rx * px + Math.Max(1, px * 0.3)); Canvas.SetTop(r, ry * px + Math.Max(1, px * 0.3));
                        } else {
                            r.Fill = animated ? (Brush)rowBrush[ry] : fixedBrush; Canvas.SetLeft(r, rx * px); Canvas.SetTop(r, ry * px);
                        }
                        lc.Children.Add(r);
                    }
                }
            }
            Canvas.SetLeft(lc, x); Canvas.SetTop(lc, y0);
            into.Children.Add(lc);
            if (animated) letters.Add(lc);
            x += px * 6;
        }
        return x - x0 - px;
    }
    public static double PixelWidth(string text, double px) {
        double w = 0;
        foreach (char ch in text) w += Font.ContainsKey(ch) ? px * 6 : px * 4;
        return w - px;
    }
    public void ClearLogo(Canvas logo) { logo.Children.Clear(); letters.Clear(); wavy.Clear(); }
    List<FrameworkElement> wavy = new List<FrameworkElement>();
    // pixel text whose letters ride a small travelling wave (one colour, no palette cycling)
    public double DrawWavyText(Canvas into, string text, double px, double x0, double y0, Brush fill, Brush shadow) {
        int before = into.Children.Count;
        double w = DrawPixelText(into, text, px, x0, y0, false, fill, shadow);
        for (int i = before; i < into.Children.Count; i++) wavy.Add((FrameworkElement)into.Children[i]);
        return w;
    }

    public void SetScroll(string text, double size) {
        scroll.Children.Clear(); chars.Clear(); charX.Clear(); charBrush.Clear();
        scrollH = scroll.Height;
        var tf = new Typeface(new FontFamily("Consolas"), FontStyles.Normal, FontWeights.Bold, FontStretches.Normal);
        double x = 0;
        foreach (char ch in text) {
            var tb = new TextBlock(); tb.Text = ch.ToString(); tb.FontFamily = tf.FontFamily; tb.FontWeight = FontWeights.Bold; tb.FontSize = size;
            var b = new SolidColorBrush(Colors.White); tb.Foreground = b;
            TextOptions.SetTextRenderingMode(tb, TextRenderingMode.Aliased);
            tb.Visibility = Visibility.Collapsed;
            var ft = new FormattedText(ch.ToString(), CultureInfo.InvariantCulture, FlowDirection.LeftToRight, tf, size, Brushes.White, 1.0);
            chars.Add(tb); charX.Add(x); charBrush.Add(b);
            x += ft.WidthIncludingTrailingWhitespace;
            scroll.Children.Add(tb);
        }
        textW = x; scrollX = W;
    }
    public void SetScrollPos(double x) { scrollX = x; }

    public void Start() { CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) {
        double t = sw.Elapsed.TotalSeconds;
        double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t;
        Frame(t, dt);
    }

    public void Frame(double t, double dt) {
        for (int i = 0; i < starR.Length; i++) {
            sx[i] -= sv[i] * dt; if (sx[i] < 0) sx[i] += W;
            Canvas.SetLeft(starR[i], Math.Floor(sx[i]));
        }
        for (int i = 0; i < barR.Length; i++) {
            double ph = t * 1.6 - i * 0.42;
            Canvas.SetTop(barR[i], Math.Round(barMid + Math.Sin(ph) * barAmp - 7));
            Panel.SetZIndex(barR[i], (int)(Math.Cos(ph) * 100));
            barR[i].Opacity = 0.35 + 0.4 * (Math.Cos(ph) + 1) / 2;
        }
        for (int i = 0; i < letters.Count; i++) ((TranslateTransform)letters[i].RenderTransform).Y = Math.Round(Math.Sin(t * 2.7489 + i * 0.55) * 5);   // 7 bobs every 16 s
        for (int i = 0; i < wavy.Count; i++) ((TranslateTransform)wavy[i].RenderTransform).Y = Math.Round(Math.Sin(t * 3.5343 - i * 0.6) * 2);   // 9 waves every 16 s
        for (int r = 0; r < 7; r++) rowBrush[r].Color = Cycle(r / 14.0 + t * 0.25);   // a lap every 4 s
        if (chars.Count == 0) return;
        scrollX -= ScrollSpeed * dt;
        if (scrollX < -textW) scrollX = W;
        for (int i = 0; i < chars.Count; i++) {
            double x = scrollX + charX[i];
            var tb = chars[i];
            if (x < -40 || x > W + 4) { if (tb.Visibility != Visibility.Collapsed) tb.Visibility = Visibility.Collapsed; continue; }
            tb.Visibility = Visibility.Visible;
            Canvas.SetLeft(tb, Math.Round(x));
            Canvas.SetTop(tb, Math.Round((scrollH - 26) / 2 + Math.Sin(x * 0.018 + t * 3.2) * 7));
            charBrush[i].Color = Cycle(sweep, x / 700.0 - t * 0.125);   // two laps every 16 s
        }
    }
}
'@
}

# The header scene: an 8-bit tandem drift at sunset. Everything sits on a 3-pixel grid like an old console:
# banded sky, a striped sun, mountains and palms sliding past at their own speeds, a guardrail and a road rushing
# by, and two R34-style coupes (our own pixel drawing from tools\make_drift_sprites.py, a ViBECHECK box sticker
# on the doors) sliding sideways in tandem, wheels spinning, bodies rolling, tyre smoke pouring off the rears.
if (-not ('RetroDrift' -as [type])) {
    $refs = @([Windows.Window].Assembly.Location, [Windows.Media.Brush].Assembly.Location, [Windows.DependencyObject].Assembly.Location, [System.Xaml.XamlSchemaContext].Assembly.Location)
    Add-Type -ReferencedAssemblies $refs -IgnoreWarnings -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Shapes;
using System.Windows.Media.Imaging;
public class RetroDrift {
    const double P = 3;                        // one "console pixel"
    Canvas scene; double W, H, horizon;
    Rectangle[] sunRows; double[] sunRowY;
    Rectangle[] stars; double[] starPhase;
    Polygon far1, near1; double mountW;
    Canvas palms, rail, dashes; double palmGap = 230, postGap = 48, dashGap = 66;
    Car[] cars;
    double last = -1;
    Stopwatch sw = Stopwatch.StartNew();
    double roadTop, groundTop;
    // the banner plane: drifts across the sky behind the mountains every 15-25 s, always left to right (against the cars)
    string BannerText = "vibecheckcarclub.net";
    Canvas planeLayer, planeSprite, planeProp, banner; Line rope;
    Rectangle[] cloth; TextBlock[] letters; double[] letterX;
    double planeNext = 4, planeDir = 1, planeY = 96, bannerW, planeSpeed = 95;   // slow and always left to right: a far layer drifting with the scenery
    Random planeRnd = new Random(77);
    // the beach and its buggy: every 6-18 s a baja buggy blasts along the sand behind the rail, either way
    Canvas buggy, sandSpecks; double buggyNext = 3, buggyStart = -1, buggyDir = 1, sandY;
    Rectangle[] dust; double[] dustAge, dustX, dustY; double dustClock;
    Random buggyRnd = new Random(55);

    class Car {
        public Canvas Body; public Canvas[] WheelA = new Canvas[2], WheelB = new Canvas[2];
        public TranslateTransform Move; public RotateTransform Roll;
        public double BaseX, Phase; public int Z;
        public Rectangle[] Smoke; public double[] Age, X, Y, Vx, Vy, Size; public double Clock; public long Tick = long.MinValue;
        public double RearX = 150, RearY = 51; public int Lane;
        // picture cars turn like a box: the side squeezes while the rear (or the nose) widens
        public Canvas Side; public ScaleTransform SideScale; public Image Rear, Front; public double W0, H0, RearW, FrontW;
        public RotateTransform[] Spin;   // the picture's two wheels, turning
    }

    static string[] CarSide = {
        "................................................................",
        "................................................................",
        "................................................................",
        "................................................................",
        "...........................KKKKKKKKKKKKKKKKK..................KK",
        ".........................KKGGGGGGHGBGGGGGGHGKK.....KKKKKKKKKKKLK",
        ".......................KKHGGGGGGGGHBGGGGGGGHGGKK.......K....K.KK",
        ".....................KKBGGGGGGGGGGGBGGGGGGGGGGGGKKKK...K....K...",
        ".............KKKKKKKKKBBBBBBBBBBBBBBBKBBBBBBBBBBBBBBKKKBKKKKBKK.",
        "...KKKKKKKKKKLLLLLLLLKLLLLLLLLLLLLLLLKLLLLLLLLLLLLLLLLLLLLBBBRRK",
        ".KKBBBBBBBBKKKKBBBBBBKBBBBBBBBBBBBBBBKBBBBBBBBBBBBKKKKBBBBBBBRRK",
        ".KYYYBBBBBK....KBBBBBKBBBBBBBBBBBBBBBKBBBBBBBBBBBK....KBBBBBBBBK",
        ".KBBBBBBBK......KBBBBKBBBBBBBBBBBBBBBKBBBBBBBBBBK......KBBBBBBBK",
        ".KDDDDDDDK......KDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDK......KDDDDDDDK",
        ".KKKKKKKKK......KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK......KKKKKKKK.",
        "................................................................"
    };
    static string[] WheelA = {
        "...TTT...",
        ".TTTTTTT.",
        ".TwWWwWT.",
        "TTwwWWWTT",
        "TTWWhwwTT",
        "TTwwwWWTT",
        ".TwWwwWT.",
        ".TTTTTTT.",
        "...TTT..."
    };
    static string[] WheelB = {
        "...TTT...",
        ".TTTTTTT.",
        ".TWwwWwT.",
        "TTWWwwwTT",
        "TTwwhWWTT",
        "TTWWWwwTT",
        ".TWwWWwT.",
        ".TTTTTTT.",
        "...TTT..."
    };
    static string[] Plane = {
        "KK..................",
        "KRK.................",
        "KRRK.........KKK....",
        "KRRRK.......KCCCK...",
        "KWWWWKKKKKKKWCCCWKKY",
        "KWWWWWWWWWWWWWWWWWKY",
        ".KRRRRRRRRRRRRRRRK.Y",
        "..KKKKKRRRRRRRKKK...",
        ".......KKKKKKKK....."
    };
    static string[] Buggy = {
        ".....KKKKKKKK.........",
        "....K.......KK........",
        "...K...WW.....K.......",
        "..K....WW......K......",
        ".KOOOOOOOOOOOOOOK.....",
        "KOOOOOOOOOOOOOOOOKKK..",
        "KOOOOOOOOOOOOOOOOOOOK.",
        ".KKTTTKKKKKKKKTTTKKK..",
        "..TTTTT......TTTTT....",
        "..TTHTT......TTHTT....",
        "..TTTTT......TTTTT....",
        "...TTT........TTT....."
    };
    static string[] Palm = {
        "...PP.....PP...",
        ".PPPPP..PPPPP..",
        "PP..PPPPPP..PP.",
        "P....PPPP....PP",
        ".....PPPP......",
        "......PP.......",
        "......PP.......",
        ".....PP........",
        ".....PP........",
        "....PP.........",
        "....PP.........",
        "....PP.........",
        "...PP..........",
        "...PP..........",
        "...PP..........",
        "..PPPP........."
    };

    static Color C(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
    static SolidColorBrush B(string hex) { var b = new SolidColorBrush(C(hex)); b.Freeze(); return b; }
    static double Snap(double v) { return Math.Round(v / P) * P; }
    Rectangle Rect(Canvas into, double x, double y, double w, double h, Brush b) {
        var r = new Rectangle(); r.Width = w; r.Height = h; r.Fill = b; Canvas.SetLeft(r, x); Canvas.SetTop(r, y); into.Children.Add(r); return r;
    }
    static Canvas Sprite(string[] rows, Dictionary<char, Brush> map, double px) {
        var c = new Canvas();
        for (int y = 0; y < rows.Length; y++) for (int x = 0; x < rows[y].Length; x++) {
            Brush b; if (!map.TryGetValue(rows[y][x], out b)) continue;
            var r = new Rectangle(); r.Width = px; r.Height = px; r.Fill = b; Canvas.SetLeft(r, x * px); Canvas.SetTop(r, y * px); c.Children.Add(r);
        }
        return c;
    }

    public RetroDrift(Canvas scene, double w, double h, double horizon) : this(scene, w, h, horizon, null) { }
    // photos = blue side, rear, front, then silver side, rear, front (tools\make_drift_cars.py); null = our drawn cars
    public RetroDrift(Canvas scene, double w, double h, double horizon, BitmapSource[] photos) {
        this.scene = scene; W = w; H = h; this.horizon = horizon;
        groundTop = horizon; roadTop = Snap(h - 46);
        RenderOptions.SetEdgeMode(scene, EdgeMode.Aliased);
        // sky in flat bands, darkest at the top
        string[] bands = { "#140A30", "#1E0C44", "#2C0F58", "#43146C", "#64187A", "#8E1F7C", "#BC2E72", "#E2456A", "#F86A58", "#FC9C50" };
        double[] cuts = { 0, 0.22, 0.38, 0.5, 0.6, 0.69, 0.77, 0.84, 0.9, 0.95, 1.0 };
        for (int i = 0; i < bands.Length; i++) {
            double y0 = Snap(horizon * cuts[i]), y1 = Snap(horizon * cuts[i + 1]);
            Rect(scene, 0, y0, W, y1 - y0, B(bands[i]));
        }
        var rnd = new Random(34);
        stars = new Rectangle[18]; starPhase = new double[18];
        for (int i = 0; i < stars.Length; i++) {
            stars[i] = Rect(scene, Snap(rnd.NextDouble() * W), Snap(rnd.NextDouble() * horizon * 0.4), P, P, Brushes.White);
            starPhase[i] = rnd.NextDouble() * 6.28;
        }
        // the sun: one bar per pixel row, yellow at the top to magenta at the horizon; the low rows blink into stripes
        string[] sunCols = { "#FCE4A0", "#FCD078", "#FCB858", "#FC9C48", "#FC7848", "#F85868", "#E83C84", "#D02898" };
        double r = 31 * P, cx = W / 2;
        int nRows = (int)(r / P);
        sunRows = new Rectangle[nRows]; sunRowY = new double[nRows];
        for (int i = 0; i < nRows; i++) {
            double y = horizon - r + i * P, dy = (horizon - y) - P / 2;
            double half = Snap(Math.Sqrt(Math.Max(0, r * r - dy * dy)));
            sunRows[i] = Rect(scene, cx - half, y, half * 2, P, B(sunCols[Math.Min(sunCols.Length - 1, i * sunCols.Length / nRows)]));
            sunRowY[i] = i / (double)nRows;
        }
        BuildPlane();
        // stepped mountains (periodic, so they can slide forever)
        mountW = W;
        far1 = Range(rnd, 13, C("#3A1458")); near1 = Range(rnd, 8, C("#24093C"));
        // the verge between the horizon and the road, then palms, the guardrail and the road
        Rect(scene, 0, groundTop, W, roadTop - groundTop, B("#1E0A30"));
        // a strip of sunset beach along the horizon, sand ripples drifting past, and the buggy's lane on it
        sandY = groundTop + 12;
        Rect(scene, 0, groundTop, W, 12, B("#C97A58"));
        Rect(scene, 0, groundTop, W, P, B("#F2A878"));
        Rect(scene, 0, groundTop + 12, W, P, B("#7A3A4C"));
        sandSpecks = new Canvas(); scene.Children.Add(sandSpecks);
        var specks = B("#A85E4C");
        for (double x = -120; x < W + 240; x += 40) Rect(sandSpecks, Snap(x + (x * 7 % 23)), groundTop + 5 + ((int)x % 3) * 2, 6, 2, specks);
        sandSpecks.RenderTransform = new TranslateTransform();
        dust = new Rectangle[18]; dustAge = new double[18]; dustX = new double[18]; dustY = new double[18];
        var dustBrush = B("#F0B890");
        for (int i = 0; i < dust.Length; i++) { dust[i] = Rect(scene, 0, 0, 2, 2, dustBrush); dust[i].Opacity = 0; dustAge[i] = 9; }
        buggy = Sprite(Buggy, new Dictionary<char, Brush> { {'K', B("#0A0A14")}, {'O', B("#FC8C2C")}, {'W', B("#F4F4F8")}, {'T', B("#141418")}, {'H', B("#9AA0A8")} }, 2);
        buggy.RenderTransform = new ScaleTransform(1, 1, 22, 0);
        buggy.Visibility = Visibility.Hidden;
        scene.Children.Add(buggy);
        palms = new Canvas(); scene.Children.Add(palms);
        var palmMap = new Dictionary<char, Brush> { { 'P', B("#0E0418") } };
        for (double x = -palmGap; x < W + palmGap * 2; x += palmGap) {
            var p = Sprite(Palm, palmMap, P * 1.34);
            Canvas.SetLeft(p, Snap(x)); Canvas.SetTop(p, roadTop - 8 - Palm.Length * P * 1.34); palms.Children.Add(p);
        }
        palms.RenderTransform = new TranslateTransform();
        rail = new Canvas(); scene.Children.Add(rail);
        Rect(scene, 0, roadTop - 9, W, P, B("#B8B0C8"));          // the rail itself
        for (double x = -postGap; x < W + postGap * 2; x += postGap) {
            Rect(rail, Snap(x), roadTop - 12, P * 2, 12, B("#E8E2F0"));
            Rect(rail, Snap(x), roadTop - 12, P * 2, P, B("#E40058"));
        }
        rail.RenderTransform = new TranslateTransform();
        Rect(scene, 0, roadTop, W, H - roadTop, B("#2E2A40"));
        Rect(scene, 0, roadTop, W, P, B("#5C566E"));
        Rect(scene, 0, H - P * 2, W, P * 2, B("#221E30"));
        dashes = new Canvas(); scene.Children.Add(dashes);
        for (double x = -dashGap; x < W + dashGap * 2; x += dashGap) Rect(dashes, Snap(x), Snap(roadTop + 22), 30, P, B("#E8E2F0"));
        dashes.RenderTransform = new TranslateTransform();
        // the two cars: blue leads, gunmetal chases, both sliding
        cars = new Car[2];
        if (photos != null && photos.Length == 6) {
            cars[0] = MakePhotoCar(photos[0], photos[1], photos[2], 250, 0.0, 30, "ViBECHECK", -45);
            cars[1] = MakePhotoCar(photos[3], photos[4], photos[5], 560, 1.1, 10, "MODLOADER", 0);
        } else {
            cars[0] = MakeCar("#2B5BD7", "#6E9BFF", "#1A3A9A", 250, 0.0, 30, "ViBECHECK");
            cars[1] = MakeCar("#5A5F6A", "#8E949F", "#3A3E46", 560, 1.9, 10, "MODLOADER");
        }
        // a tandem in two lanes: the lead in the near lane, the chase in the far lane (smaller, higher, behind)
        var chase = cars[1];
        double cw = chase.Body.Width > 0 ? chase.Body.Width : 64 * P, ch = chase.Body.Height > 0 ? chase.Body.Height : 16 * P;
        ((TransformGroup)chase.Body.RenderTransform).Children.Insert(0, new ScaleTransform(0.86, 0.86, cw / 2, ch));
        Canvas.SetTop(chase.Body, Canvas.GetTop(chase.Body) - 15);
        chase.Lane = 1;
        cars[1].BaseX = cars[0].BaseX; Canvas.SetLeft(cars[1].Body, Canvas.GetLeft(cars[0].Body));
    }
    void BuildPlane() {
        planeLayer = new Canvas(); planeLayer.Visibility = Visibility.Hidden;
        scene.Children.Add(planeLayer);
        double pp = 2;   // the plane is drawn at 2-pixel blocks: small and far away
        var map = new Dictionary<char, Brush> { {'K', B("#0A0A14")}, {'R', B("#E8344A")}, {'W', B("#F4F4F8")}, {'C', B("#7FC8F8")} };
        planeSprite = Sprite(Plane, map, pp);
        // the propeller column on its own, so it can blink (blur)
        planeProp = Sprite(Plane, new Dictionary<char, Brush> { {'Y', B("#FCD848")} }, pp);
        planeSprite.Children.Add(planeProp);
        planeSprite.RenderTransform = new ScaleTransform(1, 1, 20, 0);
        rope = new Line(); rope.Stroke = B("#2A1838"); rope.StrokeThickness = 1;
        banner = new Canvas();
        BuildBanner();
        planeLayer.Children.Add(rope); planeLayer.Children.Add(banner); planeLayer.Children.Add(planeSprite);
    }
    public void SetBannerText(string text) { BannerText = text; BuildBanner(); }
    // the banner: thin cloth strips that ride a travelling wave, the letters riding with them
    void BuildBanner() {
        banner.Children.Clear();
        double charW = 7, pad = 6, h = 13;
        bannerW = BannerText.Length * charW + pad * 2;
        int strips = (int)Math.Ceiling(bannerW / 3);
        cloth = new Rectangle[strips];
        var clothBrush = B("#F4EEDC"); var hem = B("#C9BFA6");
        for (int i = 0; i < strips; i++) {
            var r = new Rectangle(); r.Width = 3.2; r.Height = h; r.Fill = clothBrush; r.Stroke = null;
            Canvas.SetLeft(r, i * 3); banner.Children.Add(r); cloth[i] = r;
        }
        letters = new TextBlock[BannerText.Length]; letterX = new double[BannerText.Length];
        for (int i = 0; i < BannerText.Length; i++) {
            var tb = new TextBlock(); tb.Text = BannerText[i].ToString(); tb.FontFamily = new FontFamily("Consolas"); tb.FontWeight = FontWeights.Bold;
            tb.FontSize = 11; tb.Foreground = B("#E40058");
            TextOptions.SetTextRenderingMode(tb, TextRenderingMode.Aliased);
            letterX[i] = pad + i * charW; Canvas.SetLeft(tb, letterX[i]); banner.Children.Add(tb); letters[i] = tb;
        }
    }
    public void SetBuggyStart(double t) { buggyNext = t; }
    void FrameBuggy(double t, double dt) {
        ((TranslateTransform)sandSpecks.RenderTransform).X = Snap(Wrap(t * 120, 40));
        if (buggyStart < 0 && t >= buggyNext) { buggyStart = t; buggyDir = buggyRnd.NextDouble() < 0.5 ? 1 : -1; }
        double bw = 44;   // 22 columns at 2
        if (buggyStart >= 0) {
            double run = (t - buggyStart) * 640;
            if (run > W + bw * 2) { buggyStart = -1; buggyNext = t + 6 + buggyRnd.NextDouble() * 12; buggy.Visibility = Visibility.Hidden; }
            else {
                double x = buggyDir > 0 ? -bw + run : W - run;
                double hop = ((int)(t * 15) % 3 == 0) ? -1.5 : 0;   // bouncing over the sand
                buggy.Visibility = Visibility.Visible;
                ((ScaleTransform)buggy.RenderTransform).ScaleX = buggyDir;
                Canvas.SetLeft(buggy, Math.Round(x)); Canvas.SetTop(buggy, sandY - 24 + hop);
                // a spray of sand off the back wheel
                dustClock += dt;
                while (dustClock > 0.012) {
                    dustClock -= 0.012;
                    for (int i = 0; i < dust.Length; i++) if (dustAge[i] > 0.5) {
                        dustAge[i] = 0; dustX[i] = x + (buggyDir > 0 ? 4 : bw - 4); dustY[i] = sandY - 4; break;
                    }
                }
            }
        }
        for (int i = 0; i < dust.Length; i++) {
            dustAge[i] += dt;
            if (dustAge[i] > 0.5) { dust[i].Opacity = 0; continue; }
            double a = dustAge[i], sz = 2 + a * 10;
            dust[i].Width = sz; dust[i].Height = sz;
            Canvas.SetLeft(dust[i], Math.Round(dustX[i] - buggyDir * a * 60 - sz / 2)); Canvas.SetTop(dust[i], Math.Round(dustY[i] - a * 14 - sz / 2));
            dust[i].Opacity = 0.8 * (1 - a / 0.5);
        }
    }
    // start the next pass at time t (the GIF uses it so the plane is in shot)
    public void SetPlaneStart(double t) { planeNext = t; }
    // for a looping clip: start at t and take exactly this long to cross (so it's off screen at both ends)
    public void SetPlaneCrossing(double t, double seconds) { planeNext = t; planeSpeed = (W + 40 + 26 + bannerW + 20) / seconds; }
    double planeStart = -1;
    void FramePlane(double t) {
        if (planeStart < 0 && t >= planeNext) { planeStart = t; }
        if (planeStart < 0) { planeLayer.Visibility = Visibility.Hidden; return; }
        double planeW = 40, ropeLen = 26, span = planeW + ropeLen + bannerW;
        double run = (t - planeStart) * planeSpeed;
        if (run > W + span + 20) {
            // done: next one in 15-25 s, the other way, at the other height
            planeStart = -1; planeNext = t + 15 + planeRnd.NextDouble() * 10;
            planeY = (planeY > 97) ? 96 : 102;   // just under the logo, above the palm tops
            planeLayer.Visibility = Visibility.Hidden; return;
        }
        planeLayer.Visibility = Visibility.Visible;
        double bob = Math.Round(Math.Sin(t * 3.1416) * 1.5);
        double y = planeY + bob;
        double nose, tail, bLead;
        var flip = (ScaleTransform)planeSprite.RenderTransform;
        if (planeDir > 0) {               // flying right: plane in front, banner trailing to the left
            nose = -span + run + span; tail = nose - planeW;
            flip.ScaleX = 1; Canvas.SetLeft(planeSprite, Snap2(tail)); bLead = tail - ropeLen;
            Canvas.SetLeft(banner, Snap2(bLead - bannerW));
        } else {                          // flying left: flipped, banner trailing to the right
            nose = W + span - run - span; tail = nose + planeW;
            flip.ScaleX = -1; Canvas.SetLeft(planeSprite, Snap2(nose)); bLead = tail + ropeLen;
            Canvas.SetLeft(banner, Snap2(bLead));
        }
        Canvas.SetTop(planeSprite, y);
        planeProp.Visibility = ((int)(t * 30) % 2 == 0) ? Visibility.Visible : Visibility.Hidden;
        rope.X1 = tail; rope.Y1 = y + 9; rope.X2 = bLead; rope.Y2 = y + 10 + Wave(t, 0);
        Canvas.SetTop(banner, y + 4);
        // the wave starts at the rope end and grows towards the loose end
        for (int i = 0; i < cloth.Length; i++) {
            double d = (planeDir > 0) ? (bannerW - i * 3) : i * 3;   // distance from the rope end
            Canvas.SetTop(cloth[i], Math.Round(Wave(t, d)));
        }
        for (int i = 0; i < letters.Length; i++) {
            double d = (planeDir > 0) ? (bannerW - letterX[i] - 3) : letterX[i] + 3;
            Canvas.SetTop(letters[i], Math.Round(Wave(t, d)) - 1);
        }
    }
    double Wave(double t, double d) { return Math.Sin(t * 9.0321 - d * 0.09) * (1 + 3 * d / bannerW); }   // 23 waves every 16 s
    static double Snap2(double v) { return Math.Round(v / 2) * 2; }
    // every runCycle seconds the pair floors it off the left edge, then rolls back in from the right
    double runCycle = 11;   // short: most people won't keep the window open long
    public void SetRunCycle(double seconds) { runCycle = seconds; }
    double RunOffset(double t) {
        double c = t % runCycle; if (c < 0) c += runCycle;
        double enter = 1.8, exit = 1.6, gone = 0.7, far = W + 500;
        if (c < enter) { double f = c / enter; return Math.Pow(1 - f, 3) * (W + 300); }          // easing in from the right
        if (c < runCycle - exit - gone) return 0;                                                 // the tandem
        if (c < runCycle - gone) { double f = (c - (runCycle - exit - gone)) / exit; return -f * f * far; }   // flooring it
        return -far;                                                                              // gone, smoke clearing
    }
    Car MakeCar(string body, string light, string shade, double baseX, double phase, int z, string text) {
        var car = new Car(); car.BaseX = baseX; car.Phase = phase; car.Z = z;
        var map = new Dictionary<char, Brush> {
            {'K', B("#08080E")}, {'B', B(body)}, {'L', B(light)}, {'D', B(shade)}, {'S', B("#141418")},
            {'G', B("#12162A")}, {'H', B("#6F8FC8")}, {'Y', B("#FCF0B0")}, {'R', B("#FF2E2E")}
        };
        car.Body = Sprite(CarSide, map, P);
        // the ViBECHECK sticker on the doors: a red box with white leaning letters
        var sticker = Sticker(text, 7.5);
        Canvas.SetLeft(sticker, 23 * P); Canvas.SetTop(sticker, 10 * P - 1);
        car.Body.Children.Add(sticker);
        var wmap = new Dictionary<char, Brush> { {'T', B("#101014")}, {'W', B("#C8CDD6")}, {'w', B("#5E6470")}, {'h', B("#2A2C34")} };
        double[] wx = { 13, 52 };
        for (int i = 0; i < 2; i++) {
            car.WheelA[i] = Sprite(WheelA, wmap, P); car.WheelB[i] = Sprite(WheelB, wmap, P);
            foreach (var wcv in new[] { car.WheelA[i], car.WheelB[i] }) {
                Canvas.SetLeft(wcv, (wx[i] - 4) * P); Canvas.SetTop(wcv, (14.6 - 4) * P);
                car.Body.Children.Add(wcv);
            }
        }
        car.Move = new TranslateTransform(); car.Roll = new RotateTransform(0, 52 * P, 15 * P);
        var tg = new TransformGroup(); tg.Children.Add(car.Roll); tg.Children.Add(car.Move);
        car.Body.RenderTransform = tg;
        Canvas.SetLeft(car.Body, Snap(baseX)); Canvas.SetTop(car.Body, Snap(H - 15.2 * P - 9 * P));
        Panel.SetZIndex(car.Body, z);
        scene.Children.Add(car.Body);
        AddSmoke(car, z);
        return car;
    }
    void AddSmoke(Car car, int z) {
        int n = 48;
        car.Smoke = new Rectangle[n]; car.Age = new double[n]; car.X = new double[n]; car.Y = new double[n]; car.Vx = new double[n]; car.Vy = new double[n]; car.Size = new double[n];
        var smokeBrush = B("#ECE6F4");
        for (int i = 0; i < n; i++) {
            car.Smoke[i] = Rect(scene, 0, 0, P, P, smokeBrush); car.Smoke[i].Opacity = 0; car.Age[i] = 9;
            Panel.SetZIndex(car.Smoke[i], z + 5);
        }
    }

    // ---- the picture cars: an old kart racer's trick done smoothly. The car turns like a box: as it swings into
    // the slide the side view squeezes and the rear view grows on its end (the nose on a flick the other way) ----
    static Image Pic(BitmapSource b) {
        var im = new Image(); im.Source = b; im.Width = b.PixelWidth; im.Height = b.PixelHeight; im.Stretch = Stretch.Fill;
        RenderOptions.SetBitmapScalingMode(im, BitmapScalingMode.NearestNeighbor);
        return im;
    }
    // the red box sticker; angle -45 = rising from the nose to the tail (the cars face left)
    static Border Sticker(string text, double size) {
        var sticker = new Border(); sticker.Background = B("#E21B2A"); sticker.Padding = new Thickness(2, 0, 2, 0);
        var tb = new TextBlock(); tb.Text = text; tb.FontFamily = new FontFamily("Arial Black"); tb.FontStyle = FontStyles.Italic;
        tb.FontSize = size; tb.Foreground = Brushes.White; tb.Margin = new Thickness(0, -1, 0, 0);
        TextOptions.SetTextRenderingMode(tb, TextRenderingMode.Grayscale);
        sticker.Child = tb;
        return sticker;
    }
    Canvas SideWithSticker(BitmapSource side, string text, double angle) {
        var c = new Canvas(); c.Width = side.PixelWidth; c.Height = side.PixelHeight;
        c.Children.Add(Pic(side));
        // like real vinyl: only on the paint. The car's own outline masks it and the wheels are cut out
        // (wheel centres from the 183x52 side pictures: about 20% and 78% along, 77% down, radius a quarter of the height)
        double W1 = side.PixelWidth, H1 = side.PixelHeight, wr = H1 * 0.25;
        var vinyl = new Canvas(); vinyl.Width = W1; vinyl.Height = H1;
        var mask = new ImageBrush(side); mask.Stretch = Stretch.Fill;
        mask.ViewportUnits = BrushMappingMode.Absolute; mask.Viewport = new Rect(0, 0, W1, H1);   // pinned to the car, not to the stickers' own box
        vinyl.OpacityMask = mask;
        var wheels = new GeometryGroup();
        wheels.Children.Add(new EllipseGeometry(new Point(W1 * 0.205, H1 * 0.77), wr, wr));
        wheels.Children.Add(new EllipseGeometry(new Point(W1 * 0.779, H1 * 0.77), wr, wr));
        vinyl.Clip = new CombinedGeometry(GeometryCombineMode.Exclude, new RectangleGeometry(new Rect(0, 0, W1, H1)), wheels);
        c.Children.Add(vinyl);
        var sticker = Sticker(text, 7);
        sticker.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));
        double sw = sticker.DesiredSize.Width, sh = sticker.DesiredSize.Height;
        if (angle != 0) {
            // a long diagonal band: from just behind the front wheel up through the trunk lid
            double x0 = side.PixelWidth * 0.31, y0 = side.PixelHeight * 0.84, x1 = side.PixelWidth * 0.87, y1 = side.PixelHeight * 0.40;
            double len = Math.Sqrt((x1 - x0) * (x1 - x0) + (y1 - y0) * (y1 - y0)), deg = Math.Atan2(y1 - y0, x1 - x0) * 180 / Math.PI;
            sticker = Sticker(text, 9);   // a slim band: the letters stretch along it rather than growing tall
            sticker.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));
            sw = sticker.DesiredSize.Width; sh = sticker.DesiredSize.Height;
            sticker.RenderTransformOrigin = new Point(0.5, 0.5);
            var tgS = new TransformGroup(); tgS.Children.Add(new ScaleTransform((len - 4) / sw, 1)); tgS.Children.Add(new RotateTransform(deg));
            sticker.RenderTransform = tgS;
            Canvas.SetLeft(sticker, (x0 + x1) / 2 - sw / 2); Canvas.SetTop(sticker, (y0 + y1) / 2 - sh / 2);
            // "car club" in script, straight across the front door (the glass in these pictures is see-through, so it stays on paint)
            var script = new Canvas();
            for (int k = 0; k < 5; k++) {
                var cc = new TextBlock(); cc.Text = "car club"; cc.FontFamily = new FontFamily("Segoe Script"); cc.FontWeight = FontWeights.Bold;
                cc.FontSize = 9; cc.Foreground = (k < 4) ? (Brush)B("#0A0A14") : Brushes.White;
                TextOptions.SetTextRenderingMode(cc, TextRenderingMode.Grayscale);
                double[] ox = { -1, 1, 0, 0, 0 }, oy = { 0, 0, -1, 1, 0 };
                Canvas.SetLeft(cc, ox[k]); Canvas.SetTop(cc, oy[k]); script.Children.Add(cc);
            }
            var probe = (TextBlock)script.Children[4];
            probe.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));
            Canvas.SetLeft(script, W1 * 0.37 - probe.DesiredSize.Width / 2); Canvas.SetTop(script, H1 * 0.53 - probe.DesiredSize.Height / 2);   // front door paint, under the window line and clear of the band
            vinyl.Children.Add(sticker); vinyl.Children.Add(script);
            return c;
        } else {
            Canvas.SetLeft(sticker, side.PixelWidth * 0.39); Canvas.SetTop(sticker, side.PixelHeight * 0.52);
        }
        vinyl.Children.Add(sticker);
        return c;
    }
    Car MakePhotoCar(BitmapSource side, BitmapSource rear, BitmapSource front, double baseX, double phase, int z, string text, double angle) {
        var car = new Car(); car.BaseX = baseX; car.Phase = phase; car.Z = z;
        car.W0 = side.PixelWidth; car.H0 = side.PixelHeight;
        car.RearW = rear.PixelWidth * car.H0 / rear.PixelHeight; car.FrontW = front.PixelWidth * car.H0 / front.PixelHeight;
        car.Body = new Canvas(); car.Body.Width = car.W0; car.Body.Height = car.H0;
        car.Front = Pic(front); car.Front.Height = car.H0; car.Front.Width = car.FrontW; car.Front.Stretch = Stretch.Fill;
        car.Rear = Pic(rear); car.Rear.Height = car.H0; car.Rear.Width = car.RearW; car.Rear.Stretch = Stretch.Fill;
        car.Side = SideWithSticker(side, text, angle); car.SideScale = new ScaleTransform(1, 1); car.Side.RenderTransform = car.SideScale;
        // the wheels turn: each is a disc cut from the picture (same spot), spun round its hub, over the still one
        car.Spin = new RotateTransform[2];
        double[] hub = { 0.205, 0.779 }; double wr = car.H0 * 0.235;
        for (int i = 0; i < 2; i++) {
            var disc = new Ellipse(); disc.Width = disc.Height = wr * 2;
            var ib = new ImageBrush(side); ib.ViewboxUnits = BrushMappingMode.Absolute; ib.Stretch = Stretch.Fill;
            ib.Viewbox = new Rect(side.PixelWidth * hub[i] - wr * side.PixelWidth / car.W0, side.PixelHeight * 0.77 - wr * side.PixelHeight / car.H0, 2 * wr * side.PixelWidth / car.W0, 2 * wr * side.PixelHeight / car.H0);
            disc.Fill = ib; RenderOptions.SetBitmapScalingMode(disc, BitmapScalingMode.NearestNeighbor);
            car.Spin[i] = new RotateTransform(0, wr, wr); disc.RenderTransform = car.Spin[i];
            Canvas.SetLeft(disc, car.W0 * hub[i] - wr); Canvas.SetTop(disc, car.H0 * 0.77 - wr);
            car.Side.Children.Insert(1, disc);
        }
        car.Body.Children.Add(car.Front); car.Body.Children.Add(car.Rear); car.Body.Children.Add(car.Side);
        car.RearX = car.W0 * 0.8; car.RearY = car.H0 - 2;
        car.Move = new TranslateTransform(); car.Roll = new RotateTransform(0, car.W0 / 2, car.H0);
        var tg = new TransformGroup(); tg.Children.Add(car.Roll); tg.Children.Add(car.Move);
        car.Body.RenderTransform = tg;
        Canvas.SetLeft(car.Body, Snap(baseX)); Canvas.SetTop(car.Body, H - car.H0 - 5);
        Panel.SetZIndex(car.Body, z);
        scene.Children.Add(car.Body);
        AddSmoke(car, z);
        Turn(car, 0);
        return car;
    }
    // lay a picture car out at a yaw (degrees): + swings the rear out towards us, - shows the nose
    static void Turn(Car car, double yaw) {
        double r = yaw * Math.PI / 180, c = Math.Abs(Math.Cos(r)), sn = Math.Abs(Math.Sin(r));
        double sideW = car.W0 * c, endW = (yaw >= 0 ? car.RearW : car.FrontW) * sn;
        double overlap = Math.Min(6, endW * 0.15), total = sideW + endW - overlap, x0 = (car.W0 - total) / 2;
        car.SideScale.ScaleX = Math.Max(0.001, c);
        car.Rear.Visibility = (yaw > 0.5) ? Visibility.Visible : Visibility.Hidden;
        car.Front.Visibility = (yaw < -0.5) ? Visibility.Visible : Visibility.Hidden;
        if (yaw >= 0) {
            Canvas.SetLeft(car.Side, x0);
            car.Rear.Width = Math.Max(1, endW); Canvas.SetLeft(car.Rear, x0 + sideW - overlap);
            // the rear view leans forward at the top: its roof and rear screen sit over the side's rear pillar
            // (about 27% of the length in from the tail), the way a real three-quarter view looks, not glued on the end
            double lean = car.W0 * 0.14 * c * Math.Min(1, sn * 1.6);   // grows with the turn, so the first sliver doesn't smear
            car.Rear.RenderTransform = new SkewTransform(Math.Atan(lean / car.H0) * 180 / Math.PI, 0, 0, car.H0);
        } else {
            car.Front.Width = Math.Max(1, endW); Canvas.SetLeft(car.Front, x0);
            Canvas.SetLeft(car.Side, x0 + endW - overlap);
        }
    }
    // the drift over a 3.2 s loop: swing out into the slide, hold it with a little wobble, ease back
    static double DriftYaw(double t) {
        double c = (t % 3.2) / 3.2 * 3.0; if (c < 0) c += 3.0;   // a 3.2 s loop, five every 16 s
        double slide = 0;
        if (c < 0.3) slide = 0;
        else if (c < 0.85) { double f = (c - 0.3) / 0.55; slide = (1 - Math.Cos(f * Math.PI)) / 2; }          // ease in
        else if (c < 1.65) slide = 1;                                                                      // hold
        else if (c < 2.2) { double f = (c - 1.65) / 0.55; slide = (1 + Math.Cos(f * Math.PI)) / 2; }       // ease out
        double yaw = slide * 30 + (slide > 0.99 ? Math.Sin(c * 9.4248) * 1.5 : 0);                         // a 30 degree slide keeps the whole car in view; the hold wobbles a touch
        return yaw;   // (no nose flick: the flat front picture looked off)
    }
    Polygon Range(Random rnd, int cells, Color c) {
        var pg = new Polygon(); pg.Fill = new SolidColorBrush(c);
        var pts = new PointCollection();
        int cols = (int)(W / P / 4);
        double[] ht = new double[cols]; double hgt = cells * 0.5;
        for (int i = 0; i < cols; i++) { hgt += rnd.Next(-1, 2) * 0.9; hgt = Math.Max(1, Math.Min(cells, hgt)); ht[i] = Math.Round(hgt) * P; }
        pts.Add(new Point(-W, horizon));
        for (int rep = -1; rep < 2; rep++)
            for (int i = 0; i < cols; i++) {
                double x0 = (rep * cols + i) * 4 * P;
                pts.Add(new Point(x0, horizon - ht[i])); pts.Add(new Point(x0 + 4 * P, horizon - ht[i]));
            }
        pts.Add(new Point(2 * cols * 4 * P, horizon));
        pg.Points = pts; pg.RenderTransform = new TranslateTransform();
        scene.Children.Add(pg);
        return pg;
    }

    public void Start() { CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) {
        double t = sw.Elapsed.TotalSeconds;
        double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t;
        Frame(t, dt);
    }
    static double Wrap(double v, double period) { v %= period; if (v < 0) v += period; return v; }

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

    public void Frame(double t, double dt) {
        KanaAt(Wrap(t, 16));
        for (int i = 0; i < stars.Length; i++) stars[i].Opacity = (Math.Sin(t * 1.5708 + starPhase[i]) > 0.2) ? 1 : 0.25;
        double off = (t * 4) % 1.0;
        for (int i = 0; i < sunRows.Length; i++) {
            double f = sunRowY[i];
            if (f < 0.45) { sunRows[i].Opacity = 1; continue; }
            double ph = ((f - 0.45) * 14 - off); ph -= Math.Floor(ph);
            sunRows[i].Opacity = (ph < (f - 0.45) * 1.8) ? 0 : 1;
        }
        FramePlane(t);
        FrameBuggy(t, dt);
        // the world slides right (the cars head left), near things faster
        // speeds picked so every layer comes round to the same spot every 16 s (a GIF of 16 s loops exactly)
        ((TranslateTransform)far1.RenderTransform).X = Snap(Wrap(t * mountW / 16, mountW));
        ((TranslateTransform)near1.RenderTransform).X = Snap(Wrap(t * mountW / 8, mountW));
        ((TranslateTransform)palms.RenderTransform).X = Snap(Wrap(t * palmGap * 18 / 16, palmGap));
        ((TranslateTransform)rail.RenderTransform).X = Snap(Wrap(t * postGap * 140 / 16, postGap));
        ((TranslateTransform)dashes.RenderTransform).X = Snap(Wrap(t * dashGap * 112 / 16, dashGap));
        // the tandem: the lead wanders a little; the chase closes right up to its door, then drops back half a length
        // or so and closes again, and copies the lead's angle a beat late
        double leadX = Math.Sin(t * 0.3927) * 30;                              // once round every 16 s
        double gap = 60 + 170 * (0.5 + 0.5 * Math.Sin(t * 0.7854 + 1.2));       // twice every 16 s
        foreach (var car in cars) {
            bool chasing = car.Lane == 1;
            car.Move.X = Snap((chasing ? leadX + gap : leadX) + RunOffset(chasing ? t - 0.25 : t));   // the chase leaves and arrives a beat behind
            car.Move.Y = ((int)(t * 9 + car.Phase * 3) % 2 == 0) ? 0 : -P;
            double every = 0.035;
            if (car.Side != null) {
                double yaw = chasing ? Math.Min(36, DriftYaw(t - 0.35) * 1.08) : DriftYaw(t);
                // side view only: the rear picture swung out on the end never looked right, so the slide shows as the
                // tail squatting under power (a degree and a half at full lock), the wobble and the smoke
                Turn(car, 0);
                car.Roll.Angle = yaw * 0.05;
                every = 0.04 - 0.025 * Math.Min(1, Math.Max(0, yaw) / 30);   // thicker smoke the further it's out
                // wheels: rolling with the road, the driven rear spinning faster (whole turns every 16 s, so the GIF loops)
                if (car.Spin != null) { car.Spin[0].Angle = -Wrap(t * 720, 360); car.Spin[1].Angle = -Wrap(t * 1080, 360); }
                car.Move.Y = ((int)(t * 9 + car.Phase * 3) % 2 == 0) ? 0 : -1;
            } else {
                car.Roll.Angle = -2.2 - Math.Sin((chasing ? t - 0.35 : t) * 1.5708) * 1.2;   // nose up, rear squatting
                bool fa = ((int)(t * 22) % 2) == 0;
                for (int i = 0; i < 2; i++) { car.WheelA[i].Visibility = fa ? Visibility.Visible : Visibility.Hidden; car.WheelB[i].Visibility = fa ? Visibility.Hidden : Visibility.Visible; }
            }
            // tyre smoke: puffs from the rear tyre, blown back and growing as they fade
            double rearAt = car.Side != null ? Canvas.GetLeft(car.Side) + car.W0 * car.SideScale.ScaleX * 0.8 : car.RearX;
            double ls = chasing ? 0.86 : 1.0, bw = car.Body.Width > 0 ? car.Body.Width : 64 * P;
            double rx = Canvas.GetLeft(car.Body) + car.Move.X + bw / 2 + (rearAt - bw / 2) * ls, ry = Canvas.GetTop(car.Body) + car.Move.Y + car.RearY * ls + (1 - ls) * (car.Body.Height > 0 ? car.Body.Height : 48);
            // one tick every 0.032 s (500 every 16 s); thinner when the car's straight, thicker when it's out
            const double tickLen = 0.032;
            long tick = (long)Math.Floor(t / tickLen);
            if (car.Tick == long.MinValue || tick - car.Tick > 60) car.Tick = tick - 1;
            while (car.Tick < tick) {
                car.Tick++;
                int k = (int)(((car.Tick % 500) + 500) % 500);
                if (every > 0.03 && k % 3 == 0) continue;
                for (int i = 0; i < car.Smoke.Length; i++) if (car.Age[i] > 1.3) {
                    car.Age[i] = (t - car.Tick * tickLen); car.X[i] = rx + (k * 7 % 11); car.Y[i] = ry - (k * 5 % 7);
                    car.Vx[i] = 230 + (k * 37 % 90); car.Vy[i] = -18 - (k * 13 % 26); car.Size[i] = 2 + (k % 3);
                    break;
                }
            }
            for (int i = 0; i < car.Smoke.Length; i++) {
                car.Age[i] += dt;
                var sm = car.Smoke[i];
                if (car.Age[i] > 1.3) { sm.Opacity = 0; continue; }
                double a = car.Age[i];
                car.X[i] += car.Vx[i] * dt * (1 - a * 0.45); car.Y[i] += car.Vy[i] * dt;
                double size = Snap(P * (car.Size[i] + a * 7));
                sm.Width = size; sm.Height = size;
                Canvas.SetLeft(sm, Snap(car.X[i] - size / 2)); Canvas.SetTop(sm, Snap(car.Y[i] - size / 2));
                sm.Opacity = 0.62 * (1 - a / 1.3);
            }
        }
    }
}
'@
}

$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="VML" Width="976" Height="719" MinWidth="500" MinHeight="380" WindowStartupLocation="CenterScreen"
        WindowStyle="None" ResizeMode="CanResizeWithGrip"
        Background="#000000" Foreground="#E9EBEE" FontFamily="Consolas" FontSize="15" FontWeight="Bold" UseLayoutRounding="True"
        TextOptions.TextFormattingMode="Display" TextOptions.TextRenderingMode="Aliased">
  <Viewbox Stretch="Uniform">
    <Grid x:Name="Stage" Width="960" Height="680" ClipToBounds="True" Background="#000000">
      <Grid.RowDefinitions>
        <RowDefinition Height="230"/>
        <RowDefinition Height="*"/>
        <RowDefinition Height="22"/>
        <RowDefinition Height="22"/>
        <RowDefinition Height="Auto"/>
        <RowDefinition Height="20"/>
        <RowDefinition Height="46"/>
      </Grid.RowDefinitions>
      <Canvas x:Name="Stars" Grid.RowSpan="7"/>
      <Canvas x:Name="Scene" Grid.Row="0" ClipToBounds="True"/>
      <!-- text rails down both sides of the scene, like the club site's -->
      <Canvas x:Name="Kana" Grid.Row="0" IsHitTestVisible="False"/>
      <!-- copper bars swinging behind the logo, like every intro from the era -->
      <Canvas x:Name="Bars" Grid.Row="0"/>
      <Canvas x:Name="Logo" Grid.Row="0"/>
      <!-- the menu: a double frame, pink outside, violet inside -->
      <Border Grid.Row="1" Margin="30,0,30,4" BorderBrush="#FF2BD6" BorderThickness="2" Background="#D8000004">
        <Border BorderBrush="#A66BFF" BorderThickness="1" Margin="3">
          <Grid>
            <ScrollViewer x:Name="Scroller" VerticalScrollBarVisibility="Hidden" Focusable="False" Margin="6,6,6,6">
              <StackPanel x:Name="Rows"/>
            </ScrollViewer>
            <Border x:Name="PreviewBox" HorizontalAlignment="Right" VerticalAlignment="Bottom" Margin="0,0,10,10" Visibility="Collapsed"
                    Background="#000004" BorderBrush="#A66BFF" BorderThickness="1" Padding="3" IsHitTestVisible="False">
              <Image x:Name="PreviewImg" Width="320" Stretch="Uniform"/>
            </Border>
            <TextBox x:Name="Log" Visibility="Collapsed" Background="#F2000004" Foreground="#E9EBEE" BorderThickness="0" IsReadOnly="True"
                     FontFamily="Consolas" FontSize="13" FontWeight="Normal" TextWrapping="Wrap" VerticalScrollBarVisibility="Auto" Padding="10,8" Focusable="False"/>
            <Border x:Name="BusyShade" Background="#C0000004" Visibility="Collapsed">
              <StackPanel HorizontalAlignment="Center" VerticalAlignment="Center">
                <TextBlock x:Name="BusyText" FontSize="24" Foreground="#FF2BD6" HorizontalAlignment="Center"/>
                <TextBlock x:Name="BusyHint" FontSize="13" FontWeight="Normal" Foreground="#8C939C" HorizontalAlignment="Center" Margin="0,12,0,0" TextWrapping="Wrap" MaxWidth="640" TextAlignment="Center"/>
                <TextBlock x:Name="BusyMusic" FontSize="18" Foreground="#000000" Background="#FF2BD6" Padding="14,5" HorizontalAlignment="Center" Margin="0,20,0,0" Cursor="Hand" Visibility="Collapsed"/>
              </StackPanel>
            </Border>
          </Grid>
        </Border>
      </Border>
      <TextBlock x:Name="Info" Grid.Row="2" Margin="36,0,36,0" Foreground="#8C939C" FontWeight="Normal" FontSize="13" VerticalAlignment="Center" TextTrimming="CharacterEllipsis"/>
      <TextBlock x:Name="Status" Grid.Row="3" Margin="36,0,36,0" Foreground="#00D1C1" FontSize="13" VerticalAlignment="Center" TextTrimming="CharacterEllipsis"/>
      <WrapPanel x:Name="Bar" Grid.Row="4" HorizontalAlignment="Center" Margin="30,4,30,2"/>
      <TextBlock x:Name="Keys" Grid.Row="5" HorizontalAlignment="Center" Foreground="#5A5F66" FontWeight="Normal" FontSize="12" VerticalAlignment="Center"/>
      <Canvas x:Name="ScrollCanvas" Grid.Row="6" Height="46" ClipToBounds="True"/>
      <!-- the cards: the confirm (Enter / Esc) and the done card; the shade dims everything behind them -->
      <Border x:Name="Shade" Grid.RowSpan="7" Background="#C8000000" Visibility="Collapsed"/>
      <Border x:Name="ConfirmCard" Grid.RowSpan="7" HorizontalAlignment="Center" VerticalAlignment="Center" Visibility="Collapsed"
              Background="#000004" BorderBrush="#FF2BD6" BorderThickness="2" Padding="3" MinWidth="440" MaxWidth="820">
        <Border BorderBrush="#A66BFF" BorderThickness="1" Padding="22,14,22,14">
          <StackPanel>
            <TextBlock x:Name="ConfirmHead" FontSize="24" Foreground="#FFFFFF" Margin="0,0,0,10"/>
            <TextBlock x:Name="ConfirmBody" FontSize="13" FontWeight="Normal" Foreground="#E9EBEE" TextWrapping="Wrap" Margin="0,0,0,16"/>
            <StackPanel Orientation="Horizontal" HorizontalAlignment="Right">
              <TextBlock x:Name="ConfirmNo" Foreground="#8C939C" Margin="0,0,26,0" Cursor="Hand"/>
              <TextBlock x:Name="ConfirmYes" Foreground="#000000" Background="#FF2BD6" Padding="10,3" Cursor="Hand"/>
            </StackPanel>
          </StackPanel>
        </Border>
      </Border>
      <Border x:Name="Toast" Grid.RowSpan="7" HorizontalAlignment="Center" VerticalAlignment="Center" Visibility="Collapsed"
              Background="#000004" BorderThickness="3" Padding="34,12,34,14">
        <Border.BorderBrush><SolidColorBrush x:Name="ToastEdge" Color="#FF2BD6"/></Border.BorderBrush>
        <StackPanel>
          <TextBlock x:Name="ToastText" FontSize="34" Foreground="#FFFFFF" HorizontalAlignment="Center"/>
          <TextBlock x:Name="ToastSub" FontSize="13" FontWeight="Normal" Foreground="#B3FFFFFF" HorizontalAlignment="Center" TextTrimming="CharacterEllipsis" MaxWidth="560"/>
          <TextBlock x:Name="ToastHint" FontSize="13" Foreground="#FFFFFF" HorizontalAlignment="Center" Margin="0,10,0,0"/>
          <TextBlock x:Name="ToastArt" FontSize="11" FontWeight="Normal" LineHeight="12" LineStackingStrategy="BlockLineHeight" TextOptions.TextRenderingMode="Grayscale" HorizontalAlignment="Center" Margin="0,12,0,0" Visibility="Collapsed">
            <TextBlock.Foreground>
              <LinearGradientBrush StartPoint="0,0" EndPoint="1,0">
                <GradientStop Color="#A66BFF" Offset="0"/>
                <GradientStop Color="#00D1C1" Offset="1"/>
              </LinearGradientBrush>
            </TextBlock.Foreground>
          </TextBlock>
        </StackPanel>
      </Border>
      <!-- the skin: a title strip of its own (drag the top to move the window), minimise and close in the corner -->
      <Grid x:Name="TitleStrip" Grid.Row="0" VerticalAlignment="Top" Height="22" Background="#01000000">
        <TextBlock x:Name="TitleText" Margin="10,0,0,0" VerticalAlignment="Center" FontSize="11" Foreground="#5EF2FF" IsHitTestVisible="False">
          <Run Text="[ VML ]" Foreground="#FF2BD6"/><Run Text="  TRAiNER  " Foreground="#8C939C"/><Run x:Name="TitleVer" Foreground="#5EF2FF"/>
        </TextBlock>
        <StackPanel Orientation="Horizontal" HorizontalAlignment="Right" Margin="0,0,8,0">
          <TextBlock x:Name="BtnMin" Text="[_]" FontSize="12" Foreground="#8C939C" Margin="0,0,8,0" VerticalAlignment="Center" Cursor="Hand"/>
          <TextBlock x:Name="BtnClose" Text="[X]" FontSize="12" Foreground="#FF2BD6" VerticalAlignment="Center" Cursor="Hand"/>
        </StackPanel>
      </Grid>
      <!-- CRT scanlines over everything: a dark line every third pixel -->
      <Rectangle x:Name="Scanlines" Grid.RowSpan="7" IsHitTestVisible="False" Opacity="0.22">
        <Rectangle.Fill>
          <DrawingBrush TileMode="Tile" Viewport="0,0,960,3" ViewportUnits="Absolute">
            <DrawingBrush.Drawing>
              <GeometryDrawing Brush="#000000"><GeometryDrawing.Geometry><RectangleGeometry Rect="0,0,960,1"/></GeometryDrawing.Geometry></GeometryDrawing>
            </DrawingBrush.Drawing>
          </DrawingBrush>
        </Rectangle.Fill>
      </Rectangle>
      <Rectangle Grid.RowSpan="7" IsHitTestVisible="False">
        <Rectangle.Fill>
          <RadialGradientBrush RadiusX="0.7" RadiusY="0.7"><GradientStop Color="#00000000" Offset="0.6"/><GradientStop Color="#99000000" Offset="1"/></RadialGradientBrush>
        </Rectangle.Fill>
      </Rectangle>
    </Grid>
  </Viewbox>
</Window>
'@

$win = [Windows.Markup.XamlReader]::Parse($xaml)
$work = [Windows.SystemParameters]::WorkArea
$win.Height = [Math]::Max($win.MinHeight, [Math]::Min($win.Height, $work.Height - 24))
$win.Width = [Math]::Max($win.MinWidth, [Math]::Min($win.Width, $work.Width - 24))
$ui = @{}
foreach ($n in 'Stage', 'Stars', 'Scene', 'Kana', 'Bars', 'Logo', 'Scroller', 'Rows', 'Log', 'BusyShade', 'BusyText', 'BusyHint', 'Info', 'Status', 'Bar', 'Keys', 'ScrollCanvas', 'Shade', 'ConfirmCard', 'ConfirmHead', 'ConfirmBody', 'ConfirmNo', 'ConfirmYes', 'Toast', 'ToastEdge', 'ToastText', 'ToastSub', 'ToastHint', 'ToastArt', 'PreviewBox', 'PreviewImg', 'BusyMusic', 'TitleStrip', 'TitleVer', 'BtnMin', 'BtnClose') { $ui[$n] = $win.FindName($n) }
$icon = Join-Path $Root 'tools\launcher\vibecheck_drift.ico'   # the pixel sunset drift icon (tools\make_drift_icon.py), VML's own now
if (-not (Test-Path -LiteralPath $icon)) { $icon = Join-Path $Root 'tools\launcher\vibecheck.ico' }
if (Test-Path -LiteralPath $icon) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$icon) } catch { } }

# the engine all the extra looks share: Mod-Menu runs, data rules, settings, music, previews, tests
$VmlName = 'drift'   # the trainer's own song and prefs keep their old name (scripts\music_drift.mp3)
# the skin: drag by the title strip or the scene, minimise / close in the corner, the version in the strip
$dragMove = { param($sender, $e) if ($e.ChangedButton -eq 'Left' -and $e.ButtonState -eq 'Pressed') { try { $win.DragMove() } catch { } } }
$ui.TitleStrip.Add_MouseLeftButtonDown($dragMove)
$ui.BtnMin.Add_MouseLeftButtonUp({ $win.WindowState = 'Minimized' })
$ui.BtnClose.Add_MouseLeftButtonUp({ Close-Window })
foreach ($b in $ui.BtnMin, $ui.BtnClose) { $b.Add_MouseEnter({ param($sender) $sender.Foreground = Brush '#FFFFFF' }); $b.Add_MouseLeave({ param($sender) $sender.Foreground = if ($sender -eq $ui.BtnClose) { Brush '#FF2BD6' } else { Brush '#8C939C' } }) }
$tv = Join-Path $Root 'VERSION'; if (Test-Path -LiteralPath $tv) { $ui.TitleVer.Text = 'v' + ([IO.File]::ReadAllText($tv)).Trim() }
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
$S.Rows = @(); $S.Cur = -1; $S.CurKey = $null

# ---- the demo bits ----
$fx = New-Object RetroFx $ui.Stars, $ui.Bars, $ui.ScrollCanvas, 960, 680, 66, 32
# the drift cars: the R34 pictures from tools\make_drift_cars.py when they're there (local only), else our drawn ones
$carPics = $null
$carDir = Join-Path $PSScriptRoot 'drift_cars'
$carNames = 'blue_side', 'blue_rear', 'blue_front', 'silver_side', 'silver_rear', 'silver_front'
if (@($carNames | Where-Object { -not (Test-Path -LiteralPath (Join-Path $carDir "$_.png")) }).Count -eq 0) {
    try {
        $carPics = [Windows.Media.Imaging.BitmapSource[]]@($carNames | ForEach-Object {
            $bi = New-Object Windows.Media.Imaging.BitmapImage
            $bi.BeginInit(); $bi.UriSource = New-Object Uri (Join-Path $carDir "$_.png"); $bi.CacheOption = 'OnLoad'; $bi.EndInit(); $bi.Freeze(); $bi })
    } catch { $carPics = $null }
}
$road = New-Object RetroDrift $ui.Scene, 960, 230, 156, $carPics
# the rails: "vibe check / drift" in pink katakana down the left, VIBECHECK on its side in teal down the right; a block
# every 8 s (the scene loops every 16)
$road.SetKana($ui.Kana, 8)
$kanaDot = [string][char]0x30FB
$road.AddKana($ui.Kana, 8, 16, 196, (-join [char[]](0x30D0, 0x30A4, 0x30D6, 0x30C1, 0x30A7, 0x30C3, 0x30AF, 0x30FB, 0x30C9, 0x30EA, 0x30D5, 0x30C8, 0x30FB)), $false, 'MS Gothic', 12, '#FF4FD8', 0.5)
$road.AddKana($ui.Kana, 937, 16, 196, ('VIBECHECK  ' + $kanaDot + '  CAR CLUB  ' + $kanaDot + '  '), $true, 'Consolas', 12, '#2FE6D0', 0.5)
function Draw-Logo([string]$Version, [string]$Build) {
    if ($S.LogoFor -eq "$Version/$Build") { return }   # a reload doesn't redraw (or restart) the logo
    $S.LogoFor = "$Version/$Build"
    $fx.ClearLogo($ui.Logo)
    # madvillainwill presents (small and wavy) / ViBECHECK; the full name and version fly past on the plane's banner
    $top = 'madvillainwill presents'
    $w0 = [RetroFx]::PixelWidth($top, 2)
    [void]$fx.DrawWavyText($ui.Logo, $top, 2, [Math]::Round((960 - $w0) / 2), 7, (Brush '#D8B8F0'), (Brush '#1A0830'))
    # the plane's banner carries the name and version: ViBECHECK MOD LOADER v<version> (build <n>)
    $road.SetBannerText(('ViBECHECK MOD LOADER v' + $Version + $(if ($Build) { ' (build ' + $Build + ')' } else { '' })))
    $px = 8; $word = 'ViBECHECK'
    $w = [RetroFx]::PixelWidth($word, $px)
    [void]$fx.DrawPixelText($ui.Logo, $word, $px, [Math]::Round((960 - $w) / 2), 28, $true, $null, (Brush '#1A0830'))
}
function Set-Scroller {
    $t = '          ' + (T 'retro_scroll' $Creators (Get-LoaderName)) + '          '
    if ($S.ScrollText -eq $t) { return }   # same text after a reload: keep it rolling where it is
    $S.ScrollText = $t
    $fx.SetScroll($t, 22)
}

# ---- the log: the status line shows the last line, L opens the whole thing ----
function Add-Log([string]$Line) {
    [void]$S.LogLines.Add($Line)
    $ui.Log.AppendText($Line + [Environment]::NewLine)
    $ui.Log.ScrollToEnd()
    if ($Line.Trim() -and -not $S.Busy) { $ui.Status.Text = $Line.Trim(); $ui.Status.Foreground = Brush '#00D1C1' }
}
function Clear-Log { $ui.Log.Clear() }
function Show-Log([bool]$On) { $ui.Log.Visibility = if ($On) { 'Visible' } else { 'Collapsed' }; Update-Buttons }

$cursorOn = $true
$blink = New-Object Windows.Threading.DispatcherTimer
$blink.Interval = [TimeSpan]::FromMilliseconds(420)
$blink.Add_Tick({
    $script:cursorOn = -not $script:cursorOn
    if ($S.Busy) { Show-BusyText }
})
# the loading bar: once Mod-Menu reports progress the letters fill violet to teal (the blinking block rides along)
function On-Progress([double]$Frac) { if ($S.Busy) { $S.BusyFrac = $Frac; Show-BusyText } }
function Show-BusyText {
    $cur = if ($script:cursorOn) { ' ' + [char]0x2588 } else { '  ' }
    if ($S.BusyFrac -lt 0) { $ui.BusyText.Text = $S.BusyBase + $cur } else { Set-FillText $ui.BusyText ($S.BusyBase + $cur) $S.BusyFrac }
}
function Set-Busy([bool]$On, [string]$What) {
    $S.Busy = $On
    $S.BusyWhat = $What
    $S.BusyBase = $What
    $S.BusyFrac = -1
    $ui.BusyShade.Visibility = if ($On) { 'Visible' } else { 'Collapsed' }
    $ui.BusyText.Text = $What
    $ui.BusyHint.Text = if ($What -and $What -eq (T 'gui_working')) { T 'gui_patience' } else { '' }
    if ($On) { $blink.Start() } else { $blink.Stop() }
    Update-NoMusic
    Update-Buttons
}

# ---- the cards ----
function Show-Confirm([string]$Title, [string]$Body, [string]$Accent, [scriptblock]$OnYes) {
    $S.Confirm = $OnYes
    Hide-RowPreview
    $ui.ConfirmHead.Text = $Title
    $ui.ConfirmBody.Text = $Body
    $ui.ConfirmNo.Text = '[ESC] ' + (T 'gui_cancel')
    $ui.ConfirmYes.Text = '[ENTER] ' + (T 'gui_ok')
    $ui.ConfirmCard.BorderBrush = Brush $Accent
    $ui.ConfirmYes.Background = Brush $Accent
    $ui.Shade.Visibility = 'Visible'; $ui.ConfirmCard.Visibility = 'Visible'
}
function Close-Confirm([bool]$Yes) {
    $go = $S.Confirm
    $S.Confirm = $null
    $ui.ConfirmCard.Visibility = 'Collapsed'; $ui.Shade.Visibility = 'Collapsed'
    if ($Yes -and $go) { & $go }
}
$ui.ConfirmYes.Add_MouseLeftButtonUp({ Close-Confirm $true })
# the big disable-music button on the checking screen (M does the same)
function Update-NoMusic {
    $ui.BusyMusic.Text = '[M] ' + (Get-NoMusicLabel).ToUpper()
    $ui.BusyMusic.Visibility = if ($S.Busy -and -not $S.Muted) { 'Visible' } else { 'Collapsed' }
}
$ui.BusyMusic.Add_MouseLeftButtonUp({ param($sender, $e) $e.Handled = $true; Disable-Music; Update-NoMusic })
$ui.ConfirmNo.Add_MouseLeftButtonUp({ Close-Confirm $false })

function Show-Toast([bool]$Ok, [string]$Sub, [switch]$Freeze, [switch]$Close) {
    $ui.ToastText.Text = if ($Ok) { T 'gui_success' } else { T 'gui_check_log' }
    $ui.ToastSub.Text = $Sub
    $ui.ToastSub.Visibility = if ($Sub) { 'Visible' } else { 'Collapsed' }
    $stay = $Ok -and $Close   # after apply / fix / remove all: left click closes, right click or Esc returns
    $ui.ToastHint.Text = T 'gui_click_close'
    $ui.ToastHint.Visibility = if ($stay) { 'Visible' } else { 'Collapsed' }
    $ui.ToastArt.Text = $DoneArt; Start-ArtShimmer $ui.ToastArt
    $ui.ToastArt.Visibility = if ($Ok) { 'Visible' } else { 'Collapsed' }
    $ui.Toast.Visibility = 'Visible'
    $ui.Toast.BeginAnimation([Windows.UIElement]::OpacityProperty, $null); $ui.Toast.Opacity = 1
    if ($stay) { $ui.Shade.Visibility = 'Visible' }
    # the edge flashes through the palette, like a trainer's "ACTIVATED"
    $cols = if ($Ok) { '#FF2BD6', '#A66BFF', '#00D1C1', '#FFFFFF' } else { '#FF2A2A', '#7A0000' }
    $anim = New-Object Windows.Media.Animation.ColorAnimationUsingKeyFrames
    for ($i = 0; $i -lt $cols.Count; $i++) {
        [void]$anim.KeyFrames.Add((New-Object Windows.Media.Animation.DiscreteColorKeyFrame ([Windows.Media.ColorConverter]::ConvertFromString($cols[$i])), ([Windows.Media.Animation.KeyTime]::FromTimeSpan([TimeSpan]::FromSeconds(0.12 * $i)))))
    }
    $anim.Duration = [TimeSpan]::FromSeconds(0.12 * $cols.Count)
    $anim.RepeatBehavior = [Windows.Media.Animation.RepeatBehavior]::Forever
    if ($Freeze) { $ui.ToastEdge.Color = [Windows.Media.ColorConverter]::ConvertFromString($cols[0]) } else { $ui.ToastEdge.BeginAnimation([Windows.Media.SolidColorBrush]::ColorProperty, $anim) }
    if ($Freeze) { return }
    $S.DoneClose = $stay
    if (-not $stay) {
        # a setting change or a stop part way: the card goes by itself; a stop opens the log
        $ui.Toast.BeginAnimation([Windows.UIElement]::OpacityProperty, (New-Anim @(1, 0.66, 0.33, 0) @(2.4, 2.55, 2.7, 2.85)))
        $hide = New-Object Windows.Threading.DispatcherTimer
        $hide.Interval = [TimeSpan]::FromSeconds(2.9)
        $hide.Add_Tick({ param($sender) $sender.Stop(); if (-not $S.DoneClose) { $ui.Toast.Visibility = 'Collapsed' } })
        $hide.Start()
        if (-not $Ok) { Show-Log $true }
    }
}
function Hide-DoneCard {
    $S.DoneClose = $false
    $ui.Toast.Visibility = 'Collapsed'; $ui.Shade.Visibility = 'Collapsed'
}

# ---- the menu rows ----
function New-Tb([string]$Colour, [double]$Size = 15) {
    $tb = New-Object Windows.Controls.TextBlock
    $tb.Foreground = Brush $Colour; $tb.FontSize = $Size; $tb.VerticalAlignment = 'Center'
    $tb.TextWrapping = 'NoWrap'
    $tb
}
function New-Row([string]$Kind) {
    $g = New-Object Windows.Controls.Grid
    $g.Height = 22
    foreach ($w in 42, -1, 270, 190) {
        $cd = New-Object Windows.Controls.ColumnDefinition
        $cd.Width = if ($w -lt 0) { New-Object Windows.GridLength 1, ([Windows.GridUnitType]::Star) } else { New-Object Windows.GridLength $w }
        [void]$g.ColumnDefinitions.Add($cd)
    }
    $parts = @()
    for ($i = 0; $i -lt 4; $i++) {
        $tb = New-Tb '#E9EBEE'
        [Windows.Controls.Grid]::SetColumn($tb, $i)
        if ($i -eq 0) { $tb.Margin = '8,0,0,0' }
        if ($i -eq 3) { $tb.Margin = '12,0,8,0' }
        [void]$g.Children.Add($tb); $parts += $tb
    }
    $b = New-Object Windows.Controls.Border
    $b.Child = $g; $b.Background = Brush '#00000000'; $b.Cursor = 'Hand'
    $r = @{ Kind = $Kind; Border = $b; Parts = $parts; Index = $S.Rows.Count }
    $b.Tag = $r
    $b.Add_MouseEnter({ param($sender) if ($sender.Tag.Kind -ne 'header' -and -not (Test-Locked)) { Select-Row $sender.Tag.Index $false } })
    $b.Add_MouseLeave({ Hide-RowPreview })
    $b.Add_MouseLeftButtonUp({ param($sender) if (-not (Test-Locked)) { Invoke-Row $sender.Tag 'toggle' } })
    # the version / value column: left click steps forward, right click back
    $parts[2].Add_MouseLeftButtonUp({ param($sender, $e) $e.Handled = $true; if (-not (Test-Locked)) { Invoke-Row $sender.Parent.Parent.Tag 'next' } })
    $parts[2].Add_MouseRightButtonUp({ param($sender, $e) $e.Handled = $true; if (-not (Test-Locked)) { Invoke-Row $sender.Parent.Parent.Tag 'prev' } })
    $r
}
function Set-Runs($tb, $runs) {
    # $runs = text, colour, text, colour...
    $tb.Inlines.Clear()
    for ($i = 0; $i -lt $runs.Count; $i += 2) {
        $run = New-Object Windows.Documents.Run ([string]$runs[$i])
        $run.Foreground = Brush $runs[$i + 1]
        [void]$tb.Inlines.Add($run)
    }
}
$Dots = ' ' + ('.' * 120)
function Paint-Row($r) {
    $sel = ($r.Index -eq $S.Cur)
    $ink = { param($c) if ($sel) { '#000000' } else { $c } }
    $p = $r.Parts
    if ($sel) {
        $g = New-Object Windows.Media.LinearGradientBrush
        $g.StartPoint = '0,0'; $g.EndPoint = '1,0'
        [void]$g.GradientStops.Add((New-Object Windows.Media.GradientStop ([Windows.Media.ColorConverter]::ConvertFromString('#FF2BD6')), 0))
        [void]$g.GradientStops.Add((New-Object Windows.Media.GradientStop ([Windows.Media.ColorConverter]::ConvertFromString('#A66BFF')), 0.6))
        [void]$g.GradientStops.Add((New-Object Windows.Media.GradientStop ([Windows.Media.ColorConverter]::ConvertFromString('#00D1C1')), 1))
        $r.Border.Background = $g
    } else { $r.Border.Background = Brush '#00000000' }
    switch ($r.Kind) {
        'header' {
            $p[0].Text = ''
            Set-Runs $p[1] @(('== ' + $r.Title + ' =='), '#00D1C1', $(if ($r.OnText) { '   ' + $r.OnText } else { '' }), '#5A5F66')
            $p[2].Text = ''; $p[3].Text = ''
        }
        'setting' {
            $pending = $S.SetPending[$r.Key]
            $p[0].Text = '>'; $p[0].Foreground = Brush (& $ink '#A66BFF')
            Set-Runs $p[1] @($r.Setting.Label, (& $ink '#E9EBEE'), $Dots, (& $ink '#3A3F46'))
            $p[2].Text = '< ' + (& $r.Setting.Show (Get-SettingValue $r.Setting)) + ' >'
            $p[2].Foreground = Brush (& $ink '#00D1C1')
            $p[3].Text = if ($pending) { '* ' + (T 'gui_on_apply') } else { '' }
            $p[3].Foreground = Brush (& $ink '#FFE14D')
        }
        'mod' {
            $on = [bool]$S.Sel[$r.Key]
            $p[0].Text = if ($on) { '[X]' } else { '[ ]' }
            $p[0].Foreground = Brush (& $ink $(if ($on) { '#FF2BD6' } else { '#5A5F66' }))
            $tag = ''
            if ($r.Members.Count -eq 1 -and $r.Base.experimental) { $tag = ' (' + (T 'gui_experimental') + ')' }
            if ($r.Members.Count -eq 1 -and $r.Base.retired) { $tag = ' (' + (T 'tag_retired') + ')' }
            Set-Runs $p[1] @((Get-Nice $r.Base.title), (& $ink $(if ($on) { '#FFFFFF' } else { '#B0B5BC' })), $tag, (& $ink '#FF2BD6'), $Dots, (& $ink '#3A3F46'))
            if ($r.Options.Count -gt 1) {
                $o = @($r.Options | Where-Object { $_.Tag -eq $S.Pick[$r.Key] })[0]
                if (-not $o) { $o = $r.Options[0] }
                $p[2].Text = '< ' + $o.Label + ' >'
                $p[2].Foreground = Brush (& $ink $(if ($on) { '#00D1C1' } else { '#3E6F6B' }))
            } else { $p[2].Text = '' }
            # what Apply would do to it, else its state
            $change = Get-RowChange $r
            if ($change) { $p[3].Text = '* ' + $change; $p[3].Foreground = Brush (& $ink '#FFE14D') }
            else { $inst = Get-Installed $r.Members; $p[3].Text = Get-StateText $inst; $p[3].Foreground = Brush (& $ink (Get-StateColour $inst)) }
        }
    }
}
function Build-List {
    $ui.Rows.Children.Clear()
    $S.Rows = @()
    $add = { param($r) $S.Rows += $r; [void]$ui.Rows.Children.Add($r.Border) }
    $h = New-Row 'header'; $h.Title = (T 'retro_settings').ToUpper(); & $add $h
    foreach ($st in (Get-Settings)) { $r = New-Row 'setting'; $r.Key = $st.Key; $r.Setting = $st; & $add $r }
    $lastCat = $null
    foreach ($m in (Get-ModRows)) {
        if ($m.Category -ne $lastCat) {
            $lastCat = $m.Category
            $h = New-Row 'header'; $h.Title = (Get-CategoryTitle $m.Category).ToUpper(); $h.Cat = $m.Category; $h.Groups = @(); & $add $h
            $head = $h
        }
        $head.Groups += $m.Key
        $r = New-Row 'mod'
        foreach ($k in 'Key', 'Members', 'Base', 'Themes', 'Options', 'Category') { $r[$k] = $m[$k] }
        & $add $r
    }
    $S.Cur = -1
    $want = 0
    for ($i = 0; $i -lt $S.Rows.Count; $i++) { if ($S.Rows[$i].Kind -ne 'header') { if (-not $want) { $want = $i }; if ($S.CurKey -and $S.Rows[$i].Key -eq $S.CurKey) { $want = $i; break } } }
    foreach ($r in $S.Rows) { Paint-Row $r }
    Select-Row $want $true
    Update-Counts
    Update-Buttons
}
function Update-Counts {
    foreach ($r in $S.Rows) {
        if ($r.Kind -eq 'header' -and $r.Groups) { $r.OnText = T 'gui_on_count' @($r.Groups | Where-Object { $S.Sel[$_] }).Count; Paint-Row $r }
    }
}
function Select-Row([int]$i, [bool]$Scroll) {
    if ($i -lt 0 -or $i -ge $S.Rows.Count) { return }
    $old = $S.Cur
    $S.Cur = $i
    if ($old -ge 0 -and $old -lt $S.Rows.Count) { Paint-Row $S.Rows[$old] }
    $r = $S.Rows[$i]
    Paint-Row $r
    $S.CurKey = $r.Key
    if ($Scroll) { $r.Border.BringIntoView() }
    $ui.Info.Text = switch ($r.Kind) { 'mod' { Get-Tip (Get-RowMod $r) } 'setting' { $r.Setting.Tip } default { '' } }
    Update-Preview $r
}
function Update-Preview($r) { Show-RowPreview $r }   # the pop-out (VML.Preview.ps1)
function Move-Cursor([int]$Dir, [int]$Steps = 1) {
    $i = $S.Cur
    for ($k = 0; $k -lt $Steps; $k++) {
        $j = $i
        do { $j += $Dir } while ($j -ge 0 -and $j -lt $S.Rows.Count -and $S.Rows[$j].Kind -eq 'header')
        if ($j -lt 0 -or $j -ge $S.Rows.Count) { break }
        $i = $j
    }
    if ($i -ne $S.Cur) { Select-Row $i $true }
    # at the top, show the settings header too
    if ($Dir -lt 0 -and $i -le 1) { $ui.Scroller.ScrollToTop() }
}
function Invoke-Row($r, [string]$What) {
    if (-not $r -or $r.Kind -eq 'header') { return }
    if ($r.Index -ne $S.Cur) { Select-Row $r.Index $false }
    if ($r.Kind -eq 'setting') {
        $vals = @($r.Setting.Values | ForEach-Object { [string]$_ })
        $i = [Array]::IndexOf($vals, [string](Get-SettingValue $r.Setting))
        $i = if ($What -eq 'prev') { ($i - 1 + $vals.Count) % $vals.Count } else { ($i + 1) % $vals.Count }
        Set-SettingValue $r.Setting $vals[$i]
        Paint-Row $r
        return
    }
    # a mod row: toggle switches it on/off, next/prev pick the version (remembered while off)
    if ($What -eq 'toggle') { Set-RowOn $r (-not $S.Sel[$r.Key]) }
    elseif ($r.Options.Count -lt 2) { if ($What -eq 'next') { Set-RowOn $r $true } else { Set-RowOn $r $false } }
    else {
        $tags = @($r.Options | ForEach-Object { $_.Tag })
        $i = [Array]::IndexOf($tags, [string]$S.Pick[$r.Key])
        $i = if ($What -eq 'prev') { ($i - 1 + $tags.Count) % $tags.Count } else { ($i + 1) % $tags.Count }
        Set-RowPick $r $tags[$i]
    }
    Paint-Row $r
    Select-Row $r.Index $false   # the info line follows the picked version
    Update-Counts
    Update-Buttons
}

# ---- the hotkey bar ----
$BarKeys = 'A', 'F', 'X', 'P', 'R', 'T', 'N', 'M', 'V', 'L', 'C', 'ESC'
$S.BarItems = @{}
foreach ($k in $BarKeys) {
    $tb = New-Tb '#E9EBEE' 13
    $tb.Margin = '0,0,16,4'; $tb.Cursor = 'Hand'; $tb.Tag = $k
    $tb.Add_MouseEnter({ param($sender) if ($sender.IsEnabled) { $sender.Background = Brush '#33FF2BD6' } })
    $tb.Add_MouseLeave({ param($sender) $sender.Background = $null })
    $tb.Add_MouseLeftButtonUp({ param($sender) if (-not $S.Confirm -and -not $S.DoneClose) { Invoke-Hotkey $sender.Tag } })
    [void]$ui.Bar.Children.Add($tb)
    $S.BarItems[$k] = $tb
}
function Set-BarItem([string]$Key, [string]$Label, [bool]$On) {
    $tb = $S.BarItems[$Key]
    Set-Runs $tb @(('[' + $Key + '] '), $(if ($On) { '#FF2BD6' } else { '#3A3F46' }), $Label, $(if ($On) { '#E9EBEE' } else { '#4A4F58' }))
    $tb.IsEnabled = $On
}
function Update-Buttons {
    if (-not $S.BarItems -or -not $S.BarItems.Count) { return }
    $a = Get-ActionState
    Set-BarItem 'A' $(if ($a.Changes) { T 'gui_apply_n' $a.Changes } else { T 'gui_apply' }) $a.Apply
    Set-BarItem 'F' (T 'gui_fix' $a.Broken) $a.Fix
    Set-BarItem 'X' (T 'gui_remove_all') $a.RemoveAll
    Set-BarItem 'P' (T 'gui_profile') $a.Profile
    Set-BarItem 'R' (T 'gui_refresh') (-not $S.Child)
    Set-BarItem 'T' (T 'gui_advanced') $true
    Set-BarItem 'N' 'VML-Seasons' (-not $S.Child)
    Set-BarItem 'M' $(if ($S.Muted) { T 'retro_music_off' } else { T 'retro_music_on' }) $true
    Set-BarItem 'V' ((T 'gui_previews') + $(if ($S.Previews) { ' [X]' } else { ' [ ]' })) $true
    Set-BarItem 'L' (T 'gui_log') $true
    Set-BarItem 'C' (T 'credits_button') $true
    Set-BarItem 'ESC' (T 'retro_quit') (-not $S.Child)
    if ($a.Running) { $ui.Status.Text = T 'gui_game_running'; $ui.Status.Foreground = Brush '#FF2A2A' }
    elseif ($ui.Status.Text -eq (T 'gui_game_running')) { $ui.Status.Text = '' }
}

# ---- the core's hooks ----
function On-Data {
    Draw-Logo ([string]$S.Data.version) ([string]$S.Data.build)
    Set-Scroller
    $ui.Keys.Text = T 'retro_keys'
    Build-List
}
function On-Selection {
    foreach ($r in $S.Rows) { Paint-Row $r }
    Select-Row $S.Cur $false
    Update-Counts; Update-Buttons
}
function On-PreviewChanged { if ($S.Cur -ge 0) { Update-Preview $S.Rows[$S.Cur] } }

function Invoke-Hotkey([string]$Key) {
    $item = $S.BarItems[$Key]
    if ($item -and -not $item.IsEnabled) { return }
    switch ($Key) {
        'A' { Invoke-Apply }
        'F' { Invoke-Fix }
        'X' { Invoke-RemoveAll }
        'P' { Use-NextProfile }   # each press loads the next profile into the list (R puts it back)
        'R' { Invoke-Refresh }
        'T' { Open-TextMenu }
        'N' { Open-Look 'Install-Gui.ps1' }
        'M' { Switch-Music }
        'L' { Show-Log ($ui.Log.Visibility -ne 'Visible') }
        'V' { Switch-Previews }
        'C' { Show-Credits }
        'ESC' { if ($ui.Log.Visibility -eq 'Visible') { Show-Log $false } else { Close-Window } }
    }
}

# ---- keyboard and mouse ----
# one key press, from the keyboard or from -TestKeys; returns whether the window used it
function Invoke-Key([string]$k) {
    if ($S.Confirm) { if ($k -eq 'Return' -or $k -eq 'Space') { Close-Confirm $true } elseif ($k -eq 'Escape') { Close-Confirm $false }; return $true }
    if ($S.DoneClose) { if ($k -eq 'Escape' -or $k -eq 'Return' -or $k -eq 'Space') { Hide-DoneCard }; return $true }
    if ($k -eq 'M') { Switch-Music; return $true }
    if ($k -eq 'L') { Invoke-Hotkey 'L'; return $true }
    if ($k -eq 'C') { Invoke-Hotkey 'C'; return $true }
    if ($k -eq 'V') { Switch-Previews; return $true }
    if ($ui.Log.Visibility -eq 'Visible' -and $k -eq 'Escape') { Show-Log $false; return $true }
    if ($S.Child -or -not $S.Data) { return $true }
    $cur = if ($S.Cur -ge 0) { $S.Rows[$S.Cur] } else { $null }
    switch ($k) {
        'Up' { Move-Cursor -1 }
        'Down' { Move-Cursor 1 }
        'PageUp' { Move-Cursor -1 12 }
        'PageDown' { Move-Cursor 1 12 }
        'Home' { Move-Cursor -1 999 }
        'End' { Move-Cursor 1 999 }
        'Left' { Invoke-Row $cur 'prev' }
        'Right' { Invoke-Row $cur 'next' }
        'Space' { Invoke-Row $cur 'toggle' }
        'Return' { Invoke-Row $cur 'toggle' }
        'Escape' { Invoke-Hotkey 'ESC' }
        'Q' { Invoke-Hotkey 'ESC' }
        default { if ($k -in 'A', 'F', 'X', 'P', 'R', 'T', 'N') { Invoke-Hotkey $k } else { return $false } }
    }
    $true
}
$win.Add_PreviewKeyDown({
    param($sender, $e)
    $k = [string]$e.Key
    if ($k -eq 'System') { $k = [string]$e.SystemKey }
    $e.Handled = [bool](Invoke-Key $k)
})
$win.Add_PreviewMouseDown({
    param($sender, $e)
    if (-not $S.DoneClose) { return }
    $e.Handled = $true
    if ($e.ChangedButton -eq 'Left') { Close-Window } else { Hide-DoneCard }   # same as the normal window: left closes, right goes back
})
$win.Add_Closing({
    param($sender, $e)
    if (Stop-ForClose $e) { return }   # a read gets cancelled; an install finishes first, then the window closes
    $fx.Stop(); $road.Stop()
    # the music fades out after the window is gone (Wait-MusicFade)
})

# ---- the tests' hooks (-TestKeys): mouse stand-ins and what to print ----
function Send-TestToken([string]$Token) {
    $what, $arg = $Token -split ':', 2
    switch ($what) {
        'Bar' { Send-Click $S.BarItems[$arg] }
        'Ver' { Send-Click $S.Rows[[int]$arg].Parts[2] }
        'RVer' { Send-Click $S.Rows[[int]$arg].Parts[2] 'Right' }
        'Hover' { Send-Hover $S.Rows[[int]$arg].Border }
        default { Send-Click $S.Rows[[int]$arg].Border }
    }
}
function Get-TestState([string]$When) {
    if ($When -eq 'where') { return ('row {0} ({1})' -f $S.Cur, $S.Rows[$S.Cur].Key) }
    'TOAST: ' + $(if ($ui.Toast.Visibility -eq 'Visible') { $ui.ToastText.Text } else { '-' })
    'PREVIEW: ' + $(if ($S.PopFile) { Split-Path $S.PopFile -Leaf } else { 'none' })
}

$ui.Keys.Text = ''
if ($SelfTestPng) {
    $d = Get-ListNow
    if (-not $d) { 'SELFTEST FAILED: no mod list'; return }
    Use-Data $d
    Move-Cursor 1 9
    Add-Log 'Self-test render.'
    if ($BusyTest) { $S.Muted = $false; Set-Busy $true 'Checking your mods...'; On-Progress 0.45 }   # the loading bar part way
    $fx.SetScrollPos(40)
    if ($ConfirmTest) { Show-Confirm (T 'gui_confirm_title') ("+  " + (T 'plan_install') + "  Minimap`n~  " + (T 'plan_switch') + "  VCCC-DarkMode  ->  VCCC-DarkMode-Silver`n-  " + (T 'plan_remove') + "  VCCC-SkillHUD") '#FF2BD6' { } }
    if ($ToastTest) { Show-Toast ($ToastTest -like 'ok*') $(if ($ToastTest -like 'ok*') { 'Minimap angle set to Top down.' } else { '' }) -Freeze -Close }
    $fx.Frame(1.7, 0)
    for ($i = 0; $i -lt 60; $i++) { $road.Frame(3 + $i / 30, 1 / 30) }   # a couple of seconds in, so the smoke is up
    [void](Use-Headless 960 680)
    Save-Png $ui.Stage 960 680 $SelfTestPng
    "rendered $SelfTestPng"
    return
}
if ($GifOut) {
    # the header as a GIF that loops exactly: 16 s (every layer repeats on that beat: two runs of the pair, one pass
    # of the plane, off screen at the seam), 50 frames a second, recorded after one silent lap; glued together by ffmpeg
    $d = Get-ListNow
    if ($d) { Use-Data $d }
    [void](Use-Headless 960 680)
    $dir = Join-Path $env:TEMP ('vibecheck_gif_' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force $dir | Out-Null
    $road.SetRunCycle(8)
    $road.SetPlaneCrossing(16, 16)   # one crossing per loop, entering as the clip starts and gone as it ends
    $road.SetBuggyStart(21.0)        # and the beach buggy blasts past mid-loop
    $fps = 50   # as smooth as GIFs go (frame times are in hundredths of a second)
    for ($i = 0; $i -lt 16 * $fps; $i++) { $road.Frame($i / $fps, 1 / $fps) }   # a silent lap first, same step size
    for ($i = 0; $i -lt 16 * $fps; $i++) {
        $t = 16 + $i / $fps
        $fx.Frame($t, 1 / $fps)
        $road.Frame($t, 1 / $fps)
        Save-Png $ui.Stage 960 680 (Join-Path $dir ('f{0:D4}.png' -f $i))
    }
    $vf = 'crop=960:230:0:0,split[a][b];[a]palettegen=max_colors=96:stats_mode=full[p];[b][p]paletteuse=dither=none'
    & ffmpeg -v error -y -framerate $fps -i (Join-Path $dir 'f%04d.png') -vf $vf -loop 0 $GifOut
    $ok = $LASTEXITCODE -eq 0
    Remove-Item -Recurse -Force $dir -ErrorAction SilentlyContinue
    if ($ok) { "rendered $GifOut" } else { 'GIF FAILED (is ffmpeg on the PATH?)' }
    return
}
if ($TestKeys) { Start-TestKeys 960 680; return }
Start-GameWatch
$win.Add_ContentRendered({ $fx.Start(); $road.Start(); Initialize-Music (Join-Path $PSScriptRoot 'retro_glitch.wav') 'glitch'; Load-Data })
[void]$win.ShowDialog()
Wait-MusicFade
