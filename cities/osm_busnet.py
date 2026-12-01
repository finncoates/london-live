# Fills gaps in the bus route map (cities/busnet/<lat*10>_<lon*10>.json) from OpenStreetMap's bus routes: every way of
# every route=bus / trolleybus relation inside the box, added to its 0.1-degree tiles where the map doesn't already have
# that road (no existing point within ~25 m). For places the national bus timetables don't reach (Northern Ireland,
# Sweden, most of Finland, Turin): live buses are put on these roads and glide along them.
#   python -I cities/osm_busnet.py region.osm.pbf "south,west,north,east"
import sys as _s; _s.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, json, math, osmium
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'busnet')
pbf, box = _s.argv[1], [float(x) for x in _s.argv[2].split(',')]; S, W, N, E = box
ways = set()
for r in osmium.FileProcessor(pbf, osmium.osm.RELATION).with_filter(osmium.filter.KeyFilter('route')):
    if r.tags.get('route') not in ('bus', 'trolleybus') or r.tags.get('type') != 'route': continue
    if any(k.startswith(('proposed', 'construction', 'disused', 'abandoned')) for k in dict(r.tags)): continue
    for m in r.members:
        if m.type == 'w' and m.role in ('', 'forward', 'backward', 'main'): ways.add(m.ref)
wn = {}
for w in osmium.FileProcessor(pbf, osmium.osm.WAY).with_filter(osmium.filter.IdFilter(ways)): wn[w.id] = [n.ref for n in w.nodes]
need = {n for v in wn.values() for n in v}; loc = {}
for n in osmium.FileProcessor(pbf, osmium.osm.NODE).with_filter(osmium.filter.IdFilter(need)):
    if n.location.valid(): loc[n.id] = (round(n.location.lat, 5), round(n.location.lon, 5))
def simplify(pts, tol=3.0):  # Douglas-Peucker, metres
    if len(pts) < 3: return pts
    k = math.cos(math.radians(pts[0][0]))*111320
    def d(p, a, b):
        ax, ay, bx, by, px, py = a[1]*k, a[0]*111320, b[1]*k, b[0]*111320, p[1]*k, p[0]*111320
        dx, dy = bx - ax, by - ay; L = dx*dx + dy*dy
        if L == 0: return math.hypot(px - ax, py - ay)
        t = max(0, min(1, ((px - ax)*dx + (py - ay)*dy)/L)); return math.hypot(px - ax - t*dx, py - ay - t*dy)
    keep = [0, len(pts) - 1]; st = [(0, len(pts) - 1)]
    while st:
        i, j = st.pop(); best, bi = 0, -1
        for x in range(i + 1, j):
            dd = d(pts[x], pts[i], pts[j])
            if dd > best: best, bi = dd, x
        if best > tol: keep.append(bi); st += [(i, bi), (bi, j)]
    return [pts[x] for x in sorted(set(keep))]
tile = lambda p: f'{math.floor(p[0]*10)}_{math.floor(p[1]*10)}'
cells = lambda p: (round(p[0]*4000), round(p[1]*2500))  # ~28 m x ~25 m (at 60 N: ~14 m wide; fine)
tiles, cover = {}, {}
def load(t):
    if t not in tiles:
        f = os.path.join(OUT, t + '.json'); tiles[t] = json.load(open(f)) if os.path.exists(f) else []
        cover[t] = {cells(q) for poly in tiles[t] for q in poly}; tiles[t + '+'] = 0
    return tiles[t]
added = 0
for wid, ns in wn.items():
    pts = [loc[n] for n in ns if n in loc]
    if len(pts) < 2 or not any(S <= p[0] <= N and W <= p[1] <= E for p in pts): continue
    # densify to ~20 m to judge coverage, then cut into runs not already on the map, split at tile edges
    run, cur_t = [], None
    def flush():
        global added
        if len(run) >= 2:
            sp = simplify(run); load(cur_t).append([list(q) for q in sp]); cover[cur_t] |= {cells(q) for q in run}; tiles[cur_t + '+'] += 1; added += 1
    for i, p in enumerate(pts):
        t = tile(p); load(t)
        ci, cj = cells(p); new = not any((ci + a, cj + b) in cover[t] for a in (-1, 0, 1) for b in (-1, 0, 1))
        if not new or t != cur_t:
            if run and t != cur_t and new: run.append(p)  # (the piece reaches the tile edge)
            flush(); run = [p] if new else []; cur_t = t
        else: run.append(p)
    flush()
n_t = 0
for t, polys in list(tiles.items()):
    if t.endswith('+') or not tiles[t + '+']: continue
    json.dump(polys, open(os.path.join(OUT, t + '.json'), 'w'), separators=(',', ':')); n_t += 1
print('bus route ways', len(wn), 'pieces added', added, 'tiles written', n_t)
