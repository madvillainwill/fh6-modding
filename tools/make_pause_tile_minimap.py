"""Prototype the pause tile's north-up camera in the driving HUD.

Run on a minimap UI.zip with separate scratch output. The new view shares
the HUD's tracking and map context; only the main map renderer uses it.
"""
import argparse
from pathlib import Path
import re
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_minimap_vanilla_variants import repack  # noqa: E402


HUD = "Controls/HUDAnnaControl.xaml"
CAMERA = re.compile(r'<local:MapViewControllerTrackingMiniMap\s+x:Name="MiniMapView"[^>]*?/>')
RENDERER = re.compile(r'<local:MapCustomRenderElement\b[^>]*\bx:Name="PART_MapCustomRenderElement"[^>]*?/>')
TRACKING_ATTRIBUTES = ("ElementToTrack", "ViewContextDataSource")


def once(pattern, text):
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise ValueError(f"Expected one match for {pattern.pattern}, got {len(matches)}")
    return matches[0]


def make_hud(text, distance):
    camera = once(CAMERA, text)
    renderer = once(RENDERER, text)
    if 'x:Name="VCCC_PauseTileView"' in text:
        raise ValueError("Source already includes the pause-tile prototype")
    tag = renderer.group()
    if 'MapProfile="hud"' not in tag or 'MapView="{Binding ElementName=MiniMapView}"' not in tag:
        raise ValueError("Source must use the standard HUD map renderer")

    tracking = [
        once(re.compile(rf'\b{name}="[^"]+"'), camera.group()).group()
        for name in TRACKING_ATTRIBUTES
    ]
    # Stock Japan pause-tile camera settings. Use the HUD camera class
    # so its native tracking bindings remain available during gameplay.
    new_camera = (
        '<local:MapViewControllerTrackingMiniMap x:Name="VCCC_PauseTileView"\n'
        '    IsRotatedToCarHeading="false" MinElevation="0" MaxElevation="0"\n'
        '    PositionInViewportX="0" PositionInViewportY="-0.1" MinFOV="90" MaxFOV="90"\n'
        f'    MinDistance="{distance}" MaxDistance="{distance}"\n'
        f'    {tracking[0]}\n'
        f'    {tracking[1]}/>'
    )
    new_tag = tag.replace('MapProfile="hud"', 'MapProfile="brio_pause"').replace(
        'ElementName=MiniMapView}', 'ElementName=VCCC_PauseTileView}'
    )
    newline = "\r\n" if "\r\n" in text else "\n"
    text = text[:renderer.start()] + new_tag + text[renderer.end():]
    return text[:camera.end()] + newline + new_camera.replace("\n", newline) + text[camera.end():]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, help="new UI.zip under the repository's work/ folder")
    parser.add_argument("--distance", type=int, default=650, choices=range(100, 1501),
                        metavar="100-1500", help="camera distance (default: 650, the Japan pause tile)")
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    scratch = Path(__file__).resolve().parents[1] / "work"
    if output == source or not output.is_relative_to(scratch) or output.exists():
        parser.error("output must be a new scratch ZIP under work/")

    with zipfile.ZipFile(source) as archive:
        raw = archive.read(HUD)
        archive.getinfo("MapProfiles/MapProfileBrioPause.xml")
    encoding = "utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
    try:
        new_hud = make_hud(raw.decode(encoding), args.distance).encode(encoding)
    except ValueError as error:
        parser.error(str(error))
    output.parent.mkdir(parents=True, exist_ok=True)
    repack(str(source), str(output), {HUD: new_hud})
    print(f"Built {output}")


if __name__ == "__main__":
    main()

