<#
.SYNOPSIS
  Silver (monochrome) variants of the small accent mods: VCCC-NameTags-Silver (silver leader
  line) and VCCC-LoadingLogo-Silver (silver ring + loading-message spinner). Runs each mod's
  own generator with a silver colour, copies the result into the variant, then rebuilds the
  original so its pink stays as it was.

  powershell -File tools\make_silver_extras.ps1 [-Silver '#FFD8DCE1']
#>
param([string]$Silver = '#FFD8DCE1')
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$mods = Join-Path $root 'mods'

function New-Variant([string]$base, [string]$name, [string]$summary, [int]$order) {
    $dst = Join-Path $mods $name
    if (Test-Path $dst) { Get-ChildItem $dst -Force | Where-Object { $_.Name -notin 'README.md', 'mod.json' } | Remove-Item -Recurse -Force }
    else { New-Item -ItemType Directory $dst | Out-Null }
    $meta = Join-Path $dst 'mod.json'
    if (-not (Test-Path $meta)) {
        $j = [ordered]@{ order = $order; variantOf = $base; title = $name; summary = $summary }
        [IO.File]::WriteAllText($meta, ($j | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
    }
    $dst
}

# name tags
$nt = New-Variant 'VCCC-NameTags' 'VCCC-NameTags-Silver' 'Name tags as VCCC-NameTags, with a silver leader line.' 90
python -I (Join-Path $PSScriptRoot 'make_nametags.py') --line $Silver | Out-Null
$rel = 'mediapc\UI\Scenes\Anthem\AR_OpponentLabel.xaml'
New-Item -ItemType Directory -Force (Split-Path (Join-Path $nt $rel)) | Out-Null
Copy-Item (Join-Path $mods "VCCC-NameTags\$rel") (Join-Path $nt $rel)
python -I (Join-Path $PSScriptRoot 'make_nametags.py') | Out-Null
"VCCC-NameTags-Silver built"

# loading logo: same spinner video, silver ring and message spinner
$ll = New-Variant 'VCCC-LoadingLogo' 'VCCC-LoadingLogo-Silver' 'The spinning vibecheck logo, bottom-right, black disc with a silver ring.' 110
& (Join-Path $PSScriptRoot 'make_loadinglogo_xaml.ps1') -RingColor $Silver -SpinnerColor $Silver | Out-Null
$rel = 'mediapc\UI\Resources\Anthem\Shared_LoadingScreens.xaml'
New-Item -ItemType Directory -Force (Split-Path (Join-Path $ll $rel)) | Out-Null
Copy-Item (Join-Path $mods "VCCC-LoadingLogo\$rel") (Join-Path $ll $rel)
& (Join-Path $PSScriptRoot 'make_loadinglogo_xaml.ps1') | Out-Null
foreach ($v in 'mediapc\UI\videos\Loading_Spinner.bk2', 'mediapc\UI\videos\hires\Loading_Spinner.bk2') {
    New-Item -ItemType Directory -Force (Split-Path (Join-Path $ll $v)) | Out-Null
    New-Item -ItemType HardLink -Path (Join-Path $ll $v) -Target (Join-Path $mods "VCCC-LoadingLogo\$v") | Out-Null
}
"VCCC-LoadingLogo-Silver built"
