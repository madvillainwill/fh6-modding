# Revolusound

Car audio overhaul: reworked engine, exhaust, intake, turbo and BOV sounds, imported sounds for 217 vehicle entries, custom BOV banks, revised backfires and gearshifts. Contains a code DLL (its audio loader): play offline to be safe.

- **What installs, next to `forzahorizon6.exe`:** `wevtapi.dll` (the pack's own loader, a proxy DLL; it's what makes the game read `mediapc\Audio`), `zipmanifest.user.xml` (registers the 92 imported EngineSynth zips with exact offsets), `revolusound.fmod-banks` (registers the custom BOV banks), and `mediapc\Audio\...` (EngineSynth, ModularCars, Cars, FMODBanks, DistanceModel, Reverb_Templates).
- **Why the DLL matters:** a Process Monitor capture showed the game loads car audio only from `media\audio` and never checks `mediapc\Audio` on its own. Without `wevtapi.dll` the pack does nothing.
- **Shipped unmodified** (2,241 files, from `RST FH6 2.0.1 Main Release.zip`). **Never repack or edit the EngineSynth zips:** the manifest records their exact directory offsets. That's why `mod.json` has `"ownZipLoader": true` (the installer skips its game-layout zip check for this mod).
- **Left out:** the Xbox package's `SplashScreen.png` / `AppWindowSplash.bmp` (the installer refuses them), the pack's `Loading_Spinner.bk2` (it would overwrite VCCC-LoadingLogo), the hidden provenance files and the docs.
- **Untested here.** The authors say the new loader "has not yet been validated" on the Xbox App edition, and that two DLL loaders (this + FastStartup's `version.dll`) aren't guaranteed to coexist. If sounds stay vanilla, look for `fh6_ziploader.log` next to the exe; if the game won't start, remove this mod (and try without FastStartup).
- **Licence:** redistribution isn't allowed, so this folder is gitignored apart from README/mod.json. Grab it from the authors' page (see Credits in the main README).
- Optional extras (Vanilla Backfires, louder gearshifts, lower turbo/transmission/supercharger) are separate downloads; not included.
