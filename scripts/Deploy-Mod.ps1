<#
.SYNOPSIS
  Copies a mod into the game folder. The mod folder must mirror the game's
  Content layout (e.g. mods\MyMod\media\cars\foo.zip -> Content\media\cars\foo.zip).
  Before any game file is overwritten, the original is copied to
  backups\vanilla\<same path> (only the first time, so it stays the true original).
  An install record is written so Restore-Vanilla.ps1 can undo it exactly.

.EXAMPLE
  .\scripts\Deploy-Mod.ps1 -ModPath .\mods\MyMod -WhatIf   # show what would happen
  .\scripts\Deploy-Mod.ps1 -ModPath .\mods\MyMod
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)][string]$ModPath,
    # Name for the install record (default: the mod folder's name).
    [string]$ModName,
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
if (Test-Path -LiteralPath $recordPath) {
    throw "'$ModName' is already installed. Run Restore-Vanilla.ps1 -ModName '$ModName' first, then deploy again."
}

$modFiles = @(Get-ChildItem -LiteralPath $ModPath -Recurse -File -Force |
    Where-Object { $_.Name -notin 'README.md', 'mod.json', '.gitkeep' })
if ($modFiles.Count -eq 0) { throw "No files to deploy in $ModPath" }

# Refuse to touch the Xbox package's own protected files.
$blocked = $modFiles | Where-Object { (Get-RelativePath $ModPath $_.FullName) -match '^(appxmanifest\.xml|MicrosoftGame\.Config|hash\.manifest|layout_.*\.xml)$' }
if ($blocked) { throw "Mod contains Xbox package files that must not be replaced: $($blocked.Name -join ', ')" }

# Overlap check against other installed mods.
$owned = @{}
foreach ($r in Get-InstallRecords $cfg) { foreach ($f in $r.Files) { $owned[$f.RelPath] = $r.ModName } }
$overlaps = foreach ($f in $modFiles) {
    $rel = Get-RelativePath $ModPath $f.FullName
    if ($owned.ContainsKey($rel)) { "$rel (owned by $($owned[$rel]))" }
}
if ($overlaps -and -not $Force) {
    throw "These files are already changed by another installed mod:`n  $($overlaps -join "`n  ")`nRestore that mod first, or pass -Force."
}

$vanillaRoot = Join-Path $cfg.BackupRoot 'vanilla'
$entries = New-Object System.Collections.Generic.List[object]

foreach ($f in $modFiles) {
    $rel = Get-RelativePath $ModPath $f.FullName
    $target = Join-Path $cfg.GamePath $rel
    $existed = Test-Path -LiteralPath $target

    if (-not $PSCmdlet.ShouldProcess($target, $(if ($existed) { 'Replace (original backed up)' } else { 'Add new file' }))) { continue }

    if ($existed) {
        $backup = Join-Path $vanillaRoot $rel
        if (-not (Test-Path -LiteralPath $backup)) {
            New-Item -ItemType Directory -Force (Split-Path $backup -Parent) | Out-Null
            Copy-Item -LiteralPath $target -Destination $backup
        }
    }
    New-Item -ItemType Directory -Force (Split-Path $target -Parent) | Out-Null
    Copy-Item -LiteralPath $f.FullName -Destination $target -Force

    $entries.Add([pscustomobject]@{
        RelPath        = $rel
        Action         = $(if ($existed) { 'Replaced' } else { 'Added' })
        DeployedSHA256 = Get-FileSha256 $target
    })
    '{0,-8} {1}' -f $(if ($existed) { 'Replaced' } else { 'Added' }), $rel
}

if ($entries.Count -gt 0) {
    [pscustomobject]@{
        ModName     = $ModName
        Source      = $ModPath
        InstalledAt = (Get-Date).ToString('o')
        Files       = $entries
    } | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $recordPath -Encoding UTF8
    "Installed '$ModName' ($($entries.Count) files). Record: $recordPath"
}
