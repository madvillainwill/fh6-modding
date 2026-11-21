"""Map profile cross-reference: which symbolizers draw which atlas cell of which texture.

python -I xref_map.py <MapProfiles dir> <out.json>

Walks every *.xml under the MapProfiles folder (profiles + MapIncludes) with expat so line numbers survive.
- resources: every <Resource key=/Key=> with its attributes and DefaultValue/Value children
- symbolizers: every <Symbolizer> (template children merged in when it has resource_key=) plus the
  symbolizer templates themselves (<Resource type="..."> holding symbolizer children)
- per symbolizer: AtlasPos / AtlasSlots / Texture / TextureAtlas / Atlas children, resolved through switch
  resources down to leaf values
- families: which atlas_texture value applies to a symbolizer, from the colour-blind include its profile pulls in
"""
import collections
import json
import os
import re
import sys
import xml.parsers.expat


class Node:
    __slots__ = ('tag', 'attrs', 'line', 'children', 'parent', 'file')

    def __init__(self, tag, attrs, line, parent, file):
        self.tag, self.attrs, self.line, self.parent, self.file = tag, attrs, line, parent, file
        self.children = []


def parse(path, rel):
    root = Node('#doc', {}, 0, None, rel)
    stack = [root]
    p = xml.parsers.expat.ParserCreate()

    def start(tag, attrs):
        n = Node(tag, attrs, p.CurrentLineNumber, stack[-1], rel)
        stack[-1].children.append(n)
        stack.append(n)

    def end(tag):
        stack.pop()
    p.StartElementHandler, p.EndElementHandler = start, end
    p.Parse(open(path, 'rb').read(), True)
    return root


def walk(n):
    yield n
    for c in n.children:
        yield from walk(c)


def key_of(n):
    return n.attrs.get('key') or n.attrs.get('Key')


def main(mp_dir, out):
    docs, failed = {}, []
    for d, ds, fs in os.walk(mp_dir):
        for f in sorted(fs):
            if not f.lower().endswith('.xml'):
                continue
            path = os.path.join(d, f)
            rel = os.path.relpath(path, mp_dir).replace(os.sep, '/')
            try:
                docs[rel] = parse(path, rel)
            except xml.parsers.expat.ExpatError as e:
                failed.append((rel, str(e)))
    # resources
    res = collections.defaultdict(list)
    for rel, doc in docs.items():
        for n in walk(doc):
            if n.tag == 'Resource' and key_of(n):
                res[key_of(n)].append(n)
    # include closure per scope: scope = parent of an IncludeGroup
    lower = {os.path.basename(r).lower(): r for r in docs}

    def includes_of(scope):
        out_ = []
        for c in scope.children:
            if c.tag == 'IncludeGroup':
                for inc in c.children:
                    if inc.tag == 'Include':
                        out_.append(inc.attrs.get('FilePath', ''))
        return out_

    family_of_file = collections.defaultdict(set)   # include file -> set of families
    scope_family = {}                               # id(scope node) -> family set
    for rel, doc in docs.items():
        for n in walk(doc):
            incs = includes_of(n)
            if not incs:
                continue
            fam = set()
            for fp in incs:
                b = re.split(r'[\\/]', fp)[-1].lower()
                if b.startswith('mapincludeeliminatorcolorblindmode'):
                    fam.add('Eliminator')
                elif b.startswith('mapincludehideseekcolorblindmode'):
                    fam.add('HideSeek')
                elif b.startswith('mapincludecolorblindmode'):
                    fam.add('Forte')
            scope_family[id(n)] = fam

            def add(b, seen):
                for season in ('summer', 'spring', 'autumn', 'winter'):
                    pass
                cands = [b.replace('{colorblindmode}', 'default').replace('{active_season}', s)
                         for s in ('summer', 'spring', 'autumn', 'winter')]
                for cb in set(cands):
                    r = lower.get(cb)
                    if r and r not in seen:
                        seen.add(r)
                        family_of_file[r] |= fam
                        for m in walk(docs[r]):
                            for fp2 in includes_of(m):
                                add(re.split(r'[\\/]', fp2)[-1].lower(), seen)
            seen = set()
            for fp in incs:
                add(re.split(r'[\\/]', fp)[-1].lower(), seen)

    def families(n):
        m = n
        while m is not None:
            if id(m) in scope_family:
                return sorted(scope_family[id(m)])
            m = m.parent
        return sorted(family_of_file.get(n.file, set()))

    def resolve(key, depth=0, chain=()):
        """-> list of leaf dicts {key, file, line, attrs, chain}."""
        outl = []
        if depth > 12 or key not in res:
            return [{'key': key, 'missing': key not in res, 'chain': list(chain)}]
        for d in res[key]:
            vals = [c for c in d.children if c.tag in ('DefaultValue', 'Value')]
            if vals:
                for v in vals:
                    if 'resource_key' in v.attrs:
                        outl += resolve(v.attrs['resource_key'], depth + 1, chain + (key,))
                    else:
                        outl.append({'key': key, 'file': d.file, 'line': v.line, 'attrs': dict(v.attrs),
                                     'chain': list(chain)})
            else:
                outl.append({'key': key, 'file': d.file, 'line': d.line, 'attrs': dict(d.attrs), 'chain': list(chain)})
        return outl

    def group_of(n):
        m = n.parent
        while m is not None:
            if m.tag == 'Group':
                return m.attrs.get('name', '')
            if m.tag == 'Resource':
                return 'template:' + (key_of(m) or '')
            m = m.parent
        return ''

    syms = []
    templates = {}
    for rel, doc in docs.items():
        for n in walk(doc):
            if n.tag == 'Resource' and key_of(n) and 'type' in n.attrs:
                templates[key_of(n)] = n
    WANT = ('AtlasPos', 'AtlasSlots', 'Texture', 'TextureAtlas', 'Atlas')
    for rel, doc in docs.items():
        for n in walk(doc):
            is_t = n.tag == 'Resource' and key_of(n) in templates and templates[key_of(n)] is n
            if n.tag != 'Symbolizer' and not is_t:
                continue
            kids = {}
            tpl = n.attrs.get('resource_key') if n.tag == 'Symbolizer' else None
            if tpl and tpl in templates:
                for c in templates[tpl].children:
                    if c.tag in WANT:
                        kids[c.tag] = c
            for c in n.children:
                if c.tag in WANT:
                    kids[c.tag] = c
            if not kids:
                continue
            ent = {'file': rel, 'line': n.line, 'tag': n.tag, 'name': n.attrs.get('name', key_of(n) or ''),
                   'type': n.attrs.get('type', templates[tpl].attrs.get('type', '') if tpl in templates else ''),
                   'template': tpl or '', 'sort_order': n.attrs.get('sort_order', ''), 'group': group_of(n),
                   'families': families(n)}
            for t, c in kids.items():
                ent[t] = {'line': c.line, 'attrs': dict(c.attrs)}
                rk = c.attrs.get('resource_key')
                ent[t]['leaves'] = resolve(rk) if rk else [{'key': None, 'attrs': dict(c.attrs), 'file': c.file,
                                                             'line': c.line, 'chain': []}]
            syms.append(ent)
    json.dump({'failed': failed, 'symbolizers': syms,
               'resources': {k: [{'file': d.file, 'line': d.line, 'attrs': d.attrs,
                                  'values': [dict(c.attrs, _line=c.line, _tag=c.tag) for c in d.children
                                             if c.tag in ('DefaultValue', 'Value')]} for d in v]
                             for k, v in res.items()},
               'family_of_file': {k: sorted(v) for k, v in family_of_file.items()}},
              open(out, 'w'), indent=1)
    print('files', len(docs), 'failed', failed, 'symbolizers with atlas/texture children', len(syms))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
