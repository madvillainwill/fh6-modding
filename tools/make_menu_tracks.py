"""Your own songs as start-menu music options, one mod per song (VCCC-MenuMusic-<Name>, options of SilentStartMenu).

Drop mp3s in the shared Drive folder (or pass another folder), run this, and each one becomes a pick in the
installer next to Phonk / Trance / Silent. The game only ever plays one song from that slot, so it's one per mod,
no shuffle. It fades out on Continue by itself, same as its own track.

Each song: mp3 -> 48 kHz stereo wav (ffmpeg) -> tools/make_menu_bank.py into a copy of the vanilla bank.
The banks are big and the songs aren't ours, so mods/VCCC-MenuMusic-*/media/ stays out of Git.

python -I tools/make_menu_tracks.py ["G:\\My Drive\\FORZA-GOOGLEDRIVE"]
"""
import json
import os
import re
import shutil
import subprocess
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_path  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else r'G:\My Drive\FORZA-GOOGLEDRIVE'
WORK = os.path.join(ROOT, 'work', 'music')
VANILLA = os.path.join(WORK, 'GLB_RadioPressStart.vanilla.assets.bank')
BANK = os.path.join('media', 'audio', 'fmodbanks', 'GLB_RadioPressStart.assets.bank')


PRETTY = {'evilfantasy': 'EvilFantasy', 'deadbat': 'DeadBat'}   # word breaks the file names don't have
FADE_IN = 11.0  # seconds: the songs ease in slowly instead of starting cold
GAIN = 0.3      # 30% volume: at full level the menu songs drowned everything out (half was still loud)


def nice(stem):
    # 'freddie_endless_sea' -> 'EndlessSea'; 'sb_opana' -> 'Opana' (drops the artist tag before the first _)
    parts = stem.split('_')
    if len(parts) > 1 and len(parts[0]) <= 8:
        parts = parts[1:]
    name = ''.join(p[:1].upper() + p[1:] for p in re.split(r'[_\s-]+', '_'.join(parts)) if p)
    return PRETTY.get(name.lower(), name)


def main():
    os.makedirs(WORK, exist_ok=True)
    if not os.path.exists(VANILLA):
        # keep our own copy of the stock bank: the backup under backups\vanilla goes away if SilentStartMenu is removed
        for cand in (os.path.join(ROOT, 'backups', 'vanilla', BANK), os.path.join(game_path.content(), BANK)):
            if os.path.exists(cand) and os.path.getsize(cand) > 8_000_000:
                shutil.copyfile(cand, VANILLA)
                break
        else:
            raise SystemExit('no vanilla GLB_RadioPressStart.assets.bank to start from')
    if os.path.isdir(SRC):
        songs = sorted(f for f in os.listdir(SRC) if f.lower().endswith('.mp3'))
    else:
        # Drive not mounted: rebuild from the wavs an earlier run left in work/music
        print(f'{SRC} not reachable; using the wavs already in {WORK}')
        songs = sorted(f[:-4] + '.mp3' for f in os.listdir(WORK)
                       if f.endswith('.wav') and os.path.isdir(os.path.join(ROOT, 'mods', f'VCCC-MenuMusic-{nice(f[:-4])}')))
    if not songs:
        raise SystemExit(f'no mp3s in {SRC}')
    for f in songs:
        stem = os.path.splitext(f)[0]
        name = nice(stem)
        wav = os.path.join(WORK, stem + '.wav')
        if os.path.isdir(SRC):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(SRC, f), '-ar', '48000', '-ac', '2', '-sample_fmt', 's16', wav], check=True)
        mod = os.path.join(ROOT, 'mods', f'VCCC-MenuMusic-{name}')
        out = os.path.join(mod, BANK)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'make_menu_bank.py'), VANILLA, wav, out, '--fade-in', str(FADE_IN), '--gain', str(GAIN)], check=True)
        meta = os.path.join(mod, 'mod.json')
        if not os.path.exists(meta):
            json.dump({'order': 80, 'variantOf': 'SilentStartMenu', 'title': f'VCCC-MenuMusic-{name}',
                       'summary': f'"{stem}" on the start menu; the game fades it out when you hit Continue.'},
                      open(meta, 'w', encoding='utf-8'), separators=(',', ':'))
        print(f'{f} -> {out} ({os.path.getsize(out) / 1e6:.1f} MB)')


if __name__ == '__main__':
    main()
