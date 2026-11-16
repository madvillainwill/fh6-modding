"""Writes the themed loading-screen storyboards (tools/storyboards/*.json) for
render_welcome.py --storyboard. Shot refs are "<folder>:<index>" with the index from
tools/contact_sheet.py (PNG files sorted by name), W = the welcome-screen folder,
R = the older sitegfx folder (2025 = Forza Horizon 5 days, 2026-07 = early FH6),
C = the club's captures ("C:c0175", copied into work/club_shots by tools/club_shots.py),
which any theme can use.

Every shot has to show a car clearly as the subject: no empty scenery, no tiny or
far-off cars, no straight-down hood shots, no blurry or HUD/menu frames.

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
    # slot -> (name, groups); slots are the game's six loading videos. W/R refs are the first-wave
    # folders, C refs club captures (re-picked 2026-11-16: every shot a clear car shot)
    'pgc3600_loading_1': ('snowline', [      # the blue Hakosuka in the snow, snowy lots and runs, then after dark
        ['W:0'], ['C:c0073', 'C:c0082', 'C:c0081'], ['C:c0059', 'C:c0060'], ['C:c0028', 'C:c0027'], ['C:c0235'],
        ['C:c0020', 'C:c0017'], ['W:45', 'W:46'], ['C:c0862'], ['C:c0661', 'C:c0664', 'C:c0662'],
        ['W:22', 'W:23', 'W:24']]),
    'pgc3601_loading_2': ('purple-reign', [  # black and purple cars: the Z on the snow road, the purple R34, purple-lit nights
        ['W:7', 'W:28'], ['R:40', 'R:41', 'R:42'], ['C:c0639', 'C:c0642', 'C:c0025'], ['C:c0485'],
        ['C:c0606', 'C:c0490'], ['C:c0877', 'C:c0878'], ['C:c0252'], ['R:32', 'R:33', 'R:34'],
        ['C:c0375', 'C:c0703']]),
    'pgc3602_loading_3': ('night-shift', [   # night runs, rain, wet tarmac and tail-light glow
        ['C:c0238'], ['R:37', 'R:39'], ['C:c0563', 'C:c0573'], ['R:5'], ['C:c0720', 'C:c0721', 'C:c0723'],
        ['C:c0430', 'C:c0431'], ['C:c0395', 'C:c0393'], ['R:28', 'R:29'], ['W:66', 'W:62']]),
    'pgc3604_loading_5': ('red-line', [      # everything red: the ADVAN Mustang, the Corvette at the port, red Supras and S13s
        ['W:14', 'C:c0148'], ['C:c0626'], ['C:c0771'], ['C:c0683', 'C:c0684'], ['C:c0121'], ['C:c0676'],
        ['C:c0496', 'C:c0497'], ['C:c0335', 'C:c0336'], ['W:57', 'W:58'], ['C:c0436']]),
    'pgc3605_loading_6': ('tandem', [        # drift trains and team liveries
        ['C:c0611', 'C:c0610'], ['W:41', 'W:48', 'W:49'], ['W:50', 'W:51', 'W:52'], ['C:c0548', 'C:c0549'],
        ['C:c0578', 'C:c0579'], ['C:c0419', 'C:c0421'], ['C:c0076'], ['C:c0447'], ['C:c0124']]),
    'pgc3606_loading_7': ('throwback', [     # Forza Horizon 5 days, where the vibecheck look started
        ['R:13'], ['C:c0754', 'R:26', 'C:c0907'], ['C:c1101', 'C:c0981', 'C:c0980'], ['C:c0949', 'C:c0947'],
        ['C:c1047', 'C:c0911'], ['C:c1057'], ['C:c0977', 'C:c0800'], ['R:19', 'R:22'], ['R:25'], ['R:16']]),
}


# The second wave, from more of the club's captures. tools/club_shots.py copies the picks into
# work/club_shots as c<id>.png (local only, never committed), so refs are "C:c0175". These share slots with the six
# above: T swaps the files in when you pick one (the game only has six loading videos).
CLUB = {'C': 'work/club_shots'}
EXTRA = [
    ('pgc3600_loading_1', 'golden-hour', [   # sunsets, harbour glow, the teal Hakosuka at golden hour
        ['C:c0404'], ['C:c0528', 'C:c0526'], ['C:c0292', 'C:c0293'], ['C:c0510'], ['C:c0605', 'C:c0522'],
        ['C:c0175', 'C:c0178', 'C:c0182'], ['C:c0532', 'C:c0531'], ['C:c0568', 'C:c0545', 'C:c0547'],
        ['C:c0535', 'C:c0536']]),
    ('pgc3601_loading_2', 'sakura', [        # cherry blossom, ginkgo, autumn touge, temple towns
        ['C:c0725', 'C:c0499'], ['C:c0107', 'C:c0099', 'C:c0103'], ['C:c0366'], ['C:c0276'], ['C:c0565'],
        ['C:c0094', 'C:c0095'], ['C:c0370'], ['C:c0355'], ['C:c0051', 'C:c0067']]),
    ('pgc3604_loading_5', 'neon-nights', [   # LED walls, lamp-lit park drifts, foggy floodlights
        ['C:c0387', 'C:c0386', 'C:c0382'], ['C:c0381'], ['C:c0479', 'C:c0482', 'C:c0476'], ['C:c0164', 'C:c0165'],
        ['C:c0706', 'C:c0411', 'C:c0413'], ['C:c0722'], ['C:c0267'], ['C:c0169', 'C:c0168']]),
    ('pgc3605_loading_6', 'club-colors', [   # the liveries: S13s, Mustang, E46, Aston, the 190E
        ['C:c0445', 'C:c0473'], ['C:c0201'], ['C:c0053'], ['C:c0043', 'C:c0161', 'C:c0162'], ['C:c0224'],
        ['C:c0132', 'C:c0133'], ['C:c0245', 'C:c0246'], ['C:c0558', 'C:c0560'], ['C:c0702'], ['C:c0523', 'C:c0525']]),
    ('pgc3606_loading_7', 'mexico', [        # the FH5 years, take two: coast, festival, desert, fireworks
        ['C:c0888'], ['C:c0921', 'C:c0920'], ['C:c0829'], ['C:c1009', 'C:c1020'], ['C:c0848'],
        ['C:c0886', 'C:c0830', 'C:c0832'], ['C:c0827'], ['C:c0932', 'C:c0931', 'C:c0930'],
        ['C:c0836', 'C:c1018', 'C:c0956'], ['C:c0960', 'C:c0961']]),
]

def main():
    out = os.path.join(ROOT, 'tools', 'storyboards')
    os.makedirs(out, exist_ok=True)
    def dirs_for(groups, base):
        uses_club = any(r.startswith('C:') for g in groups for r in g)
        return {**base, **CLUB} if uses_club and base is not CLUB else base
    for slot, name, groups, dirs in ([(s, n, g, dirs_for(g, DIRS)) for s, (n, g) in THEMES.items()]
                                     + [(s, n, g, CLUB) for s, n, g in EXTRA]):
        sb = {'name': name, 'slot': slot, 'dirs': dirs,
              'groups': [{'shots': g, 'zoom': list(MOVES[i % 4][0]), 'pan': list(MOVES[i % 4][1])} for i, g in enumerate(groups)]}
        p = os.path.join(out, f'{name}.json')
        json.dump(sb, open(p, 'w', encoding='utf-8'), indent=1)
        print(f'{p}: {slot}, {len(groups)} groups, {sum(len(g) for g in groups)} shots')


if __name__ == '__main__':
    main()
