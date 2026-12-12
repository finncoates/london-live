# A hand-built city's lines put on their real track: each named line's shape replaced by OpenStreetMap's (its colour kept)
#   python -I cities/use_osm_lines.py ca-montreal.json "45.3,-74.0,45.7,-73.4" subway 1,2,4,5      (city line names = OSM refs; "M1=1" where they differ)
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, json
H = os.path.dirname(os.path.abspath(__file__)); city, box, routes, names = sys.argv[1:5]; box = [float(x) for x in box.split(',')]
src = open(os.path.join(H, 'osm_world_lines.py'), encoding='utf-8').read(); sys.argv = ['x', 'build']; g = {'__file__': os.path.join(H, 'osm_world_lines.py')}
exec(compile(src[:src.index("C = collections.defaultdict(list); skip = 0")], 'w', 'exec'), g)
f = os.path.join(H, city); d = json.load(open(f, encoding='utf-8')); N = dict((x.split('=') if '=' in x else (x, x)) for x in names.split(','))
for n, ref in N.items():
    old = [l for l in d['lines'] if l['name'] == n]; R = []
    for i, (t, la, lo) in g['rels'].items():
        if box[0] < la < box[2] and box[1] < lo < box[3] and t['route'] in routes.split('|') and g['ref_of'](t) == ref:
            ps = [p for p in g['join']([w for r, w in g['geom'](i)['w'] if r in ('', 'member', 'forward', 'backward')]) if len(p) > 1]
            if ps: R.append(ps)
    R.sort(key=lambda ps: -sum(map(len, ps)))
    if not old or not R: print(n, 'not found', len(old), len(R)); continue
    new = [{**old[0], 'pts': [list(q) for q in g['rdp'](p)]} for ps in R[:2] for p in ps]; d['lines'] = [l for l in d['lines'] if l['name'] != n] + new; print(n, len(old), '->', len(new), 'pieces')
json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
