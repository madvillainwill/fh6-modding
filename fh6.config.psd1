@{
    # Folder that holds forzahorizon6.exe (the Xbox app install's Content folder).
    GamePath    = 'E:\XBOX\Forza Horizon 6\Content'

    # Where original game files are copied before a mod overwrites them,
    # and where install records live. Ignored by Git (large, game-owned files).
    BackupRoot  = 'D:\Modding\FH6\backups'

    # File manifests of the game folder (tracked in Git so updates can be diffed).
    SnapshotDir = 'D:\Modding\FH6\snapshots'

    # Process name that must not be running while files are deployed or restored.
    GameProcess = 'forzahorizon6'
}
