"""Writes the themed loading-screen storyboards (tools/storyboards/*.json) for
render_welcome.py --storyboard. Shot refs are "<folder>:<index>" with the index from
tools/contact_sheet.py (PNG files sorted by name), W = the welcome-screen folder,
R = the older sitegfx folder (2025 = Forza Horizon 5 days, 2026-07 = early FH6).

Each group is one slow camera move over 1-3 shots of the same car / session; zoom
in, zoom out and pan direction alternate so consecutive groups don't feel samey.

python -I tools/make_storyboards.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIRS = {'W': r'Z:\sitegfx\wwelcomescreen', 'R': r'Z:\sitegfx'}
MOVES = [((1.06, 1.15), (-0.6, 0.4)), ((1.16, 1.06), (0.5, -0.5)), ((1.06, 1.14), (0.4, -0.4)), ((1.15, 1.06), (-0.5, 0.5))]

THEMES = {
    # slot -> (name, groups); slots are the game's six loading videos
    'pgc3600_loading_1': ('snowline', [            # the blue Hakosuka in the snow, then after dark
        ['W:0', 'W:3'], ['W:1', 'W:5'], ['W:2', 'W:4'], ['W:21', 'W:22'], ['W:23', 'W:24'], ['W:45', 'W:46', 'W:47']]),
    'pgc3601_loading_2': ('purple-reign', [        # black/purple Z on the snow road + the purple R34 era
        ['W:7', 'W:6'], ['W:8', 'W:9'], ['W:10', 'W:11', 'W:12'], ['W:27', 'W:28', 'W:39'],
        ['R:32', 'R:33'], ['R:34', 'R:35', 'R:36'], ['R:31', 'R:27'], ['R:40', 'R:41', 'R:42']]),
    'pgc3602_loading_3': ('night-shift', [         # night runs, rain, the convoy in the wet
        ['R:0', 'R:5'], ['R:2', 'R:1'], ['R:3', 'R:4', 'R:44'], ['W:62', 'W:63'],
        ['W:64', 'W:65', 'W:67'], ['R:37', 'R:38', 'R:39'], ['R:28', 'R:29', 'R:30'], ['W:60', 'W:61', 'W:66']]),
    'pgc3604_loading_5': ('red-line', [            # everything red: the fastback, the FD/C4 at the port, the red S13
        ['W:14', 'W:13'], ['W:15', 'W:19'], ['W:20'], ['W:53', 'W:57'],
        ['W:54', 'W:55', 'W:56'], ['W:58', 'W:59'], ['W:36', 'W:37', 'W:38'], ['W:34', 'W:35']]),
    'pgc3605_loading_6': ('tandem', [              # drift trains and team liveries
        ['W:30', 'W:31', 'W:32'], ['W:40', 'W:41', 'W:42'], ['W:48', 'W:49'], ['W:50', 'W:51', 'W:52'],
        ['W:16', 'W:17', 'W:18'], ['W:33', 'W:35'], ['W:25', 'W:26'], ['W:43', 'W:44', 'W:29']]),
    'pgc3606_loading_7': ('throwback', [           # Forza Horizon 5 days, where the vibecheck look started
        ['R:11', 'R:12', 'R:13'], ['R:14', 'R:15'], ['R:16', 'R:17', 'R:18'], ['R:19', 'R:20'],
        ['R:21', 'R:22', 'R:23'], ['R:24', 'R:25'], ['R:26', 'R:8'], ['R:7', 'R:6']]),
}


def main():
    out = os.path.join(ROOT, 'tools', 'storyboards')
    os.makedirs(out, exist_ok=True)
    for slot, (name, groups) in THEMES.items():
        sb = {'name': name, 'slot': slot, 'dirs': DIRS,
              'groups': [{'shots': g, 'zoom': list(MOVES[i % 4][0]), 'pan': list(MOVES[i % 4][1])} for i, g in enumerate(groups)]}
        p = os.path.join(out, f'{name}.json')
        json.dump(sb, open(p, 'w', encoding='utf-8'), indent=1)
        print(f'{p}: {slot}, {len(groups)} groups, {sum(len(g) for g in groups)} shots')


if __name__ == '__main__':
    main()
