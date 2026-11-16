r"""Build AtmosphereMax (+ the BloomOff variant and AM-DynamicPost) rebased onto the CURRENT stock files.

Each shipped file is the current stock game file with only AtmosphereMax's intended edits
applied: value changes, uncommented blocks, added elements. Everything else stays exactly as
the game ships it: CRLF line endings, encoding, key spellings, and any line AM changed without
meaning to. The edits are plain text, because the game's XML isn't always strict XML (stock
GlobalCarAttributes repeats an attribute), and every one is anchored and counted. A missing
anchor or an unexpected number of changes stops the build, so a game update can't quietly
turn the output into garbage.

Usage:
  python -I tools\make_atmospheremax.py <game Content folder> <work\incoming root> <mods root>
         [--report DIR] [--allow-stock-change]

  --report DIR          also write a unified diff vs stock for every output file, a diff vs AM's
                        own file (what we deliberately kept from stock), and run the checks
                        (strict parse same as stock, CRLF kept, no forbidden files).
  --allow-stock-change  build even if a stock file's SHA256 differs from the one the build was
                        verified against (after a game update). Read the --report diffs if you do.

Reads the game folder, never writes to it. Writes only mods\AtmosphereMax,
mods\AtmosphereMax-BloomOff and mods\AM-DynamicPost: their media\ trees are rebuilt from
scratch and README.md and mod.json rewritten. The third-party files are only ever read as
data; nothing in them gets run.
"""
import difflib
import hashlib
import json
import os
import re
import shutil
import sys
import xml.dom.minidom

CRLF = '\r\n'

# ---------------------------------------------------------------------------------------------
# Shipped files, relative to Content\media and spelled the way AM spells them. The game file's
# real on-disk casing is looked up at run time, and that's the spelling the mod folder gets.
CORE_FILES = [
    r'Tracks\DefaultTrackSettings.xml',
    r'Tracks\Brio\distanttrees\spring_distant_tree_templates.xml',
    r'Tracks\Brio\distanttrees\summer_distant_tree_templates.xml',
    r'Tracks\Brio\distanttrees\autumn_distant_tree_templates.xml',
    r'Tracks\Brio\distanttrees\winter_distant_tree_templates.xml',
    r'Tracks\Brio\brio_ambience.xml',
    r'Physics\BreakEffects.xml',
    r'Physics\TireEffectsDefinitions.xml',
    r'Physics\RaceEffectsPresence.xml',
    r'Weather\SkyZonesEffectsDefinitions.xml',
    r'Weather\StormEffects.xml',
    r'Weather\Presets.xml',
    r'Weather\Presets_Island.xml',
    r'Cars\_library\GlobalCarAttributes.xml',
    r'Cars\_library\SecondaryMotionSystem.xml',
    r'Cars\_library\ShakeBones.xml',
    r'LensFlare\LensFlares.xml',
    r'PhotoModeEffectPresets.xml',
    r'Stripped\gs\instancebudget.xml',
]
DYNPOST = r'DynamicPost\Presets.xml'

# Never shipped. --report checks the built mod folders for these, matched case-insensitively
# against the path below media\, and refuses any TimeOfDay file or .txt on top.
FORBIDDEN = [
    r'physics\natalsurfacetypes.xml',                # AM's copy is corrupt (7 surfaces lost their opening tag)
    r'tracks\homespace02\homespace02_ambience.xml',  # byte-identical to stock (no-op)
    r'tracks\homespace02tracksettings.xml',          # forces open-world lighting onto the garage/menu
    r'tracks\homespace02\tracksettings.xml',
]

# How many attribute values each value-diff file should change. If a game update shuffles one
# of these files, its count comes out different and the build stops.
EXPECT_VALUES = {
    r'Tracks\DefaultTrackSettings.xml': 377,   # 383 in AM's file minus the 6 DetailBlur values reverted
    r'Tracks\Brio\distanttrees\spring_distant_tree_templates.xml': 48,
    r'Tracks\Brio\distanttrees\summer_distant_tree_templates.xml': 38,
    r'Tracks\Brio\distanttrees\autumn_distant_tree_templates.xml': 38,
    r'Tracks\Brio\distanttrees\winter_distant_tree_templates.xml': 40,
    r'Tracks\Brio\brio_ambience.xml': 15,
    r'Physics\BreakEffects.xml': 27,
    r'Weather\Presets.xml': 1,
    r'Cars\_library\GlobalCarAttributes.xml': 100,
    r'Cars\_library\SecondaryMotionSystem.xml': 7,
    r'Cars\_library\ShakeBones.xml': 38,
    r'LensFlare\LensFlares.xml': 146,
    r'PhotoModeEffectPresets.xml': 13,
    r'Stripped\gs\instancebudget.xml': 2,
    DYNPOST: 56,
}
EXPECT_TIRE_VALUES = 153      # value transfers in TireEffectsDefinitions after the structural edits
EXPECT_BLOOM_VALUES = 10      # BloomOff's delta against Core (7 lines)

# SHA256 of the stock files the build was verified against: 2026-11-15, game build 555550.
# GlobalCarAttributes is the copy the game rewrote on 2026-11-14; every non-rain line in it
# matches AM's base.
STOCK_SHA256 = {
    r'Tracks\DefaultTrackSettings.xml': '4A3E06295B6A93326C496FF48B87E21CC842BC774CF50C9C8895FE58D4556356',
    r'Tracks\Brio\distanttrees\spring_distant_tree_templates.xml': '98112576D052FA330839CE5F0915E0D2FDB827DC7EDD2AB460E8C58F8DF56D32',
    r'Tracks\Brio\distanttrees\summer_distant_tree_templates.xml': '7D634C40C4124C45C37F395E72473D04CD4B57E4C0654D8911E944D82ACF60A0',
    r'Tracks\Brio\distanttrees\autumn_distant_tree_templates.xml': 'E4BEAF83DB846DE3115A2516F209111C36413030B947C1F0634748EC73FAD71C',
    r'Tracks\Brio\distanttrees\winter_distant_tree_templates.xml': '9DA3A71DCF0EA97FB4802864341AE155BE1E547D00486045377F3472BC7A0618',
    r'Tracks\Brio\brio_ambience.xml': '69FAAAA5693D056AB2EFCB92931F086BEA847155D3FBC3474EA93419C76694D4',
    r'Physics\BreakEffects.xml': '4DE820683EFB5A0863AAC1D72D96B404430DE7A7F200B20906C085C52A48DD0C',
    r'Physics\TireEffectsDefinitions.xml': '4D645ACF44D458E6849CD35DF41C90B41931AA2822C50B8768ED2FD6D82DA9D5',
    r'Physics\RaceEffectsPresence.xml': 'CAD6367E654F6C820D27A45D6B48B18D20AC42595CBF008CEF12C0BD4045B7E7',
    r'Weather\SkyZonesEffectsDefinitions.xml': 'DF06937DBE52CB4F35BBB0ED1FECEE9BFDF353CB56895369F3E4FE7F92F3B394',
    r'Weather\StormEffects.xml': 'BB81CDCF728C4A5B149B7A5A7323AFC01C6364FC6E7FDBDC414CAA909B3E8407',
    r'Weather\Presets.xml': 'BC1E81D517CC45D83C43EC647A0CA6A6D1006E164672A6EFC34867435355E937',
    r'Weather\Presets_Island.xml': '97A53966DD10BC23B244CB865F404CC78831C435EB5BB4D42553AD65CDD6B58E',
    r'Cars\_library\GlobalCarAttributes.xml': 'AE8521D331019A377D86D65B247D45081EA3A2C4C697891F052D9554CB868A81',
    r'Cars\_library\SecondaryMotionSystem.xml': '1FF97F95962666DE73393A66508CCE26E15390BF5FE28CDD3BEE48C7353A7DDF',
    r'Cars\_library\ShakeBones.xml': '763BFC845327C0D942C71759D7928A32CF1DE68DF350CA798236E27423AE1B81',
    r'LensFlare\LensFlares.xml': 'EA801BA99980701D15958BAA5E9ACBF9BB66A6B74365E6019A8208077037712B',
    r'PhotoModeEffectPresets.xml': 'A5F2D070102FA0859564780936EC546CE15EDDC1E3662F1944178B49E32E5489',
    r'Stripped\gs\instancebudget.xml': 'F40C83AB923909E806DEEF342E505563001B3DE98BC77BD5DD281ED4C1D9C55E',
    r'DynamicPost\Presets.xml': 'E5C51B24F4335B5669A34C70E51B1843EF488AD70896DB9BB1DCC379591B07D7',
}
# SHA256 of the third-party inputs (AtmosphereMax 2.3.1 Core, BloomOff 2.3.0, ColorGrade 2.3.0),
# so a re-download of some other release can't sneak in.
SOURCE_SHA256 = {
    r'core:Tracks\DefaultTrackSettings.xml': '3E8274D6BE8B665874E450900F77C0E170A0C08E9557444D3BF1E9A549BD3299',
    r'core:Tracks\Brio\distanttrees\spring_distant_tree_templates.xml': 'A7D0D4F000754EEA4615E19A0A5E43510EB317D860472736F7D0F5327E25007D',
    r'core:Tracks\Brio\distanttrees\summer_distant_tree_templates.xml': '106566A9F17265C3F8B7D7F02F9742CAE436591A83FFE7BB861B11FAF52EDBE8',
    r'core:Tracks\Brio\distanttrees\autumn_distant_tree_templates.xml': '956D0B83F6483C1D76E4EE6085F14A85847FC4D296DC9F26A4988F58DB306302',
    r'core:Tracks\Brio\distanttrees\winter_distant_tree_templates.xml': '1829538055525BAFF93595DEE17E48F5CEFF0F1158AD135F1BF44390BAD5BB77',
    r'core:Tracks\Brio\brio_ambience.xml': 'B534D675AB2B5AD36F428B84B0FDE3BB7D80823C25F1C61D45C6682BFB0AF702',
    r'core:Physics\BreakEffects.xml': 'ABA5FA19D9930E368691185D86AD3282194C22287F786D88D1883945FFB8A7C7',
    r'core:Physics\TireEffectsDefinitions.xml': '3FB0205F2E8B7BB376CCE2815491AB4AD0A1C86F966EA9A36242CCC4FAD847E0',
    r'core:Physics\RaceEffectsPresence.xml': 'EADD885C63D07782929C39B5FD3DF9ABE1CD3F3D00FCB329EE3A1421EE49A8A0',
    r'core:Weather\SkyZonesEffectsDefinitions.xml': '20D2A07AF2597A63A41A1BB30DB58DF5C2E16FF8B4BCE8F7D03675C072D26116',
    r'core:Weather\StormEffects.xml': 'EB32CE2109231F843D73E24092ECB6A466D462DBC3A8D017343D4EEF6DC8E941',
    r'core:Weather\Presets.xml': '739327C8474DA29E5D1E806871053A76D40856705E3B293485AD8EACB3E033BE',
    r'core:Weather\Presets_Island.xml': 'B78F73A6F076F8D43733537A36387666B39890C6EB158493B774B67D742E5D55',
    r'core:Cars\_library\GlobalCarAttributes.xml': '2481F8AF9E48BA3C29CCC940016C368C9772B51868C188FF4713252113EE836B',
    r'core:Cars\_library\SecondaryMotionSystem.xml': '0FC2D4C92F482E7DC57D3084F95A2D1A8819186B965580357B9504930DB607B6',
    r'core:Cars\_library\ShakeBones.xml': '60C70B1B9B8C8EDB835C489B6CAA7638A50FCBA29BD9D19CCC2D0390CA525359',
    r'core:LensFlare\LensFlares.xml': '34DFF012D9F0761E3E9E3E229E0B2DD62F65D3099B24BC385621B09864EF79B9',
    r'core:PhotoModeEffectPresets.xml': 'D8F70A2D055238B78C4A2FA316A1AAD3E6D9C7D1D962F3E165330B2EC279E1A1',
    r'core:Stripped\gs\instancebudget.xml': 'F9AB79FE59DBA838EB0394FA8FF570579E03FFA0FB854A577BFD104066D321FF',
    r'bloom:Tracks\DefaultTrackSettings.xml': 'DA8B6E78EF5145577C61697F9A0168B23C8FD9FFEFD01016437D57E6DA043CF7',
    r'cg:DynamicPost\Presets.xml': '9852600C3AB3D7A3145CFEFC791B107477B5C4B849665C031F4263660E001E0F',
}


class BuildError(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise BuildError(msg)


# ---------------------------------------------------------------------------------------------
# File helpers

def native(rel):
    """The paths in here are written with backslashes; convert for whatever OS we're on."""
    return rel.replace('\\', os.sep)


def portable_rel(path, base):
    """os.path.relpath with backslashes, so it compares equal to the paths written in here."""
    return os.path.relpath(path, base).replace(os.sep, '\\')


def real_case(base, rel):
    """rel under base, respelled with each component's on-disk casing. A part that's missing
    or matches more than one name stops the build."""
    cur = base
    out = []
    for part in rel.split('\\'):
        names = [n for n in os.listdir(cur) if n.lower() == part.lower()]
        need(len(names) == 1, f'not found (or ambiguous) on disk: {os.path.join(cur, part)}')
        out.append(names[0])
        cur = os.path.join(cur, names[0])
    return '\\'.join(out)


def sha256(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest().upper()


def read_text(path):
    raw = open(path, 'rb').read()
    need(not raw.startswith((b'\xff\xfe', b'\xfe\xff')), f'UTF-16 not handled: {path}')
    bom = raw.startswith(b'\xef\xbb\xbf')
    return raw[3:].decode('utf-8') if bom else raw.decode('utf-8'), bom


def stock_lines(text, label):
    """Split stock text on CRLF. Joining with CRLF gives back the exact text, which is the
    point; mixed line endings stop the build rather than get normalised."""
    need('\r' not in text.replace(CRLF, '') and '\n' not in text.replace(CRLF, ''),
         f'{label}: stock has mixed line endings')
    return text.split(CRLF)


def am_lines(text):
    """AM's files are a mix of CRLF and LF; for them only the content matters."""
    return text.replace(CRLF, '\n').split('\n')


# ---------------------------------------------------------------------------------------------
# Value transfer. If a stock line and AM's line have the same skeleton (identical outside the
# "..." values), AM only changed values, so copy those across and keep stock's text.

QV = re.compile(r'"([^"]*)"')


def skeleton(line):
    return QV.sub('""', line)


def attr_before(line, pos):
    m = re.search(r'([\w:.\-]+)\s*=\s*"$', line[:pos])
    return m.group(1) if m else None


def transfer(base, new, allow=None):
    """Copy each quoted value of `new` that differs into `base`, leaving the rest of base's
    text alone. `allow` limits which attributes may change at all.
    Returns (line, [(attr, old, new), ...])."""
    need(skeleton(base.strip()) == skeleton(new.strip()), f'skeleton mismatch:\n  {base!r}\n  {new!r}')
    b = list(QV.finditer(base))
    n = [m.group(1) for m in QV.finditer(new)]
    changes = []
    out = base
    for m, nv in reversed(list(zip(b, n))):
        if m.group(1) == nv:
            continue
        attr = attr_before(base, m.start(1))
        if allow is not None:
            need(attr in allow, f'value change on attribute {attr!r} not allowed here:\n  {base!r}\n  {new!r}')
        out = out[:m.start(1)] + nv + out[m.end(1):]
        changes.append((attr, m.group(1), nv))
    changes.reverse()
    return out, changes


def tag_of(line):
    m = re.match(r'\s*<\s*([\w:.\-]+)', line)
    return m.group(1) if m else None


def zip_rebase(stock, am, label, skip_tags=(), keep_lines=None, log=None):
    """Line-for-line value rebase. AM's file has to line up with stock exactly and differ only
    in quoted values. keep_lines lists the known non-value differences where stock's line wins;
    skip_tags are value changes we revert on purpose. Each of those must turn up exactly once."""
    keep_lines = dict(keep_lines or {})
    s = stock_lines(stock, label)
    a = am_lines(am)
    need(len(s) == len(a), f'{label}: line count differs (stock {len(s)}, AM {len(a)}); needs a targeted rebase')
    out = []
    count = 0
    skipped = {t: 0 for t in skip_tags}
    kept = {k: 0 for k in keep_lines}
    for i, (x, y) in enumerate(zip(s, a)):
        if x == y:
            out.append(x)
            continue
        if skeleton(x) != skeleton(y):
            k = x.strip()
            need(k in keep_lines and keep_lines[k] == y.strip(),
                 f'{label} line {i + 1}: not a value change:\n  stock {x!r}\n  AM    {y!r}')
            kept[k] += 1
            out.append(x)
            continue
        t = tag_of(x)
        if t in skipped:
            need(x != y, 'unreachable')
            skipped[t] += 1
            out.append(x)
            if log is not None:
                log.append(f'kept stock (deliberate): line {i + 1}: {x.strip()}   [AM: {y.strip()}]')
            continue
        line, ch = transfer(x, y)
        count += len(ch)
        out.append(line)
    for t, n in skipped.items():
        need(n == 1, f'{label}: expected exactly one AM change on <{t}> to revert, found {n}')
    for k, n in kept.items():
        need(n == 1, f'{label}: expected stock line {k!r} once, found {n}')
    return CRLF.join(out), count


def delta_rebase(target, old, new, label):
    """Three-way: take the old->new value changes between two of AM's files and apply them to
    target, insisting that target still holds old's value at every spot that changes. This is
    how BloomOff lands on top of the rebuilt Core file."""
    t = stock_lines(target, label)
    o = am_lines(old)
    n = am_lines(new)
    need(len(t) == len(o) == len(n), f'{label}: line counts differ ({len(t)}, {len(o)}, {len(n)})')
    count = 0
    tags = []
    for i, (x, y) in enumerate(zip(o, n)):
        if x == y:
            continue
        need(skeleton(x) == skeleton(y), f'{label} line {i + 1}: not a value change')
        need(skeleton(t[i].strip()) == skeleton(x.strip()), f'{label} line {i + 1}: target line differs in structure')
        tv = [m.group(1) for m in QV.finditer(t[i])]
        ov = [m.group(1) for m in QV.finditer(x)]
        nv = [m.group(1) for m in QV.finditer(y)]
        for j, (a, b) in enumerate(zip(ov, nv)):
            if a != b:
                need(tv[j] == a, f'{label} line {i + 1}: target value {tv[j]!r} is not the expected {a!r}')
        t[i], ch = transfer(t[i], y)
        count += len(ch)
        tags.append(tag_of(x))
    return CRLF.join(t), count, tags


# ---------------------------------------------------------------------------------------------
# Anchored text edits

def replace_once(text, old, new, label):
    n = text.count(old)
    need(n == 1, f'{label}: anchor found {n} times (expected 1): {old!r}')
    return text.replace(old, new)


def span_of(text, start_anchor, end_anchor, label):
    """(start, end) of the region from start_anchor (unique) to the first end_anchor after it."""
    need(text.count(start_anchor) == 1, f'{label}: start anchor found {text.count(start_anchor)} times: {start_anchor!r}')
    a = text.index(start_anchor)
    b = text.find(end_anchor, a)
    need(b >= 0, f'{label}: end anchor {end_anchor!r} not found after {start_anchor!r}')
    return a, b + len(end_anchor)


def edit_in_span(text, start_anchor, end_anchor, old, new, label):
    a, b = span_of(text, start_anchor, end_anchor, label)
    region = replace_once(text[a:b], old, new, f'{label} [{start_anchor.strip()}]')
    return text[:a] + region + text[b:]


def insert_after_line(text, anchor_line_start, new_lines, label, within=None):
    """Insert new_lines (a list, no line endings) after the line containing anchor_line_start,
    which has to be unique. within=(start_anchor, end_anchor) narrows where it looks."""
    a, b = (0, len(text)) if within is None else span_of(text, within[0], within[1], label)
    region = text[a:b]
    need(region.count(anchor_line_start) == 1,
         f'{label}: anchor found {region.count(anchor_line_start)} times: {anchor_line_start!r}')
    i = region.index(anchor_line_start)
    eol = region.find(CRLF, i)
    need(eol >= 0, f'{label}: anchor line has no line ending')
    region = region[:eol] + ''.join(CRLF + l for l in new_lines) + region[eol:]
    return text[:a] + region + text[b:]


def add_to_bundle(text, bundle, new_lines, label):
    """Insert lines just before the closing </EffectBundle> of the named bundle."""
    start = f'<EffectBundle Name="{bundle}">'
    a, b = span_of(text, start, '</EffectBundle>', label)
    close = text.rfind(CRLF, a, b - len('</EffectBundle>'))
    need(close > a, f'{label}: bundle {bundle} has no line break before its close tag')
    return text[:close] + ''.join(CRLF + l for l in new_lines) + text[close:]


# ---------------------------------------------------------------------------------------------
# Per-file rebases

DETAILBLUR_REVERT = ('DetailBlurAmount1', 'DetailBlurAmount2', 'DetailBlurAmount3',
                     'DetailBlurIntensityAmountFinal', 'DetailBlurMPHForMaxBlur', 'DetailBlurScale')
BLOOM_TAGS = ['bloomEnable', 'bloomScale', 'bloomPersist', 'bloomWeights',
              'cockpitBloomEnable', 'cockpitBloomScale', 'cockpitBloomPersist']


def rebase_track_settings(stock, am, log):
    # AM boosts DetailBlur (speed blur) without saying so, so those six stay stock. AM also
    # "fixed" PG's typo DetailBluIntensityAmount2 (same value, 1.0). Keep the typo: it's the
    # spelling the exe shipped with, and presumably the one it reads.
    return zip_rebase(stock, am, 'DefaultTrackSettings', skip_tags=DETAILBLUR_REVERT,
                      keep_lines={'<DetailBluIntensityAmount2 value="1.000000"/>':
                                  '<DetailBlurIntensityAmount2 value="1.000000"/>'}, log=log)


def rebase_race_effects(stock, am, log):
    L = 'RaceEffectsPresence'
    t = replace_once(stock, '    <!--<Effect Name="FestMain_Fireworks_Show_01" />-->',
                     '    <Effect Name="FestMain_Fireworks_Show_01" />', L)
    added = ['    <Effect Name="WTHR_TropicalStorm_Rain_CamAttached" />',
             '    <Effect Name="AMB_Cam_Volcano_BlownSnow_01" />',
             '    <Effect Name="AMB_Cam_Farmland_BlownDust_01" />']
    t = insert_after_line(t, '<Effect Name="FestMain_Fireworks_Show_01" />', added, L)
    for l in added + ['    <Effect Name="FestMain_Fireworks_Show_01" />']:
        need(l.strip() in [x.strip() for x in am_lines(am)], f'{L}: AM no longer contains {l.strip()!r}')
    log.append('fireworks uncommented; 3 camera effects added')
    return t, 0


def rebase_presets_island(stock, am, log):
    L = 'Presets_Island'
    line = ('    <RainDefinition RainNormalFX = "WATER_Rain_Impact_Single"  RainTorrentialFX = '
            '"WATER_Rain_Impact_Single_Island" RainMistFX = "WATER_Rain_Mist" RainSplashesFX = '
            '"WATER_Rain_Splash" SnowFX = "WATER_Rain_Impact_Single" TorrentialRainThreshold = "0.48" />')
    need(line.strip() in [x.strip() for x in am_lines(am)], f'{L}: AM no longer contains the RainDefinition line')
    need('RainDefinition' not in stock, f'{L}: stock now has its own RainDefinition; revisit')
    need(stock.endswith(CRLF + '</Presets>'), f'{L}: stock no longer ends with </Presets>')
    log.append('RainDefinition added (TorrentialRainThreshold 0.48)')
    return stock[:-len('</Presets>')] + line + CRLF + '</Presets>', 0


def rebase_storm_effects(stock, am, log):
    L = 'StormEffects'
    pat = re.compile(r'\r\n[ \t]*<Conditions>.*?</Conditions>[ \t]*(?=\r\n)', re.S)
    blocks = pat.findall(stock)
    need(len(blocks) == 4, f'{L}: expected 4 <Conditions> blocks, found {len(blocks)}')
    need('<Conditions>' not in am, f'{L}: AM file has Conditions again; revisit')
    log.append('4 <Conditions> blocks removed (storm camera effects in every season and track)')
    return pat.sub('', stock), 0


def rebase_skyzones(stock, am, log):
    L = 'SkyZonesEffectsDefinitions'
    D = '        <Effect Name="AMB_Cam_Farmland_BlownDust_01" />'
    t = stock
    # bundles PG commented out, back in
    t = replace_once(t, '    <!-- <EffectBundle Name="VolcanoEffectsWinter">', '    <EffectBundle Name="VolcanoEffectsWinter">', L)
    t = edit_in_span(t, '<EffectBundle Name="VolcanoEffectsWinter">', '</EffectBundle> -->',
                     '</EffectBundle> -->', '</EffectBundle>', L)
    t = replace_once(t, '    <!-- <EffectBundle Name="DLC2_Tropical_Storm_Effects">', '    <EffectBundle Name="DLC2_Tropical_Storm_Effects">', L)
    t = edit_in_span(t, '<EffectBundle Name="DLC2_Tropical_Storm_Effects">', '</EffectBundle> -->',
                     '</EffectBundle> -->', '</EffectBundle>', L)
    # commented-out blown dust back in, plus the extra effect AM adds after it
    for bundle, extra in (('TropicalStormEffects1', '        <Effect Name="WTHR_TropicalStorm_Rain_CamAttached" />'),
                          ('TropicalStormEffects2', '        <Effect Name="WTHR_TropicalStorm_Rain_CamAttached" />'),
                          ('CityDome_Effects', '        <Effect Name="AMB_Cam_Urban_BlownLeaves_01" />')):
        within = (f'<EffectBundle Name="{bundle}">', '</EffectBundle>')
        t = edit_in_span(t, *within, '<!--<Effect Name="AMB_Cam_Farmland_BlownDust_01" />-->',
                         '<Effect Name="AMB_Cam_Farmland_BlownDust_01" />', L)
        t = insert_after_line(t, '<Effect Name="AMB_Cam_Farmland_BlownDust_01" />', [extra], L, within=within)
    # blown dust added at the end of these bundles
    for bundle in ('JungleEffects', 'FarmlandEffects', 'CanyonEffects', 'UrbanEffects', 'DustStormEffects', 'TreeTops_Effects'):
        t = add_to_bundle(t, bundle, [D], L)
    t = add_to_bundle(t, 'DLC2_Tropical_Storm_Effects',
                      [D, '        <Effect Name="AMB_Cam_Farmland_BlownLeaves_01" />'], L)
    log.append('VolcanoEffectsWinter and DLC2_Tropical_Storm_Effects uncommented; blown dust in 10 bundles; '
               'tropical-storm rain in TropicalStorm1/2; urban leaves in CityDome; leaves in DLC2')
    return t, 0


def rebase_tire_effects(stock, am, log):
    """Stock changed on 11-05, after AM was built, so a line-for-line rebase won't line up.
    Instead, redo AM's structural edits by anchor on the current file, then align it with AM's
    file by skeleton and copy AM's values across. Kept from stock on purpose, because AM's older
    base didn't have them yet: Surface_Sand_Master_Thick on Astra_Sand_Deformable_White, and the
    ground-cover GrassAmountSize values (1, 1.25 / 1, 0.75)."""
    L = 'TireEffectsDefinitions'
    t = stock
    # 1. dust trails commented with separate <!-- / --> lines (11 surfaces)
    pat = re.compile(r'(\r\n)[ \t]*<!--[ \t]*\r\n([ \t]*<Effect Name="Surface_Dust_Trail"[^\r\n]*\r\n'
                     r'[^\r\n]*\r\n[ \t]*</Effect>[^\r\n]*)\r\n[ \t]*-->[ \t]*(?=\r\n)')
    n = len(pat.findall(t))
    need(n == 11, f'{L}: expected 11 dust trails commented with separate lines, found {n}')
    t = pat.sub(r'\1\2', t)
    # 2. dust trails commented inline <!--<Effect ...> ... </Effect>--> (4 surfaces)
    pat = re.compile(r'<!--(<Effect Name="Surface_Dust_Trail"[^\r\n]*\r\n[^\r\n]*\r\n[ \t]*</Effect>)-->')
    n = len(pat.findall(t))
    need(n == 4, f'{L}: expected 4 inline-commented dust trails, found {n}')
    t = pat.sub(r'\1', t)
    need('Surface_Dust_Trail" Range="600"' in t and '<!--' not in ''.join(
        l for l in t.split(CRLF) if 'Surface_Dust_Trail' in l), f'{L}: a dust trail is still commented')
    # 3. Sand_Wet: offroad dust, water and Sand_Permawet back in
    within = ('<Surface Name="Sand_Wet" Type="PhysicsSurface">', '</Surface>')
    t = edit_in_span(t, *within, '<!--<Effect Name="Surface_Offroad_Master">', '<Effect Name="Surface_Offroad_Master">', L)
    t = edit_in_span(t, *within, '</Effect>-->', '</Effect>', L)
    t = edit_in_span(t, *within, '<!--<Effect Name="Surface_Water" MinEnvIntensity="0.55"/>',
                     '<Effect Name="Surface_Water" MinEnvIntensity="0.55"/>', L)
    t = edit_in_span(t, *within, '<Effect Name="Surface_Sand_Permawet" /> -->', '<Effect Name="Surface_Sand_Permawet" />', L)
    # 4. Leaf_Road leaves back in
    t = edit_in_span(t, '<Surface Name="Leaf_Road" Type="PhysicsSurface">', '</Surface>',
                     '<!-- <Effect Name="Surface_Leaf_Road" /> -->', '<Effect Name="Surface_Leaf_Road" />', L)
    # 5. cherry-blossom ground cover: debris + mesh debris back in (2 templates)
    for s in ('3d_gcr_gbl_cherry_leaves', '3d_gcr_gbl_cherry_leaves_road'):
        within = (f'<Surface Name="{s}" Type="GroundCoverTemplate">', '</Surface>')
        t = edit_in_span(t, *within, '<!--<Effect Name="Surface_Debris_Master">', '<Effect Name="Surface_Debris_Master">', L)
        t = edit_in_span(t, *within, '</Effect>-->', '</Effect>', L)
    # 6. grass debris on the 4 main grass surfaces. PG commented out the empty surfaces as one
    #    block ("Removed from Forte Base Game"); uncomment it and give each a Surface_Debris_Grass
    pat = re.compile(r'\r\n[ \t]*<!--  Removed from Forte Base Game[ \t]*(\r\n(?:[ \t]*<Surface Name="Grass_[A-Za-z_]+" '
                     r'Type="PhysicsSurface">\r\n[ \t]*</Surface>\r\n){4})[ \t]*-->[ \t]*(?=\r\n)')
    need(len(pat.findall(t)) == 1, f'{L}: commented grass block ("Removed from Forte Base Game") not found as expected')
    t = pat.sub(lambda m: m.group(1)[:-2], t)
    for s, val in (('Grass_General', '1.5, 0.75, 0, 0'), ('Grass_Dry', '1.4, 0.70, 0, 0'),
                   ('Grass_Tall', '1.8, 0.85, 0, 0'), ('Grass_Tall_Dry', '1.7, 0.80, 0, 0')):
        head = f'        <Surface Name="{s}" Type="PhysicsSurface">'
        t = replace_once(t, head + CRLF + '        </Surface>',
                         head + CRLF + '            <Effect Name="Surface_Debris_Grass">' + CRLF +
                         f'                <Attribute Name="GrassAmountSize" Type="vec4" Value="{val}" />' + CRLF +
                         '            </Effect>' + CRLF + '        </Surface>', L)
    # 7. water kick-ups: extra effects on each water surface, stock's own lines left alone
    W = '            <Effect Name="Surface_Water" MinEnvIntensity="0.18" />'
    P = '            <Effect Name="Surface_Puddle" />'
    SO = '            <Effect Name="Surface_Shallow_Ocean" />'

    def add_end(text, surface, lines):
        a, b = span_of(text, f'<Surface Name="{surface}" Type="PhysicsSurface">', '</Surface>', L)
        close = text.rfind(CRLF, a, b - len('</Surface>'))
        return text[:close] + ''.join(CRLF + l for l in lines) + text[close:]

    within = ('<Surface Name="Surface_Ocean" Type="PhysicsSurface">', '</Surface>')
    t = edit_in_span(t, *within, CRLF + '            <Effect Name="Surface_Puddle" >',
                     CRLF + SO + CRLF + '            <Effect Name="Surface_Puddle" >', L)
    t = add_end(t, 'Surface_Ocean', [W])
    t = add_end(t, 'Surface_DeepPuddle', [W])
    t = add_end(t, 'Surface_Shallow_Ocean', [P, W])
    t = add_end(t, 'Surface_TerrainPuddle', [W])
    t = add_end(t, 'Surface_Puddle', [W])

    # 8. values: line the result up with AM's file by skeleton and copy AM's values over
    def am_norm(text):
        out = []
        for l in am_lines(text):
            for part in re.split(r'(?<=>)(?=<Effect )', l):  # AM joined some lines when uncommenting
                if part.strip():
                    out.append(part.strip())
        return out

    tl = t.split(CRLF)
    idx = [i for i, l in enumerate(tl) if l.strip()]
    effect_at = []
    cur = None
    for l in tl:
        m = re.search(r'<Effect Name="([^"]*)"', l)
        if m:
            cur = m.group(1)
        effect_at.append(cur)
        if '</Effect>' in l or (m and l.rstrip().endswith('/>')):
            cur = None
    an = am_norm(am)
    # Name="..." stays in the skeleton: it's an identifier, and dropping it would happily
    # match one effect's Attribute lines against another's
    keyed = lambda l: re.sub(r'"([^"]*)"', lambda m: m.group(0) if attr_before(l, m.start(1)) == 'Name' else '""', l)
    sk_t = [keyed(tl[i].strip()) for i in idx]
    sk_a = [keyed(l) for l in an]
    sm = difflib.SequenceMatcher(None, sk_t, sk_a, autojunk=False)
    count = 0
    grass_kept = []
    astra_kept = []
    residual = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != 'equal':
            residual.append((op, [tl[idx[k]].strip() for k in range(i1, i2)], an[j1:j2]))
            continue
        for k, j in zip(range(i1, i2), range(j1, j2)):
            line = tl[idx[k]]
            src = an[j]
            if line.strip() == src:
                continue
            if 'Name="GrassAmountSize"' in line:
                grass_kept.append((line.strip(), src))
                continue
            if effect_at[idx[k]] == 'Surface_Sand_Master_Thick':
                astra_kept.append((line.strip(), src))
                continue
            new, ch = transfer(line, src, allow={'Value', 'Range', 'MinTyreTemperatureForSmoke', 'MinEnvIntensity'})
            tl[idx[k]] = new
            count += len(ch)
    t = CRLF.join(tl)
    # after all that, the only differences from AM's file should be the deliberate stock keeps;
    # anything else is a build error
    need(len(astra_kept) == 1, f'{L}: expected one Sand_Master_Thick value kept from stock, found {astra_kept}')
    log.append(f'kept stock (deliberate): {astra_kept[0][0]}   [AM, on Surface_Offroad_Master: {astra_kept[0][1]}]')
    puddle_forms = 0
    for op, s_side, a_side in residual:
        if op == 'replace' and s_side == ['<Effect Name="Surface_Sand_Master_Thick">'] and a_side == ['<Effect Name="Surface_Offroad_Master">']:
            log.append('kept stock (deliberate): Surface_Sand_Master_Thick on Astra_Sand_Deformable_White')
            continue
        # stock writes <Effect Name="X" > + </Effect> where AM's base had <Effect Name="X" />
        if (op == 'replace' and len(a_side) == 1 and len(s_side) == 2 and s_side[1] == '</Effect>'
                and re.fullmatch(r'<Effect Name="[^"]+" >', s_side[0]) and a_side[0] == s_side[0][:-1] + '/>'):
            puddle_forms += 1
            continue
        raise BuildError(f'{L}: unexpected difference from AM after rebase: {op} {s_side} -> {a_side}')
    need(puddle_forms == 5, f'{L}: expected 5 open/close water effects kept in stock form, found {puddle_forms}')
    need(len(grass_kept) == 4 and all(a.endswith('Value="1, 1, 0, 0" />') for _, a in grass_kept),
         f'{L}: expected 4 stale GrassAmountSize values to keep from stock, found {grass_kept}')
    for s_line, a_line in grass_kept:
        log.append(f'kept stock (deliberate): {s_line}   [AM: {a_line}]')
    log.append('dust trails uncommented on 15 surfaces (Range from AM), Sand_Wet effects, Leaf_Road, '
               'cherry debris, grass debris on 4 grass surfaces, water effects on 5 water surfaces')
    return t, count


# ---------------------------------------------------------------------------------------------

README_CORE = r"""# AtmosphereMax

Third-party visual overhaul (AtmosphereMax 2.3.1, rebased onto the current game files): farther and denser grass, fog, god rays, stronger bloom/lens flare, rain, dust and debris. Heavy on FPS. Opt-in.

- **Credit:** AtmosphereMax 2.3.1 by its Nexus author (mod 432). Bloom Off and Color Grade are that author's add-ons.
- **Built by** `tools\make_atmospheremax.py` from the current stock files plus only AM's intended edits, so line endings, key spellings and everything AM didn't mean to change stay as the game ships them. Don't edit these files by hand; change the script and rebuild.
- **Layer:** `media\` (in-place replacement; Deploy-Mod backs up the originals). Whether the game reads these folders from `mediapc\` is unverified.
- **FPS warning:** the author's own changelog calls it an aggressive preset ("FPS drop possible on weak PCs") and 2.3.1 is a hotfix for an FPS collapse and rare hard freeze when breaking many trees in one forest. Expect a real cost: 36 grass shells drawn to 320 m, all 65 PatchyFog circles, 12 cubemap faces per frame, RT/surfel LODs raised, debris counts up to about x12. Measure FPS before and after in free roam (forests, rain).
- **Offline only.** It also touches physics-side data (tyre effects, instance budgets).

## What it changes (concrete numbers)
- `tracks\DefaultTrackSettings.xml` (377 values): grass LOD 0 -> 2, LOD distance 4 -> 9, fade 75/100 -> 195/320 m, shells 2/16 -> 5/36, height x1.09, collidable drop distance 450 -> 620; fog Settings1-7 and PatchyFog (65 circles) enabled, density 1 -> 1.68, height fog 0.0013 -> 0.0045, warmer fog colour; image-based lighting on (ambient 1.10 -> 1.48, direct 0.31 -> 0.43); light rays 1 -> 6.2 intensity, 5 -> 19.5 length; sky 1.4 -> 2.05; sun specular 1000 -> 1590; global specular 5 -> 7.5; lens flare 0.4 -> 1.0 (cockpit 0.9); bloom scale 0.6 -> 1.42, weights (1.7, 0.7, 4, 1) -> (3.45, 1.42, 12.5, 1.75), cockpit bloom 0.3 -> 0.85; filmic exposure 0 -> 0.19, adaptive keys 18/85 -> 20/95; shadow end 85 -> 95; cubemap faces per frame 6 -> 12; RTAO 2.0 -> 2.6; DXR animated model distance 100 -> 180; surfel LODs 1 -> 3; wet roads (puddle range 0.2 -> 0.58, gloss 0.9 -> 0.995); wind (amplitude 0.2 -> 0.98, gusts on, speed 1.45 -> 3.65); crowds (distance 250 -> 320, size 1024 -> 1536); streaming chunk 1 -> 2 MB.
- `tracks\brio\distanttrees\*_distant_tree_templates.xml` (48/38/38/40 values): distant-tree fades 100/200 -> 145/310, wind sway on, brighter translucency, wet gloss 0 -> 0.65, cherry trees pinker.
- `tracks\brio\brio_ambience.xml`: 15 emitters `EMT_Tree_Large_Coniferous` -> `Corniferous` (the spelling the game's audio event registry uses).
- `physics\BreakEffects.xml` (27 values): prop debris up (concrete/stone 30-50 -> 370, sparks 150 -> 355, glass 50 -> 120), foliage dust 30 -> 16 and splinters 50 -> 26.
- `physics\TireEffectsDefinitions.xml` (rebased by hand onto the 11-05 file): PG's commented-out dust trails back on 15 dirt/gravel/sand surfaces (range 600 -> 720), Sand_Wet dust/water/Sand_Permawet, Leaf_Road leaves, cherry-blossom debris, grass debris on the 4 main grass surfaces, water spray on 5 water surfaces; dust alpha about x6 (capped at 0.88), debris amounts about x2-4, mud 80 -> 108, tyre smoke threshold 0.02 -> 0.0018, water spray threshold 0.55 -> 0.18 (0.207 on two gravel roads). 153 values plus those blocks. (Leaf_Road and Sand_Permawet name effects this game doesn't have; see below.)
- `physics\RaceEffectsPresence.xml`: festival fireworks uncommented, plus tropical-storm rain, volcano blown snow and farmland blown dust camera effects. **None of these 4 effects exists in this game** (see below), so this file is expected to do nothing.
- `weather\SkyZonesEffectsDefinitions.xml`: VolcanoEffectsWinter and DLC2 tropical-storm bundles uncommented; blown dust in 10 bundles, storm rain in TropicalStorm1/2. Every effect this newly turns on is missing from the game, so it's expected to do nothing.
- `weather\StormEffects.xml`: the 4 season/track `<Conditions>` removed (storm camera effects everywhere, all seasons). Its 4 storm effects are also missing from the game, so this too is expected to do nothing.
- `weather\Presets.xml`: torrential rain threshold 1.0 -> 0.48; `weather\Presets_Island.xml`: the same RainDefinition added.
- `cars\_library\GlobalCarAttributes.xml` (100 values on 21 lines): rain light 12 -> 44; rain/snow drops about x1.57 bigger, far more particles (e.g. 180 -> 605/s), lens water and blur up.
- `cars\_library\SecondaryMotionSystem.xml` (7) and `ShakeBones.xml` (38): more body/part shake (antenna, mirrors, wings, wipers, shifter).
- `lensflare\LensFlares.xml` (146 values): flare brightness about x1.95, anamorphic up to x4.7 (the changelog's "+15%" understates it).
- `PhotoModeEffectPresets.xml` (13): Soft/Natural/Vintage/Macro presets slightly darker, vignette 0.91 -> 0.80.
- `stripped\gs\instancebudget.xml` (2): PC high-quality route overhead 1.3 -> 1.45 and 4 -> 5.5.

## Deliberately NOT shipped / kept stock
- `physics\NatalSurfaceTypes.xml`: AM's copy is corrupt (7 off-road surfaces lost their opening tag and friction lines). Never ship it.
- `tracks\HomeSpace02TrackSettings.xml` and `tracks\homespace02\TrackSettings.xml`: they force open-world lighting onto the garage/menu (sun specular 5 -> 1420, filmic white 1.5 -> 11.8). Stock kept.
- `tracks\homespace02\HomeSpace02_ambience.xml`: byte-identical to stock (no-op).
- Any `TimeOfDay` file: RosySunsets owns TimeOfDay. The changelogs/readmes (`.txt`) are docs.
- In DefaultTrackSettings: AM's speed-blur boost (DetailBlurAmount1-3 0.06/0.12/0.18 -> 0.1/0.2/0.3, IntensityAmountFinal 1.8 -> 3.1, MPHForMaxBlur 60 -> 50, DetailBlurScale 0.25 -> 0.6) is reverted to stock (not advertised), and stock's key spelling `DetailBluIntensityAmount2` is kept (AM renamed it).
- In TireEffects: stock's `Surface_Sand_Master_Thick` on Astra_Sand_Deformable_White and the ground-cover GrassAmountSize values (1, 1.25 / 1, 0.75) are kept; AM's older base predates them.

## Effects this game doesn't have (checked 2026-11-15)
The game spawns particle effects by name from `media\PopcornFX.zip` (`PopcornBanks.xml` maps each name to a `.pkfx` in the archive). Of the names AM turns on, only `Surface_Dust_Trail` is there. `Surface_Leaf_Road`, `Surface_Sand_Permawet`, `AMB_Cam_Farmland_BlownDust_01`, `AMB_Cam_Volcano_BlownSnow_01`, `WTHR_TropicalStorm_Rain_CamAttached`, `WTHR_TropicalStorm_Falcon_CamAttached` and `FestMain_Fireworks_Show_01` have no registry entry and no `.pkfx` in any game archive (they look like older Horizon names). Stock already references names like these (9 of 11 camera effects in SkyZones, all 4 in StormEffects, `surface_dirt` in TireEffects), so the game evidently ignores an unknown name. Expect those edits, and so RaceEffectsPresence, SkyZones and StormEffects as a whole, to do nothing. They're shipped because the plan lists them. RaceEffectsPresence is the one place where stock has no such reference, so if the game crashes when an event or race starts, remove that file first. `--report` reprints this check on every build.

## Caveat: GlobalCarAttributes base
The game rewrote `cars\_library\GlobalCarAttributes.xml` on 2026-11-14 (same size, 15,762 bytes, as the 2026-09-08 copy in the baseline snapshot; no hash was recorded then). The build uses that file, and every line except the rain/snow/lens ones matches AM's base, so it's very likely stock. Still, Deploy-Mod's backup of it is whatever is on disk when you install. If a game repair rewrites it again, the build stops on the SHA256 pin until you review it.

## Rebuild (after a game update)
```powershell
python -I tools\make_atmospheremax.py "E:\XBOX\Forza Horizon 6\Content" work\incoming mods --report work\incoming\_scratch\AtmosphereMax-rebase\diffs
```
It refuses to build if a stock file changed since it was verified; review the change, then add `--allow-stock-change`. Then press `F` in the menu (or `Deploy-Mod -Reinstall`).

## Install / remove
Use `Install-Mods.cmd` (pick it by number; `A` skips opt-in mods), or `.\scripts\Deploy-Mod.ps1 -ModPath .\mods\AtmosphereMax` / `.\scripts\Restore-Vanilla.ps1 -ModName AtmosphereMax`. Untested in game.
"""

README_BLOOM = r"""# AtmosphereMax-BloomOff

AtmosphereMax with bloom switched off in the track settings (AtmosphereMax 2.3.1 + its Bloom Off add-on, rebased onto the current game files). Variant of AtmosphereMax; install one or the other. Opt-in.

- **Credit:** AtmosphereMax 2.3.1 and the Bloom Off add-on by their Nexus author (mod 432).
- **Same files as `mods\AtmosphereMax`**, except `tracks\DefaultTrackSettings.xml` also gets Bloom Off's delta (7 lines): bloomEnable 1 -> 0, bloomScale 1.42 -> 0, bloomPersist 4 -> 0, bloomWeights (3.45, 1.42, 12.5, 1.75) -> 0, cockpitBloomEnable 1 -> 0, cockpitBloomScale 0.85 -> 0, cockpitBloomPersist 4 -> 0. See the AtmosphereMax README for everything else, including the **FPS warning** (aggressive preset; FPS collapse fixed in 2.3.1 only for breaking many trees).
- **Not shipped:** Bloom Off's `TimeOfDay\TimeOfDay.xml` (it carries Color Grade's whole TimeOfDay and collides with RosySunsets) and its two HomeSpace TrackSettings (garage lighting). So bloom from the time-of-day curves still applies; to zero that too, edit RosySunsets' own `mediapc\TimeOfDay\TimeOfDay.xml` (separate decision). No NatalSurfaceTypes, no `.txt`.
- **Built by** `tools\make_atmospheremax.py` (rebuild instructions in the AtmosphereMax README). Layer `media\`. Offline only. Untested in game.
"""

README_DYNPOST = r"""# AM-DynamicPost

AtmosphereMax Color Grade's dynamic post presets only: stronger default vignettes and AM's tonemap (rebased onto the current game file). Works against NoVignette; pick one or the other. Opt-in.

- **Credit:** the Color Grade add-on of AtmosphereMax 2.3.x by its Nexus author (mod 432).
- **What:** `media\dynamicpost\Presets.xml`, current stock with Color Grade's 56 value changes: the 4 default vignettes get Top Power 1.5 -> 1.59, ScaleY 2.958 -> 3.076, Bottom Power 1.8 -> 1.48 and a slightly yellow bottom tint; the 4 default tonemaps get adaptive keys 20/95 and filmic exposure 0.195 (the same tonemap AtmosphereMax already sets in the track settings).
- **Adds vignetting and tonemap changes**, which is the opposite of what NoVignette aims for. Install either this or NoVignette, not both.
- **Not shipped:** Color Grade's `TimeOfDay\TimeOfDay{,A,B}.xml`, because RosySunsets owns TimeOfDay.
- **Built by** `tools\make_atmospheremax.py` (see the AtmosphereMax README). Independent of AtmosphereMax (can be installed alone). Layer `media\`. Offline only. Untested in game.
"""


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    opts = argv
    report = None
    if '--report' in opts:
        report = opts[opts.index('--report') + 1]
        args.remove(report)
    allow_stock = '--allow-stock-change' in opts
    need(len(args) == 3, __doc__)
    content, incoming, mods_root = (os.path.abspath(a) for a in args)
    need(any(n.lower() == 'forzahorizon6.exe' for n in os.listdir(content)), f'not the game Content folder: {content}')
    media = os.path.join(content, real_case(content, 'media'))
    src = {'core': os.path.join(incoming, 'AtmosphereMax', 'media'),
           'bloom': os.path.join(incoming, 'x-AM-BloomOff', 'media'),
           'cg': os.path.join(incoming, 'x-AM-ColorGrade', 'media')}

    # third-party inputs are pinned by hash: only the verified release files get through
    def check_src(key, rel):
        p = os.path.join(src[key], native(rel))
        need(os.path.isfile(p), f'missing source file {p}')
        h = sha256(p)
        exp = SOURCE_SHA256.get(f'{key}:{rel}')
        need(exp == h, f'source file is not the verified AtmosphereMax release file: {p}')
        return p

    def stock(rel):
        r = real_case(media, rel)
        return os.path.join(media, native(r)), r

    # stock is pinned too: after a game update, look at what changed before rebuilding on top of it
    stock_changed = [rel for rel in CORE_FILES + [DYNPOST] if STOCK_SHA256.get(rel) != sha256(stock(rel)[0])]
    if stock_changed:
        msg = ('stock files differ from the ones this build was verified against (game update?):\n  '
               + '\n  '.join(stock_changed))
        need(allow_stock, msg + '\nReview what changed, then rerun with --allow-stock-change '
                                '(every anchor and change count is still enforced).')
        print('WARNING: ' + msg, file=sys.stderr)

    outputs = {}   # mod -> {real rel: (text, bom, stock path)}
    logs = {}

    core = {}
    for rel in CORE_FILES:
        sp, real = stock(rel)
        st, bom = read_text(sp)
        am, _ = read_text(check_src('core', rel))
        log = []
        if rel == r'Tracks\DefaultTrackSettings.xml':
            text, n = rebase_track_settings(st, am, log)
        elif rel == r'Physics\TireEffectsDefinitions.xml':
            text, n = rebase_tire_effects(st, am, log)
            need(n == EXPECT_TIRE_VALUES, f'{rel}: {n} value changes, expected {EXPECT_TIRE_VALUES}')
        elif rel == r'Physics\RaceEffectsPresence.xml':
            text, n = rebase_race_effects(st, am, log)
        elif rel == r'Weather\Presets_Island.xml':
            text, n = rebase_presets_island(st, am, log)
        elif rel == r'Weather\StormEffects.xml':
            text, n = rebase_storm_effects(st, am, log)
        elif rel == r'Weather\SkyZonesEffectsDefinitions.xml':
            text, n = rebase_skyzones(st, am, log)
        else:
            text, n = zip_rebase(st, am, rel, log=log)
        if rel in EXPECT_VALUES:
            need(n == EXPECT_VALUES[rel], f'{rel}: {n} value changes, expected {EXPECT_VALUES[rel]}')
        need(text != st, f'{rel}: rebase produced no change')
        core[rel] = (real, text, bom, sp)
        logs[rel] = (n, log)

    # BloomOff: Core's DefaultTrackSettings + (BloomOff's file - Core's file)
    rel = r'Tracks\DefaultTrackSettings.xml'
    am_core, _ = read_text(check_src('core', rel))
    am_bloom, _ = read_text(check_src('bloom', rel))
    real, text, bom, sp = core[rel]
    btext, bn, btags = delta_rebase(text, am_core, am_bloom, 'BloomOff DefaultTrackSettings')
    need(sorted(btags) == sorted(BLOOM_TAGS), f'BloomOff changes unexpected keys: {btags}')
    need(bn == EXPECT_BLOOM_VALUES, f'BloomOff: {bn} value changes, expected {EXPECT_BLOOM_VALUES}')

    # AM-DynamicPost
    sp, dreal = stock(DYNPOST)
    st, dbom = read_text(sp)
    am, _ = read_text(check_src('cg', DYNPOST))
    dlog = []
    dtext, dn = zip_rebase(st, am, DYNPOST, log=dlog)
    need(dn == EXPECT_VALUES[DYNPOST], f'{DYNPOST}: {dn} value changes, expected {EXPECT_VALUES[DYNPOST]}')

    outputs['AtmosphereMax'] = {r: (t, b, s) for (r, t, b, s) in core.values()}
    outputs['AtmosphereMax-BloomOff'] = dict(outputs['AtmosphereMax'])
    outputs['AtmosphereMax-BloomOff'][core[rel][0]] = (btext, bom, core[rel][3])
    outputs['AM-DynamicPost'] = {dreal: (dtext, dbom, sp)}
    meta = {'AtmosphereMax': ({'order': 70, 'optIn': True}, README_CORE),
            'AtmosphereMax-BloomOff': ({'order': 70, 'variantOf': 'AtmosphereMax', 'optIn': True}, README_BLOOM),
            'AM-DynamicPost': ({'order': 75, 'optIn': True}, README_DYNPOST)}

    for mod, files in outputs.items():
        d = os.path.join(mods_root, mod)
        need(os.path.dirname(os.path.abspath(d)) == os.path.abspath(mods_root), 'bad mod path')
        m = os.path.join(d, 'media')
        if os.path.isdir(m):
            shutil.rmtree(m)
        os.makedirs(d, exist_ok=True)
        for r, (t, b, _) in files.items():
            p = os.path.join(m, native(r))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'wb') as f:
                f.write((b'\xef\xbb\xbf' if b else b'') + t.encode('utf-8'))
        j, readme = meta[mod]
        with open(os.path.join(d, 'mod.json'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('{ ' + ', '.join(f'"{k}": {json.dumps(v)}' for k, v in j.items()) + ' }\n')
        with open(os.path.join(d, 'README.md'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(readme)
        print(f'{mod}: {len(files)} files')

    for rel, (n, log) in logs.items():
        print(f'  {rel}: {n} values' + ''.join('\n      ' + l for l in log))
    print(f'  BloomOff delta: {bn} values on {", ".join(btags)}')
    print(f'  {DYNPOST}: {dn} values')

    if report:
        run_report(report, outputs, src, mods_root, media)
    return 0


# ---------------------------------------------------------------------------------------------
# --report: diffs and checks

def strict_parse(b):
    try:
        xml.dom.minidom.parseString(b)
        return 'ok'
    except Exception as e:  # noqa: BLE001 (any parser failure counts)
        return 'fails (' + str(e).split('\n')[0] + ')'


def udiff(a, b, fa, fb, n=2):
    """Unified diff minus difflib's autojunk, which makes a mess of files full of near-identical lines."""
    out = [f'--- {fa}', f'+++ {fb}']
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for group in sm.get_grouped_opcodes(n):
        i1, i2, j1, j2 = group[0][1], group[-1][2], group[0][3], group[-1][4]
        out.append(f'@@ -{i1 + 1},{i2 - i1} +{j1 + 1},{j2 - j1} @@')
        for op, a1, a2, b1, b2 in group:
            if op == 'equal':
                out += [' ' + l for l in a[a1:a2]]
                continue
            out += ['-' + l for l in a[a1:a2]]
            out += ['+' + l for l in b[b1:b2]]
    return out


def effect_registry(media):
    """Effect names the game can actually spawn: PopcornFX.zip's PopcornBanks.xml (name -> .pkfx
    path), keeping only names whose .pkfx really is in the archive. Pure data: a zip listing and
    one XML read."""
    import zipfile
    zp = os.path.join(media, real_case(media, 'PopcornFX.zip'))
    with zipfile.ZipFile(zp) as z:
        entries = {n.lower().replace('/', '\\') for n in z.namelist()}
        banks = z.read('PopcornBanks.xml').decode('utf-8', 'replace')
    reg = {}
    for n, p in re.findall(r'<EffectName>([^<]*)</EffectName>\s*<EffectPath>([^<]*)</EffectPath>', banks):
        if p.strip().lower().replace('/', '\\') in entries:
            reg[n.strip().lower()] = p.strip()
    need(len(reg) > 100, f'PopcornBanks.xml: only {len(reg)} effects resolved; registry format changed?')
    return reg


def active_effects(text):
    return set(re.findall(r'<Effect\s+Name\s*=\s*"([^"]+)"', re.sub(r'<!--.*?-->', '', text, flags=re.S)))


def report_effects(outputs, media):
    """Every effect name a shipped file newly switches on, checked against the game's effect
    registry. Stock already references names that aren't in it (they look like older Horizon
    names) and runs fine, so the game evidently ignores an unknown name and those edits should
    simply do nothing. Reported, not fatal."""
    reg = effect_registry(media)
    print(f'\n  Effect assets (PopcornFX.zip PopcornBanks.xml: {len(reg)} effects with a .pkfx):')
    lines = []
    for r, (t, b, sp) in sorted(outputs['AtmosphereMax'].items()):
        st = open(sp, 'rb').read().decode('utf-8-sig')
        es, eo = active_effects(st), active_effects(t)
        new = sorted(eo - es)
        if not new:
            continue
        stock_unknown = sorted(e for e in es if e.lower() not in reg)
        known = [e for e in new if e.lower() in reg]
        unknown = [e for e in new if e.lower() not in reg]
        print(f'  {r}: newly active {len(new)}: in game {len(known)} {known}, NOT in game {len(unknown)} {unknown}'
              f'; stock already references {len(stock_unknown)} of {len(es)} names not in game')
        lines.append((r, known, unknown, len(stock_unknown), len(es)))
    return lines


def run_report(out_dir, outputs, src, mods_root, media):
    os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(out_dir):
        if f.endswith('.diff') and f.split('__')[0] in outputs:
            os.remove(os.path.join(out_dir, f))
    problems = []
    print('\nReport ->', out_dir)
    print(f'  {"file":62} {"hunks":>5} {"-":>4} {"+":>4}  parse stock/out   CRLF')
    for mod, files in outputs.items():
        for r, (t, b, sp) in sorted(files.items()):
            sb = open(sp, 'rb').read()
            ob = open(os.path.join(mods_root, mod, 'media', native(r)), 'rb').read()
            sl = sb.decode('utf-8-sig').split('\r\n')
            ol = ob.decode('utf-8-sig').split('\r\n')
            diff = udiff(sl, ol, f'stock/media/{r}', f'{mod}/media/{r}', n=2)
            hunks = sum(1 for l in diff if l.startswith('@@'))
            minus = sum(1 for l in diff if l.startswith('-') and not l.startswith('---'))
            plus = sum(1 for l in diff if l.startswith('+') and not l.startswith('+++'))
            name = f'{mod}__{r.replace(chr(92), "__")}.diff'
            with open(os.path.join(out_dir, name), 'w', encoding='utf-8', newline='\n') as f:
                f.write('\n'.join(diff) + '\n')
            ps, po = strict_parse(sb), strict_parse(ob)
            same_parse = ps.split(' ')[0] == po.split(' ')[0]
            crlf_ok = ob.count(b'\n') == ob.count(b'\r\n') and ob.endswith(b'\r\n') == sb.endswith(b'\r\n') \
                and ob.startswith(b'\xef\xbb\xbf') == sb.startswith(b'\xef\xbb\xbf')
            if not same_parse:
                problems.append(f'{mod}/{r}: strict parse changed: stock {ps}, out {po}')
            if not crlf_ok:
                problems.append(f'{mod}/{r}: line endings/BOM/final newline differ from stock')
            print(f'  {mod + "/" + r:62} {hunks:5} {minus:4} {plus:4}  {ps.split(" ")[0]:>5}/{po.split(" ")[0]:<5}   {"ok" if crlf_ok else "BAD"}'
                  + ('' if ps == 'ok' else f'   [stock: {ps}]'))
            # what we kept from stock vs AM's own file (whitespace-insensitive)
            key = 'cg' if r.lower().startswith('dynamicpost') else 'core'
            amp = None
            for k in ([key] if mod != 'AtmosphereMax-BloomOff' or 'tracksettings' not in r.lower() else ['bloom']):
                for dp, _, fs in os.walk(src[k]):
                    for fn in fs:
                        p = os.path.join(dp, fn)
                        if portable_rel(p, src[k]).lower() == r.lower():
                            amp = p
            if amp:
                al = [x.strip() for l in open(amp, 'rb').read().decode('utf-8-sig').replace('\r\n', '\n').split('\n')
                      for x in re.split(r'(?<=>)(?=<Effect )', l) if x.strip()]
                ol2 = [l.strip() for l in ol if l.strip()]
                vd = udiff(al, ol2, f'AM/{r}', f'{mod}/{r} (whitespace-insensitive)', n=1)
                with open(os.path.join(out_dir, name[:-5] + '.vs-AM.diff'), 'w', encoding='utf-8', newline='\n') as f:
                    f.write('\n'.join(vd) + '\n')
    # forbidden files
    for mod in outputs:
        base = os.path.join(mods_root, mod)
        for dp, _, fs in os.walk(base):
            for fn in fs:
                rel = portable_rel(os.path.join(dp, fn), base).lower()
                if rel in ('readme.md', 'mod.json'):
                    continue
                sub = rel[len('media\\'):] if rel.startswith('media\\') else rel
                if sub in FORBIDDEN or 'timeofday' in sub or sub.endswith('.txt') or not rel.startswith('media\\'):
                    problems.append(f'forbidden file in {mod}: {rel}')
    for mod in outputs:
        lines = open(os.path.join(mods_root, mod, 'README.md'), encoding='utf-8').read().split('\n')
        first = next(l for l in lines if l.strip() and not l.startswith('#'))
        print(f'  README {mod}: {first}')
    report_effects(outputs, media)
    if problems:
        print('PROBLEMS:\n  ' + '\n  '.join(problems))
        raise BuildError('report checks failed')
    print('  checks: strict parse same as stock, CRLF/BOM kept, no forbidden files: OK')


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except BuildError as e:
        print('ERROR:', e, file=sys.stderr)
        sys.exit(1)
