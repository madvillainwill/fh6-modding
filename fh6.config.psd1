@{
    # Folder that holds forzahorizon6.exe. 'auto' goes and finds it: any '...6\Content'
    # folder (Xbox app) or '...\steamapps\common\...6' (Steam) with forzahorizon6.exe in it.
    # Only put a real path here to override that. If that path later goes missing, this
    # config falls back to 'auto' with a warning; a test config refuses instead.
    GamePath    = 'auto'

    # Originals of every file a mod overwrites, plus the install records. Relative to this
    # file, kept out of Git. Lose this folder and Restore-Vanilla has nothing to restore from.
    BackupRoot  = 'backups'

    # Manifests of the game folder, relative to this file. Tracked in Git so one game update
    # can be diffed against the last.
    SnapshotDir = 'snapshots'

    # Deploy and restore refuse to run while this process is up. Swapping files under a
    # running game is asking for trouble.
    GameProcess = 'forzahorizon6'

    # Language for the mod menu: 'auto' follows Windows' display language, or name one that
    # has a file in scripts\lang ('de', 'ja', 'zh-Hans', ...); 'en' forces English. The FH6_LANG
    # environment variable beats this, which is handy for a quick look at another language.
    Language    = 'auto'
}
