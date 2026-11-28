<#
  The easy-to-read menu the Arcade and Logo looks share: section tabs, one row per mod with a real checkbox,
  a dropdown for its version and its state on the right, a Settings tab of dropdowns, action buttons, the
  confirm card, the done card and the log. Dot-source it after VML.Core.ps1.

  The window's XAML names the parts (Tabs, List, ListScroll, Info, Status, Log, BusyShade, BusyText, BusyHint,
  PreviewBox, PreviewImg, BtnApply, BtnFix, BtnRemoveAll, BtnProfile, BtnRefresh, BtnText, BtnNormal, BtnMusic,
  BtnPreviews, BtnLog, BtnQuit, Keys, Shade, ConfirmCard, ConfirmHead, ConfirmBody, ConfirmYes, ConfirmNo, Toast,
  ToastEdge, ToastText, ToastSub, ToastHint, ToastArt) and its resources carry the look: brushes P.Ink, P.Dim,
  P.Accent, P.Change, P.RowSel, P.Danger and the styles P.Tab, P.TabOn, P.Check, P.Combo.
  A window can add On-LookData (fresh list in hand: titles, version) and On-LookBusy (busy on/off).
  Keys: Up/Down pick a row, Space/Enter switch it, Left/Right pick the version or value, Q/E change section,
  A F X P R T N M V L Esc like the retro look. Pure ASCII on purpose.
#>

$Pnl = @{ Tab = $null; Rows = @(); Cur = -1; Quiet = $false }
$PanelNames = 'Tabs', 'List', 'ListScroll', 'Info', 'Status', 'Log', 'LogPanel', 'LogClose', 'ToolsPanel', 'BusyShade', 'BusyText', 'BusyVer', 'BusyStep', 'BusyHint', 'PreviewBox', 'PreviewImg',
    'BtnApply', 'BtnFix', 'BtnRemoveAll', 'BtnProfile', 'BtnSaveProfile', 'BtnRefresh', 'BtnText', 'BtnNormal', 'BtnMusic', 'BtnPreviews', 'BtnLog', 'BtnCredits', 'BtnQuit', 'Keys',
    'BusyMusic', 'CapApply', 'CapFix', 'CapProfile', 'CapRemoveAll', 'Shade', 'ConfirmCard', 'ConfirmHead', 'ConfirmBody', 'ConfirmYes', 'ConfirmNo', 'Toast', 'ToastEdge', 'ToastText', 'ToastSub', 'ToastHint', 'ToastArt'
foreach ($n in $PanelNames) { if (-not $ui[$n]) { $ui[$n] = $win.FindName($n) } }
function Res([string]$Key) { $win.FindResource($Key) }
# 'SETTINGS' -> 'Settings': calmer to read in a column
function Get-Sentence([string]$t) { if ($t -cmatch '^[A-Z\s&]+$') { $t.Substring(0, 1) + $t.Substring(1).ToLower() } else { $t } }

# ---- the log, busy and the cards ----
function Add-Log([string]$Line) {
    [void]$S.LogLines.Add($Line)
    $ui.Log.AppendText($Line + [Environment]::NewLine)
    $ui.Log.ScrollToEnd()
    if ($Line.Trim() -and -not $S.Busy) { $ui.Status.Text = $Line.Trim(); $ui.Status.Foreground = Res 'P.Accent' }
}
function Clear-Log { $ui.Log.Clear() }
function Show-Log([bool]$On) {
    $visibility = if ($On) { 'Visible' } else { 'Collapsed' }
    $ui.Log.Visibility = $visibility
    if ($ui.LogPanel) {
        $ui.LogPanel.Visibility = $visibility
        if ($On -and $ui.LogPanel.VerticalAlignment -eq 'Bottom' -and [double]::IsNaN($ui.LogPanel.Height)) { $ui.LogPanel.Height = [Math]::Max(160, $ui.LogPanel.Parent.ActualHeight * 0.6) }   # first open: 60% of the room
    }
    Update-Buttons
}
if ($ui.LogClose) { $ui.LogClose.Add_Click({ Show-Log $false }) }
if ($ui.LogPanel -is [Windows.Controls.DockPanel]) {
    # the list stays in view above it; drag the bar on top to give the log more or less room
    $ui.LogPanel.VerticalAlignment = 'Bottom'
    $logGrip = New-LogGrip $ui.LogPanel 110 { $ui.LogPanel.Parent.ActualHeight - 4 } -Up
    [Windows.Controls.DockPanel]::SetDock($logGrip, 'Top')
    $ui.LogPanel.Children.Insert(0, $logGrip)
}
function On-Progress([double]$Frac) { if ($S.Busy) { Set-FillText $ui.BusyText $S.BusyBase $Frac } }   # the loading bar
function Set-Busy([bool]$On, [string]$What) {
    $S.Busy = $On
    $S.BusyBase = $What
    $ui.BusyShade.Visibility = if ($On) { 'Visible' } else { 'Collapsed' }
    Set-BusyVersion $On
    $ui.BusyText.Text = $What
    $S.BusyGlyphText = $null; $S.BusyGlyphs = $null
    $ui.BusyText.Opacity = 1
    $ui.BusyHint.Text = if ($What -eq (T 'gui_applying')) { T 'gui_apply_backups' } elseif ($What -and $What -eq (T 'gui_working')) { T 'gui_patience' } else { '' }
    Update-NoMusic
    if (Get-Command On-LookBusy -ErrorAction SilentlyContinue) { On-LookBusy $On }
    Update-Buttons
}
function Show-Confirm([string]$Title, [string]$Body, [string]$Accent, [scriptblock]$OnYes) {
    $S.Confirm = $OnYes
    Hide-RowPreview
    $ui.ConfirmHead.Text = $Title
    $ui.ConfirmBody.Text = $Body
    $ui.ConfirmNo.Content = (T 'gui_cancel') + '  [ESC]'
    $ui.ConfirmYes.Content = (T 'gui_ok') + '  [ENTER]'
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
$ui.ConfirmYes.Add_Click({ Close-Confirm $true })
function Update-NoMusic {
    $ui.BusyMusic.Content = Get-NoMusicLabel
    $ui.BusyMusic.Visibility = if ($S.Busy -and -not $S.Muted) { 'Visible' } else { 'Collapsed' }
}
$ui.BusyMusic.Focusable = $false
$ui.BusyMusic.Add_Click({ Disable-Music; Update-NoMusic })
$ui.ConfirmNo.Add_Click({ Close-Confirm $false })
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
    # the edge flashes through the palette (16-bit palette cycling)
    $cols = if ($Ok) { '#FF2BD6', '#FFB347', '#00D1C1', '#FFFFFF' } else { '#FF2A2A', '#7A0000' }
    $anim = New-Object Windows.Media.Animation.ColorAnimationUsingKeyFrames
    for ($i = 0; $i -lt $cols.Count; $i++) {
        [void]$anim.KeyFrames.Add((New-Object Windows.Media.Animation.DiscreteColorKeyFrame ([Windows.Media.ColorConverter]::ConvertFromString($cols[$i])), ([Windows.Media.Animation.KeyTime]::FromTimeSpan([TimeSpan]::FromSeconds(0.1 * $i)))))
    }
    $anim.Duration = [TimeSpan]::FromSeconds(0.1 * $cols.Count)
    $anim.RepeatBehavior = [Windows.Media.Animation.RepeatBehavior]::Forever
    if ($Freeze) { $ui.ToastEdge.Color = [Windows.Media.ColorConverter]::ConvertFromString($cols[0]); return }
    $ui.ToastEdge.BeginAnimation([Windows.Media.SolidColorBrush]::ColorProperty, $anim)
    $S.DoneClose = $stay
    if (-not $stay) {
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

# ---- tabs: one per section that has mods, then Settings ----
function Get-TabList {
    $cats = @()
    foreach ($m in (Get-ModRows)) { if ($cats -notcontains $m.Category) { $cats += $m.Category } }
    foreach ($cat in $cats) { @{ Key = "cat:$cat"; Title = (Get-CategoryTitle $cat); Cat = $cat } }
    @{ Key = 'settings'; Title = (Get-Sentence (T 'retro_settings')) }
    if ($ui.ToolsPanel) { @{ Key = 'tools'; Title = (T 'gui_tools') } }
}
function Build-Tabs {
    $ui.Tabs.Children.Clear()
    $S.TabList = @(Get-TabList)
    if (-not $Pnl.Tab -or -not @($S.TabList | Where-Object { $_.Key -eq $Pnl.Tab }).Count) { $Pnl.Tab = $S.TabList[0].Key }
    foreach ($t in $S.TabList) {
        $b = New-Object Windows.Controls.Button
        $b.Tag = $t.Key; $b.Focusable = [bool]$ui.ToolsPanel
        $b.Add_Click({ param($sender) if (-not (Test-Locked)) { Show-Tab $sender.Tag } })
        [void]$ui.Tabs.Children.Add($b)
    }
    Update-Tabs
}
function Update-Tabs {
    $i = 0
    foreach ($b in $ui.Tabs.Children) {
        $t = $S.TabList[$i]; $i++
        $on = ($t.Key -eq $Pnl.Tab)
        $b.Style = Res $(if ($on) { 'P.TabOn' } else { 'P.Tab' })
        $count = ''
        if ($t.Cat -ne $null -and $t.Key -ne 'settings') {
            $n = @(Get-ModRows | Where-Object { $_.Category -eq $t.Cat -and $S.Sel[$_.Key] }).Count
            if ($n -or -not $ui.ToolsPanel) { $count = '  ' + $n }
        }
        $b.Content = $t.Title + $count
    }
}
function Show-Tab([string]$Key) {
    $Pnl.Tab = $Key
    if ($ui.LogPanel -and $ui.Log.Visibility -eq 'Visible') { Show-Log $false }
    Update-Tabs
    Build-Rows
    $ui.ListScroll.ScrollToTop()
}
function Move-Tab([int]$Dir) {
    $keys = @($S.TabList | ForEach-Object { $_.Key })
    $i = [Array]::IndexOf($keys, $Pnl.Tab)
    Show-Tab $keys[(($i + $Dir) % $keys.Count + $keys.Count) % $keys.Count]
}

# ---- rows ----
function New-ColGrid([int[]]$Widths) {
    $g = New-Object Windows.Controls.Grid
    foreach ($w in $Widths) {
        $cd = New-Object Windows.Controls.ColumnDefinition
        $cd.Width = if ($w -lt 0) { New-Object Windows.GridLength 1, ([Windows.GridUnitType]::Star) } elseif ($w -eq 0) { [Windows.GridLength]::Auto } else { New-Object Windows.GridLength $w }
        [void]$g.ColumnDefinitions.Add($cd)
    }
    $g
}
function New-Text([string]$Text, $Brush) {
    $tb = New-Object Windows.Controls.TextBlock
    $tb.Text = $Text; $tb.Foreground = $Brush; $tb.VerticalAlignment = 'Center'; $tb.TextTrimming = 'CharacterEllipsis'
    $tb
}
function Add-Cell($Grid, $El, [int]$Col) { [Windows.Controls.Grid]::SetColumn($El, $Col); [void]$Grid.Children.Add($El) }
function New-PanelRow($r) {
    $b = New-Object Windows.Controls.Border
    $b.Padding = '10,4,10,4'; $b.Margin = '0,0,0,2'; $b.Background = Brush '#00000000'; $b.Tag = $r
    $r.Border = $b; $r.Index = $Pnl.Rows.Count
    $b.Add_MouseEnter({ param($sender) if (-not (Test-Locked)) { Select-PanelRow $sender.Tag.Index } })
    $b.Add_MouseLeave({ Hide-RowPreview })
    if ($r.Kind -eq 'mod') {
        $g = New-ColGrid @(-1, 0, 0, 0)   # the name takes whatever the rest leaves
        $cb = New-Object Windows.Controls.CheckBox
        $cb.Style = Res 'P.Check'; $cb.Content = Get-Nice $r.Base.title; $cb.VerticalAlignment = 'Center'; $cb.Focusable = $false; $cb.Tag = $r
        $cb.Add_Checked({ param($sender) if (-not $Pnl.Quiet) { Set-RowOn $sender.Tag $true; Update-PanelRow $sender.Tag; Update-Tabs; Update-Buttons } })
        $cb.Add_Unchecked({ param($sender) if (-not $Pnl.Quiet) { Set-RowOn $sender.Tag $false; Update-PanelRow $sender.Tag; Update-Tabs; Update-Buttons } })
        Add-Cell $g $cb 0
        $r.Check = $cb
        $pill = New-Text '' (Res 'P.Accent'); $pill.FontSize = 11; $pill.Margin = '8,0,8,0'
        if ($r.Members.Count -eq 1 -and $r.Base.experimental) { $pill.Text = (T 'gui_experimental').ToUpper() }
        if ($r.Members.Count -eq 1 -and $r.Base.retired) { $pill.Text = (T 'tag_retired').ToUpper() }
        Add-Cell $g $pill 1
        if ($r.Options.Count -gt 1) {
            $co = New-Object Windows.Controls.ComboBox
            $co.Style = Res 'P.Combo'; $co.Margin = '0,0,10,0'; $co.Focusable = $false; $co.Tag = $r; $co.Width = 210
            foreach ($o in $r.Options) { [void]$co.Items.Add($o.Label) }
            $co.Add_SelectionChanged({ param($sender) if (-not $Pnl.Quiet -and $sender.SelectedIndex -ge 0) { $rr = $sender.Tag; Set-RowPick $rr $rr.Options[$sender.SelectedIndex].Tag; Update-PanelRow $rr; Select-PanelRow $rr.Index; Update-Buttons } })
            Add-Cell $g $co 2
            $r.Combo = $co
        }
        $st = New-Text '' (Res 'P.Dim'); $st.HorizontalAlignment = 'Right'; $st.Margin = '10,0,0,0'
        Add-Cell $g $st 3
        $r.State = $st
    } else {
        $g = New-ColGrid @(-1, 250, 160)
        Add-Cell $g (New-Text $r.Setting.Label (Res 'P.Ink')) 0
        $co = New-Object Windows.Controls.ComboBox
        $co.Style = Res 'P.Combo'; $co.Margin = '0,0,10,0'; $co.Focusable = $false; $co.Tag = $r
        $r.Values = @($r.Setting.Values | ForEach-Object { [string]$_ })
        foreach ($v in $r.Values) { [void]$co.Items.Add([string](& $r.Setting.Show $v)) }
        $co.Add_SelectionChanged({ param($sender) if (-not $Pnl.Quiet -and $sender.SelectedIndex -ge 0) { $rr = $sender.Tag; Set-SettingValue $rr.Setting $rr.Values[$sender.SelectedIndex]; Update-PanelRow $rr; Select-PanelRow $rr.Index } })
        Add-Cell $g $co 1
        $r.Combo = $co
        $st = New-Text '' (Res 'P.Change'); $st.HorizontalAlignment = 'Right'
        Add-Cell $g $st 2
        $r.State = $st
    }
    $g.MinHeight = 30   # same height with or without a dropdown
    $b.Child = $g
    $Pnl.Rows += $r
    [void]$ui.List.Children.Add($b)
}
function Build-Rows {
    $ui.List.Children.Clear()
    $Pnl.Rows = @(); $Pnl.Cur = -1
    if ($ui.ToolsPanel) {
        $toolsOpen = $Pnl.Tab -eq 'tools'
        $ui.ToolsPanel.Visibility = if ($toolsOpen) { 'Visible' } else { 'Collapsed' }
        $ui.ListScroll.Visibility = if ($toolsOpen) { 'Collapsed' } else { 'Visible' }
        if ($toolsOpen) { $ui.Info.Text = ''; Hide-RowPreview; return }
    }
    if ($Pnl.Tab -eq 'settings') { foreach ($st in (Get-Settings)) { New-PanelRow @{ Kind = 'setting'; Key = $st.Key; Setting = $st } } }
    else {
        $cat = $Pnl.Tab.Substring(4)
        foreach ($m in (Get-ModRows | Where-Object { $_.Category -eq $cat })) { New-PanelRow $m }
    }
    foreach ($r in $Pnl.Rows) { Update-PanelRow $r }
    if ($Pnl.Rows.Count) { Select-PanelRow 0 }
    else { $ui.Info.Text = '' }
}
function Update-PanelRow($r) {
    $Pnl.Quiet = $true
    try {
        if ($r.Kind -eq 'setting') {
            $v = [string](Get-SettingValue $r.Setting)
            $r.Combo.SelectedIndex = [Array]::IndexOf($r.Values, $v)
            $r.State.Text = if ($S.SetPending[$r.Key]) { '* ' + (T 'gui_on_apply') } else { '' }
            return
        }
        $on = [bool]$S.Sel[$r.Key]
        $r.Check.IsChecked = $on
        if ($r.Combo) {
            $tags = @($r.Options | ForEach-Object { $_.Tag })
            $r.Combo.SelectedIndex = [Math]::Max(0, [Array]::IndexOf($tags, [string]$S.Pick[$r.Key]))
            $r.Combo.Opacity = if ($on) { 1 } else { 0.55 }
        }
        $change = Get-RowChange $r
        if ($change) { $r.State.Text = '* ' + $change; $r.State.Foreground = Res 'P.Change' }
        else { $inst = Get-Installed $r.Members; $r.State.Text = Get-StateText $inst; $r.State.Foreground = if ($inst -and $inst.state -eq 'installed') { Res 'P.Ink' } elseif ($inst) { Brush (Get-StateColour $inst) } else { Res 'P.Dim' } }
    } finally { $Pnl.Quiet = $false }
}
function Select-PanelRow([int]$i) {
    if ($i -lt 0 -or $i -ge $Pnl.Rows.Count) { return }
    if ($Pnl.Cur -ge 0 -and $Pnl.Cur -lt $Pnl.Rows.Count) { $Pnl.Rows[$Pnl.Cur].Border.Background = Brush '#00000000' }
    $Pnl.Cur = $i
    $r = $Pnl.Rows[$i]
    $r.Border.Background = Res 'P.RowSel'
    $r.Border.BringIntoView()
    $ui.Info.Text = if ($r.Kind -eq 'mod') { Get-Tip (Get-RowMod $r) } else { $r.Setting.Tip }
    Update-PanelPreview
}
function Update-PanelPreview { Show-RowPreview $(if ($Pnl.Cur -ge 0) { $Pnl.Rows[$Pnl.Cur] } else { $null }) }   # the pop-out (VML.Preview.ps1)
function Step-PanelRow($r, [int]$Dir) {
    # Left/Right: the next version (or setting value), same as picking it from the dropdown
    if (-not $r -or -not $r.Combo) { return }
    $n = $r.Combo.Items.Count
    if ($n -lt 2) { return }
    $r.Combo.SelectedIndex = (($r.Combo.SelectedIndex + $Dir) % $n + $n) % $n
}
function Switch-PanelRow($r) {
    if (-not $r) { return }
    if ($r.Kind -eq 'setting') { Step-PanelRow $r 1 } else { $r.Check.IsChecked = -not $r.Check.IsChecked }
}

# ---- buttons ----
$ButtonKeys = [ordered]@{ BtnApply = 'A'; BtnFix = 'F'; BtnRemoveAll = 'X'; BtnProfile = 'P'; BtnRefresh = 'R'; BtnText = 'T'; BtnNormal = 'N'; BtnMusic = 'M'; BtnPreviews = 'V'; BtnLog = 'L'; BtnCredits = 'C'; BtnQuit = 'ESC' }
foreach ($e in $ButtonKeys.GetEnumerator()) {
    $b = $ui[$e.Key]
    $b.Tag = $e.Value; $b.Focusable = [bool]$ui.ToolsPanel
    $b.Add_Click({ param($sender) if (-not $S.Confirm -and -not $S.DoneClose) { Invoke-Hotkey $sender.Tag } })
}
function Set-Btn([string]$Name, [string]$Label, [bool]$On) {
    $b = $ui[$Name]
    $b.Content = $Label
    $b.ToolTip = (T 'gui_key_hint') -f $ButtonKeys[$Name]   # the shortcut, for whoever wants it
    $b.IsEnabled = $On
}
# one line under each main action saying what it does (English if a language file doesn't have it yet)
function Set-Cap([string]$Name, [string]$Key, [string]$English) {
    if (-not $ui[$Name]) { return }
    $t = T $Key
    $ui[$Name].Text = if ($t -eq $Key) { $English } else { $t }
}
function Update-Buttons {
    if (-not $ui.BtnApply) { return }
    $a = Get-ActionState
    Set-Btn 'BtnApply' $(if ($a.Changes) { T 'gui_apply_n' $a.Changes } else { T 'gui_apply' }) $a.Apply
    Set-Btn 'BtnFix' (T 'gui_fix' $a.Broken) $a.Fix
    Set-Btn 'BtnRemoveAll' (T 'gui_remove_all') $a.RemoveAll
    Set-Btn 'BtnProfile' (T 'gui_profile') $a.Profile
    $ui.BtnSaveProfile.Content = T 'gui_profile_save'
    $ui.BtnSaveProfile.IsEnabled = $a.Free
    Set-Btn 'BtnRefresh' (T 'gui_refresh') (-not $S.Child)
    Set-Btn 'BtnText' (T 'gui_advanced') $true
    Set-Btn 'BtnNormal' 'VML' (-not $S.Child)
    Set-Btn 'BtnMusic' $(if ($S.Muted) { T 'retro_music_off' } else { T 'retro_music_on' }) $true
    Set-Btn 'BtnPreviews' ((T 'gui_previews') + $(if ($S.Previews) { ': ' + [char]0x2713 } else { '' })) $true
    Set-Btn 'BtnLog' (T 'gui_log') $true
    Set-Btn 'BtnCredits' (T 'credits_button') $true
    Set-Btn 'BtnQuit' (T 'retro_quit') (-not $S.Child)
    Set-Cap 'CapApply' 'gui_cap_apply' 'Installs and removes what you ticked.'
    Set-Cap 'CapFix' 'gui_cap_fix' 'Puts mods back after a game update.'
    Set-Cap 'CapProfile' 'gui_cap_profile' 'Ticks a saved set of mods for you.'
    Set-Cap 'CapRemoveAll' 'gui_cap_remove_all' 'Takes every mod out: the game goes back to stock.'
    if ($a.Running) { $ui.Status.Text = T 'gui_game_running'; $ui.Status.Foreground = Res 'P.Danger' }
    elseif ($ui.Status.Text -eq (T 'gui_game_running')) { $ui.Status.Text = '' }
}

$ui.BtnSaveProfile.Add_Click({ Invoke-SaveProfile })

# ---- the core's hooks ----
function On-ProfilesChanged { Update-Buttons }
function On-Data {
    if (Get-Command On-LookData -ErrorAction SilentlyContinue) { On-LookData }
    $ui.Keys.Text = T 'look_keys'
    if ($ui.LogClose) { $ui.LogClose.Content = T 'gui_close_log' }
    $keep = if ($Pnl.Cur -ge 0 -and $Pnl.Cur -lt $Pnl.Rows.Count) { $Pnl.Rows[$Pnl.Cur].Key } else { $null }
    Build-Tabs
    Build-Rows
    if ($keep) { for ($i = 0; $i -lt $Pnl.Rows.Count; $i++) { if ($Pnl.Rows[$i].Key -eq $keep) { Select-PanelRow $i } } }
    Update-Buttons
}
function On-Selection { foreach ($r in $Pnl.Rows) { Update-PanelRow $r }; Update-Tabs; Update-Buttons }
function On-PreviewChanged { Update-PanelPreview }

function Invoke-Hotkey([string]$Key) {
    $map = @{}; foreach ($e in $ButtonKeys.GetEnumerator()) { $map[$e.Value] = $e.Key }
    $b = $ui[$map[$Key]]
    if ($b -and -not $b.IsEnabled) { return }
    switch ($Key) {
        'A' { Invoke-Apply }
        'F' { Invoke-Fix }
        'X' { Invoke-RemoveAll }
        'P' { Use-NextProfile }
        'R' { Invoke-Refresh }
        'T' { Open-TextMenu }
        'N' { Open-Look 'Install-Gui.ps1' }   # VML, the main window
        'M' { Switch-Music }
        'V' { Switch-Previews }
        'L' { Show-Log ($ui.Log.Visibility -ne 'Visible') }
        'C' { Show-Credits }
        'ESC' { if ($ui.Log.Visibility -eq 'Visible') { Show-Log $false } else { Close-Window } }
    }
}
# one key press, from the keyboard or from -TestKeys; returns whether the window used it
function Invoke-Key([string]$k) {
    if ($S.Confirm) { if ($k -eq 'Return' -or $k -eq 'Space') { Close-Confirm $true } elseif ($k -eq 'Escape') { Close-Confirm $false }; return $true }
    if ($S.DoneClose) { if ($k -eq 'Escape' -or $k -eq 'Return' -or $k -eq 'Space') { Hide-DoneCard }; return $true }
    $open = @($Pnl.Rows | Where-Object { $_.Combo -and $_.Combo.IsDropDownOpen }).Count
    if ($open) { return $false }   # an open dropdown keeps its own keys
    if ($k -in 'M', 'L', 'V', 'C') { Invoke-Hotkey $k; return $true }
    if ($ui.Log.Visibility -eq 'Visible' -and $k -eq 'Escape') { Show-Log $false; return $true }
    if ($S.Child -or -not $S.Data) { return $true }
    $cur = if ($Pnl.Cur -ge 0) { $Pnl.Rows[$Pnl.Cur] } else { $null }
    switch ($k) {
        'Up' { Select-PanelRow ([Math]::Max(0, $Pnl.Cur - 1)) }
        'Down' { Select-PanelRow ([Math]::Min($Pnl.Rows.Count - 1, $Pnl.Cur + 1)) }
        'Home' { Select-PanelRow 0 }
        'End' { Select-PanelRow ($Pnl.Rows.Count - 1) }
        'Left' { Step-PanelRow $cur -1 }
        'Right' { Step-PanelRow $cur 1 }
        'Space' { Switch-PanelRow $cur }
        'Return' { Switch-PanelRow $cur }
        'Q' { Move-Tab -1 }
        'E' { Move-Tab 1 }
        'PageUp' { Move-Tab -1 }
        'PageDown' { Move-Tab 1 }
        'Escape' { Invoke-Hotkey 'ESC' }
        default { if ($k -in 'A', 'F', 'X', 'P', 'R', 'T', 'N') { Invoke-Hotkey $k } else { return $false } }
    }
    $true
}
$win.Add_PreviewKeyDown({
    param($sender, $e)
    $k = [string]$e.Key
    if ($k -eq 'System') { $k = [string]$e.SystemKey }
    if ($ui.ToolsPanel -and -not $S.Confirm -and -not $S.DoneClose -and
        $k -in 'Return', 'Space' -and [Windows.Input.Keyboard]::FocusedElement -is [Windows.Controls.Button]) { return }
    $e.Handled = [bool](Invoke-Key $k)
})
$win.Add_PreviewMouseDown({
    param($sender, $e)
    if (-not $S.DoneClose) { return }
    $e.Handled = $true
    if ($e.ChangedButton -eq 'Left') { Close-Window } else { Hide-DoneCard }   # same as the normal window: left closes, right goes back
})

# ---- the tests' hooks (-TestKeys): 'Tab:<n>', 'Check:<mod>', 'Pick:<mod>:<i>', 'Set:<setting>:<i>', 'Btn:<name>', 'Hover:<row>' ----
function Find-PanelRow([string]$Key) { @($Pnl.Rows | Where-Object { $_.Key -eq $Key })[0] }
function Send-TestToken([string]$Token) {
    $what, $a, $b = $Token -split ':', 3
    switch ($what) {
        'Tab' { $t = $S.TabList[[int]$a]; Send-Click $ui.Tabs.Children[[int]$a]; if ($Pnl.Tab -ne $t.Key) { Show-Tab $t.Key } }
        'Check' { $r = Find-PanelRow $a; (New-Object Windows.Automation.Peers.ToggleButtonAutomationPeer $r.Check).Toggle() }
        'Pick' { $r = Find-PanelRow $a; $r.Combo.SelectedIndex = [int]$b }
        'Set' { $r = Find-PanelRow $a; $r.Combo.SelectedIndex = [int]$b }
        'Btn' { (New-Object Windows.Automation.Peers.ButtonAutomationPeer $ui[$a]).Invoke() }
        'SaveProfile' { Save-CurrentProfile $a }
        'Profile' { Use-Profile $S.Data.profiles[[int]$a] }
        'Hover' { Send-Hover $Pnl.Rows[[int]$a].Border }
    }
}
function Get-TestState([string]$When) {
    if ($When -eq 'where') { return ('tab {0} row {1} ({2})' -f $Pnl.Tab, $Pnl.Cur, $(if ($Pnl.Cur -ge 0) { $Pnl.Rows[$Pnl.Cur].Key })) }
    'TOAST: ' + $(if ($ui.Toast.Visibility -eq 'Visible') { $ui.ToastText.Text } else { '-' })
    'PREVIEW: ' + $(if ($S.PopFile) { Split-Path $S.PopFile -Leaf } else { 'none' })
    'TABS: ' + (@($ui.Tabs.Children | ForEach-Object { $_.Content }) -join ' | ')
}
