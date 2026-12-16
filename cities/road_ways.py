# The streets between neighbouring stops, for the baked bus cities whose timetable has no road shapes (Mumbai, Chennai, Curitiba, Cali…):
# sched.ways {"<stop>_<stop>": encoded line} in cities/bs-<city>.json, the stops by their place in stations, in base 36. Each pair once,
# however many routes run it (Chennai: 12,500 pairs, not 3,900 routes). Worked out here, on OpenStreetMap's roads: each stop's nearest
# roads, the cheapest way through them all in a route's order (big roads before lanes, one-way streets kept), the way most routes take.
#   python -I cities/road_ways.py <region.osm.pbf> <city> …      after bus_cities.py; then bs_net.py <city> and pack.py
#   python -I cities/road_ways.py osm <city> …      the same without a region's file: only the roads about the routes that lack them, from Overpass
# (the roads read are kept in .build/roads/<city>.json, so '-' in place of the region's file works the second time)
import sys, os; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.stdout.reconfigure(encoding='utf-8')
import json, math, heapq, collections, time
from bus_bake import enc, rdp, b36
B = os.path.join(H, '.build', 'roads'); os.makedirs(B, exist_ok=True); K = 111320
COST = {'motorway': 1, 'trunk': 1, 'primary': 1, 'secondary': 1, 'tertiary': 1.08, 'unclassified': 1.3, 'residential': 1.4, 'living_street': 1.8, 'busway': .9, 'bus_guideway': .9, 'service': 2.2, 'road': 1.5, 'pedestrian': 4}
COST.update({k + '_link': v*1.03 for k, v in list(COST.items())[:5]})
def way(t, P): # a road a bus can use: [cost, forward, back, points], or None
    h = t.get('highway'); c = COST.get(h); bus = t.get('bus') or t.get('psv')
    if c is None or t.get('area') == 'yes' or bus == 'no': return None
    if bus not in ('yes', 'designated') and (h == 'pedestrian' or t.get('access') in ('no', 'private') or t.get('motor_vehicle') in ('no', 'private') or t.get('service') in ('driveway', 'parking_aisle', 'drive-through')): return None
    o = t.get('oneway') or ('yes' if t.get('junction') in ('roundabout', 'circular') or h in ('motorway', 'motorway_link') else 'no')
    both = t.get('oneway:bus') == 'no' or t.get('oneway:psv') == 'no' or (t.get('busway') or '').startswith('opposite')
    return [c, o != '-1' or both, o not in ('yes', '1', 'true') or both, P] if len(P) > 1 else None
def osm(key, segs=None): # the roads along the hops that have none, in squares of 0.04 degrees, asked of Overpass a few at a time
    import urllib.request, urllib.parse
    d = json.load(open(os.path.join(H, f'bs-{key}.json'), encoding='utf-8')); X = [s[2:4] for s in d['stations']]; C = set(); Z = .04; M = .012
    for a, b in segs or {(tuple(X[i]), tuple(X[j])) for p in d['sched']['patterns'] if 'sh' not in p and p['kind'] == 'bus' for i, j in zip(p['s'], p['s'][1:])}:
        n = int(math.hypot(a[0]-b[0], a[1]-b[1])/.015) + 1
        if n > 40: continue # (60 km without a stop: a misplaced one, or a coach)
        for k in range(n + 1):
            la, lo = a[0] + (b[0]-a[0])*k/n, a[1] + (b[1]-a[1])*k/n; C |= {(math.floor((la + x)/Z), math.floor((lo + y)/Z)) for x in (-M, 0, M) for y in (-M, 0, M)}
    rows = []
    for y, x in sorted(C):
        if rows and rows[-1][0] == y and rows[-1][2] == x - 1 and x - rows[-1][1] < 5: rows[-1][2] = x
        else: rows.append([y, x, x])
    print(key, len(C), 'squares in', len(rows), 'strips', flush=True); W = {}
    for k in range(0, len(rows), 8):
        q = '[out:json][timeout:120];(' + ''.join(f'way[highway~"^({"|".join(COST)})$"]({y*Z:.3f},{a*Z:.3f},{(y+1)*Z:.3f},{(b+1)*Z:.3f});' for y, a, b in rows[k:k+8]) + ');out tags geom;'
        for n in range(6):
            try:
                with urllib.request.urlopen(urllib.request.Request('https://overpass.private.coffee/api/interpreter', urllib.parse.urlencode({'data': q}).encode(), {'User-Agent': 'london-live-map/1.0'}), timeout=180) as f: j = json.load(f)
                if j.get('remark'): raise ValueError(j['remark'][:80])
                break
            except Exception as e: print('  again:', e, flush=True); time.sleep(30*(n + 1))
        else: raise SystemExit('Overpass does not answer')
        for w in j['elements']:
            v = way(w.get('tags') or {}, [(round(g['lat'], 6), round(g['lon'], 6)) for g in w.get('geometry') or [] if g])
            if v: W[w['id']] = v
        print('  ', key, min(k + 8, len(rows)), 'of', len(rows), len(W), 'roads', flush=True); time.sleep(6)
    W = list(W.values()); json.dump(W, open(os.path.join(B, key + ('-gaps' if segs else '') + '.json'), 'w'), separators=(',', ':')); return W
def roads(pbf, boxes): # {city: [[cost, forward, back, [points]], …]}: the roads a bus can use in each box
    import osmium
    out = {k: [] for k in boxes}
    for w in osmium.FileProcessor(pbf).with_locations().with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)).with_filter(osmium.filter.KeyFilter('highway')):
        t = w.tags; h = t.get('highway'); c = COST.get(h); bus = t.get('bus') or t.get('psv')
        if c is None or t.get('area') == 'yes' or bus == 'no': continue
        ok = bus in ('yes', 'designated')
        if not ok and (h == 'pedestrian' or t.get('access') in ('no', 'private') or t.get('motor_vehicle') in ('no', 'private') or t.get('service') in ('driveway', 'parking_aisle', 'drive-through')): continue
        o = t.get('oneway') or ('yes' if t.get('junction') in ('roundabout', 'circular') or h in ('motorway', 'motorway_link') else 'no')
        both = t.get('oneway:bus') == 'no' or t.get('oneway:psv') == 'no' or (t.get('busway') or '').startswith('opposite'); f, b = o != '-1' or both, o not in ('yes', '1', 'true') or both
        try: P = [(round(n.lat, 6), round(n.lon, 6)) for n in w.nodes if n.location.valid()]
        except Exception: continue
        if len(P) < 2: continue
        for k, (s, we, n, e) in boxes.items():
            if any(s < p[0] < n and we < p[1] < e for p in (P[0], P[-1], P[len(P)//2])): out[k].append([c, f, b, P])
    return out
class Net:
    def __init__(N, W, kx):
        N.kx = kx; n = collections.Counter()
        for _, _, _, P in W:
            for i, p in enumerate(P): n[p] += 1 + (i in (0, len(P) - 1))
        N.E = []; N.adj = collections.defaultdict(list); N.G = collections.defaultdict(set); N.S = 60
        for c, f, b, P in W:
            cur = [P[0]]
            for p in P[1:]:
                cur.append(p)
                if n[p] > 1 or len(cur) > 400: N.edge(c, f, b, cur); cur = [p]
            if len(cur) > 1: N.edge(c, f, b, cur)
    def edge(N, c, f, b, P):
        Q = [(lo*N.kx, la*K) for la, lo in P]; cum = [0.0]
        for a, d in zip(Q, Q[1:]): cum.append(cum[-1] + math.hypot(a[0]-d[0], a[1]-d[1]))
        e = len(N.E); u, v = P[0], P[-1]; N.E.append((u, v, c, f, b, Q, cum))
        if f: N.adj[u].append((v, cum[-1]*c, e, 1))
        if b: N.adj[v].append((u, cum[-1]*c, e, 0))
        for a, d in zip(Q, Q[1:]):
            m = max(1, int(math.hypot(a[0]-d[0], a[1]-d[1])/(N.S/2)))
            for i in range(m + 1): N.G[int((a[0] + (d[0]-a[0])*i/m)//N.S), int((a[1] + (d[1]-a[1])*i/m)//N.S)].add(e)
    def spots(N, x, y, most=6): # the roads by a stop: [(metres away, edge, metres along it)]
        for r in (2, 4):
            c = {e for i in range(-r, r + 1) for j in range(-r, r + 1) for e in N.G.get((int(x//N.S) + i, int(y//N.S) + j), ())}; o = []
            for e in c:
                Q, cum = N.E[e][5:]; best = None
                for i, (a, b) in enumerate(zip(Q, Q[1:])):
                    dx, dy = b[0]-a[0], b[1]-a[1]; L2 = dx*dx + dy*dy; t = max(0, min(1, ((x-a[0])*dx + (y-a[1])*dy)/L2)) if L2 else 0; d = math.hypot(a[0] + dx*t - x, a[1] + dy*t - y)
                    if best is None or d < best[0]: best = (d, e, cum[i] + t*math.sqrt(L2))
                if best[0] < r*N.S - 20: o.append(best)
            if o: break
        o.sort(); return o[:most]
    def ways(N, a, B, lim): # from one spot to each of the others: [(cost, path)], path = [(edge, from, to)]
        _, e0, o0 = a; u, v, c, f, b, _, cum = N.E[e0]; L = cum[-1]; dist = {}; prev = {}; h = []; res = [None]*len(B)
        def better(k, d, p):
            if res[k] is None or d < res[k][0]: res[k] = (d, p)
        for k, (_, e, o) in enumerate(B):
            if e == e0 and (o >= o0 and f or o <= o0 and b): better(k, abs(o - o0)*c, ('same', None))
        for n, d, w in ((v, (L - o0)*c, f), (u, o0*c, b)):
            if w and d < dist.get(n, 1e18): dist[n] = d; prev[n] = None; heapq.heappush(h, (d, n))
        at = collections.defaultdict(list)
        for k, (_, e, o) in enumerate(B):
            x = N.E[e]
            if x[3]: at[x[0]].append((k, o*x[2], 1))
            if x[4]: at[x[1]].append((k, (x[6][-1] - o)*x[2], 0))
        while h:
            d, n = heapq.heappop(h)
            if d > lim or all(r and r[0] <= d for r in res): break
            if d > dist[n]: continue
            for k, x, w in at.get(n, ()): better(k, d + x, (n, w))
            for m, x, e, w in N.adj.get(n, ()):
                if d + x < dist.get(m, 1e18): dist[m] = d + x; prev[m] = (n, e, w); heapq.heappush(h, (d + x, m))
        for k, r in enumerate(res): # (only the way itself kept, not the whole search: Chennai's took all the memory there was)
            if r and r[1][0] != 'same':
                n, w = r[1]; mid = []
                while prev[n] is not None: m, e, d = prev[n]; mid.append((e, d)); n = m
                res[k] = (r[0], (n, w, tuple(mid[::-1])))
        return res
    def line(N, a, b, p): # the points of one of those paths
        cut = lambda e, s, t: (lambda Q, cum: [N.pt(e, s)] + [q for q, c in zip(Q, cum) if s < c < t] + [N.pt(e, t)] if s <= t else ([N.pt(e, t)] + [q for q, c in zip(Q, cum) if t < c < s] + [N.pt(e, s)])[::-1])(*N.E[e][5:])
        if p[0] == 'same': return cut(a[1], a[2], b[2])
        n, w, mid = p; L = lambda e: N.E[e][6][-1]
        s = N.E[a[1]]; o = cut(a[1], a[2], L(a[1])) if n == s[1] and s[3] and not (n == s[0] and s[4] and a[2] < L(a[1]) - a[2]) else cut(a[1], a[2], 0)
        for e, d in mid: o += N.E[e][5] if d else N.E[e][5][::-1]
        return o + (cut(b[1], 0, b[2]) if w else cut(b[1], L(b[1]), b[2]))
    def pt(N, e, s):
        Q, cum = N.E[e][5:]
        for i in range(1, len(cum)):
            if cum[i] >= s: t = (s - cum[i-1])/((cum[i] - cum[i-1]) or 1); return (Q[i-1][0] + (Q[i][0]-Q[i-1][0])*t, Q[i-1][1] + (Q[i][1]-Q[i-1][1])*t)
        return Q[-1]
def city(key, W):
    t0 = time.time(); F = os.path.join(H, f'bs-{key}.json'); d = json.load(open(F, encoding='utf-8')); S = d['sched']; X = [s[2:4] for s in d['stations']]; kx = K*math.cos(math.radians(sorted(x[0] for x in X)[len(X)//2])); P = [(lo*kx, la*K) for la, lo in X]
    N = Net(W, kx); seqs = collections.Counter(tuple(p['s']) for p in S['patterns'] if 'sh' not in p and p['kind'] == 'bus'); D = lambda i, j: math.hypot(P[i][0]-P[j][0], P[i][1]-P[j][1]); SP = {}; HOP = {}; votes = collections.defaultdict(collections.Counter); far = set()
    def spots(i):
        if i not in SP: SP[i] = N.spots(*P[i]); far.update([i] if not SP[i] else [])
        return SP[i]
    def hop(i, j):
        if (i, j) not in HOP: a = D(i, j); HOP[i, j] = [N.ways(s, spots(j), 3*a + 1500) for s in spots(i)]
        return HOP[i, j]
    for n, s in enumerate(seqs):
        run = []
        def flush(run): # the best road at each stop, all along the run
            if len(run) < 2: return
            best = [(x[0]*4, None) for x in spots(run[0])]; back = [best]
            for i, j in zip(run, run[1:]):
                M = hop(i, j); now = []
                for k, x in enumerate(spots(j)):
                    w = min(((back[-1][q][0] + M[q][k][0], q) for q in range(len(M)) if back[-1][q] and M[q][k]), default=None); now.append((w[0] + x[0]*4, w[1]) if w else None)
                if not any(now): cut = [run[:run.index(i) + 1], run[run.index(i) + 1:]]; back.append(None); break
                back.append(now)
            if back[-1] is None: flush(cut[0]); flush(cut[1]); return
            k = min((v[0], q) for q, v in enumerate(back[-1]) if v)[1]
            for n in range(len(run) - 1, 0, -1): q = back[n][k][1]; votes[run[n-1], run[n]][q, k] += 1; k = q
        for i in s:
            if not spots(i): flush(run); run = []
            elif not run or run[-1] != i: run.append(i)
        # (a stop met twice, round a loop: each half on its own, so that 'index' finds the right one)
        a = 0; seen = set(); parts = []
        for x, i in enumerate(run):
            if i in seen: parts.append(run[a:x]); a = x - 1; seen = {run[x-1]}
            seen.add(i)
        for r in parts + [run[a:]]: flush(r)
        if n % 500 == 499: print('  ', key, n + 1, 'of', len(seqs), round(time.time() - t0), 's', flush=True)
    out = {}; long_ = 0; want = {h for s in seqs for h in zip(s, s[1:]) if D(*h) > 30}
    for (i, j), v in sorted(votes.items()):
        q, k = v.most_common(1)[0][0]; w = N.line(SP[i][q], SP[j][k], HOP[i, j][q][k][1]); L = sum(math.hypot(a[0]-b[0], a[1]-b[1]) for a, b in zip(w, w[1:])); a = D(i, j)
        if a < 30: continue
        if L > 3*a + 800: long_ += 1; continue # (no way that makes sense: the page finds one, or goes straight)
        out[b36(i) + '_' + b36(j)] = enc([(y/K, x/kx) for x, y in rdp([p for x, p in enumerate(w) if not x or p != w[x-1]], 5.0)])
    S['ways'] = out; json.dump(d, open(F, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
    print(key, len(N.E), 'roads;', len(out), 'of', len(want), 'pairs of stops by road,', long_, 'too long a way round,', len(far), 'stops far from any road;', sum(map(len, out.values()))//1024, 'KB of ways,', os.path.getsize(F)//1024, 'KB in all,', round(time.time() - t0), 's', flush=True)
if __name__ == '__main__':
    pbf, keys = sys.argv[1], sys.argv[2:]; boxes = {}; R = {}
    for k in keys:
        f = os.path.join(B, k + '.json')
        if pbf == 'osm': R[k] = osm(k); continue
        if pbf == '-' and os.path.exists(f): R[k] = json.load(open(f)); R[k] = [[c, a, b, [tuple(p) for p in P]] for c, a, b, P in R[k]]; continue
        X = json.load(open(os.path.join(H, f'bs-{k}.json'), encoding='utf-8'))['stations']; A, O = sorted(s[2] for s in X), sorted(s[3] for s in X); m = lambda v, q: v[int((len(v) - 1)*q)]
        boxes[k] = (m(A, .002) - .05, m(O, .002) - .05, m(A, .998) + .05, m(O, .998) + .05)
    if boxes:
        print('reading roads', boxes, flush=True)
        for k, w in roads(pbf, boxes).items(): json.dump(w, open(os.path.join(B, k + '.json'), 'w'), separators=(',', ':')); R[k] = w
    for k in keys: print(k, len(R[k]), 'road pieces', flush=True); city(k, R[k])
