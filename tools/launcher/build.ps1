# Builds VML.exe (the trainer), VML-Seasons.exe, VML-ViBECiTY.exe and VML-NiGHTDRiVE.exe (repo root) from Launcher.cs with Windows' own C# compiler. The icons come
# from tools/make_installer_icon.py, make_drift_icon.py and make_loader_icons.py (tracked .ico files); this script doesn't draw any.
# The exe is local only (gitignored). powershell -File tools\launcher\build.ps1
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$root = Split-Path (Split-Path $here -Parent) -Parent
$ico = Join-Path $here 'vibecheck.ico'
if (-not (Test-Path -LiteralPath $ico)) { & python -I (Join-Path (Split-Path $here -Parent) 'make_installer_icon.py') }
$png = Join-Path $here 'vibecheck_256.png'
$csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
# VML.exe opens the normal window, the others the extra looks (same source, one switch each)
# each wears its own icon: the bunny (VML), the pixel sunset drift (tools/make_drift_icon.py), the night boulevard and
# the mountain road (tools/make_loader_icons.py); the bunny stands in if one is missing
foreach ($b in @(@('VML.exe', '', 'vibecheck_drift.ico'), @('VML-Seasons.exe', '/define:SEASONS', 'vibecheck.ico'), @('VML-ViBECiTY.exe', '/define:RETRO', 'vibecheck_retro.ico'), @('VML-NiGHTDRiVE.exe', '/define:NIGHTDRIVE', 'vibecheck_nightdrive.ico'))) {
    $useIco = Join-Path $here $b[2]
    if (-not (Test-Path -LiteralPath $useIco)) { $useIco = $ico }
    $flags = @('/nologo', '/target:winexe', '/reference:System.Windows.Forms.dll', '/optimize+', "/win32icon:$useIco", "/out:$(Join-Path $root $b[0])")
    if ($b[1]) { $flags += $b[1] }
    & $csc @flags (Join-Path $here 'Launcher.cs')
    if ($LASTEXITCODE) { throw "csc failed on $($b[0]) ($LASTEXITCODE)" }
    "Built $(Join-Path $root $b[0])"
}
