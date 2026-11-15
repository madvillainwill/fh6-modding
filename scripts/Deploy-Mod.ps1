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
  new backup before the mod's copy goes back in.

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
$hidden = @(Get-ChildItem -LiteralPath $ModPath -Recurse -File -Force | Where-Object { $_.Attributes -band [IO.FileAttributes]::Hidden })
if ($hidden) { Write-Warning ("Skipping {0} hidden file(s) in the mod folder (e.g. {1}); they're never deployed." -f $hidden.Count, (($hidden | Select-Object -First 3 | ForEach-Object Name) -join ', ')) }
if ($modFiles.Count -eq 0) { throw "No files to deploy in $ModPath" }

# Refuse to touch the Xbox package's own protected files (Content root splash images included).
$blocked = $modFiles | Where-Object { (Get-RelativePath $ModPath $_.FullName) -match '^(appxmanifest\.xml|MicrosoftGame\.Config|hash\.manifest|layout_.*\.xml|SplashScreen.*\.png|AppWindowSplash.*\.bmp|StoreLogo.*\.png|Square.*Logo.*\.png)$' }
if ($blocked) { throw "Mod contains Xbox package files that must not be replaced: $($blocked.Name -join ', ')" }

# Game zips need the game's layout (4096-byte alignment, 0x1123 fields); a normal zip crashes the game.
$python = (Get-Command python -ErrorAction SilentlyContinue).Source
$zips = @($modFiles | Where-Object Extension -eq '.zip')
if ($zips -and $python) {
    $badZips = foreach ($z in $zips) {
        $rel = Get-RelativePath $ModPath $z.FullName
        $stock = Join-Path $cfg.GamePath ($rel -replace '^mediapc\\', 'media\')
        $zargs = if ($rel -match '^mediapc\\' -and (Test-Path -LiteralPath $stock)) { @('--baseline', $stock, $z.FullName) } else { @($z.FullName) }
        $out = & $python -I (Join-Path (Split-Path $PSScriptRoot -Parent) 'tools\verify_zip.py') @zargs 2>&1
        if ($LASTEXITCODE -ne 0) { "$rel`n    " + (($out | Select-Object -First 4) -join "`n    ") }
    }
    if ($badZips -and -not $Force) { throw "These zips don't have the game's layout and would likely crash it:`n  $($badZips -join "`n  ")`nRepack with tools\fzip_repack.py, or pass -Force." }
} elseif ($zips) { Write-Warning 'python not found: zip layout not checked.' }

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

if ($WhatIfPreference) { return }
if ($Reinstall -and $changedCount -eq 0) { "'$ModName' was already fully in place; nothing to do."; return }
if ($entries.Count -gt 0) {
    [pscustomobject]@{
        ModName     = $ModName
        Source      = $ModPath
        InstalledAt = $(if ($Reinstall -and $old) { $old.InstalledAt } else { (Get-Date).ToString('o') })
        Files       = $entries
    } | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $recordPath -Encoding UTF8
    $what = if ($Reinstall) { 'Reinstalled' } else { 'Installed' }
    "$what '$ModName' ($changedCount of $($entries.Count) files written). Record: $recordPath"
}
