<#
.SYNOPSIS
  The vibecheck mod installer in a window shaped like the word ViBECHECK: giant letters (they drop in one by
  one, then shimmer, with a palette-cycling outline) sitting on a dark glass panel that holds the menu.
  Everything around the letters is see-through and clicks go through it; drag the window by the letters.
  Same jobs and back end as the normal window (Install-Gui.ps1): Mod-Menu.ps1's non-interactive modes, so every
  install still goes through Deploy-Mod.ps1 / Restore-Vanilla.ps1 with backups, records and checks.
  Engine: scripts\VML.Core.ps1, menu: scripts\VML.Panel.ps1, tune: make_retro_tune.py --style glitch (shared by every installer window).
  Keys: Up/Down pick, Space/Enter switch, Left/Right version, Q/E section, A apply, F fix, X remove all,
  P profile, R refresh, T text menu, N normal window, M music, V previews, L log, Esc quit.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-Throwback.ps1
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
    [string]$Scene,            # night (default: the letters are windows onto a city at night) / day; default is the last one picked
    [string]$CloseTest         # close test: an invisible window plays this (silent) track, the X is clicked after 4 s, the log says what the music did
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Xaml

$Root = Split-Path $PSScriptRoot -Parent
$Menu = Join-Path $PSScriptRoot 'Mod-Menu.ps1'
$Pass = ''
if ($ConfigPath) { $Pass += " -ConfigPath `"$ConfigPath`"" }
if ($ModsPath) { $Pass += " -ModsPath `"$ModsPath`"" }

$BaseW = 1320; $BaseH = 800
$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="VML logo" Width="1320" Height="800" WindowStyle="None" AllowsTransparency="True" Background="Transparent"
        ResizeMode="CanMinimize" WindowStartupLocation="CenterScreen"
        Foreground="#EEF0F4" FontFamily="Segoe UI" FontSize="15" UseLayoutRounding="True" TextOptions.TextFormattingMode="Display">
  <Window.Resources>
    <SolidColorBrush x:Key="P.Ink" Color="#EEF0F4"/>
    <SolidColorBrush x:Key="P.Dim" Color="#7D8590"/>
    <SolidColorBrush x:Key="P.Accent" Color="#C9A6FF"/>
    <SolidColorBrush x:Key="P.Change" Color="#FFD23F"/>
    <SolidColorBrush x:Key="P.Danger" Color="#FF4A4A"/>
    <LinearGradientBrush x:Key="P.RowSel" StartPoint="0,0" EndPoint="1,0">
      <GradientStop Color="#40FF2BD6" Offset="0"/>
      <GradientStop Color="#1AA66BFF" Offset="0.55"/>
      <GradientStop Color="#0000D1C1" Offset="1"/>
    </LinearGradientBrush>
    <LinearGradientBrush x:Key="Vibe" StartPoint="0,0" EndPoint="1,0">
      <GradientStop Color="#FF2BD6" Offset="0"/>
      <GradientStop Color="#A66BFF" Offset="0.55"/>
      <GradientStop Color="#00D1C1" Offset="1"/>
    </LinearGradientBrush>
    <Style TargetType="Button">
      <Setter Property="Foreground" Value="#E6E8EC"/>
      <Setter Property="Background" Value="#1A1A22"/>
      <Setter Property="BorderBrush" Value="#30FFFFFF"/>
      <Setter Property="FontSize" Value="13"/>
      <Setter Property="FontWeight" Value="SemiBold"/>
      <Setter Property="Padding" Value="14,6"/>
      <Setter Property="Margin" Value="0,0,8,6"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="Button">
            <Border x:Name="b" Background="{TemplateBinding Background}" BorderBrush="{TemplateBinding BorderBrush}" BorderThickness="1" CornerRadius="15" Padding="{TemplateBinding Padding}">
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
      <Setter Property="Background" Value="{StaticResource Vibe}"/>
      <Setter Property="BorderBrush" Value="#80FFFFFF"/>
      <Setter Property="Foreground" Value="#0B0B10"/>
      <Setter Property="FontWeight" Value="Bold"/>
      <Setter Property="FontSize" Value="14"/>
      <Setter Property="Padding" Value="20,7"/>
    </Style>
    <Style x:Key="Chrome" TargetType="Button" BasedOn="{StaticResource {x:Type Button}}">
      <Setter Property="Padding" Value="0"/>
      <Setter Property="Width" Value="30"/>
      <Setter Property="Height" Value="30"/>
      <Setter Property="Margin" Value="6,0,0,0"/>
      <Setter Property="FontSize" Value="14"/>
    </Style>
    <Style x:Key="P.Tab" TargetType="Button" BasedOn="{StaticResource {x:Type Button}}">
      <Setter Property="FontSize" Value="13.5"/>
      <Setter Property="Padding" Value="16,6"/>
      <Setter Property="Margin" Value="0,0,6,4"/>
      <Setter Property="Foreground" Value="#AEB4BD"/>
      <Setter Property="Background" Value="#14141A"/>
    </Style>
    <Style x:Key="P.TabOn" TargetType="Button" BasedOn="{StaticResource P.Tab}">
      <Setter Property="Background" Value="{StaticResource Vibe}"/>
      <Setter Property="Foreground" Value="#0B0B10"/>
      <Setter Property="BorderBrush" Value="#80FFFFFF"/>
      <Setter Property="FontWeight" Value="Bold"/>
    </Style>
    <Style x:Key="P.Check" TargetType="CheckBox">
      <Setter Property="FontSize" Value="16"/>
      <Setter Property="FontWeight" Value="SemiBold"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="CheckBox">
            <StackPanel Orientation="Horizontal" Background="Transparent">
              <Grid Width="22" Height="22" VerticalAlignment="Center">
                <Border x:Name="box" Background="#101016" BorderBrush="#4C525C" BorderThickness="2" CornerRadius="6"/>
                <Path x:Name="tick" Data="M5,11 L9.5,15.5 L17,6.5" Stroke="#0B0B10" StrokeThickness="3" StrokeStartLineCap="Round" StrokeEndLineCap="Round" Visibility="Collapsed"/>
              </Grid>
              <ContentPresenter x:Name="txt" Margin="12,0,0,0" VerticalAlignment="Center" TextBlock.Foreground="#AEB4BD"/>
            </StackPanel>
            <ControlTemplate.Triggers>
              <Trigger Property="IsChecked" Value="True">
                <Setter TargetName="box" Property="Background" Value="{StaticResource Vibe}"/>
                <Setter TargetName="box" Property="BorderBrush" Value="#C0FFFFFF"/>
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
      <Border x:Name="b" Background="#14141A" BorderBrush="#40FFFFFF" BorderThickness="1" CornerRadius="14">
        <Path HorizontalAlignment="Right" VerticalAlignment="Center" Margin="0,0,12,0" Fill="#C9A6FF" Data="M0,0 L10,0 L5,6 Z"/>
      </Border>
      <ControlTemplate.Triggers>
        <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="BorderBrush" Value="#C9A6FF"/></Trigger>
      </ControlTemplate.Triggers>
    </ControlTemplate>
    <Style x:Key="P.Combo" TargetType="ComboBox">
      <Setter Property="Foreground" Value="#E6E8EC"/>
      <Setter Property="Height" Value="28"/>
      <Setter Property="FontSize" Value="14"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="ComboBox">
            <Grid>
              <ToggleButton Template="{StaticResource ComboToggle}" Focusable="False" ClickMode="Press"
                            IsChecked="{Binding IsDropDownOpen, Mode=TwoWay, RelativeSource={RelativeSource TemplatedParent}}"/>
              <ContentPresenter IsHitTestVisible="False" Margin="14,0,30,0" VerticalAlignment="Center" HorizontalAlignment="Left" Content="{TemplateBinding SelectionBoxItem}"/>
              <Popup IsOpen="{TemplateBinding IsDropDownOpen}" Placement="Bottom" AllowsTransparency="True" Focusable="False">
                <Border Background="#16161D" BorderBrush="#C9A6FF" BorderThickness="1" CornerRadius="10" MinWidth="{TemplateBinding ActualWidth}" MaxHeight="320" Padding="0,4">
                  <ScrollViewer><StackPanel IsItemsHost="True"/></ScrollViewer>
                </Border>
              </Popup>
            </Grid>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <Style TargetType="ComboBoxItem">
      <Setter Property="Foreground" Value="#E6E8EC"/>
      <Setter Property="Padding" Value="14,6"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="ComboBoxItem">
            <Border x:Name="b" Background="Transparent" Padding="{TemplateBinding Padding}"><ContentPresenter/></Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsHighlighted" Value="True"><Setter TargetName="b" Property="Background" Value="#33FF2BD6"/></Trigger>
              <Trigger Property="IsSelected" Value="True"><Setter TargetName="b" Property="Background" Value="#44A66BFF"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
  </Window.Resources>
  <Viewbox Stretch="Uniform">
    <Grid x:Name="Stage" Width="1320" Height="800" Background="Transparent">
      <!-- the letters: one canvas per letter so they can drop in; the panel sits over their feet -->
      <Canvas x:Name="Letters" Cursor="SizeAll"/>
      <Border x:Name="Band" VerticalAlignment="Top" CornerRadius="28" BorderThickness="2" Background="#0B0B10">
        <Border.BorderBrush>
          <LinearGradientBrush StartPoint="0,0" EndPoint="1,0">
            <GradientStop Color="#FF2BD6" Offset="0"/>
            <GradientStop Color="#A66BFF" Offset="0.5"/>
            <GradientStop Color="#00D1C1" Offset="1"/>
          </LinearGradientBrush>
        </Border.BorderBrush>
        <Grid Margin="26,14,26,14">
          <Grid.RowDefinitions>
            <RowDefinition Height="Auto"/>
            <RowDefinition Height="Auto"/>
            <RowDefinition Height="*"/>
            <RowDefinition Height="Auto"/>
            <RowDefinition Height="Auto"/>
            <RowDefinition Height="Auto"/>
            <RowDefinition Height="Auto"/>
          </Grid.RowDefinitions>
          <DockPanel x:Name="Header" Background="Transparent" Cursor="SizeAll">
            <StackPanel DockPanel.Dock="Right" Orientation="Horizontal" VerticalAlignment="Center">
              <Button x:Name="BtnMin" Style="{StaticResource Chrome}" Content="_"/>
              <Button x:Name="BtnClose" Style="{StaticResource Chrome}" Content="X"/>
            </StackPanel>
            <TextBlock VerticalAlignment="Center" FontSize="14">
              <Run Text="madvillainwill presents" Foreground="#C9A6FF" FontStyle="Italic"/>
              <Run Text="   "/>
              <Run x:Name="Sub" Foreground="#EEF0F4" FontWeight="Bold"/>
            </TextBlock>
          </DockPanel>
          <WrapPanel x:Name="Tabs" Grid.Row="1" Margin="0,12,0,6"/>
          <Border Grid.Row="2" Background="#0E0E14" CornerRadius="16" BorderBrush="#20FFFFFF" BorderThickness="1">
            <Grid>
              <ScrollViewer x:Name="ListScroll" VerticalScrollBarVisibility="Auto" Focusable="False" Margin="8,8,8,8">
                <StackPanel x:Name="List"/>
              </ScrollViewer>
              <Border x:Name="PreviewBox" HorizontalAlignment="Right" VerticalAlignment="Bottom" Margin="0,0,14,12" Visibility="Collapsed" IsHitTestVisible="False"
                      Background="#0E0E14" BorderBrush="#C9A6FF" BorderThickness="1" CornerRadius="10" Padding="4">
                <Image x:Name="PreviewImg" Width="300" Stretch="Uniform"/>
              </Border>
              <TextBox x:Name="Log" Visibility="Collapsed" Background="#F70E0E14" Foreground="#E6E8EC" BorderThickness="0" IsReadOnly="True"
                       FontFamily="Consolas" FontSize="13" TextWrapping="Wrap" VerticalScrollBarVisibility="Auto" Padding="14,10" Focusable="False"/>
              <Border x:Name="BusyShade" Background="#D80E0E14" CornerRadius="16" Visibility="Collapsed">
                <StackPanel HorizontalAlignment="Center" VerticalAlignment="Center">
                  <TextBlock x:Name="BusyText" FontSize="26" FontWeight="Bold" Foreground="#FF2BD6" HorizontalAlignment="Center"/>
                  <TextBlock x:Name="BusyHint" FontSize="13" Foreground="#7D8590" HorizontalAlignment="Center" Margin="0,10,0,0" TextWrapping="Wrap" MaxWidth="620" TextAlignment="Center"/>
                  <Button x:Name="BusyMusic" Style="{StaticResource Primary}" HorizontalAlignment="Center" Margin="0,22,0,0" Visibility="Collapsed"/>
                </StackPanel>
              </Border>
            </Grid>
          </Border>
          <TextBlock x:Name="Info" Grid.Row="3" Margin="6,10,6,0" Foreground="#AEB4BD" FontSize="13" TextWrapping="Wrap" MaxHeight="36" TextTrimming="CharacterEllipsis"/>
          <TextBlock x:Name="Status" Grid.Row="4" Margin="6,4,6,0" Foreground="#C9A6FF" FontSize="13" TextTrimming="CharacterEllipsis"/>
          <WrapPanel Grid.Row="5" Margin="0,10,0,0">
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
          <TextBlock x:Name="Keys" Grid.Row="6" HorizontalAlignment="Center" Margin="0,2,0,0" Foreground="#5B616B" FontSize="12"/>
        </Grid>
      </Border>
      <!-- the cards cover the panel only, so the window keeps its shape -->
      <Border x:Name="Shade" VerticalAlignment="Top" CornerRadius="28" Background="#C8000000" Visibility="Collapsed"/>
      <Border x:Name="ConfirmCard" VerticalAlignment="Top" HorizontalAlignment="Center" Visibility="Collapsed"
              Background="#F0101016" BorderBrush="#FF2BD6" BorderThickness="2" CornerRadius="18" Padding="28,20" MinWidth="460" MaxWidth="820">
        <StackPanel>
          <TextBlock x:Name="ConfirmHead" FontSize="26" FontWeight="Bold" Foreground="#FFFFFF" Margin="0,0,0,10"/>
          <TextBlock x:Name="ConfirmBody" FontFamily="Consolas" FontSize="13" Foreground="#E6E8EC" TextWrapping="Wrap" Margin="0,0,0,18"/>
          <StackPanel Orientation="Horizontal" HorizontalAlignment="Right">
            <Button x:Name="ConfirmNo"/>
            <Button x:Name="ConfirmYes" Style="{StaticResource Primary}"/>
          </StackPanel>
        </StackPanel>
      </Border>
      <Border x:Name="Toast" VerticalAlignment="Top" HorizontalAlignment="Center" Visibility="Collapsed" Background="#F0101016" BorderThickness="3" CornerRadius="22" Padding="40,16">
        <Border.BorderBrush><SolidColorBrush x:Name="ToastEdge" Color="#FF2BD6"/></Border.BorderBrush>
        <StackPanel>
          <TextBlock x:Name="ToastText" FontSize="40" FontWeight="Black" Foreground="#FFFFFF" HorizontalAlignment="Center"/>
          <TextBlock x:Name="ToastSub" FontSize="13" Foreground="#AEB4BD" HorizontalAlignment="Center" TextTrimming="CharacterEllipsis" MaxWidth="600"/>
          <TextBlock x:Name="ToastHint" FontSize="13" FontWeight="SemiBold" Foreground="#FFFFFF" HorizontalAlignment="Center" Margin="0,10,0,0"/>
          <TextBlock x:Name="ToastArt" FontFamily="Consolas" FontSize="9" HorizontalAlignment="Center" Margin="0,12,0,0" Visibility="Collapsed" Foreground="{StaticResource Vibe}"/>
        </StackPanel>
      </Border>
    </Grid>
  </Viewbox>
</Window>
'@

$win = [Windows.Markup.XamlReader]::Parse($xaml)
# the whole shape scales down to fit smaller screens
$work = [Windows.SystemParameters]::WorkArea
$scale = [Math]::Min(1.0, [Math]::Min(($work.Width - 40) / $BaseW, ($work.Height - 40) / $BaseH))
$win.Width = [Math]::Round($BaseW * $scale); $win.Height = [Math]::Round($BaseH * $scale)
$ui = @{}
foreach ($n in 'Stage', 'Letters', 'Band', 'Header', 'Sub', 'BtnMin', 'BtnClose') { $ui[$n] = $win.FindName($n) }
$icon = Join-Path $Root 'tools\launcher\vibecheck_throwback.ico'   # its own icon (tools\make_loader_icons.py)
if (-not (Test-Path -LiteralPath $icon)) { $icon = Join-Path $Root 'tools\launcher\vibecheck.ico' }
if (Test-Path -LiteralPath $icon) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$icon) } catch { } }

$VmlName = 'throwback'
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
. (Join-Path $PSScriptRoot 'VML.Panel.ps1')

# ---- the letters: Impact, sized to fill the width, each letter its own shape ----
function New-Color([string]$Hex) { [Windows.Media.ColorConverter]::ConvertFromString($Hex) }
$Word = 'ViBECHECK'
$face = New-Object Windows.Media.Typeface (New-Object Windows.Media.FontFamily 'Impact'), ([Windows.FontStyles]::Normal), ([Windows.FontWeights]::Normal), ([Windows.FontStretches]::Normal)
function Get-Glyph([string]$Text, [double]$Size) {
    $ft = New-Object Windows.Media.FormattedText $Text, ([Globalization.CultureInfo]::InvariantCulture), ([Windows.FlowDirection]::LeftToRight), $face, $Size, ([Windows.Media.Brushes]::White), 1.0
    @{ Geo = $ft.BuildGeometry((New-Object Windows.Point 0, 0)); Adv = $ft.WidthIncludingTrailingWhitespace }
}
$track = -4
$probe = 0; foreach ($ch in $Word.ToCharArray()) { $probe += (Get-Glyph ([string]$ch) 100).Adv + $track / 3 }
$size = [Math]::Floor(100 * ($BaseW - 40) / $probe)
$glyphs = @(); $x = 0; $inkTop = 1e9; $inkBottom = -1e9
foreach ($ch in $Word.ToCharArray()) {
    $g = Get-Glyph ([string]$ch) $size
    $glyphs += @{ Geo = $g.Geo; X = $x }
    $x += $g.Adv + $track
    $inkTop = [Math]::Min($inkTop, $g.Geo.Bounds.Top); $inkBottom = [Math]::Max($inkBottom, $g.Geo.Bounds.Bottom)
}
$wordW = $x - $track
$left = [Math]::Round(($BaseW - $wordW) / 2)
$top = 4 - $inkTop
# the letters' fill drifts through the club colours; the outline palette-cycles like a 16-bit title screen
$fill = New-Object Windows.Media.LinearGradientBrush
$fill.StartPoint = '0,0'; $fill.EndPoint = '1,1'; $fill.SpreadMethod = 'Repeat'
foreach ($st in @(@('#FF2BD6', 0), @('#A66BFF', 0.33), @('#00D1C1', 0.66), @('#FF2BD6', 1))) { [void]$fill.GradientStops.Add((New-Object Windows.Media.GradientStop (New-Color $st[0]), $st[1])) }
$drift = New-Object Windows.Media.TranslateTransform
$fill.RelativeTransform = $drift
$edge = New-Object Windows.Media.SolidColorBrush (New-Color '#FFFFFF')
$sheen = New-Object Windows.Media.LinearGradientBrush
$sheen.StartPoint = '0,0'; $sheen.EndPoint = '1,0.25'
foreach ($st in @(@('#00FFFFFF', 0.42), @('#B0FFFFFF', 0.5), @('#00FFFFFF', 0.58))) { [void]$sheen.GradientStops.Add((New-Object Windows.Media.GradientStop (New-Color $st[0]), $st[1])) }
$sheenMove = New-Object Windows.Media.TranslateTransform -1.2, 0
$sheen.RelativeTransform = $sheenMove
$S.LetterHosts = @()
foreach ($g in $glyphs) {
    $c = New-Object Windows.Controls.Canvas
    $shadow = New-Object Windows.Shapes.Path
    $shadow.Data = $g.Geo; $shadow.Fill = Brush '#E0050508'
    [Windows.Controls.Canvas]::SetLeft($shadow, 6); [Windows.Controls.Canvas]::SetTop($shadow, 6)
    $body = New-Object Windows.Shapes.Path
    $body.Data = $g.Geo; $body.Fill = $fill; $body.Stroke = $edge; $body.StrokeThickness = 4; $body.StrokeLineJoin = 'Round'
    $gloss = New-Object Windows.Shapes.Path
    $gloss.Data = $g.Geo; $gloss.Fill = $sheen; $gloss.IsHitTestVisible = $false
    [void]$c.Children.Add($shadow); [void]$c.Children.Add($body); [void]$c.Children.Add($gloss)
    [Windows.Controls.Canvas]::SetLeft($c, $left + $g.X); [Windows.Controls.Canvas]::SetTop($c, $top)
    $c.RenderTransform = New-Object Windows.Media.TranslateTransform
    [void]$ui.Letters.Children.Add($c)
    $S.LetterHosts += $c
}
# ---- night (the default): each letter is a window onto one long city skyline after dark, edged in neon; S = day ----
$Scenes = 'night', 'day'
$SceneFile = Join-Path $Root 'backups\throwback_scene.txt'
$script:SceneName = if ($Scene -and $Scenes -contains $Scene) { $Scene } else { try { (Get-Content -LiteralPath $SceneFile -Raw -ErrorAction Stop).Trim() } catch { 'night' } }
if ($Scenes -notcontains $script:SceneName) { $script:SceneName = 'night' }
$inkH = $inkBottom - $inkTop
$tileW = [int][Math]::Ceiling($wordW)
function New-NightCity {
    # sky into a pink horizon, stars, a moon, then the skyline with lit windows; one tile that wraps (buildings
    # over the right edge are drawn again at the left) so the city can slide through the letters forever
    $w = $tileW; $h = [int][Math]::Ceiling($inkH)
    $cv = New-Object Windows.Controls.Canvas
    $sky = New-Object Windows.Media.LinearGradientBrush; $sky.StartPoint = '0,0'; $sky.EndPoint = '0,1'
    foreach ($st in @(@('#05030F', 0), @('#140A2C', 0.34), @('#3A0F4A', 0.48), @('#C41C9E', 0.6), @('#FF5FD2', 0.665), @('#1A0820', 0.68))) { [void]$sky.GradientStops.Add((New-Object Windows.Media.GradientStop (New-Color $st[0]), $st[1])) }
    $r = New-Object Windows.Shapes.Rectangle; $r.Width = $w; $r.Height = $h; $r.Fill = $sky; [void]$cv.Children.Add($r)
    $rnd = New-Object Random 23
    $add = { param($x, $y, $ww, $hh, $col) $q = New-Object Windows.Shapes.Rectangle; $q.Width = $ww; $q.Height = $hh; $q.Fill = Brush $col; [Windows.Controls.Canvas]::SetLeft($q, $x); [Windows.Controls.Canvas]::SetTop($q, $y); [void]$cv.Children.Add($q) }
    for ($i = 0; $i -lt 170; $i++) { & $add ($rnd.NextDouble() * $w) ($rnd.NextDouble() * $h * 0.55) 2 2 $(if ($rnd.Next(4) -eq 0) { '#FFFFFF' } else { '#8A7AB8' }) }
    $mx = $w * 0.8; $my = $h * 0.2; $mr = $h * 0.075
    $gl = New-Object Windows.Shapes.Ellipse; $gl.Width = $mr * 6; $gl.Height = $mr * 6
    $gb = New-Object Windows.Media.RadialGradientBrush; [void]$gb.GradientStops.Add((New-Object Windows.Media.GradientStop (New-Color '#66C9A6FF'), 0)); [void]$gb.GradientStops.Add((New-Object Windows.Media.GradientStop (New-Color '#00C9A6FF'), 1)); $gl.Fill = $gb
    [Windows.Controls.Canvas]::SetLeft($gl, $mx - $mr * 3); [Windows.Controls.Canvas]::SetTop($gl, $my - $mr * 3); [void]$cv.Children.Add($gl)
    $moon = New-Object Windows.Shapes.Ellipse; $moon.Width = $mr * 2; $moon.Height = $mr * 2; $moon.Fill = Brush '#FFE6F6'
    [Windows.Controls.Canvas]::SetLeft($moon, $mx - $mr); [Windows.Controls.Canvas]::SetTop($moon, $my - $mr); [void]$cv.Children.Add($moon)
    $wins = '#FFD27A', '#FFD27A', '#FF9BEA', '#7CF5EA'
    foreach ($layer in @(@{ Col = '#1C1036'; Min = 0.18; Max = 0.36; Lit = 6 }, @{ Col = '#0A0614'; Min = 0.1; Max = 0.28; Lit = 3 })) {
        $x = -20
        while ($x -lt $w) {
            $bw = 22 + $rnd.Next(40); $bh = $h * ($layer.Min + $rnd.NextDouble() * ($layer.Max - $layer.Min)); $by = $h * 0.68 - $bh
            foreach ($ox in @(0, -$w)) {
                if ($x + $ox + $bw -lt 0) { continue }
                & $add ($x + $ox) $by $bw ($h - $by) $layer.Col
                for ($wy = $by + 5; $wy -lt $h * 0.66; $wy += 7) { for ($wx = 4; $wx -lt $bw - 4; $wx += 7) { if ($rnd.Next($layer.Lit) -eq 0) { & $add ($x + $ox + $wx) $wy 3 4 $wins[$rnd.Next($wins.Count)] } } }
            }
            $x += $bw + $rnd.Next(4)
        }
    }
    & $add 0 ($h * 0.68) $w 3 '#FF2BD6'
    for ($x = 0; $x -lt $w; $x += 26) { & $add $x ($h * 0.75) 14 3 '#7CF5EA' }
    $cv.Width = $w; $cv.Height = $h
    $cv.Measure((New-Object Windows.Size $w, $h)); $cv.Arrange((New-Object Windows.Rect 0, 0, $w, $h)); $cv.UpdateLayout()
    $bmp = New-Object Windows.Media.Imaging.RenderTargetBitmap $w, $h, 96, 96, ([Windows.Media.PixelFormats]::Pbgra32)
    $bmp.Render($cv); $bmp.Freeze(); $bmp
}
$cityBmp = New-NightCity
$nightPan = New-Object Windows.Media.TranslateTransform
$nightBrushes = @()
foreach ($g in $glyphs) {
    $b = New-Object Windows.Media.ImageBrush $cityBmp
    $b.TileMode = 'Tile'; $b.ViewportUnits = 'Absolute'; $b.Stretch = 'Fill'
    $b.Viewport = New-Object Windows.Rect 0, $inkTop, $tileW, $inkH
    $tg = New-Object Windows.Media.TransformGroup
    [void]$tg.Children.Add((New-Object Windows.Media.TranslateTransform (-$g.X), 0)); [void]$tg.Children.Add($nightPan)
    $b.Transform = $tg
    $nightBrushes += $b
}
$nightGlow = New-Object Windows.Media.Effects.DropShadowEffect
$nightGlow.Color = New-Color '#FF2BD6'; $nightGlow.BlurRadius = 22; $nightGlow.ShadowDepth = 0; $nightGlow.Opacity = 0.85; $nightGlow.Freeze()
function Set-LetterLook {
    $night = $script:SceneName -eq 'night'
    for ($i = 0; $i -lt $S.LetterHosts.Count; $i++) {
        $body = $S.LetterHosts[$i].Children[1]; $gloss = $S.LetterHosts[$i].Children[2]
        $body.Fill = if ($night) { $nightBrushes[$i] } else { $fill }
        $body.Effect = if ($night) { $nightGlow } else { $null }
        $gloss.Opacity = if ($night) { 0.35 } else { 1 }
    }
}
Set-LetterLook
function Start-Palette {
    # the outline palette-cycles like a 16-bit title screen: white-pink-teal by day, all neon at night (a touch slower)
    $pal = New-Object Windows.Media.Animation.ColorAnimationUsingKeyFrames
    $night = $script:SceneName -eq 'night'
    $cols = if ($night) { '#FF2BD6', '#FF6FE0', '#C9A6FF', '#00D1C1', '#7CF5EA', '#C9A6FF' } else { '#FFFFFF', '#FFC2F1', '#FF2BD6', '#C9A6FF', '#00D1C1', '#C9A6FF' }
    $step = if ($night) { 0.2 } else { 0.14 }
    for ($i = 0; $i -lt $cols.Count; $i++) { [void]$pal.KeyFrames.Add((New-Object Windows.Media.Animation.DiscreteColorKeyFrame (New-Color $cols[$i]), ([Windows.Media.Animation.KeyTime]::FromTimeSpan([TimeSpan]::FromSeconds($step * $i))))) }
    $pal.Duration = [TimeSpan]::FromSeconds($step * $cols.Count); $pal.RepeatBehavior = [Windows.Media.Animation.RepeatBehavior]::Forever
    $edge.BeginAnimation([Windows.Media.SolidColorBrush]::ColorProperty, $pal)
}
function Switch-LetterLook {
    $i = [Array]::IndexOf($Scenes, $script:SceneName)
    $script:SceneName = $Scenes[($i + 1) % $Scenes.Count]
    if (-not $S0Headless) { try { [IO.File]::WriteAllText($SceneFile, $script:SceneName) } catch { } }
    Set-LetterLook
    Start-Palette
}
# the panel covers the bottom fifth of the letters, so the word and the panel are one shape
$bandTop = [Math]::Round(4 + ($inkBottom - $inkTop) * 0.8)
$ui.Band.Margin = New-Object Windows.Thickness ($left - 6), $bandTop, ($BaseW - $left - $wordW - 6), 0
$ui.Band.Height = $BaseH - $bandTop
foreach ($n in 'Shade') { $ui[$n].Margin = $ui.Band.Margin; $ui[$n].Height = $ui.Band.Height }
$ui.ConfirmCard.Margin = New-Object Windows.Thickness 0, ($bandTop + 150), 0, 0
$ui.Toast.Margin = New-Object Windows.Thickness 0, ($bandTop + 170), 0, 0

function Start-LetterFx([bool]$Intro) {
    # drift + sheen + palette, forever
    $d = New-Object Windows.Media.Animation.DoubleAnimation 0, 1, ([Windows.Duration][TimeSpan]::FromSeconds(6))
    $d.RepeatBehavior = [Windows.Media.Animation.RepeatBehavior]::Forever
    $drift.BeginAnimation([Windows.Media.TranslateTransform]::XProperty, $d)
    $sw = New-Object Windows.Media.Animation.DoubleAnimationUsingKeyFrames
    $sw.Duration = [TimeSpan]::FromSeconds(5); $sw.RepeatBehavior = [Windows.Media.Animation.RepeatBehavior]::Forever
    [void]$sw.KeyFrames.Add((New-Object Windows.Media.Animation.LinearDoubleKeyFrame -1.2, ([Windows.Media.Animation.KeyTime]::FromTimeSpan([TimeSpan]::Zero))))
    [void]$sw.KeyFrames.Add((New-Object Windows.Media.Animation.LinearDoubleKeyFrame 1.2, ([Windows.Media.Animation.KeyTime]::FromTimeSpan([TimeSpan]::FromSeconds(1.3)))))
    [void]$sw.KeyFrames.Add((New-Object Windows.Media.Animation.LinearDoubleKeyFrame 1.2, ([Windows.Media.Animation.KeyTime]::FromTimeSpan([TimeSpan]::FromSeconds(5)))))
    $sheenMove.BeginAnimation([Windows.Media.TranslateTransform]::XProperty, $sw)
    Start-Palette
    # at night the skyline slides slowly through the letters
    $pan = New-Object Windows.Media.Animation.DoubleAnimation 0, (-$tileW), ([Windows.Duration][TimeSpan]::FromSeconds(60))
    $pan.RepeatBehavior = [Windows.Media.Animation.RepeatBehavior]::Forever
    $nightPan.BeginAnimation([Windows.Media.TranslateTransform]::XProperty, $pan)
    if (-not $Intro) { return }
    # the letters drop in one after another and bounce, like a console title screen
    $i = 0
    foreach ($c in $S.LetterHosts) {
        $a = New-Object Windows.Media.Animation.DoubleAnimation -420, 0, ([Windows.Duration][TimeSpan]::FromSeconds(0.7))
        $a.BeginTime = [TimeSpan]::FromSeconds(0.08 * $i)
        $e = New-Object Windows.Media.Animation.BounceEase; $e.Bounces = 2; $e.Bounciness = 3; $e.EasingMode = 'EaseOut'
        $a.EasingFunction = $e
        $c.RenderTransform.BeginAnimation([Windows.Media.TranslateTransform]::YProperty, $a)
        $i++
    }
}

# ---- moving and closing a window without a title bar ----
$drag = { param($sender, $e) if ($e.ChangedButton -eq 'Left' -and -not $S.DoneClose) { try { $win.DragMove() } catch { } } }
$ui.Letters.Add_MouseLeftButtonDown($drag)
$ui.Header.Add_MouseLeftButtonDown($drag)
$ui.BtnMin.Add_Click({ $win.WindowState = 'Minimized' })
$ui.BtnClose.Add_Click({ Close-Window })   # the close itself decides (a read is cancelled, an install finishes first)
$ui.BtnMin.Focusable = $false; $ui.BtnClose.Focusable = $false
function On-LookData { $ui.Sub.Text = Get-LoaderName }
$win.Add_Closing({
    param($sender, $e)
    if (Stop-ForClose $e) { return }   # a read gets cancelled; an install finishes first, then the window closes
    # the endless letter animations stop with the window (left running they hog the dispatcher), then the music fades out (Wait-MusicFade)
    $drift.BeginAnimation([Windows.Media.TranslateTransform]::XProperty, $null)
    $sheenMove.BeginAnimation([Windows.Media.TranslateTransform]::XProperty, $null)
    $edge.BeginAnimation([Windows.Media.SolidColorBrush]::ColorProperty, $null)
    $nightPan.BeginAnimation([Windows.Media.TranslateTransform]::XProperty, $null)
})
$win.Add_KeyDown({ param($sender, $e) if ($e.Key -eq 'S' -and -not $S.Confirm -and -not $S.DoneClose -and -not $S.Child) { Switch-LetterLook } })
$ui.Letters.ToolTip = 'Press S to switch day / night'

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
    $drift.X = 0.2; $sheenMove.X = -0.25; $nightPan.X = -180; $edge.Color = New-Color $(if ($script:SceneName -eq 'night') { '#FF6FE0' } else { '#FFC2F1' })
    [void](Use-Headless $BaseW $BaseH)
    Save-Png $ui.Stage $BaseW $BaseH $SelfTestPng
    "rendered $SelfTestPng"
    return
}
if ($TestKeys) { Start-TestKeys $BaseW $BaseH; return }
Start-GameWatch
$tune = Join-Path $PSScriptRoot 'retro_glitch.wav'
if ($CloseTest) {
    # nothing on screen: fully see-through, off the desktop, no taskbar button, never focused; the track is a silent file
    $win.Opacity = 0; $win.ShowInTaskbar = $false; $win.ShowActivated = $false
    $win.Add_Loaded({ $win.Left = -20000; $win.Top = -20000 })
    $S.Muted = $false; $tune = $CloseTest
    $ct0 = [DateTime]::Now
    function Write-CloseLog([string]$m) { [Console]::Out.WriteLine(('{0,5:0.00}s {1}' -f ([DateTime]::Now - $ct0).TotalSeconds, $m)) }
    $closeAt = New-Object Windows.Threading.DispatcherTimer; $closeAt.Interval = [TimeSpan]::FromSeconds(4)
    $closeAt.Add_Tick({ $closeAt.Stop(); Write-CloseLog ("click X (job running: " + [bool]$S.Child + ", playing: " + [bool]($S.Player -and $S.Player.Position.TotalSeconds -gt 0) + ")"); $ui.BtnClose.RaiseEvent((New-Object Windows.RoutedEventArgs ([Windows.Controls.Primitives.ButtonBase]::ClickEvent))) })
    $closeAt.Start()
    $giveUp = New-Object Windows.Threading.DispatcherTimer; $giveUp.Interval = [TimeSpan]::FromSeconds(12)
    $giveUp.Add_Tick({ $giveUp.Stop(); Write-CloseLog ("STILL OPEN after the click (visible: " + $win.IsVisible + ", job running: " + [bool]$S.Child + ") - forcing it shut"); $S.Child = $null; $win.Close() })
    $giveUp.Start()
    $win.Add_Closed({ Write-CloseLog 'window closed' })
}
$win.Add_ContentRendered({ Start-LetterFx $true; Initialize-Music $tune 'glitch'; Load-Data })
[void]$win.ShowDialog()
if ($CloseTest) { Write-CloseLog ("dialog returned, player: " + $(if ($S.Player) { 'still there' } else { 'none' })) }
Wait-MusicFade
if ($CloseTest) { Write-CloseLog ("after the fade, player: " + $(if ($S.Player) { 'still there' } else { 'gone' })) }
