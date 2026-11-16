<#
.SYNOPSIS
  Turns the clean 3840x1600 welcome master into the two Bink 2 files the game
  plays (pgc3556_start_screen_01.bk2 and its hires\ copy). On the way it adds a
  small watermark top right, over where the FPS counter sat in the
  screenshots, or with -Badge the corner badge bottom right. With neither, the
  master is taken as already composited (badge_fx.py output) and used as-is.

  1. ffmpeg: overlay -> 4K mp4, then a lanczos 1920x800 mp4 from that
  2. RAD Video Tools: binkc each mp4 -> .bk2 (Bink 2 is RAD's default)
     RAD keeps its window open when it's finished and gives no other sign, so
     we watch the output file instead. Once it has stopped growing for 30 s
     the RAD process we started gets killed, and the header is read back
     (Sig should start with KB2) so you can see what came out.

.EXAMPLE
  .\tools\encode_welcome.ps1 -Master work\welcome\master_3840x1600_clean.mp4 -Watermark Z:\sitegfx\wwelcomescreen\watermark.png -OutDir work\welcome\out
#>
param(
    [Parameter(Mandatory)][string]$Master,
    [string]$Watermark,
    # Static corner badge from tools\make_badge.py, overlaid as-is 10 px in from the right and 4 px up from the bottom
    [string]$Badge,
    [Parameter(Mandatory)][string]$OutDir,
    [int]$WatermarkBox = 200,       # watermark is fitted inside a Box x Box square, aspect kept (px at 3840 wide)
    [string]$WatermarkCrop = '',    # optional w:h:x:y crop applied first, to trim transparent margins
    [int]$Margin = 6,               # px from the top and right edges at 3840 wide
    [double]$Opacity = 1.0,
    # Resume after a dead Bink run: reuse the welcome_*.mp4 already in OutDir and only redo the Bink encodes
    [switch]$BinkOnly,
    # Run RAD at below-normal priority, e.g. while the game is running
    [switch]$LowPriority,
    # Which Bink files to (re)encode
    [ValidateSet('both', 'hd', '4k')][string]$Bink = 'both'
)
$ErrorActionPreference = 'Stop'
# fresh PATH from the registry, so a just-installed ffmpeg is found without reopening the shell
$env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
New-Item -ItemType Directory -Force $OutDir | Out-Null
# absolute paths: .NET calls ([IO.File]) resolve relative paths against the process directory, not $PWD
$OutDir = (Resolve-Path -LiteralPath $OutDir).Path
$Master = (Resolve-Path -LiteralPath $Master).Path
$mp4_4k = Join-Path $OutDir 'welcome_3840x1600.mp4'
$mp4_hd = Join-Path $OutDir 'welcome_1920x800.mp4'

if ($BinkOnly) {
    foreach ($m in $mp4_4k, $mp4_hd) { if (-not (Test-Path -LiteralPath $m)) { throw "-BinkOnly needs $m" } }
} elseif ($Badge) {
    if (-not (Test-Path -LiteralPath $Badge)) { throw "Badge not found: $Badge" }
    # static: goes on after the camera moves, so it never zooms or pans
    $fc = "[1:v]format=rgba[b];[0:v][b]overlay=W-w-10:H-h-4:format=auto,format=yuv420p[v]"
    ffmpeg -v error -y -i $Master -loop 1 -i $Badge -filter_complex $fc -map '[v]' -shortest -c:v libx264 -preset slow -crf 10 -r 60000/1001 $mp4_4k
} elseif ($Watermark) {
    if (-not (Test-Path -LiteralPath $Watermark)) { throw "Watermark not found: $Watermark" }
    $crop = if ($WatermarkCrop) { "crop=$WatermarkCrop," } else { '' }
    # same idea: on top of the finished frames, so it never zooms or pans
    $fc = "[1:v]format=rgba,${crop}scale=${WatermarkBox}:${WatermarkBox}:force_original_aspect_ratio=decrease:flags=lanczos,colorchannelmixer=aa=$Opacity[wm];[0:v][wm]overlay=W-w-${Margin}:${Margin}:format=auto,format=yuv420p[v]"
    ffmpeg -v error -y -i $Master -loop 1 -i $Watermark -filter_complex $fc -map '[v]' -shortest -c:v libx264 -preset slow -crf 10 -r 60000/1001 $mp4_4k
} else {
    # already composited (e.g. tools\badge_fx.py output): just copy it, no point losing a generation to a re-encode
    Copy-Item -LiteralPath $Master -Destination $mp4_4k -Force
}
if (-not $BinkOnly) {
    ffmpeg -v error -y -i $mp4_4k -vf 'scale=1920:800:flags=lanczos' -c:v libx264 -preset slow -crf 12 -pix_fmt yuv420p $mp4_hd
}

function Invoke-Bink([string]$In, [string]$Out) {
    if (Test-Path -LiteralPath $Out) { Remove-Item -LiteralPath $Out }
    $rad = 'C:\Program Files (x86)\RADVideo\radvideo64.exe'
    $p = Start-Process -FilePath $rad -ArgumentList @('binkc', "`"$In`"", "`"$Out`"", '/o', '/nosound') -PassThru -WindowStyle Minimized
    if ($LowPriority) { try { $p.PriorityClass = 'BelowNormal' } catch { Write-Warning "could not lower RAD priority: $_" } }
    $last = -1; $stable = 0; $deadline = (Get-Date).AddMinutes(90)
    while ((Get-Date) -lt $deadline) {
        Start-Sleep -Seconds 5
        if ($p.HasExited) { break }
        $len = if (Test-Path -LiteralPath $Out) { (Get-Item -LiteralPath $Out).Length } else { 0 }
        if ($len -gt 0 -and $len -eq $last) { $stable += 5 } else { $stable = 0 }
        $last = $len
        if ($stable -ge 30) { break }   # unchanged for 30 s: RAD is done, it just won't tell anyone
    }
    if (-not $p.HasExited) { $p.Kill() }
    # Bink 2 header: signature (KB2 + version) at 0, frame count at 8, width/height at 20/24, fps num/den at 28/32
    $fs = [IO.File]::OpenRead($Out); $b = New-Object byte[] 36; [void]$fs.Read($b, 0, 36); $fs.Close()
    [pscustomobject]@{
        File   = $Out
        Bytes  = (Get-Item -LiteralPath $Out).Length
        Sig    = [Text.Encoding]::ASCII.GetString($b, 0, 4)
        Frames = [BitConverter]::ToUInt32($b, 8)
        Size   = '{0}x{1}' -f [BitConverter]::ToUInt32($b, 20), [BitConverter]::ToUInt32($b, 24)
        Fps    = '{0}/{1}' -f [BitConverter]::ToUInt32($b, 28), [BitConverter]::ToUInt32($b, 32)
    }
}

if ($Bink -ne '4k') { Invoke-Bink $mp4_hd (Join-Path $OutDir 'pgc3556_start_screen_01.bk2') }
if ($Bink -ne 'hd') {
    New-Item -ItemType Directory -Force (Join-Path $OutDir 'hires') | Out-Null
    Invoke-Bink $mp4_4k (Join-Path $OutDir 'hires\pgc3556_start_screen_01.bk2')
}
