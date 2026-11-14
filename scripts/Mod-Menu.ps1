<#
.SYNOPSIS
  Interactive menu to install or remove the mods in .\mods. Started by
  double-clicking Install-Mods.cmd. Every install shows a preview first and
  asks for confirmation; installs and removals go through Deploy-Mod.ps1 and
  Restore-Vanilla.ps1, so originals are backed up and every change can be undone.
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
    $installed = @{}
    foreach ($r in Get-InstallRecords $cfg) { $installed[$r.ModName] = $r }
    Get-ChildItem -LiteralPath $ModsPath -Directory | Sort-Object Name | ForEach-Object {
        $desc = ''
        $readme = Join-Path $_.FullName 'README.md'
        if (Test-Path -LiteralPath $readme) {
            $desc = Get-Content -LiteralPath $readme | Where-Object { $_.Trim() -and $_ -notmatch '^#' } | Select-Object -First 1
        }
        [pscustomobject]@{
            Name        = $_.Name
            Path        = $_.FullName
            Installed   = $installed.ContainsKey($_.Name)
            Description = $desc
            HasDll      = [bool](Get-ChildItem -LiteralPath $_.FullName -Recurse -File -ErrorAction SilentlyContinue |
                                 Where-Object { $_.Extension -in '.dll', '.asi', '.exe' })
        }
    }
}

function Confirm-YesNo([string]$Question) {
    $a = Read-Host "$Question [y/N]"
    return ($a -match '^(y|yes)$')
}

function Install-One($mod) {
    Write-Host ''
    Write-Host "== Install $($mod.Name) ==" -ForegroundColor Cyan
    if ($mod.HasDll) {
        Write-Host 'This mod contains code (a DLL) that runs inside the game.' -ForegroundColor Yellow
        Write-Host 'Only play OFFLINE / single player with it installed (online uses anti-cheat).' -ForegroundColor Yellow
    }
    Write-Host 'Preview (nothing is changed yet):'
    & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $mod.Path -WhatIf @cfgArgs 2>&1 |
        ForEach-Object { "$_" } | Where-Object { $_ -notmatch 'Create Directory' } |
        ForEach-Object { '  ' + ($_ -replace '^What if: Performing the operation ', '') }
    if (-not (Confirm-YesNo "Install $($mod.Name)?")) { Write-Host 'Skipped.'; return }
    & "$PSScriptRoot\Deploy-Mod.ps1" -ModPath $mod.Path @cfgArgs | ForEach-Object { "  $_" }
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
        $state = if ($m.Installed) { '[installed]' } else { '[ -- ]     ' }
        $color = if ($m.Installed) { 'Green' } else { 'Gray' }
        Write-Host ('  {0}) {1} {2}' -f ($i + 1), $state, $m.Name) -ForegroundColor $color
        if ($m.Description) { Write-Host ('       ' + $m.Description) -ForegroundColor DarkGray }
    }
    Write-Host ''
    Write-Host '  number = install / remove that mod'
    Write-Host '  A = install all not-installed    U = remove all installed    Q = quit'
    $choice = (Read-Host 'Choice').Trim()
    if ($null -eq $choice -or $choice -match '^(q|quit|exit)$') { break }

    if ($choice -match '^\d+$') {
        $n = [int]$choice
        if ($n -lt 1 -or $n -gt $mods.Count) { Write-Host 'No mod with that number.' -ForegroundColor Yellow; continue }
        $m = $mods[$n - 1]
        Invoke-Safely { if ($m.Installed) { Remove-One $m } else { Install-One $m } }
    } elseif ($choice -match '^a$') {
        foreach ($m in $mods | Where-Object { -not $_.Installed }) { Invoke-Safely { Install-One $m } }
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
