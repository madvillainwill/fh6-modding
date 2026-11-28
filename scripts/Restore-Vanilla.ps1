<#
.SYNOPSIS
  Undoes what Deploy-Mod.ps1 did: every file the mod replaced gets its original back,
  every file it added is deleted. -All undoes every installed mod, newest first. A file
  that no longer matches what was deployed is left alone: a game repair or update already
  put the game's own version there, so it's vanilla again (and maybe newer than our backup).

  After an uninstall its backups are deleted, unless another installed mod still changes
  the same file. The original is back in the game folder by then, and a backup left lying
  around would quietly roll back a game update the next time some mod replaces that file
  and gets removed.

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
    # Files another still-installed mod also changed are skipped; that mod gets to sort them out.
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
            if ($f.Action -eq 'Added' -and -not (Test-GameFile $cfg $f.RelPath)) {
                # Something changed a file the mod added (a DLL rewriting its own ini, say). It still
                # isn't the game's, so there's nothing of the game's to keep: it goes.
                if ($PSCmdlet.ShouldProcess($target, 'Delete file the mod added (changed since install)')) {
                    Remove-Item -LiteralPath $target -Force
                    Write-Warning "$($f.RelPath) had changed since it was installed; removed anyway (it isn't a game file)."
                    "Removed  $($f.RelPath)"
                } else { $problems++ }
                continue
            }
            # A repair or update already swapped our copy for the game's own file.
            # Vanilla again; putting our backup over it could undo an update.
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
            } else { $problems++ }
        } elseif (Test-Path -LiteralPath $target) {
            if ($PSCmdlet.ShouldProcess($target, 'Delete file the mod added')) {
                Remove-Item -LiteralPath $target -Force
                "Removed  $($f.RelPath)"
            } else { $problems++ }
        }
    }

    if ($WhatIfPreference) { continue }
    $recPath = Join-Path $recordDir "$($rec.ModName).json"
    if ($problems -eq 0) {
        Remove-Item -LiteralPath $recPath -Force
        $remaining.Remove($rec.ModName)
        # Its backups are spent (the original is back, or the game put a newer one there),
        # unless a mod that's still installed changes the same file. Keep a spent backup and
        # some later uninstall will put a pre-update file back without telling anyone.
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
        "'$($rec.ModName)' left installed: $problems file(s) still need attention. Record kept: $recPath"
    }
}

if (-not $WhatIfPreference) {
    $unrestored = @($targets | Where-Object { $remaining.ContainsKey($_.ModName) } | Select-Object -ExpandProperty ModName)
    if ($unrestored.Count) { throw "Restore incomplete for: $($unrestored -join ', '). Check the restore log for details." }
}
