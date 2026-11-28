<#
.SYNOPSIS
  Render and exercise all four graphical loaders against fresh dummy installs.
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\test_loaders.ps1
#>
[CmdletBinding()]
param(
    [ValidateRange(5, 600)]
    [int]$TimeoutSeconds = 90
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$runId = [guid]::NewGuid().ToString('N')
$runRoot = Join-Path $repo "work\loader-smoke\$runId"
$powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$loaders = @(
    @{ Name = 'VML'; Script = 'Install-Gui.ps1'; Keys = 'Switch:SmokeTest,Btn:BtnApply' }
    @{ Name = 'VML-Seasons'; Script = 'Install-Seasons.ps1'; Keys = 'Switch:SmokeTest,Btn:BtnApply'; Render = '-Season winter' }
    @{ Name = 'ViBECiTY'; Script = 'Install-Retro.ps1'; Keys = 'Check:SmokeTest,Btn:BtnApply,Return' }
    @{ Name = 'NiGHTDRiVE'; Script = 'Install-NightDrive.ps1'; Keys = 'Check:SmokeTest,Btn:BtnApply,Return' }
)

function Invoke-LoaderCheck($Loader, [string]$Fixture, [string]$Mode, [string]$ModeArgs) {
    $scriptPath = Join-Path $repo ("scripts\" + $Loader.Script)
    $configPath = Join-Path $Fixture 'config.psd1'
    $modsPath = Join-Path $Fixture 'mods'
    $tempPath = Join-Path $Fixture 'temp'

    $start = New-Object System.Diagnostics.ProcessStartInfo
    $start.FileName = $powershell
    $start.Arguments = "-NoProfile -NonInteractive -ExecutionPolicy Bypass -STA -File `"$scriptPath`" -ConfigPath `"$configPath`" -ModsPath `"$modsPath`" -ErrorAction Stop $ModeArgs"
    $start.WorkingDirectory = $repo
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    # The loaders use fixed temporary filenames. Keep them apart from live loaders and concurrent smoke runs.
    $start.EnvironmentVariables['TEMP'] = $tempPath
    $start.EnvironmentVariables['TMP'] = $tempPath

    $process = [System.Diagnostics.Process]::Start($start)
    $logPath = Join-Path $Fixture "$Mode.log"
    try {
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        $finished = $process.WaitForExit($TimeoutSeconds * 1000)
        if (-not $finished -and -not $process.HasExited) { $process.Kill() }
        # A child can briefly retain the redirected handles after its parent stops.
        $captured = [Threading.Tasks.Task]::WaitAll([Threading.Tasks.Task[]]@($stdout, $stderr), 2000)
        $output = if ($captured) { $stdout.Result }
        $errors = if ($captured) { $stderr.Result }
        @("Arguments: $($start.Arguments)", $output, $errors) | Set-Content -LiteralPath $logPath -Encoding UTF8
        if (-not $finished) { throw "$Mode timed out after ${TimeoutSeconds}s. See $logPath" }
        if (-not $captured -or $process.ExitCode -ne 0 -or $errors) {
            throw "$Mode failed (exit $($process.ExitCode)). See $logPath"
        }
    } finally {
        $process.Dispose()
    }
}

$failed = 0
$stock = '<smoke version="stock"/>'
$modified = '<smoke version="mod"/>'
foreach ($loader in $loaders) {
    $fixture = Join-Path $runRoot $loader.Name
    try {
        $game = Join-Path $fixture 'game'
        $gameMedia = Join-Path $game 'media'
        $mod = Join-Path $fixture 'mods\SmokeTest'
        $modMedia = Join-Path $mod 'media'
        $tempPath = Join-Path $fixture 'temp'
        New-Item -ItemType Directory -Force -Path $gameMedia, $modMedia, $tempPath | Out-Null
        $gameFile = Join-Path $gameMedia 'smoke.xml'
        Set-Content -LiteralPath (Join-Path $game 'forzahorizon6.exe') -Value 'Smoke test marker' -Encoding ASCII
        Set-Content -LiteralPath $gameFile -Value $stock -Encoding ASCII
        Set-Content -LiteralPath (Join-Path $modMedia 'smoke.xml') -Value $modified -Encoding ASCII
        Set-Content -LiteralPath (Join-Path $mod 'mod.json') -Value '{"title":"Smoke test","order":1,"category":"base"}' -Encoding ASCII
        $gameLiteral = $game.Replace("'", "''")
        "@{ GamePath = '$gameLiteral'; BackupRoot = 'backups'; SnapshotDir = 'snapshots'; GameProcess = 'vml-smoke-$runId'; Language = 'en' }" |
            Set-Content -LiteralPath (Join-Path $fixture 'config.psd1') -Encoding UTF8

        $preview = Join-Path $fixture 'preview.png'
        Invoke-LoaderCheck $loader $fixture 'render' "-SelfTestPng `"$preview`" $($loader.Render)"
        if (-not (Test-Path -LiteralPath $preview -PathType Leaf)) { throw 'The headless renderer did not produce preview.png.' }
        $png = [IO.File]::ReadAllBytes($preview)
        if ($png.Length -lt 24 -or [BitConverter]::ToString($png, 0, 8) -ne '89-50-4E-47-0D-0A-1A-0A') {
            throw 'The headless renderer produced an invalid PNG.'
        }

        Invoke-LoaderCheck $loader $fixture 'apply' "-TestKeys `"$($loader.Keys)`""
        $backup = Join-Path $fixture 'backups\vanilla\media\smoke.xml'
        $record = Join-Path $fixture 'backups\installed\SmokeTest.json'
        if ((Get-Content -LiteralPath $gameFile).Trim() -ne $modified -or
            -not (Test-Path -LiteralPath $backup -PathType Leaf) -or
            (Get-Content -LiteralPath $backup).Trim() -ne $stock -or
            -not (Test-Path -LiteralPath $record -PathType Leaf)) {
            throw 'Apply did not write the expected dummy file, backup, and install record. See apply.log.'
        }
        Write-Host "PASS  $($loader.Name) (render, apply, backup)"
    } catch {
        $failed++
        Write-Host "FAIL  $($loader.Name) - $($_.Exception.Message)"
    }
}
Write-Host "Artifacts: $runRoot"
if ($failed) { exit 1 }
exit 0
