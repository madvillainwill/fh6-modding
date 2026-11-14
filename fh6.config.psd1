@{
    # Folder that holds forzahorizon6.exe. 'auto' finds it by itself: any
    # '...6\Content' folder (Xbox app) or '...\steamapps\common\...6' (Steam)
    # containing forzahorizon6.exe. Put a real path here only to override that.
    GamePath    = 'auto'

    # Where original game files are copied before a mod overwrites them, and
    # where install records live. Relative to this file. Ignored by Git.
    BackupRoot  = 'backups'

    # File manifests of the game folder (tracked in Git so updates can be diffed).
    # Relative to this file.
    SnapshotDir = 'snapshots'

    # Process name that must not be running while files are deployed or restored.
    GameProcess = 'forzahorizon6'
}
