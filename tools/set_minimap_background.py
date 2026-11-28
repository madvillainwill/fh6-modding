"""Choose the terrain layer while retaining the driving HUD camera and overlays."""

import argparse
import base64
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_minimap_vanilla_variants import repack  # noqa: E402


HUD_PROFILE = 'MapProfiles/MapProfileBrioHud.xml'
PAUSE_PROFILE = 'MapProfiles/MapProfileBrioPause.xml'
HUD_CONTROL = 'Controls/HUDAnnaControl.xaml'
HUD_ROADS = 'MapProfiles/MapIncludes/MapIncludeHudRoads.xml'
ROAD_TINTS = {'freeway': (109, 108, 104), 'a': (93, 92, 89), 'b': (80, 79, 76)}
SAVED_PAINT = re.compile(r'<!-- VML road paint: ([rgba]="\d+"(?: [rgba]="\d+")*) -->'
                         r'(<[^<>]+/>)')
MASKED_MAP = '<local:FZMaterial Style="{StaticResource A_Style_FZMaterial_MapOpacity}">'
OPAQUE_MAP = '<local:FZMaterial Color="#00000000"> <!-- VML Classic: unmasked driving terrain -->'
HUD_TILES = re.compile(r'<Symbolizer type="tiles_fow" sort_order="0">.*?</Symbolizer>\s*'
                       r'<Symbolizer type="tiles_fow" sort_order="1">.*?</Symbolizer>', re.S)
SAVED_TILES = re.compile(r'<!-- VML saved HUD tiles: ([A-Za-z0-9+/=]+) -->\r?\n'
                         r'<Symbolizer type="tiles_fow" sort_order="[02]">.*?</Symbolizer>', re.S)


def single(pattern, text, label):
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise ValueError(f'Expected one {label}, found {len(matches)}')
    return matches[0]


def set_road_paint(text, soft):
    # Restore just the paint channels. Road widths can be rebaked independently.
    def restore(match):
        tag = match[2]
        for channel, value in re.findall(r'([rgba])="(\d+)"', match[1]):
            tag = re.sub(fr'\b{channel}="\d+"', f'{channel}="{value}"', tag)
        return tag

    text = SAVED_PAINT.sub(restore, text)
    if not soft:
        return text

    def paint(tag, channels, replacement):
        match = single(re.compile(channels), tag, 'road colour channels')
        return (f'<!-- VML road paint: {match.group()} -->' + tag[:match.start()]
                + replacement + tag[match.end():])

    for rank, (red, green, blue) in ROAD_TINTS.items():
        tag = single(re.compile(fr'<Resource key="color_vccc_road_{rank}" [^>]+/>'), text, rank)
        tinted = paint(tag.group(), r'r="\d+" g="\d+" b="\d+" a="\d+"',
                       f'r="{red}" g="{green}" b="{blue}" a="255"')
        text = text[:tag.start()] + tinted + text[tag.end():]

    for name in ('a roads', 'b roads', 'freeways'):
        group = single(re.compile(fr'<Group name="{name}"\s*>.*?</Group>', re.S), text, name)
        coverage = single(re.compile(r'<Symbolizer type="line_alphaonly(?:_fow)?".*?</Symbolizer>', re.S),
                          group.group(), f'{name} coverage')

        def soften(match):
            alpha = int(match['alpha'])
            return paint(match.group(), r'a="\d+"', f'a="{round(alpha * 0.35)}"')

        softer, count = re.subn(r'<(?:ColourPrimary|ColourSecondary|ColorUnrevealed) [^>]*?\ba="(?P<alpha>\d+)"\s*/>',
                                soften, coverage.group())
        if count not in (2, 3):
            raise ValueError(f'Unexpected {name} coverage colours')
        text = text[:group.start() + coverage.start()] + softer + text[group.start() + coverage.end():]
    return text


def restore_hud_tiles(profile):
    if 'VML saved HUD tiles:' not in profile:
        return profile
    match = single(SAVED_TILES, profile, 'saved HUD tile block')
    tiles = base64.b64decode(match.group(1), validate=True).decode('utf-8')
    if not HUD_TILES.fullmatch(tiles):
        raise ValueError('Saved HUD tiles do not match the expected original tile block')
    return profile[:match.start()] + tiles + profile[match.end():]


def set_artwork(profile, pause_profile, mode):
    profile = restore_hud_tiles(profile)
    if mode == 'hud':
        return profile

    fog = single(re.compile(r'<Group name="FogOfWar">.*?</Group>', re.S), profile, 'HUD artwork group')
    original = single(HUD_TILES, fog.group(), 'original HUD tiles')
    if mode == 'classic':
        # Use the HUD's preloaded, unrestricted terrain pass at every driving zoom.
        tile = original.group().split('</Symbolizer>', 1)[0] + '</Symbolizer>'
        colour = single(re.compile(r'<ColourPrimary [^>]+/>'), tile, 'HUD terrain colour')
        tile = tile[:colour.start()] + '<ColourPrimary r="255" g="255" b="255" a="255"/>' + tile[colour.end():]
        tile = re.sub(r'\s*<!--.*?-->', '', tile, flags=re.S)
    else:
        group = single(re.compile(r'<Group name="background">.*?</Group>', re.S),
                       pause_profile, 'pause tile background group').group()
        tile = single(re.compile(r'<Symbolizer type="tiles_fow" sort_order="2">.*?</Symbolizer>', re.S),
                      group, 'pause tile artwork').group()
    if 'resource_key="background_tiles_3"' not in tile:
        raise ValueError('Pause tile artwork does not use the expected level-3 tiles')
    if mode == 'pause-preloaded':
        tile, count = re.subn(r'resource_key="background_textures_3_load_on_demand"',
                              'resource_key="background_textures_3"', tile)
        if count != 1:
            raise ValueError('Pause tile texture source not found once')

    start, end = (fog.start() + offset for offset in original.span())
    saved = base64.b64encode(original.group().encode('utf-8')).decode('ascii')
    newline = '\r\n' if '\r\n' in profile else '\n'
    tile = tile.replace('\r\n', '\n').replace('\n', newline)
    return profile[:start] + f'<!-- VML saved HUD tiles: {saved} -->' + newline + tile + profile[end:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('mode', choices=('hud', 'classic', 'classic-soft', 'pause', 'pause-preloaded'))
    args = parser.parse_args()
    with zipfile.ZipFile(args.archive) as archive:
        raw = archive.read(HUD_PROFILE)
        control = archive.read(HUD_CONTROL)
        roads = archive.read(HUD_ROADS)
        pause_profile = archive.read(PAUSE_PROFILE).decode('utf-8-sig')
    encoding = 'utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf-8'
    try:
        mode = 'classic' if args.mode == 'classic-soft' else args.mode
        updated = set_artwork(raw.decode(encoding), pause_profile, mode).encode(encoding)
        changes = {}
        # Decoding with utf-8 preserves a leading BOM on the round trip.
        road_paint = set_road_paint(roads.decode('utf-8'), args.mode == 'classic-soft').encode('utf-8')
        if road_paint != roads:
            ET.fromstring(road_paint)
            changes[HUD_ROADS] = road_paint
        if updated != raw:
            ET.fromstring(updated)
            changes[HUD_PROFILE] = updated
        source, target = (MASKED_MAP, OPAQUE_MAP) if mode == 'classic' else (OPAQUE_MAP, MASKED_MAP)
        if control.count(source.encode()) + control.count(target.encode()) != 1:
            raise ValueError('Expected one driving map material')
        if source.encode() in control:
            changes[HUD_CONTROL] = control.replace(source.encode(), target.encode())
        if changes:
            repack(str(args.archive), str(args.archive), changes)
    except (ValueError, ET.ParseError) as error:
        parser.error(str(error))
    print(f'Minimap artwork: {args.mode}')


if __name__ == '__main__':
    main()
