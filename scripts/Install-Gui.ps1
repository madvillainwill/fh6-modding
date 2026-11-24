<#
.SYNOPSIS
  The vibecheck mod installer as a window: one row per mod, grouped in folding sections, a dropdown
  where a mod comes in versions, an on/off switch where it doesn't. Apply shows the plan and asks once.
  Everything runs through Mod-Menu.ps1's non-interactive modes (-ListJson / -PlanJson / -ApplySelection /
  -Fix / -RemoveAll / -Set*), so installs still go through Deploy-Mod.ps1 / Restore-Vanilla.ps1
  with backups, records and every safety check. The engine (jobs, data rules, apply, profiles, the loading bar,
  previews) is scripts\VML.Core.ps1, shared with the other looks; this file is just the window. The text menu (Mod-Menu.ps1) stays as the advanced view.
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
    [string]$ExpandSection,    # with -SelfTestPng: open this section (base / options / hud)
    [string]$TipFor,           # with -SelfTestPng: render that mod's hover tip instead of the window (previews on)
    [string]$LookFor,          # with -SelfTestPng: render the Looks dropdown's pop-out card for that look (e.g. rally)
    [string]$ToastTest,        # with -SelfTestPng: show the done card frozen ('ok' / 'fail'), or animated ('okanim' / 'failanim')
    [string]$TestKeys          # dummy-folder test: no window; click through these tokens (Btn:<name>, Switch:<mod>, Pick:<mod>:<i>, Profile:<i>), print the log
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Xaml

$Root = Split-Path $PSScriptRoot -Parent
$Menu = Join-Path $PSScriptRoot 'Mod-Menu.ps1'
$Pass = ''
if ($ConfigPath) { $Pass += " -ConfigPath `"$ConfigPath`"" }
if ($ModsPath) { $Pass += " -ModsPath `"$ModsPath`"" }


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
            <!-- the club sign's marquee: dim bulbs all the way round, a lit run hopping from bulb to bulb -->
            <Rectangle Grid.RowSpan="2" Margin="-11,-6,-11,-4" RadiusX="5" RadiusY="5" Stroke="#4DFF2BD6" StrokeThickness="2.2" StrokeDashArray="0 2.6" StrokeDashCap="Round" IsHitTestVisible="False"/>
            <Rectangle x:Name="Marquee" Grid.RowSpan="2" Margin="-11,-6,-11,-4" RadiusX="5" RadiusY="5" Stroke="#FFE3F9" StrokeThickness="2.2" StrokeDashArray="0 10.4" StrokeDashCap="Round" IsHitTestVisible="False">
              <Rectangle.Effect><DropShadowEffect Color="#FF2BD6" BlurRadius="7" ShadowDepth="0" Opacity="1"/></Rectangle.Effect>
            </Rectangle>
            <StackPanel x:Name="TitleRow" Orientation="Horizontal" HorizontalAlignment="Left">
              <TextBlock Text="///" FontSize="30" FontWeight="Black" FontStyle="Italic" Foreground="#FF2BD6" Margin="0,0,10,0"/>
              <TextBlock x:Name="TitleWord" Text="ViBECHECK" FontSize="30" FontWeight="Black" FontStyle="Italic" Foreground="#FFFFFF"/>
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
          <!-- VIBUNNY lounging by the pink stripes (shown when her frames are there) -->
          <Image x:Name="Bunny" Height="56" VerticalAlignment="Bottom" Margin="14,0,0,-3" Stretch="Uniform" IsHitTestVisible="False" Visibility="Collapsed"/>
          <TextBlock x:Name="Sub" FontFamily="Segoe UI, Yu Gothic UI, Meiryo UI" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="26,0,0,0"/>
        </StackPanel>
      </DockPanel>
      <!-- label + dropdown pairs; they wrap as pairs when the window is narrow -->
      <WrapPanel x:Name="SettingsRow" Grid.Row="1" Orientation="Horizontal" Margin="0,12,0,-6" Visibility="Hidden">
        <StackPanel Orientation="Horizontal" Margin="0,0,16,6">
          <TextBlock x:Name="ScreenLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
          <ComboBox x:Name="Screen" Width="140"/>
        </StackPanel>
        <StackPanel Orientation="Horizontal" Margin="0,0,16,6">
          <TextBlock x:Name="UiScaleLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
          <ComboBox x:Name="UiScale" Width="70"/>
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
        <StackPanel Orientation="Horizontal" Margin="0,0,16,6">
          <TextBlock x:Name="LayoutLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
          <ComboBox x:Name="Layout" Width="100"/>
        </StackPanel>
        <StackPanel Orientation="Horizontal" Margin="0,0,0,6">
          <TextBlock x:Name="NightLabel" Foreground="{StaticResource Dim}" VerticalAlignment="Center" Margin="0,0,8,0"/>
          <ComboBox x:Name="Night" Width="110"/>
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
foreach ($n in 'PreviewLabel', 'PreviewToggle', 'HudHolder', 'HudOptions', 'HudOptionsLabel', 'EventLabel', 'EventScore', 'Fx', 'FxLabel', 'FxLevel', 'FxLevelLabel', 'FxLevelValue', 'Angle', 'AngleLabel', 'Roads', 'RoadsLabel', 'Marker', 'MarkerLabel', 'Layout', 'LayoutLabel', 'Night', 'NightLabel', 'Screen', 'ScreenLabel', 'UiScale', 'UiScaleLabel', 'BtnRefresh', 'Looks', 'BtnMusic', 'BtnNoMusic', 'BtnText', 'Sub', 'Banner', 'BannerText', 'Sections', 'Busy', 'BtnApply', 'Profiles', 'BtnFix', 'BtnRemoveAll', 'Log', 'Toast', 'ToastSparks', 'ToastCard', 'ToastText', 'ToastSub', 'ToastHint', 'DoneShade', 'DoneArt', 'DoneArtText', 'BusyHint', 'ToastShine', 'TitleRow', 'SiteRow', 'HeadButtons', 'SettingsRow', 'Bunny', 'Marquee', 'TitleWord') { $ui[$n] = $win.FindName($n) }
# VIBUNNY, the club mascot, lying next to the trailing /// : her lie pose from tools\make_vibunny.py (my own drawing,
# kept local, 48 frames at 12 fps, a 4 s loop of ear sway, wink and blink). No frames, no bunny.
$script:BunnyFrames = $null; $script:BunnyAt = -1
$vbDir = Join-Path (Join-Path $PSScriptRoot 'vibunny') 'lie_art'
if (Test-Path -LiteralPath $vbDir) {
    $vbList = New-Object 'System.Collections.Generic.List[Windows.Media.Imaging.BitmapSource]'
    foreach ($vbFile in (Get-ChildItem -LiteralPath $vbDir -Filter '*.png' | Sort-Object Name)) {
        try { $vbPic = New-Object Windows.Media.Imaging.BitmapImage; $vbPic.BeginInit(); $vbPic.UriSource = New-Object Uri $vbFile.FullName; $vbPic.CacheOption = 'OnLoad'; $vbPic.EndInit(); $vbPic.Freeze(); $vbList.Add($vbPic) } catch { }
    }
    if ($vbList.Count) { $script:BunnyFrames = $vbList.ToArray() }
}
if ($script:BunnyFrames) {
    [Windows.Media.RenderOptions]::SetBitmapScalingMode($ui.Bunny, 'HighQuality')
    $ui.Bunny.Source = $script:BunnyFrames[0]; $ui.Bunny.Visibility = 'Visible'
    $ui.Sub.Margin = New-Object Windows.Thickness 10, 0, 0, 0
    if (-not ($SelfTestPng -or $TestKeys)) {
        $script:BunnyClock = [Diagnostics.Stopwatch]::StartNew()
        $script:BunnyTimer = New-Object Windows.Threading.DispatcherTimer
        $script:BunnyTimer.Interval = [TimeSpan]::FromMilliseconds(40)
        $script:BunnyTimer.Add_Tick({
            $i = [int][Math]::Floor($script:BunnyClock.Elapsed.TotalSeconds * 12) % $script:BunnyFrames.Length
            if ($i -ne $script:BunnyAt) { $script:BunnyAt = $i; $ui.Bunny.Source = $script:BunnyFrames[$i] }
        })
        $script:BunnyTimer.Start()
    }
}
# ---- the club site's sign, in the header: marquee bulbs, a letter that blinks out now and then, and a word of the
# line next to it that scrambles into katakana and back ----
# each letter of ViBECHECK gets its own brush so one can flicker on its own
$script:TitleInk = @()
$vbWord = $ui.TitleWord.Text; $ui.TitleWord.Text = ''
foreach ($vbCh in $vbWord.ToCharArray()) {
    $vbInk = New-Object Windows.Media.SolidColorBrush ([Windows.Media.Colors]::White)
    $vbRun = New-Object Windows.Documents.Run ([string]$vbCh); $vbRun.Foreground = $vbInk
    [void]$ui.TitleWord.Inlines.Add($vbRun); $script:TitleInk += $vbInk
}
$script:SignRnd = New-Object Random 23
function Start-Flicker([int]$i) {   # a dying neon tube: off, on, off for a beat, back on
    $k = New-Object Windows.Media.Animation.DoubleAnimationUsingKeyFrames
    foreach ($f in @(@(0, 0.12), @(0.05, 1), @(0.11, 0.12), @(0.28, 0.12), @(0.33, 1), @(0.4, 0.3), @(0.44, 1))) {
        [void]$k.KeyFrames.Add((New-Object Windows.Media.Animation.DiscreteDoubleKeyFrame $f[1], ([Windows.Media.Animation.KeyTime]::FromTimeSpan([TimeSpan]::FromSeconds($f[0])))))
    }
    $script:TitleInk[$i].BeginAnimation([Windows.Media.Brush]::OpacityProperty, $k)
}
# the scramble: letters turn into katakana left to right, then come back left to right (Step 0..Len+10)
function Get-Scramble([string]$Text, [int]$At, [int]$Len, [int]$Step) {
    $c = $Text.ToCharArray()
    for ($j = 0; $j -lt $Len; $j++) { if ($Step -ge $j -and $Step -lt 10 + $j) { $c[$At + $j] = [char](0x30A2 + $script:SignRnd.Next(0, 0x51)) } }
    -join $c
}
$script:Scr = @{ Base = $null; Set = $null; At = 0; Len = 0; Step = 0 }
function Start-Scramble {
    $t = [string]$ui.Sub.Text
    $words = @([regex]::Matches($t, '[A-Za-z]{3,}'))
    if (-not $words.Count) { return }
    $w = $words[$script:SignRnd.Next(0, $words.Count)]
    $script:Scr.Base = $t; $script:Scr.Set = $t; $script:Scr.At = $w.Index; $script:Scr.Len = $w.Length; $script:Scr.Step = 0
    $script:ScrTimer.Start()
}
if (-not ($SelfTestPng -or $TestKeys)) {
    # the lit bulbs hop one bulb on every 0.15 s (the dash pattern is a lit bulb then three dark ones)
    $mq = New-Object Windows.Media.Animation.DoubleAnimationUsingKeyFrames
    for ($q = 0; $q -lt 4; $q++) { [void]$mq.KeyFrames.Add((New-Object Windows.Media.Animation.DiscreteDoubleKeyFrame (-2.6 * $q), ([Windows.Media.Animation.KeyTime]::FromTimeSpan([TimeSpan]::FromSeconds(0.15 * $q))))) }
    $mq.Duration = New-Object Windows.Duration ([TimeSpan]::FromSeconds(0.6)); $mq.RepeatBehavior = [Windows.Media.Animation.RepeatBehavior]::Forever
    $ui.Marquee.BeginAnimation([Windows.Shapes.Shape]::StrokeDashOffsetProperty, $mq)
    $script:ScrTimer = New-Object Windows.Threading.DispatcherTimer
    $script:ScrTimer.Interval = [TimeSpan]::FromMilliseconds(45)
    $script:ScrTimer.Add_Tick({
        $z = $script:Scr
        if ([string]$ui.Sub.Text -ne $z.Set) { $script:ScrTimer.Stop(); return }   # new text came in: it wins
        $z.Step++
        $z.Set = if ($z.Step -ge $z.Len + 10) { $z.Base } else { Get-Scramble $z.Base $z.At $z.Len $z.Step }
        $ui.Sub.Text = $z.Set
        if ($z.Step -ge $z.Len + 10) { $script:ScrTimer.Stop() }
    })
    # every few seconds one or the other: a letter flickers (more often), or a word scrambles
    $script:SignTimer = New-Object Windows.Threading.DispatcherTimer
    $script:SignTimer.Interval = [TimeSpan]::FromSeconds(4)
    $script:SignTimer.Add_Tick({
        if ($script:SignRnd.Next(0, 3) -eq 0) { if (-not $script:ScrTimer.IsEnabled) { Start-Scramble } }
        else { Start-Flicker ($script:SignRnd.Next(0, $script:TitleInk.Count)) }
        $script:SignTimer.Interval = [TimeSpan]::FromSeconds(3 + $script:SignRnd.NextDouble() * 4)
    })
    $script:SignTimer.Start()
}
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

# the engine every installer window shares (jobs, data rules, apply, profiles, loading bar, previews); VML keeps its
# darker off-dots, smooth animations and its short title bar
$VmlName = 'vml'
$StateOffColour = '#3A3F46'
$LinearAnims = $true
$KeepTitle = $true
. (Join-Path $PSScriptRoot 'VML.Core.ps1')
$S.Expanded = $null; $S.Controls = @(); $S.ScreenLoading = $false; $S.ScreenPick = $null; $S.AnglePick = $null; $S.FxTimer = $null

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
function On-Progress([double]$Frac) { if ($ui.Busy.Children.Count) { Set-BusyProgress $Frac } }   # the core's loading bar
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
function Show-Confirm([string]$Title, [string]$Body, [string]$Accent = '#FF2BD6', [scriptblock]$OnYes) {
    if ($S0Headless) { [void]$S.LogLines.Add("confirm: $Title | " + ($Body -replace "`n", ' / ')); if ($OnYes) { & $OnYes; return }; return $true }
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
    if ($OnYes) { if ($r) { & $OnYes }; return }
    [bool]$r
}

function Set-Busy([bool]$On, [string]$What) {
    Hide-PreviewPop
    foreach ($b in 'BtnApply', 'BtnFix', 'BtnRemoveAll', 'BtnRefresh', 'Looks', 'Profiles', 'Screen', 'UiScale', 'Angle', 'Roads', 'Marker', 'Layout', 'Night', 'Fx', 'FxLevel', 'EventScore') { $ui[$b].IsEnabled = -not $On }
    # a row's version dropdown only wakes up again when its switch is on
    foreach ($c in $S.Controls) { $c.IsEnabled = -not $On -and -not ($c.Tag -is [hashtable] -and $c.Tag.Switch -and -not $c.Tag.Switch.IsChecked) }
    $S.Busy = $On
    if ($On) { Set-BusyText $What } else { Set-BusyText ''; Update-Buttons }
}

# ---- "it's done" card: SUCCESS! with a pop, a shine sweep and sparks; CHECK THE LOG in red when a job stopped part way ----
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
# ---- preview pictures: previews\<mod folder>.png (or .jpg); with the switch on they pop out on hover (VML.Preview.ps1) ----
# The pictures stay out of Git for now (previews\ is ignored). A version without its own picture uses its base's.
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
    $text = Get-FullTip $m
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
    if ($f) { @{ File = $f; Title = (Get-Nice $m.title); Text = (Get-FullTip $m) } } else { $null }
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
function Update-Buttons {
    if (-not $S.Data) { return }
    $ui.Banner.Visibility = if ($S.Data.running) { 'Visible' } else { 'Collapsed' }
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
    foreach ($pr in @(@('screen', 'ScreenLabel', 'gui_screen'), @('uiscale', 'UiScaleLabel', 'gui_uiscale'), @('angle', 'AngleLabel', 'gui_angle'), @('roads', 'RoadsLabel', 'gui_roads'), @('marker', 'MarkerLabel', 'gui_marker'), @('layout', 'LayoutLabel', 'gui_layout'), @('night', 'NightLabel', 'gui_night'), @('fx', 'FxLabel', 'gui_fx'), @('fxlevel', 'FxLevelLabel', 'gui_fx_level'), @('event', 'EventLabel', 'gui_event'))) {
        $lb = $ui[$pr[1]]; if (-not $lb) { continue }
        $on = [bool]$S.SetPending[$pr[0]]
        $lb.Text = (T $pr[2]) + $(if ($on) { ' *' } else { '' })
        $lb.Foreground = if ($on) { $win.FindResource('Pink') } else { $win.FindResource('Dim') }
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
    # base mods (plain on/off), mods with options (a dropdown), then the HUD settings strip in a section of its own
    $rows = @(Get-ModRows)
    foreach ($cat in 'base', 'options', 'hud') {
        $mine = @($rows | Where-Object { $_.Category -eq $cat } | ForEach-Object { [pscustomobject]@{ Key = $_.Key; Value = $_.Members } })
        if (-not $mine -and $cat -ne 'hud') { continue }
        $exp = New-Object Windows.Controls.Expander
        $head = New-Object Windows.Controls.DockPanel
        $title = New-Text $(if ($cat -eq 'hud') { (T 'gui_hud_options').ToUpper() } else { (T ("gui_cat_" + $cat)).ToUpper() }) '#FFFFFF' 14 'Bold'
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
        if ($cat -eq 'hud') {
            # the HUD settings get their own section; move the strip here (it keeps its handlers)
            $ui.HudHolder.Content = $null
            $p = $ui.HudOptions.Parent
            if ($p -is [Windows.Controls.Panel]) { [void]$p.Children.Remove($ui.HudOptions) }
            [void]$body.Children.Add($ui.HudOptions)
            $ui.HudOptionsLabel.Visibility = 'Collapsed'   # the section title already says it
        }
        $exp.Content = $body
        # header summary: how many of this section are on, and which version where there's a choice
        $catGroups = @($mine | ForEach-Object { $_.Key })
        if ($cat -ne 'hud') { $exp.Tag = @{ Groups = $catGroups; Label = $summary } }
        # one section open at a time keeps the window from scrolling
        $exp.Add_Expanded({ param($sender) foreach ($e in $ui.Sections.Children) { if ($e -ne $sender) { $e.IsExpanded = $false } }; $S.Expanded = $sender.Header.Children[0].Text })
        if ($S.Expanded -and $title.Text -eq $S.Expanded) { $exp.IsExpanded = $true }
        [void]$ui.Sections.Children.Add($exp)
    }
    Update-Buttons
}


# ---- the window's side of the engine (VML.Core.ps1 calls these) ----
function Clear-Log { $ui.Log.Clear() }
function Show-Log([bool]$On) {
    if (-not $On) { return }
    Show-DoneArt $false
    if (-not $S.Data) {   # the list didn't come: say so, and keep the header usable
        Set-BusyText 'Could not read the mod list (see the log).'
        $ui.BtnRefresh.Content = 'Refresh'; Fill-Looks; $ui.BtnText.Content = 'Text menu'; $ui.HeadButtons.Visibility = 'Visible'
    }
}
function On-Data {
    $ui.Sub.Text = Get-LoaderName
    Fill-Screens
    $ui.BtnRefresh.Content = T 'gui_refresh'
    Fill-Looks
    $ui.BtnText.Content = T 'gui_advanced'
    $ui.HeadButtons.Visibility = 'Visible'
    $ui.BtnRemoveAll.Content = T 'gui_remove_all'
    $ui.BannerText.Text = T 'gui_game_running'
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
}
function On-Selection { Build-List }
function On-PreviewChanged { $ui.PreviewToggle.IsChecked = [bool]$S.Previews; Build-List }   # the tips are built with the rows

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
        if ($scr -eq (Get-PendingOr 'screen' $S.Data.screen)) { $ui.Screen.SelectedItem = $it }
    }
    # the game's UI scale next to it (same guard)
    $ui.UiScaleLabel.Text = T 'gui_uiscale'
    $ui.UiScaleLabel.ToolTip = T 'gui_uiscale_tip'; $ui.UiScale.ToolTip = T 'gui_uiscale_tip'
    $ui.UiScale.Items.Clear()
    foreach ($us in @($S.Data.uiScales)) {
        if (-not $us) { continue }
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$us + '%'; $it.Tag = [string]$us
        [void]$ui.UiScale.Items.Add($it)
        if ($us -eq (Get-PendingOr 'uiscale' $S.Data.uiScale)) { $ui.UiScale.SelectedItem = $it }
    }
    # the angle dropdown next to it (same guard: filling the list mustn't count as a pick)
    $ui.AngleLabel.Text = T 'gui_angle'
    $ui.AngleLabel.ToolTip = T 'gui_angle_tip'; $ui.Angle.ToolTip = T 'gui_angle_tip'
    $ui.Angle.Items.Clear()
    foreach ($ang in @($S.Data.angles)) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = $(if ($ang -match '^\d+$') { $ang + [char]0x00B0 } else { $ang }); $it.Tag = [string]$ang
        Set-OptTip $it 'angle' $ang; [void]$ui.Angle.Items.Add($it)
        if ($ang -eq (Get-PendingOr 'angle' $S.Data.angle)) { $ui.Angle.SelectedItem = $it }
    }
    # road width next to it (same guard)
    $ui.RoadsLabel.Text = T 'gui_roads'
    $ui.RoadsLabel.ToolTip = T 'gui_roads_tip'; $ui.Roads.ToolTip = T 'gui_roads_tip'
    $ui.Roads.Items.Clear()
    foreach ($rw in @($S.Data.roadWidths)) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$rw; $it.Tag = [string]$rw
        Set-OptTip $it 'roads' $rw; [void]$ui.Roads.Items.Add($it)
        if ($rw -eq (Get-PendingOr 'roads' $S.Data.roads)) { $ui.Roads.SelectedItem = $it }
    }
    # marker and map at night next to it (same guard); the arrows dropdown is gone (the vanilla player file has no styles)
    $ui.MarkerLabel.Text = T 'gui_marker'
    $ui.MarkerLabel.ToolTip = T 'gui_marker_tip'; $ui.Marker.ToolTip = T 'gui_marker_tip'
    $ui.Marker.Items.Clear()
    foreach ($mk in @($S.Data.markers)) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$mk; $it.Tag = [string]$mk
        Set-OptTip $it 'marker' $mk; [void]$ui.Marker.Items.Add($it)
        if ($mk -eq (Get-PendingOr 'marker' $S.Data.marker)) { $ui.Marker.SelectedItem = $it }
    }
    $ui.LayoutLabel.Text = T 'gui_layout'
    $ui.LayoutLabel.ToolTip = T 'gui_layout_tip'; $ui.Layout.ToolTip = T 'gui_layout_tip'
    $ui.Layout.Items.Clear()
    foreach ($ly in @($S.Data.layouts)) {
        if (-not $ly) { continue }
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$ly; $it.Tag = [string]$ly
        Set-OptTip $it 'layout' $ly; [void]$ui.Layout.Items.Add($it)
        if ($ly -eq (Get-PendingOr 'layout' $S.Data.layout)) { $ui.Layout.SelectedItem = $it }
    }
    $ui.NightLabel.Text = T 'gui_night'
    $ui.NightLabel.ToolTip = T 'gui_night_tip'; $ui.Night.ToolTip = T 'gui_night_tip'
    $ui.Night.Items.Clear()
    foreach ($nm in @($S.Data.nightModes)) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$nm; $it.Tag = [string]$nm
        Set-OptTip $it 'night' $nm; [void]$ui.Night.Items.Add($it)
        if ($nm -eq (Get-PendingOr 'night' $S.Data.night)) { $ui.Night.SelectedItem = $it }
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
        if ($p -eq (Get-PendingOr 'fx' $S.Data.fx)) { $ui.Fx.SelectedItem = $it }
    }
    $ui.FxLevelLabel.Text = T 'gui_fx_level'
    $ui.FxLevelLabel.ToolTip = T 'gui_fx_level_tip'; $ui.FxLevel.ToolTip = T 'gui_fx_level_tip'
    if ($null -ne $S.Data.fxIntensity) { $ui.FxLevel.Value = [double](Get-PendingOr 'fxlevel' $S.Data.fxIntensity) }
    $ui.FxLevelValue.Text = ('{0}%' -f [int]$ui.FxLevel.Value)
    # event score spot (same guard)
    $ui.EventLabel.Text = T 'gui_event'
    $ui.EventLabel.ToolTip = T 'gui_event_tip'; $ui.EventScore.ToolTip = T 'gui_event_tip'
    $ui.EventScore.Items.Clear()
    foreach ($e in @($S.Data.eventScores)) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = [string]$e + $(if ($e -ne 'Game default') { '  (' + (T 'gui_experimental') + ')' } else { '' }); $it.Tag = [string]$e
        Set-OptTip $it 'event' $e; [void]$ui.EventScore.Items.Add($it)
        if ($e -eq (Get-PendingOr 'event' $S.Data.eventScore)) { $ui.EventScore.SelectedItem = $it }
    }
    # a dropdown with one choice isn't a choice: hide it and its label (the minimap angle is Vanilla only now)
    foreach ($pair in @('Screen', 'ScreenLabel'), @('UiScale', 'UiScaleLabel'), @('Angle', 'AngleLabel'), @('Roads', 'RoadsLabel'), @('Marker', 'MarkerLabel'), @('Layout', 'LayoutLabel'), @('Night', 'NightLabel'), @('Fx', 'FxLabel'), @('EventScore', 'EventLabel')) {
        $v = if ($ui[$pair[0]].Items.Count -gt 1) { 'Visible' } else { 'Collapsed' }
        $ui[$pair[0]].Visibility = $v; $ui[$pair[1]].Visibility = $v
    }
    $S.ScreenLoading = $false
}


$ui.BtnApply.Add_Click({ Invoke-Apply })
$ui.BtnFix.Add_Click({ Invoke-Fix })
$ui.BtnRemoveAll.Add_Click({ Invoke-RemoveAll })
$ui.BtnRefresh.Add_Click({ Invoke-Refresh })
$ui.PreviewToggle.Add_Click({ if ([bool]$ui.PreviewToggle.IsChecked -ne [bool]$S.Previews) { Switch-Previews } })
# every dropdown only queues its value; Apply runs them (Refresh drops them)
function Set-DropPick([string]$Key, $Combo) {
    if ($S.ScreenLoading -or -not $Combo.SelectedItem) { return }
    $set = Find-Setting $Key
    if ($set) { Set-SettingValue $set ([string]$Combo.SelectedItem.Tag) }
}
$ui.EventScore.Add_SelectionChanged({ Set-DropPick 'event' $ui.EventScore })
$ui.Fx.Add_SelectionChanged({ Set-DropPick 'fx' $ui.Fx })
$ui.Angle.Add_SelectionChanged({ if ($ui.Angle.SelectedItem -and -not $S.ScreenLoading) { $S.AnglePick = [string]$ui.Angle.SelectedItem.Tag }; Set-DropPick 'angle' $ui.Angle })
$ui.Roads.Add_SelectionChanged({ Set-DropPick 'roads' $ui.Roads })
$ui.UiScale.Add_SelectionChanged({ Set-DropPick 'uiscale' $ui.UiScale })
$ui.Marker.Add_SelectionChanged({ Set-DropPick 'marker' $ui.Marker })
$ui.Layout.Add_SelectionChanged({ Set-DropPick 'layout' $ui.Layout })
$ui.Night.Add_SelectionChanged({ Set-DropPick 'night' $ui.Night })
$ui.Screen.Add_SelectionChanged({ if ($ui.Screen.SelectedItem -and -not $S.ScreenLoading) { $S.ScreenPick = [string]$ui.Screen.SelectedItem.Tag }; Set-DropPick 'screen' $ui.Screen })
# the effects slider: the exact value, queued like the dropdowns
$ui.FxLevel.Add_ValueChanged({
    $ui.FxLevelValue.Text = ('{0}%' -f [int]$ui.FxLevel.Value)
    if ($S.ScreenLoading -or $null -eq $S.Data.fxIntensity) { return }
    Set-PendingSetting 'fxlevel' (T 'gui_fx_level') '-SetFxIntensity' ([string][int]$ui.FxLevel.Value) ([string][int]$S.Data.fxIntensity) $true { param($v) "$v%" }
})
# the other looks (Install-Drift / -Retro (ViBECiTY) / -NightDrive.ps1): same jobs, same back end; this window closes so only one installer runs
# no music in the normal window (the other looks keep it), so no music buttons either
$ui.BtnMusic.Visibility = 'Collapsed'; $ui.BtnNoMusic.Visibility = 'Collapsed'
function Fill-Looks {
    $S.LooksLoading = $true
    $ui.Looks.Items.Clear()
    foreach ($l in @(@('gui_looks', $null), @('gui_drift', 'Install-Drift.ps1'), @('gui_retro', 'Install-Retro.ps1'), @('gui_nightdrive', 'Install-NightDrive.ps1'))) {
        $it = New-Object Windows.Controls.ComboBoxItem
        $it.Content = T $l[0]; $it.Tag = $l[1]
        if (-not $S.Text[$l[0]]) { $it.Content = @{ gui_looks = 'Looks'; gui_drift = 'Drift'; gui_retro = 'ViBECiTY'; gui_nightdrive = 'NiGHTDRiVE' }[$l[0]] }
        if ($l[1]) {
            # hover a look: its picture (scripts\looks\<name>.jpg, tools\make_look_thumbs.ps1) pops out beside it
            $nm = $l[0] -replace '^gui_'
            $pic = Join-Path $PSScriptRoot "looks\$nm.jpg"
            $txt = $S.Text["opt_looks_$nm"]
            if (Test-Path -LiteralPath $pic) {
                $it.Resources['vmlpop'] = @{ File = $pic; Title = [string]$it.Content; Text = $txt }
                $it.Add_MouseEnter({ param($sender) $d = $sender.Resources['vmlpop']; Show-PreviewPop $sender $d.File $d.Title $d.Text })
                $it.Add_MouseLeave({ Hide-PreviewPop })
            } elseif ($txt) { $it.ToolTip = $txt }
        }
        [void]$ui.Looks.Items.Add($it)
    }
    $ui.Looks.SelectedIndex = 0
    $S.LooksLoading = $false
}
$ui.Looks.Add_DropDownClosed({ Hide-PreviewPop })
$ui.Looks.Add_SelectionChanged({
    if ($S.LooksLoading -or -not $ui.Looks.SelectedItem -or -not $ui.Looks.SelectedItem.Tag) { return }
    if ($S.Child) { $ui.Looks.SelectedIndex = 0; return }
    Open-Look ([string]$ui.Looks.SelectedItem.Tag)
})
$ui.BtnText.Add_Click({ Open-TextMenu })
$ui.Profiles.Add_SelectionChanged({
    $p = $ui.Profiles.SelectedItem.Tag
    if (-not $p) { return }
    Use-Profile $p   # fills the list (and the dropdowns); nothing happens until Apply
    $ui.Profiles.SelectedIndex = 0
})

$ui.BtnApply.Content = 'Apply changes'
Set-BusyText 'Checking your mods...'
if ($SelfTestPng) {
    $d = Get-ListNow
    if (-not $d) { 'SELFTEST FAILED: no mod list'; return }
    Use-Data $d
    Set-BusyText ''
    if ($env:VML_FXTEST) {
        $script:TitleInk[5].Opacity = 0.12
        $m = [regex]::Match([string]$ui.Sub.Text, 'LOADER'); if ($m.Success) { $ui.Sub.Text = Get-Scramble $ui.Sub.Text $m.Index $m.Length 6 }
        $ui.Marquee.StrokeDashOffset = -2.6
    }
    if ($ExpandSection) { $want = if ($ExpandSection -eq 'hud') { (T 'gui_hud_options').ToUpper() } else { (T "gui_cat_$ExpandSection").ToUpper() }; foreach ($e in $ui.Sections.Children) { if ($e.Header.Children[0].Text -eq $want) { $e.IsExpanded = $true } } }
    if ($ToastTest -like 'ok*') { $ui.Log.Text = "  Reinstalled 'VCCC-DarkMode-Silver' (1 of 95 files written).`r`nDone." }
    if ($ToastTest) { Show-Toast ($ToastTest -like 'ok*') $(if ($ToastTest -like 'ok*') { 'Minimap angle set to Top down.' } else { '' }) -Freeze:($ToastTest -notlike '*anim') -Close }   # 'okanim' / 'failanim': run the real animations
    if ($LookFor) {
        # the Looks card, drawn on its own (a popup can't be captured in a window shot)
        $it = @($ui.Looks.Items | Where-Object { $_.Resources['vmlpop'] -and $_.Resources['vmlpop'].File -like "*\$LookFor.jpg" })[0]
        if (-not $it) { "SELFTEST FAILED: no card for $LookFor"; return }
        $d = $it.Resources['vmlpop']; $tip = New-PreviewCard; Set-PreviewCard $tip $d.File $d.Title $d.Text ''
        $TipFor = '-'
    }
    if ($TipFor) {
        $S.Previews = $true
        $m = @($S.Data.mods | Where-Object name -eq $TipFor)[0]
        $b = if ($m.variantOf) { @($S.Data.mods | Where-Object name -eq $m.variantOf)[0] } else { $m }
        # a popup can't be captured in a window shot, so draw the pop-out card itself (or the plain tip without a picture)
        $f = if ($LookFor) { $null } else { Get-PreviewPath $m $b }
        if ($LookFor) { } elseif ($f) { $tip = New-PreviewCard; Set-PreviewCard $tip $f (Get-Nice $m.title) (Get-FullTip $m) (T 'gui_preview_click') }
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
# set things up while playing, quit, hit Apply: the core notices the game closing (or starting) by itself, so Apply
# comes back without a refresh and your picks stay put (the banner follows in Update-Buttons)
Start-GameWatch
# ---- -TestKeys (dummy folder only): click through the window without showing it, then print what happened ----
function Invoke-Key([string]$K) { $false }
function Send-TestToken([string]$Token) {
    $kind, $a, $b = $Token -split ':', 3
    switch ($kind) {
        'Btn' { $ui[$a].RaiseEvent((New-Object Windows.RoutedEventArgs ([Windows.Controls.Primitives.ButtonBase]::ClickEvent))) }
        'Switch' { foreach ($c in $S.Controls) { if ($c.Tag -is [hashtable] -and $c.Tag.Key -eq $a -and $c -is [Windows.Controls.Primitives.ToggleButton]) { $c.IsChecked = -not $c.IsChecked; $c.RaiseEvent((New-Object Windows.RoutedEventArgs ([Windows.Controls.Primitives.ButtonBase]::ClickEvent))) } } }
        'Pick' { foreach ($c in $S.Controls) { if ($c -is [Windows.Controls.ComboBox] -and $c.Tag.Key -eq $a) { $c.SelectedIndex = [int]$b } } }
        'Profile' { $ui.Profiles.SelectedIndex = [int]$a }
        'Set' { $ui[$a].SelectedIndex = [int]$b; [void]$S.LogLines.Add('queued: ' + (@($S.SetPending.Keys) -join ', ') + ' | ' + $ui.BtnApply.Content + ' | ' + ($ui[$a + 'Label'].Text)) }   # Set:<dropdown>:<i>, e.g. Set:Marker:2
    }
}
function Get-TestState([string]$What) {
    if ($What -ne 'end') { return '' }
    'SEL: ' + ((@($S.Sel.GetEnumerator() | Sort-Object Key | ForEach-Object { "$($_.Key)=$($_.Value)" })) -join ' ')
    'INSTALLED: ' + ((@($S.Data.mods | Where-Object { $_.state -ne 'available' } | ForEach-Object { $_.name })) -join ' ')
    'APPLY: ' + $ui.BtnApply.Content + ' (' + $ui.BtnApply.IsEnabled + ')'
    'TOAST: ' + $(if ($ui.Toast.Opacity -gt 0) { $ui.ToastText.Text + ' ' + $ui.ToastSub.Text } else { '-' })
    foreach ($l in @($ui.Log.Text -split "`r?`n" | Where-Object { $_ }) | Select-Object -Last 6) { 'LOG: ' + $l }
}
if ($TestKeys) { Start-TestKeys 980 760; return }
$win.Add_ContentRendered({ Load-Data })   # no music in the normal window (the other looks keep it)
[void]$win.ShowDialog()
