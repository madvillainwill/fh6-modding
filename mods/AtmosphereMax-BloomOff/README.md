# AtmosphereMax-BloomOff

AtmosphereMax with bloom switched off in the track settings (AtmosphereMax 2.3.1 + its Bloom Off add-on, rebased onto the current game files). Variant of AtmosphereMax; install one or the other. Opt-in.

- **Credit:** AtmosphereMax 2.3.1 and the Bloom Off add-on by their Nexus author (mod 432).
- **Same files as `mods\AtmosphereMax`**, except `tracks\DefaultTrackSettings.xml` also gets Bloom Off's delta (7 lines): bloomEnable 1 -> 0, bloomScale 1.42 -> 0, bloomPersist 4 -> 0, bloomWeights (3.45, 1.42, 12.5, 1.75) -> 0, cockpitBloomEnable 1 -> 0, cockpitBloomScale 0.85 -> 0, cockpitBloomPersist 4 -> 0. See the AtmosphereMax README for everything else, including the **FPS warning** (aggressive preset; FPS collapse fixed in 2.3.1 only for breaking many trees).
- **Not shipped:** Bloom Off's `TimeOfDay\TimeOfDay.xml` (it carries Color Grade's whole TimeOfDay and collides with RosySunsets) and its two HomeSpace TrackSettings (garage lighting). So bloom from the time-of-day curves still applies; to zero that too, edit RosySunsets' own `mediapc\TimeOfDay\TimeOfDay.xml` (separate decision). No NatalSurfaceTypes, no `.txt`.
- **Built by** `tools\make_atmospheremax.py` (rebuild instructions in the AtmosphereMax README). Layer `media\`. Offline only. Untested in game.
