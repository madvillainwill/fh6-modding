<#
.SYNOPSIS
  Records Forza Horizon 6 sessions with Process Monitor and writes a report for
  each one. Capture-Crash.cmd starts it in watch mode. Process Monitor needs
  admin, so Windows asks once. Nothing in the game folder is changed; this
  only watches.

  -Watch (what Capture-Crash.cmd uses) runs until you close the window. Each
  time the game starts, recording starts, so the game's first second or two is
  missed. When the process ends, crash or quit, recording stops and you get:
      work\procmon\session_<time>_report.txt   (tools\procmon_crash_report.py)
      work\procmon\session_<time>_fh6.csv      (just the game's events)
      work\procmon\session_<time>.pml          (full recording, kept only if it crashed)
  plus one line in work\procmon\watch.log.

  Without -Watch: one session, recorded from before you launch the game (for
  when the first seconds matter), reported as work\procmon\crash_<time>_report.txt.

  A full recording covers the whole PC, roughly 1 GB every few minutes;
  normal-exit ones are deleted once the report is written.

  OFFLINE ONLY. Online, the game closed itself (exit 200) with this running,
  most likely anti-cheat reacting to Process Monitor's driver. Once was enough.
#>
param([switch]$Watch, [switch]$Elevated)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent

# --- Process Monitor needs admin. Relaunch elevated once; -Elevated stops it relaunching
# forever if elevation somehow didn't stick.
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    if ($Elevated) { throw 'Could not get admin rights; Process Monitor needs them.' }
    Write-Host 'Process Monitor needs admin rights: Windows will ask once.'
    $a = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"", '-Elevated')
    if ($Watch) { $a += '-Watch' }
    Start-Process powershell -Verb RunAs -ArgumentList $a
    return
}
$host.UI.RawUI.WindowTitle = if ($Watch) { 'FH6 crash capture (watching; close to stop)' } else { 'FH6 crash capture' }

function Pause-Exit([int]$code) { Write-Host ''; Read-Host 'Press Enter to close this window' | Out-Null; exit $code }

$game = 'forzahorizon6'
$outDir = Join-Path $root 'work\procmon'
New-Item -ItemType Directory -Force $outDir | Out-Null
$watchLog = Join-Path $outDir 'watch.log'

function Find-Procmon {
    @(
        Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Microsoft.Sysinternals.ProcessMonitor*\Procmon64.exe" -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName
        "$env:LOCALAPPDATA\Microsoft\WinGet\Links\procmon.exe"
        (Get-Command procmon64, procmon -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source)
    ) | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1
}

function Start-Recording([string]$pml) {
    Start-Process $pm -ArgumentList '/AcceptEula', '/Quiet', '/Minimized', '/BackingFile', "`"$pml`""
    # a second Procmon with /WaitForIdle returns once the first one is actually capturing
    & $pm /AcceptEula /WaitForIdle | Out-Null
}

function Stop-AndReport([string]$pml, [string]$prefix) {
    # returns the exit-code text from the report ('0xC0000005: access violation ...', or '?')
    & $pm /Terminate | Out-Null
    Start-Sleep -Seconds 2
    $csv = "$prefix.csv"
    Write-Host 'Exporting the log (can take a minute or two)...'
    Start-Process $pm -ArgumentList '/Quiet', '/Minimized', '/OpenLog', "`"$pml`"", '/SaveAs', "`"$csv`"" -Wait
    if (-not (Test-Path -LiteralPath $csv)) { throw "Export failed: $csv was not written (the raw log is $pml)." }
    $python = Get-Command python -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source
    if (-not $python) { throw "python not found; the raw log is $pml" }
    & $python -I (Join-Path $PSScriptRoot 'procmon_crash_report.py') $csv $prefix (Join-Path $root 'backups\installed') | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "The report script failed; the raw log is $pml" }
    Remove-Item -LiteralPath $csv -Force   # the full export is huge; the game's rows are in *_fh6.csv
    $line = Select-String -LiteralPath "${prefix}_report.txt" -Pattern 'exit code (0x[0-9A-F]{8}.*)$' | Select-Object -First 1
    if ($line) { $line.Matches[0].Groups[1].Value } else { '? (no exit event captured)' }
}

try {
    $pm = Find-Procmon
    if (-not $pm) { throw 'Process Monitor not found. Install it with: winget install Microsoft.Sysinternals.ProcessMonitor' }
    if (Get-Process -Name procmon, procmon64 -ErrorAction SilentlyContinue) { throw 'Process Monitor is already open. Close it, then start this again.' }

    if (-not $Watch) {
        if (Get-Process -Name $game -ErrorAction SilentlyContinue) { throw 'Forza Horizon 6 is already running. Close it, then start this again.' }
        $stamp = Get-Date -Format 'yyyy-MM-dd_HHmmss'
        $prefix = Join-Path $outDir "crash_$stamp"
        Write-Host "Starting Process Monitor (recording to $prefix.pml)..."
        Start-Recording "$prefix.pml"
        Write-Host 'Recording. Start Forza Horizon 6 (offline) and do what crashes it; recording stops when the game ends.' -ForegroundColor Cyan
        $deadline = (Get-Date).AddMinutes(15)
        while (-not (Get-Process -Name $game -ErrorAction SilentlyContinue)) {
            if ((Get-Date) -gt $deadline) { & $pm /Terminate | Out-Null; throw 'The game was not started within 15 minutes.' }
            Start-Sleep -Seconds 1
        }
        while (Get-Process -Name $game -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 1 }
        Start-Sleep -Seconds 3
        $code = Stop-AndReport "$prefix.pml" $prefix
        Write-Host "Exit: $code"
        Write-Host "Report: ${prefix}_report.txt" -ForegroundColor Green
        Pause-Exit 0
    }

    Write-Host 'Watching for Forza Horizon 6. Every session gets recorded and reported; close this window to stop.' -ForegroundColor Cyan
    Write-Host "Reports go to $outDir (one line per session in watch.log)."
    while ($true) {
        if (-not (Get-Process -Name $game -ErrorAction SilentlyContinue)) {
            Write-Host ''
            Write-Host "$(Get-Date -Format 'HH:mm:ss')  waiting for the game to start..."
            while (-not (Get-Process -Name $game -ErrorAction SilentlyContinue)) { Start-Sleep -Milliseconds 500 }
        }
        $started = Get-Date
        $stamp = $started.ToString('yyyy-MM-dd_HHmmss')
        $prefix = Join-Path $outDir "session_$stamp"
        Start-Recording "$prefix.pml"
        Write-Host "$(Get-Date -Format 'HH:mm:ss')  game started: recording (don't close this window while the game runs)" -ForegroundColor Yellow
        while (Get-Process -Name $game -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 1 }
        $secs = [int]((Get-Date) - $started).TotalSeconds
        Write-Host "$(Get-Date -Format 'HH:mm:ss')  game ended after $secs s; writing the report..."
        Start-Sleep -Seconds 3   # let exit / error-reporting events land
        try {
            $code = Stop-AndReport "$prefix.pml" $prefix
            # clean exits don't need the 1 GB recording; crashes keep it for a closer look
            $normal = $code -like '0x00000000*'
            if ($normal) { Remove-Item -LiteralPath "$prefix.pml" -Force -ErrorAction SilentlyContinue }
            $kind = if ($normal) { 'normal exit' } else { 'CRASH' }
            Add-Content -LiteralPath $watchLog -Value ("{0}  {1,6}s  {2,-11}  exit {3}  {4}_report.txt" -f $stamp, $secs, $kind, $code, (Split-Path $prefix -Leaf))
            $color = if ($normal) { 'Green' } else { 'Red' }
            Write-Host "  $kind  exit $code" -ForegroundColor $color
            Write-Host "  report: ${prefix}_report.txt"
        } catch {
            Add-Content -LiteralPath $watchLog -Value ("{0}  {1,6}s  REPORT FAILED  {2}" -f $stamp, $secs, $_.Exception.Message)
            Write-Host "  report failed: $($_.Exception.Message)" -ForegroundColor Red
            if (Get-Process -Name procmon, procmon64 -ErrorAction SilentlyContinue) { & $pm /Terminate | Out-Null }
        }
    }
}
catch {
    Write-Host "Stopped: $($_.Exception.Message)" -ForegroundColor Red
    if ($pm -and (Get-Process -Name procmon, procmon64 -ErrorAction SilentlyContinue)) { & $pm /Terminate | Out-Null }
    Pause-Exit 1
}
