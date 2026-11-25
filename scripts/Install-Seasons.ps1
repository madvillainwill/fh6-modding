<#
.SYNOPSIS
  VML-Seasons: the normal VML window with the seasons on (snow, falling leaves, spring showers, fireworks over a summer
  night), picked from the Season dropdown. Same window and back end as VML (Install-Gui.ps1, which this starts).
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -STA -File scripts\Install-Seasons.ps1
#>
[CmdletBinding()]
param([string]$ConfigPath, [string]$ModsPath, [string]$SelfTestPng, [string]$Season, [string]$TestKeys, [string]$CreditsPng, [string]$ToastTest)
$pass = @{ Look = 'seasons' }
foreach ($k in $PSBoundParameters.Keys) { $pass[$k] = $PSBoundParameters[$k] }
& (Join-Path $PSScriptRoot 'Install-Gui.ps1') @pass
