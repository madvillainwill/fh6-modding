# VCCC-MenuMusic-Trance

Our own music on the start menu (the Continue / Options screen), in the game's real start-menu music slot, so it starts with the screen and the game fades it out when you hit Continue.

- **The track:** vibecheck synth-trance theme: supersaw pads, a plucky 16th arp with ping-pong delay, rolling bass, soft kick, a short lead hook. A minor (Am F C G), ~123 BPM, 56-bar loop. Written from scratch in code, no samples, nothing borrowed. Preview: `docs\` / `work\music\`.
- **How:** replaces `media\audio\fmodbanks\GLB_RadioPressStart.assets.bank`: the vanilla bank's metadata with our track as plain PCM16 inside (FMOD plays that fine; no FMOD encoder needed). Levelled to -15 dBFS RMS so it doesn't blast you. `media\` layer because the game never looks in `mediapc` for audio.
- **Option of SilentStartMenu** (same file): pick silence, phonk or trance in the menu; it switches for you.
- **Rebuild** (the bank isn't in Git, it's ~42 MB):
  `python -I tools\make_synth.py work\music\vibecheck_theme_v1.wav`, then
  `python -I tools\make_menu_bank.py <vanilla GLB_RadioPressStart.assets.bank> <that wav> mods\VCCC-MenuMusic-Trance\media\audio\fmodbanks\GLB_RadioPressStart.assets.bank`
  (the vanilla bank is in `backups\vanilla\media\audio\fmodbanks\` once SilentStartMenu has been installed).
- A game repair or update puts the original bank back; press F in the menu.
- **Contains no code.** Untested in game (2026-11-15).
