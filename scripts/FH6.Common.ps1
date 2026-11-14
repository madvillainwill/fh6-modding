# Shared helpers, dot-sourced by the other scripts.

function Get-FH6Config {
    param([string]$ConfigPath)
    if (-not $ConfigPath) { $ConfigPath = Join-Path (Split-Path $PSScriptRoot -Parent) 'fh6.config.psd1' }
    if (-not (Test-Path -LiteralPath $ConfigPath)) { throw "Config not found: $ConfigPath" }
    $cfg = Import-PowerShellDataFile -LiteralPath $ConfigPath
    foreach ($k in 'GamePath', 'BackupRoot', 'SnapshotDir', 'GameProcess') {
        if (-not $cfg.ContainsKey($k)) { throw "Config is missing '$k': $ConfigPath" }
    }
    $cfg.GamePath = $cfg.GamePath.TrimEnd('\')
    $cfg
}

function Get-RelativePath {
    param([string]$Root, [string]$FullPath)
    $root = $Root.TrimEnd('\') + '\'
    if (-not $FullPath.StartsWith($root, [StringComparison]::OrdinalIgnoreCase)) {
        throw "$FullPath is not under $Root"
    }
    $FullPath.Substring($root.Length)
}

function Assert-GameNotRunning {
    param($Config)
    if (Get-Process -Name $Config.GameProcess -ErrorAction SilentlyContinue) {
        throw "$($Config.GameProcess) is running. Close the game first."
    }
}

function Get-FileSha256 {
    param([string]$Path)
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
}

function Get-InstallRecordDir {
    param($Config)
    $dir = Join-Path $Config.BackupRoot 'installed'
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force $dir | Out-Null }
    $dir
}

function Get-ModHealth {
    # Checks an install record against the game folder. Returns Ok (all files
    # still as deployed) plus the files that are missing or were changed since
    # deploy (typically by a game repair or update).
    param($Config, $Record)
    $problems = foreach ($f in $Record.Files) {
        $target = Join-Path $Config.GamePath $f.RelPath
        if (-not (Test-Path -LiteralPath $target)) {
            [pscustomobject]@{ RelPath = $f.RelPath; Issue = 'missing' }
        } elseif ((Get-FileSha256 $target) -ne $f.DeployedSHA256) {
            [pscustomobject]@{ RelPath = $f.RelPath; Issue = 'changed' }
        }
    }
    [pscustomobject]@{ Ok = (@($problems).Count -eq 0); Problems = @($problems) }
}

function Get-InstallRecords {
    param($Config)
    $dir = Get-InstallRecordDir $Config
    Get-ChildItem -LiteralPath $dir -Filter *.json -ErrorAction SilentlyContinue |
        ForEach-Object { Get-Content -LiteralPath $_.FullName -Raw | ConvertFrom-Json } |
        Sort-Object InstalledAt
}
