// VML.exe (ViBECHECK Mod Loader): double-click launcher for the mod installer window (scripts\Install-Gui.ps1), same as Install-Mods.cmd.
// The other looks, one switch each: /define:DRIFT = VML-Drift.exe (scripts\Install-Drift.ps1), /define:RETRO = VML-Retro.exe
// (scripts\Install-Retro.ps1), /define:THROWBACK = VML-Throwback.exe (scripts\Install-Throwback.ps1), /define:BUNNY = VML-Bunny.exe
// (scripts\Install-Bunny.ps1); the rest the same way (/define:ISLAND = VML-Island.exe and on).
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
#if DRIFT
        const string script = "Install-Drift.ps1", exe = "VML-Drift.exe";
#elif RETRO
        const string script = "Install-Retro.ps1", exe = "VML-Retro.exe";
#elif THROWBACK
        const string script = "Install-Throwback.ps1", exe = "VML-Throwback.exe";
#elif BUNNY
        const string script = "Install-Bunny.ps1", exe = "VML-Bunny.exe";
#elif ISLAND
        const string script = "Install-Island.ps1", exe = "VML-Island.exe";
#elif TAPE
        const string script = "Install-Tape.ps1", exe = "VML-Tape.exe";
#elif RALLY
        const string script = "Install-Rally.ps1", exe = "VML-Rally.exe";
#elif DOWNTOWN
        const string script = "Install-Downtown.ps1", exe = "VML-Downtown.exe";
#elif QUEST
        const string script = "Install-Quest.ps1", exe = "VML-Quest.exe";
#elif MOTO
        const string script = "Install-Moto.ps1", exe = "VML-Moto.exe";
#elif RUNNER
        const string script = "Install-Runner.ps1", exe = "VML-Runner.exe";
#elif MEET
        const string script = "Install-Meet.ps1", exe = "VML-Meet.exe";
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
