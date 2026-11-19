<#
.SYNOPSIS
  Copies a mod into the game folder. This and Restore-Vanilla.ps1 are the only things
  that should ever change game files. The mod folder mirrors Content
  (mods\MyMod\media\cars\foo.zip -> Content\media\cars\foo.zip).
  Before a game file gets overwritten, the original goes to backups\vanilla\<same path>,
  and only the first time, so a later deploy can't swap the true original for a modded copy.
  Then an install record is written so Restore-Vanilla.ps1 can undo it exactly.

  -Reinstall is for after a game repair or update has put some of the mod's files back
  to stock. Files still as deployed are left alone. A replaced file the game has changed
  since is the game's new original: it becomes the new backup, then the mod's copy goes
  back over it. A file a newer build of the mod dropped is undone the way Restore-Vanilla
  would do it.

.EXAMPLE
  .\scripts\Deploy-Mod.ps1 -ModPath .\mods\MyMod -WhatIf   # dry run, changes nothing
  .\scripts\Deploy-Mod.ps1 -ModPath .\mods\MyMod
  .\scripts\Deploy-Mod.ps1 -ModPath .\mods\MyMod -Reinstall
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)][string]$ModPath,
    # Name for the install record (default: the mod folder's name).
    [string]$ModName,
    # Put an installed mod back after a game repair or update, or swap in a newer build of it.
    [switch]$Reinstall,
    # Deploy anyway when another installed mod already owns some of the same files, or when a
    # zip fails the layout check. Both usually mean trouble, so look before you use it.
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
# Select-Object below, not "ForEach-Object Name": that one honours -WhatIf and comes back empty in a preview.
$hidden = @(Get-ModFiles $ModPath -HiddenOnly)
if ($hidden) { Write-Warning ("Skipping {0} hidden file(s) in the mod folder (e.g. {1}); they're never deployed." -f $hidden.Count, (($hidden | Select-Object -First 3 | Select-Object -ExpandProperty Name) -join ', ')) }

# Nothing to deploy, Xbox package files, or a zip that would crash the game: refuse before touching anything.
Assert-ModDeployable $cfg $ModPath -Force:$Force

# One file, one owner. Two mods replacing the same file turns uninstalling into guesswork.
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
# Same game file in the other layer (media vs mediapc) is allowed, but only the mediapc copy
# shows up in game, so at least say so.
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
$done = @{}      # RelPath -> handled this run (kept, written or undone)

# The record gets written even if this run dies half way (disk full, a locked file, Ctrl+C):
# whatever got copied is in it, and anything from the old record this run never reached stays in
# it, so Restore-Vanilla can still undo all of it and no backup is left without an owner.
function Save-Record {
    $all = New-Object System.Collections.Generic.List[object]
    foreach ($e in $entries) { $all.Add($e) }
    foreach ($k in $previous.Keys) { if (-not $done.ContainsKey($k)) { $all.Add($previous[$k]) } }
    if ($all.Count -eq 0) { if (Test-Path -LiteralPath $recordPath) { Remove-Item -LiteralPath $recordPath -Force }; return }
    [pscustomobject]@{
        ModName     = $ModName
        Source      = $ModPath
        InstalledAt = $(if ($Reinstall -and $old) { $old.InstalledAt } else { (Get-Date).ToString('o') })
        Files       = $all
    } | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $recordPath -Encoding UTF8
}

$finished = $false
try {
foreach ($f in $modFiles) {
    $rel = Get-RelativePath $ModPath $f.FullName
    $target = Join-Path $cfg.GamePath $rel
    $backup = Join-Path $vanillaRoot $rel
    $existed = Test-Path -LiteralPath $target
    $prev = $previous[$rel]
    # Only a file the game ships can be an original worth backing up. Anything else that's already
    # there (an old hand install, a leftover) gets overwritten and removed again on uninstall.
    $isGame = Test-GameFile $cfg $rel

    $targetHash = if ($existed) { Get-FileSha256 $target } else { $null }
    $stillDeployed = $prev -and $existed -and ($targetHash -eq $prev.DeployedSHA256)

    # Reinstall: still exactly as deployed and unchanged in the mod. Nothing to do.
    if ($stillDeployed -and ((Get-FileSha256 $f.FullName) -eq $prev.DeployedSHA256)) {
        $entries.Add($prev); $done[$rel] = $true
        continue
    }

    # Changed behind our back since deploy (game repair or update): whatever the game has
    # there now is the new original. If it's still our own earlier copy, this is just the
    # mod upgrading itself and the backup stays put. A file that isn't the game's never
    # becomes a backup, however it changed.
    $refreshBackup = $prev -and $existed -and -not $stillDeployed -and $isGame
    $verb = if ($stillDeployed) { 'Upgrade to the mod''s newer version' }
            elseif ($refreshBackup) { 'Replace (game changed it; current file becomes the backup)' }
            elseif ($existed -and -not $isGame) { 'Replace (not a game file: no backup, removed again on uninstall)' }
            elseif ($existed) { 'Replace (original backed up)' }
            else { 'Add new file' }
    if (-not $PSCmdlet.ShouldProcess($target, $verb)) { continue }

    # Never back up our own earlier copy as if it were the game's original. That's how vanilla gets lost for good.
    if ($existed -and $isGame -and -not $stillDeployed -and ($refreshBackup -or -not (Test-Path -LiteralPath $backup))) {
        New-Item -ItemType Directory -Force (Split-Path $backup -Parent) | Out-Null
        Copy-Item -LiteralPath $target -Destination $backup -Force
    }
    New-Item -ItemType Directory -Force (Split-Path $target -Parent) | Out-Null
    Copy-Item -LiteralPath $f.FullName -Destination $target -Force

    $action = if ($stillDeployed) { $prev.Action }
              elseif ($isGame -and ($existed -or ($prev -and $prev.Action -eq 'Replaced' -and (Test-Path -LiteralPath $backup)))) { 'Replaced' }
              else { 'Added' }
    $entries.Add([pscustomobject]@{
        RelPath        = $rel
        Action         = $action
        DeployedSHA256 = Get-FileSha256 $target
    })
    $done[$rel] = $true
    $changedCount++
    $label = if ($stillDeployed) { 'Upgraded' } elseif ($refreshBackup) { 'Updated' } elseif ($prev) { 'Restored' } elseif ($existed -and $isGame) { 'Replaced' } else { 'Added' }
    '{0,-8} {1}' -f $label, $rel
}

# Reinstall: files the old build deployed that the new build no longer ships get undone the way
# Restore-Vanilla would. Otherwise they'd sit in the game folder with no record left to undo them.
$droppedCount = 0
if ($Reinstall) {
    $current = @{}
    foreach ($f in $modFiles) { $current[(Get-RelativePath $ModPath $f.FullName).ToLower()] = $true }
    foreach ($p in @($old.Files)) {
        if ($current.ContainsKey($p.RelPath.ToLower())) { continue }
        $target = Join-Path $cfg.GamePath $p.RelPath
        $backup = Join-Path $vanillaRoot $p.RelPath
        $changed = (Test-Path -LiteralPath $target) -and (Get-FileSha256 $target) -ne $p.DeployedSHA256
        if ($owned.ContainsKey($p.RelPath)) {
            Write-Warning "$($p.RelPath) is no longer in the mod, but '$($owned[$p.RelPath])' also changes it; left to that mod."
        } elseif ($changed -and $p.Action -eq 'Added' -and -not (Test-GameFile $cfg $p.RelPath)) {
            # ours, not the game's: it goes even though something changed it
            if (-not $PSCmdlet.ShouldProcess($target, 'Delete file no longer in the mod (changed since install; not a game file)')) { continue }
            Remove-Item -LiteralPath $target -Force
            Write-Warning "$($p.RelPath) had changed since it was installed; removed anyway (it isn't a game file)."
            "Removed  $($p.RelPath) (no longer in the mod)"
        } elseif (-not (Test-Path -LiteralPath $target) -or $changed) {
            # already gone, or the game put its own version back: nothing to undo
            if (-not $PSCmdlet.ShouldProcess($target, 'Forget file no longer in the mod (the game has its own version)')) { continue }
            "Dropped  $($p.RelPath) (no longer in the mod; the game's own version is in place)"
        } elseif ($p.Action -eq 'Replaced') {
            if (-not (Test-Path -LiteralPath $backup)) {
                Write-Warning "$($p.RelPath) is no longer in the mod, but there's no backup to restore; it stays in the install record."
                $entries.Add($p); $done[$p.RelPath] = $true; continue
            }
            if (-not $PSCmdlet.ShouldProcess($target, 'Restore original (file no longer in the mod)')) { continue }
            Copy-Item -LiteralPath $backup -Destination $target -Force
            "Restored $($p.RelPath) (no longer in the mod)"
        } else {
            if (-not $PSCmdlet.ShouldProcess($target, 'Delete file no longer in the mod')) { continue }
            Remove-Item -LiteralPath $target -Force
            "Removed  $($p.RelPath) (no longer in the mod)"
        }
        $done[$p.RelPath] = $true
        # backup's spent now, unless another installed mod also changes this file
        if (-not $owned.ContainsKey($p.RelPath) -and (Test-Path -LiteralPath $backup)) { Remove-Item -LiteralPath $backup -Force }
        $droppedCount++
    }
}
$finished = $true
} finally {
    if (-not $finished -and -not $WhatIfPreference) {
        Save-Record
        Write-Warning "Stopped part way. The install record has everything done so far, so Restore-Vanilla.ps1 -ModName '$ModName' can still undo it: $recordPath"
    }
}

if ($WhatIfPreference) { return }
if ($Reinstall -and $changedCount + $droppedCount -eq 0) { "'$ModName' was already fully in place; nothing to do."; return }
Save-Record
if ($entries.Count -gt 0) {
    $what = if ($Reinstall) { 'Reinstalled' } else { 'Installed' }
    $dropNote = if ($droppedCount) { "; $droppedCount no longer in the mod, undone" } else { '' }
    "$what '$ModName' ($changedCount of $($entries.Count) files written$dropNote). Record: $recordPath"
}
