<#
.SYNOPSIS
  Records one game session with Process Monitor and writes a crash report.
  Started by double-clicking Capture-Crash.cmd. Needs admin (Process Monitor does);
  Windows asks once. Changes nothing in the game folder: it only watches.

  1. Starts Process Monitor (minimized) recording to work\procmon\crash_<time>.pml
  2. Waits for you to start Forza Horizon 6 and do whatever crashes it
  3. When the game process ends (crash or quit), stops recording by itself
  4. Exports the log, keeps only the game's events, and writes
     work\procmon\crash_<time>_report.txt (tools\procmon_crash_report.py)
  Offline only, like every test here.
#>
param([switch]$Elevated)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent

# --- admin (Process Monitor needs it); relaunch elevated once
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    if ($Elevated) { throw 'Could not get admin rights; Process Monitor needs them.' }
    Write-Host 'Process Monitor needs admin rights: Windows will ask once.'
    Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"", '-Elevated'
    return
}

function Pause-Exit([int]$code) { Write-Host ''; Read-Host 'Press Enter to close this window' | Out-Null; exit $code }

try {
    # --- find Process Monitor (winget install)
    $pm = @(
        Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Microsoft.Sysinternals.ProcessMonitor*\Procmon64.exe" -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName
        "$env:LOCALAPPDATA\Microsoft\WinGet\Links\procmon.exe"
        (Get-Command procmon64, procmon -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source)
    ) | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1
    if (-not $pm) { throw 'Process Monitor not found. Install it with: winget install Microsoft.Sysinternals.ProcessMonitor' }

    $game = 'forzahorizon6'
    if (Get-Process -Name $game -ErrorAction SilentlyContinue) { throw 'Forza Horizon 6 is already running. Close it, then start this again.' }
    if (Get-Process -Name procmon, procmon64 -ErrorAction SilentlyContinue) { throw 'Process Monitor is already open. Close it, then start this again.' }

    $outDir = Join-Path $root 'work\procmon'
    New-Item -ItemType Directory -Force $outDir | Out-Null
    $stamp = Get-Date -Format 'yyyy-MM-dd_HHmmss'
    $pml = Join-Path $outDir "crash_$stamp.pml"
    $csv = Join-Path $outDir "crash_$stamp.csv"
    $prefix = Join-Path $outDir "crash_$stamp"

    Write-Host "Starting Process Monitor (recording to $pml)..."
    Start-Process $pm -ArgumentList '/AcceptEula', '/Quiet', '/Minimized', '/BackingFile', "`"$pml`""
    & $pm /AcceptEula /WaitForIdle | Out-Null

    Write-Host ''
    Write-Host 'Recording. Now:' -ForegroundColor Cyan
    Write-Host '  1. Start Forza Horizon 6 (offline, as usual).'
    Write-Host '  2. Do what crashed it (e.g. Accessibility / Options on the start screen).'
    Write-Host '  3. When it crashes, just come back here: recording stops by itself.'
    Write-Host '     (No crash? Quit the game normally; that ends the recording too.)'
    Write-Host ''
    Write-Host 'Waiting for the game to start (up to 15 minutes)...'
    $deadline = (Get-Date).AddMinutes(15)
    while (-not (Get-Process -Name $game -ErrorAction SilentlyContinue)) {
        if ((Get-Date) -gt $deadline) { throw 'The game was not started within 15 minutes.' }
        Start-Sleep -Seconds 1
    }
    $started = Get-Date
    Write-Host "Game started at $($started.ToString('HH:mm:ss')). Waiting for it to end..."
    while (Get-Process -Name $game -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 1 }
    $ended = Get-Date
    Write-Host ("Game ended at {0} after {1:N0} s. Stopping the recording..." -f $ended.ToString('HH:mm:ss'), ($ended - $started).TotalSeconds)
    Start-Sleep -Seconds 3   # let Windows Error Reporting / exit events land
}
catch {
    Write-Host "Stopped: $($_.Exception.Message)" -ForegroundColor Red
    if ($pm -and (Get-Process -Name procmon, procmon64 -ErrorAction SilentlyContinue)) { & $pm /Terminate | Out-Null }
    Pause-Exit 1
}

try {
    & $pm /Terminate | Out-Null
    Start-Sleep -Seconds 2
    Write-Host 'Exporting the log (this can take a minute)...'
    Start-Process $pm -ArgumentList '/Quiet', '/Minimized', '/OpenLog', "`"$pml`"", '/SaveAs', "`"$csv`"" -Wait
    if (-not (Test-Path -LiteralPath $csv)) { throw "Export failed: $csv was not written." }

    $python = (Get-Command python -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source)
    if (-not $python) { throw "python not found; the raw log is $pml" }
    & $python -I (Join-Path $PSScriptRoot 'procmon_crash_report.py') $csv $prefix (Join-Path $root 'backups\installed')
    if ($LASTEXITCODE -ne 0) { throw 'The report script failed (see above).' }
    Remove-Item -LiteralPath $csv -Force   # the full export is huge; the game's rows are in *_fh6.csv
    Write-Host ''
    Write-Host "Report: ${prefix}_report.txt" -ForegroundColor Green
    Write-Host "Raw log (open in Process Monitor): $pml"
    Write-Host 'Crash captured.'
    Pause-Exit 0
}
catch {
    Write-Host "Stopped: $($_.Exception.Message)" -ForegroundColor Red
    Pause-Exit 1
}
