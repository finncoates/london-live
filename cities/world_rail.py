# The railways of every country not drawn yet, into the shared rail tiles (cities/nr/<lat*2>_<lon*2>.json, all.json):
# every track a passenger train route uses (OpenStreetMap's route=train) and, except where main lines are mostly freight
# (USA, Canada, Mexico, Brazil, Australia, South Africa), every main line; one line per pair of parallel tracks.
#   python -I cities/world_rail.py     (from .build/world/rail_route.tsv and rail_main.tsv: QLever; ne.geojson: countries)
# Its lines are kept apart in .build/world/railtiles.json, so a rebuild replaces them: rail_tiles.py first, then this.
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, json, math, re, collections, time
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'world'); NR = os.path.join(H, 'nr'); t0 = time.time()
DONE = set('gb fr nl be lu ie dk lt ee lv pt si hr cz cy is hu ch at es gr bg ro rs sk ba md mk al me ua ge am az xk tr se'.split())
FREIGHT = set('us ca mx br au za'.split())
N = []
for f in json.load(open(os.path.join(B, 'ne.geojson'), encoding='utf-8'))['features']:
    p = f['properties']; cc = (p['ISO_A2_EH'] if p['ISO_A2_EH'] != '-99' else {'Kosovo': 'XK', 'N. Cyprus': 'CY'}.get(p['NAME'], '')).lower(); g = f['geometry']
    for r in ([g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']): N.append((min(q[0] for q in r[0]), min(q[1] for q in r[0]), max(q[0] for q in r[0]), max(q[1] for q in r[0]), r[0], cc))
def inside(x, y, R):
    c = False; j = len(R) - 1
    for i in range(len(R)):
        if (R[i][1] > y) != (R[j][1] > y) and x < (R[j][0]-R[i][0])*(y-R[i][1])/(R[j][1]-R[i][1]) + R[i][0]: c = not c
        j = i
    return c
CC = {}
def country(la, lo): # per ~2 km cell
    k = (round(la*50), round(lo*40)); v = CC.get(k)
    if v is None:
        at = lambda la, lo: next((cc for a, b, c, d, R, cc in N if a <= lo <= c and b <= la <= d and inside(lo, la, R)), '')
        v = at(la, lo) or next((c for r in (.02, .05, .1, .2, .3) for j in range(12) if (c := at(la + r*math.sin(j*math.pi/6), lo + r*math.cos(j*math.pi/6)/max(.2, math.cos(math.radians(la)))))), ''); CC[k] = v # (the map of countries is coarse: a line along the shore is in the sea on it, and Colombo's coast railway, with every other like it, wasn't drawn until 15 Dec 2026)
    return v
W = {}
for f, main in (('rail_route.tsv', False), ('rail_main.tsv', True)):
    for l in open(os.path.join(B, f), encoding='utf-8'):
        if '/way/' not in l[:50] or 'LINESTRING' not in l[:90]: continue
        u, g = l.split('\t', 1); i = u[u.rindex('/')+1:-1]
        if i in W: continue
        s = g[g.index('(')+1:g.index(')')].split(','); p = [tuple(map(float, q.split())) for q in s]; p = [(round(y, 5), round(x, 5)) for x, y in p]; m = p[len(p)//2]; cc = country(*m)
        if cc in DONE or not cc or main and cc in FREIGHT: continue
        W[i] = p
print(len(W), 'tracks', round(time.time()-t0), 's', flush=True)
# ways end to end where exactly two meet
E = collections.defaultdict(list)
for i, p in W.items(): E[p[0]].append(i); E[p[-1]].append(i)
used, L = set(), []
for i in W:
    if i in used: continue
    used.add(i); p = list(W[i])
    for _ in range(2):
        while len(p) < 4000:
            at = E[p[-1]]; nx = [j for j in at if j not in used]
            if len(at) != 2 or len(nx) != 1: break
            q = W[nx[0]]; used.add(nx[0]); p += q[1:] if q[0] == p[-1] else q[::-1][1:]
        p.reverse()
    L.append(p)
print(len(L), 'chains', round(time.time()-t0), 's', flush=True)
C = 30; seen = set(); keep = []
def cells(a, b, k):
    n = max(1, int(math.hypot((b[0]-a[0])*111320, (b[1]-a[1])*111320*k)//25)); ang = int((math.atan2(b[0]-a[0], (b[1]-a[1])*k) % math.pi)/(math.pi/6)) % 6
    return [(int((a[0] + (b[0]-a[0])*t/n)*111320/C), int((a[1] + (b[1]-a[1])*t/n)*111320*k/C), ang) for t in range(n + 1)]
kof = lambda la: math.cos(math.radians(round(la)))
for p in sorted(L, key=len, reverse=True):
    run, mine = [], []
    for a, b in zip(p, p[1:]):
        cs = cells(a, b, kof(a[0])); dup = all(any((x+i, y+j, (z+d) % 6) in seen for d in (0, 1, -1) for i in (0, 1, -1) for j in (0, 1, -1)) for x, y, z in cs[::2] + cs[-1:])
        if not dup: run += [a, b] if not run else [b]; mine += cs
        elif run:
            if len(run) > 1: keep.append(run)
            run = []
    if len(run) > 1: keep.append(run)
    seen.update(mine)
ln = lambda p: sum(math.hypot((b[0]-a[0])*111320, (b[1]-a[1])*111320*kof(a[0])) for a, b in zip(p, p[1:]))
keep = [p for p in keep if ln(p) > 120]
print(len(keep), 'lines', round(sum(map(ln, keep))/1000), 'km', round(time.time()-t0), 's', flush=True)
def dp(P, eps):
    if len(P) < 3: return P
    k = kof(P[0][0]); ks = {0, len(P)-1}; st = [(0, len(P)-1)]
    while st:
        a, b = st.pop(); ax, ay = P[a][1]*k, P[a][0]; dx, dy = P[b][1]*k-ax, P[b][0]-ay; D = math.hypot(dx, dy); m = dm = 0
        for j in range(a+1, b):
            x, y = P[j][1]*k-ax, P[j][0]-ay; t = max(0, min(1, (x*dx+y*dy)/(D*D))) if D else 0; d = math.hypot(x-dx*t, y-dy*t)*111320
            if d > dm: m, dm = j, d
        if dm > eps: ks.add(m); st += [(a, m), (m, b)]
    return [P[i] for i in sorted(ks)]
T = collections.defaultdict(list); tk = lambda q: f'{math.floor(q[0]*2)}_{math.floor(q[1]*2)}'
for p in keep:
    q = dp(p, 7); run = [q[0]]
    for pt in q[1:]:
        run.append(pt)
        if tk(pt) != tk(run[0]): T[tk(run[0])].append(run); run = [pt]
    if len(run) > 1: T[tk(run[0])].append(run)
rt = os.path.join(B, 'railtiles.json'); old = json.load(open(rt)) if os.path.exists(rt) else {}
def rd(f): return json.load(open(f)) if os.path.exists(f) else []
def wr(f, d):
    with open(f + '.tmp', 'w') as o: json.dump(d, o, separators=(',', ':'))
    os.replace(f + '.tmp', f)
for t in set(old) | set(T):
    f = os.path.join(NR, t + '.json'); was = {json.dumps(x) for x in old.get(t, [])}; new = [[[a, c] for a, c in p] for p in T.get(t, [])]; d = [x for x in rd(f) if json.dumps(x) not in was] + new
    if d: wr(f, d)
    elif os.path.exists(f): os.remove(f)
ov = [[[round(a, 3), round(c, 3)] for a, c in dp(p, 400)] for p in keep if ln(p) > 1500]; ov = [p for p in ov if len(p) > 1]
wr(os.path.join(NR, 'world.json'), ov); wr(rt, {t: [[[a, c] for a, c in p] for p in v] for t, v in T.items()})
print(len(T), 'tiles', round(sum(os.path.getsize(os.path.join(NR, t + '.json')) for t in T)/1e6, 1), 'MB; overview', round(os.path.getsize(os.path.join(NR, 'world.json'))/1e6, 2), 'MB', round(time.time()-t0), 's')
