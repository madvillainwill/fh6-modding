<#
.SYNOPSIS
  Copies a mod into the game folder. The mod folder must mirror the game's
  Content layout (e.g. mods\MyMod\media\cars\foo.zip -> Content\media\cars\foo.zip).
  Before any game file is overwritten, the original is copied to
  backups\vanilla\<same path> (only the first time, so it stays the true original).
  An install record is written so Restore-Vanilla.ps1 can undo it exactly.

  -Reinstall re-applies an installed mod after a game repair or update put some
  of its files back. Files still as deployed are left alone. A replaced file the
  game has changed since is treated as the game's new original: it becomes the
  new backup before the mod's copy goes back in. A file the mod no longer has
  (a newer build dropped it) is undone like Restore-Vanilla would.

.EXAMPLE
  .\scripts\Deploy-Mod.ps1 -ModPath .\mods\MyMod -WhatIf   # show what would happen
  .\scripts\Deploy-Mod.ps1 -ModPath .\mods\MyMod
  .\scripts\Deploy-Mod.ps1 -ModPath .\mods\MyMod -Reinstall
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)][string]$ModPath,
    # Name for the install record (default: the mod folder's name).
    [string]$ModName,
    # Re-apply an already installed mod (after a game repair or update).
    [switch]$Reinstall,
    # Deploy even if another installed mod already changed some of the same files.
    [switch]$Force,
    [string]$ConfigPath
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\FH6.Common.ps1"
$cfg = Get-FH6Config $ConfigPath

$ModPath = (Resolve-Path -LiteralPath $ModPath).Path.TrimEnd('\')
if (-not $ModName) { $ModName = Split-Path $ModPath -Leaf }
if (-not (Test-Path -LiteralPath $cfg.GamePath)) { throw "Game folder not found: $($cfg.GamePath)" }
Assert-GameNotRunning $cfg

$recordDir = Get-InstallRecordDir $cfg
$recordPath = Join-Path $recordDir "$ModName.json"
$previous = @{}
if (Test-Path -LiteralPath $recordPath) {
    if (-not $Reinstall) {
        throw "'$ModName' is already installed. Use -Reinstall to re-apply it, or Restore-Vanilla.ps1 -ModName '$ModName' to remove it."
    }
    $old = Get-Content -LiteralPath $recordPath -Raw | ConvertFrom-Json
    foreach ($f in $old.Files) { $previous[$f.RelPath] = $f }
} elseif ($Reinstall) {
    throw "'$ModName' isn't installed, so there's nothing to reinstall. Deploy it without -Reinstall."
}

$modFiles = @(Get-ModFiles $ModPath)
# (Select-Object, not "ForEach-Object Name": that one honours -WhatIf and returns nothing in a preview)
$hidden = @(Get-ModFiles $ModPath -HiddenOnly)
if ($hidden) { Write-Warning ("Skipping {0} hidden file(s) in the mod folder (e.g. {1}); they're never deployed." -f $hidden.Count, (($hidden | Select-Object -First 3 | Select-Object -ExpandProperty Name) -join ', ')) }

# Something to deploy, no Xbox package files, game zips in the game's layout.
Assert-ModDeployable $cfg $ModPath -Force:$Force

# Overlap check against other installed mods.
$owned = @{}
foreach ($r in Get-InstallRecords $cfg) {
    if ($r.ModName -eq $ModName) { continue }
    foreach ($f in $r.Files) { $owned[$f.RelPath] = $r.ModName }
}
$overlaps = foreach ($f in $modFiles) {
    $rel = Get-RelativePath $ModPath $f.FullName
    if ($owned.ContainsKey($rel)) { "$rel (owned by $($owned[$rel]))" }
}
if ($overlaps -and -not $Force) {
    throw "These files are already changed by another installed mod:`n  $($overlaps -join "`n  ")`nRestore that mod first, or pass -Force."
}
# Same game file in the other layer (media vs mediapc): allowed, but the mediapc copy wins.
$logical = @{}
foreach ($k in $owned.Keys) { $logical[(Get-LogicalPath $k)] = "$($owned[$k]) ($k)" }
foreach ($f in $modFiles) {
    $rel = Get-RelativePath $ModPath $f.FullName
    $l = Get-LogicalPath $rel
    if ($logical.ContainsKey($l) -and -not $owned.ContainsKey($rel)) {
        Write-Warning "$rel is the same game file another installed mod changes in the other layer: $($logical[$l]). The mediapc copy wins."
    }
}

$vanillaRoot = Join-Path $cfg.BackupRoot 'vanilla'
$entries = New-Object System.Collections.Generic.List[object]
$changedCount = 0

foreach ($f in $modFiles) {
    $rel = Get-RelativePath $ModPath $f.FullName
    $target = Join-Path $cfg.GamePath $rel
    $backup = Join-Path $vanillaRoot $rel
    $existed = Test-Path -LiteralPath $target
    $prev = $previous[$rel]

    $targetHash = if ($existed) { Get-FileSha256 $target } else { $null }
    $stillDeployed = $prev -and $existed -and ($targetHash -eq $prev.DeployedSHA256)

    # Reinstall: a file still exactly as deployed, and unchanged in the mod, needs nothing.
    if ($stillDeployed -and ((Get-FileSha256 $f.FullName) -eq $prev.DeployedSHA256)) {
        $entries.Add($prev)
        continue
    }

    # Changed since deploy by someone else (game repair/update): the game's current
    # file is the new original. A file that is still our earlier deployed copy is
    # just being upgraded to the mod's newer version, so the backup stays as it is.
    $refreshBackup = $prev -and $existed -and -not $stillDeployed
    $verb = if ($stillDeployed) { 'Upgrade to the mod''s newer version' }
            elseif ($refreshBackup) { 'Replace (game changed it; current file becomes the backup)' }
            elseif ($existed) { 'Replace (original backed up)' }
            else { 'Add new file' }
    if (-not $PSCmdlet.ShouldProcess($target, $verb)) { continue }

    # Never back up our own earlier copy as if it were the game's original.
    if ($existed -and -not $stillDeployed -and ($refreshBackup -or -not (Test-Path -LiteralPath $backup))) {
        New-Item -ItemType Directory -Force (Split-Path $backup -Parent) | Out-Null
        Copy-Item -LiteralPath $target -Destination $backup -Force
    }
    New-Item -ItemType Directory -Force (Split-Path $target -Parent) | Out-Null
    Copy-Item -LiteralPath $f.FullName -Destination $target -Force

    $action = if ($stillDeployed) { $prev.Action }
              elseif ($existed -or ($prev -and $prev.Action -eq 'Replaced' -and (Test-Path -LiteralPath $backup))) { 'Replaced' }
              else { 'Added' }
    $entries.Add([pscustomobject]@{
        RelPath        = $rel
        Action         = $action
        DeployedSHA256 = Get-FileSha256 $target
    })
    $changedCount++
    $label = if ($stillDeployed) { 'Upgraded' } elseif ($refreshBackup) { 'Updated' } elseif ($prev) { 'Restored' } elseif ($existed) { 'Replaced' } else { 'Added' }
    '{0,-8} {1}' -f $label, $rel
}

# Reinstall: a file the earlier install deployed that the mod no longer has is undone the way
# Restore-Vanilla would, so it isn't left in the game with no record that could undo it.
$droppedCount = 0
if ($Reinstall) {
    $current = @{}
    foreach ($f in $modFiles) { $current[(Get-RelativePath $ModPath $f.FullName).ToLower()] = $true }
    foreach ($p in @($old.Files)) {
        if ($current.ContainsKey($p.RelPath.ToLower())) { continue }
        $target = Join-Path $cfg.GamePath $p.RelPath
        $backup = Join-Path $vanillaRoot $p.RelPath
        if ($owned.ContainsKey($p.RelPath)) {
            Write-Warning "$($p.RelPath) is no longer in the mod, but '$($owned[$p.RelPath])' also changes it; left to that mod."
        } elseif (-not (Test-Path -LiteralPath $target) -or (Get-FileSha256 $target) -ne $p.DeployedSHA256) {
            # already gone, or the game put its own version back: nothing to undo
            if (-not $PSCmdlet.ShouldProcess($target, 'Forget file no longer in the mod (the game has its own version)')) { continue }
            "Dropped  $($p.RelPath) (no longer in the mod; the game's own version is in place)"
        } elseif ($p.Action -eq 'Replaced') {
            if (-not (Test-Path -LiteralPath $backup)) {
                Write-Warning "$($p.RelPath) is no longer in the mod, but there's no backup to restore; it stays in the install record."
                $entries.Add($p); continue
            }
            if (-not $PSCmdlet.ShouldProcess($target, 'Restore original (file no longer in the mod)')) { continue }
            Copy-Item -LiteralPath $backup -Destination $target -Force
            "Restored $($p.RelPath) (no longer in the mod)"
        } else {
            if (-not $PSCmdlet.ShouldProcess($target, 'Delete file no longer in the mod')) { continue }
            Remove-Item -LiteralPath $target -Force
            "Removed  $($p.RelPath) (no longer in the mod)"
        }
        # the backup is no longer needed unless another installed mod also changes this file
        if (-not $owned.ContainsKey($p.RelPath) -and (Test-Path -LiteralPath $backup)) { Remove-Item -LiteralPath $backup -Force }
        $droppedCount++
    }
}

if ($WhatIfPreference) { return }
if ($Reinstall -and $changedCount + $droppedCount -eq 0) { "'$ModName' was already fully in place; nothing to do."; return }
if ($entries.Count -gt 0) {
    [pscustomobject]@{
        ModName     = $ModName
        Source      = $ModPath
        InstalledAt = $(if ($Reinstall -and $old) { $old.InstalledAt } else { (Get-Date).ToString('o') })
        Files       = $entries
    } | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $recordPath -Encoding UTF8
    $what = if ($Reinstall) { 'Reinstalled' } else { 'Installed' }
    $dropNote = if ($droppedCount) { "; $droppedCount no longer in the mod, undone" } else { '' }
    "$what '$ModName' ($changedCount of $($entries.Count) files written$dropNote). Record: $recordPath"
}
