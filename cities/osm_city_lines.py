# A city's trams, light rail and metro straight from OpenStreetMap's route relations, for a city whose own timetable is
# closed or has no shapes (Stockholm, where Sweden's needs a key; German and Italian cities that only Transitous carries):
# every route relation of the given kinds inside the box, drawn along its ways, named by its ref (as the timetable names
# the line, so Transitous's vehicles find it) in OSM's own colour, with its stops as stations. Writes a city file and
# adds/updates its entry in cities/fr-index.json.
#   python -I cities/osm_city_lines.py region.osm.pbf <id> "<Name>" "south,west,north,east" [--routes tram,light_rail,subway]
#        [--network REGEX] [--colour "REF=#hex,..."] [--kind "REF=metro,..."] [--drop REGEX] [--cc se]
# Then: line_snap is not needed (the ways are the track); simplify_lines.py thins the points.
import sys as _s; _s.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, json, math, argparse, osmium
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('pbf'); ap.add_argument('id'); ap.add_argument('name'); ap.add_argument('box')
ap.add_argument('--routes', default='tram,light_rail,subway'); ap.add_argument('--network'); ap.add_argument('--colour'); ap.add_argument('--kind')
ap.add_argument('--drop'); ap.add_argument('--nameref', action='store_true', help='a train line with no ref takes its name (Japan: JR lines often have none); a non-ASCII ref (a named service: 踊り子, はやて) is left out'); ap.add_argument('--cc', default='xx'); ap.add_argument('--default', default='#00985F', help='colour for a line OSM gives none')
a = ap.parse_args()
S, W, N, E = [float(x) for x in a.box.split(',')]; ROUTES = set(a.routes.split(','))
pair = lambda s: dict(x.split('=', 1) for x in s.split(',')) if s else {}
COLS, KINDS = pair(a.colour), pair(a.kind)
KIND = {'tram': 'tram', 'light_rail': 'tram', 'subway': 'metro', 'monorail': 'metro', 'train': 'train', 'funicular': 'metro'}
rels = []  # (ref, kind, colour, [way ids], [stop node ids])
for r in osmium.FileProcessor(a.pbf, osmium.osm.RELATION).with_filter(osmium.filter.KeyFilter('route')):
    t = r.tags; rt = t.get('route')
    if rt not in ROUTES or t.get('type') != 'route': continue
    if t.get('state') in ('proposed', 'construction', 'disused', 'abandoned') or any(k.startswith(('proposed', 'construction', 'disused')) for k in dict(t)): continue  # (Florence's T2.2 to Sesto, still being built)
    ref = (t.get('ref') or '').strip()
    if a.nameref:
        if ref and not ref.isascii() and rt == 'train': continue  # (a named express service: it only runs over lines drawn already)
        if not ref and rt in ('train', 'light_rail', 'monorail'): ref = re.split(r'\s*[(（:：]', t.get('name', ''))[0].strip()
    if not ref or (a.drop and re.search(a.drop, ref)): continue
    if a.network and not re.search(a.network, ' '.join([t.get('network', ''), t.get('operator', ''), t.get('name', '')]), re.I): continue
    ways = [m.ref for m in r.members if m.type == 'w' and m.role in ('', 'forward', 'backward', 'main', 'route')]  # ('route': Ankara's Ankaray)
    stops = [m.ref for m in r.members if m.type == 'n' and m.role.startswith('stop')]
    if ways: rels.append((ref, KINDS.get(ref, KIND[rt]), COLS.get(ref) or (t.get('colour') or '').strip(), ways, stops))
need_w = {w for x in rels for w in x[3]}; wn = {}
for w in osmium.FileProcessor(a.pbf, osmium.osm.WAY).with_filter(osmium.filter.IdFilter(need_w)): wn[w.id] = [n.ref for n in w.nodes]
need_n = {n for v in wn.values() for n in v} | {s for x in rels for s in x[4]}; loc, nm = {}, {}
for n in osmium.FileProcessor(a.pbf, osmium.osm.NODE).with_filter(osmium.filter.IdFilter(need_n)):
    if n.location.valid(): loc[n.id] = (round(n.location.lat, 6), round(n.location.lon, 6)); nm[n.id] = n.tags.get('name', '')
inbox = lambda p: S <= p[0] <= N and W <= p[1] <= E
def pieces(ws):  # the ways joined end to end where they meet; a gap starts a new piece
    out, pts = [], []
    for w in ws:
        ns = wn.get(w)
        if not ns: continue
        if pts and ns[-1] == pts[-1]: ns = ns[::-1]
        elif pts and ns[0] != pts[-1]:
            if len(out) == 0 and len(pts) == len(wn.get(ws[0], [])) and (ns[0] == pts[0] or ns[-1] == pts[0]): pts = pts[::-1]; ns = ns if ns[0] == pts[-1] else ns[::-1]
            else: out.append(pts); pts = []
        pts += ns[1:] if pts and ns[0] == pts[-1] else ns
    out.append(pts)
    return [[list(loc[n]) for n in p if n in loc] for p in out if len(p) > 1]
def hexcol(c):
    c = c.strip()
    if re.fullmatch(r'#?[0-9a-fA-F]{6}', c): return '#' + c.lstrip('#').upper()
    if re.fullmatch(r'#?[0-9a-fA-F]{3}', c): return '#' + ''.join(ch*2 for ch in c.lstrip('#')).upper()
    return {'red': '#E2231A', 'blue': '#0072BC', 'green': '#00985F', 'yellow': '#FFCC00', 'orange': '#F7941D', 'purple': '#8E3A96', 'brown': '#8B5A2B', 'grey': '#8A8A8A', 'gray': '#8A8A8A', 'pink': '#EC619F', 'black': '#333333'}.get(c.lower())
lines, stations, n_by, cov = [], [], {}, {}  # cov: each line's drawn points, on a ~35 m grid
for ref, kind, col, ws, ss in rels:
    ps = [p for p in pieces(ws) if any(inbox(q) for q in p)]
    if not ps: continue
    k = (ref, kind); n_by[k] = n_by.get(k, 0) + 1
    if n_by[k] > 2:  # a third variant (a short working, a branch, a diversion) only where it adds track not yet drawn
        G = cov.get(k, set()); new = sum(1 for p in ps for q in p if (round(q[0]*3000), round(q[1]*2000)) not in G)
        if new < max(5, 0.1*sum(len(p) for p in ps)): continue
    for p in ps: cov.setdefault(k, set()).update((round(q[0]*3000), round(q[1]*2000)) for q in p)
    c = hexcol(col) if col else None; c = c or a.default
    for p in ps:
        if len(p) > 2: lines.append({'name': ref, 'kind': kind, 'col': c, 'pts': p})
    for s in ss:
        if s in loc and nm.get(s) and inbox(loc[s]):
            la, lo = loc[s]
            hit = next((st for st in stations if st[1].lower() == nm[s].lower() and math.hypot((st[2] - la)*111, (st[3] - lo)*111*math.cos(math.radians(la))) < 0.4), None)
            if hit:
                if not any(x[0] == ref and x[2] == kind for x in hit[4]): hit[4].append([ref, c, kind])
            else: stations.append([f'osm{s}', nm[s], la, lo, [[ref, c, kind]]])
# one colour per line name (directions or pieces OSM coloured differently)
first = {}
for l in lines: first.setdefault((l['name'], l['kind']), l['col'])
for l in lines: l['col'] = first[(l['name'], l['kind'])]
out = os.path.join(HERE, f'{a.cc}-{a.id}.json')
json.dump({'lines': lines, 'stations': stations, 'op': a.name}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
ix = os.path.join(HERE, 'fr-index.json'); I = json.load(open(ix, encoding='utf-8'))
ent = {'id': a.id, 'name': a.name, 'box': [S, W, N, E], 'url': f'cities/{a.cc}-{a.id}.json', 'bus': ['#4E6E9E', '#97A6BF']}
I = [e for e in I if e.get('id') != a.id] + [ent]
json.dump(I, open(ix, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(out, len(lines), 'lines', len(stations), 'stations', sorted({(l['name'], l['kind'], l['col']) for l in lines}))
