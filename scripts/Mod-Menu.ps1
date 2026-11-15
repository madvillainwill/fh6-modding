<#
.SYNOPSIS
  Interactive menu to install or remove the mods in .\mods. Started by
  double-clicking Install-Mods.cmd. Every install shows a preview first and
  asks for confirmation; installs and removals go through Deploy-Mod.ps1 and
  Restore-Vanilla.ps1, so originals are backed up and every change can be undone.
  Installed mods are checked against the game folder each time the menu is
  shown, so a mod a game repair or update undid shows as "needs reinstall".
#>
[CmdletBinding()]
param(
    [string]$ConfigPath,
    [string]$ModsPath
)
$ErrorActionPreference = 'Stop'
# $PSScriptRoot is empty inside param() defaults in Windows PowerShell 5.1, so set this here.
if (-not $ModsPath) { $ModsPath = Join-Path (Split-Path $PSScriptRoot -Parent) 'mods' }
. "$PSScriptRoot\FH6.Common.ps1"
$cfg = Get-FH6Config $ConfigPath
$cfgArgs = @{}
if ($ConfigPath) { $cfgArgs.ConfigPath = $ConfigPath }

function Get-ModList {
    $records = @{}
    foreach ($r in Get-InstallRecords $cfg) { $records[$r.ModName] = $r }
    Get-ChildItem -LiteralPath $ModsPath -Directory | Where-Object {
        # a mod folder still being prepared (nothing deployable yet) is not listed
        $records.ContainsKey($_.Name) -or
        @(Get-ModFiles $_.FullName).Count -gt 0
    } | ForEach-Object {
        # mods\<Name>\mod.json: { "order": 10 } sets install order (lower first).
        # { "variantOf": "OtherMod" } marks an alternative version of OtherMod: only one of them can be
        # installed, "A" skips variants, and picking one while the other is installed offers to switch.
        # { "optIn": true } marks a mod "A" never installs (third-party or experimental; pick it by number).
        $order = 1000
        $variantOf = $null
        $optIn = $false
        $meta = Join-Path $_.FullName 'mod.json'
        if (Test-Path -LiteralPath $meta) {
            try {
                $j = Get-Content -LiteralPath $meta -Raw | ConvertFrom-Json
                if ($null -ne $j.order) { $order = [int]$j.order }
                if ($j.variantOf) { $variantOf = [string]$j.variantOf }
                if ($j.optIn) { $optIn = [bool]$j.optIn }
            } catch { }
        }
        $desc = ''
        $readme = Join-Path $_.FullName 'README.md'
        if (Test-Path -LiteralPath $readme) {
            $desc = Get-Content -LiteralPath $readme -Encoding UTF8 | Where-Object { $_.Trim() -and $_ -notmatch '^#' } | Select-Object -First 1
        }
        $rec = $records[$_.Name]
        $health = if ($rec) { Get-ModHealth $cfg $rec } else { $null }
        $state = if (-not $rec) { 'available' } elseif ($health.Ok) { 'installed' } else { 'broken' }
        [pscustomobject]@{
            Order       = $order
            Name        = $_.Name
            VariantOf   = $variantOf
            OptIn       = $optIn
            Group       = $(if ($variantOf) { $variantOf } else { $_.Name })
            Path        = $_.FullName
            State       = $state
            Problems    = $(if ($health) { $health.Problems } else { @() })
            UpdateOnly  = $(if ($health) { [bool]$health.UpdateOnly } else { $false })
            Description = $desc
            HasDll      = [bool](Get-ChildItem -LiteralPath $_.FullName -Recurse -File -ErrorAction SilentlyContinue |
                                 Where-Object { $_.Extension -in '.dll', '.asi', '.exe' })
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

function Install-One($mod) {
    Write-Host ''
    Write-Host "== Install $($mod.Name) ==" -ForegroundColor Cyan
    if ($mod.HasDll) {
        Write-Host 'This mod contains code (a DLL) that runs inside the game.' -ForegroundColor Yellow
        Write-Host 'Only play OFFLINE / single player with it installed (online uses anti-cheat).' -ForegroundColor Yellow
    }
    Show-Preview $mod
    if (-not (Confirm-YesNo "Install $($mod.Name)?")) { Write-Host 'Skipped.'; return }
    & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $mod.Path @cfgArgs | ForEach-Object { "  $_" }
}

function Reinstall-One($mod) {
    Write-Host ''
    if ($mod.UpdateOnly) {
        Write-Host "== Update $($mod.Name) ==" -ForegroundColor Cyan
        Write-Host 'A newer build of this mod is ready:'
        foreach ($p in $mod.Problems) { Write-Host ("  {0,-8} {1}" -f $p.Issue, $p.RelPath) -ForegroundColor Cyan }
        Write-Host "Your game's original backups are kept; only the mod's own files are swapped for the new ones."
    } else {
        Write-Host "== Reinstall $($mod.Name) ==" -ForegroundColor Cyan
        Write-Host 'A game repair or update undid part of this mod, or a newer build is ready:'
        foreach ($p in $mod.Problems) { Write-Host ("  {0,-8} {1}" -f $p.Issue, $p.RelPath) -ForegroundColor Yellow }
        Write-Host "Files the game changed are treated as its new originals and backed up again before the mod's copy goes back in."
    }
    Show-Preview $mod -Reinstall
    if (-not (Confirm-YesNo "Reinstall $($mod.Name)?")) { Write-Host 'Skipped.'; return }
    & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $mod.Path -Reinstall @cfgArgs | ForEach-Object { "  $_" }
}

function Get-InstalledSibling($mod, $mods) {
    # another version of the same mod (base or variant) that is installed, if any
    $mods | Where-Object { $_.Group -eq $mod.Group -and $_.Name -ne $mod.Name -and $_.State -ne 'available' } | Select-Object -First 1
}

function Switch-One($from, $to) {
    Write-Host ''
    Write-Host "== Switch $($from.Name) -> $($to.Name) ==" -ForegroundColor Cyan
    if ($to.Description) { Write-Host "  $($to.Description)" -ForegroundColor DarkGray }
    Write-Host "These are two versions of the same mod; only one can be installed. $($from.Name) is removed (originals restored), then $($to.Name) is installed."
    if (-not (Confirm-YesNo "Switch to $($to.Name)?")) { Write-Host 'Skipped.'; return }
    & "$PSScriptRoot\Restore-Vanilla.ps1" -ModName $from.Name @cfgArgs | ForEach-Object { "  $_" }
    & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $to.Path @cfgArgs | ForEach-Object { "  $_" }
}

function Remove-One($mod) {
    Write-Host ''
    Write-Host "== Remove $($mod.Name) ==" -ForegroundColor Cyan
    if (-not (Confirm-YesNo "Remove $($mod.Name) and restore the original files?")) { Write-Host 'Skipped.'; return }
    & "$PSScriptRoot\Restore-Vanilla.ps1" -ModName $mod.Name @cfgArgs | ForEach-Object { "  $_" }
}

function Invoke-Safely([scriptblock]$Action) {
    try { & $Action }
    catch { Write-Host ''; Write-Host "Stopped: $($_.Exception.Message)" -ForegroundColor Red }
}

while ($true) {
    $mods = @(Get-ModList)
    $running = [bool](Get-Process -Name $cfg.GameProcess -ErrorAction SilentlyContinue)
    Write-Host ''
    Write-Host '=========== FH6 mods ===========' -ForegroundColor Cyan
    Write-Host "Game folder: $($cfg.GamePath)"
    if ($running) { Write-Host 'Forza Horizon 6 is running. Close it before installing or removing mods.' -ForegroundColor Yellow }
    Write-Host ''
    for ($i = 0; $i -lt $mods.Count; $i++) {
        $m = $mods[$i]
        switch ($m.State) {
            'installed' { $label = '[installed]      '; $color = 'Green' }
            'broken'    { if ($m.UpdateOnly) { $label = '[update ready]   '; $color = 'Cyan' } else { $label = '[needs reinstall]'; $color = 'Yellow' } }
            default     { $label = '[ -- ]           '; $color = 'Gray' }
        }
        $suffix = if ($m.VariantOf) { "   (option for $($m.VariantOf))" } else { '' }
        if ($m.OptIn) { $suffix += '   (opt-in)' }
        Write-Host ('  {0}) {1} {2}{3}' -f ($i + 1), $label, $m.Name, $suffix) -ForegroundColor $color
        $sibling = if ($m.State -eq 'available') { Get-InstalledSibling $m $mods } else { $null }
        if ($sibling) {
            Write-Host ("       alternative to {0} (installed): pick it to switch" -f $sibling.Name) -ForegroundColor DarkGray
        } elseif ($m.State -eq 'broken') {
            $n = @($m.Problems).Count
            if ($m.UpdateOnly) { Write-Host ("       {0} file(s) changed in the mod since you installed it" -f $n) -ForegroundColor Cyan }
            else { Write-Host ("       {0} file(s) undone by a game repair or update" -f $n) -ForegroundColor Yellow }
        } elseif ($m.Description) {
            Write-Host ('       ' + $m.Description) -ForegroundColor DarkGray
        }
    }
    $brokenCount = @($mods | Where-Object State -eq 'broken').Count
    Write-Host ''
    Write-Host '  number = install / remove / reinstall that mod'
    $fix = if ($brokenCount) { "    F = reinstall/update all that need it ($brokenCount)" } else { '' }
    Write-Host "  A = install all not-installed (top to bottom; skips options and opt-in)    U = remove all installed$fix    Q = quit"
    $choice = (Read-Host 'Choice').Trim()
    if ($null -eq $choice -or $choice -match '^(q|quit|exit)$') { break }

    if ($choice -match '^\d+$') {
        $n = [int]$choice
        if ($n -lt 1 -or $n -gt $mods.Count) { Write-Host 'No mod with that number.' -ForegroundColor Yellow; continue }
        $m = $mods[$n - 1]
        switch ($m.State) {
            'available' {
                $sibling = Get-InstalledSibling $m $mods
                if ($sibling) { Invoke-Safely { Switch-One $sibling $m } } else { Invoke-Safely { Install-One $m } }
            }
            'installed' { Invoke-Safely { Remove-One $m } }
            'broken' {
                $a = (Read-Host "$($m.Name) needs reinstalling. R = reinstall, X = remove it, anything else = back").Trim()
                if ($a -match '^r$') { Invoke-Safely { Reinstall-One $m } }
                elseif ($a -match '^x$') { Invoke-Safely { Remove-One $m } }
            }
        }
    } elseif ($choice -match '^a$') {
        # variants are opt-in, and a mod whose other version is installed is skipped
        foreach ($m in $mods | Where-Object { $_.State -eq 'available' -and -not $_.VariantOf -and -not $_.OptIn -and -not (Get-InstalledSibling $_ $mods) }) {
            Invoke-Safely { Install-One $m }
        }
    } elseif ($choice -match '^f$' -and $brokenCount) {
        foreach ($m in $mods | Where-Object State -eq 'broken') { Invoke-Safely { Reinstall-One $m } }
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
