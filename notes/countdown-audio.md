# 3-2-1-GO countdown: where it lives

## Picture
- `Controls/HUD321Control.xaml` in `media/UI.zip`, placed by `Scenes/Anthem/A_NotificationLayer.xaml` (centred, 300 from the top).
- The digits are distance-field textures (`Generated.zip`, `Horizon_C_x0031..9`), "GO" is text. No sound is raised from the XAML.
- Not touched by any of our mods yet. Restyling it = a loose `mediapc/UI/Controls/HUD321Control.xaml` (per-file override; untested for this control).

## Sound
- The race-start beeps are three events in `UI_Notifications.bank` (mapping in `media/audio/UI4Audio.xml` lines 69-71), samples in `media/audio/fmodbanks/UI_Notifications.assets.bank` (22 samples, Vorbis, stereo 48 kHz):
  - `UI_Countdown_Low_x` = sample 19 (0.64 s)
  - `UI_Countdown_High_x` = sample 16 (0.77 s)
  - `UI_Countdown_End_x` = sample 1 (0.98 s)
- Which one plays on 3/2/1 and which on GO is decided in code. Most likely the same sample plays for every digit, so a voice can't say "three", "two", "one" separately: one clip for the digits and one for GO.
- There's no spoken countdown for normal races (only Eliminator and Stunt Party have announcer lines).
- Global bank, loaded from `media\audio` (no mediapc check): a mod replaces the file through Deploy-Mod, like the menu music.

## Why it isn't a drop-in yet
The menu music works because that bank holds one sample and the game accepts PCM16 there. This bank holds 22 Vorbis samples and FSB5 allows one codec per bank, so swapping three of them means either
1. re-encoding our clips as FMOD Vorbis (needs FMOD's encoder or its Vorbis setup-header table), or
2. decoding the other 19 to PCM16 and rebuilding the whole bank as PCM16 (needs a Vorbis decoder that understands FMOD's headers).
Neither is installed here (no pip). Once one is, the installer slot is the same pattern as the menu songs: a "Countdown voice" group of mods, one per clip set, each shipping a rebuilt `UI_Notifications.assets.bank`.

What's needed from you: two short clips, 48 kHz stereo WAV: one for the digits (plays three times, about 0.6 s) and one for GO (about 1 s).
