<#
  The preview pop-out every installer window shares: hover a mod (or one of its versions in a dropdown) that has a
  picture in previews\ and a dark glass card pops out next to the mouse with the picture, the name and what it does.
  Picked with the keyboard instead, it pops out beside the row. Dot-source it; it needs PresentationFramework.
  Show-PreviewPop $Target $File $Title $Text [-AtMouse] [-Hint text]  /  Hide-PreviewPop  /  New-PreviewCard (tests)
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
#>
$script:PopCache = @{}
function Get-PopBitmap([string]$Path) {
    if (-not $script:PopCache.ContainsKey($Path)) {
        $bi = New-Object Windows.Media.Imaging.BitmapImage
        $bi.BeginInit(); $bi.UriSource = New-Object Uri $Path; $bi.CacheOption = 'OnLoad'; $bi.DecodePixelWidth = 880; $bi.EndInit(); $bi.Freeze()
        $script:PopCache[$Path] = $bi
    }
    $script:PopCache[$Path]
}
function New-PopBrush([string]$Hex) { $b = New-Object Windows.Media.SolidColorBrush ([Windows.Media.ColorConverter]::ConvertFromString($Hex)); $b.Freeze(); $b }
# the card: picture on top, name, what it does; violet-to-teal edge with a soft glow
function New-PreviewCard {
    $card = New-Object Windows.Controls.Border
    $card.Background = New-PopBrush '#F20D0D11'
    $edge = New-Object Windows.Media.LinearGradientBrush
    $edge.StartPoint = '0,0'; $edge.EndPoint = '1,1'
    $edge.GradientStops.Add((New-Object Windows.Media.GradientStop ([Windows.Media.Color]::FromRgb(0xA6, 0x6B, 0xFF)), 0))
    $edge.GradientStops.Add((New-Object Windows.Media.GradientStop ([Windows.Media.Color]::FromRgb(0x00, 0xD1, 0xC1)), 1))
    $card.BorderBrush = $edge; $card.BorderThickness = '2'; $card.CornerRadius = '6'; $card.Padding = '8'; $card.Margin = '14'
    $fx = New-Object Windows.Media.Effects.DropShadowEffect
    $fx.Color = [Windows.Media.Color]::FromRgb(0xA6, 0x6B, 0xFF); $fx.BlurRadius = 22; $fx.ShadowDepth = 0; $fx.Opacity = 0.75
    $card.Effect = $fx
    $sp = New-Object Windows.Controls.StackPanel
    $sp.Width = 440
    $img = New-Object Windows.Controls.Image; $img.MaxWidth = 440; $img.MaxHeight = 360; $img.Stretch = 'Uniform'   # tall shots stay a sensible size
    [Windows.Media.RenderOptions]::SetBitmapScalingMode($img, 'HighQuality')
    $title = New-Object Windows.Controls.TextBlock; $title.FontSize = 15; $title.FontWeight = 'Bold'; $title.Foreground = New-PopBrush '#FFFFFF'; $title.Margin = '2,8,2,2'; $title.TextWrapping = 'Wrap'
    $text = New-Object Windows.Controls.TextBlock; $text.FontSize = 12; $text.Foreground = New-PopBrush '#C9CDD3'; $text.Margin = '2,0,2,2'; $text.TextWrapping = 'Wrap'
    $hint = New-Object Windows.Controls.TextBlock; $hint.FontSize = 11; $hint.FontStyle = 'Italic'; $hint.Foreground = New-PopBrush '#8C939C'; $hint.Margin = '2,4,2,0'; $hint.TextWrapping = 'Wrap'
    foreach ($x in $img, $title, $text, $hint) { [void]$sp.Children.Add($x) }
    $card.Child = $sp
    $card.RenderTransformOrigin = '0,0'
    $card.RenderTransform = New-Object Windows.Media.ScaleTransform 1, 1
    $card.IsHitTestVisible = $false
    $card.Tag = @{ Img = $img; Title = $title; Text = $text; Hint = $hint }
    $card
}
function Set-PreviewCard($Card, [string]$File, [string]$Title, [string]$Text, [string]$Hint) {
    $p = $Card.Tag
    $p.Img.Source = Get-PopBitmap $File
    $p.Title.Text = $Title
    $p.Text.Text = $Text; $p.Text.Visibility = if ($Text) { 'Visible' } else { 'Collapsed' }
    $p.Hint.Text = $Hint; $p.Hint.Visibility = if ($Hint) { 'Visible' } else { 'Collapsed' }
}
$script:Pop = $null
$script:PopShown = $null
# the card is a little window of its own; made click-through so the mouse goes straight past it to the row
# underneath (otherwise the row thinks the mouse left, hides the card, sees it again, shows it... and it flashes)
if (-not ('VmlPopHwnd' -as [type])) {
    Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices;
public static class VmlPopHwnd {
    [DllImport("user32.dll")] static extern int GetWindowLong(IntPtr h, int i);
    [DllImport("user32.dll")] static extern int SetWindowLong(IntPtr h, int i, int v);
    public static void ClickThrough(IntPtr h) { SetWindowLong(h, -20, GetWindowLong(h, -20) | 0x20 | 0x80000 | 0x08000000); }
}
'@
}
function Show-PreviewPop($Target, [string]$File, [string]$Title, [string]$Text, [switch]$AtMouse, [string]$Hint) {
    if (-not $File -or -not $Target) { Hide-PreviewPop; return }
    if (-not $script:Pop) {
        $script:Pop = New-Object Windows.Controls.Primitives.Popup
        $script:Pop.AllowsTransparency = $true; $script:Pop.StaysOpen = $true; $script:Pop.IsHitTestVisible = $false
        $script:Pop.Child = New-PreviewCard
    }
    $pop = $script:Pop
    $key = "$($Target.GetHashCode())|$File"
    if ($pop.IsOpen -and $script:PopShown -eq $key) { return }   # already showing this one: leave it be
    try { Set-PreviewCard $pop.Child $File $Title $Text $Hint } catch { Hide-PreviewPop; return }
    $pop.IsOpen = $false
    $pop.PlacementTarget = $Target
    if ($AtMouse) { $pop.Placement = 'MousePoint'; $pop.HorizontalOffset = 18; $pop.VerticalOffset = 16 }
    else { $pop.Placement = 'Right'; $pop.HorizontalOffset = 4; $pop.VerticalOffset = -14 }
    $pop.IsOpen = $true
    $script:PopShown = $key
    $src = [Windows.PresentationSource]::FromVisual($pop.Child)
    if ($src -is [Windows.Interop.HwndSource]) { try { [VmlPopHwnd]::ClickThrough($src.Handle) } catch { } }
    # a quick pop: grows from 0.9 and fades in
    $st = $pop.Child.RenderTransform
    $grow = New-Object Windows.Media.Animation.DoubleAnimation 0.9, 1, ([Windows.Duration][TimeSpan]::FromMilliseconds(140))
    $grow.EasingFunction = New-Object Windows.Media.Animation.BackEase
    $st.BeginAnimation([Windows.Media.ScaleTransform]::ScaleXProperty, $grow)
    $st.BeginAnimation([Windows.Media.ScaleTransform]::ScaleYProperty, $grow)
    $pop.Child.BeginAnimation([Windows.UIElement]::OpacityProperty, (New-Object Windows.Media.Animation.DoubleAnimation 0, 1, ([Windows.Duration][TimeSpan]::FromMilliseconds(140))))
}
function Hide-PreviewPop { $script:PopShown = $null; if ($script:Pop) { $script:Pop.IsOpen = $false } }
