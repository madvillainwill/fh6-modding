<#
.SYNOPSIS
  Writes a manifest of every file in the game folder (path, size, modified time, plus
  a SHA256 with -Hash) to snapshots\<timestamp>_<Name>.csv. Take one before and after
  every game update; Compare-Snapshot.ps1 tells you what moved.

.EXAMPLE
  .\scripts\New-Snapshot.ps1 -Name baseline
  .\scripts\New-Snapshot.ps1 -Name baseline -Hash      # slow: hashes all ~150 GB, go and do something else
  .\scripts\New-Snapshot.ps1 -Name exe-only -Hash -HashFilter '*.exe','*.dll','*.ini'
#>
[CmdletBinding()]
param(
    [string]$Name = 'snapshot',
    [switch]$Hash,
    # With -Hash, only hash files matching these wildcards (default: all files).
    [string[]]$HashFilter = @('*'),
    [string]$ConfigPath
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\FH6.Common.ps1"
$cfg = Get-FH6Config $ConfigPath

if (-not (Test-Path -LiteralPath $cfg.GamePath)) { throw "Game folder not found: $($cfg.GamePath)" }
if (-not (Test-Path -LiteralPath $cfg.SnapshotDir)) { New-Item -ItemType Directory -Force $cfg.SnapshotDir | Out-Null }

# Through "powershell -File", '*.exe','*.dll' arrives as one string, quotes and all. Split it back up.
$HashFilter = @($HashFilter | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim().Trim("'", '"') } | Where-Object { $_ })

$safeName = $Name -replace '[^\w\-\.]', '_'
$out = Join-Path $cfg.SnapshotDir ('{0}_{1}.csv' -f (Get-Date -Format 'yyyy-MM-dd_HHmmss'), $safeName)

$files = Get-ChildItem -LiteralPath $cfg.GamePath -Recurse -File -Force
$total = $files.Count
$i = 0
$rows = foreach ($f in $files) {
    $i++
    $rel = Get-RelativePath $cfg.GamePath $f.FullName
    $sha = ''
    if ($Hash -and ($HashFilter | Where-Object { $f.Name -like $_ })) {
        Write-Progress -Activity 'Hashing game files' -Status $rel -PercentComplete ($i * 100 / [math]::Max($total, 1))
        $sha = Get-FileSha256 $f.FullName
    }
    [pscustomobject]@{
        RelPath      = $rel
        Length       = $f.Length
        LastWriteUtc = $f.LastWriteTimeUtc.ToString('o')
        SHA256       = $sha
    }
}
Write-Progress -Activity 'Hashing game files' -Completed

$rows | Sort-Object RelPath | Export-Csv -LiteralPath $out -NoTypeInformation -Encoding UTF8
$sum = ($rows | Measure-Object Length -Sum).Sum
$hashed = @($rows | Where-Object SHA256).Count
'{0} files ({1} hashed), {2:N1} GB -> {3}' -f $total, $hashed, ($sum / 1GB), $out
