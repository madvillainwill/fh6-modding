<#
.SYNOPSIS
  Pictures for the Looks dropdown: renders every loader window headless (its own -SelfTestPng, read-only) and
  shrinks each to a 440 px wide JPEG in scripts\looks\<name>.jpg. Hovering a look in the VML window pops the picture
  out. Rerun after a look changes. Needs ffmpeg on the PATH.
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File tools\make_look_thumbs.ps1
  powershell -NoProfile -ExecutionPolicy Bypass -File tools\make_look_thumbs.ps1 -Only Rally,Moto
#>
param(
    [string]$ConfigPath,          # defaults to the dummy test config if it's there, else the repo's own (read-only either way)
    [string[]]$Only
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if (-not $ConfigPath) {
    $dummy = Join-Path $root 'work\_test\gui\cfg.psd1'
    $ConfigPath = if (Test-Path -LiteralPath $dummy) { $dummy } else { Join-Path $root 'fh6.config.psd1' }
}
$out = Join-Path $root 'scripts\looks'
New-Item -ItemType Directory -Force $out | Out-Null
$tmp = Join-Path $env:TEMP ('vibecheck_thumbs_' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force $tmp | Out-Null
$looks = Get-ChildItem -LiteralPath (Join-Path $root 'scripts') -Filter 'Install-*.ps1' | Where-Object { $_.BaseName -ne 'Install-Gui' } | ForEach-Object { $_.BaseName.Substring(8) }
if ($Only) { $looks = @($looks | Where-Object { $Only -contains $_ }) }
$ok = 0
foreach ($n in $looks) {
    $png = Join-Path $tmp "$n.png"
    $r = & powershell -NoProfile -ExecutionPolicy Bypass -STA -File (Join-Path $root "scripts\Install-$n.ps1") -ConfigPath $ConfigPath -SelfTestPng $png 2>&1 | Select-Object -Last 1
    if (-not (Test-Path -LiteralPath $png)) { "FAILED $n : $r"; continue }
    $jpg = Join-Path $out ($n.ToLower() + '.jpg')
    & ffmpeg -v error -y -i $png -vf 'scale=440:-2:flags=lanczos' -q:v 3 $jpg
    if ($LASTEXITCODE -eq 0) { "made $jpg"; $ok++ } else { "FAILED $n (ffmpeg)" }
}
Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
"$ok of $(@($looks).Count) looks"
