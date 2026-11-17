<#
  Copies vibecheckGPS (web page + map tiles) into SimHub's web folder, so SimHub serves it itself:
      http://127.0.0.1:8888/vibecheckgps/          (overlay: add ?bare=1)
  No vibecheckGPS server and no telemetry forwarding needed: the page reads the car from SimHub's own
  /api/getgamedata (SimHub must have FH6 telemetry, which it does when the game sends to it or Moza forwards to it).
  SimHub lives in Program Files, so this asks for admin once. Rerun after rebuilding tiles or updating the page.

  powershell -File gps\Install-SimHub.ps1 [-SimHub "C:\Program Files (x86)\SimHub"]
#>
param([string]$SimHub = '')
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
if (-not $SimHub) {
    foreach ($c in @("${env:ProgramFiles(x86)}\SimHub", "$env:ProgramFiles\SimHub")) {
        if (Test-Path -LiteralPath (Join-Path $c 'SimHubWPF.exe')) { $SimHub = $c; break }
    }
}
if (-not $SimHub -or -not (Test-Path -LiteralPath (Join-Path $SimHub 'Web'))) {
    throw "Couldn't find SimHub's Web folder. Pass -SimHub with SimHub's install folder."
}
if (-not (Test-Path -LiteralPath (Join-Path $here 'tiles\tiles.json'))) {
    throw "No map tiles yet: run  python -I gps\make_gps_tiles.py  first."
}
$dst = Join-Path $SimHub 'Web\vibecheckgps'
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) {
    Write-Host "SimHub is in Program Files: asking for admin to copy into $dst ..."
    $p = Start-Process powershell -Verb RunAs -Wait -PassThru -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"", '-SimHub', "`"$SimHub`"")
    exit $p.ExitCode
}
robocopy (Join-Path $here 'web') $dst /E /NFL /NDL /NJH /NJS /NP | Out-Null
robocopy (Join-Path $here 'tiles') (Join-Path $dst 'tiles') /E /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "copy failed (robocopy $LASTEXITCODE)" }
Write-Host "Installed to $dst"
Write-Host "Open: http://127.0.0.1:8888/vibecheckgps/   (overlay: http://127.0.0.1:8888/vibecheckgps/?bare=1)"
Start-Sleep -Seconds 3
