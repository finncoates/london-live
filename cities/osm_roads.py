# The streets buses can use, for putting live buses on the road where the bus route map (cities/busnet) is incomplete
# (OpenStreetMap's bus routes are patchy in Belfast). Not drawn: only used to place buses and route their glides.
# Writes cities/roads/<lat*10>_<lon*10>.json (lists of polylines), for the tiles touching the box.
#   python -I cities/osm_roads.py region.osm.pbf "south,west,north,east"
import sys as _s; _s.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, json, math, osmium
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'roads'); os.makedirs(OUT, exist_ok=True)
pbf, (S, W, N, E) = _s.argv[1], [float(x) for x in _s.argv[2].split(',')]
OK = {'motorway', 'motorway_link', 'trunk', 'trunk_link', 'primary', 'primary_link', 'secondary', 'secondary_link', 'tertiary', 'tertiary_link',
      'unclassified', 'residential', 'busway', 'bus_guideway', 'living_street'}
tile = lambda p: f'{math.floor(p[0]*10)}_{math.floor(p[1]*10)}'
def simplify(pts, tol=2.5):
    if len(pts) < 3: return pts
    k = math.cos(math.radians(pts[0][0]))*111320
    def d(p, a, b):
        ax, ay, bx, by, px, py = a[1]*k, a[0]*111320, b[1]*k, b[0]*111320, p[1]*k, p[0]*111320
        dx, dy = bx - ax, by - ay; L = dx*dx + dy*dy
        if L == 0: return math.hypot(px - ax, py - ay)
        t = max(0, min(1, ((px - ax)*dx + (py - ay)*dy)/L)); return math.hypot(px - ax - t*dx, py - ay - t*dy)
    keep = {0, len(pts) - 1}; st = [(0, len(pts) - 1)]
    while st:
        i, j = st.pop(); best, bi = 0, -1
        for x in range(i + 1, j):
            dd = d(pts[x], pts[i], pts[j])
            if dd > best: best, bi = dd, x
        if best > tol: keep.add(bi); st += [(i, bi), (bi, j)]
    return [pts[x] for x in sorted(keep)]
out = {}
fp = osmium.FileProcessor(pbf).with_locations().with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)).with_filter(osmium.filter.KeyFilter('highway'))
for w in fp:
    h = w.tags.get('highway')
    if h not in OK and not (h == 'service' and w.tags.get('bus') in ('yes', 'designated')): continue
    if w.tags.get('access') in ('no', 'private') and w.tags.get('bus') not in ('yes', 'designated'): continue
    pts = [(round(n.lat, 5), round(n.lon, 5)) for n in w.nodes if n.location.valid()]
    if len(pts) < 2 or not any(S <= p[0] <= N and W <= p[1] <= E for p in pts): continue
    run, t0 = [], None
    for p in pts:  # split at tile edges (the piece crossing the edge kept whole in its first tile)
        t = tile(p)
        if t0 is not None and t != t0: run.append(p); out.setdefault(t0, []).append([list(q) for q in simplify(run)]); run = [p]
        else: run.append(p)
        t0 = t
    if len(run) >= 2: out.setdefault(t0, []).append([list(q) for q in simplify(run)])
for t, polys in out.items(): json.dump(polys, open(os.path.join(OUT, t + '.json'), 'w'), separators=(',', ':'))
print('tiles', len(out), 'pieces', sum(len(v) for v in out.values()), 'kB', sum(os.path.getsize(os.path.join(OUT, t + '.json')) for t in out)//1024)
