# The bus map, and the streets buses are put on, for a city whose shared timetable gives no road shapes and whose own file can't be copied
# (Singapore, Korea): both from OpenStreetMap's bus routes and roads.
#   python cities/bus_osm.py <region.osm.pbf> "south,west,north,east" [--nomap]      then pack.py
# cities/roads/<tile>.json: every road a bus may use there, cut at its junctions, so that they join up ([] first: 'all of them are here', and the
# page looks no further); cities/busnet/<tile>.json: the streets of the bus routes, drawn (by bs_net.py, as the other cities' are)
import sys, os, json, math, collections, subprocess; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.stdout.reconfigure(encoding='utf-8')
import osmium
from bus_bake import enc, rdp; from osm_buses import chain
pbf, (S, W, N, E) = sys.argv[1], [float(x) for x in sys.argv[2].split(',')]; K = 111320; inb = lambda p: S <= p[0] <= N and W <= p[1] <= E
BIG = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'busway', 'bus_guideway'}; BIG |= {x + '_link' for x in list(BIG)[:8]}; REL = []; use = set()
for r in osmium.FileProcessor(pbf, osmium.osm.RELATION).with_filter(osmium.filter.KeyFilter('route')):
    if r.tags.get('route') in ('bus', 'trolleybus') and r.tags.get('type') == 'route': m = [x.ref for x in r.members if x.type == 'w' and not (x.role or '').startswith(('stop', 'platform'))]; REL.append(m); use.update(m)
ways, geo = [], {}
for w in osmium.FileProcessor(pbf).with_locations().with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)).with_filter(osmium.filter.KeyFilter('highway')):
    h = w.tags.get('highway'); mine = w.id in use
    if not mine and h not in BIG and not (h == 'residential' and '--lanes' in sys.argv): continue
    if not mine and w.tags.get('access') in ('no', 'private') and w.tags.get('bus') not in ('yes', 'designated'): continue
    P = [(round(n.lat, 5), round(n.lon, 5)) for n in w.nodes if n.location.valid()]
    if len(P) < 2 or not any(map(inb, P)): continue
    ways.append(P)
    if mine: geo[w.id] = P
cnt = collections.Counter(p for P in ways for i, p in enumerate(P) for _ in range(2 if i in (0, len(P) - 1) else 1)); kx = math.cos(math.radians((S + N)/2))*K; tile = lambda p: (math.floor(p[0]*10), math.floor(p[1]*10)); T = collections.defaultdict(list)
def keep(run): # (a piece between two junctions, its bends kept)
    if len(run) > 1: q = rdp([(b*kx, a*K) for a, b in run], 3.0); T[tile(run[0])].append([[round(y/K, 5), round(x/kx, 5)] for x, y in q])
for P in ways:
    run = [P[0]]
    for p in P[1:]:
        run.append(p)
        if cnt[p] > 1 or tile(p) != tile(run[0]): keep(run); run = [p]
    keep(run)
def joined(L): # pieces that run on into one another, as one line (fewer, smaller)
    end = collections.defaultdict(list)
    for i, l in enumerate(L): end[tuple(l[0])].append(i); end[tuple(l[-1])].append(i)
    done, out = set(), []
    for i, l in enumerate(L):
        if i in done: continue
        done.add(i); cur = l[:]
        for _ in (0, 1):
            while True:
                e = tuple(cur[-1]); c = [j for j in end[e] if j not in done]
                if not c: break
                j = c[0]; done.add(j); m = L[j]; cur += m[1:] if tuple(m[0]) == e else m[::-1][1:]
            cur = cur[::-1]
        out.append(cur)
    return out
os.makedirs(os.path.join(H, 'roads'), exist_ok=True); size = 0
for t, L in T.items():
    if not (S - .1 <= t[0]/10 <= N and W - .1 <= t[1]/10 <= E): continue
    f = os.path.join(H, 'roads', f'{t[0]}_{t[1]}.json'); s = json.dumps([[]] + joined(L), separators=(',', ':')); open(f, 'w').write(s); size += len(s)
print(len(ways), 'roads in', len(T), 'tiles,', size//1024, 'KB;', len(REL), 'bus routes in the file')
if '--nomap' not in sys.argv:
    sh = []
    for m in REL:
        g = [geo[i] for i in m if i in geo]
        if not g: continue
        P, _ = chain(g); cur = [P[0]]
        for a, b in zip(P, P[1:]):
            if math.hypot((a[0]-b[0])*K, (a[1]-b[1])*kx) > 400: sh.append(cur); cur = []
            cur.append(b)
        sh.append(cur)
    sh = [enc(s) for s in sh if len(s) > 1]; f = os.path.join(H, 'bs-osmtmp.json'); mid = [(S + N)/2, (W + E)/2]
    json.dump({'stations': [['1', '', *mid, []]], 'sched': {'patterns': [{'kind': 'bus', 'sh': i, 's': [0]} for i in range(len(sh))], 'shapes': sh}}, open(f, 'w'))
    subprocess.run([sys.executable, os.path.join(H, 'bs_net.py'), 'osmtmp']); os.remove(f)
