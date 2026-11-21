"""Copy the stock visual config files used by cut-content-data.md into work/knowledge_x/cut-data/stock/.
Read-only on the game folder. A file a mod has replaced in media/ is taken from backups/vanilla/ instead,
so the copies are always the stock versions. Run with python -I from anywhere."""
import os, shutil, sys, zipfile
REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'tools'))
import game_path  # noqa: E402

M = game_path.media()
V = os.path.join(REPO, 'backups', 'vanilla', 'media')
OUT = os.path.join(REPO, 'work', 'knowledge_x', 'cut-data', 'stock')
LOOSE = """tracks/DefaultTrackSettings.xml tracks/HomeSpace02TrackSettings.xml tracks/homespace02/TrackSettings.xml
tracks/brio/distanttrees/autumn_distant_tree_templates.xml tracks/brio/distanttrees/spring_distant_tree_templates.xml
tracks/brio/distanttrees/summer_distant_tree_templates.xml tracks/brio/distanttrees/winter_distant_tree_templates.xml
tracks/brio/oceanbounds.xml tracks/brio/CropLayouts.txt tracks/brio/BuildSettingsInfo.txt
weather/Presets.xml weather/Presets_Island.xml weather/SkyZonesEffectsDefinitions.xml weather/StormEffects.xml
timeofday/TimeOfDay.xml timeofday/TimeOfDayA.xml timeofday/TimeOfDayB.xml lensflare/LensFlares.xml dynamicpost/Presets.xml
cars/_library/DefaultLightControllers.xml cars/_library/GlobalCarAttributes.xml cars/_library/IKAnchorBones.xml
cars/_library/InterVehicleEmissiveBalancing.xml cars/_library/SecondaryMotionSystem.xml cars/_library/ShakeBones.xml
PhotoModeEffectPresets.xml ThumbnailCamSettings.xml DefaultOverlaysHierarchy.xml THPConfig.xml TargetHardwareProfiler.xml
stripped/gs/instancebudget.xml stripped/gs/routebudget.xml openworld/brio/aidensities/DensityValues_Default.xml""".split()
ZIPS = ['Sky.zip', 'Particles.zip', 'Performance.zip', 'Water.zip', 'PopcornFX.zip', 'postEffects.zip',
        'WeatherTextures.zip', 'displaymappers.zip', 'colourgrades.zip']

for rel in LOOSE:
    v = os.path.join(V, rel)
    src = v if os.path.exists(v) else os.path.join(M, rel)
    dst = os.path.join(OUT, 'loose', rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    print('vanilla' if src == v else 'media  ', rel)
for z in ZIPS:
    zf = zipfile.ZipFile(os.path.join(M, z)); n = 0
    for i in zf.infolist():
        if i.filename.endswith('/'):
            continue
        if os.path.splitext(i.filename)[1].lower() in ('.xml', '.txt', '.ini', '.json', '.csv', '.lut', ''):
            d = os.path.join(OUT, 'zips', z[:-4], i.filename)
            os.makedirs(os.path.dirname(d), exist_ok=True)
            open(d, 'wb').write(zf.read(i)); n += 1
    print(z, n, 'entries')
for z in sorted(os.listdir(os.path.join(M, 'hdrskies'))):
    if z.lower().endswith('.zip'):
        zf = zipfile.ZipFile(os.path.join(M, 'hdrskies', z))
        for i in zf.infolist():
            if i.filename.endswith('.xml'):
                d = os.path.join(OUT, 'hdrskies', z[:-4] + '_FrameData.xml')
                os.makedirs(os.path.dirname(d), exist_ok=True)
                open(d, 'wb').write(zf.read(i))
