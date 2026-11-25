// VML.exe (ViBECHECK Mod Loader): double-click launcher for the mod installer window (scripts\Install-Gui.ps1), same as Install-Mods.cmd.
// /define:SEASONS = VML-Seasons.exe (scripts\Install-Seasons.ps1: the same window with the seasons).
// The other looks, one switch each: /define:RETRO = VML-ViBECiTY.exe
// (scripts\Install-Retro.ps1, the ViBECiTY look), /define:NIGHTDRIVE = VML-NiGHTDRiVE.exe (scripts\Install-NightDrive.ps1).
// No console of its own: starts Windows PowerShell hidden, in STA mode for WPF; ExecutionPolicy Bypass is for this one run only.
// The text menu (scripts\Mod-Menu.ps1) is one click away inside the window.
using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

class Launcher
{
    [STAThread]
    static int Main()
    {
#if SEASONS
        const string script = "Install-Seasons.ps1", exe = "VML-Seasons.exe";
#elif RETRO
        const string script = "Install-Retro.ps1", exe = "VML-ViBECiTY.exe";
#elif NIGHTDRIVE
        const string script = "Install-NightDrive.ps1", exe = "VML-NiGHTDRiVE.exe";
#else
        const string script = "Install-Gui.ps1", exe = "VML.exe";
#endif
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string gui = Path.Combine(root, "scripts", script);
        if (!File.Exists(gui))
        {
            MessageBox.Show(@"Can't find scripts\" + script + " next to " + exe + ". Keep the exe in the mod pack folder.", "VML");
            return 1;
        }
        var psi = new ProcessStartInfo("powershell.exe",
            "-NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File \"" + gui + "\"");
        psi.UseShellExecute = false;
        psi.CreateNoWindow = true;
        psi.WorkingDirectory = root;
        Process.Start(psi);
        return 0;
    }
}
