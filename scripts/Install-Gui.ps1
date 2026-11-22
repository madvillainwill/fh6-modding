<#
.SYNOPSIS
  The vibecheck mod installer as a window: one row per mod, grouped in folding sections, a dropdown
  where a mod comes in versions, an on/off switch where it doesn't. Apply shows the plan and asks once.
  Everything runs through Mod-Menu.ps1's non-interactive modes (-ListJson / -PlanJson / -ApplySelection /
  -Fix / -RemoveAll / -NextTheme), so installs still go through Deploy-Mod.ps1 / Restore-Vanilla.ps1
  with backups, records and every safety check. The text menu (Mod-Menu.ps1) stays as the advanced view.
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
    [string]$ExpandSection,    # with -SelfTestPng: open this section (menus / map / look / sound / startup)
    [string]$TipFor,           # with -SelfTestPng: render that mod's hover tip instead of the window (previews on)
    [string]$ToastTest         # with -SelfTestPng: show the done card frozen ('ok' / 'fail'), or animated ('okanim' / 'failanim')
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Xaml

$Root = Split-Path $PSScriptRoot -Parent
$Menu = Join-Path $PSScriptRoot 'Mod-Menu.ps1'
$Pass = ''
if ($ConfigPath) { $Pass += " -ConfigPath `"$ConfigPath`"" }
if ($ModsPath) { $Pass += " -ModsPath `"$ModsPath`"" }

# A child powershell run whose output lines land in a thread-safe queue; the window drains it on a timer.
# (A PowerShell scriptblock can't be a .NET event handler on another thread, so this bit is C#.)
if (-not ('VibeChild' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Collections.Concurrent;
using System.Diagnostics;
using System.Text;
public class VibeChild {
    public ConcurrentQueue<string> Lines = new ConcurrentQueue<string>();
    public Process P;
    public VibeChild(string file, string args) {
        var psi = new ProcessStartInfo(file, args);
        psi.UseShellExecute = false; psi.CreateNoWindow = true;
        psi.RedirectStandardOutput = true; psi.RedirectStandardError = true;
        psi.StandardOutputEncoding = Encoding.UTF8; psi.StandardErrorEncoding = Encoding.UTF8;
        P = new Process(); P.StartInfo = psi;
        P.OutputDataReceived += (s, e) => { if (e.Data != null) Lines.Enqueue(e.Data); };
        P.ErrorDataReceived += (s, e) => { if (e.Data != null) Lines.Enqueue(e.Data); };
        P.Start(); P.BeginOutputReadLine(); P.BeginErrorReadLine();
    }
    public bool Finished { get { if (!P.HasExited) return false; P.WaitForExit(); return true; } }
    public int Code { get { return P.ExitCode; } }
}
'@
}

$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="VML" Width="1120" Height="760" MinWidth="720" MinHeight="520" WindowStartupLocation="CenterScreen" ResizeMode="CanResize"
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
      <RowDefinition Height="*" MinHeight="70"/>
    </Grid.RowDefinitions>
    <Grid Grid.Row="0" Margin="0,0,0,12">
      <Grid.RowDefinitions>
        <RowDefinition Height="Auto"/>
        <RowDefinition Height="Auto"/>
      </Grid.RowDefinitions>
      <DockPanel Grid.Row="0">
        <StackPanel x:Name="HeadButtons" DockPanel.Dock="Right" Orientation="Horizontal" VerticalAlignment="Center" Visibility="Hidden">
          <Button x:Name="BtnMusic" Margin="0,0,8,0"/>
          <ComboBox x:Name="Looks" Width="130" Margin="0,0,8,0" VerticalAlignment="Center"/>
          <Button x:Name="BtnRefresh" Margin="0,0,8,0"/>
          <Button x:Name="BtnText"/>
        </StackPanel>
        <StackPanel Orientation="Horizontal" VerticalAlignment="Center">
          <!-- /// ViBECHECK /// with www.vibecheckcarclub.net under it, stretched to the same width -->
          <Grid VerticalAlignment="Center">
            <Grid.RowDefinitions>
              <RowDefinition Height="Auto"/>
              <RowDefinition Height="Auto"/>
            </Grid.RowDefinitions>
            <StackPanel x:Name="TitleRow" Orientation="Horizontal" HorizontalAlignment="Left">
              <TextBlock Text="///" FontSize="30" FontWeight="Black" FontStyle="Italic" Foreground="#FF2BD6" Margin="0,0,10,0"/>
              <TextBlock Text="ViBECHECK" FontSize="30" FontWeight="Black" FontStyle="Italic" Foreground="#FFFFFF"/>
              <TextBlock Text="///" FontSize="30" FontWeight="Black" FontStyle="Italic" Foreground="#FF2BD6" Margin="10,0,0,0"/>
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
          </Grid>
          <TextBlock x:Name="Sub" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="18,0,0,0"/>
        </StackPanel>
      </DockPanel>
      <!-- label + dropdown pairs; they wrap as pairs when the window is narrow -->
      <WrapPanel x:Name="SettingsRow" Grid.Row="1" Orientation="Horizontal" Margin="0,12,0,-6" Visibility="Hidden">
        <StackPanel Orientation="Horizontal" Margin="0,0,16,6">
          <TextBlock x:Name="ScreenLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
          <ComboBox x:Name="Screen" Width="140"/>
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
        <StackPanel Orientation="Horizontal" Margin="0,0,0,6">
          <TextBlock x:Name="NightLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
          <ComboBox x:Name="Night" Width="70"/>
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
        <ScrollViewer VerticalScrollBarVisibility="Auto"><StackPanel x:Name="Sections"/></ScrollViewer>
        <StackPanel HorizontalAlignment="Center" VerticalAlignment="Center" IsHitTestVisible="False">
          <StackPanel x:Name="Busy" Orientation="Horizontal" HorizontalAlignment="Center"/>
          <TextBlock x:Name="BusyHint" HorizontalAlignment="Center" Margin="0,10,0,0" Foreground="{StaticResource Dim}" FontSize="12" Visibility="Collapsed"/>
        </StackPanel>
        <Button x:Name="BtnNoMusic" Style="{StaticResource Primary}" HorizontalAlignment="Center" VerticalAlignment="Center" Margin="0,120,0,0" Visibility="Collapsed"/>
      </Grid>
      <DockPanel Grid.Row="1" Margin="0,10,0,4">
        <Button x:Name="BtnApply" DockPanel.Dock="Right" Style="{StaticResource Primary}" MinWidth="170" VerticalAlignment="Top"/>
        <WrapPanel Orientation="Horizontal">
          <ComboBox x:Name="Profiles" Width="210" Margin="0,0,8,6"/>
          <Button x:Name="BtnFix" Margin="0,0,8,6"/>
          <Button x:Name="BtnRemoveAll" Margin="0,0,8,6"/>
          <StackPanel Orientation="Horizontal" Margin="8,0,8,6">
            <TextBlock x:Name="PreviewLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
            <CheckBox x:Name="PreviewToggle" Style="{StaticResource Switch}" VerticalAlignment="Center"/>
          </StackPanel>
        </WrapPanel>
      </DockPanel>
    </Grid>
    <GridSplitter Grid.Row="3" Height="10" HorizontalAlignment="Stretch" VerticalAlignment="Center" ResizeBehavior="PreviousAndNext"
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
    <Border Grid.Row="4" Background="#0A0A0D" BorderBrush="{StaticResource Line}" BorderThickness="1">
      <Grid>
        <TextBox x:Name="Log" Background="Transparent" Foreground="#E9EBEE" BorderThickness="0" IsReadOnly="True" FontFamily="Consolas" FontSize="13"
                 VerticalScrollBarVisibility="Auto" TextWrapping="Wrap" HorizontalScrollBarVisibility="Disabled" Padding="10,8"/>
        <!-- what the log turns into when a job goes through: violet to teal, shrinks to fit a narrow window -->
        <Viewbox x:Name="DoneArt" Visibility="Collapsed" Stretch="Uniform" StretchDirection="DownOnly" Margin="12,8" IsHitTestVisible="False">
          <TextBlock x:Name="DoneArtText" FontFamily="Consolas" FontSize="13">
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
    <Border x:Name="DoneShade" Grid.RowSpan="5" Margin="-22,-18,-22,-16" Background="#B3000000" Opacity="0" IsHitTestVisible="False"/>
    <Grid x:Name="Toast" Grid.RowSpan="5" HorizontalAlignment="Center" VerticalAlignment="Center" IsHitTestVisible="False" Opacity="0" RenderTransformOrigin="0.5,0.5">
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
foreach ($n in 'PreviewLabel', 'PreviewToggle', 'HudHolder', 'HudOptions', 'HudOptionsLabel', 'EventLabel', 'EventScore', 'Fx', 'FxLabel', 'FxLevel', 'FxLevelLabel', 'FxLevelValue', 'Angle', 'AngleLabel', 'Roads', 'RoadsLabel', 'Marker', 'MarkerLabel', 'Night', 'NightLabel', 'Screen', 'ScreenLabel', 'BtnRefresh', 'Looks', 'BtnMusic', 'BtnNoMusic', 'BtnText', 'Sub', 'Banner', 'BannerText', 'Sections', 'Busy', 'BtnApply', 'Profiles', 'BtnFix', 'BtnRemoveAll', 'Log', 'Toast', 'ToastSparks', 'ToastCard', 'ToastText', 'ToastSub', 'ToastHint', 'DoneShade', 'DoneArt', 'DoneArtText', 'BusyHint', 'ToastShine', 'TitleRow', 'SiteRow', 'HeadButtons', 'SettingsRow') { $ui[$n] = $win.FindName($n) }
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

$S = @{ Data = $null; Text = @{}; Sel = @{}; Child = $null; OnDone = $null; Out = $null; Celebrate = $false; JobLines = $null; Expanded = $null; Controls = @(); ScreenLoading = $false; ScreenPick = $null; AnglePick = $null; FxTimer = $null; Previews = $false }
try { $S.Previews = [bool](Get-Content -LiteralPath (Join-Path (Split-Path $PSScriptRoot -Parent) 'backups\ui.json') -Raw | ConvertFrom-Json).previews } catch { }
. (Join-Path $PSScriptRoot 'VML.Preview.ps1')   # the preview pop-out on hover (shared with the other looks)
$win.Add_Deactivated({ Hide-PreviewPop })

function T([string]$Key) {
    $s = $S.Text[$Key]
    if ($null -eq $s) { return $Key }
    if ($args.Count) { try { return ($s -f $args) } catch { return $s } }
    $s
}
function Brush([string]$Hex) { New-Object Windows.Media.SolidColorBrush ([Windows.Media.ColorConverter]::ConvertFromString($Hex)) }
function Add-Log([string]$Line) {
    Show-DoneArt $false   # anything new to say brings the log back
    $ui.Log.AppendText($Line + [Environment]::NewLine)
    $ui.Log.ScrollToEnd()
}

# the only thing the log says after a job goes through
$DoneArt = @'
__   __                                       _          _  _  _  _                                         _
\ \ / / ___  __ _  __ _  __ _  __ _  __ _    | |__  ___ (_)(_)(_)(_)   __ __ __  ___     __ _  ___  ___  __| |
 \ V / / -_)/ _` |/ _` |/ _` |/ _` |/ _` |   | '_ \/ _ \| || || || |   \ V  V / / -_)   / _` |/ _ \/ _ \/ _` |
  |_|  \___|\__,_|\__,_|\__,_|\__,_|\__,_|   |_.__/\___/|_||_||_||_|    \_/\_/  \___|   \__, |\___/\___/\__,_|
                                                                                        |___/
'@
function Show-DoneArt([bool]$On) {
    if (-not $ui.DoneArt) { return }
    if ($On) { $ui.DoneArtText.Text = $DoneArt.Replace("`r", '') }
    $ui.DoneArt.Visibility = if ($On) { 'Visible' } else { 'Collapsed' }
    $ui.Log.Visibility = if ($On) { 'Hidden' } else { 'Visible' }
}

# ---- loading text: each letter zooms in and out, one after the other, violet to teal ----
# the progress bar: Mod-Menu -Progress prints '@@progress n/total'; the letters light up left to right as it climbs
# (they start dark and creep along even for a job that sends none)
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
# the bar starts dark and fills smoothly: it eases towards the last real progress tick, and while it waits for the next
# one it creeps a little further (up to 15% past it), so a long step still looks alive; it never goes backwards
$S.FillTarget = 0.0; $S.FillShown = 0.0; $S.FillTick = [DateTime]::Now
$fillTimer = New-Object Windows.Threading.DispatcherTimer
$fillTimer.Interval = [TimeSpan]::FromMilliseconds(40)
$fillTimer.Add_Tick({
    $since = ([DateTime]::Now - $S.FillTick).TotalSeconds
    $goal = if ($S.FillTarget -ge 1) { 1.0 } else { [Math]::Min(0.99, $S.FillTarget + 0.15 * (1 - [Math]::Exp(-$since / 1.5))) }
    $S.FillShown = [Math]::Max($S.FillShown, $S.FillShown + ($goal - $S.FillShown) * 0.25)
    if ($ui.Busy.Children.Count) { Set-BusyProgress $S.FillShown }
})
function Reset-Fill([bool]$On) {
    $S.FillTarget = 0.0; $S.FillShown = 0.0; $S.FillTick = [DateTime]::Now
    if ($On) { $fillTimer.Start() } else { $fillTimer.Stop() }
}
function Read-Progress([string]$Line) {
    if ($Line -notmatch '^@@progress (\d+)/(\d+)$') { return $false }
    if ([int]$Matches[2] -gt 0) { $S.FillTarget = [Math]::Max($S.FillTarget, [int]$Matches[1] / [int]$Matches[2]); $S.FillTick = [DateTime]::Now }
    $true
}
function Set-BusyText([string]$Text) {
    $ui.Busy.Children.Clear()
    # installs and removals can take a while: say so under the letters
    $ui.BusyHint.Text = T 'gui_patience'
    $ui.BusyHint.Visibility = if ($Text -and $Text -eq (T 'gui_working')) { 'Visible' } else { 'Collapsed' }
    Reset-Fill ([bool]$Text)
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
        $t.RenderTransformOrigin = New-Object Windows.Point 0.5, 0.5
        $sc = New-Object Windows.Media.ScaleTransform 1, 1
        $t.RenderTransform = $sc
        [void]$ui.Busy.Children.Add($t)
        $z = New-Object Windows.Media.Animation.DoubleAnimation 0.55, 1.3, ([Windows.Duration][TimeSpan]::FromSeconds(0.42))
        $z.AutoReverse = $true; $z.RepeatBehavior = [Windows.Media.Animation.RepeatBehavior]::Forever
        $z.BeginTime = [TimeSpan]::FromSeconds(0.07 * $i)
        $z.EasingFunction = New-Object Windows.Media.Animation.SineEase
        $sc.BeginAnimation([Windows.Media.ScaleTransform]::ScaleXProperty, $z)
        $sc.BeginAnimation([Windows.Media.ScaleTransform]::ScaleYProperty, $z)
        $o = New-Object Windows.Media.Animation.DoubleAnimation 0.5, 1, ([Windows.Duration][TimeSpan]::FromSeconds(0.42))
        $o.AutoReverse = $true; $o.RepeatBehavior = [Windows.Media.Animation.RepeatBehavior]::Forever
        $o.BeginTime = $z.BeginTime
        $t.BeginAnimation([Windows.UIElement]::OpacityProperty, $o)
    }
    Set-BusyProgress 0   # dark until the job gets going
}

# ---- our own yes/no card instead of the stock Windows box: dark glass, glowing edge, window dimmed behind ----
function Show-Confirm([string]$Title, [string]$Body, [string]$Accent = '#FF2BD6') {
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
    [bool]$r
}

# ---- running Mod-Menu.ps1 modes ----
$timer = New-Object Windows.Threading.DispatcherTimer
$timer.Interval = [TimeSpan]::FromMilliseconds(150)
$timer.Add_Tick({
    $c = $S.Child
    if (-not $c) { $timer.Stop(); return }
    $line = $null
    while ($c.Lines.TryDequeue([ref]$line)) { if (Read-Progress $line) { continue }; if ($S.Out) { [void]$S.Out.Add($line) } else { Add-Log $line }; if ($S.JobLines) { [void]$S.JobLines.Add($line) } }
    if ($c.Finished) {
        while ($c.Lines.TryDequeue([ref]$line)) { if (Read-Progress $line) { continue }; if ($S.Out) { [void]$S.Out.Add($line) } else { Add-Log $line }; if ($S.JobLines) { [void]$S.JobLines.Add($line) } }
        $timer.Stop()
        $S.Child = $null
        $done = $S.OnDone; $out = $S.Out
        $cel = $S.Celebrate; $jl = $S.JobLines; $close = $S.CloseOnSuccess
        $S.OnDone = $null; $S.Out = $null; $S.JobLines = $null
        Set-Busy $false
        if ($done) { & $done $c.Code $out }
        if ($cel) {
            # the job's own one-line summary when it has one ("Minimap angle set to Top down."), else nothing
            $sub = @($jl | Where-Object { $_ -and $_ -notmatch '^\s' -and $_ -ne (T 'gui_done') }) | Select-Object -Last 1
            Show-Toast ($c.Code -eq 0) $(if ($c.Code -eq 0) { [string]$sub } else { '' }) -Close:([bool]$close)
        }
    }
})
function Start-Mode([string]$ModeArgs, [scriptblock]$OnDone, [switch]$Capture, [string]$BusyText, [switch]$CloseOnSuccess) {
    if ($S.Child) { return }
    $S.OnDone = $OnDone
    $S.CloseOnSuccess = [bool]$CloseOnSuccess   # only the jobs that end a session (apply, fix, remove all) close the window
    $S.Out = if ($Capture) { New-Object System.Collections.ArrayList } else { $null }
    # data reads stay quiet; SetTheme hands straight on to the apply, which gets the card
    $S.Celebrate = -not $Capture -and $ModeArgs -notmatch '^-(ListJson|PlanJson|SetTheme)\b'
    $S.JobLines = if ($S.Celebrate) { New-Object System.Collections.ArrayList } else { $null }
    Set-Busy $true $BusyText
    $S.Child = New-Object VibeChild 'powershell.exe', "-NoProfile -ExecutionPolicy Bypass -File `"$Menu`" $ModeArgs$Pass -Progress"
    $timer.Start()
}
function Set-Busy([bool]$On, [string]$What) {
    Hide-PreviewPop
    foreach ($b in 'BtnApply', 'BtnFix', 'BtnRemoveAll', 'BtnRefresh', 'Looks', 'Profiles', 'Screen', 'Angle', 'Roads', 'Marker', 'Night', 'Fx', 'FxLevel', 'EventScore') { $ui[$b].IsEnabled = -not $On }
    # a row's version dropdown only wakes up again when its switch is on
    foreach ($c in $S.Controls) { $c.IsEnabled = -not $On -and -not ($c.Tag -is [hashtable] -and $c.Tag.Switch -and -not $c.Tag.Switch.IsChecked) }
    if ($On) { Set-BusyText $What } else { Set-BusyText ''; Update-Buttons }
    Update-NoMusic $On
}

# ---- "it's done" card: SUCCESS! with a pop, a shine sweep and sparks; CHECK THE LOG in red when a job stopped part way ----
function New-Anim([double[]]$Values, [double[]]$Times) {
    $a = New-Object Windows.Media.Animation.DoubleAnimationUsingKeyFrames
    for ($i = 0; $i -lt $Values.Count; $i++) {
        $k = New-Object Windows.Media.Animation.LinearDoubleKeyFrame $Values[$i], ([Windows.Media.Animation.KeyTime]::FromTimeSpan([TimeSpan]::FromSeconds($Times[$i])))
        [void]$a.KeyFrames.Add($k)
    }
    $a
}
# the one title line: "ViBECHECK MOD LOADER (VML) v<version> (build <n>)"; the build is the repo's commit count (none outside Git)
function Get-AppTitle {
    $t = 'ViBECHECK MOD LOADER (VML) v' + $S.Data.version
    if ($S.Data.build) { $t += ' (build ' + $S.Data.build + ')' }
    $t
}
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
function Get-StateColour($m) {
    if (-not $m) { return '#3A3F46' }
    switch ($m.state) { 'installed' { '#E9EBEE' } 'broken' { if ($m.updateOnly) { '#4FC3F7' } else { '#FFB020' } } default { '#3A3F46' } }
}
function Get-StateText($m) {
    if (-not $m) { return (T 'gui_not_installed') }
    switch ($m.state) { 'installed' { T 'gui_installed' } 'broken' { if ($m.updateOnly) { T 'gui_update' } else { T 'gui_broken' } } default { T 'gui_not_installed' } }
}
function Get-Groups {
    $groups = [ordered]@{}
    foreach ($m in $S.Data.mods) {
        if (-not $groups.Contains($m.group)) { $groups[$m.group] = New-Object System.Collections.ArrayList }
        [void]$groups[$m.group].Add($m)
    }
    $groups
}
function Get-Installed($members) { @($members | Where-Object { $_.state -ne 'available' })[0] }
function Get-Nice([string]$s) {
    # 'VCCC-CarArrow' -> 'Car Arrow', 'MapIcons-Mono' -> 'Map Icons Mono': the folder-style names read like labels.
    # A title with spaces is already a label ("Freddie Dredd - Endless Sea") and stays as it is.
    if ($s.Contains(' ')) { return $s.Trim() }
    $s = $s -replace '^VCCC-', ''
    $s = $s -creplace '([a-z])([A-Z])', '$1 $2'
    $s = $s -creplace '([A-Z]+)([A-Z][a-z])', '$1 $2'
    ($s -replace '-', ' ').Trim()
}
function Get-ShortTitle($m, $base) {
    if ($base -and $m.name -eq $base.name) { if ($m.optionLabel) { return $m.optionLabel } return (T 'gui_standard') }
    if ($m.optionLabel) { return $m.optionLabel }   # a version with its own label ("Glass + chase")
    if ($base -and $m.title.StartsWith($base.title + '-')) { return (Get-Nice $m.title.Substring($base.title.Length + 1)) }
    Get-Nice $m.title
}
function Set-RowSelection([string]$Key, [bool]$Themes, [string]$Base) {
    # switch on (or a new pick while on): install the picked version, or for the loading screens the picked theme
    if ($Themes) { $S.Sel[$Key] = 'VCCC-LoadingScreens'; if ($S.Pick[$Key]) { $S.Theme = $S.Pick[$Key] } }
    else { $S.Sel[$Key] = if ($S.Pick[$Key]) { $S.Pick[$Key] } elseif ($Base) { $Base } else { $Key } }
}
function Reset-Picks {
    # what each dropdown shows: the installed version, else the base; the loading screens: the current theme
    $S.Pick = @{}
    foreach ($g in (Get-Groups).GetEnumerator()) {
        $i = Get-Installed $g.Value
        $base = @($g.Value | Where-Object { $_.name -eq $g.Key })[0]
        # a retired version that's still installed points at the base, so Apply switches you over to it
        $S.Pick[$g.Key] = if ($i -and -not ($i.retired -and $base -and -not $base.retired)) { $i.name } elseif ($base) { $base.name } else { $g.Value[0].name }
    }
    if ($S.Data.theme) { $S.Pick['VCCC-LoadingScreens'] = [string]$S.Data.theme }
}
function Get-ThemeName([string]$name) {
    # 'club-colors' -> 'Club Colors'; the four seasonal themes go by their season (pick by game or real-life season)
    $season = @{ 'mexico' = 'Summer'; 'golden-hour' = 'Autumn'; 'snowline' = 'Winter'; 'sakura' = 'Spring' }[$name]
    if ($season) { return $season }
    (($name -split '-') | ForEach-Object { if ($_) { $_.Substring(0, 1).ToUpper() + $_.Substring(1) } }) -join ' '
}
function Test-ThemeChange {
    # a different loading theme picked while the loading screens stay (or get) installed
    [bool]($S.Sel['VCCC-LoadingScreens'] -and $S.Theme -and $S.Theme -ne $S.Data.theme)
}
function Get-Tip($m) {
    $t = $m.description
    if ($m.hint) { $t += "`n> " + $m.hint }
    if ($m.details) { $t += "`n`n" + $m.details }
    $t
}
# ---- preview pictures: previews\<mod folder>.png (or .jpg); with the switch on they pop out on hover (VML.Preview.ps1) ----
# The pictures stay out of Git for now (previews\ is ignored). A version without its own picture uses its base's.
$PreviewDir = Join-Path $Root 'previews'
$UiPrefs = Join-Path $Root 'backups\ui.json'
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
    $text = Get-Tip $m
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
    if ($f) { @{ File = $f; Title = (Get-Nice $m.title); Text = (Get-Tip $m) } } else { $null }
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
function Count-Changes {
    $n = 0
    foreach ($g in (Get-Groups).GetEnumerator()) {
        $inst = Get-Installed $g.Value
        $want = $S.Sel[$g.Key]
        $have = if ($inst) { $inst.name } else { $null }
        if ($want -ne $have) { $n++ }
    }
    if (Test-ThemeChange) { $n++ }
    $n
}
function Update-Buttons {
    if (-not $S.Data) { return }
    $n = Count-Changes
    $ui.BtnApply.Content = if ($n) { T 'gui_apply_n' $n } else { T 'gui_apply' }
    $broken = @($S.Data.mods | Where-Object { $_.state -eq 'broken' -and -not $_.retired }).Count
    $ui.BtnFix.Content = T 'gui_fix' $broken
    $running = [bool]$S.Data.running
    $ui.BtnApply.IsEnabled = ($n -gt 0) -and -not $running -and -not $S.Child
    $ui.BtnFix.IsEnabled = ($broken -gt 0) -and -not $running -and -not $S.Child
    $ui.BtnRemoveAll.IsEnabled = -not $running -and -not $S.Child -and [bool]@($S.Data.mods | Where-Object { $_.state -ne 'available' }).Count
    foreach ($e in $ui.Sections.Children) {
        if ($e.Tag -is [hashtable]) { $e.Tag.Label.Text = T 'gui_on_count' @($e.Tag.Groups | Where-Object { $S.Sel[$_] }).Count }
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
    $S.Controls = @()
    $groups = Get-Groups
    $order = 'menus', 'map', 'look', 'sound', 'startup', ''
    foreach ($cat in $order) {
        $mine = @($groups.GetEnumerator() | Where-Object { $base = @($_.Value | Where-Object { -not $_.variantOf })[0]; if (-not $base) { $base = $_.Value[0] }; ($base.category -eq $cat) -or ($cat -eq '' -and $order -notcontains $base.category) })
        if (-not $mine) { continue }
        $exp = New-Object Windows.Controls.Expander
        $head = New-Object Windows.Controls.DockPanel
        $title = New-Text (T ("gui_cat_" + $(if ($cat) { $cat } else { 'other' }))).ToUpper() '#FFFFFF' 14 'Bold'
        $summary = New-Text '' '#8C939C' 12
        $summary.Margin = '14,0,0,0'
        [void]$head.Children.Add($title); [void]$head.Children.Add($summary)
        $exp.Header = $head
        $body = New-Object Windows.Controls.StackPanel
        foreach ($g in $mine) {
            $members = @($g.Value)
            $base = @($members | Where-Object { $_.name -eq $g.Key })[0]
            if (-not $base) { $base = $members[0] }
            $ordered = @($base) + @($members | Where-Object { $_.name -ne $base.name })
            $row = New-Object Windows.Controls.Grid
            $row.Margin = '0,2,0,2'; $row.Height = 30
            foreach ($w in 22, 0, 0, 290) {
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
            $name = New-Text (Get-Nice $base.title) '#E9EBEE' 13 'SemiBold'
            # with a picture: click the name for the big view
            $pv = if ($S.Previews) { Get-PreviewPath $base $base } else { $null }
            if ($S.Previews) { Add-RowPreview $row $g.Key $members $base }
            if (-not $pv) { $name.ToolTip = New-Tip $base $base ''; [Windows.Controls.ToolTipService]::SetShowDuration($name, 60000) }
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
            $cb = $null
            $themes = ($key -eq 'VCCC-LoadingScreens' -and @($S.Data.themes).Count)
            if ($themes -or $members.Count -gt 1) {
                $cb = New-Object Windows.Controls.ComboBox
                $cb.Width = 210; $cb.Margin = '0,0,12,0'; $cb.VerticalAlignment = 'Center'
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
                if ($sender.IsChecked) { Set-RowSelection $k $sender.Tag.Themes $sender.Tag.Base } else { $S.Sel[$k] = $null }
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
        if ($cat -eq 'map') {
            # the HUD settings live with the HUD mods; move the strip here (it keeps its handlers)
            $ui.HudHolder.Content = $null
            $p = $ui.HudOptions.Parent
            if ($p -is [Windows.Controls.Panel]) { [void]$p.Children.Remove($ui.HudOptions) }
            [void]$body.Children.Add($ui.HudOptions)
        }
        $exp.Content = $body
        # header summary: how many of this section are on, and which version where there's a choice
        $catGroups = @($mine | ForEach-Object { $_.Key })
        $exp.Tag = @{ Groups = $catGroups; Label = $summary }
        # one section open at a time keeps the window from scrolling
        $exp.Add_Expanded({ param($sender) foreach ($e in $ui.Sections.Children) { if ($e -ne $sender) { $e.IsExpanded = $false } }; $S.Expanded = $sender.Header.Children[0].Text })
        if ($S.Expanded -and $title.Text -eq $S.Expanded) { $exp.IsExpanded = $true }
        [void]$ui.Sections.Children.Add($exp)
    }
    Update-Buttons
}

function Read-Json([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return $null }
    [IO.File]::ReadAllText($Path, [Text.Encoding]::UTF8) | ConvertFrom-Json
}
$ListFile = Join-Path $env:TEMP 'vibecheck_list.json'
$PlanFile = Join-Path $env:TEMP 'vibecheck_plan.json'

# hover text for one dropdown entry: opt_<setting>_<value as a slug> ('Car day/night' -> opt_marker_car_day_night); no text, no tip
function Set-OptTip($Item, [string]$Setting, [string]$Value) {
    $k = 'opt_' + $Setting + '_' + (($Value.ToLower() -replace '[^a-z0-9]+', '_').Trim('_'))
    if ($S.Text[$k]) { $Item.ToolTip = $S.Text[$k] }
}
function Fill-Screens {
    # the screen dropdown at the top: 21:9 vs 16:9 is all that changes (where the telemetry table sits)
    $S.ScreenLoading = $true
    $ui.ScreenLabel.Text = T 'gui_screen'
    $ui.SettingsRow.Visibility = 'Visible'   # hidden until the labels have text, or the empty boxes sit off the edge
    $ui.ScreenLabel.ToolTip = T 'gui_screen_tip'; $ui.Screen.ToolTip = T 'gui_screen_tip'
    $ui.Screen.Items.Clear()
    foreach ($scr in @($S.Data.screens)) {   # not $s: PowerShell names ignore case, $s IS $S
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = $(if ($scr -eq '3840x1600') { $scr + '  (21:9)' } elseif ($scr -eq '16:9') { '16:9  (1080p, 1440p, 4K)' } else { $scr }); $it.Tag = [string]$scr
        Set-OptTip $it 'screen' $scr; [void]$ui.Screen.Items.Add($it)
        if ($scr -eq $S.Data.screen) { $ui.Screen.SelectedItem = $it }
    }
    # the angle dropdown next to it (same guard: filling the list mustn't count as a pick)
    $ui.AngleLabel.Text = T 'gui_angle'
    $ui.AngleLabel.ToolTip = T 'gui_angle_tip'; $ui.Angle.ToolTip = T 'gui_angle_tip'
    $ui.Angle.Items.Clear()
    foreach ($ang in @($S.Data.angles)) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = $(if ($ang -match '^\d+$') { $ang + [char]0x00B0 } else { $ang }); $it.Tag = [string]$ang
        Set-OptTip $it 'angle' $ang; [void]$ui.Angle.Items.Add($it)
        if ($ang -eq $S.Data.angle) { $ui.Angle.SelectedItem = $it }
    }
    # road width next to it (same guard)
    $ui.RoadsLabel.Text = T 'gui_roads'
    $ui.RoadsLabel.ToolTip = T 'gui_roads_tip'; $ui.Roads.ToolTip = T 'gui_roads_tip'
    $ui.Roads.Items.Clear()
    foreach ($rw in @($S.Data.roadWidths)) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$rw; $it.Tag = [string]$rw
        Set-OptTip $it 'roads' $rw; [void]$ui.Roads.Items.Add($it)
        if ($rw -eq $S.Data.roads) { $ui.Roads.SelectedItem = $it }
    }
    # marker and map at night next to it (same guard); the arrows dropdown is gone (the vanilla player file has no styles)
    $ui.MarkerLabel.Text = T 'gui_marker'
    $ui.MarkerLabel.ToolTip = T 'gui_marker_tip'; $ui.Marker.ToolTip = T 'gui_marker_tip'
    $ui.Marker.Items.Clear()
    foreach ($mk in @($S.Data.markers)) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$mk; $it.Tag = [string]$mk
        Set-OptTip $it 'marker' $mk; [void]$ui.Marker.Items.Add($it)
        if ($mk -eq $S.Data.marker) { $ui.Marker.SelectedItem = $it }
    }
    $ui.NightLabel.Text = T 'gui_night'
    $ui.NightLabel.ToolTip = T 'gui_night_tip'; $ui.Night.ToolTip = T 'gui_night_tip'
    $ui.Night.Items.Clear()
    foreach ($nm in @($S.Data.nightModes)) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$nm; $it.Tag = [string]$nm
        Set-OptTip $it 'night' $nm; [void]$ui.Night.Items.Add($it)
        if ($nm -eq $S.Data.night) { $ui.Night.SelectedItem = $it }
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
        # Signal and Glint haven't been seen in game yet
        $it.Content = [string]$p + $(if ($p -in 'Signal', 'Glint') { '  (' + (T 'gui_experimental') + ')' } else { '' }); $it.Tag = [string]$p
        Set-OptTip $it 'fx' $p; [void]$ui.Fx.Items.Add($it)
        if ($p -eq $S.Data.fx) { $ui.Fx.SelectedItem = $it }
    }
    $ui.FxLevelLabel.Text = T 'gui_fx_level'
    $ui.FxLevelLabel.ToolTip = T 'gui_fx_level_tip'; $ui.FxLevel.ToolTip = T 'gui_fx_level_tip'
    if ($null -ne $S.Data.fxIntensity) { $ui.FxLevel.Value = [double]$S.Data.fxIntensity }
    $ui.FxLevelValue.Text = ('{0}%' -f [int]$ui.FxLevel.Value)
    # event score spot (same guard)
    $ui.EventLabel.Text = T 'gui_event'
    $ui.EventLabel.ToolTip = T 'gui_event_tip'; $ui.EventScore.ToolTip = T 'gui_event_tip'
    $ui.EventScore.Items.Clear()
    foreach ($e in @($S.Data.eventScores)) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$e + $(if ($e -ne 'Game default') { '  (' + (T 'gui_experimental') + ')' } else { '' }); $it.Tag = [string]$e
        Set-OptTip $it 'event' $e; [void]$ui.EventScore.Items.Add($it)
        if ($e -eq $S.Data.eventScore) { $ui.EventScore.SelectedItem = $it }
    }
    $S.ScreenLoading = $false
}
function Load-Data {
    Remove-Item -LiteralPath $ListFile -ErrorAction SilentlyContinue
    Start-Mode "-ListJson -JsonOut `"$ListFile`"" {
        param($code, $out)
        try { $S.Data = Read-Json $ListFile; if (-not $S.Data) { throw 'no list' } }
        catch {
            Add-Log ($out -join "`n"); Set-BusyText 'Could not read the mod list (see the log).'
            $ui.BtnRefresh.Content = 'Refresh'; Fill-Looks; $ui.BtnText.Content = 'Text menu'; $ui.HeadButtons.Visibility = 'Visible'
            return
        }
        $S.Text = @{}
        foreach ($p in $S.Data.text.PSObject.Properties) { $S.Text[$p.Name] = [string]$p.Value }
        $ui.Sub.Text = Get-AppTitle
        Fill-Screens
        $ui.BtnRefresh.Content = T 'gui_refresh'
        Fill-Looks
        $ui.BtnText.Content = T 'gui_advanced'
        $ui.HeadButtons.Visibility = 'Visible'
        $ui.BtnRemoveAll.Content = T 'gui_remove_all'
        $ui.Banner.Visibility = if ($S.Data.running) { 'Visible' } else { 'Collapsed' }
        $ui.BannerText.Text = T 'gui_game_running'
        $S.Sel = @{}
        foreach ($g in (Get-Groups).GetEnumerator()) { $i = Get-Installed $g.Value; $S.Sel[$g.Key] = if ($i) { $i.name } else { $null } }
        $S.Theme = [string]$S.Data.theme
        Reset-Picks
        $ui.Profiles.Items.Clear()
        $ph = New-Object Windows.Controls.ComboBoxItem
        $ph.Content = T 'gui_profile'; $ph.Tag = $null
        [void]$ui.Profiles.Items.Add($ph)
        foreach ($p in $S.Data.profiles) {
            $it = New-Object Windows.Controls.ComboBoxItem
            $it.Content = $p.name; $it.Tag = $p; $it.ToolTip = $p.summary
            [void]$ui.Profiles.Items.Add($it)
        }
        $ui.Profiles.SelectedIndex = 0
        Build-List
    } -Capture -BusyText 'Checking your mods...'
}

function Write-Selection {
    $names = @($S.Sel.Values | Where-Object { $_ })
    $f = Join-Path $env:TEMP 'vibecheck_selection.json'
    $json = ([ordered]@{ name = 'selection'; exact = $true; mods = $names } | ConvertTo-Json -Compress)
    [IO.File]::WriteAllText($f, $json, (New-Object Text.UTF8Encoding $false))
    $f
}

# The callbacks below run later, from the timer, after this click handler has returned, so anything they need
# lives in $S (script scope) or in a script-level function, never in a local of the handler.
function Start-ApplySelection {
    Start-Mode "-ApplySelection `"$($S.SelFile)`"" { param($c, $o) Add-Log ''; Add-Log (T 'gui_done'); Load-Data } -BusyText (T 'gui_working') -CloseOnSuccess
}
$ui.BtnApply.Add_Click({
    $S.SelFile = Write-Selection
    $S.ApplyTheme = if (Test-ThemeChange) { $S.Theme } else { $null }
    Remove-Item -LiteralPath $PlanFile -ErrorAction SilentlyContinue
    Start-Mode "-PlanJson `"$($S.SelFile)`" -JsonOut `"$PlanFile`"" {
        param($code, $out)
        try { $plan = Read-Json $PlanFile; if (-not $plan) { throw 'no plan' } } catch { Add-Log ($out -join "`n"); return }
        $lines = @()
        foreach ($r in $plan.remove) { $lines += '-  ' + (T 'plan_remove') + '  ' + $r }
        foreach ($w in $plan.switch) { $lines += '~  ' + (T 'plan_switch') + '  ' + $w.from + '  ->  ' + $w.to }
        foreach ($i in $plan.install) { $lines += '+  ' + (T 'plan_install') + '  ' + $i.title }
        foreach ($r in $plan.reinstall) { $lines += '*  ' + (T 'plan_reinstall') + '  ' + $r }
        if ($S.ApplyTheme) { $lines += '~  ' + (T 'gui_theme') + ': ' + (Get-ThemeName $S.ApplyTheme) }
        if (-not $lines) { Add-Log (T 'gui_nothing'); return }
        if (-not (Show-Confirm (T 'gui_confirm_title') ($lines -join "`n"))) { return }
        $ui.Log.Clear()
        # the theme first: it rewrites the loading screens' file (and swaps it in if they're installed), then the rest
        # a theme that didn't go in stops there with the red card (the log says why), so nothing half-applies
        if ($S.ApplyTheme) { Start-Mode "-SetTheme `"$($S.ApplyTheme)`"" { param($c, $o) if ($c -ne 0) { Add-Log ''; Add-Log (T 'gui_done'); Show-Toast $false ''; Load-Data } else { Start-ApplySelection } } -BusyText (T 'gui_working') }
        else { Start-ApplySelection }
    } -Capture -BusyText (T 'gui_checking')
})
$ui.BtnFix.Add_Click({ $ui.Log.Clear(); Start-Mode '-Fix' { param($c, $o) Add-Log (T 'gui_done'); Load-Data } -BusyText (T 'gui_working') -CloseOnSuccess })
$ui.BtnRemoveAll.Add_Click({
    if (Show-Confirm (T 'gui_remove_all') (T 'ask_remove_all') '#FF2A2A') { $ui.Log.Clear(); Start-Mode '-RemoveAll' { param($c, $o) Add-Log (T 'gui_done'); Load-Data } -BusyText (T 'gui_working') -CloseOnSuccess }
})
$ui.BtnRefresh.Add_Click({ Load-Data })
$ui.PreviewToggle.Add_Click({
    $S.Previews = [bool]$ui.PreviewToggle.IsChecked
    try {
        New-Item -ItemType Directory -Force (Split-Path $UiPrefs) | Out-Null
        [IO.File]::WriteAllText($UiPrefs, (@{ previews = $S.Previews } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
    } catch { }
    Build-List   # the tips are built with the rows
})
$ui.EventScore.Add_SelectionChanged({
    if ($S.ScreenLoading -or -not $ui.EventScore.SelectedItem) { return }
    $e = [string]$ui.EventScore.SelectedItem.Tag
    if ($e -eq [string]$S.Data.eventScore) { return }
    Start-Mode "-SetEventScore `"$e`"" { param($c, $o) Load-Data } -BusyText (T 'gui_working')
})
$ui.Fx.Add_SelectionChanged({
    if ($S.ScreenLoading -or -not $ui.Fx.SelectedItem) { return }
    $p = [string]$ui.Fx.SelectedItem.Tag
    if ($p -eq [string]$S.Data.fx) { return }
    Start-Mode "-SetFx `"$p`"" { param($c, $o) Load-Data } -BusyText (T 'gui_working')
})
# the slider applies once you let go of it (a short pause), not on every tick it passes
$S.FxTimer = New-Object Windows.Threading.DispatcherTimer
$S.FxTimer.Interval = [TimeSpan]::FromMilliseconds(700)
$S.FxTimer.Add_Tick({
    $S.FxTimer.Stop()
    $v = [int]$ui.FxLevel.Value
    if ($v -eq [int]$S.Data.fxIntensity) { return }
    Start-Mode "-SetFxIntensity $v" { param($c, $o) Load-Data } -BusyText (T 'gui_working')
})
$ui.FxLevel.Add_ValueChanged({
    $ui.FxLevelValue.Text = ('{0}%' -f [int]$ui.FxLevel.Value)
    if ($S.ScreenLoading) { return }
    $S.FxTimer.Stop(); $S.FxTimer.Start()
})
$ui.Angle.Add_SelectionChanged({
    if ($S.ScreenLoading -or -not $ui.Angle.SelectedItem) { return }
    $S.AnglePick = [string]$ui.Angle.SelectedItem.Tag
    if ($S.AnglePick -eq [string]$S.Data.angle) { return }
    Start-Mode "-SetAngle `"$($S.AnglePick)`"" { param($c, $o) Load-Data } -BusyText (T 'gui_working')
})
$ui.Roads.Add_SelectionChanged({
    if ($S.ScreenLoading -or -not $ui.Roads.SelectedItem) { return }
    $pick = [string]$ui.Roads.SelectedItem.Tag
    if ($pick -eq [string]$S.Data.roads) { return }
    Start-Mode "-SetRoads `"$pick`"" { param($c, $o) Load-Data } -BusyText (T 'gui_working')
})
$ui.Marker.Add_SelectionChanged({
    if ($S.ScreenLoading -or -not $ui.Marker.SelectedItem) { return }
    $pick = [string]$ui.Marker.SelectedItem.Tag
    if ($pick -eq [string]$S.Data.marker) { return }
    Start-Mode "-SetMarker `"$pick`"" { param($c, $o) Load-Data } -BusyText (T 'gui_working')
})
$ui.Night.Add_SelectionChanged({
    if ($S.ScreenLoading -or -not $ui.Night.SelectedItem) { return }
    $pick = [string]$ui.Night.SelectedItem.Tag
    if ($pick -eq [string]$S.Data.night) { return }
    Start-Mode "-SetNight `"$pick`"" { param($c, $o) Load-Data } -BusyText (T 'gui_working')
})
$ui.Screen.Add_SelectionChanged({
    if ($S.ScreenLoading -or -not $ui.Screen.SelectedItem) { return }
    $S.ScreenPick = [string]$ui.Screen.SelectedItem.Tag
    if ($S.ScreenPick -eq [string]$S.Data.screen) { return }
    Start-Mode "-SetScreen `"$($S.ScreenPick)`"" { param($c, $o) Load-Data } -BusyText (T 'gui_working')
})
# the other looks (Install-Drift / -Retro / -Throwback.ps1): same jobs, same back end; this window closes so only one installer runs
# ---- music: the installers' lo-fi 8-bit tune on loop, quiet (tools\make_retro_tune.py --style glitch builds it
# the first time); one mute switch for every installer window, kept in backups\retro.json ----
$Tune = Join-Path $PSScriptRoot 'retro_glitch.wav'
$MusicPrefs = Join-Path $Root 'backups\retro.json'
$S.Muted = $false
try { $S.Muted = [bool](Get-Content -LiteralPath $MusicPrefs -Raw | ConvertFrom-Json).muted } catch { }
function Set-MusicLabel {
    $k = if ($S.Muted) { 'retro_music_off' } else { 'retro_music_on' }
    $ui.BtnMusic.Content = if ($S.Text[$k]) { $S.Text[$k] } elseif ($S.Muted) { 'Music: off' } else { 'Music: on' }
}
function Start-Music {
    if ($S.Player -or -not (Test-Path -LiteralPath $Tune)) { return }
    $p = New-Object Windows.Media.MediaPlayer
    $p.Volume = 0.11
    $p.Add_MediaEnded({ $S.Player.Position = [TimeSpan]::Zero; $S.Player.Play() })
    $p.Open([Uri]$Tune)
    $S.Player = $p
    if (-not $S.Muted) { $p.Play() }
}
$tuneTimer = New-Object Windows.Threading.DispatcherTimer
$tuneTimer.Interval = [TimeSpan]::FromMilliseconds(300)
$tuneTimer.Add_Tick({ if ($S.TuneBuild -and $S.TuneBuild.Finished) { $tuneTimer.Stop(); if ($S.TuneBuild.Code -eq 0) { Start-Music }; $S.TuneBuild = $null } })
function Initialize-Music {
    # your own song wins: scripts\vml_music.mp3 (local, gitignored) plays in every installer window
    $mine = Join-Path $PSScriptRoot 'vml_music.mp3'
    if (Test-Path -LiteralPath $mine) { $script:Tune = $mine }
    if (Test-Path -LiteralPath $Tune) { Start-Music; return }
    # no tune yet: build it in the background (needs Python + numpy); no Python = no music, nothing else changes
    try { $S.TuneBuild = New-Object VibeChild 'python', ("-I `"" + (Join-Path $Root 'tools\make_retro_tune.py') + "`" --style glitch --out `"$Tune`""); $tuneTimer.Start() } catch { }
}
# the big disable-music button while it checks your mods (the Music button up top does the same, both ways)
function Update-NoMusic([bool]$Busy) {
    $t = T 'gui_music_disable'; if ($t -eq 'gui_music_disable') { $t = 'Disable music' }
    $ui.BtnNoMusic.Content = $t
    $ui.BtnNoMusic.Visibility = 'Collapsed'   # no music in the normal window
}
$ui.BtnMusic.Visibility = 'Collapsed'   # no music in the normal window, so no Music button either
$ui.BtnNoMusic.Add_Click({ if (-not $S.Muted) { $ui.BtnMusic.RaiseEvent((New-Object Windows.RoutedEventArgs ([Windows.Controls.Button]::ClickEvent))) }; Update-NoMusic $false })
$ui.BtnMusic.Add_Click({
    $S.Muted = -not $S.Muted
    try { New-Item -ItemType Directory -Force (Split-Path $MusicPrefs) | Out-Null; [IO.File]::WriteAllText($MusicPrefs, (@{ muted = $S.Muted } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false)) } catch { }
    if ($S.Player) { if ($S.Muted) { $S.Player.Pause() } else { $S.Player.Play() } }
    Set-MusicLabel
})
$win.Add_Closing({ if ($S.Player) { try { $S.Player.Stop(); $S.Player.Close() } catch { } } })
function Fill-Looks {
    Set-MusicLabel
    $S.LooksLoading = $true
    $ui.Looks.Items.Clear()
    foreach ($l in @(@('gui_looks', $null), @('gui_drift', 'Install-Drift.ps1'), @('gui_retro', 'Install-Retro.ps1'), @('gui_throwback', 'Install-Throwback.ps1'))) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = T $l[0]; $it.Tag = $l[1]
        if (-not $S.Text[$l[0]]) { $it.Content = @{ gui_looks = 'Looks'; gui_drift = 'Drift'; gui_retro = 'Retro'; gui_throwback = 'Throwback' }[$l[0]] }
        if ($l[1]) { Set-OptTip $it 'looks' ($l[0] -replace '^gui_') }
        [void]$ui.Looks.Items.Add($it)
    }
    $ui.Looks.SelectedIndex = 0
    $S.LooksLoading = $false
}
$ui.Looks.Add_SelectionChanged({
    if ($S.LooksLoading -or -not $ui.Looks.SelectedItem -or -not $ui.Looks.SelectedItem.Tag) { return }
    if ($S.Child) { $ui.Looks.SelectedIndex = 0; return }
    Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File `"$(Join-Path $PSScriptRoot $ui.Looks.SelectedItem.Tag)`"$Pass"
    $win.Close()
})
$ui.BtnText.Add_Click({ Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$Menu`"$Pass" })
$ui.Profiles.Add_SelectionChanged({
    $p = $ui.Profiles.SelectedItem.Tag
    if (-not $p) { return }
    # a profile fills the list; nothing happens until Apply
    $want = @($p.desired)
    foreach ($g in (Get-Groups).GetEnumerator()) {
        $hit = @($g.Value | Where-Object { $want -contains $_.name })[0]
        $S.Sel[$g.Key] = if ($hit) { $hit.name } else { $null }
    }
    Build-List
    Add-Log (T 'gui_profile_loaded' $p.name)
    $ui.Profiles.SelectedIndex = 0
})

$ui.BtnApply.Content = 'Apply changes'
Set-BusyText 'Checking your mods...'
if ($SelfTestPng) {
    Remove-Item -LiteralPath $ListFile -ErrorAction SilentlyContinue
    $c = New-Object VibeChild 'powershell.exe', "-NoProfile -ExecutionPolicy Bypass -File `"$Menu`" -ListJson -JsonOut `"$ListFile`"$Pass"
    while (-not $c.Finished) { Start-Sleep -Milliseconds 100 }
    $S.Data = Read-Json $ListFile
    if (-not $S.Data) { 'SELFTEST FAILED: no mod list'; $line = $null; while ($c.Lines.TryDequeue([ref]$line)) { $line }; return }
    foreach ($p in $S.Data.text.PSObject.Properties) { $S.Text[$p.Name] = [string]$p.Value }
    $ui.Sub.Text = Get-AppTitle
    Fill-Screens
    foreach ($b in @(@('BtnRefresh', 'gui_refresh'), @('BtnText', 'gui_advanced'), @('BtnRemoveAll', 'gui_remove_all'))) { $ui[$b[0]].Content = T $b[1] }
    Fill-Looks
    $ui.HeadButtons.Visibility = 'Visible'
    $ui.Banner.Visibility = if ($S.Data.running) { 'Visible' } else { 'Collapsed' }
    $ui.BannerText.Text = T 'gui_game_running'
    foreach ($g in (Get-Groups).GetEnumerator()) { $i = Get-Installed $g.Value; $S.Sel[$g.Key] = if ($i) { $i.name } else { $null } }
    $S.Theme = [string]$S.Data.theme
    Reset-Picks
    $ph = New-Object Windows.Controls.ComboBoxItem; $ph.Content = T 'gui_profile'; [void]$ui.Profiles.Items.Add($ph); $ui.Profiles.SelectedIndex = 0
    Set-BusyText ''
    Build-List
    if ($ExpandSection) { foreach ($e in $ui.Sections.Children) { if ($e.Header.Children[0].Text -eq (T "gui_cat_$ExpandSection").ToUpper()) { $e.IsExpanded = $true } } }
    if ($ToastTest -like 'ok*') { $ui.Log.Text = "  Reinstalled 'VCCC-DarkMode-Silver' (1 of 95 files written).`r`nDone." }
    if ($ToastTest) { Show-Toast ($ToastTest -like 'ok*') $(if ($ToastTest -like 'ok*') { 'Minimap angle set to Top down.' } else { '' }) -Freeze:($ToastTest -notlike '*anim') -Close }   # 'okanim' / 'failanim': run the real animations
    if ($TipFor) {
        $S.Previews = $true
        $m = @($S.Data.mods | Where-Object name -eq $TipFor)[0]
        $b = if ($m.variantOf) { @($S.Data.mods | Where-Object name -eq $m.variantOf)[0] } else { $m }
        # a popup can't be captured in a window shot, so draw the pop-out card itself (or the plain tip without a picture)
        $f = Get-PreviewPath $m $b
        if ($f) { $tip = New-PreviewCard; Set-PreviewCard $tip $f (Get-Nice $m.title) (Get-Tip $m) (T 'gui_preview_click') }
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
# set things up while playing, quit, hit Apply: the window notices the game closing (or starting) by itself, so Apply
# comes back without a refresh and the picks you made stay put
$gameWatch = New-Object Windows.Threading.DispatcherTimer
$gameWatch.Interval = [TimeSpan]::FromSeconds(2)
$gameWatch.Add_Tick({
    if (-not $S.Data -or $S.Child) { return }
    $now = [bool](Get-Process -Name 'forzahorizon6' -ErrorAction SilentlyContinue)
    if ($now -ne [bool]$S.Data.running) {
        $S.Data.running = $now
        $ui.Banner.Visibility = if ($now) { 'Visible' } else { 'Collapsed' }
        Update-Buttons
    }
})
$gameWatch.Start()
$win.Add_ContentRendered({ Load-Data })   # no music in the normal window (the other looks keep it)
[void]$win.ShowDialog()
