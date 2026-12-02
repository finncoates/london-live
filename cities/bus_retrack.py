# Puts the bus route map (cities/busnet tiles) on the road: a straight cut between two points of a route (the timetable
# shape was drawn stop to stop: Berlin's 166 across Treptower Park, Bulgaria's and Hungary's buses straight across the
# fields) is replaced by the shortest way between its ends along OpenStreetMap's roads. A cut whose middle is already on a
# road (a long straight street or motorway) is left alone, and so is one the roads give no sensible way for.
# Roads are held in flat arrays (a whole country of cuts, Hungary's 33,000, fits in a few hundred MB).
# (OSM_IDX=sparse_file_array,<file> keeps the node index on disk, for a PC short of memory)
#   python -I cities/bus_retrack.py region.osm.pbf "south,west,north,east" [--th 250] [--dry]
import sys as _s; _s.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, json, math, heapq, glob, argparse, osmium
from array import array
import numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); BN = os.path.join(HERE, 'busnet')
ap = argparse.ArgumentParser(); ap.add_argument('pbf'); ap.add_argument('box'); ap.add_argument('--th', type=float, default=250); ap.add_argument('--dry', action='store_true')
a = ap.parse_args(); S, W, N, E = [float(x) for x in a.box.split(',')]
OK = {'motorway', 'motorway_link', 'trunk', 'trunk_link', 'primary', 'primary_link', 'secondary', 'secondary_link', 'tertiary', 'tertiary_link',
      'unclassified', 'residential', 'busway', 'bus_guideway', 'living_street', 'road'}
K = 111320; KX = math.cos(math.radians((S + N)/2))*K
def D(p, q): return math.hypot((p[0]-q[0])*K, (p[1]-q[1])*K*math.cos(math.radians(p[0])))
inbox = lambda p: S <= p[0] <= N and W <= p[1] <= E
# ---- the cuts
tiles, cuts = {}, []
for f in glob.glob(os.path.join(BN, '*.json')):
    t = os.path.basename(f)[:-5]; la, lo = [int(x) for x in t.split('_')]
    if la/10 > N or (la + 1)/10 < S or lo/10 > E or (lo + 1)/10 < W: continue
    P = json.load(open(f)); tiles[t] = P
    for pi, poly in enumerate(P):
        for i, (p, q) in enumerate(zip(poly, poly[1:])):
            if D(p, q) > a.th and inbox(p) and inbox(q): cuts.append((t, pi, i))
print('tiles', len(tiles), 'cuts over', a.th, 'm:', len(cuts), flush=True)
if not cuts: print('on a road already 0, re-routed 0 (0 km of cuts), left 0'); raise SystemExit
C = 0.005; cells = set()
for t, pi, i in cuts:
    p, q = tiles[t][pi][i], tiles[t][pi][i + 1]; n = max(1, int(D(p, q)/200))
    for s in range(n + 1):
        ci, cj = math.floor((p[0] + (q[0]-p[0])*s/n)/C), math.floor((p[1] + (q[1]-p[1])*s/n)/C)
        for u in (-1, 0, 1):
            for v in (-1, 0, 1): cells.add((ci + u)*1000000 + cj + v)
# ---- the roads near them, as flat arrays
R, LA, LO, E0 = array('q'), array('d'), array('d'), array('q')  # node refs and places per occurrence; E0: an edge from occurrence k to k+1
for w in osmium.FileProcessor(a.pbf).with_locations(os.environ.get('OSM_IDX', 'flex_mem')).with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)).with_filter(osmium.filter.KeyFilter('highway')):
    h = w.tags.get('highway')
    if h not in OK and not (h == 'service' and w.tags.get('bus') in ('yes', 'designated')): continue
    if w.tags.get('access') in ('no', 'private') and w.tags.get('bus') not in ('yes', 'designated', 'permissive'): continue
    ns = [(n.ref, n.lat, n.lon) for n in w.nodes if n.location.valid()]
    if len(ns) < 2 or not any(math.floor(la/C)*1000000 + math.floor(lo/C) in cells for _, la, lo in ns): continue
    k0 = len(R)
    for r, la, lo in ns: R.append(r); LA.append(la); LO.append(lo)
    E0.extend(range(k0, k0 + len(ns) - 1))
del cells
R = np.frombuffer(R, dtype=np.int64); uniq, first, inv = np.unique(R, return_index=True, return_inverse=True); del R
LA, LO = np.frombuffer(LA, dtype=np.float64), np.frombuffer(LO, dtype=np.float64)
NLA, NLO = LA[first].copy(), LO[first].copy(); del LA, LO, first, uniq
E0 = np.frombuffer(E0, dtype=np.int64); ea, eb = inv[E0], inv[E0 + 1]; del E0, inv
keep = ea != eb; ea, eb = ea[keep], eb[keep]
wt = np.hypot((NLA[ea] - NLA[eb])*K, (NLO[ea] - NLO[eb])*KX)
nN = len(NLA); print('road nodes', nN, 'edges', len(ea), flush=True)
# adjacency (CSR) in plain arrays for a fast Python Dijkstra
src = np.concatenate([ea, eb]); dst = np.concatenate([eb, ea]); ww = np.concatenate([wt, wt]); o = np.argsort(src, kind='stable')
dst, ww = dst[o], ww[o]; ptr = np.zeros(nN + 1, dtype=np.int64); np.add.at(ptr, src + 1, 1); ptr = np.cumsum(ptr); del src, o
PTR, DST, WW = array('q', ptr.tobytes()), array('q', dst.tobytes()), array('d', ww.tobytes()); del dst, ww
XY = np.column_stack([NLO*KX, NLA*K]); TREE = cKDTree(XY)
# points every ~12 m along the roads, for "is this already on a road"
L = np.maximum(1, (wt/12).astype(np.int64)); idx = np.repeat(np.arange(len(ea)), L); f = (np.arange(len(idx)) - np.repeat(np.cumsum(L) - L, L) + 0.5)/np.repeat(L, L)
SAMP = cKDTree(XY[ea[idx]]*(1 - f)[:, None] + XY[eb[idx]]*f[:, None]); del idx, f, L, ea, eb, wt
xy = lambda p: (p[1]*KX, p[0]*K)
def route(i0, i1, lim):
    dist = {i0: 0.0}; back = {i0: -1}; h = [(0.0, i0)]; steps = 0
    while h and steps < 300000:
        w, n = heapq.heappop(h); steps += 1
        if n == i1: break
        if w > dist[n] or w > lim: continue
        for k in range(PTR[n], PTR[n + 1]):
            m = DST[k]; nw = w + WW[k]
            if nw < dist.get(m, 1e18): dist[m] = nw; back[m] = n; heapq.heappush(h, (nw, m))
    if i1 not in back: return None
    path = []; n = i1
    while n != -1: path.append((float(NLA[n]), float(NLO[n]))); n = back[n]
    return path[::-1], dist[i1]
def rdp(pts, tol=3.0):
    if len(pts) < 3: return pts
    k = math.cos(math.radians(pts[0][0]))*K
    def d(p, a_, b):
        ax, ay, bx, by, px, py = a_[1]*k, a_[0]*K, b[1]*k, b[0]*K, p[1]*k, p[0]*K
        dx, dy = bx - ax, by - ay; LL = dx*dx + dy*dy
        if LL == 0: return math.hypot(px - ax, py - ay)
        t = max(0, min(1, ((px - ax)*dx + (py - ay)*dy)/LL)); return math.hypot(px - ax - t*dx, py - ay - t*dy)
    keep = {0, len(pts) - 1}; st = [(0, len(pts) - 1)]
    while st:
        i, j = st.pop(); best, bi = 0, -1
        for x in range(i + 1, j):
            dd = d(pts[x], pts[i], pts[j])
            if dd > best: best, bi = dd, x
        if best > tol: keep.add(bi); st += [(i, bi), (bi, j)]
    return [pts[x] for x in sorted(keep)]
# ---- re-route
rep, onroad, fixed, left, km = {}, 0, 0, 0, 0.0
for t, pi, i in cuts:
    p, q = tiles[t][pi][i], tiles[t][pi][i + 1]; d = D(p, q)
    mids = [xy((p[0] + (q[0]-p[0])*f, p[1] + (q[1]-p[1])*f)) for f in (0.25, 0.5, 0.75)]
    if all(x < 18 for x in SAMP.query(mids)[0]): onroad += 1; continue
    if any(x > 60 for x in SAMP.query([xy(p), xy(q)])[0]): left += 1; continue  # (an end not near any road: outside this map, or off it)
    (da, db), (ia, ib) = TREE.query([xy(p), xy(q)])  # (the nearest junction or bend: on a long straight road it can be a few hundred metres on)
    if da > 400 or db > 400 or ia == ib: left += 1; continue
    r = route(int(ia), int(ib), 1.8*d + 400)
    if not r or r[1] > 1.8*d + 400 or len(r[0]) < 2: left += 1; continue
    rep.setdefault((t, pi), {})[i] = [[round(x[0], 5), round(x[1], 5)] for x in rdp(r[0])]; fixed += 1; km += d/1000
for (t, pi), RR in rep.items():
    poly = tiles[t][pi]; out = [poly[0]]
    for i in range(len(poly) - 1): out += RR.get(i, []) + [poly[i + 1]]
    tiles[t][pi] = out
print(f'on a road already {onroad}, re-routed {fixed} ({km:.0f} km of cuts), left {left}', flush=True)
if not a.dry:
    for t in {t for t, _ in rep}: json.dump(tiles[t], open(os.path.join(BN, t + '.json'), 'w'), separators=(',', ':'))
    print('tiles written', len({t for t, _ in rep}))
