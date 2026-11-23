<#
.SYNOPSIS
  Puts a Start menu shortcut for every loader (VML.exe, VML-<Look>.exe in the repo root) into its own folder,
  "ViBECHECK Mod Loader", each with the exe's own icon. Safe to run again: the folder is rebuilt from the exes
  that exist, and nothing outside it is touched. Build the exes first (tools\launcher\build.ps1).
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File tools\make_shortcuts.ps1
#>
param([string]$Folder = (Join-Path ([Environment]::GetFolderPath('Programs')) 'ViBECHECK Mod Loader'))
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$exes = @(Get-ChildItem -LiteralPath $root -Filter 'VML*.exe' | Sort-Object { if ($_.BaseName -eq 'VML') { '' } else { $_.BaseName } })
if (-not $exes) { 'No VML exes in the repo root yet: run tools\launcher\build.ps1 first.'; exit 1 }
New-Item -ItemType Directory -Force $Folder | Out-Null
Get-ChildItem -LiteralPath $Folder -Filter '*.lnk' | Remove-Item -Force   # only our own folder
$shell = New-Object -ComObject WScript.Shell
foreach ($e in $exes) {
    $name = if ($e.BaseName -eq 'VML') { 'VML' } else { 'VML ' + $e.BaseName.Substring(4) }
    $lnk = $shell.CreateShortcut((Join-Path $Folder "$name.lnk"))
    $lnk.TargetPath = $e.FullName
    $lnk.WorkingDirectory = $root
    $lnk.IconLocation = "$($e.FullName),0"
    $lnk.Description = "ViBECHECK mod loader ($name)"
    $lnk.Save()
    "made $name"
}
"Start menu folder: $Folder"
