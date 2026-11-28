<#
.SYNOPSIS
Headless HUD simulator: renders the minimap navi screen (HUDAnnaControl from the staged VCCC-Minimap UI.zip, hosted
the way the theme's A_Hud does it) to a PNG, so layout changes can be checked without starting the game.

.DESCRIPTION
Positions and sizes follow the real files; looks are rough. The game XAML is turned into plain WPF:
  FZMaterial    -> Border (fill = Color, stroke presets -> border of the preset's Thickness, gradient presets -> gradient)
  FZTextBlock   -> TextBlock (Bahnschrift SemiBold Condensed, FontSize from CapHeight via the font's cap height)
  the live map  -> a few road lines over whatever is behind the glass
Styles, triggers, storyboards and effects are dropped; each element is drawn in its resting state, which is its own
attributes plus the plain Setters of its Style (BasedOn followed inside the file). Bindings get sample values or go.
Animated-only pieces (boot screen, idle screen, flash, chase, offline/connect copies, options list, chat cards,
distance chip, region strip) stay hidden; -ShowTransient shows the options list, chat cards and distance chip.
Use -ShowCommands for the open COMMS menu with sample messages.

The layout pick is applied to COPIES in a temp folder (tools/set_minimap_layout.py on the zip + notification layer,
tools/set_theme_layout.py on the theme's A_Hud). Nothing in the repo or the game folder is changed.

HUD model (notes/knowledge/layout.md): S = k * min(W/1920, H/1080) px per unit; the HUD is W/S x H/S units. The game
keeps ~17.4 extra units on the left (-LeftOffset), applied to everything on the HUD. The radar ring is drawn from the
theme's dock margin and scale plus the measured code offset (-342 x, +10 up per unit of scale).

.EXAMPLE
powershell -NoProfile -STA -File tools\hud_sim.ps1 -Out work\sim\std.png -Screen 3840x1600 -Layout Clean -Grid
#>
param(
    [string]$Out = 'work\sim\hud.png',
    [string]$Screen = '3840x1600',
    [double]$Scale = 0.66,
    [double]$UiScale = 0,           # the VML UI scale pick to simulate (0 = the one matching -Scale, as a player would set it)
    [string]$Layout = 'Standard',   # any preset in tools\layouts
    [switch]$Grid,
    [switch]$ShowTransient,
    [switch]$ShowCommands,
    [double]$LeftOffset = 0,
    [string]$Theme = 'VCCC-DarkMode-Silver',
    [string]$Minimap = 'VCCC-Minimap',
    [string]$DumpXaml = '',
    [switch]$Quiet
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2
$layoutDir = if ($env:VML_LAYOUTS) { $env:VML_LAYOUTS } else { Join-Path (Split-Path $PSScriptRoot -Parent) 'tools\layouts' }
if (-not (Test-Path -LiteralPath (Join-Path $layoutDir "$Layout.json"))) { throw "no layout preset named '$Layout' in $layoutDir" }

if ([System.Threading.Thread]::CurrentThread.GetApartmentState() -ne 'STA') {
    throw 'WPF needs an STA thread: run with powershell -STA (or pwsh -STA).'
}

Add-Type -AssemblyName PresentationCore, PresentationFramework, WindowsBase, System.Xaml
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem

$Repo = Split-Path -Parent $PSScriptRoot
$Inv = [System.Globalization.CultureInfo]::InvariantCulture
function F([double]$v) { return $v.ToString('0.###', $Inv) }

# ---------------------------------------------------------------- inputs on copies
$zipSrc = Join-Path $Repo "mods\$Minimap\mediapc\UI.zip"
$noteSrc = Join-Path $Repo "mods\$Minimap\mediapc\UI\Scenes\Anthem\A_NotificationLayer.xaml"
$hudSrc = Join-Path $Repo "mods\$Theme\mediapc\UI\Scenes\Anthem\A_Hud.xaml"
foreach ($p in $zipSrc, $hudSrc) { if (-not (Test-Path -LiteralPath $p)) { throw "missing: $p" } }

$tmp = Join-Path ([System.IO.Path]::GetTempPath()) ('hud_sim_' + [guid]::NewGuid().ToString('N').Substring(0, 8))
$tmpAnthem = Join-Path $tmp 'mediapc\UI\Scenes\Anthem'
$tmpTheme = Join-Path $tmp 'theme'
$tmpThemeAnthem = Join-Path $tmpTheme 'mediapc\UI\Scenes\Anthem'
New-Item -ItemType Directory -Force -Path $tmpAnthem, $tmpThemeAnthem | Out-Null
$zipCopy = Join-Path $tmp 'mediapc\UI.zip'
Copy-Item -LiteralPath $zipSrc -Destination $zipCopy
if (Test-Path -LiteralPath $noteSrc) { Copy-Item -LiteralPath $noteSrc -Destination $tmpAnthem }
$hudCopy = Join-Path $tmpThemeAnthem 'A_Hud.xaml'
Copy-Item -LiteralPath $hudSrc -Destination $hudCopy

$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { $py = Get-Command py -ErrorAction SilentlyContinue }
$warnings = New-Object System.Collections.Generic.List[string]
function Invoke-Py([string[]]$a) {
    if (-not $py) { $warnings.Add('python not found: layout pick not applied'); return }
    $o = & $py.Source -I @a 2>&1
    if ($LASTEXITCODE -ne 0) { $warnings.Add(($a[0] + ': ' + ($o -join ' '))) }
    elseif (-not $Quiet) { Write-Host ('  ' + ($o -join ' ')) }
}
try {
    if (Test-Path -LiteralPath (Join-Path $tmpAnthem 'A_NotificationLayer.xaml')) {
        Invoke-Py @((Join-Path $Repo 'tools\set_minimap_layout.py'), $zipCopy, $Layout)
    } else { $warnings.Add('no A_NotificationLayer.xaml next to the zip: layout pick not applied') }
    Invoke-Py @((Join-Path $Repo 'tools\set_theme_layout.py'), $tmpTheme, $Layout)

    $za = [System.IO.Compression.ZipFile]::OpenRead($zipCopy)
    try {
        $entry = $za.Entries | Where-Object { $_.FullName -eq 'Controls/HUDAnnaControl.xaml' } | Select-Object -First 1
        if (-not $entry) { throw 'Controls/HUDAnnaControl.xaml not in the zip' }
        $sr = New-Object System.IO.StreamReader($entry.Open(), [System.Text.Encoding]::UTF8)
        $annaText = $sr.ReadToEnd(); $sr.Close()
    } finally { $za.Dispose() }
    $hudText = [System.IO.File]::ReadAllText($hudCopy)
} finally {
    Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
}

# ---------------------------------------------------------------- theme host values
function Get-Num([string]$text, [string]$pattern, [double]$default, [string]$what) {
    $m = [regex]::Match($text, $pattern)
    if ($m.Success) { return [double]::Parse($m.Groups[1].Value, $Inv) }
    $warnings.Add("A_Hud: $what not found, using $default"); return $default
}
$annaScale = Get-Num $hudText 'x:Name="VCCC_Anna"[^>]*>\s*<local:HUDAnnaControl\.RenderTransform>\s*(?:<TransformGroup>\s*)?<ScaleTransform ScaleX="([\d.]+)"' 1.25 'minimap scale'
# UI scale holders (tools/make_hud_size.py): every one of our pieces scaled by the same factor about its corner
# taken from the parameters, never from the working copy: that holds this PC's own baked pick
$uiF = if ($UiScale -gt 0) { 66.0 / $UiScale } else { 0.66 / $Scale }
if (-not [regex]::IsMatch($hudText, '<ScaleTransform ScaleY="[\d.]+" ScaleX="[\d.]+"/>')) { $warnings.Add('A_Hud: no UI scale holders found, simulating without them'); $uiF = 1.0 }
$dockM = [regex]::Match($hudText, '<Thickness x:Key="VCCC_Thickness_RadarDock">([-\d.]+),[-\d.]+,[-\d.]+,([-\d.]+)</Thickness>')
if ($dockM.Success) { $dockL = [double]::Parse($dockM.Groups[1].Value, $Inv); $dockB = [double]::Parse($dockM.Groups[2].Value, $Inv) }
else { $dockL = 402.5; $dockB = 45; $warnings.Add('A_Hud: radar dock not found, using 402.5,45') }
$radarScale = Get-Num $hudText '<Grid x:Name="HUDProximity"[\s\S]*?<ScaleTransform ScaleX="([\d.]+)"' 1.08 'radar scale'
$spdM = [regex]::Match($hudText, 'x:Name="VCCC_Speedo"[^>]*Margin="0,0,([-\d.]+),([-\d.]+)"[\s\S]*?<ScaleTransform ScaleX="([\d.]+)"')
$convM = [regex]::Match($hudText, '<local:HUDMiniLeaderboardControl[^>]*Margin="([-\d.]+),0,0,([-\d.]+)"')

# ---------------------------------------------------------------- XAML conversion
$NS_X = 'http://schemas.microsoft.com/winfx/2006/xaml'
$NS_L = 'clr-namespace:ForzaUI'
$doc = New-Object System.Xml.XmlDocument
$doc.LoadXml($annaText.TrimStart([char]0xFEFF))
$uc = $doc.DocumentElement

$Res = @{}
foreach ($c in $uc.ChildNodes) {
    if ($c.NodeType -ne 'Element' -or $c.LocalName -ne 'UserControl.Resources') { continue }
    foreach ($rd in $c.ChildNodes) {
        if ($rd.NodeType -ne 'Element') { continue }
        $items = if ($rd.LocalName -eq 'ResourceDictionary') { $rd.ChildNodes } else { @($rd) }
        foreach ($r in $items) {
            if ($r.NodeType -ne 'Element') { continue }
            $k = $r.GetAttribute('Key', $NS_X)
            if ($k) { $Res[$k] = $r }
        }
    }
}
# game-wide resources the control uses but doesn't define
$GlobalRes = @{
    'A_Color_HUDAnna_CommandGlassPanel' = '#E6050508'; 'A_Color_QuickChat_Dynamic' = '#FFFF2BD6'
    'H_Color_Primary_White' = '#FFFFFFFF'; 'A_Color_Status_Text' = '#FFFFFFFF'; 'A_Color_Destination_Text' = '#FFFFFFFF'
    'A_Color_Status_Text_Faded' = '#80FFFFFF'
}

function Get-ResValue([string]$key) {
    if ($Res.ContainsKey($key)) {
        $r = $Res[$key]
        switch ($r.LocalName) {
            { $_ -in 'Double', 'Thickness', 'Color', 'String', 'CornerRadius', 'Boolean', 'Int32', 'GridLength' } { return $r.InnerText.Trim() }
            'SolidColorBrush' { return $r.GetAttribute('Color') }
        }
        return $null
    }
    if ($GlobalRes.ContainsKey($key)) { return $GlobalRes[$key] }
    return $null
}

# value of an attribute or setter: literal, a resolvable StaticResource, or $null (binding etc.)
function Resolve-Value([string]$v) {
    if ($null -eq $v) { return $null }
    $t = $v.Trim()
    if (-not $t.StartsWith('{')) { return $v }
    if ($t.StartsWith('{}')) { return $t.Substring(2) }
    $m = [regex]::Match($t, '^\{StaticResource\s+([^\s}]+)\s*\}$')
    if ($m.Success) { return Get-ResValue $m.Groups[1].Value }
    return $null
}

$PropKeep = @('Width', 'Height', 'MinWidth', 'MinHeight', 'MaxWidth', 'MaxHeight', 'Margin', 'Padding',
    'HorizontalAlignment', 'VerticalAlignment', 'Visibility', 'Opacity', 'ClipToBounds', 'RenderTransformOrigin',
    'Orientation', 'Grid.Row', 'Grid.Column', 'Grid.RowSpan', 'Grid.ColumnSpan', 'DockPanel.Dock', 'Panel.ZIndex',
    'LastChildFill', 'Stretch', 'StretchDirection', 'Data', 'Fill', 'Stroke', 'StrokeThickness', 'StrokeLineJoin',
    'StrokeStartLineCap', 'StrokeEndLineCap', 'Text', 'Color', 'Preset', 'CapHeight', 'FontFamily', 'TextAlignment',
    'TextWrapping', 'TextTrimming', 'ImageSource')
# per WPF type: which kept properties it understands
$FE = @('Width', 'Height', 'MinWidth', 'MinHeight', 'MaxWidth', 'MaxHeight', 'Margin', 'HorizontalAlignment',
    'VerticalAlignment', 'Visibility', 'Opacity', 'ClipToBounds', 'RenderTransformOrigin', 'Grid.Row', 'Grid.Column',
    'Grid.RowSpan', 'Grid.ColumnSpan', 'DockPanel.Dock', 'Panel.ZIndex')
$TypeProps = @{
    'Grid' = $FE; 'Decorator' = $FE; 'Canvas' = $FE; 'Border' = $FE + @('Padding')
    'StackPanel' = $FE + @('Orientation'); 'DockPanel' = $FE + @('LastChildFill')
    'Viewbox' = $FE + @('Stretch', 'StretchDirection')
    'Path' = $FE + @('Data', 'Fill', 'Stroke', 'StrokeThickness', 'StrokeLineJoin', 'StrokeStartLineCap', 'StrokeEndLineCap', 'Stretch')
    'Rectangle' = $FE + @('Fill', 'Stroke', 'StrokeThickness'); 'Ellipse' = $FE + @('Fill', 'Stroke', 'StrokeThickness')
    'TextBlock' = $FE + @('TextAlignment', 'TextWrapping', 'TextTrimming')
}
$Containers = @('Grid', 'Decorator', 'StackPanel', 'DockPanel', 'Viewbox', 'Canvas', 'Border', 'Path', 'Rectangle', 'Ellipse')
$KeepPropElems = @('RenderTransform', 'LayoutTransform', 'RowDefinitions', 'ColumnDefinitions', 'OpacityMask')
$DropElems = @('AudioEvent', 'MapViewControllerTrackingMiniMap', 'MapViewControllerTrackingMiniMapAnchoring',
    'Control', 'ContentPresenter', 'ItemsPresenter', 'Image', 'MediaElement', 'StartAudioTrigger')

# hidden at rest no matter what the style says (animated / data-driven pieces)
$ForceHide = @('VCCC_Boot', 'VCCC_Recal', 'VCCC_Flash', 'VCCC_Chase', 'VCCC_Options', 'VCCC_History',
    'DestinationContainer', 'RegionEnteredText', 'AutoDriveContainer', 'QuickChatNotificationIcon', 'AnnaButton')
$TransientShow = @('VCCC_Options', 'VCCC_History', 'DestinationContainer')
# decoration that only ever shows mid-animation: drawn at full strength so the layout picks show their effect
$DecorStyle = '^VCCC_Style_(Spark\d+|SatFrame0|TagChase\w+|TagLineChase)$'

$CapRatio = 0.71
try {
    $tf = New-Object System.Windows.Media.Typeface((New-Object System.Windows.Media.FontFamily 'Bahnschrift'),
        [System.Windows.FontStyles]::Normal, [System.Windows.FontWeights]::SemiBold, [System.Windows.FontStretches]::Condensed)
    $gt = $null
    if ($tf.TryGetGlyphTypeface([ref]$gt)) { $CapRatio = $gt.CapsHeight }
} catch { }

$script:Names = New-Object 'System.Collections.Generic.HashSet[string]'
$script:Stats = @{ elements = 0; dropped = 0 }

function Esc([string]$s) { return [System.Security.SecurityElement]::Escape($s) }

function Norm-Prop([string]$p) {
    $p = $p.Trim().Trim('(', ')')
    if ($p -match ':' -and $p -notmatch 'ZPanel\.ZIndex') { return $null }
    if ($p -match 'ZPanel\.ZIndex$') { return 'Panel.ZIndex' }
    if ($p -match '^(Grid|DockPanel|Panel)\.(Row|Column|RowSpan|ColumnSpan|Dock|ZIndex)$') { return $p }
    return ($p -split '\.')[-1]
}

function Get-StyleSetters($style, [int]$depth = 0) {
    $out = [ordered]@{}
    if ($null -eq $style -or $depth -gt 10) { return $out }
    $bo = $style.GetAttribute('BasedOn')
    if ($bo) {
        $m = [regex]::Match($bo, '\{StaticResource\s+([^\s}]+)\s*\}')
        if ($m.Success -and $Res.ContainsKey($m.Groups[1].Value)) {
            $base = Get-StyleSetters $Res[$m.Groups[1].Value] ($depth + 1)
            foreach ($k in $base.Keys) { $out[$k] = $base[$k] }
        }
    }
    foreach ($s in $style.ChildNodes) {
        if ($s.NodeType -ne 'Element' -or $s.LocalName -ne 'Setter') { continue }
        $p = Norm-Prop $s.GetAttribute('Property')
        if (-not $p -or $PropKeep -notcontains $p) { continue }
        if (-not $s.HasAttribute('Value')) { continue }
        $raw = $s.GetAttribute('Value')
        if ($p -eq 'Preset' -or $p -eq 'Text') { $out[$p] = $raw; continue }
        $v = Resolve-Value $raw
        if ($null -ne $v) { $out[$p] = $v } elseif ($out.Contains($p)) { $out.Remove($p) }
    }
    return $out
}

function Get-SampleText([string]$styleKey, [string]$raw) {
    if ($raw -match 'VCCC_BrandText') { return 'v5.0' }
    if ($raw -match 'DestinationDistance' -or $styleKey -match 'Destination') { return '1.2 mi' }
    if ($styleKey -match 'ANNA') { return 'ANNA' }
    if ($styleKey -match 'QuickChat') { return 'CHAT' }
    if ($styleKey -match 'RegionEntered') { return 'SAKURA BAY' }
    if ($styleKey -match 'AutoDrive') { return 'AUTO DRIVE' }
    if ($raw -match 'CarShortName') { return 'SUPRA' }
    return ''
}

function Convert-Plain($el) {
    # transforms, brushes, row/column definitions: literal attributes only
    $sb = New-Object System.Text.StringBuilder
    $ln = $el.LocalName
    [void]$sb.Append('<' + $ln)
    foreach ($a in $el.Attributes) {
        if ($a.Prefix -eq 'xmlns' -or $a.Name -eq 'xmlns' -or $a.NamespaceURI -eq $NS_X -or $a.NamespaceURI -eq $NS_L) { continue }
        $v = Resolve-Value $a.Value
        if ($null -eq $v) { continue }
        [void]$sb.Append(' ' + $a.LocalName + '="' + (Esc $v) + '"')
    }
    $kids = @($el.ChildNodes | Where-Object { $_.NodeType -eq 'Element' })
    if ($kids.Count -eq 0) { [void]$sb.Append('/>'); return $sb.ToString() }
    [void]$sb.Append('>')
    foreach ($k in $kids) { [void]$sb.Append((Convert-Plain $k)) }
    [void]$sb.Append('</' + $ln + '>')
    return $sb.ToString()
}

function Get-RoadsXaml {
    return '<Viewbox Stretch="Fill"><Canvas Width="100" Height="100">' +
        '<Path Stroke="#C8D2DAE2" StrokeThickness="1.6" StrokeLineJoin="Round" Data="M-5,70 C20,62 35,55 50,52 S85,40 105,30"/>' +
        '<Path Stroke="#A0D2DAE2" StrokeThickness="1.1" Data="M38,-5 C42,20 46,40 50,52 S56,80 60,105"/>' +
        '<Path Stroke="#78D2DAE2" StrokeThickness="0.7" Data="M-5,25 L30,30 L50,52 M70,105 L72,70 L85,40 M50,52 L95,75"/>' +
        '<Path Stroke="#5AD2DAE2" StrokeThickness="0.5" Data="M10,-5 L15,40 L-5,90 M80,-5 L85,40 M20,105 L35,75 L60,68"/>' +
        '</Canvas></Viewbox>'
}

function Get-SampleList([string]$kind) {
    if ($kind -eq 'options') {
        $rows = ''
        $setters = Get-StyleSetters $Res['A_Style_FZTextBlock_AutoScrollCommandItem']
        $cap = if ($setters.Contains('CapHeight')) { [double]::Parse($setters['CapHeight'], $Inv) } else { 7.68 }
        $template = $Res['A_DataTemplate_SpeechItem']
        $label = if ($template) { $template.SelectSingleNode('.//*[local-name()="FZTextBlock" and @Text="{Binding Command}"]') }
        $keyGlyph = if ($template) { $template.SelectSingleNode('.//*[local-name()="Viewbox" and *[local-name()="ControllerButtonControl"]]') }
        $keyDock = if ($keyGlyph -and $keyGlyph.GetAttribute('DockPanel.Dock') -eq 'Left') { 'Left' } else { 'Right' }
        $keyWidth = if ($keyDock -eq 'Left') { '6' } else { '10' }
        $keyOpacity = if ($keyDock -eq 'Left') { '0.6' } else { '1' }
        $keyFont = if ($keyDock -eq 'Left') { '5' } else { '7' }
        $keyMargin = if ($keyDock -eq 'Left') { '7,0,0,0' } else { '2,0,7,0' }
        $align = 'Center'
        $margin = '0'
        if ($label -and $label.GetAttribute('HorizontalAlignment') -eq 'Left') {
            $align = 'Left'
            $labelInset = [double]::Parse(($label.ParentNode.GetAttribute('Margin') -split ',')[0], $Inv)
            $itemStyle = Get-StyleSetters $Res['A_Style_FrameworkElement_CommandItem']
            $itemInset = [double]::Parse(($itemStyle['Margin'] -split ',')[0], $Inv)
            $margin = (F ($labelInset + $(if ($keyDock -eq 'Left') { 0 } else { $itemInset }))) + ',0,0,0'
        }
        $fill = (Get-StyleSetters $Res['A_Style_FZMaterial_CommandItem_Background'])['Color']
        if (-not $fill) { $fill = '#E6050508' }
        $key = 0
        foreach ($t in 'Let''s go exploring!', 'Hi', 'Cheers!', 'My bad...') {
            $key++
            $rows += '<Grid Height="23" Margin="0,0,0,2"><Border Background="' + $fill + '" BorderBrush="#FF000000" BorderThickness="1"/>' +
                '<DockPanel><Border DockPanel.Dock="' + $keyDock + '" Margin="' + $keyMargin + '" VerticalAlignment="Center" Width="' + $keyWidth + '" Height="' + $keyWidth + '" Opacity="' + $keyOpacity + '" Background="#CFFFFFFF">' +
                '<TextBlock HorizontalAlignment="Center" VerticalAlignment="Center" Foreground="#FF050508" FontSize="' + $keyFont + '" Text="' + $key + '"/></Border>' +
                '<TextBlock HorizontalAlignment="' + $align + '" Margin="' + $margin + '" VerticalAlignment="Center" Foreground="#FFFFFFFF" FontFamily="Bahnschrift" FontWeight="SemiBold" FontStretch="Condensed" FontSize="' + (F ($cap / $CapRatio)) + '" Text="' + (Esc $t) + '"/></DockPanel></Grid>'
        }
        return '<StackPanel VerticalAlignment="Top">' + $rows + '</StackPanel>'
    }
    $cards = ''
    foreach ($t in 'driftking: nice line', 'tandem_tom: follow me', 'v_8: gg', 'sakura_ace: lets go') {
        # navi v6: each message is a box like GPS / COMMS: 23 tall in a 25 row, text 7 in, chip-sized text
        $cards += '<Grid Height="25" HorizontalAlignment="Left"><Border Margin="0,1,0,1" Background="#E6050508" BorderBrush="#59FFFFFF" BorderThickness="1"/>' +
            '<TextBlock Margin="7,0,7,0" VerticalAlignment="Center" Foreground="#FFFFFFFF" FontFamily="Bahnschrift" FontWeight="SemiBold" FontStretch="Condensed" FontSize="' + (F (6.4 / $CapRatio)) + '" Text="' + (Esc $t) + '"/></Grid>'
    }
    return '<Grid Height="100" VerticalAlignment="Bottom" ClipToBounds="False"><StackPanel VerticalAlignment="Bottom">' + $cards + '</StackPanel></Grid>'
}

function Convert-Element($el, [bool]$shown) {
    $ln = $el.LocalName
    if ($ln.Contains('.')) { return '' }
    if ($DropElems -contains $ln) { $script:Stats.dropped++; return '' }
    $script:Stats.elements++
    $name = $el.GetAttribute('Name', $NS_X)
    if (-not $name) { $name = $el.GetAttribute('Name') }

    # style: attribute or inline <X.Style>
    $style = $null; $styleKey = ''
    $sa = $el.GetAttribute('Style')
    if ($sa) {
        $m = [regex]::Match($sa, '\{StaticResource\s+([^\s}]+)\s*\}')
        if ($m.Success) { $styleKey = $m.Groups[1].Value; if ($Res.ContainsKey($styleKey)) { $style = $Res[$styleKey] } }
    }
    $propKids = @(); $contentKids = @()
    foreach ($c in $el.ChildNodes) {
        if ($c.NodeType -ne 'Element') { continue }
        if ($c.LocalName.StartsWith($ln + '.')) {
            if ($c.LocalName -eq ($ln + '.Style')) {
                $inner = @($c.ChildNodes | Where-Object { $_.NodeType -eq 'Element' -and $_.LocalName -eq 'Style' })
                if ($inner.Count -gt 0) { $style = $inner[0] }
            } else { $propKids += $c }
        } elseif ($c.LocalName.Contains('.')) { continue }
        else { $contentKids += $c }
    }
    $props = [ordered]@{}
    $fromStyle = @{}
    if ($style) {
        $ss = Get-StyleSetters $style
        foreach ($k in $ss.Keys) { $props[$k] = $ss[$k]; $fromStyle[$k] = $true }
    }
    foreach ($a in $el.Attributes) {
        if ($a.Prefix -eq 'xmlns' -or $a.Name -eq 'xmlns' -or $a.NamespaceURI -eq $NS_X) { continue }
        $p = Norm-Prop $a.Name
        if (-not $p -or $PropKeep -notcontains $p) { continue }
        $raw = $a.Value
        if ($p -eq 'Preset' -or $p -eq 'Text') { $props[$p] = $raw; $fromStyle.Remove($p); continue }
        $v = Resolve-Value $raw
        if ($p -eq 'Visibility' -and $null -eq $v -and $raw -match 'Cooldown' -and $ln -eq 'FZMaterial') { $v = 'Collapsed' }
        if ($null -ne $v) { $props[$p] = $v; $fromStyle.Remove($p) }
        elseif ($props.Contains($p) -and $p -ne 'Visibility') { $props.Remove($p); $fromStyle.Remove($p) }
    }

    # resting-state rules
    $ignoreStyleHide = $shown -or ($styleKey -match $DecorStyle)
    if ($name -and $ForceHide -contains $name) {
        if (($ShowTransient -and $TransientShow -contains $name) -or ($ShowCommands -and $name -eq 'VCCC_Options')) {
            $shown = $true; $ignoreStyleHide = $true; $props['Visibility'] = 'Visible'; $props['Opacity'] = '1'
        }
        else { $props['Opacity'] = '0' }
    }
    if ($ignoreStyleHide) {
        if ($fromStyle.ContainsKey('Opacity') -and $props['Opacity'] -eq '0') { $props['Opacity'] = '1' }
        if ($fromStyle.ContainsKey('Visibility') -and $props['Visibility'] -ne 'Visible') { $props.Remove('Visibility') }
    }

    # type mapping
    $type = $ln; $extra = @(); $inner = ''
    switch -regex ($ln) {
        '^(FZMaterial)$' {
            $type = 'Border'
            $col = if ($props.Contains('Color')) { $props['Color'] } else { $null }
            $presetEl = $null
            if ($props.Contains('Preset')) {
                $m = [regex]::Match($props['Preset'], '\{StaticResource\s+([^\s}]+)\s*\}')
                if ($m.Success -and $Res.ContainsKey($m.Groups[1].Value)) { $presetEl = $Res[$m.Groups[1].Value] }
            }
            $stroke = $presetEl -and $presetEl.LocalName -eq 'FZMaterialPresetRoundtangleStroke'
            if ($stroke) {
                $th = Resolve-Value $presetEl.GetAttribute('Thickness'); if (-not $th) { $th = '1' }
                if (-not $col) { $col = '#FFFFFFFF' }
                $extra += 'BorderBrush="' + (Esc $col) + '"'; $extra += 'BorderThickness="' + (Esc $th) + '"'
            } elseif ($presetEl -and $presetEl.GetAttribute('GradientColorA')) {
                $ang = $presetEl.GetAttribute('GradientAngle'); $ep = if ($ang -eq '90') { '0,1' } else { '1,0' }
                $ga = Resolve-Value $presetEl.GetAttribute('GradientColorA'); if (-not $ga) { $ga = '#00000000' }
                $gb = Resolve-Value $presetEl.GetAttribute('GradientColorB'); if (-not $gb) { $gb = $ga }
                $inner = '<Border.Background><LinearGradientBrush StartPoint="0,0" EndPoint="' + $ep + '"><GradientStop Offset="0" Color="' +
                    (Esc $ga) + '"/><GradientStop Offset="1" Color="' + (Esc $gb) + '"/></LinearGradientBrush></Border.Background>'
            } elseif ($col) {
                $extra += 'Background="' + (Esc $col) + '"'
            } elseif ($props.Contains('ImageSource')) {
                $extra += 'Background="#99FFFFFF"'
            }
            if ($presetEl) {
                $cr = Resolve-Value $presetEl.GetAttribute('CornerRadius')
                if ($cr -and $cr -ne '0,0,0,0') { $extra += 'CornerRadius="' + (Esc $cr) + '"' }
            }
        }
        '^(FZTextBlock|FastTextBlock)$' {
            $type = 'TextBlock'
            $raw = if ($props.Contains('Text')) { $props['Text'] } else { '' }
            $txt = if ($raw -and -not $raw.Trim().StartsWith('{')) { $raw } elseif ($raw.Trim().StartsWith('{}')) { $raw.Trim().Substring(2) } else { Get-SampleText $styleKey $raw }
            $cap = 12.0
            if ($props.Contains('CapHeight')) { [void][double]::TryParse([string]$props['CapHeight'], [System.Globalization.NumberStyles]::Float, $Inv, [ref]$cap) }
            $fs = $cap / $CapRatio
            $fam = if ($props.Contains('FontFamily')) { [string]$props['FontFamily'] } else { 'Horizon_A' }
            $wt = if ($fam -match 'Horizon_B') { 'Normal' } else { 'SemiBold' }
            $col = if ($props.Contains('Color')) { $props['Color'] } else { '#FFFFFFFF' }
            $extra += 'Text="' + (Esc $txt) + '"'
            $extra += 'Foreground="' + (Esc $col) + '"'
            $extra += 'FontFamily="Bahnschrift"'; $extra += "FontWeight=`"$wt`""; $extra += 'FontStretch="Condensed"'
            $extra += 'FontSize="' + (F $fs) + '"'
            $extra += 'LineStackingStrategy="BlockLineHeight"'; $extra += 'LineHeight="' + (F ($cap * 1.3)) + '"'
            $contentKids = @()
        }
        '^MapCustomRenderElement$' {
            $type = 'Grid'
            if ($name -eq 'PART_MapCustomRenderElement') { $inner = Get-RoadsXaml; $props['ClipToBounds'] = 'True' }
            $contentKids = @()
        }
        '^ControllerButtonControl$' {
            $type = 'Grid'
            if (-not $props.Contains('Width')) { $props['Width'] = '48' }
            if (-not $props.Contains('Height')) { $props['Height'] = '48' }
            $inner = '<Ellipse Fill="#FF2B2F34" Stroke="#FFD8DCE1" StrokeThickness="3"/>'
            if ($name -eq 'ControllerButtonControl_QuickChat') {
                $props['Width'] = '25'; $props['Height'] = '25'
                $inner = '<Border Background="#FFF3F3F3" CornerRadius="1"><TextBlock HorizontalAlignment="Center" VerticalAlignment="Center" Foreground="#FF111111" FontSize="17" FontWeight="Bold" Text="V"/></Border>'
            }
            $contentKids = @()
        }
        '^CommonListBox$' {
            if (-not $shown) { return '' }
            $type = 'Grid'
            $inner = if ($name -eq 'QuickChatOptions') { Get-SampleList 'options' } else { Get-SampleList 'history' }
            if ($props.Contains('Height')) { $props.Remove('Height') }
            $contentKids = @(); $propKids = @()
        }
        default {
            if ($Containers -notcontains $ln) { $type = 'Grid' }   # unknown game control: keep its box and children
        }
    }

    $allowed = $TypeProps[$type]
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.Append('<' + $type)
    if ($name -and $script:Names.Add($name)) { [void]$sb.Append(' x:Name="' + (Esc $name) + '"') }
    foreach ($k in $props.Keys) {
        if ($allowed -notcontains $k) { continue }
        $v = [string]$props[$k]
        if ($v.StartsWith('{')) { continue }
        [void]$sb.Append(' ' + $k + '="' + (Esc $v) + '"')
    }
    foreach ($e in $extra) { [void]$sb.Append(' ' + $e) }
    [void]$sb.Append('>')
    [void]$sb.Append($inner)
    foreach ($pk in $propKids) {
        $suffix = $pk.LocalName.Substring($ln.Length + 1)
        if ($KeepPropElems -notcontains $suffix) { continue }
        if ($type -eq 'Border' -and $suffix -in 'RowDefinitions', 'ColumnDefinitions') { continue }
        [void]$sb.Append('<' + $type + '.' + $suffix + '>')
        foreach ($g in $pk.ChildNodes) { if ($g.NodeType -eq 'Element') { [void]$sb.Append((Convert-Plain $g)) } }
        [void]$sb.Append('</' + $type + '.' + $suffix + '>')
    }
    $kidsXaml = New-Object System.Collections.Generic.List[string]
    foreach ($ck in $contentKids) { $x = Convert-Element $ck $shown; if ($x) { $kidsXaml.Add($x) } }
    if ($type -eq 'Border' -and $kidsXaml.Count -gt 1) { [void]$sb.Append('<Grid>' + ($kidsXaml -join '') + '</Grid>') }
    elseif ($type -eq 'Viewbox' -and $kidsXaml.Count -gt 1) { [void]$sb.Append('<Grid>' + ($kidsXaml -join '') + '</Grid>') }
    elseif ($type -in 'Path', 'Rectangle', 'Ellipse', 'TextBlock') { }
    else { [void]$sb.Append(($kidsXaml -join '')) }
    [void]$sb.Append('</' + $type + '>')
    return $sb.ToString()
}

$layoutRoot = $null
foreach ($c in $uc.ChildNodes) {
    if ($c.NodeType -eq 'Element' -and -not $c.LocalName.Contains('.')) { $layoutRoot = $c; break }
}
if (-not $layoutRoot) { throw 'HUDAnnaControl: no content element' }
$ucMargin = $uc.GetAttribute('Margin'); if (-not $ucMargin) { $ucMargin = '0' }
$ucH = $uc.GetAttribute('HorizontalAlignment'); if (-not $ucH) { $ucH = 'Left' }
$ucV = $uc.GetAttribute('VerticalAlignment'); if (-not $ucV) { $ucV = 'Bottom' }
$body = Convert-Element $layoutRoot $false
$annaXaml = '<Grid xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"' +
    " x:Name=`"VCCC_Anna`" HorizontalAlignment=`"$ucH`" VerticalAlignment=`"$ucV`" Margin=`"$ucMargin`" RenderTransformOrigin=`"0,1`">" +
    '<Grid.RenderTransform><ScaleTransform ScaleX="' + (F $annaScale) + '" ScaleY="' + (F $annaScale) + '"/></Grid.RenderTransform>' +
    $body + '</Grid>'
# the UI scale holder: the map's own margin sits inside it, so it turns about the screen corner like the radar and convoy
$annaXaml = '<Grid xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" RenderTransformOrigin="0,1"><Grid.RenderTransform><ScaleTransform ScaleX="' +
    (F $uiF) + '" ScaleY="' + (F $uiF) + '"/></Grid.RenderTransform>' + ($annaXaml -replace '^<Grid xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" ', '<Grid ') + '</Grid>'
if ($DumpXaml) { [System.IO.File]::WriteAllText($DumpXaml, $annaXaml) }
$anna = [System.Windows.Markup.XamlReader]::Parse($annaXaml)

# ---------------------------------------------------------------- host scene
$wh = $Screen.ToLower().Split('x')
$W = [int]$wh[0]; $H = [int]$wh[1]
$S = $Scale * [Math]::Min($W / 1920.0, $H / 1080.0)
$Wu = $W / $S; $Hu = $H / $S

$ringD = 186 * $radarScale * $uiF
$ringL = ($dockL - (342 * $radarScale + 7.2)) * $uiF   # +7.2: measured in game 11-25 (set_minimap_layout RADAR_CODE)
$ringB = ($dockB + 10 * $radarScale) * $uiF
$extras = '<Grid x:Name="Radar" HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="' + (F $ringD) + '" Height="' + (F $ringD) +
    '" Margin="' + (F $ringL) + ',0,0,' + (F $ringB) + '"><Ellipse Fill="#8C000000" Stroke="#FF000000" StrokeThickness="' + (F (1.5 * $radarScale)) + '"/>' +
    '<TextBlock HorizontalAlignment="Center" VerticalAlignment="Center" Foreground="#66FFFFFF" FontFamily="Bahnschrift" FontSize="14" Text="radar (approx)"/></Grid>'
if ($spdM.Success) {
    $sR = [double]::Parse($spdM.Groups[1].Value, $Inv); $sB = [double]::Parse($spdM.Groups[2].Value, $Inv); $sS = [double]::Parse($spdM.Groups[3].Value, $Inv)
    $sD = 288 * $sS * $uiF
    $extras += '<Grid x:Name="Speedo" HorizontalAlignment="Right" VerticalAlignment="Bottom" Width="' + (F $sD) + '" Height="' + (F $sD) +
        '" Margin="0,0,' + (F (($sR + 5 * $sS) * $uiF)) + ',' + (F (($sB - 5.5 * $sS) * $uiF)) + '"><Ellipse Stroke="#59FFFFFF" StrokeThickness="2" StrokeDashArray="4 4"/>' +
        '<TextBlock HorizontalAlignment="Center" VerticalAlignment="Center" Foreground="#66FFFFFF" FontFamily="Bahnschrift" FontSize="14" Text="speedo box (approx)"/></Grid>'
}
if ($convM.Success) {
    $cL = [double]::Parse($convM.Groups[1].Value, $Inv); $cB = [double]::Parse($convM.Groups[2].Value, $Inv)
    $extras += '<Grid x:Name="Convoy" HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="' + (F (296.9 * $uiF)) + '" Height="' + (F (38 * $uiF)) + '" Margin="' + (F ($cL * $uiF)) + ',0,0,' + (F ($cB * $uiF)) +
        '"><Rectangle Stroke="#59FFFFFF" StrokeThickness="1.5" StrokeDashArray="4 4"/><TextBlock Margin="6,0,0,0" VerticalAlignment="Center" Foreground="#80FFFFFF" FontFamily="Bahnschrift" FontSize="14" Text="convoy list header (approx)"/></Grid>'
}

$gridXaml = ''
if ($Grid) {
    $line = 12.0; $px = 1.0 / $S
    $thin = New-Object System.Text.StringBuilder; $bold = New-Object System.Text.StringBuilder; $labels = New-Object System.Text.StringBuilder
    $n = 1
    while ($n * $line -lt $Hu) {
        $y = $Hu - $n * $line
        $target = if ($n % 4 -eq 0) { $bold } else { $thin }
        [void]$target.Append('M0,' + (F $y) + ' H' + (F $Wu) + ' ')
        if ($n % 4 -eq 0) { [void]$labels.Append('<TextBlock Canvas.Left="3" Canvas.Top="' + (F ($y - 12)) + '" FontSize="9" Foreground="#E600E5FF" Background="#80000000" Text="R' + $n + '"/>') }
        $n++
    }
    $n = 1
    while ($n * $line -lt $Wu) {
        $x = $n * $line
        $target = if ($n % 4 -eq 0) { $bold } else { $thin }
        [void]$target.Append('M' + (F $x) + ',0 V' + (F $Hu) + ' ')
        if ($n % 4 -eq 0) { [void]$labels.Append('<TextBlock Canvas.Left="' + (F ($x + 1)) + '" Canvas.Top="' + (F ($Hu - 12)) + '" FontSize="9" Foreground="#E600E5FF" Background="#80000000" Text="C' + $n + '"/>') }
        $n++
    }
    $gridXaml = '<Canvas IsHitTestVisible="False">' +
        '<Path Stroke="#1A00E5FF" StrokeThickness="' + (F $px) + '" Data="' + $thin.ToString() + '"/>' +
        '<Path Stroke="#6600E5FF" StrokeThickness="' + (F $px) + '" Data="' + $bold.ToString() + '"/>' + $labels.ToString() + '</Canvas>'
}

$hostXaml = '<Grid xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"' +
    " Width=`"$W`" Height=`"$H`" Background=`"#FF16191D`">" +
    '<Grid x:Name="Hud" Width="' + (F $Wu) + '" Height="' + (F $Hu) + '" HorizontalAlignment="Left" VerticalAlignment="Top">' +
    '<Grid.LayoutTransform><ScaleTransform ScaleX="' + (F $S) + '" ScaleY="' + (F $S) + '"/></Grid.LayoutTransform>' +
    '<Rectangle><Rectangle.Fill><LinearGradientBrush StartPoint="0,0" EndPoint="0.3,1"><GradientStop Offset="0" Color="#FF2E343B"/>' +
    '<GradientStop Offset="0.55" Color="#FF59626C"/><GradientStop Offset="1" Color="#FF6E7781"/></LinearGradientBrush></Rectangle.Fill></Rectangle>' +
    '<Path Fill="#FF4B535C" Data="M0,' + (F ($Hu * 0.62)) + ' L' + (F ($Wu * 0.35)) + ',' + (F ($Hu * 0.5)) + ' L' + (F ($Wu * 0.7)) + ',' + (F ($Hu * 0.58)) +
    ' L' + (F $Wu) + ',' + (F ($Hu * 0.52)) + ' V' + (F $Hu) + ' H0 Z"/>' +
    '<Path Stroke="#33FFFFFF" StrokeThickness="3" Data="M' + (F ($Wu * 0.5)) + ',' + (F ($Hu * 0.55)) + ' L' + (F ($Wu * 0.2)) + ',' + (F $Hu) +
    ' M' + (F ($Wu * 0.5)) + ',' + (F ($Hu * 0.55)) + ' L' + (F ($Wu * 0.8)) + ',' + (F $Hu) + '"/>' +
    '<Grid x:Name="SafeFrame" Margin="' + (F $LeftOffset) + ',0,0,0">' +
    '<Grid x:Name="AnnaHost"/>' + $extras + '</Grid>' + $gridXaml + '</Grid></Grid>'
$root = [System.Windows.Markup.XamlReader]::Parse($hostXaml)
$annaHost = $root.FindName('AnnaHost')
[void]$annaHost.Children.Add($anna)

$size = New-Object System.Windows.Size($W, $H)
$root.Measure($size)
$root.Arrange((New-Object System.Windows.Rect(0, 0, $W, $H)))
$root.UpdateLayout()

$rtb = New-Object System.Windows.Media.Imaging.RenderTargetBitmap($W, $H, 96, 96, [System.Windows.Media.PixelFormats]::Pbgra32)
$rtb.Render($root)
$enc = New-Object System.Windows.Media.Imaging.PngBitmapEncoder
$enc.Frames.Add([System.Windows.Media.Imaging.BitmapFrame]::Create($rtb))
$outPath = if ([System.IO.Path]::IsPathRooted($Out)) { $Out } else { Join-Path (Get-Location).Path $Out }
$outDir = Split-Path -Parent $outPath
if ($outDir -and -not (Test-Path -LiteralPath $outDir)) { New-Item -ItemType Directory -Force -Path $outDir | Out-Null }
$fs = [System.IO.File]::Create($outPath)
try { $enc.Save($fs) } finally { $fs.Close() }

# ---------------------------------------------------------------- measured boxes (HUD units from the screen's bottom-left)
$hud = $root.FindName('Hud')
function Get-Box($fe) {
    if ($null -eq $fe -or $fe.ActualWidth -le 0) { return $null }
    for ($v = $fe; $null -ne $v; $v = [System.Windows.Media.VisualTreeHelper]::GetParent($v)) {
        if ($v -is [System.Windows.UIElement] -and ($v.Visibility -ne 'Visible' -or $v.Opacity -le 0)) { return $null }
    }
    $r = New-Object System.Windows.Rect(0, 0, $fe.ActualWidth, $fe.ActualHeight)
    $b = $fe.TransformToAncestor($hud).TransformBounds($r)
    return $b
}
function Get-ChipBox($fe) {
    # a chip's visible box = its first child (the glass, margin -7,-5)
    if ($null -eq $fe) { return $null }
    $c = [System.Windows.Media.VisualTreeHelper]::GetChild($fe, 0)
    return Get-Box $c
}
if (-not $Quiet) {
    Write-Host ("{0}  {1}x{2} HUD {3}  layout {4}  S={5} px/unit  HUD {6} x {7} units  left offset {8}" -f $outPath, $W, $H, $Scale, $Layout, (F $S), (F $Wu), (F $Hu), $LeftOffset)
    Write-Host ('{0,-22} {1,8} {2,8} {3,8} {4,8}   (units; x from the screen edge minus the left offset, y from the bottom)' -f 'piece', 'x', 'bottom', 'w', 'h')
    $checks = @(
        @('map frame (Minimap)', { Get-Box ($anna.FindName('Minimap')) }),
        @('ViBELiNK tag', { Get-Box ($anna.FindName('VCCC_Label')) }),
        @('GPS box', { Get-ChipBox ($anna.FindName('VCCC_Status')) }),
        @('COMMS box', { Get-ChipBox ($anna.FindName('VCCC_Comms')) }),
        @('LINK button', { Get-Box ($anna.FindName('ChatButton')) }),
        @('distance chip', { Get-ChipBox ($anna.FindName('VCCC_DistanceChip')) }),
        @('options list', { Get-Box ($anna.FindName('VCCC_Options')) }),
        @('chat cards', { Get-Box ($anna.FindName('HistoryItems')) }),
        @('radar ring', { Get-Box ($root.FindName('Radar')) }),
        @('speedo box', { Get-Box ($root.FindName('Speedo')) }),
        @('convoy header', { Get-Box ($root.FindName('Convoy')) })
    )
    foreach ($c in $checks) {
        $b = & $c[1]
        if ($null -eq $b -or $b.IsEmpty) { Write-Host ('{0,-22} {1,8}' -f $c[0], 'hidden'); continue }
        if ($c[0] -eq 'speedo box') {
            Write-Host ('{0,-22} {1,8} {2,8} {3,8} {4,8}   (x = from the right edge)' -f $c[0], (F ($Wu - $b.Right)), (F ($Hu - $b.Bottom)), (F $b.Width), (F $b.Height))
            continue
        }
        Write-Host ('{0,-22} {1,8} {2,8} {3,8} {4,8}' -f $c[0], (F ($b.Left - $LeftOffset)), (F ($Hu - $b.Bottom)), (F $b.Width), (F $b.Height))
    }
    Write-Host ("converted {0} elements ({1} dropped)" -f $script:Stats.elements, $script:Stats.dropped)
}
foreach ($w in $warnings) { Write-Warning $w }
