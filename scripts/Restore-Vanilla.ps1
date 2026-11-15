<#
.SYNOPSIS
  Undoes a mod installed with Deploy-Mod.ps1: puts back the original of every file
  it replaced and deletes every file it added. -All undoes every installed mod,
  newest first. A file that no longer matches what was deployed (a game repair
  or update already put the game's own version back) is left as it is, since
  it's vanilla again.

  Once a mod is uninstalled, the backups of its replaced files are deleted unless
  another installed mod still changes the same file: the game folder holds the
  original again, and an old backup kept around would put a pre-update file back
  the next time a mod replaces that file and is removed.

.EXAMPLE
  .\scripts\Restore-Vanilla.ps1 -List
  .\scripts\Restore-Vanilla.ps1 -ModName MyMod -WhatIf
  .\scripts\Restore-Vanilla.ps1 -All
#>
[CmdletBinding(SupportsShouldProcess, DefaultParameterSetName = 'One')]
param(
    [Parameter(Mandatory, ParameterSetName = 'One')][string]$ModName,
    [Parameter(Mandatory, ParameterSetName = 'All')][switch]$All,
    [Parameter(Mandatory, ParameterSetName = 'List')][switch]$List,
    [string]$ConfigPath
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\FH6.Common.ps1"
$cfg = Get-FH6Config $ConfigPath
$recordDir = Get-InstallRecordDir $cfg
$records = @(Get-InstallRecords $cfg)

if ($List) {
    if ($records.Count -eq 0) { 'No mods installed.'; return }
    $records | Select-Object ModName, InstalledAt, @{n = 'Files'; e = { $_.Files.Count } }, Source | Format-Table -AutoSize | Out-String -Width 250
    return
}

Assert-GameNotRunning $cfg
$vanillaRoot = Join-Path $cfg.BackupRoot 'vanilla'

if ($All) { $targets = @($records | Sort-Object InstalledAt -Descending) }
else {
    $targets = @($records | Where-Object ModName -eq $ModName)
    if ($targets.Count -eq 0) { throw "No install record for '$ModName'. Use -List to see installed mods." }
}

$remaining = @{}   # mods whose install record still exists
foreach ($r in $records) { $remaining[$r.ModName] = $true }

foreach ($rec in $targets) {
    # Files another still-installed mod also touched: leave those for that mod.
    $others = @{}
    foreach ($r in $records) {
        if ($r.ModName -ne $rec.ModName -and -not ($All -and $targets.ModName -contains $r.ModName)) {
            foreach ($f in $r.Files) { $others[$f.RelPath] = $r.ModName }
        }
    }

    "== $($rec.ModName) =="
    $problems = 0
    foreach ($f in $rec.Files) {
        $target = Join-Path $cfg.GamePath $f.RelPath
        if ($others.ContainsKey($f.RelPath)) {
            Write-Warning "Skipping $($f.RelPath): also changed by '$($others[$f.RelPath])'."
            $problems++; continue
        }
        if ((Test-Path -LiteralPath $target) -and ((Get-FileSha256 $target) -ne $f.DeployedSHA256)) {
            # A game repair or update already replaced the mod's copy with the
            # game's own file, so this path is vanilla again. Leave it as is.
            "Kept     $($f.RelPath) (the game already put its own version back)"
            continue
        }
        if (-not (Test-Path -LiteralPath $target) -and $f.Action -eq 'Added') {
            "Gone     $($f.RelPath) (already removed)"
            continue
        }
        if ($f.Action -eq 'Replaced') {
            $backup = Join-Path $vanillaRoot $f.RelPath
            if (-not (Test-Path -LiteralPath $backup)) {
                Write-Warning "No backup for $($f.RelPath); cannot restore it."
                $problems++; continue
            }
            if ($PSCmdlet.ShouldProcess($target, 'Restore original')) {
                Copy-Item -LiteralPath $backup -Destination $target -Force
                "Restored $($f.RelPath)"
            }
        } else {
            if ((Test-Path -LiteralPath $target) -and $PSCmdlet.ShouldProcess($target, 'Delete file the mod added')) {
                Remove-Item -LiteralPath $target -Force
                "Removed  $($f.RelPath)"
            }
        }
    }

    if ($WhatIfPreference) { continue }
    $recPath = Join-Path $recordDir "$($rec.ModName).json"
    if ($problems -eq 0) {
        Remove-Item -LiteralPath $recPath -Force
        $remaining.Remove($rec.ModName)
        # Its backups are spent (the original is back in the game folder, or the game put its
        # own newer version there) unless a mod that is still installed changes the same file.
        $stillUsed = @{}
        foreach ($r in $records) { if ($remaining.ContainsKey($r.ModName)) { foreach ($f in $r.Files) { $stillUsed[$f.RelPath] = $true } } }
        foreach ($f in $rec.Files) {
            $backup = Join-Path $vanillaRoot $f.RelPath
            if (-not $stillUsed.ContainsKey($f.RelPath) -and (Test-Path -LiteralPath $backup)) {
                Remove-Item -LiteralPath $backup -Force
            }
        }
        "Uninstalled '$($rec.ModName)'."
    } else {
        "'$($rec.ModName)' left installed: $problems file(s) need attention (see warnings). Record kept: $recPath"
    }
}
