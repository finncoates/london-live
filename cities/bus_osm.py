# The bus map, and the streets buses are put on, for a city whose shared timetable gives no road shapes and whose own file can't be copied
# (Singapore, Korea): both from OpenStreetMap's bus routes and roads.
#   python cities/bus_osm.py <region.osm.pbf> "south,west,north,east" [--nomap]      then pack.py
#   python cities/bus_osm.py osm "south,west,north,east" --nomap      one city's roads only, from Overpass: no region's file needed (Olomouc)
# cities/roads/<tile>.json: every road a bus may use there, cut at its junctions, so that they join up ([] first: 'all of them are here', and the
# page looks no further); cities/busnet/<tile>.json: the streets of the bus routes, drawn (by bs_net.py, as the other cities' are)
import sys, os, json, math, collections, subprocess; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.stdout.reconfigure(encoding='utf-8')
import time
from bus_bake import enc, rdp; from osm_buses import chain
pbf, (S, W, N, E) = sys.argv[1], [float(x) for x in sys.argv[2].split(',')]; (S, W), (N, E) = [math.floor(x*10 + 1e-6)/10 for x in (S, W)], [math.ceil(x*10 - 1e-6)/10 for x in (N, E)] # (whole squares only: one half read said 'all of them are here', and buses at the edge found no street)
K = 111320; inb = lambda p: S <= p[0] <= N and W <= p[1] <= E
BIG = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'busway', 'bus_guideway'}; BIG |= {x + '_link' for x in list(BIG)[:8]}; REL = []; use = set()
if pbf == 'osm':
    import urllib.request, urllib.parse
    def ask(q):
        for n in range(8):
            try:
                with urllib.request.urlopen(urllib.request.Request('https://overpass.private.coffee/api/interpreter', urllib.parse.urlencode({'data': q}).encode(), {'User-Agent': 'london-live-map/1.0'}), timeout=200) as f: j = json.load(f)
                if j.get('remark'): raise ValueError(j['remark'][:80])
                time.sleep(5); return j['elements']
            except Exception as e: print('  again:', e, flush=True); time.sleep(30*(n + 1))
        raise SystemExit('Overpass does not answer')
    bb = f'({S},{W},{N},{E})'
    for x in ask(f'[out:json][timeout:120];relation[type=route][route~"^(bus|trolleybus)$"]{bb};out body;'): m = [y['ref'] for y in x['members'] if y['type'] == 'way' and not (y.get('role') or '').startswith(('stop', 'platform'))]; REL.append(m); use.update(m)
    LIST = [(x['id'], x.get('tags') or {}, [(g['lat'], g['lon']) for g in x.get('geometry') or [] if g]) for y in range(round(S*10), round(N*10)) for x in ask(f'[out:json][timeout:150];way[highway]["highway"!~"^(footway|path|steps|cycleway|track|bridleway|corridor|proposed|construction)$"]({y/10},{W},{(y+1)/10},{E});out tags geom;')]
    LIST = list({x[0]: x for x in LIST}.values())
else:
    import osmium
    if os.path.exists(pbf + '.nodes'): os.remove(pbf + '.nodes') # (where each point is: beside the region's file, not in memory: a country's is 700 MB and the computer has 8 GB)
    LIST = ((w.id, w.tags, [(n.lat, n.lon) for n in w.nodes if n.location.valid()]) for w in osmium.FileProcessor(pbf).with_locations('sparse_file_array,' + pbf + '.nodes').with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)).with_filter(osmium.filter.KeyFilter('highway')))
if pbf != 'osm':
  for r in osmium.FileProcessor(pbf, osmium.osm.RELATION).with_filter(osmium.filter.KeyFilter('route')):
      if r.tags.get('route') in ('bus', 'trolleybus') and r.tags.get('type') == 'route': m = [x.ref for x in r.members if x.type == 'w' and not (x.role or '').startswith(('stop', 'platform'))]; REL.append(m); use.update(m)
ways, geo = [], {}
for wid, tags, pts in LIST:
    h = tags.get('highway'); mine = wid in use
    if not mine and h not in BIG and not (h == 'residential' and '--lanes' in sys.argv): continue
    if not mine and tags.get('access') in ('no', 'private') and tags.get('bus') not in ('yes', 'designated'): continue
    P = [(round(a, 5), round(b, 5)) for a, b in pts]
    if len(P) < 2 or not any(map(inb, P)): continue
    ways.append(P)
    if mine: geo[wid] = P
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
    if not (S*10 - .01 < t[0] < N*10 - .01 and W*10 - .01 < t[1] < E*10 - .01): continue # (the far end of a long road)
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
