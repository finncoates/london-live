# Puts a city's drawn lines on their real track (or road, or ferry lane): every long straight cut between two of a line's
# points (a stop-to-stop sketch, as Glasgow's Subway was) is replaced by the shortest way between them along
# OpenStreetMap's ways (Overpass JSON with "out geom": railway=*, route=ferry ways, highways...). Points close to the track
# are first moved onto it. A cut is left alone where the ways give no route shorter than 2.2x the cut + 300 m.
#   python -I cities/retrack.py cities/glasgow.json osm.json [--kinds metro,tram] [--names "Subway,1"] [--th 150] [--dry]
#   then: python -I cities/simplify_lines.py cities/glasgow.json
import sys as _s; _s.stdout.reconfigure(encoding='utf-8', errors='replace')
import json, math, heapq, argparse
ap = argparse.ArgumentParser(); ap.add_argument('city'); ap.add_argument('osm'); ap.add_argument('--kinds'); ap.add_argument('--names')
ap.add_argument('--th', type=float, default=150, help='a cut longer than this (metres) is re-routed'); ap.add_argument('--snap', type=float, default=40)
ap.add_argument('--dry', action='store_true'); a = ap.parse_args()
KINDS = set(a.kinds.split(',')) if a.kinds else None; NAMES = set(a.names.split(',')) if a.names else None
K = 111320
def D(p, q): return math.hypot((p[0]-q[0])*K, (p[1]-q[1])*K*math.cos(math.radians(p[0])))
# ---- graph from the ways
nodes, adj, segs = {}, {}, []
for e in json.load(open(a.osm, encoding='utf-8'))['elements']:
    if e.get('type') != 'way' or 'geometry' not in e: continue
    t = e.get('tags', {}); pen = 3.0 if t.get('service') in ('yard', 'siding', 'spur') else 1.0
    ids, G = e.get('nodes') or [None]*len(e['geometry']), e['geometry']
    prev = None
    for nid, g in zip(ids, G):
        if g is None: prev = None; continue
        k = nid if nid is not None else (round(g['lat'], 6), round(g['lon'], 6)); nodes[k] = (g['lat'], g['lon'])
        if prev is not None and prev != k:
            w = D(nodes[prev], nodes[k])*pen; adj.setdefault(prev, []).append((k, w)); adj.setdefault(k, []).append((prev, w)); segs.append((prev, k))
        prev = k
CELL = 0.002
grid = {}
for s in segs:
    p, q = nodes[s[0]], nodes[s[1]]
    for i in range(math.floor(min(p[0], q[0])/CELL), math.floor(max(p[0], q[0])/CELL) + 1):
        for j in range(math.floor(min(p[1], q[1])/CELL), math.floor(max(p[1], q[1])/CELL) + 1): grid.setdefault((i, j), []).append(s)
def near(p, lim):  # nearest point on a way: (distance, projected point, segment)
    best = None; ci, cj = math.floor(p[0]/CELL), math.floor(p[1]/CELL); c = math.cos(math.radians(p[0]))
    for i in (ci-1, ci, ci+1):
        for j in (cj-1, cj, cj+1):
            for s in grid.get((i, j), ()):
                A, B = nodes[s[0]], nodes[s[1]]; ax, ay, bx, by = A[1]*c, A[0], B[1]*c, B[0]; px, py = p[1]*c, p[0]
                dx, dy = bx-ax, by-ay; L = dx*dx + dy*dy; t = 0 if L == 0 else max(0, min(1, ((px-ax)*dx + (py-ay)*dy)/L))
                x = (A[0] + t*(B[0]-A[0]), A[1] + t*(B[1]-A[1])); d = D(p, x)
                if d <= lim and (best is None or d < best[0]): best = (d, x, s)
    return best
def route(pa, pb, lim):  # shortest way from the point on segment pa[2] to the point on segment pb[2]
    xa, sa = pa[1], pa[2]; xb, sb = pb[1], pb[2]
    if set(sa) == set(sb): return [xa, xb]
    dist, back, h = {}, {}, []
    for n in sa: w = D(xa, nodes[n]); dist[n] = w; back[n] = None; heapq.heappush(h, (w, n))
    goal = {n: D(nodes[n], xb) for n in sb}; best, bn = None, None
    while h:
        w, n = heapq.heappop(h)
        if w > dist.get(n, 1e18) or w > lim: continue
        if best is not None and w >= best: break
        if n in goal and (best is None or w + goal[n] < best): best, bn = w + goal[n], n
        for m, ww in adj.get(n, ()):
            nw = w + ww
            if nw < dist.get(m, 1e18): dist[m] = nw; back[m] = n; heapq.heappush(h, (nw, m))
    if bn is None: return None
    path = []; n = bn
    while n is not None: path.append(nodes[n]); n = back[n]
    return [xa] + path[::-1] + [xb]
city = json.load(open(a.city, encoding='utf-8')); fixed = kept = 0; report = {}
for l in city['lines']:
    if KINDS and l.get('kind') not in KINDS or NAMES and str(l.get('name')) not in NAMES: continue
    P = l['pts']; out = [P[0]]; r = report.setdefault((l.get('kind'), l.get('name')), [0, 0])
    for p, q in zip(P, P[1:]):
        d = D(p, q)
        if d <= a.th: out.append(q); continue
        pa, pb = near(p, a.snap), near(q, a.snap); rt = route(pa, pb, 2.2*d + 300) if pa and pb else None
        if rt and sum(D(x, y) for x, y in zip(rt, rt[1:])) < 2.2*d + 300:
            out += [list(map(lambda v: round(v, 6), x)) for x in rt[1:-1]] + [q]; fixed += 1; r[0] += d
        else: out.append(q); kept += 1; r[1] += d
    l['pts'] = out
for k, (f, n) in sorted(report.items(), key=lambda x: -x[1][0]):
    if f or n: print(f'  {k[0]} {k[1]}: {f/1000:.1f} km of cuts re-routed, {n/1000:.1f} km left')
print(f'{a.city}: {fixed} cuts re-routed, {kept} left as they were')
if not a.dry: json.dump(city, open(a.city, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
