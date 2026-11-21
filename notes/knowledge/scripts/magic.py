"""Numeric literal census across stock XAML attributes. python -I magic.py <ui_root>"""
import collections
import json
import os
import re
import sys

ROOT = sys.argv[1]
COMMENT = re.compile(r'<!--.*?-->', re.S)
TAG = re.compile(r'<([A-Za-z_][\w.:-]*)((?:\s+[\w.:-]+\s*=\s*(?:"[^"]*"|\'[^\']*\'))*)\s*/?>', re.S)
ATTR = re.compile(r'([\w.:-]+)\s*=\s*"([^"]*)"')
NUM = re.compile(r'^-?\d+(?:\.\d+)?$')
by_attr = collections.defaultdict(collections.Counter)
by_attr_files = collections.defaultdict(lambda: collections.defaultdict(set))
num_any = collections.Counter()
num_any_files = collections.defaultdict(set)
roots = collections.Counter()
root_examples = collections.defaultdict(list)
inner_vals = collections.Counter()
for d, _, fs in os.walk(ROOT):
    for f in fs:
        if not f.endswith('.xaml'):
            continue
        p = os.path.join(d, f)
        rel = '/'.join(os.path.relpath(p, ROOT).split(os.sep))
        t = COMMENT.sub('', open(p, encoding='utf-8-sig', errors='replace').read())
        first = True
        for m in TAG.finditer(t):
            tag, attrs = m.group(1), m.group(2)
            a = dict(ATTR.findall(attrs))
            if first:
                first = False
                k = (tag.split(':')[-1], a.get('Width'), a.get('Height'), a.get('d:DesignWidth'), a.get('d:DesignHeight'), a.get('Style'))
                roots[k[:5]] += 1
                root_examples[k[:5]].append(rel)
            for an, v in a.items():
                if an.startswith('xmlns') or an in ('x:Key', 'x:Name', 'Name'):
                    continue
                parts = [x.strip() for x in v.split(',')] if NUM.match(v.replace(',', '').replace('.', '').replace('-', '').replace(' ', '') or 'x') else [v]
                vv = v.strip()
                if NUM.match(vv) or (',' in vv and all(NUM.match(x.strip()) for x in vv.split(','))):
                    by_attr[an][vv] += 1
                    by_attr_files[an][vv].add(rel)
                    for x in vv.split(','):
                        x = x.strip()
                        num_any[x] += 1
                        num_any_files[x].add(rel)
        for m in re.finditer(r'<(?:System:|sys:)?(Double|Thickness|CornerRadius|GridLength)\s[^>]*>([^<]+)<', t):
            inner_vals[(m.group(1), m.group(2).strip())] += 1

LAYOUT = ['Width', 'Height', 'Margin', 'Padding', 'CapHeight', 'FontSize', 'CornerRadius', 'Canvas.Left', 'Canvas.Top',
          'MaxWidth', 'MaxHeight', 'MinWidth', 'MinHeight', 'Opacity', 'BlurRadius', 'ShadowDepth', 'TrackingAdjust',
          'LineHeight', 'StrokeThickness', 'Thickness', 'X', 'Y', 'ScaleX', 'ScaleY', 'Angle', 'RenderTransformOrigin',
          'Value', 'Panel.ZIndex', 'Grid.Row', 'Grid.Column']
out = dict(
    by_attr={an: [(v, n, len(by_attr_files[an][v])) for v, n in by_attr[an].most_common(25)] for an in LAYOUT if an in by_attr},
    attr_totals=collections.Counter({an: sum(c.values()) for an, c in by_attr.items()}).most_common(60),
    num_any=[(v, n, len(num_any_files[v])) for v, n in num_any.most_common(80)],
    specific={v: (num_any.get(v, 0), len(num_any_files.get(v, ())), sorted(num_any_files.get(v, ()))[:12]) for v in
              ['1920', '1080', '960', '540', '3840', '2160', '1280', '720', '37', '4096', '36', '72', '24', '0.66', '1.5']},
    roots=[(list(k), n, root_examples[k][:6]) for k, n in roots.most_common(30)],
    inner=[(list(k), n) for k, n in inner_vals.most_common(40)],
)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'magic.json'), 'w'), indent=1)
for k in ('attr_totals', 'num_any', 'specific', 'roots'):
    print(k, json.dumps(out[k])[:3000])
