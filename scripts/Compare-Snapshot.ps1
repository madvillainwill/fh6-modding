<#
.SYNOPSIS
  What got added, removed or changed between two snapshots, or between the latest
  snapshot and the game folder right now (-Live). First stop after a game update,
  or when files have changed and nobody owns up to it.

.EXAMPLE
  .\scripts\Compare-Snapshot.ps1 -Live                  # latest snapshot vs game folder now
  .\scripts\Compare-Snapshot.ps1                        # two most recent snapshots
  .\scripts\Compare-Snapshot.ps1 -Old .\snapshots\a.csv -New .\snapshots\b.csv
#>
[CmdletBinding()]
param(
    [string]$Old,
    [string]$New,
    [switch]$Live,
    [string]$ConfigPath
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\FH6.Common.ps1"
$cfg = Get-FH6Config $ConfigPath

$snaps = @(Get-ChildItem -LiteralPath $cfg.SnapshotDir -Filter *.csv -ErrorAction SilentlyContinue | Sort-Object Name)

if ($Live) {
    if (-not $Old) {
        if ($snaps.Count -lt 1) { throw 'No snapshots yet. Run New-Snapshot.ps1 first.' }
        $Old = $snaps[-1].FullName
    }
    $oldRows = Import-Csv -LiteralPath $Old
    $newRows = Get-ChildItem -LiteralPath $cfg.GamePath -Recurse -File -Force | ForEach-Object {
        [pscustomobject]@{
            RelPath      = Get-RelativePath $cfg.GamePath $_.FullName
            Length       = [string]$_.Length
            LastWriteUtc = $_.LastWriteTimeUtc.ToString('o')
            SHA256       = ''   # no hashing live (150 GB); size and time have to do
        }
    }
    $newLabel = 'game folder now'
} else {
    if (-not $Old -or -not $New) {
        if ($snaps.Count -lt 2) { throw 'Need two snapshots (or use -Live).' }
        if (-not $New) { $New = $snaps[-1].FullName }
        if (-not $Old) { $Old = $snaps[-2].FullName }
    }
    $oldRows = Import-Csv -LiteralPath $Old
    $newRows = Import-Csv -LiteralPath $New
    $newLabel = Split-Path $New -Leaf
}

$oldMap = @{}; foreach ($r in $oldRows) { $oldMap[$r.RelPath] = $r }
$newMap = @{}; foreach ($r in $newRows) { $newMap[$r.RelPath] = $r }

$result = New-Object System.Collections.Generic.List[object]
foreach ($k in $newMap.Keys) {
    if (-not $oldMap.ContainsKey($k)) {
        $result.Add([pscustomobject]@{ Change = 'Added'; RelPath = $k; OldLength = ''; NewLength = $newMap[$k].Length })
        continue
    }
    $o = $oldMap[$k]; $n = $newMap[$k]
    $hashDiffers = $o.SHA256 -and $n.SHA256 -and ($o.SHA256 -ne $n.SHA256)   # only when both sides were hashed
    if ($o.Length -ne $n.Length -or $o.LastWriteUtc -ne $n.LastWriteUtc -or $hashDiffers) {
        $result.Add([pscustomobject]@{ Change = 'Changed'; RelPath = $k; OldLength = $o.Length; NewLength = $n.Length })
    }
}
foreach ($k in $oldMap.Keys) {
    if (-not $newMap.ContainsKey($k)) {
        $result.Add([pscustomobject]@{ Change = 'Removed'; RelPath = $k; OldLength = $oldMap[$k].Length; NewLength = '' })
    }
}

"Old: $(Split-Path $Old -Leaf)"
"New: $newLabel"
if ($result.Count -eq 0) { 'No differences.'; return }
$result | Sort-Object Change, RelPath | Format-Table -AutoSize | Out-String -Width 250
($result | Group-Object Change | ForEach-Object { '{0}: {1}' -f $_.Name, $_.Count }) -join '   '
