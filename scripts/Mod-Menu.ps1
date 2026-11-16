<#
.SYNOPSIS
  The vibecheck mod menu: install or remove what's in .\mods, one key per mod. Install-Mods.cmd
  opens it. Every install shows a dry-run preview and asks first, and everything goes through
  Deploy-Mod.ps1 / Restore-Vanilla.ps1, so originals get backed up and any change can be undone.
  Installed mods are re-checked against the game folder every time the menu draws, because a
  game repair or update will quietly undo them; those show up as "needs reinstall".
  P applies a whole profile from mods\profiles.json, K goes back to known-good.
#>
[CmdletBinding()]
param(
    [string]$ConfigPath,
    [string]$ModsPath
)
$ErrorActionPreference = 'Stop'
# Not a param() default: in Windows PowerShell 5.1 $PSScriptRoot is still empty there.
if (-not $ModsPath) { $ModsPath = Join-Path (Split-Path $PSScriptRoot -Parent) 'mods' }
. "$PSScriptRoot\FH6.Common.ps1"
$cfg = Get-FH6Config $ConfigPath
$cfgArgs = @{}
if ($ConfigPath) { $cfgArgs.ConfigPath = $ConfigPath }

function Get-ModList {
    $records = @{}
    foreach ($r in Get-InstallRecords $cfg) { $records[$r.ModName] = $r }
    Get-ChildItem -LiteralPath $ModsPath -Directory | Where-Object {
        # nothing deployable yet (just README/mod.json) means a mod still in the works; don't list it
        $records.ContainsKey($_.Name) -or
        @(Get-ModFiles $_.FullName).Count -gt 0
    } | ForEach-Object {
        # mods\<Name>\mod.json, every key optional:
        #   "order": 10              install order, lower first (also picks the menu section)
        #   "variantOf": "OtherMod"  another version of OtherMod. Only one of a group can be installed
        #                            (they share files), "A" skips variants, and picking one while
        #                            its sibling is installed offers to switch.
        #   "optIn": true            "A" never installs it (third-party or experimental); pick it by number
        #   "retired": true          out of the installer: hidden once uninstalled, and while still
        #                            installed it can only be removed or switched away from, never
        #                            updated or reinstalled
        $order = 1000
        $variantOf = $null
        $optIn = $false
        $retired = $false
        $meta = Join-Path $_.FullName 'mod.json'
        $j = $null
        if (Test-Path -LiteralPath $meta) {
            try {
                $j = Get-Content -LiteralPath $meta -Raw | ConvertFrom-Json
                if ($null -ne $j.order) { $order = [int]$j.order }
                if ($j.variantOf) { $variantOf = [string]$j.variantOf }
                if ($j.optIn) { $optIn = [bool]$j.optIn }
                if ($j.retired) { $retired = [bool]$j.retired }
            } catch { }
        }
        # menu blurb: mod.json "summary" if there is one, else the README's first line that isn't a heading
        $desc = if ($j -and $j.summary) { [string]$j.summary } else { '' }
        $readme = Join-Path $_.FullName 'README.md'
        if (-not $desc -and (Test-Path -LiteralPath $readme)) {
            $desc = Get-Content -LiteralPath $readme -Encoding UTF8 | Where-Object { $_.Trim() -and $_ -notmatch '^#' } | Select-Object -First 1
        }
        $rec = $records[$_.Name]
        if ($retired -and -not $rec) { return }
        $health = if ($rec) { Get-ModHealth $cfg $rec } else { $null }
        $state = if (-not $rec) { 'available' } elseif ($health.Ok) { 'installed' } else { 'broken' }
        [pscustomobject]@{
            Order       = $order
            Name        = $_.Name
            VariantOf   = $variantOf
            OptIn       = $optIn
            Retired     = $retired
            Group       = $(if ($variantOf) { $variantOf } else { $_.Name })
            Path        = $_.FullName
            State       = $state
            Problems    = $(if ($health) { $health.Problems } else { @() })
            UpdateOnly  = $(if ($health) { [bool]$health.UpdateOnly } else { $false })
            Description = $desc
            # judged on what actually gets deployed, hidden files skipped exactly as Deploy-Mod skips them
            HasDll      = [bool](Get-ModFiles $_.FullName | Where-Object { $_.Extension -in '.dll', '.asi', '.exe' })
        }
    } | Sort-Object Order, Name
}

function Confirm-YesNo([string]$Question) {
    $a = Read-Host "$Question [y/N]"
    return ($a -match '^(y|yes)$')
}

function Show-Preview($mod, [switch]$Reinstall) {
    Write-Host 'Preview (nothing is changed yet):'
    $extra = @{}
    if ($Reinstall) { $extra.Reinstall = $true }
    & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $mod.Path -WhatIf @extra @cfgArgs 2>&1 |
        ForEach-Object { "$_" } | Where-Object { $_ -notmatch 'Create Directory' } |
        ForEach-Object { '  ' + ($_ -replace '^What if: Performing the operation ', '') }
}

function Install-One($mod, [switch]$Yes) {
    Write-Host ''
    Write-Host "== Install $($mod.Name) ==" -ForegroundColor Cyan
    $blockers = @(Get-Blockers $mod '')
    if ($blockers) { Show-Blockers $mod $blockers; return }
    if ($mod.HasDll) {
        Write-Host 'This mod contains code (a DLL) that runs inside the game.' -ForegroundColor Yellow
        Write-Host 'Only play OFFLINE / single player with it installed (online uses anti-cheat).' -ForegroundColor Yellow
    }
    if (-not $Yes) {
        Show-Preview $mod
        if (-not (Confirm-YesNo "Install $($mod.Name)?")) { Write-Host 'Skipped.'; return }
    }
    & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $mod.Path @cfgArgs | ForEach-Object { "  $_" }
}

function Reinstall-One($mod, [switch]$Yes) {
    Write-Host ''
    # a new build can add a file another installed mod owns; say so plainly, the menu never uses -Force
    $blockers = @(Get-Blockers $mod '')
    if ($blockers) { Write-Host "== Reinstall $($mod.Name) ==" -ForegroundColor Cyan; Show-Blockers $mod $blockers; return }
    if ($mod.UpdateOnly) {
        Write-Host "== Update $($mod.Name) ==" -ForegroundColor Cyan
        Write-Host 'A newer build of this mod is ready:'
        foreach ($p in $mod.Problems) { Write-Host ("  {0,-8} {1}" -f $p.Issue, $p.RelPath) -ForegroundColor Cyan }
        Write-Host "Your game's original backups are kept; only the mod's own files are swapped for the new ones."
        if ($mod.Problems | Where-Object Issue -eq 'removed') { Write-Host "Files the new build no longer has go back to the game's originals." }
    } else {
        Write-Host "== Reinstall $($mod.Name) ==" -ForegroundColor Cyan
        Write-Host 'A game repair or update undid part of this mod, or a newer build is ready:'
        foreach ($p in $mod.Problems) { Write-Host ("  {0,-8} {1}" -f $p.Issue, $p.RelPath) -ForegroundColor Yellow }
        Write-Host "Files the game changed are treated as its new originals and backed up again before the mod's copy goes back in."
    }
    if (-not $Yes) {
        Show-Preview $mod -Reinstall
        if (-not (Confirm-YesNo "Reinstall $($mod.Name)?")) { Write-Host 'Skipped.'; return }
    }
    & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $mod.Path -Reinstall @cfgArgs | ForEach-Object { "  $_" }
}

function Get-InstalledSibling($mod, $mods) {
    # another version of the same mod (base or variant) that is installed, if any
    $mods | Where-Object { $_.Group -eq $mod.Group -and $_.Name -ne $mod.Name -and $_.State -ne 'available' } | Select-Object -First 1
}

function Get-Blockers($mod, [string]$ignore) {
    # files $mod would deploy that another installed mod (other than $ignore) already owns
    $owned = @{}
    foreach ($r in Get-InstallRecords $cfg) {
        if ($r.ModName -in $mod.Name, $ignore) { continue }
        foreach ($f in $r.Files) { $owned[$f.RelPath] = $r.ModName }
    }
    foreach ($f in Get-ModFiles $mod.Path) {
        $rel = Get-RelativePath $mod.Path $f.FullName
        if ($owned.ContainsKey($rel)) { [pscustomobject]@{ RelPath = $rel; Owner = $owned[$rel] } }
    }
}

function Show-Blockers($mod, $blockers) {
    $owners = @($blockers | Select-Object -ExpandProperty Owner | Sort-Object -Unique)
    Write-Host "$($mod.Name) changes files that $($owners -join ', ') already changed:" -ForegroundColor Yellow
    foreach ($b in $blockers) { Write-Host ("  {0}  ({1})" -f $b.RelPath, $b.Owner) -ForegroundColor Yellow }
    Write-Host "Remove $($owners -join ', ') first (pick it by number), then try again. Nothing was changed." -ForegroundColor Yellow
}

function Switch-One($from, $to, [switch]$Yes) {
    Write-Host ''
    Write-Host "== Switch $($from.Name) -> $($to.Name) ==" -ForegroundColor Cyan
    if ($to.Description) { Write-Host "  $($to.Description)" -ForegroundColor DarkGray }
    # Run every check Deploy-Mod could refuse on before removing anything, or a refused install
    # leaves you with neither version. Overlaps with other installed mods first, then the rest
    # (nothing to deploy, Xbox package files, zips without the game's layout).
    $blockers = @(Get-Blockers $to $from.Name)
    if ($blockers) { Show-Blockers $to $blockers; return }
    try { Assert-ModDeployable $cfg $to.Path }
    catch { Write-Host "$($to.Name) can't be installed: $($_.Exception.Message)" -ForegroundColor Yellow; Write-Host "Nothing was changed; $($from.Name) stays installed." -ForegroundColor Yellow; return }
    Write-Host "These are two versions of the same mod; only one can be installed. $($from.Name) is removed (originals restored), then $($to.Name) is installed."
    if (-not $Yes -and -not (Confirm-YesNo "Switch to $($to.Name)?")) { Write-Host 'Skipped.'; return }
    & "$PSScriptRoot\Restore-Vanilla.ps1" -ModName $from.Name @cfgArgs | ForEach-Object { "  $_" }
    if (Test-Path -LiteralPath (Join-Path (Get-InstallRecordDir $cfg) "$($from.Name).json")) {
        Write-Host "$($from.Name) couldn't be removed completely (see above), so $($to.Name) was not installed." -ForegroundColor Yellow
        return
    }
    # Deploy-Mod's up-front checks all passed above, so a failure here means someone started the
    # game in between or the disk hiccuped. Don't put $from back automatically: after a part-way
    # copy that could back up some of $to's files as if they were the game's originals.
    try {
        & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $to.Path @cfgArgs | ForEach-Object { "  $_" }
    } catch {
        Write-Host "Installing $($to.Name) failed: $($_.Exception.Message)" -ForegroundColor Red
        Write-Host "$($from.Name) was already removed. Fix the problem, then pick $($to.Name) or $($from.Name) to install it." -ForegroundColor Yellow
    }
}

function Remove-One($mod) {
    Write-Host ''
    Write-Host "== Remove $($mod.Name) ==" -ForegroundColor Cyan
    if (-not (Confirm-YesNo "Remove $($mod.Name) and restore the original files?")) { Write-Host 'Skipped.'; return }
    & "$PSScriptRoot\Restore-Vanilla.ps1" -ModName $mod.Name @cfgArgs | ForEach-Object { "  $_" }
}

# ---- profiles: whole loadouts in one go, defined in mods\profiles.json ----
function Get-Profiles {
    $f = Join-Path $ModsPath 'profiles.json'
    if (-not (Test-Path -LiteralPath $f)) { return @() }
    try { @((Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json).profiles | Where-Object { $_.name }) }
    catch { Write-Host "profiles.json can't be read: $($_.Exception.Message)" -ForegroundColor Yellow; @() }
}

function Get-ProfilePlan($prof, $mods) {
    # What applying $prof would do: Remove (installed, not wanted), Switch (another version of a
    # wanted mod is installed), Install (wanted, not there), Reinstall (wanted, but the game undid
    # it or a newer build is waiting). Retired mods never count as wanted.
    # "mods": ["*"] means every regular mod (no variants, no opt-ins). "except" knocks names back
    # out, and "@dll" in it drops anything carrying a DLL, which is what an online profile wants.
    $names = @($prof.mods | ForEach-Object { [string]$_ })
    $except = @($prof.except | ForEach-Object { [string]$_ })
    $usable = @($mods | Where-Object { -not $_.Retired })
    $wanted = @($usable | Where-Object {
        ($names -contains $_.Name -or ($names -contains '*' -and -not $_.VariantOf -and -not $_.OptIn)) -and
        $except -notcontains $_.Name -and -not ($except -contains '@dll' -and $_.HasDll)
    })
    $unknown = @($names | Where-Object { $_ -ne '*' -and -not ($usable | Where-Object Name -eq $_) })
    $desired = @{}
    foreach ($w in $wanted) {
        # a named variant beats its base
        if (-not $desired.ContainsKey($w.Group) -or $w.VariantOf) { $desired[$w.Group] = $w }
    }
    foreach ($g in @($desired.Keys)) {
        $d = $desired[$g]
        if ($d.VariantOf) { continue }
        # profile only names the base: keep whichever other version you already run (NorthUp, Dim...)
        $have = $usable | Where-Object { $_.Group -eq $g -and $_.Name -ne $d.Name -and $_.State -ne 'available' } | Select-Object -First 1
        if ($have) { $desired[$g] = $have }
    }
    $plan = [pscustomobject]@{ Remove = @(); Switch = @(); Install = @(); Reinstall = @(); Unknown = $unknown }
    foreach ($m in $mods | Where-Object { $_.State -ne 'available' }) {
        $d = $desired[$m.Group]
        if (-not $d) { $plan.Remove += $m }
        elseif ($d.Name -ne $m.Name) { $plan.Switch += [pscustomobject]@{ From = $m; To = $d } }
    }
    foreach ($d in $desired.Values | Sort-Object Order, Name) {
        if ($plan.Switch | Where-Object { $_.To.Name -eq $d.Name }) { continue }
        if ($d.State -eq 'available') { $plan.Install += $d }
        elseif ($d.State -eq 'broken') { $plan.Reinstall += $d }
    }
    $plan
}

function Test-PlanEmpty($plan) {
    -not ($plan.Remove.Count + $plan.Switch.Count + $plan.Install.Count + $plan.Reinstall.Count)
}

function Show-Plan($plan) {
    foreach ($m in $plan.Remove) { Write-Host "  - remove    $($m.Name)" -ForegroundColor Yellow }
    foreach ($s in $plan.Switch) { Write-Host "  ~ switch    $($s.From.Name) -> $($s.To.Name)" -ForegroundColor Cyan }
    foreach ($m in $plan.Install) { Write-Host ("  + install   {0}{1}" -f $m.Name, $(if ($m.HasDll) { '   (DLL: offline only)' } else { '' })) -ForegroundColor Green }
    foreach ($m in $plan.Reinstall) { Write-Host "  * reinstall $($m.Name)" -ForegroundColor Cyan }
    foreach ($n in $plan.Unknown) { Write-Host "  ? $n isn't in mods\ (skipped)" -ForegroundColor DarkYellow }
}

function Invoke-Profile($prof, $mods, [switch]$Yes) {
    Write-Host ''
    Write-Host "== Profile: $($prof.name) ==" -ForegroundColor Cyan
    if ($prof.summary) { Write-Host "  $($prof.summary)" -ForegroundColor DarkGray }
    $plan = Get-ProfilePlan $prof $mods
    if (Test-PlanEmpty $plan) { Show-Plan $plan; Write-Host '  Already set up like this. Nothing to do.' -ForegroundColor Green; return }
    Show-Plan $plan
    if (Get-Process -Name $cfg.GameProcess -ErrorAction SilentlyContinue) { Write-Host 'Close Forza Horizon 6 first. Nothing was changed.' -ForegroundColor Yellow; return }
    if (-not $Yes -and -not (Confirm-YesNo "Apply profile $($prof.name)?")) { Write-Host 'Skipped.'; return }
    # removals first, so installs never trip over files a removed mod still owns
    foreach ($m in $plan.Remove) {
        Write-Host ''; Write-Host "== Remove $($m.Name) ==" -ForegroundColor Cyan
        Invoke-Safely { & "$PSScriptRoot\Restore-Vanilla.ps1" -ModName $m.Name @cfgArgs | ForEach-Object { "  $_" } }
    }
    foreach ($s in $plan.Switch) { Invoke-Safely { Switch-One $s.From $s.To -Yes } }
    foreach ($m in $plan.Install) { Invoke-Safely { Install-One $m -Yes } }
    foreach ($m in $plan.Reinstall) { Invoke-Safely { Reinstall-One $m -Yes } }
    $left = Get-ProfilePlan $prof @(Get-ModList)
    if (Test-PlanEmpty $left) { Write-Host ''; Write-Host "Profile $($prof.name) is in place." -ForegroundColor Green }
    else { Write-Host ''; Write-Host "Not everything went through; still to do:" -ForegroundColor Yellow; Show-Plan $left }
}

function Select-Profile($mods) {
    $profiles = @(Get-Profiles)
    if (-not $profiles) { Write-Host 'No profiles (mods\profiles.json).' -ForegroundColor Yellow; return }
    Write-Host ''
    Write-Host '  -- profiles '.PadRight(64, '-') -ForegroundColor DarkCyan
    for ($i = 0; $i -lt $profiles.Count; $i++) {
        $p = $profiles[$i]
        $now = if (Test-PlanEmpty (Get-ProfilePlan $p $mods)) { '   <- what you have now' } else { '' }
        Write-Host (' {0,2}) {1}{2}' -f ($i + 1), $p.name, $now) -ForegroundColor $(if ($now) { 'Green' } else { 'Gray' })
        if ($p.summary) { Write-Host "       $($p.summary)" -ForegroundColor DarkGray }
    }
    $a = "$(Read-Host 'Profile number (add ! to skip the question, Enter = back)')".Trim()
    if ($a -notmatch '^(\d+)(!?)$') { return }
    $n = [int]$Matches[1]
    if ($n -lt 1 -or $n -gt $profiles.Count) { Write-Host 'No profile with that number.' -ForegroundColor Yellow; return }
    Invoke-Profile $profiles[$n - 1] $mods -Yes:($Matches[2] -eq '!')
}

# ---- loading theme (T): which of the six themed loading videos normal loads play ----
# The game only shuffles its loading videos on season changes; normal loads always use the
# one our Loading.xaml names. T steps to the next theme, rebuilds that one small XAML and,
# if LoadingScreens is installed, swaps just that file in. The choice lives in the mod's
# mod.json ("theme"), which never gets deployed.
$repoRoot = Split-Path $PSScriptRoot -Parent
function Get-LoadingThemes {
    $dir = Join-Path $repoRoot 'tools\storyboards'
    $list = @(Get-ChildItem -LiteralPath $dir -Filter *.json -ErrorAction SilentlyContinue | ForEach-Object {
        try { $j = Get-Content -LiteralPath $_.FullName -Raw | ConvertFrom-Json; [pscustomobject]@{ Name = [string]$j.name; Slot = [string]$j.slot } } catch { }
    } | Where-Object { $_.Slot } | Sort-Object Slot)
    $list
}
function Get-LoadingThemeNow {
    $meta = Join-Path $ModsPath 'VCCC-LoadingScreens\mod.json'
    if (-not (Test-Path -LiteralPath $meta)) { return $null }
    $j = Get-Content -LiteralPath $meta -Raw | ConvertFrom-Json
    $slot = if ($j.theme) { [string]$j.theme } else { 'pgc3600_loading_1' }
    $t = Get-LoadingThemes | Where-Object Slot -eq $slot | Select-Object -First 1
    if ($t) { $t } else { [pscustomobject]@{ Name = $slot; Slot = $slot } }
}
function Step-LoadingTheme($mods) {
    $modDir = Join-Path $ModsPath 'VCCC-LoadingScreens'
    if ((Resolve-Path -LiteralPath $ModsPath).Path -ne (Join-Path $repoRoot 'mods')) { Write-Host 'Loading themes only work on the repo''s own mods folder.' -ForegroundColor Yellow; return }
    if (-not (Test-Path -LiteralPath $modDir)) { Write-Host 'VCCC-LoadingScreens isn''t in mods\.' -ForegroundColor Yellow; return }
    $themes = @(Get-LoadingThemes)
    if (-not $themes) { Write-Host 'No themes (tools\storyboards\*.json).' -ForegroundColor Yellow; return }
    $now = Get-LoadingThemeNow
    $i = [array]::IndexOf(@($themes | ForEach-Object Slot), $now.Slot)
    $next = $themes[($i + 1) % $themes.Count]
    $metaPath = Join-Path $modDir 'mod.json'
    $j = Get-Content -LiteralPath $metaPath -Raw | ConvertFrom-Json
    $j | Add-Member -NotePropertyName theme -NotePropertyValue $next.Slot -Force
    [IO.File]::WriteAllText($metaPath, ($j | ConvertTo-Json -Compress), [Text.UTF8Encoding]::new($false))
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repoRoot 'tools\make_loadingscreens_xaml.ps1') | Out-Null
    Write-Host "Loading theme: $($next.Name) (normal loads play $($next.Slot))" -ForegroundColor Magenta
    $mod = $mods | Where-Object Name -eq 'VCCC-LoadingScreens' | Select-Object -First 1
    if ($mod -and $mod.State -ne 'available') {
        if (Get-Process -Name $cfg.GameProcess -ErrorAction SilentlyContinue) { Write-Host 'Game is running: press F after closing it to swap the file in.' -ForegroundColor Yellow; return }
        & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $modDir -Reinstall @cfgArgs | ForEach-Object { "  $_" }
    }
}

function Invoke-Safely([scriptblock]$Action) {
    try { & $Action }
    catch { Write-Host ''; Write-Host "Stopped: $($_.Exception.Message)" -ForegroundColor Red }
}

$banner = @(
    '   __  ____   __  _____ ___  ____  _____   _    ',
    '  |  \/  \ \ / / |  ___/ _ \|  _ \|__  /  / \   ',
    '  | |\/| |\ V /  | |_ | | | | |_) | / /  / _ \  ',
    '  | |  | | | |   |  _|| |_| |  _ < / /_ / ___ \ ',
    '  |_|  |_| |_|   |_|   \___/|_| \_\/____/_/   \_\'
)
function Get-Tier([int]$order) {
    # menu sections, by mod.json "order"
    if ($order -lt 30) { 'core' } elseif ($order -lt 50) { 'big stuff' } elseif ($order -lt 70) { 'visual tweaks' } else { 'qol + extras' }
}

while ($true) {
    $mods = @(Get-ModList)
    $running = [bool](Get-Process -Name $cfg.GameProcess -ErrorAction SilentlyContinue)
    Write-Host ''
    foreach ($l in $banner) { Write-Host $l -ForegroundColor Magenta }
    Write-Host '   FH6 mod installer  //  install, remove, revert: one key each' -ForegroundColor DarkGray
    Write-Host "   game: $($cfg.GamePath)" -ForegroundColor DarkGray
    if ($running) { Write-Host 'Forza Horizon 6 is running. Close it before installing or removing mods.' -ForegroundColor Yellow }
    Write-Host ''
    $lastTier = $null
    for ($i = 0; $i -lt $mods.Count; $i++) {
        $m = $mods[$i]
        $tier = Get-Tier $m.Order
        if ($tier -ne $lastTier) { Write-Host ''; Write-Host ("  -- {0} " -f $tier).PadRight(64, '-') -ForegroundColor DarkCyan; $lastTier = $tier }
        if ($m.Retired) { $label = '[installed]      '; $color = 'DarkYellow' }
        else { switch ($m.State) {
            'installed' { $label = '[installed]      '; $color = 'Green' }
            'broken'    { if ($m.UpdateOnly) { $label = '[update ready]   '; $color = 'Cyan' } else { $label = '[needs reinstall]'; $color = 'Yellow' } }
            default     { $label = '[ -- ]           '; $color = 'Gray' }
        } }
        $suffix = if ($m.VariantOf) { "   (option for $($m.VariantOf))" } else { '' }
        if ($m.OptIn) { $suffix += '   (opt-in)' }
        if ($m.Retired) { $suffix = '   (retired)' }
        Write-Host (' {0,2}) {1} {2}{3}' -f ($i + 1), $label, $m.Name, $suffix) -ForegroundColor $color
        $sibling = if ($m.State -eq 'available') { Get-InstalledSibling $m $mods } else { $null }
        if ($m.Retired) {
            $alt = if ($m.VariantOf) { "; or pick $($m.VariantOf) or another version of it to switch" } else { '' }
            Write-Host ("       no longer offered: pick it to remove it (originals restored){0}" -f $alt) -ForegroundColor DarkYellow
        } elseif ($sibling) {
            Write-Host ("       alternative to {0} (installed): pick it to switch" -f $sibling.Name) -ForegroundColor DarkGray
        } elseif ($m.State -eq 'broken') {
            $n = @($m.Problems).Count
            if ($m.UpdateOnly) { Write-Host ("       {0} file(s) changed in the mod since you installed it" -f $n) -ForegroundColor Cyan }
            else { Write-Host ("       {0} file(s) undone by a game repair or update" -f $n) -ForegroundColor Yellow }
        }
        if ($m.Description -and -not $m.Retired) { Write-Host ('       ' + $m.Description) -ForegroundColor DarkGray }
    }
    $brokenCount = @($mods | Where-Object { $_.State -eq 'broken' -and -not $_.Retired }).Count
    Write-Host ''
    Write-Host '  number = install / remove / reinstall that mod'
    Write-Host '  A = install all not-installed (skips options)    A! = same, no questions    U = remove all    Q = quit'
    Write-Host '  P = profiles (everything / online / performance / known-good / vanilla)    K = back to known-good'
    $lt = Get-LoadingThemeNow
    if ($lt) { Write-Host "  T = next loading theme (now: $($lt.Name))" -ForegroundColor Magenta }
    if ($brokenCount) { Write-Host "  F = reinstall/update the $brokenCount that need it    F! = same, no questions" -ForegroundColor Cyan }
    $choice = Read-Host 'Choice'
    if ($null -eq $choice) { break }   # input ended (piped or closed)
    $choice = $choice.Trim()
    if ($choice -match '^(q|quit|exit)$') { break }

    if ($choice -match '^\d+$') {
        $n = [int]$choice
        if ($n -lt 1 -or $n -gt $mods.Count) { Write-Host 'No mod with that number.' -ForegroundColor Yellow; continue }
        $m = $mods[$n - 1]
        if ($m.Retired) { Invoke-Safely { Remove-One $m }; continue }
        switch ($m.State) {
            'available' {
                $sibling = Get-InstalledSibling $m $mods
                if ($sibling) { Invoke-Safely { Switch-One $sibling $m } } else { Invoke-Safely { Install-One $m } }
            }
            'installed' { Invoke-Safely { Remove-One $m } }
            'broken' {
                $a = "$(Read-Host "$($m.Name) needs reinstalling. R = reinstall, X = remove it, anything else = back")".Trim()
                if ($a -match '^r$') { Invoke-Safely { Reinstall-One $m } }
                elseif ($a -match '^x$') { Invoke-Safely { Remove-One $m } }
            }
        }
    } elseif ($choice -match '^a!?$') {
        $yes = $choice -match '!'
        # skips variants, opt-ins, and anything whose other version is already in
        foreach ($m in $mods | Where-Object { $_.State -eq 'available' -and -not $_.VariantOf -and -not $_.OptIn -and -not (Get-InstalledSibling $_ $mods) }) {
            Invoke-Safely { Install-One $m -Yes:$yes }
        }
    } elseif ($choice -match '^f!?$' -and $brokenCount) {
        $yes = $choice -match '!'
        foreach ($m in $mods | Where-Object { $_.State -eq 'broken' -and -not $_.Retired }) { Invoke-Safely { Reinstall-One $m -Yes:$yes } }
    } elseif ($choice -match '^t$') {
        Invoke-Safely { Step-LoadingTheme $mods }
    } elseif ($choice -match '^p$') {
        Invoke-Safely { Select-Profile $mods }
    } elseif ($choice -match '^k!?$') {
        $kg = Get-Profiles | Where-Object name -eq 'known-good' | Select-Object -First 1
        if ($kg) { Invoke-Safely { Invoke-Profile $kg $mods -Yes:($choice -match '!') } }
        else { Write-Host 'No "known-good" profile in mods\profiles.json.' -ForegroundColor Yellow }
    } elseif ($choice -match '^u$') {
        Invoke-Safely {
            if (Confirm-YesNo 'Remove ALL installed mods and restore originals?') {
                & "$PSScriptRoot\Restore-Vanilla.ps1" -All @cfgArgs | ForEach-Object { "  $_" }
            }
        }
    } else {
        Write-Host 'Unknown choice.' -ForegroundColor Yellow
    }
}
