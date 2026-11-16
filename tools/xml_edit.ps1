<#
.SYNOPSIS
  Careful text edits for game XAML/XML, used when building mod updates.
  Each edit has to match exactly the expected number of times (default 1) or
  the whole run stops. When a game update has moved things around you find
  out here, not from a half-edited file in the game. The file's BOM and line
  endings are kept. Save-GameText then re-reads the saved file as [xml] and
  throws if it doesn't parse (the file is already written by then). Some
  stock XAML never parsed strictly to begin with, since the game's parser is
  lenient; those files trip that check whatever you do to them.

  Dot-source it, then:
    $t = Read-GameText $path
    $t = Edit-Exact $t 'old text' 'new text'
    $t = Edit-Regex $t '(?m)^([ \t]*)<Foo />' '$1<Bar />'
    Save-GameText $path $outPath $t
#>

# ReadAllText drops the BOM; Save-GameText puts it back if the original had one
function Read-GameText([string]$Path) {
    [IO.File]::ReadAllText($Path)
}

function Save-GameText([string]$LikePath, [string]$OutPath, [string]$Text) {
    $b = [IO.File]::ReadAllBytes($LikePath)
    $bom = $b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF
    [IO.File]::WriteAllText($OutPath, $Text, (New-Object Text.UTF8Encoding($bom)))
    try { [xml]([IO.File]::ReadAllText($OutPath)) | Out-Null } catch { throw "XML no longer parses after editing $OutPath : $($_.Exception.Message)" }
}

# for callers adding lines: use whatever line ending the file already has
function Get-NewLine([string]$Text) { if ($Text.Contains("`r`n")) { "`r`n" } else { "`n" } }

function Edit-Exact([string]$Text, [string]$Old, [string]$New, [int]$Count = 1) {
    $n = ([regex]::Matches($Text, [regex]::Escape($Old))).Count
    if ($n -ne $Count) { throw "expected $Count match(es), found $n : $Old" }
    $Text.Replace($Old, $New)
}

function Edit-Regex([string]$Text, [string]$Pattern, [string]$Replacement, [int]$Count = 1) {
    $n = ([regex]::Matches($Text, $Pattern)).Count
    if ($n -ne $Count) { throw "expected $Count match(es), found $n : $Pattern" }
    [regex]::Replace($Text, $Pattern, $Replacement)
}

function Edit-InBlock([string]$Text, [string]$BlockPattern, [scriptblock]$Edit) {
    # Runs $Edit on the one region matching $BlockPattern ($Edit gets the block text, returns the new text).
    # For when the same line turns up in several places and only one of them should change.
    $m = [regex]::Matches($Text, $BlockPattern)
    if ($m.Count -ne 1) { throw "block found $($m.Count) times: $BlockPattern" }
    $new = & $Edit $m[0].Value
    $Text.Substring(0, $m[0].Index) + $new + $Text.Substring($m[0].Index + $m[0].Length)
}
