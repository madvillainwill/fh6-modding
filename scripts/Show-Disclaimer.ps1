# Shows the alpha disclaimer before any installer window opens.
# Exit 0 = OK pressed (go on), exit 1 = Cancel (the installer stops).
param([switch]$Test)

$text = @'
This installer is in alpha. If a game update undid your mods, open Tools and choose Fix after game update. To uninstall the pack, choose Remove all. If anything remains installed, check the loader log before retrying.

Some mods need extra files too, like the sound overhaul (grab it from the RevoSound team) and custom loading screens (bring your own).

Found a bug, got a suggestion, or have a question? Hit up will@vibecheckcarclub.net.

Thanks for testing!
'@

if ($Test) { $text; exit 0 }

Add-Type -AssemblyName System.Windows.Forms
$r = [System.Windows.Forms.MessageBox]::Show(
    $text,
    'ViBECHECK Mod Loader - alpha',
    [System.Windows.Forms.MessageBoxButtons]::OKCancel,
    [System.Windows.Forms.MessageBoxIcon]::Warning)

if ($r -eq [System.Windows.Forms.DialogResult]::OK) { exit 0 }
exit 1
