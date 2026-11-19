# Builds VIBECHECK.exe (repo root) from Launcher.cs with Windows' own C# compiler, plus an icon drawn by ffmpeg.
# The exe is local only (gitignored). powershell -File tools\launcher\build.ps1
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$root = Split-Path (Split-Path $here -Parent) -Parent
$ico = Join-Path $here 'vibecheck.ico'
$png = Join-Path $here 'vibecheck_256.png'
$font = 'C\:/Windows/Fonts/segoeuib.ttf'
& ffmpeg -v error -y -f lavfi -i "color=c=#0A0A0C:s=256x256:d=1" -vf "drawbox=x=8:y=8:w=240:h=240:color=#FF2BD6:t=10,drawtext=fontfile='$font':text='VC':fontsize=128:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2-6" -frames:v 1 $png
& ffmpeg -v error -y -i $png -vf scale=256:256 $ico
$csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
& $csc /nologo /target:winexe /reference:System.Windows.Forms.dll /optimize+ "/win32icon:$ico" "/out:$(Join-Path $root 'VIBECHECK.exe')" (Join-Path $here 'Launcher.cs')
if ($LASTEXITCODE) { throw "csc failed ($LASTEXITCODE)" }
"Built $(Join-Path $root 'VIBECHECK.exe')"
