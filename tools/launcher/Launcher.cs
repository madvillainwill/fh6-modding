// VML.exe (ViBECHECK Mod Loader): double-click launcher for the mod installer window (scripts\Install-Gui.ps1), same as Install-Mods.cmd.
// Built with /define:RETRO it's VML-Retro.exe instead: the trainer-style window (scripts\Install-Retro.ps1), same as Install-Retro.cmd.
// /define:ARCADE = VML-Arcade.exe (scripts\Install-Arcade.ps1), /define:LOGO = VML-Logo.exe (scripts\Install-Logo.ps1).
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
#if RETRO
        const string script = "Install-Retro.ps1", exe = "VML-Retro.exe";
#elif ARCADE
        const string script = "Install-Arcade.ps1", exe = "VML-Arcade.exe";
#elif LOGO
        const string script = "Install-Logo.ps1", exe = "VML-Logo.exe";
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
