// VIBECHECK.exe: double-click launcher for the mod menu (same as Install-Mods.cmd).
// Runs scripts\Mod-Menu.ps1 next to the exe in this console window; ExecutionPolicy Bypass is for this one run only.
using System;
using System.Diagnostics;
using System.IO;

class Launcher
{
    static int Main()
    {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string menu = Path.Combine(root, "scripts", "Mod-Menu.ps1");
        Console.Title = "VIBECHECK - FH6 mods";
        if (!File.Exists(menu))
        {
            Console.WriteLine(@"Can't find scripts\Mod-Menu.ps1 next to VIBECHECK.exe. Keep the exe in the mod pack folder.");
            Console.ReadKey(true);
            return 1;
        }
        var psi = new ProcessStartInfo("powershell.exe",
            "-NoProfile -ExecutionPolicy Bypass -File \"" + menu + "\"");
        psi.UseShellExecute = false;
        psi.WorkingDirectory = root;
        int code = 0;
        using (var p = Process.Start(psi)) { p.WaitForExit(); code = p.ExitCode; }
        Console.WriteLine();
        Console.Write("Press any key to close...");
        Console.ReadKey(true);
        return code;
    }
}
