// VML.exe (ViBECHECK Mod Loader): double-click launcher for the mod installer window (scripts\Install-Gui.ps1), same as Install-Mods.cmd.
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
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string gui = Path.Combine(root, "scripts", "Install-Gui.ps1");
        if (!File.Exists(gui))
        {
            MessageBox.Show(@"Can't find scripts\Install-Gui.ps1 next to VML.exe. Keep the exe in the mod pack folder.", "VML");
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
