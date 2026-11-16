<#
.SYNOPSIS
  One themed loading video, start to finish: storyboard -> 4K master -> mascot FX ->
  1080p + 4K Bink. Everything lands in work\themes\<name>\; the two .bk2 files end up in
  work\themes\<name>\out\ (named like the start-screen video; copy them to the slot names).
  Takes about 1.5 h per theme on this box, so run a few in parallel.

.EXAMPLE
  .\tools\render_theme.ps1 -Name snowline, tandem
#>
param([Parameter(Mandatory)][string[]]$Name)
$ErrorActionPreference = 'Stop'
$env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
$root = Split-Path $PSScriptRoot -Parent
# -File hands 'a,b' over as one string, so split it ourselves
foreach ($n in ($Name -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ })) {
    $sb = Join-Path $root "tools\storyboards\$n.json"
    if (-not (Test-Path $sb)) { throw "no storyboard $sb (run tools\make_storyboards.py)" }
    $w = Join-Path $root "work\themes\$n"
    New-Item -ItemType Directory -Force $w | Out-Null
    $t0 = Get-Date
    "[$n] render master  $(Get-Date -Format HH:mm)"
    python -I (Join-Path $root 'tools\render_welcome.py') 'Z:\sitegfx' (Join-Path $w 'master.mp4') --storyboard $sb | Select-Object -Last 1
    if ($LASTEXITCODE) { throw "[$n] render failed" }
    "[$n] mascot fx      $(Get-Date -Format HH:mm)"
    python -I (Join-Path $root 'tools\badge_fx.py') (Join-Path $w 'master.mp4') (Join-Path $w 'fx.mp4') --base (Join-Path $root 'work\welcome\badge_base.png') --neon (Join-Path $root 'work\welcome\badge_neon.png') | Select-Object -Last 1
    if ($LASTEXITCODE) { throw "[$n] fx failed" }
    "[$n] bink           $(Get-Date -Format HH:mm)"
    & (Join-Path $root 'tools\encode_welcome.ps1') -Master (Join-Path $w 'fx.mp4') -OutDir (Join-Path $w 'out') | Format-Table -AutoSize | Out-String -Width 200
    Remove-Item (Join-Path $w 'master.mp4') -ErrorAction SilentlyContinue   # 1.6 GB of intermediate, the fx.mp4 is the keeper
    "[$n] done in {0:N0} min" -f ((Get-Date) - $t0).TotalMinutes
}
