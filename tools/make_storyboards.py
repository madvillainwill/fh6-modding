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


# The second wave, from the club's own captures all over the PC (Game Bar, OneDrive
# screenshots, the FH5 archive). tools/club_shots.py copies the picks into work/club_shots as
# c<id>.png (ids from the media sweep), so refs are "C:c0175". These share slots with the six
# above: T swaps the files in when you pick one (the game only has six loading videos).
CLUB = {'C': 'work/club_shots'}
EXTRA = [
    ('pgc3600_loading_1', 'golden-hour', [         # sunsets, harbour glow, the teal Hakosuka at golden hour
        ['C:c0398', 'C:c0404'], ['C:c0402', 'C:c0403'], ['C:c0175', 'C:c0176'], ['C:c0182', 'C:c0185'],
        ['C:c0528', 'C:c0534'], ['C:c0535', 'C:c0536'], ['C:c0545', 'C:c0547', 'C:c0550'], ['C:c0258', 'C:c0259'], ['C:c0647', 'C:c0644']]),
    ('pgc3601_loading_2', 'sakura', [              # cherry blossom, ginkgo, autumn touge, temple towns
        ['C:c0320', 'C:c0321'], ['C:c0724', 'C:c0725'], ['C:c0106', 'C:c0107'], ['C:c0364', 'C:c0365', 'C:c0366'],
        ['C:c0288', 'C:c0289', 'C:c0290'], ['C:c0051', 'C:c0063', 'C:c0067'], ['C:c0726', 'C:c0727'], ['C:c0179'], ['C:c0370']]),
    ('pgc3604_loading_5', 'neon-nights', [         # LED walls, lamp-lit park drifts, foggy floodlights
        ['C:c0386', 'C:c0387'], ['C:c0476', 'C:c0478', 'C:c0479'], ['C:c0481', 'C:c0483', 'C:c0482'], ['C:c0411', 'C:c0413', 'C:c0412'],
        ['C:c0140', 'C:c0139'], ['C:c0262', 'C:c0264'], ['C:c0469', 'C:c0470'], ['C:c0168', 'C:c0171'], ['C:c0706']]),
    ('pgc3605_loading_6', 'club-colors', [         # the liveries: S13 pair, Mustang, E46, Aston, the snow runway
        ['C:c0014', 'C:c0015'], ['C:c0019', 'C:c0022'], ['C:c0043', 'C:c0044'], ['C:c0161', 'C:c0162', 'C:c0163'],
        ['C:c0053', 'C:c0065'], ['C:c0232', 'C:c0233'], ['C:c0245', 'C:c0246'], ['C:c0523', 'C:c0525'], ['C:c0132', 'C:c0702'], ['C:c0224', 'C:c0609']]),
    ('pgc3606_loading_7', 'mexico', [              # the FH5 years, take two: coast, festival, desert, fireworks
        ['C:c0829', 'C:c0830'], ['C:c0832', 'C:c0833'], ['C:c0836', 'C:c0835'], ['C:c0837', 'C:c0840'], ['C:c0841', 'C:c0888'],
        ['C:c0848', 'C:c0849'], ['C:c0886', 'C:c0887'], ['C:c0913', 'C:c0915'], ['C:c0930', 'C:c0931', 'C:c0932'], ['C:c0960', 'C:c0962']]),
]


def main():
    out = os.path.join(ROOT, 'tools', 'storyboards')
    os.makedirs(out, exist_ok=True)
    for slot, name, groups, dirs in [(s, n, g, DIRS) for s, (n, g) in THEMES.items()] + [(s, n, g, CLUB) for s, n, g in EXTRA]:
        sb = {'name': name, 'slot': slot, 'dirs': dirs,
              'groups': [{'shots': g, 'zoom': list(MOVES[i % 4][0]), 'pan': list(MOVES[i % 4][1])} for i, g in enumerate(groups)]}
        p = os.path.join(out, f'{name}.json')
        json.dump(sb, open(p, 'w', encoding='utf-8'), indent=1)
        print(f'{p}: {slot}, {len(groups)} groups, {sum(len(g) for g in groups)} shots')


if __name__ == '__main__':
    main()
