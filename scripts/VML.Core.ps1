<#
  The shared engine behind the extra installer looks (Install-Retro.ps1, Install-Arcade.ps1, Install-Logo.ps1).
  Dot-source it after the window is built: it expects $Root, $Menu, $Pass, $VmlName, $win and the window's
  -SelfTestPng / -TestKeys params to exist. Everything that touches the game goes through Mod-Menu.ps1's
  non-interactive modes, exactly like the normal window (Install-Gui.ps1).

  Each window supplies its own look through these functions (the core calls them, PowerShell finds them
  when they run): Add-Log, Clear-Log, Show-Log, Set-Busy, Show-Confirm, Show-Toast, Update-Buttons,
  On-Data (fresh list in hand), On-Selection (picks changed by a profile), On-PreviewChanged.
  Pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
#>

# a child powershell run whose output lines land in a queue; a timer drains it (same class as Install-Gui)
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

$S = @{ Data = $null; Text = @{}; Sel = @{}; Pick = @{}; Theme = $null; Child = $null; OnDone = $null; Out = $null; Celebrate = $false; JobLines = $null; CloseOnSuccess = $false
        SetPending = [ordered]@{}; Confirm = $null; DoneClose = $false; Player = $null; Muted = $false; Busy = $false; ProfileIdx = 0; Previews = $false
        LogLines = (New-Object System.Collections.ArrayList); TunePath = $null }
# one music switch for all the extra looks, and the previews switch shared with the normal window
$PrefsFile = Join-Path $Root 'backups\retro.json'
try { $S.Muted = [bool](Get-Content -LiteralPath $PrefsFile -Raw | ConvertFrom-Json).muted } catch { }
$UiPrefs = Join-Path $Root 'backups\ui.json'
$PreviewDir = Join-Path $Root 'previews'
try { $S.Previews = [bool](Get-Content -LiteralPath $UiPrefs -Raw | ConvertFrom-Json).previews } catch { }

# the tests never put a window on screen: the content comes out of the window and gets laid out on its own
$S0Headless = [bool]($SelfTestPng -or $TestKeys)
function Use-Headless([double]$W, [double]$H) {
    $vb = $win.Content
    $win.Content = $null
    # what the window passed down (font, colour, text mode) goes on the content itself
    [Windows.Documents.TextElement]::SetFontFamily($vb, $win.FontFamily)
    [Windows.Documents.TextElement]::SetFontSize($vb, $win.FontSize)
    [Windows.Documents.TextElement]::SetFontWeight($vb, $win.FontWeight)
    [Windows.Documents.TextElement]::SetForeground($vb, $win.Foreground)
    [Windows.Media.TextOptions]::SetTextFormattingMode($vb, [Windows.Media.TextOptions]::GetTextFormattingMode($win))
    [Windows.Media.TextOptions]::SetTextRenderingMode($vb, [Windows.Media.TextOptions]::GetTextRenderingMode($win))
    $vb.Resources.MergedDictionaries.Add($win.Resources)
    $vb.Measure((New-Object Windows.Size $W, $H))
    $vb.Arrange((New-Object Windows.Rect 0, 0, $W, $H))
    $vb.UpdateLayout()
    $vb
}
function Close-Window {
    if ($S0Headless) { [Windows.Threading.Dispatcher]::CurrentDispatcher.InvokeShutdown() } else { $win.Close() }
}
function Save-Png($Element, [int]$W, [int]$H, [string]$Path) {
    [Windows.Threading.Dispatcher]::CurrentDispatcher.Invoke([Action] {}, [Windows.Threading.DispatcherPriority]::ApplicationIdle)
    $Element.UpdateLayout()
    $bmp = New-Object Windows.Media.Imaging.RenderTargetBitmap $W, $H, 96, 96, ([Windows.Media.PixelFormats]::Pbgra32)
    $bmp.Render($Element)
    $enc = New-Object Windows.Media.Imaging.PngBitmapEncoder
    $enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($bmp))
    $fs = [IO.File]::Create($Path); $enc.Save($fs); $fs.Close()
}

function T([string]$Key) {
    $s = $S.Text[$Key]
    if ($null -eq $s) { return $Key }
    if ($args.Count) { try { return ($s -f $args) } catch { return $s } }
    $s
}
function Brush([string]$Hex) { New-Object Windows.Media.SolidColorBrush ([Windows.Media.ColorConverter]::ConvertFromString($Hex)) }
function New-Anim([double[]]$Values, [double[]]$Times) {
    $a = New-Object Windows.Media.Animation.DoubleAnimationUsingKeyFrames
    for ($i = 0; $i -lt $Values.Count; $i++) {
        [void]$a.KeyFrames.Add((New-Object Windows.Media.Animation.DiscreteDoubleKeyFrame $Values[$i], ([Windows.Media.Animation.KeyTime]::FromTimeSpan([TimeSpan]::FromSeconds($Times[$i])))))
    }
    $a
}
# always this casing: ViBECHECK MOD LOADER (VML) v4.9 (build 393) (the (VML) teaches the short name); version from the VERSION file, build = commit count
function Get-LoaderName {
    $t = 'ViBECHECK MOD LOADER (VML) v' + [string]$S.Data.version
    if ($S.Data.build) { $t += ' (build ' + $S.Data.build + ')' }
    $t
}
# the creators some of these mods grew out of (same names as the README)
$Creators = 'HUUSTL3R, Extressado, MikeSaito, Bigdaddy2I42, TheBlackHand666, TigerHix, MadMERCY, RevoluSound Team'
# what the normal window's log turns into when a job goes through
$DoneArt = @'
__   __                                       _          _  _  _  _                                         _
\ \ / / ___  __ _  __ _  __ _  __ _  __ _    | |__  ___ (_)(_)(_)(_)   __ __ __  ___     __ _  ___  ___  __| |
 \ V / / -_)/ _` |/ _` |/ _` |/ _` |/ _` |   | '_ \/ _ \| || || || |   \ V  V / / -_)   / _` |/ _ \/ _ \/ _` |
  |_|  \___|\__,_|\__,_|\__,_|\__,_|\__,_|   |_.__/\___/|_||_||_||_|    \_/\_/  \___|   \__, |\___/\___/\__,_|
                                                                                        |___/
'@
$DoneArt = $DoneArt.Replace("`r", '')

# ---- music: a generated tune on loop, quiet; tools\make_retro_tune.py builds it the first time ----
function Save-Prefs {
    if ($S0Headless) { return }
    try {
        New-Item -ItemType Directory -Force (Split-Path $PrefsFile) | Out-Null
        [IO.File]::WriteAllText($PrefsFile, (@{ muted = $S.Muted } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
    } catch { }
}
function Start-Music {
    if ($S0Headless -or $S.Player -or -not $S.TunePath -or -not (Test-Path -LiteralPath $S.TunePath)) { return }
    $p = New-Object Windows.Media.MediaPlayer
    $p.Volume = 0.11
    $p.Add_MediaEnded({ $S.Player.Position = [TimeSpan]::Zero; $S.Player.Play() })
    $p.Add_MediaFailed({ param($sender, $e) Add-Log ('Music: ' + $e.ErrorException.Message) })
    $p.Open([Uri]$S.TunePath)
    $S.Player = $p
    if (-not $S.Muted) { $p.Play() }
}
# the big button on the checking-mods screen: one click and every installer window stays quiet
function Get-NoMusicLabel { $t = T 'gui_music_disable'; if ($t -eq 'gui_music_disable') { 'Disable music' } else { $t } }
function Disable-Music { if (-not $S.Muted) { Switch-Music } }
function Switch-Music {
    $S.Muted = -not $S.Muted
    Save-Prefs
    if ($S.Player) { if ($S.Muted) { $S.Player.Pause() } else { $S.Player.Play() } }
    Update-Buttons
}
$tuneTimer = New-Object Windows.Threading.DispatcherTimer
$tuneTimer.Interval = [TimeSpan]::FromMilliseconds(300)
$tuneTimer.Add_Tick({
    if (-not $S.TuneBuild -or -not $S.TuneBuild.Finished) { return }
    $tuneTimer.Stop()
    if ($S.TuneBuild.Code -eq 0) { Start-Music } else { $l = $null; while ($S.TuneBuild.Lines.TryDequeue([ref]$l)) { [void]$S.LogLines.Add($l) } }
    $S.TuneBuild = $null
})
function Initialize-Music([string]$Path, [string]$Style = 'retro') {
    # your own song wins: scripts\vml_music.mp3 (local, gitignored) plays in every installer window
    $mine = Join-Path $PSScriptRoot 'vml_music.mp3'
    if (Test-Path -LiteralPath $mine) { $Path = $mine }
    $S.TunePath = $Path
    if ($S0Headless) { return }
    if (Test-Path -LiteralPath $Path) { Start-Music; return }
    # no tune yet: build it in the background (needs Python + numpy); no Python = no music, nothing else changes
    try { $S.TuneBuild = New-Object VibeChild 'python', ("-I `"" + (Join-Path $Root 'tools\make_retro_tune.py') + "`" --style $Style --out `"$Path`""); $tuneTimer.Start() } catch { }
}

# ---- mod data (the same rules as the normal window) ----
function Get-StateColour($m) {
    if (-not $m) { return '#5A5F66' }
    switch ($m.state) { 'installed' { '#E9EBEE' } 'broken' { if ($m.updateOnly) { '#4FC3F7' } else { '#FFB020' } } default { '#5A5F66' } }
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
    if ($s.Contains(' ')) { return $s.Trim() }
    $s = $s -replace '^VCCC-', ''
    $s = $s -creplace '([a-z])([A-Z])', '$1 $2'
    $s = $s -creplace '([A-Z]+)([A-Z][a-z])', '$1 $2'
    ($s -replace '-', ' ').Trim()
}
function Get-ShortTitle($m, $base) {
    if ($base -and $m.name -eq $base.name) { if ($m.optionLabel) { return $m.optionLabel } return (T 'gui_standard') }
    if ($m.optionLabel) { return $m.optionLabel }
    if ($base -and $m.title.StartsWith($base.title + '-')) { return (Get-Nice $m.title.Substring($base.title.Length + 1)) }
    Get-Nice $m.title
}
function Get-ThemeName([string]$name) { (($name -split '-') | ForEach-Object { if ($_) { $_.Substring(0, 1).ToUpper() + $_.Substring(1) } }) -join ' ' }
function Set-RowSelection([string]$Key, [bool]$Themes, [string]$Base) {
    if ($Themes) { $S.Sel[$Key] = 'VCCC-LoadingScreens'; if ($S.Pick[$Key]) { $S.Theme = $S.Pick[$Key] } }
    else { $S.Sel[$Key] = if ($S.Pick[$Key]) { $S.Pick[$Key] } elseif ($Base) { $Base } else { $Key } }
}
function Reset-Picks {
    $S.Pick = @{}
    foreach ($g in (Get-Groups).GetEnumerator()) {
        $i = Get-Installed $g.Value
        $base = @($g.Value | Where-Object { $_.name -eq $g.Key })[0]
        $S.Pick[$g.Key] = if ($i) { $i.name } elseif ($base) { $base.name } else { $g.Value[0].name }
    }
    if ($S.Data.theme) { $S.Pick['VCCC-LoadingScreens'] = [string]$S.Data.theme }
}
function Test-ThemeChange { [bool]($S.Sel['VCCC-LoadingScreens'] -and $S.Theme -and $S.Theme -ne $S.Data.theme) }
function Count-Changes {
    $n = 0
    foreach ($g in (Get-Groups).GetEnumerator()) {
        $inst = Get-Installed $g.Value
        $have = if ($inst) { $inst.name } else { $null }
        if ($S.Sel[$g.Key] -ne $have) { $n++ }
    }
    if (Test-ThemeChange) { $n++ }
    $n
}
function Get-Tip($m) {
    $t = $m.description
    if ($m.hint) { $t += '  > ' + $m.hint }
    ($t -replace '\s*[\r\n]+\s*', ' ')
}
# one row per mod group, sorted into the normal window's sections: Key, Members, Base, Themes, Options (Tag/Label/Mod)
$Categories = 'menus', 'map', 'look', 'sound', 'startup', ''
function Get-CategoryTitle([string]$Cat) { T ('gui_cat_' + $(if ($Cat) { $Cat } else { 'other' })) }
function Get-ModRows {
    $groups = Get-Groups
    $rows = @()
    foreach ($cat in $Categories) {
        $mine = @($groups.GetEnumerator() | Where-Object { $b = @($_.Value | Where-Object { -not $_.variantOf })[0]; if (-not $b) { $b = $_.Value[0] }; ($b.category -eq $cat) -or ($cat -eq '' -and $Categories -notcontains $b.category) })
        foreach ($g in $mine) {
            $members = @($g.Value)
            $base = @($members | Where-Object { $_.name -eq $g.Key })[0]
            if (-not $base) { $base = $members[0] }
            $ordered = @($base) + @($members | Where-Object { $_.name -ne $base.name })
            $themes = [bool]($g.Key -eq 'VCCC-LoadingScreens' -and @($S.Data.themes).Count)
            $opts = @()
            if ($themes) { foreach ($th in @($S.Data.themes)) { $opts += @{ Tag = [string]$th; Label = Get-ThemeName $th } } }
            elseif ($members.Count -gt 1) {
                foreach ($m in $ordered) {
                    if ($m.retired -and $m.state -eq 'available') { continue }
                    $label = Get-ShortTitle $m $base
                    if ($m.experimental) { $label += ' (' + (T 'gui_experimental') + ')' }
                    if ($m.retired) { $label += ' (' + (T 'tag_retired') + ')' }
                    $opts += @{ Tag = $m.name; Label = $label; Mod = $m }
                }
            }
            $rows += @{ Kind = 'mod'; Category = $cat; Key = $g.Key; Members = $members; Base = $base; Themes = $themes; Options = $opts }
        }
    }
    $rows
}
# what Apply would do to a row ('' = nothing), and the mod whose text describes the row right now
function Get-RowChange($r) {
    $inst = Get-Installed $r.Members
    $have = if ($inst) { $inst.name } else { $null }
    $want = $S.Sel[$r.Key]
    if ($want -ne $have) { if (-not $have) { return (T 'plan_install') } elseif (-not $want) { return (T 'plan_remove') } else { return (T 'plan_switch') } }
    if ($r.Themes -and $want -and $S.Theme -and $S.Theme -ne $S.Data.theme) { return (T 'gui_theme') }
    ''
}
function Get-RowMod($r) {
    $m = $r.Base
    if ($r.Options.Count -gt 1 -and -not $r.Themes) { $o = @($r.Options | Where-Object { $_.Tag -eq $S.Pick[$r.Key] })[0]; if ($o) { $m = $o.Mod } }
    $m
}
# a row's switch and its version pick (the pick is remembered while the switch is off)
function Set-RowOn($r, [bool]$On) { if ($On) { Set-RowSelection $r.Key $r.Themes $r.Base.name } else { $S.Sel[$r.Key] = $null } }
function Set-RowPick($r, [string]$Tag) {
    $S.Pick[$r.Key] = $Tag
    if ($r.Themes -and $S.Sel[$r.Key]) { $S.Theme = $Tag }
    if ($S.Sel[$r.Key]) { Set-RowSelection $r.Key $r.Themes $r.Base.name }
}

# ---- the settings (each one is a Mod-Menu -Set* switch) ----
function Get-Settings {
    $d = $S.Data
    $list = @()
    $list += @{ Key = 'screen'; Label = T 'gui_screen'; Tip = T 'gui_screen_tip'; Mode = '-SetScreen'; Values = @($d.screens); Current = [string]$d.screen
                Show = { param($v) if ($v -eq '3840x1600') { $v + ' (21:9)' } elseif ($v -eq '16:9') { '16:9 (1080p, 1440p, 4K)' } else { $v } } }
    $list += @{ Key = 'angle'; Label = T 'gui_angle'; Tip = T 'gui_angle_tip'; Mode = '-SetAngle'; Values = @($d.angles); Current = [string]$d.angle
                Show = { param($v) if ($v -match '^\d+$') { $v + [char]0x00B0 } else { $v } } }
    $list += @{ Key = 'roads'; Label = T 'gui_roads'; Tip = T 'gui_roads_tip'; Mode = '-SetRoads'; Values = @($d.roadWidths); Current = [string]$d.roads; Show = { param($v) $v } }
    $list += @{ Key = 'marker'; Label = T 'gui_marker'; Tip = T 'gui_marker_tip'; Mode = '-SetMarker'; Values = @($d.markers); Current = [string]$d.marker; Show = { param($v) $v } }
    $list += @{ Key = 'night'; Label = T 'gui_night'; Tip = T 'gui_night_tip'; Mode = '-SetNight'; Values = @($d.nightModes); Current = [string]$d.night; Show = { param($v) $v } }
    $list += @{ Key = 'fx'; Label = T 'gui_fx'; Tip = T 'gui_fx_tip'; Mode = '-SetFx'; Values = @($d.fxPacks); Current = [string]$d.fx
                Show = { param($v) $v + $(if ($v -in 'Signal', 'Glint') { ' (' + (T 'gui_experimental') + ')' } else { '' }) } }
    if ($null -ne $d.fxIntensity) {
        $list += @{ Key = 'fxlevel'; Label = T 'gui_fx_level'; Tip = T 'gui_fx_level_tip'; Mode = '-SetFxIntensity'; Number = $true
                    Values = @(0..10 | ForEach-Object { [string]($_ * 10) }); Current = [string]([Math]::Round([double]$d.fxIntensity / 10) * 10); Show = { param($v) "$v%" } }
    }
    $list += @{ Key = 'event'; Label = T 'gui_event'; Tip = T 'gui_event_tip'; Mode = '-SetEventScore'; Values = @($d.eventScores); Current = [string]$d.eventScore
                Show = { param($v) $v + $(if ($v -ne 'Game default') { ' (' + (T 'gui_experimental') + ')' } else { '' }) } }
    @($list | Where-Object { @($_.Values | Where-Object { $_ }).Count })
}
# a new value waits a moment (in case you keep clicking), then goes in; one setting at a time
function Set-SettingValue($Setting, [string]$Value) {
    if ($Value -eq $Setting.Current) { $S.SetPending.Remove($Setting.Key) }
    else { $S.SetPending[$Setting.Key] = @{ Value = $Value; Mode = $Setting.Mode; Number = [bool]$Setting.Number } }
    $setTimer.Stop(); $setTimer.Start()
}
function Get-SettingValue($Setting) { $p = $S.SetPending[$Setting.Key]; if ($p) { $p.Value } else { $Setting.Current } }
$setTimer = New-Object Windows.Threading.DispatcherTimer
$setTimer.Interval = [TimeSpan]::FromMilliseconds(900)
$setTimer.Add_Tick({
    if ($S.Child -or $S.Confirm -or $S.DoneClose) { return }
    if (-not $S.SetPending.Count) { $setTimer.Stop(); return }
    $k = @($S.SetPending.Keys)[0]
    $job = $S.SetPending[$k]
    $S.SetPending.Remove($k)
    $arg = if ($job.Number) { $job.Value } else { '"' + $job.Value + '"' }
    Start-Mode "$($job.Mode) $arg" { param($c, $o) Load-Data } -BusyText (T 'gui_working')
})

# ---- running Mod-Menu.ps1 modes (as in the normal window) ----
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
            $sub = @($jl | Where-Object { $_ -and $_ -notmatch '^\s' -and $_ -ne (T 'gui_done') }) | Select-Object -Last 1
            Show-Toast ($c.Code -eq 0) $(if ($c.Code -eq 0) { [string]$sub } else { '' }) -Close:([bool]$close)
        }
    }
})
function Start-Mode([string]$ModeArgs, [scriptblock]$OnDone, [switch]$Capture, [string]$BusyText, [switch]$CloseOnSuccess) {
    if ($S.Child) { return }
    $S.OnDone = $OnDone
    $S.CloseOnSuccess = [bool]$CloseOnSuccess
    $S.Out = if ($Capture) { New-Object System.Collections.ArrayList } else { $null }
    $S.Celebrate = -not $Capture -and $ModeArgs -notmatch '^-(ListJson|PlanJson|SetTheme)\b'
    $S.JobLines = if ($S.Celebrate) { New-Object System.Collections.ArrayList } else { $null }
    Set-Busy $true $BusyText
    $S.Child = New-Object VibeChild 'powershell.exe', "-NoProfile -ExecutionPolicy Bypass -File `"$Menu`" $ModeArgs$Pass -Progress"
    $timer.Start()
}
# Mod-Menu -Progress lines ('@@progress n/total'): the window's On-Progress (if it has one) shows them; never logged
function Read-Progress([string]$Line) {
    if ($Line -notmatch '^@@progress (\d+)/(\d+)$') { return $false }
    if ([int]$Matches[2] -gt 0 -and (Get-Command On-Progress -ErrorAction SilentlyContinue)) { On-Progress ([int]$Matches[1] / [int]$Matches[2]) }
    $true
}
function Test-Locked { [bool]($S.Child -or $S.Confirm -or $S.DoneClose -or -not $S.Data) }
# what the action buttons may do right now
function Get-ActionState {
    $free = -not $S.Child -and $S.Data
    $running = $S.Data -and [bool]$S.Data.running
    $n = if ($S.Data) { Count-Changes } else { 0 }
    $broken = if ($S.Data) { @($S.Data.mods | Where-Object { $_.state -eq 'broken' -and -not $_.retired }).Count } else { 0 }
    $any = $S.Data -and [bool]@($S.Data.mods | Where-Object { $_.state -ne 'available' }).Count
    @{ Free = [bool]$free; Running = [bool]$running; Changes = $n; Broken = $broken
       Apply = [bool]($free -and $n -gt 0 -and -not $running); Fix = [bool]($free -and $broken -gt 0 -and -not $running)
       RemoveAll = [bool]($free -and $any -and -not $running); Profile = [bool]($free -and @($S.Data.profiles).Count -gt 0) }
}

# ---- the jobs ----
function Read-Json([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return $null }
    [IO.File]::ReadAllText($Path, [Text.Encoding]::UTF8) | ConvertFrom-Json
}
$ListFile = Join-Path $env:TEMP "vibecheck_$($VmlName)_list.json"
$PlanFile = Join-Path $env:TEMP "vibecheck_$($VmlName)_plan.json"
function Use-Data($Data) {
    $S.Data = $Data
    $S.Text = @{}
    foreach ($prop in $S.Data.text.PSObject.Properties) { $S.Text[$prop.Name] = [string]$prop.Value }
    $S.Sel = @{}
    foreach ($g in (Get-Groups).GetEnumerator()) { $i = Get-Installed $g.Value; $S.Sel[$g.Key] = if ($i) { $i.name } else { $null } }
    $S.Theme = [string]$S.Data.theme
    Reset-Picks
    if (-not $S0Headless) { $win.Title = Get-LoaderName }
    On-Data
}
function Load-Data {
    Remove-Item -LiteralPath $ListFile -ErrorAction SilentlyContinue
    Start-Mode "-ListJson -JsonOut `"$ListFile`"" {
        param($code, $out)
        $d = $null
        try { $d = Read-Json $ListFile } catch { }
        if (-not $d) { foreach ($l in $out) { Add-Log $l }; Add-Log 'Could not read the mod list.'; Show-Log $true; return }
        Use-Data $d
    } -Capture -BusyText 'LOADING...'
}
function Get-ListNow {
    # the self-test's read of the list: the same Mod-Menu call, waited for
    Remove-Item -LiteralPath $ListFile -ErrorAction SilentlyContinue
    $c = New-Object VibeChild 'powershell.exe', "-NoProfile -ExecutionPolicy Bypass -File `"$Menu`" -ListJson -JsonOut `"$ListFile`"$Pass"
    while (-not $c.Finished) { Start-Sleep -Milliseconds 100 }
    $d = Read-Json $ListFile
    if (-not $d) { $line = $null; while ($c.Lines.TryDequeue([ref]$line)) { [Console]::Out.WriteLine($line) } }
    $d
}
function Write-Selection {
    $names = @($S.Sel.Values | Where-Object { $_ })
    $f = Join-Path $env:TEMP "vibecheck_$($VmlName)_selection.json"
    [IO.File]::WriteAllText($f, ([ordered]@{ name = 'selection'; exact = $true; mods = $names } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
    $f
}
# callbacks run later from the timer: everything they need lives in $S or a script function
function Start-ApplySelection {
    Start-Mode "-ApplySelection `"$($S.SelFile)`"" { param($c, $o) Add-Log ''; Add-Log (T 'gui_done'); Load-Data } -BusyText (T 'gui_working') -CloseOnSuccess
}
function Start-Apply {
    Clear-Log; Show-Log $false
    if ($S.ApplyTheme) {
        Start-Mode "-SetTheme `"$($S.ApplyTheme)`"" { param($c, $o) if ($c -ne 0) { Add-Log ''; Add-Log (T 'gui_done'); Show-Toast $false ''; Load-Data } else { Start-ApplySelection } } -BusyText (T 'gui_working')
    } else { Start-ApplySelection }
}
function Invoke-Apply {
    $S.SelFile = Write-Selection
    $S.ApplyTheme = if (Test-ThemeChange) { $S.Theme } else { $null }
    Remove-Item -LiteralPath $PlanFile -ErrorAction SilentlyContinue
    Start-Mode "-PlanJson `"$($S.SelFile)`" -JsonOut `"$PlanFile`"" {
        param($code, $out)
        $plan = $null
        try { $plan = Read-Json $PlanFile } catch { }
        if (-not $plan) { foreach ($l in $out) { Add-Log $l }; Show-Log $true; return }
        $lines = @()
        foreach ($r in $plan.remove) { $lines += '-  ' + (T 'plan_remove') + '  ' + $r }
        foreach ($w in $plan.switch) { $lines += '~  ' + (T 'plan_switch') + '  ' + $w.from + '  ->  ' + $w.to }
        foreach ($i in $plan.install) { $lines += '+  ' + (T 'plan_install') + '  ' + $i.title }
        foreach ($r in $plan.reinstall) { $lines += '*  ' + (T 'plan_reinstall') + '  ' + $r }
        if ($S.ApplyTheme) { $lines += '~  ' + (T 'gui_theme') + ': ' + (Get-ThemeName $S.ApplyTheme) }
        if (-not $lines) { Add-Log (T 'gui_nothing'); return }
        Show-Confirm (T 'gui_confirm_title') ($lines -join "`n") '#FF2BD6' { Start-Apply }
    } -Capture -BusyText (T 'gui_checking')
}
function Invoke-Fix { Clear-Log; Show-Log $false; Start-Mode '-Fix' { param($c, $o) Add-Log (T 'gui_done'); Load-Data } -BusyText (T 'gui_working') -CloseOnSuccess }
function Invoke-RemoveAll {
    Show-Confirm (T 'gui_remove_all') (T 'ask_remove_all') '#FF2A2A' { Clear-Log; Show-Log $false; Start-Mode '-RemoveAll' { param($c, $o) Add-Log (T 'gui_done'); Load-Data } -BusyText (T 'gui_working') -CloseOnSuccess }
}
function Invoke-Refresh { $S.SetPending.Clear(); Load-Data }
# a profile fills the picks; nothing happens until Apply (refresh puts the list back)
function Use-Profile($p) {
    $want = @($p.desired)
    foreach ($g in (Get-Groups).GetEnumerator()) {
        $hit = @($g.Value | Where-Object { $want -contains $_.name })[0]
        $S.Sel[$g.Key] = if ($hit) { $hit.name } else { $null }
        if ($hit) { $S.Pick[$g.Key] = $hit.name }
    }
    On-Selection
    Add-Log (T 'gui_profile_loaded' $p.name)
}
function Use-NextProfile {
    $ps = @($S.Data.profiles)
    if (-not $ps.Count) { return }
    $p = $ps[$S.ProfileIdx % $ps.Count]; $S.ProfileIdx++
    Use-Profile $p
}
function Open-TextMenu {
    if ($S0Headless) { Add-Log 'test: text menu'; return }
    Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$Menu`"$Pass"
}
# hand over to another installer window (the normal one by default); this one closes so only one runs
function Open-Look([string]$Script = 'Install-Gui.ps1') {
    if ($S0Headless) { Add-Log "test: open $Script"; return }
    if ($S.Child) { return }
    Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File `"$(Join-Path $PSScriptRoot $Script)`"$Pass"
    $win.Close()
}

# ---- previews: previews\<mod>.png or .jpg (a version falls back to its base), switch shared with the normal window ----
function Get-PreviewFile($r) {
    if (-not $S.Previews -or -not $r -or $r.Kind -ne 'mod') { return $null }
    $names = @()
    if ($r.Options.Count -gt 1 -and -not $r.Themes) { $names += [string]$S.Pick[$r.Key] }
    $names += $r.Base.name
    foreach ($n in $names) { foreach ($ext in '.png', '.jpg') { $f = Join-Path $PreviewDir ($n + $ext); if (Test-Path -LiteralPath $f) { return $f } } }
    $null
}
function New-PreviewBitmap([string]$Path, [int]$Width) {
    $bi = New-Object Windows.Media.Imaging.BitmapImage
    $bi.BeginInit(); $bi.UriSource = New-Object Uri $Path; $bi.CacheOption = 'OnLoad'; $bi.DecodePixelWidth = $Width; $bi.EndInit()
    $bi
}
function Switch-Previews {
    $S.Previews = -not $S.Previews
    if (-not $S0Headless) {
        try { New-Item -ItemType Directory -Force (Split-Path $UiPrefs) | Out-Null; [IO.File]::WriteAllText($UiPrefs, (@{ previews = $S.Previews } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false)) } catch { }
    }
    On-PreviewChanged
    Update-Buttons
}

# ---- the game starting or closing while a window is open: Apply wakes up (or sleeps) by itself ----
$gameWatch = New-Object Windows.Threading.DispatcherTimer
$gameWatch.Interval = [TimeSpan]::FromSeconds(2)
$gameWatch.Add_Tick({
    if (-not $S.Data -or $S.Child) { return }
    $now = [bool](Get-Process -Name 'forzahorizon6' -ErrorAction SilentlyContinue)
    if ($now -ne [bool]$S.Data.running) { $S.Data.running = $now; Update-Buttons }
})
function Start-GameWatch { if (-not $S0Headless) { $gameWatch.Start() } }   # tests use the config's own game process (via Mod-Menu)

# ---- -TestKeys: press keys (and mouse stand-ins with ':') in an invisible window, then print the log ----
# The window supplies Invoke-Key (one key), Send-TestToken (a 'Thing:arg' token) and Get-TestState (extra lines).
function Start-TestKeys([double]$W, [double]$H) {
    $S.Keys = New-Object System.Collections.Queue
    foreach ($k in ($TestKeys -split ',')) { if ($k.Trim()) { $S.Keys.Enqueue($k.Trim()) } }
    $S.Feed = New-Object Windows.Threading.DispatcherTimer
    $S.Feed.Interval = [TimeSpan]::FromMilliseconds(300)
    $S.Feed.Add_Tick({
        if ($S.Child -or -not $S.Data -or $setTimer.IsEnabled) { return }
        if ($S.Keys.Count) {
            $k = $S.Keys.Dequeue()
            if ($k -eq 'Wait') { return }
            if ($k -match ':') { Send-TestToken $k } else { [void](Invoke-Key $k) }
            [void]$S.LogLines.Add('key ' + $k + ' -> ' + (Get-TestState 'where'))
            return
        }
        $S.Feed.Stop()
        foreach ($l in $S.LogLines) { [Console]::Out.WriteLine($l) }
        foreach ($l in @(Get-TestState 'end')) { [Console]::Out.WriteLine($l) }
        [Console]::Out.WriteLine('MUTED: ' + $S.Muted)
        $S.DoneClose = $false
        Close-Window
    })
    [void](Use-Headless $W $H)
    $S.Feed.Start()
    Load-Data
    [Windows.Threading.Dispatcher]::Run()
}
# raise the routed events a real click would, on any element
function Send-Click($El, [string]$Button = 'Left') {
    $btn = [Windows.Input.MouseButton]::$Button
    foreach ($ev in @($(if ($Button -eq 'Left') { [Windows.UIElement]::PreviewMouseLeftButtonDownEvent, [Windows.UIElement]::MouseLeftButtonDownEvent, [Windows.UIElement]::MouseLeftButtonUpEvent } else { [Windows.UIElement]::MouseRightButtonUpEvent }))) {
        $a = New-Object Windows.Input.MouseButtonEventArgs ([Windows.Input.Mouse]::PrimaryDevice), 0, $btn
        $a.RoutedEvent = $ev
        $El.RaiseEvent($a)
    }
}
function Send-Hover($El) {
    $a = New-Object Windows.Input.MouseEventArgs ([Windows.Input.Mouse]::PrimaryDevice), 0
    $a.RoutedEvent = [Windows.UIElement]::MouseEnterEvent
    $El.RaiseEvent($a)
}
