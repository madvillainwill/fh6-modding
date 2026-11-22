<#
.SYNOPSIS
  The vibecheck mod installer as a 90s arcade racer's attract screen: a striped sunset sun, mountains drifting
  with the bends, a road rushing at you with kerbs and lamp posts, a chrome ViBECHECK with a palette-cycling
  edge, and the installers' lo-fi 8-bit tune (M mutes it). Square window, easy to read: section tabs, a checkbox per
  mod, a dropdown for its version, settings as dropdowns.
  Same jobs and back end as the normal window (Install-Gui.ps1): Mod-Menu.ps1's non-interactive modes, so every
  install still goes through Deploy-Mod.ps1 / Restore-Vanilla.ps1 with backups, records and checks.
  Engine: scripts\VML.Core.ps1, menu: scripts\VML.Panel.ps1, tune: tools\make_retro_tune.py --style glitch (shared by every installer window).
  Keys: Up/Down pick, Space/Enter switch, Left/Right version, Q/E section, A apply, F fix, X remove all,
  P profile, R refresh, T text menu, N normal window, M music, V previews, L log, Esc quit.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-Arcade.ps1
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
    [string]$TestKeys          # dummy-folder test: no window, press these keys/tokens, print the log
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Xaml

$Root = Split-Path $PSScriptRoot -Parent
$Menu = Join-Path $PSScriptRoot 'Mod-Menu.ps1'
$Pass = ''
if ($ConfigPath) { $Pass += " -ConfigPath `"$ConfigPath`"" }
if ($ModsPath) { $Pass += " -ModsPath `"$ModsPath`"" }

# The attract-screen scene runs every frame, so it lives in C#. A pseudo-3D road like the old arcade racers:
# each 2-pixel strip below the horizon gets a depth, and alternating segments of road, kerb and verge slide
# towards you; the road bends with a slow sine and the mountains drift the other way.
if (-not ('ArcadeFx' -as [type])) {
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
public class ArcadeFx {
    Canvas scene; double W, H, horizon, hr;
    Ellipse sun; double sunR = 112, sunX, sunY;
    Polygon far1, near1; double farW, mountShift;
    Rectangle[] ground, road, kerbL, kerbR, line; int rows;
    Rectangle[] poles; Ellipse[] glows; double[] postZ; int[] postSide;
    Ellipse[] stars; double[] starPhase;
    SolidColorBrush edge; TranslateTransform shine;
    Color[] cycle;
    double travel, last = -1, curve, curveAcc;
    Stopwatch sw = Stopwatch.StartNew();
    const double Focal = 900;

    static Color C(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
    static Color Lerp(Color a, Color b, double f) {
        if (f < 0) f = 0; if (f > 1) f = 1;
        return Color.FromRgb((byte)(a.R + (b.R - a.R) * f), (byte)(a.G + (b.G - a.G) * f), (byte)(a.B + (b.B - a.B) * f));
    }
    static SolidColorBrush B(Color c) { return new SolidColorBrush(c); }
    Color haze = C("#FF8A5B");

    public ArcadeFx(Canvas scene, double w, double h, double horizon) {
        this.scene = scene; W = w; H = h; this.horizon = horizon; hr = h - horizon;
        var rnd = new Random(21);
        // stars in the upper sky
        stars = new Ellipse[28]; starPhase = new double[28];
        for (int i = 0; i < stars.Length; i++) {
            var e = new Ellipse(); e.Width = e.Height = (i % 4 == 0) ? 2 : 1.4; e.Fill = Brushes.White;
            Canvas.SetLeft(e, rnd.NextDouble() * W); Canvas.SetTop(e, rnd.NextDouble() * horizon * 0.55);
            starPhase[i] = rnd.NextDouble() * 6.28; scene.Children.Add(e); stars[i] = e;
        }
        // the sun: yellow to pink, sliced by stripes that drift down
        sunX = W / 2; sunY = horizon - 6;
        sun = new Ellipse(); sun.Width = sun.Height = sunR * 2;
        var sg = new LinearGradientBrush(); sg.StartPoint = new Point(0, 0); sg.EndPoint = new Point(0, 1);
        sg.GradientStops.Add(new GradientStop(C("#FFE66B"), 0)); sg.GradientStops.Add(new GradientStop(C("#FF9A4D"), 0.32));
        sg.GradientStops.Add(new GradientStop(C("#FF2BD6"), 0.55)); sg.GradientStops.Add(new GradientStop(C("#B0179E"), 0.7));
        sun.Fill = sg;
        Canvas.SetLeft(sun, sunX - sunR); Canvas.SetTop(sun, sunY - sunR);
        scene.Children.Add(sun);
        // two mountain ranges, made periodic so they can drift forever
        far1 = Range(rnd, 26, 46, C("#3B145E")); near1 = Range(rnd, 18, 26, C("#220B3D"));
        farW = W;
        scene.Children.Add(far1); scene.Children.Add(near1);
        // the road, one set of strips per 2 px below the horizon
        rows = (int)(hr / 2);
        ground = new Rectangle[rows]; road = new Rectangle[rows]; kerbL = new Rectangle[rows]; kerbR = new Rectangle[rows]; line = new Rectangle[rows];
        for (int i = 0; i < rows; i++) {
            ground[i] = Strip(); road[i] = Strip(); kerbL[i] = Strip(); kerbR[i] = Strip(); line[i] = Strip();
            ground[i].Width = W; Canvas.SetLeft(ground[i], 0);
        }
        // lamp posts with pink glows, both sides
        int np = 8; poles = new Rectangle[np]; glows = new Ellipse[np]; postZ = new double[np]; postSide = new int[np];
        for (int i = 0; i < np; i++) {
            var p = new Rectangle(); p.Fill = B(C("#1A0F2E")); scene.Children.Add(p); poles[i] = p;
            var g = new Ellipse();
            var rg = new RadialGradientBrush(); rg.GradientStops.Add(new GradientStop(C("#FFFFE3F7"), 0)); rg.GradientStops.Add(new GradientStop(C("#CCFF2BD6"), 0.35)); rg.GradientStops.Add(new GradientStop(C("#00FF2BD6"), 1));
            g.Fill = rg; scene.Children.Add(g); glows[i] = g;
            postZ[i] = 40 + i * (Focal / 1.2 / np); postSide[i] = (i % 2 == 0) ? -1 : 1;
        }
        cycle = new Color[] { C("#FF2BD6"), C("#FFB347"), C("#FFF07A"), C("#00D1C1"), C("#A66BFF") };
    }
    Polygon Range(Random rnd, int peaks, double amp, Color c) {
        var pg = new Polygon(); pg.Fill = B(c);
        var pts = new PointCollection();
        double[] hts = new double[peaks];
        for (int i = 0; i < peaks; i++) hts[i] = amp * (0.35 + rnd.NextDouble() * 0.65);
        pts.Add(new Point(0, horizon + 1));
        for (int rep = 0; rep < 3; rep++)
            for (int i = 0; i < peaks; i++) {
                double x = (rep * peaks + i) * (W / peaks);
                pts.Add(new Point(x, horizon - hts[i]));
                pts.Add(new Point(x + W / peaks / 2, horizon - hts[i] * (0.45 + 0.2 * ((i * 7) % 3))));
            }
        pts.Add(new Point(3 * W, horizon - hts[0])); pts.Add(new Point(3 * W, horizon + 1));
        pg.Points = pts; pg.RenderTransform = new TranslateTransform();
        return pg;
    }
    Rectangle Strip() { var r = new Rectangle(); r.Height = 2.6; scene.Children.Add(r); return r; }

    // the chrome logo: shadow, chrome fill, a palette-cycling edge and a shine band that sweeps across
    public void BuildLogo(Canvas into, string text, string fontFamily, double size, double x, double y) {
        into.Children.Clear();
        var tf = new Typeface(new FontFamily(fontFamily), FontStyles.Italic, FontWeights.Black, FontStretches.Normal);
        var ft = new FormattedText(text, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, tf, size, Brushes.White, 1.0);
        var geo = ft.BuildGeometry(new Point(0, 0));
        double w = ft.WidthIncludingTrailingWhitespace;
        var skew = new SkewTransform(-14, 0); // racing lean
        var shadow = new Path(); shadow.Data = geo; shadow.Fill = B(C("#1A0533")); shadow.RenderTransform = skew;
        Canvas.SetLeft(shadow, x - w / 2 + 5); Canvas.SetTop(shadow, y + 5);
        var chrome = new LinearGradientBrush(); chrome.StartPoint = new Point(0, 0); chrome.EndPoint = new Point(0, 1);
        chrome.GradientStops.Add(new GradientStop(C("#FFFFFF"), 0)); chrome.GradientStops.Add(new GradientStop(C("#CDE7FF"), 0.38));
        chrome.GradientStops.Add(new GradientStop(C("#3A2C8C"), 0.5)); chrome.GradientStops.Add(new GradientStop(C("#8A5CFF"), 0.66));
        chrome.GradientStops.Add(new GradientStop(C("#FF8AE8"), 1));
        edge = B(cycle[0]);
        var body = new Path(); body.Data = geo; body.Fill = chrome; body.Stroke = edge; body.StrokeThickness = 3; body.StrokeLineJoin = PenLineJoin.Round; body.RenderTransform = skew;
        Canvas.SetLeft(body, x - w / 2); Canvas.SetTop(body, y);
        var sh = new LinearGradientBrush(); sh.StartPoint = new Point(0, 0); sh.EndPoint = new Point(1, 0.3);
        sh.GradientStops.Add(new GradientStop(Color.FromArgb(0, 255, 255, 255), 0.40)); sh.GradientStops.Add(new GradientStop(Color.FromArgb(200, 255, 255, 255), 0.5));
        sh.GradientStops.Add(new GradientStop(Color.FromArgb(0, 255, 255, 255), 0.60));
        shine = new TranslateTransform(-1.2, 0); sh.RelativeTransform = shine;
        var gloss = new Path(); gloss.Data = geo; gloss.Fill = sh; gloss.RenderTransform = skew;
        Canvas.SetLeft(gloss, x - w / 2); Canvas.SetTop(gloss, y);
        into.Children.Add(shadow); into.Children.Add(body); into.Children.Add(gloss);
    }

    public void Start() { CompositionTarget.Rendering += OnFrame; }
    public void Stop() { CompositionTarget.Rendering -= OnFrame; }
    void OnFrame(object s, EventArgs e) {
        double t = sw.Elapsed.TotalSeconds;
        double dt = last < 0 ? 0 : Math.Min(0.1, t - last); last = t;
        Frame(t, dt);
    }

    double RoadX(double dy) { return W / 2 + curve * Math.Pow(1 - dy / hr, 2.2) * 260; }

    public void Frame(double t, double dt) {
        travel += dt * 95;
        curve = Math.Sin(t * 0.21) * 0.9 + Math.Sin(t * 0.07) * 0.35;
        curveAcc += curve * dt * 22;
        // sky bits
        for (int i = 0; i < stars.Length; i++) stars[i].Opacity = 0.35 + 0.65 * Math.Abs(Math.Sin(t * 1.3 + starPhase[i]));
        // the sun's stripes: thicker towards the horizon, drifting down
        var stripes = new GeometryGroup();
        double spacing = 13, off = (t * 9) % spacing;
        for (double yy = sunR * 0.92 + off; yy < sunR * 2; yy += spacing) {
            double k = (yy - sunR * 0.9) / (sunR * 1.1);
            stripes.Children.Add(new RectangleGeometry(new Rect(0, yy, sunR * 2, 1 + k * 7)));
        }
        var visible = new RectangleGeometry(new Rect(0, 0, sunR * 2, sunR + 6));
        sun.Clip = new CombinedGeometry(GeometryCombineMode.Exclude, visible, stripes);
        // mountains drift against the bend (near ones faster)
        double fs = -(curveAcc * 0.6) % W; if (fs > 0) fs -= W;
        double ns = -(curveAcc * 1.2) % W; if (ns > 0) ns -= W;
        ((TranslateTransform)far1.RenderTransform).X = fs;
        ((TranslateTransform)near1.RenderTransform).X = ns;
        // the road
        Color gA = C("#1C0C33"), gB = C("#150928"), rA = C("#2E2645"), rB = C("#272040");
        Color kA = C("#FF2BD6"), kB = C("#F4F1FF");
        for (int i = 0; i < rows; i++) {
            double dy = (i + 1) * 2;
            double z = Focal / dy;
            bool odd = (Math.Floor((z + travel) / 5) % 2) == 0;
            double fog = Math.Min(1, 6 / dy);            // the far end melts into the horizon haze
            double y = horizon + dy - 2;
            double hw = 470 * dy / hr, cx = RoadX(dy), kw = Math.Max(1, hw * 0.09);
            ground[i].Fill = B(Lerp(odd ? gA : gB, haze, fog * 0.8)); Canvas.SetTop(ground[i], y);
            road[i].Fill = B(Lerp(odd ? rA : rB, haze, fog * 0.7)); road[i].Width = hw * 2; Canvas.SetLeft(road[i], cx - hw); Canvas.SetTop(road[i], y);
            var kc = B(Lerp(odd ? kA : kB, haze, fog * 0.6));
            kerbL[i].Fill = kc; kerbL[i].Width = kw; Canvas.SetLeft(kerbL[i], cx - hw - kw * 0.5); Canvas.SetTop(kerbL[i], y);
            kerbR[i].Fill = kc; kerbR[i].Width = kw; Canvas.SetLeft(kerbR[i], cx + hw - kw * 0.5); Canvas.SetTop(kerbR[i], y);
            double lw = Math.Max(0.6, hw * 0.022);
            line[i].Fill = B(Lerp(C("#FFFFFF"), haze, fog));
            line[i].Width = lw; line[i].Opacity = odd ? 0.85 : 0; Canvas.SetLeft(line[i], cx - lw / 2); Canvas.SetTop(line[i], y);
        }
        // lamp posts come at you, far ones drawn first
        for (int i = 0; i < poles.Length; i++) {
            postZ[i] -= dt * 95;
            if (postZ[i] < 7) { postZ[i] += Focal / 1.2; postSide[i] = -postSide[i]; }
            double dy = Focal / postZ[i];
            if (dy > hr + 40 || dy < 1) { poles[i].Opacity = 0; glows[i].Opacity = 0; continue; }
            double sc = dy / hr, hw = 470 * sc, x = RoadX(Math.Min(dy, hr)) + postSide[i] * hw * 1.32;
            double ph = 210 * sc, pw = Math.Max(1, 7 * sc), gr = 26 * sc + 2;
            double yb = horizon + dy;
            poles[i].Opacity = Math.Min(1, sc * 3); glows[i].Opacity = poles[i].Opacity;
            poles[i].Width = pw; poles[i].Height = ph; Canvas.SetLeft(poles[i], x - pw / 2); Canvas.SetTop(poles[i], yb - ph);
            glows[i].Width = glows[i].Height = gr * 2; Canvas.SetLeft(glows[i], x - gr); Canvas.SetTop(glows[i], yb - ph - gr * 0.6);
            Panel.SetZIndex(poles[i], (int)dy + 2000); Panel.SetZIndex(glows[i], (int)dy + 2001);
        }
        // the logo's edge cycles through the palette; the shine sweeps every few seconds
        if (edge != null) {
            double p = (t * 1.6) % cycle.Length; int a = (int)p;
            edge.Color = Lerp(cycle[a], cycle[(a + 1) % cycle.Length], p - a);
            shine.X = -1.2 + ((t % 4.5) / 1.1) * 2.4;
        }
    }
}
'@
}

$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="VML arcade" Width="896" Height="919" MinWidth="460" MinHeight="470" WindowStartupLocation="CenterScreen"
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
    <!-- buttons and tabs are leaning plates, like a racer's menus -->
    <Style TargetType="Button">
      <Setter Property="Foreground" Value="#E6E1FA"/>
      <Setter Property="Background" Value="#1C1533"/>
      <Setter Property="BorderBrush" Value="#43357A"/>
      <Setter Property="FontWeight" Value="SemiBold"/>
      <Setter Property="FontSize" Value="13"/>
      <Setter Property="Padding" Value="14,6"/>
      <Setter Property="Margin" Value="0,0,8,6"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="Button">
            <Border x:Name="b" Background="{TemplateBinding Background}" BorderBrush="{TemplateBinding BorderBrush}" BorderThickness="1.5" Padding="{TemplateBinding Padding}">
              <Border.RenderTransform><SkewTransform AngleX="-12"/></Border.RenderTransform>
              <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/>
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
    <Style x:Key="P.Tab" TargetType="Button" BasedOn="{StaticResource {x:Type Button}}">
      <Setter Property="FontSize" Value="13.5"/>
      <Setter Property="FontStyle" Value="Italic"/>
      <Setter Property="Padding" Value="12,6"/>
      <Setter Property="Margin" Value="0,0,5,4"/>
      <Setter Property="Foreground" Value="#B9B1D9"/>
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
        <Canvas.Background>
          <LinearGradientBrush StartPoint="0,0" EndPoint="0,1">
            <GradientStop Color="#0B0420" Offset="0"/>
            <GradientStop Color="#2A0C52" Offset="0.3"/>
            <GradientStop Color="#7A1A7E" Offset="0.48"/>
            <GradientStop Color="#E0457A" Offset="0.56"/>
            <GradientStop Color="#FF8A5B" Offset="0.6"/>
            <GradientStop Color="#150928" Offset="0.61"/>
          </LinearGradientBrush>
        </Canvas.Background>
      </Canvas>
      <Canvas x:Name="Logo" Grid.Row="0"/>
      <TextBlock x:Name="Presents" Grid.Row="0" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,10,0,0" FontSize="13" FontStyle="Italic" Foreground="#FFC2F1" Text="madvillainwill presents"/>
      <TextBlock x:Name="Select" Grid.Row="0" HorizontalAlignment="Center" VerticalAlignment="Bottom" Margin="0,0,0,14" FontSize="16" FontWeight="Bold" FontStyle="Italic" Foreground="#FFD23F">
        <TextBlock.Effect><DropShadowEffect Color="#000000" BlurRadius="6" ShadowDepth="0" Opacity="0.9"/></TextBlock.Effect>
      </TextBlock>
      <Border Grid.Row="0" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,116,0,0" Background="#E612061F" BorderBrush="#00D1C1" BorderThickness="1.5" Padding="16,3">
        <Border.RenderTransform><SkewTransform AngleX="-14"/></Border.RenderTransform>
        <TextBlock x:Name="Sub" FontSize="15" FontWeight="Bold" FontStyle="Italic" Foreground="#F4F1FF"/>
      </Border>
      <!-- the menu -->
      <Border Grid.Row="1" Margin="18,10,18,0" Background="#F20C0818" BorderBrush="#3A2C63" BorderThickness="1.5">
        <Grid>
          <Grid.RowDefinitions>
            <RowDefinition Height="Auto"/>
            <RowDefinition Height="*"/>
          </Grid.RowDefinitions>
          <WrapPanel x:Name="Tabs" Margin="16,12,10,6"/>
          <Grid Grid.Row="1">
            <ScrollViewer x:Name="ListScroll" VerticalScrollBarVisibility="Auto" Focusable="False" Margin="6,2,6,8">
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
                <TextBlock x:Name="BusyText" FontSize="26" FontWeight="Bold" FontStyle="Italic" Foreground="#FF2BD6" HorizontalAlignment="Center"/>
                <TextBlock x:Name="BusyHint" FontSize="13" Foreground="#8E86A8" HorizontalAlignment="Center" Margin="0,10,0,0" TextWrapping="Wrap" MaxWidth="560" TextAlignment="Center"/>
                <Button x:Name="BusyMusic" Style="{StaticResource Primary}" HorizontalAlignment="Center" Margin="0,22,0,0" Visibility="Collapsed"/>
              </StackPanel>
            </Border>
          </Grid>
        </Grid>
      </Border>
      <TextBlock x:Name="Info" Grid.Row="2" Margin="24,8,24,0" Foreground="#B9B1D9" FontSize="13" TextWrapping="Wrap" MaxHeight="36" TextTrimming="CharacterEllipsis"/>
      <TextBlock x:Name="Status" Grid.Row="3" Margin="24,4,24,0" Foreground="#00D1C1" FontSize="13" TextTrimming="CharacterEllipsis"/>
      <WrapPanel Grid.Row="4" Margin="24,8,16,0">
        <Button x:Name="BtnApply" Style="{StaticResource Primary}"/>
        <Button x:Name="BtnFix"/>
        <Button x:Name="BtnRemoveAll"/>
        <Button x:Name="BtnProfile"/>
        <Button x:Name="BtnRefresh"/>
        <Button x:Name="BtnText"/>
        <Button x:Name="BtnNormal"/>
        <Button x:Name="BtnMusic"/>
        <Button x:Name="BtnPreviews"/>
        <Button x:Name="BtnLog"/>
        <Button x:Name="BtnQuit"/>
      </WrapPanel>
      <TextBlock x:Name="Keys" Grid.Row="5" HorizontalAlignment="Center" Margin="0,2,0,10" Foreground="#5E5680" FontSize="12"/>
      <!-- the cards -->
      <Border x:Name="Shade" Grid.RowSpan="6" Background="#C8000000" Visibility="Collapsed"/>
      <Border x:Name="ConfirmCard" Grid.RowSpan="6" HorizontalAlignment="Center" VerticalAlignment="Center" Visibility="Collapsed"
              Background="#0E0A1E" BorderBrush="#FF2BD6" BorderThickness="2" Padding="26,18" MinWidth="440" MaxWidth="760">
        <StackPanel>
          <TextBlock x:Name="ConfirmHead" FontSize="26" FontWeight="Bold" FontStyle="Italic" Foreground="#FFFFFF" Margin="0,0,0,10"/>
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
            <TextBlock x:Name="ToastText" FontSize="40" FontWeight="Bold" FontStyle="Italic" Foreground="#FFFFFF" HorizontalAlignment="Center"/>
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
$icon = Join-Path $Root 'tools\launcher\vibecheck.ico'
if (Test-Path -LiteralPath $icon) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$icon) } catch { } }

$VmlName = 'arcade'
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
. (Join-Path $PSScriptRoot 'VML.Panel.ps1')

# ---- the attract screen ----
$fx = New-Object ArcadeFx $ui.Scene, 880, 300, 183
$fx.BuildLogo($ui.Logo, 'ViBECHECK', 'Arial Black', 82, 440, 22)
# SELECT YOUR MODS blinks like an insert-coin line
$selBlink = New-Object Windows.Threading.DispatcherTimer
$selBlink.Interval = [TimeSpan]::FromMilliseconds(600)
$selBlink.Add_Tick({ $ui.Select.Opacity = if ($ui.Select.Opacity -gt 0.5) { 0.15 } else { 1 } })
function On-LookData {
    $ui.Sub.Text = (Get-LoaderName) -replace '^ViBECHECK ', ''
    $ui.Select.Text = T 'arcade_select'
}
$win.Add_Closing({
    param($sender, $e)
    if ($S.Child) { $e.Cancel = $true; return }   # never walk away from a running install
    $fx.Stop()
    if ($S.Player) { try { $S.Player.Stop(); $S.Player.Close() } catch { } }
})

$ui.Keys.Text = ''
if ($SelfTestPng) {
    $d = Get-ListNow
    if (-not $d) { 'SELFTEST FAILED: no mod list'; return }
    Use-Data $d
    if ($Tab) { Show-Tab $S.TabList[[int]$Tab].Key }
    if ($Pnl.Rows.Count -gt 1) { Select-PanelRow 1 }
    Add-Log 'Self-test render.'
    if ($BusyTest) { $S.Muted = $false; Set-Busy $true 'LOADING...' }
    if ($ConfirmTest) { Show-Confirm (T 'gui_confirm_title') ("+  " + (T 'plan_install') + "  Minimap`n~  " + (T 'plan_switch') + "  VCCC-DarkMode  ->  VCCC-DarkMode-Silver`n-  " + (T 'plan_remove') + "  VCCC-SkillHUD") '#FF2BD6' { } }
    if ($ToastTest) { Show-Toast ($ToastTest -like 'ok*') $(if ($ToastTest -like 'ok*') { 'Minimap angle set to Top down.' } else { '' }) -Freeze -Close }
    $fx.Frame(2.4, 0.5)
    [void](Use-Headless 880 880)
    Save-Png $ui.Stage 880 880 $SelfTestPng
    "rendered $SelfTestPng"
    return
}
if ($TestKeys) { Start-TestKeys 880 880; return }
Start-GameWatch
$win.Add_ContentRendered({ $fx.Start(); $selBlink.Start(); Initialize-Music (Join-Path $PSScriptRoot 'retro_glitch.wav') 'glitch'; Load-Data })
[void]$win.ShowDialog()
