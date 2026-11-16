<#
.SYNOPSIS
  Light, online-safe session watcher: waits for one Forza Horizon 6 session to
  start and end, then writes work\procmon\light_<time>.txt with what Windows
  and FastStartup logged.

  It never opens a handle to the game or loads a driver. Process Monitor does
  load one, and the game closed itself online with it running. This only
  checks whether the process exists, once a second, which is about as
  unremarkable as watching gets.

  Collected after the game ends: session start/end/duration, Application-log
  errors and Windows Error Reporting entries from the session (the game's,
  GamingServices', anyone else's), FastStartup's log for the session (videos
  opened, with seconds since launch), and the installed mods.

  powershell -File tools\watch_game.ps1 [-TimeoutMinutes 240]
#>
param([int]$TimeoutMinutes = 240)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
. "$root\scripts\FH6.Common.ps1"
$cfg = Get-FH6Config
$name = $cfg.GameProcess
$outDir = Join-Path $root 'work\procmon'
New-Item -ItemType Directory -Force $outDir | Out-Null

$deadline = (Get-Date).AddMinutes($TimeoutMinutes)
while (-not (Get-Process -Name $name -ErrorAction SilentlyContinue)) {
    if ((Get-Date) -gt $deadline) { "No game session started within $TimeoutMinutes minutes."; exit 0 }
    Start-Sleep -Seconds 1
}
$start = Get-Date
while (Get-Process -Name $name -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 1 }
$end = Get-Date
Start-Sleep -Seconds 15   # give Windows Error Reporting time to write its entries

$out = New-Object System.Collections.Generic.List[string]
$out.Add("FH6 session $($start.ToString('yyyy-MM-dd HH:mm:ss')) -> $($end.ToString('HH:mm:ss'))  ($([int]($end - $start).TotalSeconds) s)")
$out.Add('')
$out.Add('== Windows Application log (errors / error reporting) during the session')
$ev = @(Get-WinEvent -FilterHashtable @{ LogName = 'Application'; StartTime = $start.AddSeconds(-5); EndTime = (Get-Date) } -ErrorAction SilentlyContinue |
    Where-Object { $_.LevelDisplayName -in 'Error', 'Critical' -or $_.ProviderName -eq 'Windows Error Reporting' })
if ($ev) { foreach ($e in $ev | Sort-Object TimeCreated) { $out.Add(("  {0}  {1} ({2}): {3}" -f $e.TimeCreated.ToString('HH:mm:ss'), $e.ProviderName, $e.Id, (($e.Message -split "`r?`n" | Where-Object { $_.Trim() } | Select-Object -First 6) -join ' | '))) } }
else { $out.Add('  none: Windows saw no crash (a self-exit, a quit, or a crash the game handled itself)') }

$out.Add('')
$out.Add('== FastStartup log for this session (seconds since launch)')
$log = Join-Path $cfg.GamePath 'fastboot.log'
if (Test-Path -LiteralPath $log) {
    $lines = Get-Content -LiteralPath $log
    # the log can hold several launches; this session starts at the last 'worker start'
    $i = ($lines | Select-String 'worker start' | Select-Object -Last 1).LineNumber
    if ($i) {
        $sess = $lines[($i - 1)..($lines.Count - 1)]
        foreach ($l in $sess | Where-Object { $_ -match 'BinkOpen|BinkClose|intro file' }) { $out.Add("  $l") }
        $out.Add("  last line: $($sess[-1])")
    }
} else { $out.Add('  no fastboot.log (FastStartup not installed)') }

$out.Add('')
$out.Add('== Installed mods')
foreach ($r in Get-InstallRecords $cfg) { $out.Add(("  {0,-26} {1,4} files  {2}" -f $r.ModName, @($r.Files).Count, ([string]$r.InstalledAt).Substring(0, 16))) }

$file = Join-Path $outDir ("light_{0}.txt" -f $start.ToString('yyyy-MM-dd_HHmmss'))
$out | Set-Content -LiteralPath $file -Encoding UTF8
"REPORT: $file"
$out
