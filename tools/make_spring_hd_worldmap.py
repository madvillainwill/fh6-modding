"""Spring HD map art on the big maps too (test): the world map and the pause map ask for the level-4 tiles.

The driving minimap already draws them (the mod's loose MapProfileBrioHud.xml). The world map (profile brio) and the
pause map (brio_pause) still stop at level 3. This writes loose copies of those two profiles into the Spring HD mod,
taken from the staged minimap zip, each with:
  - the two keys the driving profile uses (spring_hd_tiles 16x16, spring_hd_textures ...\\4.png, loaded on demand)
  - one more tiles pass on top of level 3 (sort order 3, low priority, drawn when it has loaded), with the same tint
    the level-3 pass carries in that zip, so the two layers match
Level 3 stays underneath as the fallback; nothing else in the profiles changes.

Rebuild after the minimap zip's map profiles change (the loose copies win over the zip).

python -I tools/make_spring_hd_worldmap.py [--mod mods/SpringTerrainHDTest] [--zip mods/VCCC-Minimap/mediapc/UI.zip]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARK = 'Spring HD map art'
KEYS = ('<ResourceGroup> <!-- {m}: level 4 -->{nl}'
        '{i}    <Resource key="spring_hd_tiles" horizontal="16" vertical="16"/>{nl}'
        '{i}    <Resource key="spring_hd_textures" value="Data_Bound\\Map_Brio_[season]\\4.png" load_on_demand="True"/>{nl}'
        '{i}</ResourceGroup>')
TINT = re.compile(r'<Texture resource_key="background_textures_3_load_on_demand" />\s*(<ColourPrimary [^>]*/>)')


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def hd_pass(tint, ind, nl):
    rows = [f'<Symbolizer type="tiles_fow" sort_order="3" wait_for_load="false"> <!-- {MARK}: level 4 over level 3 -->',
            f'    <Texture resource_key="spring_hd_textures" /> {tint}',
            '    <TexturePriority value="low" load_in_background="true" />',
            '    <Tiles resource_key="spring_hd_tiles"/>',
            '    <TransformScale resource_key="background_size" order="0" />',
            '    <TransformIconPosition order="10000"/>',
            '    <TransformTranslate resource_key="background_offset" order="10" />',
            '    <Season resource_key="texture_season_replace_string" />',
            '</Symbolizer>']
    return nl.join(ind + r for r in rows)


def tint_of(text, what):
    m = TINT.search(text)
    if not m:
        print(f'  {what}: level-3 pass carries no tint, using none')
        return '<ColourPrimary r="255" g="255" b="255" a="255" />'
    return m[1]


def pause(t):
    nl = '\r\n' if '\r\n' in t else '\n'
    close = re.compile(r'( *)</IncludeGroup>')
    l3 = re.compile(r'( *)<Symbolizer type="tiles_fow" sort_order="2">.*?</Symbolizer>', re.S)
    if len(close.findall(t)) != 1 or len(l3.findall(t)) != 1:
        raise SystemExit('pause profile: include group or level-3 pass not found once')
    tint = tint_of(t, 'pause map')
    t = l3.sub(lambda m: m[0] + nl + hd_pass(tint, m[1], nl), t)
    return close.sub(lambda m: m[0] + nl + nl + m[1] + KEYS.format(m=MARK, nl=nl, i=m[1]), t)


def world(t, common):
    nl = '\r\n' if '\r\n' in t else '\n'
    spot = re.compile(r'( *)<Debug>')
    if len(spot.findall(t)) < 1 or t.count('<Profile name="brio">') != 1:
        raise SystemExit('world profile: brio profile or its Debug block not found')
    tint = tint_of(common, 'world map')
    first = spot.search(t, t.index('<Profile name="brio">'))
    i = first[1]
    block = (i + KEYS.format(m=MARK, nl=nl, i=i) + nl + nl
             + f'{i}<Group name="background_hd"> <!-- {MARK} -->{nl}' + hd_pass(tint, i + '    ', nl) + nl
             + f'{i}    <Filter tag="identity" value="z" />{nl}{i}</Group>{nl}{nl}')
    return t[:first.start()] + block + t[first.start():]


def main():
    mod = os.path.join(ROOT, arg('--mod', os.path.join('mods', 'SpringTerrainHDTest')))
    zpath = os.path.join(ROOT, arg('--zip', os.path.join('mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')))
    out = os.path.join(mod, 'mediapc', 'UI', 'MapProfiles')
    with zipfile.ZipFile(zpath) as z:
        raw = {n: z.read(f'MapProfiles/{n}') for n in ('MapProfileBrio.xml', 'MapProfileBrioPause.xml')}
        common = z.read('MapProfiles/MapIncludes/MapIncludeMainCommon.xml').decode('utf-8-sig')
    for name, fn in (('MapProfileBrioPause.xml', pause), ('MapProfileBrio.xml', lambda t: world(t, common))):
        bom = raw[name].startswith(b'\xef\xbb\xbf')
        new = fn(raw[name].decode('utf-8-sig'))
        with open(os.path.join(out, name), 'wb') as f:
            f.write((b'\xef\xbb\xbf' if bom else b'') + new.encode('utf-8'))
        print(f'{name}: level-4 pass added ({new.count(MARK)} marks)')


if __name__ == '__main__':
    main()
