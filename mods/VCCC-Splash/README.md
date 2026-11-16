# VCCC-Splash

Two club shots replace the launch splash images: `SplashScreen.png` (1920×1080, the big image while the game starts) and `AppWindowSplash.bmp` (620×300, the small window splash).

- Built by `tools\make_splash_images.py` from `work\club_shots` (local only), so the images aren't in Git.
- These two files sit in the `Content` root and belong to the Xbox package. Deploy-Mod takes them only because this mod's `mod.json` says `"packageSplash": true`; every other package file stays refused. Backups and undo work as for any mod.
- A Verify/Repair in the Xbox app puts the stock images back; the menu then shows `[needs reinstall]` and **F** brings these back.
- Windows may cache the splash for a launch or two after a change.
