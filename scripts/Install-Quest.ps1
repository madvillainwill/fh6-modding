<#
.SYNOPSIS
  The vibecheck mod installer as an old point-and-type adventure game screen (the Quest look): a night street
  outside the ViBECHECK Lounge, our hero in a pink blazer strolls up, the parser line types his commands, the
  answers pop up in a dialog box, and the bouncer lifts the rope once he's shown the loader's name and version.
  Chunky pixel street, sharp text. Square window, easy to read: sections down the left, a checkbox per mod,
  a dropdown for its version, settings as dropdowns.
  Same jobs and back end as every loader: Mod-Menu.ps1's non-interactive modes, so every install still goes through
  Deploy-Mod.ps1 / Restore-Vanilla.ps1 with backups, records and checks.
  Engine: scripts\VML.Core.ps1, menu: scripts\VML.Panel.ps1, tune: scripts\music_quest.mp3 if you have one, else
  tools\make_retro_tune.py --style lounge.
  Keys: Up/Down pick, Space/Enter switch, Left/Right version, Q/E section, A apply, F fix, X remove all,
  P profile, R refresh, T text menu, N normal window, M music, V previews, L log, Esc quit.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-Quest.ps1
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

# The Quest look's scene: an old point-and-type adventure game screen, 24 s, repeating exactly. Night street outside
# the ViBECHECK Lounge: our hero in a pink blazer strolls in from the left, the parser line at the bottom types his
# commands (look at sign, talk to bouncer, show loader), answers pop up in a dialog box, the bouncer lifts the rope
# and the hero walks into the light. The loader's name and version are what he shows at the door. Everything in the
# street is drawn at a quarter of the size and blown up with hard pixel edges; the text stays sharp.
if (-not ('QuestScreen' -as [type])) {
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
public class QuestScreen {
    public const double Loop = 24;
    const double PX = 2.5;                       // native pixels -> screen
    const int NW = 352, NH = 120;                // native size of the street
    Canvas scene; double W, H;
    Image hero, bouncer, cat, sign, rope; BitmapSource[] heroF = new BitmapSource[5], bounceF = new BitmapSource[3], catF = new BitmapSource[2];
    BitmapSource ropeUp, ropeDown;
    Ellipse doorGlow, signGlow, sweep; Ellipse[] steam = new Ellipse[4];
    TextBlock parser, reply, plus, score; Border box;
    string loader = "ViBECHECK MOD LOADER (VML)";
    Stopwatch sw = Stopwatch.StartNew(); double last = -1;

    static Color C(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
    static SolidColorBrush B(string hex) { var b = new SolidColorBrush(C(hex)); b.Freeze(); return b; }
    static double Wrap(double v, double p) { v %= p; if (v < 0) v += p; return v; }
    static double Clamp(double v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }
    static Rectangle R(Canvas into, double x, double y, double w, double h, Brush b) { var r = new Rectangle(); r.Width = w; r.Height = h; r.Fill = b; Canvas.SetLeft(r, x); Canvas.SetTop(r, y); into.Children.Add(r); return r; }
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

    // the street, drawn once at 352 x 120
    static BitmapSource Street() {
        var c = new Canvas();
        string[] sky = { "#0B0618", "#120A26", "#1A0D33", "#24103E" };
        for (int i = 0; i < 4; i++) R(c, 0, i * 11, NW, 11, B(sky[i]));
        var rnd = new Random(7);
        for (int i = 0; i < 40; i++) R(c, rnd.Next(NW), rnd.Next(30), 1, 1, B(rnd.Next(3) == 0 ? "#FFE6FA" : "#6E5A9A"));
        // skyline behind, a few lit windows
        for (int x = 0; x < NW; x += 26) {
            int h = 18 + rnd.Next(22); R(c, x, 44 - h, 24, h, B("#1B1230"));
            for (int k = 0; k < 6; k++) if (rnd.Next(3) == 0) R(c, x + 3 + rnd.Next(18), 46 - h + rnd.Next(h - 4), 2, 2, B("#E8B04A"));
        }
        // the lounge: brick facade, a canopy, the door; the shop next door with its shutter down
        R(c, 150, 14, 160, 74, B("#3A1E35"));
        for (int y = 16; y < 86; y += 4) for (int x = 150 + ((y / 4) % 2) * 4; x < 310; x += 8) R(c, x, y, 7, 3, B("#45233F"));
        R(c, 0, 30, 150, 58, B("#241A30")); R(c, 18, 46, 90, 32, B("#2E2440"));
        for (int y = 47; y < 78; y += 3) R(c, 18, y, 90, 1, B("#3A3050"));
        R(c, 310, 26, 42, 62, B("#20182C"));
        R(c, 248, 50, 26, 38, B("#120A14"));                    // the doorway
        R(c, 250, 52, 22, 36, B("#FFB86A"));                    // the light inside
        R(c, 250, 52, 22, 2, B("#FFE0B0"));
        P(c, B("#7A1B4E"), 236, 44, 286, 44, 292, 50, 230, 50); // the canopy
        R(c, 230, 50, 62, 2, B("#4A0F30"));
        R(c, 168, 20, 124, 22, B("#120814"));                  // the sign board (the neon is its own layer)
        R(c, 168, 20, 124, 1, B("#2A1430")); R(c, 168, 41, 124, 1, B("#2A1430"));
        // the stanchions (the rope is its own sprite)
        R(c, 214, 76, 2, 12, B("#D8B04A")); R(c, 213, 75, 4, 2, B("#F0D070")); R(c, 212, 87, 6, 1, B("#8A6A2A"));
        R(c, 244, 76, 2, 12, B("#D8B04A")); R(c, 243, 75, 4, 2, B("#F0D070")); R(c, 242, 87, 6, 1, B("#8A6A2A"));
        // the lamp post on the left with its pool of light
        R(c, 60, 30, 2, 58, B("#2A2A36")); R(c, 56, 28, 10, 3, B("#3A3A48")); R(c, 58, 31, 6, 1, B("#FFE6A0"));
        // trash can for the cat
        R(c, 128, 76, 12, 12, B("#3A4250")); R(c, 127, 75, 14, 2, B("#4A5262")); R(c, 131, 79, 1, 8, B("#2A303C")); R(c, 136, 79, 1, 8, B("#2A303C"));
        // the sidewalk, the kerb, the street with a manhole
        R(c, 0, 88, NW, 10, B("#3A3446")); for (int x = 0; x < NW; x += 16) R(c, x, 88, 1, 10, B("#2E2A3A"));
        R(c, 0, 98, NW, 2, B("#5A5468"));
        R(c, 0, 100, NW, 20, B("#16131E")); for (int x = 6; x < NW; x += 30) R(c, x, 110, 14, 1, B("#3A3550"));
        E(c, 300, 106, 9, 2.5, B("#2A2636"));
        return Pixelate(c, NW, NH);
    }
    // the pink coupe parked at the kerb, side on, pointing left (in front of the sidewalk, so it's its own layer)
    static BitmapSource Coupe() {
        var c = new Canvas();
        R(c, 70, 92, 64, 10, B("#FF2BD6")); P(c, B("#FF2BD6"), 86, 92, 94, 85, 116, 85, 124, 92);
        P(c, B("#1A1F33"), 89, 92, 95, 87, 104, 87, 104, 92); P(c, B("#1A1F33"), 106, 92, 106, 87, 115, 87, 120, 92);
        R(c, 70, 97, 64, 1, B("#FFFFFF")); R(c, 70, 93, 2, 2, B("#FFF6D8")); R(c, 132, 93, 2, 3, B("#FF2030"));
        E(c, 82, 102, 5, 5, B("#0B0B10")); E(c, 122, 102, 5, 5, B("#0B0B10")); E(c, 82, 102, 2, 2, B("#8A8AA0")); E(c, 122, 102, 2, 2, B("#8A8AA0"));
        return Pixelate(c, NW, NH);
    }
    static BitmapSource Sign(bool lit) {
        var c = new Canvas();
        var t = new TextBlock(); t.Text = "ViBECHECK"; t.FontFamily = new FontFamily("Arial Black"); t.FontSize = 15; t.Foreground = B(lit ? "#FF6FE0" : "#3A1A38");
        Canvas.SetLeft(t, 4); Canvas.SetTop(t, -1); c.Children.Add(t);
        var t2 = new TextBlock(); t2.Text = "LOUNGE"; t2.FontFamily = new FontFamily("Arial"); t2.FontWeight = FontWeights.Bold; t2.FontSize = 6; t2.Foreground = B(lit ? "#7CF5EA" : "#1E3A3A");
        Canvas.SetLeft(t2, 46); Canvas.SetTop(t2, 15); c.Children.Add(t2);
        return Pixelate(c, 120, 22);
    }
    // our hero, 14 x 34: mullet, shades, pink blazer over a white tee, white trousers, loafers; 4 walk frames + standing
    static BitmapSource Hero(int f) {
        var c = new Canvas(); var skin = B("#E8B48C"); var hair = B("#3A2416"); var pink = B("#FF5FC8"); var dark = B("#C2309A"); var wht = B("#F4F1FF");
        int[] la = { 0, 2, 0, -2, 0 }, lb = { 0, -2, 0, 2, 0 };
        int bob = (f == 1 || f == 3) ? 1 : 0;
        R(c, 4 + la[f] * 0.5, 22, 3, 10, wht); R(c, 7 + lb[f] * 0.5, 22, 3, 10, B("#DCD8EA"));            // legs
        R(c, 3 + la[f], 32, 4, 2, B("#1A1A20")); R(c, 7 + lb[f], 32, 4, 2, B("#1A1A20"));                  // loafers
        R(c, 3, 11 + bob, 8, 12, pink); R(c, 6, 11 + bob, 2, 10, wht); R(c, 3, 21 + bob, 8, 1, dark);      // blazer and tee
        R(c, 2, 12 + bob, 2, 9, dark); R(c, 10, 12 + bob, 2, 9, dark);                                      // sleeves
        R(c, 2, 20 + bob, 2, 2, skin); R(c, 10, 20 + bob, 2, 2, skin);                                      // hands
        R(c, 6, 9 + bob, 3, 2, skin);                                                                       // neck
        R(c, 4, 2 + bob, 6, 7, skin); R(c, 4, 1 + bob, 6, 2, hair); R(c, 3, 2 + bob, 2, 7, hair);          // head, mullet
        R(c, 5, 4 + bob, 5, 1.5, B("#0B0B14"));                                                             // shades
        R(c, 6, 11 + bob, 1, 1, B("#F0D070"));                                                              // a gold chain
        return Pixelate(c, 14, 34);
    }
    // the bouncer, 18 x 38: shaved head, shades, black turtleneck; arms folded / nod / arm out to the rope
    static BitmapSource Bouncer(int f) {
        var c = new Canvas(); var skin = B("#8A5A3C"); var blk = B("#121018"); var dk = B("#1E1A26");
        int nod = f == 1 ? 1 : 0;
        R(c, 4, 26, 4, 10, dk); R(c, 10, 26, 4, 10, dk); R(c, 3, 36, 5, 2, blk); R(c, 10, 36, 5, 2, blk);
        R(c, 2, 11, 14, 16, blk);
        if (f == 2) { R(c, 14, 13, 4, 3, blk); R(c, 16, 13, 2, 2, skin); R(c, 2, 16, 4, 6, dk); }
        else { R(c, 3, 16, 12, 4, dk); R(c, 4, 17, 2, 2, skin); R(c, 12, 17, 2, 2, skin); }
        R(c, 6, 3 + nod, 7, 8, skin); R(c, 6, 3 + nod, 7, 1, B("#A0704C")); R(c, 7, 5 + nod, 6, 1.5, B("#05050A"));
        R(c, 8, 9 + nod, 3, 1, B("#5A3A26"));
        return Pixelate(c, 18, 38);
    }
    static BitmapSource Cat(int f) {
        var c = new Canvas(); var blk = B("#0A0A10");
        R(c, 1, 3, 7, 5, blk); R(c, 1, 1, 4, 3, blk); R(c, 1, 0, 1, 1, blk); R(c, 4, 0, 1, 1, blk);
        if (f == 0) { R(c, 2, 2, 1, 1, B("#F0E040")); R(c, 4, 2, 1, 1, B("#F0E040")); }
        R(c, 8, 3 - f, 1, 4, blk); R(c, 9, 2 - f, 1, 2, blk);
        return Pixelate(c, 11, 8);
    }
    static BitmapSource Rope(bool up) {
        var c = new Canvas(); var red = B("#B0123E");
        if (!up) { for (int x = 0; x <= 28; x++) { double y = 2 + 4 * Math.Sin(Math.PI * x / 28); R(c, x, y, 1, 1.6, red); } }
        else { for (int y = 0; y <= 12; y++) R(c, 0, y, 1.6, 1, red); }
        return Pixelate(c, 30, 14);
    }

    public QuestScreen(Canvas scene, double w, double h) {
        this.scene = scene; W = w; H = h;
        var st = Street(); Show(st, 0, 0);
        E(scene, 61 * PX, 60 * PX, 80, 110, Glow(C("#FFD890"), 40));             // the lamp's pool
        doorGlow = E(scene, 261 * PX, 74 * PX, 70, 60, Glow(C("#FFB86A"), 80));
        signGlow = E(scene, 230 * PX, 31 * PX, 190, 50, Glow(C("#FF2BD6"), 70));
        sweep = E(scene, 0, 0, 90, 60, Glow(C("#FFF2D0"), 45));                   // a passing car's headlights on the wall
        sign = Show(Sign(true), 170, 20); var dim = Show(Sign(false), 170, 20); scene.Children.Remove(dim); scene.Children.Insert(scene.Children.IndexOf(sign), dim);
        for (int i = 0; i < 5; i++) heroF[i] = Hero(i);
        for (int i = 0; i < 3; i++) bounceF[i] = Bouncer(i);
        for (int i = 0; i < 2; i++) catF[i] = Cat(i);
        ropeDown = Rope(false); ropeUp = Rope(true);
        rope = Show(ropeDown, 215, 76);
        bouncer = Show(bounceF[0], 276, 50);
        cat = Show(catF[0], 129, 67);
        hero = Show(heroF[4], -20, 54);
        Show(Coupe(), 0, 0);
        for (int i = 0; i < 4; i++) steam[i] = E(scene, 0, 0, 10, 8, B("#9A94B0"));
        // the menu bar
        var bar = new Rectangle(); bar.Width = W; bar.Height = 24; bar.Fill = B("#E9E6F2"); scene.Children.Add(bar);
        var title = new TextBlock(); title.Text = "ViBECHECK Quest"; title.FontFamily = new FontFamily("Consolas"); title.FontWeight = FontWeights.Bold; title.FontSize = 13; title.Foreground = B("#12061F");
        Canvas.SetLeft(title, 10); Canvas.SetTop(title, 4); scene.Children.Add(title);
        score = new TextBlock(); score.Text = "Score: 42 of 222"; score.FontFamily = title.FontFamily; score.FontWeight = FontWeights.Bold; score.FontSize = 13; score.Foreground = B("#12061F");
        Canvas.SetLeft(score, W - 150); Canvas.SetTop(score, 4); scene.Children.Add(score);
        // the parser line
        var pb = new Rectangle(); pb.Width = W; pb.Height = 24; pb.Fill = B("#05040A"); Canvas.SetTop(pb, H - 24); scene.Children.Add(pb);
        parser = new TextBlock(); parser.FontFamily = title.FontFamily; parser.FontSize = 15; parser.Foreground = B("#E9E6F2");
        Canvas.SetLeft(parser, 10); Canvas.SetTop(parser, H - 22); scene.Children.Add(parser);
        // the answer box
        box = new Border(); box.Background = B("#F2EEF8"); box.BorderBrush = B("#C2309A"); box.BorderThickness = new Thickness(3); box.Padding = new Thickness(12, 8, 12, 8); box.Width = 400;
        var inner = new Border(); inner.BorderBrush = B("#12061F"); inner.BorderThickness = new Thickness(1); inner.Padding = new Thickness(10, 6, 10, 6);
        reply = new TextBlock(); reply.FontFamily = title.FontFamily; reply.FontSize = 14; reply.Foreground = B("#12061F"); reply.TextWrapping = TextWrapping.Wrap;
        inner.Child = reply; box.Child = inner; Canvas.SetLeft(box, 22); Canvas.SetTop(box, 40); scene.Children.Add(box);
        plus = new TextBlock(); plus.Text = "+5"; plus.FontFamily = new FontFamily("Arial Black"); plus.FontSize = 18; plus.Foreground = B("#FFE070");
        plus.Effect = new DropShadowEffect { Color = C("#000000"), BlurRadius = 2, ShadowDepth = 1.5, Opacity = 1 }; scene.Children.Add(plus);
    }

    public void SetBanner(string text) { loader = text; }
    public void Start() { CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) { double t = sw.Elapsed.TotalSeconds; double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t; Frame(t, dt); }

    // what the parser types and what the game says back: (typing starts, enter, answer up, answer down)
    static readonly double[][] Beats = { new[] { 1.2, 2.8, 3.0, 6.4 }, new[] { 6.9, 8.7, 8.9, 12.6 }, new[] { 13.0, 14.6, 14.8, 18.6 } };
    static readonly string[] Cmd = { "look at sign", "talk to bouncer", "show loader" };
    string Answer(int i) {
        if (i == 0) return "The ViBECHECK Lounge. The neon buzzes a little off-key, which is how you know it's the good place.";
        if (i == 1) return "Bouncer: \"Nice blazer. Name's on the list or you're on the kerb.\"";
        return "You show him " + loader + ". He nods slowly and unhooks the rope.";
    }

    public void Frame(double t, double dt) {
        double c = Wrap(t, Loop);
        // the hero's walk: in from the left, up to the rope, then through the door
        double hx; bool walking;
        if (c < 5.0) { hx = -20 + (120 + 20) * (c / 5.0); walking = true; }
        else if (c < 7.0) { hx = 120; walking = false; }
        else if (c < 9.2) { hx = 120 + 74 * ((c - 7.0) / 2.2); walking = true; }
        else if (c < 19.2) { hx = 194; walking = false; }
        else if (c < 21.6) { hx = 194 + 60 * ((c - 19.2) / 2.4); walking = true; }
        else { hx = 254; walking = false; }
        int step = (int)(Wrap(c, 0.6) / 0.15);
        hero.Source = heroF[walking ? step : 4];
        Canvas.SetLeft(hero, Math.Round(hx) * PX);
        hero.Opacity = c < 20.6 ? 1 : Clamp((21.8 - c) / 1.2);
        // the bouncer nods when he's shown the loader, then lifts the rope
        bouncer.Source = bounceF[(c > 15.4 && c < 15.9) ? 1 : (c > 18.6 && c < 21.8) ? 2 : 0];
        rope.Source = (c > 18.8 && c < 22.2) ? ropeUp : ropeDown;
        cat.Source = catF[Wrap(c, 4) > 3.6 ? 1 : 0];
        // the parser line types each command, then clears; a block cursor blinks
        string line = ""; double score5 = 0;
        for (int i = 0; i < 3; i++) {
            double a = Beats[i][0], en = Beats[i][1];
            if (c >= a && c < en) { int n = (int)Math.Min(Cmd[i].Length, (c - a) / ((en - a - 0.25) / Cmd[i].Length)); line = Cmd[i].Substring(0, n); }
        }
        parser.Text = "> " + line + (Wrap(c, 0.5) < 0.3 ? "_" : " ");
        int shown = -1; double fade = 0;
        for (int i = 0; i < 3; i++) if (c >= Beats[i][2] && c < Beats[i][3]) { shown = i; fade = Math.Min(Clamp((c - Beats[i][2]) / 0.12), Clamp((Beats[i][3] - c) / 0.12)); }
        if (shown >= 0) { reply.Text = Answer(shown); box.Opacity = fade; box.Visibility = Visibility.Visible; } else box.Visibility = Visibility.Hidden;
        double pf = Clamp((c - 15.0) / 1.4);
        plus.Opacity = (c > 15.0 && c < 16.4) ? 1 - pf * pf : 0;
        Canvas.SetLeft(plus, (hx + 2) * PX); Canvas.SetTop(plus, (50 - 10 * pf) * PX);
        score.Text = c > 15.0 && c < 23.0 ? "Score: 47 of 222" : "Score: 42 of 222";
        // the neon flickers twice every 8 s, the door light breathes, steam off the manhole, a car's lights sweep by
        double ph = Wrap(c, 8);
        sign.Opacity = (ph > 6.1 && ph < 6.2) || (ph > 6.35 && ph < 6.42) ? 0.15 : 1;
        signGlow.Opacity = sign.Opacity * (0.85 + 0.15 * Math.Sin(2 * Math.PI * c / 2));
        doorGlow.Opacity = 0.8 + 0.2 * Math.Sin(2 * Math.PI * c / 3) + (c > 19.2 && c < 22 ? 0.4 * Math.Sin(Math.PI * (c - 19.2) / 2.8) : 0);
        for (int i = 0; i < 4; i++) {
            double a = Wrap(c / 3 + i / 4.0, 1);
            steam[i].Width = (14 + 30 * a) * 1.2; steam[i].Height = 14 + 30 * a; steam[i].Opacity = 0.22 * Math.Sin(Math.PI * a);
            Canvas.SetLeft(steam[i], 300 * PX - steam[i].Width / 2 + 10 * a); Canvas.SetTop(steam[i], 104 * PX - 50 * a - steam[i].Height / 2);
        }
        double sp = Wrap(c - 10, 24);
        sweep.Opacity = sp < 2.0 ? Math.Sin(Math.PI * sp / 2.0) : 0;
        Canvas.SetLeft(sweep, -120 + sp / 2.0 * (W + 240) - 90); Canvas.SetTop(sweep, 60 * PX - 60);
    }
}
'@
}

$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="VML quest" Width="896" Height="919" MinWidth="460" MinHeight="470" WindowStartupLocation="CenterScreen"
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
        <Canvas.Background><SolidColorBrush Color="#0B0618"/></Canvas.Background>
      </Canvas>
      <Canvas x:Name="Logo" Grid.Row="0"/>
      <TextBlock x:Name="Presents" Grid.Row="0" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,6,0,0" FontSize="13" FontStyle="Italic" FontWeight="SemiBold" Foreground="#C2309A" Text="madvillainwill presents"/>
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
$icon = Join-Path $Root 'tools\launcher\vibecheck_quest.ico'   # its own icon (tools\make_loader_icons.py)
if (-not (Test-Path -LiteralPath $icon)) { $icon = Join-Path $Root 'tools\launcher\vibecheck.ico' }
if (Test-Path -LiteralPath $icon) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$icon) } catch { } }

$VmlName = 'quest'
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
. (Join-Path $PSScriptRoot 'VML.Panel.ps1')

# ---- the attract screen ----
$fx = New-Object QuestScreen $ui.Scene, 880, 300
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
    $fx.Frame($(if ($SceneAt) { [double]$SceneAt } else { 10.0 }), 0)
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
    for ($i = 0; $i -lt [QuestScreen]::Loop * $fps; $i++) {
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
$win.Add_ContentRendered({ $fx.Start(); Initialize-Music (Join-Path $PSScriptRoot 'lounge_tune.wav') 'lounge'; Load-Data })
[void]$win.ShowDialog()
Wait-MusicFade
