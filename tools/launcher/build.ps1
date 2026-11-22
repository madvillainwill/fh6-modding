# Builds VML.exe, VML-Drift.exe, VML-Retro.exe and VML-Throwback.exe (repo root) from Launcher.cs with Windows' own C# compiler. The icon is the bunny from
# tools/make_installer_icon.py (run that first if vibecheck.ico is missing); this script no longer draws one.
# The exe is local only (gitignored). powershell -File tools\launcher\build.ps1
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$root = Split-Path (Split-Path $here -Parent) -Parent
$ico = Join-Path $here 'vibecheck.ico'
if (-not (Test-Path -LiteralPath $ico)) { & python -I (Join-Path (Split-Path $here -Parent) 'make_installer_icon.py') }
$png = Join-Path $here 'vibecheck_256.png'
$csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
# VML.exe opens the normal window, the others the extra looks (same source, one switch each)
foreach ($b in @(@('VML.exe', ''), @('VML-Drift.exe', '/define:DRIFT'), @('VML-Retro.exe', '/define:RETRO'), @('VML-Throwback.exe', '/define:THROWBACK'))) {
    # VML-Drift.exe wears the pixel sunset drift icon (tools/make_drift_icon.py) when it's there
    $useIco = if ($b[0] -eq 'VML-Drift.exe' -and (Test-Path -LiteralPath (Join-Path $here 'vibecheck_drift.ico'))) { Join-Path $here 'vibecheck_drift.ico' } else { $ico }
    $flags = @('/nologo', '/target:winexe', '/reference:System.Windows.Forms.dll', '/optimize+', "/win32icon:$useIco", "/out:$(Join-Path $root $b[0])")
    if ($b[1]) { $flags += $b[1] }
    & $csc @flags (Join-Path $here 'Launcher.cs')
    if ($LASTEXITCODE) { throw "csc failed on $($b[0]) ($LASTEXITCODE)" }
    "Built $(Join-Path $root $b[0])"
}
