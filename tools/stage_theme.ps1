<#
.SYNOPSIS
  Puts a rendered loading theme into VCCC-LoadingScreens: work\themes\<name>\out\*.bk2 becomes
  mods\VCCC-LoadingScreens\mediapc\UI\videos\<slot>.bk2 (+ hires\), as hard links, so the
  ~0.8 GB per theme isn't on disk twice. The slot comes from tools\storyboards\<name>.json.
  Checks the Bink header (KB2, 1920x800 / 3840x1600) before touching anything.
  Installed in the game they're real copies; press F in the menu afterwards.
  Several themes can share a slot (the game only has six); mod.json "slots" remembers which
  one is in each, and the menu's T key calls this to swap them.

  powershell -File tools\stage_theme.ps1 -Name snowline[,purple-reign,...]
#>
param([Parameter(Mandatory)][string[]]$Name)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$videos = Join-Path $root 'mods\VCCC-LoadingScreens\mediapc\UI\videos'
$Name = @($Name | ForEach-Object { $_ -split ',' } | Where-Object { $_ })   # -File hands "a,b" over as one string

function Get-BinkSize([string]$path) {
    $b = New-Object byte[] 28
    $fs = [IO.File]::OpenRead($path)
    try { [void]$fs.Read($b, 0, 28) } finally { $fs.Close() }
    if ([Text.Encoding]::ASCII.GetString($b, 0, 3) -ne 'KB2') { throw "not a Bink 2 file: $path" }
    '{0}x{1}' -f [BitConverter]::ToUInt32($b, 20), [BitConverter]::ToUInt32($b, 24)
}

foreach ($n in $Name) {
    $sb = Get-Content -LiteralPath (Join-Path $root "tools\storyboards\$n.json") -Raw | ConvertFrom-Json
    $slot = [string]$sb.slot
    if ($slot -notmatch '^pgc36\d\d_loading_\d$') { throw "$n.json has no loading slot" }
    $out = Join-Path $root "work\themes\$n\out"
    $pairs = @(
        @{ From = Join-Path $out 'pgc3556_start_screen_01.bk2'; To = Join-Path $videos "$slot.bk2"; Size = '1920x800' },
        @{ From = Join-Path $out 'hires\pgc3556_start_screen_01.bk2'; To = Join-Path $videos "hires\$slot.bk2"; Size = '3840x1600' })
    foreach ($p in $pairs) {   # check both before replacing either
        if (-not (Test-Path -LiteralPath $p.From)) { throw "$n isn't rendered yet: $($p.From)" }
        $got = Get-BinkSize $p.From
        if ($got -ne $p.Size) { throw "$($p.From) is $got, expected $($p.Size)" }
    }
    foreach ($p in $pairs) {
        New-Item -ItemType Directory -Force (Split-Path $p.To) | Out-Null
        if (Test-Path -LiteralPath $p.To) { Remove-Item -LiteralPath $p.To -Force }   # just this link; the other name keeps the data
        New-Item -ItemType HardLink -Path $p.To -Target $p.From | Out-Null
        '{0,-12} {1,-22} {2,13:N0} bytes  {3}' -f $n, (Split-Path $p.To -Leaf), (Get-Item -LiteralPath $p.To).Length, $p.Size
    }
    # remember who's in the slot (mod.json never gets deployed)
    $metaPath = Join-Path $root 'mods\VCCC-LoadingScreens\mod.json'
    $j = [IO.File]::ReadAllText($metaPath) | ConvertFrom-Json
    if (-not $j.slots) { $j | Add-Member -NotePropertyName slots -NotePropertyValue ([pscustomobject]@{}) -Force }
    $j.slots | Add-Member -NotePropertyName $slot -NotePropertyValue $n -Force
    # Windows PowerShell's ConvertTo-Json writes ' as '; keep the file readable
    [IO.File]::WriteAllText($metaPath, (($j | ConvertTo-Json -Compress -Depth 4) -replace '\\u0027', "'"), (New-Object Text.UTF8Encoding $false))
}
