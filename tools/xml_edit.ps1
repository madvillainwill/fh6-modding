<#
.SYNOPSIS
  Safe text edits for game XAML/XML files, used when building mod updates.
  Each edit must match exactly the expected number of times (default 1) or
  the whole run stops, so a changed or unexpected file is never half-edited.
  Keeps the file's BOM and line endings.

  Dot-source it, then:
    $t = Read-GameText $path
    $t = Edit-Exact $t 'old text' 'new text'
    $t = Edit-Regex $t '(?m)^([ \t]*)<Foo />' '$1<Bar />'
    Save-GameText $path $outPath $t
#>

function Read-GameText([string]$Path) {
    [IO.File]::ReadAllText($Path)
}

function Save-GameText([string]$LikePath, [string]$OutPath, [string]$Text) {
    $b = [IO.File]::ReadAllBytes($LikePath)
    $bom = $b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF
    [IO.File]::WriteAllText($OutPath, $Text, (New-Object Text.UTF8Encoding($bom)))
    try { [xml]([IO.File]::ReadAllText($OutPath)) | Out-Null } catch { throw "XML no longer parses after editing $OutPath : $($_.Exception.Message)" }
}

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
    # Applies $Edit (which receives and returns the block text) to the single region matching $BlockPattern.
    $m = [regex]::Matches($Text, $BlockPattern)
    if ($m.Count -ne 1) { throw "block found $($m.Count) times: $BlockPattern" }
    $new = & $Edit $m[0].Value
    $Text.Substring(0, $m[0].Index) + $new + $Text.Substring($m[0].Index + $m[0].Length)
}
