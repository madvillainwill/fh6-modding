# VCCC-QuickMenus

Snappier menus: the game's shared menu transitions (elements sliding in/out, tile spreads, the pauses before a menu builds) run at about 40% of their stock time. Nothing is cut to zero, so every animation still plays and finishes, just quicker.

- **File:** `mediapc\UI\Resources\Anthem\Global_Transitions.xaml`, built from the current game's copy by `tools\make_quickmenus.py --factor 0.4` (bigger factor = closer to stock). Rebuild after a game update.
- **Idea:** quick-menu mods are popular on Nexus (e.g. "Quick Menus"); this one is written from scratch from the game's own file.
- Opt-in while it's untested in game. Contains no code.
