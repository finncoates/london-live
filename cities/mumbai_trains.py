# Mumbai's suburban trains (the "locals") by their real timetable: every train of the Western, Central, Harbour, Trans-Harbour and Uran lines, in place of estimates.
#   python cities/mumbai_trains.py DIR     DIR: trains.db (github.com/SphericalKat/rush-hour backend/mumbai_trains.db, MIT, (c) 2026 Amogh Lele: read from Western and
#   Central Railway's published timetables) and rail.tsv (OpenStreetMap's tracks around Mumbai, by QLever: way, geometry, service, usage; --fetch asks for both)
# Writes cities/xw-mumbai.json: the lines out to Dahanu Road, Kasara, Khopoli and Panvel (some were in Navi Mumbai's and Thane's files: taken out there), their stations, the
# timetable. Run after world_estimate.py and operators.py (its metros' estimates stay).
import sys, os, re, json, sqlite3, math, heapq, collections, datetime, urllib.request, urllib.parse
H = os.path.dirname(os.path.abspath(__file__)); D = sys.argv[1]; OP = 'Mumbai Suburban Railway'
if '--fetch' in sys.argv:
    get = lambda u, a='*/*': urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'london-live-map/1.0', 'Accept': a}), timeout=300).read()
    open(D + '/trains.db', 'wb').write(get('https://raw.githubusercontent.com/SphericalKat/rush-hour/HEAD/backend/mumbai_trains.db'))
    open(D + '/rail.tsv', 'wb').write(get('https://qlever.dev/api/osm-planet?' + urllib.parse.urlencode({'query': '''PREFIX k: <https://www.openstreetmap.org/wiki/Key:>
PREFIX geo: <http://www.opengis.net/ont/geosparql#>
PREFIX geof: <http://www.opengis.net/def/function/geosparql/>
SELECT ?s ?w ?sv ?u WHERE { ?s k:railway "rail" . ?s geo:hasGeometry/geo:asWKT ?w . OPTIONAL { ?s k:service ?sv } OPTIONAL { ?s k:usage ?u } BIND(geof:centroid(?w) AS ?c) FILTER(geof:latitude(?c) > 18.7 && geof:latitude(?c) < 20.05 && geof:longitude(?c) > 72.65 && geof:longitude(?c) < 73.65) }'''}), 'text/tab-separated-values'))
def km(a, b): return math.hypot((a[0] - b[0])*111.2, (a[1] - b[1])*111.2*math.cos(math.radians(a[0])))
def rdp(P, e=2.5e-5):
    keep = {0, len(P) - 1}; st = [(0, len(P) - 1)]
    while st:
        a, b = st.pop(); A, B = P[a], P[b]; k = math.cos(math.radians(A[0])); dx, dy = (B[1] - A[1])*k, B[0] - A[0]; L = math.hypot(dx, dy) or 1e-12; m, j = 0, None
        for i in range(a + 1, b):
            d = abs((P[i][1] - A[1])*k*dy - (P[i][0] - A[0])*dx)/L if L > 1e-9 else math.hypot(P[i][0] - A[0], P[i][1] - A[1])
            if d > m: m, j = d, i
        if m > e: keep.add(j); st += [(a, j), (j, b)]
    return [P[i] for i in sorted(keep)]
db = sqlite3.connect(D + '/trains.db'); ST = {i: (n, k, la, lo) for i, n, k, la, lo in db.execute('select * from stations')}; CODE = {v[1]: k for k, v in ST.items()}; LN = {1: 'W', 2: 'C', 3: 'H', 4: 'T', 5: 'U'}
F = lambda n: os.path.join(H, f'xw-{n}.json'); d = json.load(open(F('mumbai'), encoding='utf-8')); nv = json.load(open(F('navi-mumbai'), encoding='utf-8')); th = json.load(open(F('thane'), encoding='utf-8'))
COL = {l['name']: l['col'] for l in d['lines'] if l['kind'] == 'train'}
# ---- the tracks: what the map lacks, found along OpenStreetMap's rails, each way on a track of its own where there are two
G = collections.defaultdict(dict)
for l in open(D + '/rail.tsv', encoding='utf-8').read().split('\n')[1:]:
    c = l.split('\t')
    if len(c) < 4 or 'LINESTRING' not in c[1]: continue
    P = [(float(b), float(a)) for a, b in re.findall(r'(-?[\d.]+) (-?[\d.]+)', c[1])]; w = 3 if c[2].strip('"') else 1
    for a, b in zip(P, P[1:]): G[a][b] = G[b][a] = min(G[a].get(b, 9e9), km(a, b)*w + 1e-9)
cell = collections.defaultdict(list)
for n in G: cell[int(n[0]*200), int(n[1]*200)].append(n)
def near(p, r=0.25): return [(km(p, n), n) for i in (-1, 0, 1) for j in (-1, 0, 1) for n in cell[int(p[0]*200) + i, int(p[1]*200) + j] if km(p, n) < r]
def route(codes, used=()):
    start = None; out = []
    for k, c in enumerate(codes):
        N = near(ST[CODE[c]][2:]); assert N, ('no track at', c)
        if k == 0: cost = {n: e*2 for e, n in N}; back = [{}]; continue
        dist = dict(cost); prev = {}; Q = [(v, n) for n, v in dist.items()]; heapq.heapify(Q); goal = {n: e*2 for e, n in N}; left = set(goal); cap = None
        while Q and left:
            v, n = heapq.heappop(Q)
            if v > dist.get(n, 9e9): continue
            left.discard(n)
            if cap is None and n in goal: cap = v + 1.5
            if cap and v > cap: break
            for m, w in G[n].items():
                x = v + w*(1.5 if (n, m) in used or (m, n) in used else 1)
                if x < dist.get(m, 9e9): dist[m] = x; prev[m] = n; heapq.heappush(Q, (x, m))
        cost = {n: dist[n] + e for n, e in goal.items() if n in dist}; assert cost, ('no way to', c); back.append((prev, set()))
        back[-1] = prev; starts = None
    n = min(cost, key=cost.get); path = [n]
    for prev in back[:0:-1]:
        while n in prev: n = prev[n]; path.append(n)
    return path[::-1]
def both(codes): # (out, and back on the other track)
    a = route(codes); used = set(zip(a, a[1:])); b = route(codes[::-1], used); return [rdp(a), rdp(b)]
NEW = {'W': ['VR VTN SAH KLV PLG UOI BOR VGN DRD'], 'C': ['KYN SHAD ABY TLA KDV VSD ASO ATG THST KE UMBL KSRA'], 'H': ['VDLR KCE MM BA KHAR STC VLP ADH JOS RMMD GMN']}
if not d.get('locals'):
    add = []
    for ln, L in NEW.items():
        for codes in L:
            for P in both(codes.split()): add.append({'name': ln, 'kind': 'train', 'col': COL[ln], 'pts': [[round(a, 6), round(b, 6)] for a, b in P]}); print(ln, codes.split()[0], codes.split()[-1], len(P), 'points', round(sum(km(a, b) for a, b in zip(P, P[1:])), 1), 'km')
    keep = [l for l in d['lines'] if not (l['kind'] == 'train' and (l['name'] == 'C' or l['name'] == 'T' or l['name'] == 'H' and len(l['pts']) < 100))]
    old = [l for l in d['lines'] if l['kind'] == 'train' and l['name'] == 'T']
    d['lines'] = keep + [l for l in nv['lines'] if l['name'] == 'C'] + old + [l for l in th['lines'] if l['name'] == 'T'] + add
    for o, ln in ((nv, 'C'), (th, 'T')): # (the same lines in the neighbours' files: now here, whole)
        o['lines'] = [l for l in o['lines'] if l['name'] != ln]
        for s in o['stations']: s[4] = [x for x in s[4] if x[0] != ln]
        o['stations'] = [s for s in o['stations'] if s[4]]
    json.dump(nv, open(F('navi-mumbai'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); json.dump(th, open(F('thane'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); d['locals'] = 1
# ---- the stations: the map's own where there is one of that name's line close by, else a new one
NAME = {'CSMT': 'Mumbai CSMT', 'MAHIM JN': 'Mahim Junction', 'DIVA JN': 'Diva Junction', 'GTB NAGAR': 'GTB Nagar', 'BELAPUR CBD': 'CBD Belapur', 'KINGS CIRCLE': "King's Circle", 'SEAWOOD DARAVE KARAVE': 'Seawoods', 'SANTA CRUZ': 'Santacruz', 'TILAKNAGAR': 'Tilak Nagar', 'MANASAROVAR': 'Mansarovar'}
title = lambda n: NAME.get(n) or ' '.join(w.capitalize() for w in n.split())
on = collections.defaultdict(set)
for s, l in db.execute('select distinct s.station_id, t.line_id from stops s join trains t on t.id = s.train_id'): on[s].add(LN[l])
for s in d['stations']: s[4] = [x for x in s[4] if x[2] != 'train']
for i, lines in on.items():
    n, code, la, lo = ST[i]; C = sorted((km((la, lo), (s[2], s[3])), k) for k, s in enumerate(d['stations']) if not any(x[2] == 'metro' for x in s[4]) and s[0] not in {'ml' + c for c in CODE}); w = title(n).lower()[:5]
    hit = next((d['stations'][k] for e, k in C if e < 0.5 and (d['stations'][k][1].lower().startswith(w) or e < 0.12)), None)
    if hit: hit[0] = 'ml' + code; hit[1] = title(n)
    else: hit = next((s for s in d['stations'] if s[0] == 'ml' + code), None)
    if not hit: hit = ['ml' + code, title(n), round(la, 6), round(lo, 6), []]; d['stations'].append(hit)
    for l in sorted(lines): hit[4].append([l, COL[l], 'train'])
gone = [s[1] for s in d['stations'] if not s[4]]; d['stations'] = [s for s in d['stations'] if s[4]]; print('stations', len(on), 'others dropped:', gone)
# ---- the trains
T = []
for t, l, o, de, ro, ac, fast, way in db.execute('select id, line_id, origin, destination, runs_on, is_ac, is_fast, direction from trains'):
    T.append({'l': l, 'o': o, 'de': de, 'ro': ro, 'ac': ac, 'fast': fast, 'way': way, 's': db.execute('select station_id, departure from stops where train_id = ? order by stop_sequence', (t,)).fetchall()})
cut = [t for t in T if ST[t['s'][0][0]][0] != t['o']]; whole = [t for t in T if ST[t['s'][0][0]][0] == t['o']]; mended = 0
for t in cut: # (a train on the way at midnight has lost its stops before it: they are those of the nearest whole train from the same station)
    a, m = t['s'][0]; C = [w for w in whole if w['l'] == t['l'] and w['o'] == t['o'] and any(x == a for x, _ in w['s'])]
    if not C: continue
    same = lambda w: ([x for x, _ in w['s']][[x for x, _ in w['s']].index(a):][:4] == [x for x, _ in t['s']][:4], w['fast'] == t['fast'], w['s'][0][1])
    w = max(C, key=same); j = [x for x, _ in w['s']].index(a); t['s'] = [(x, m - (w['s'][j][1] - y)) for x, y in w['s'][:j]] + t['s']; mended += 1
DAYS = {'daily': range(1, 8), 'not_sunday': range(1, 7), 'weekdays_only': range(1, 6), 'sunday_only': (7,), 'not_saturday': (1, 2, 3, 4, 5, 7), 'not_fri_sat': (1, 2, 3, 4, 7), 'not_thu_fri': (1, 2, 3, 6, 7)}
K = collections.defaultdict(list); n = 0
for t in T:
    s = t['s']
    if len(s) < 2: continue
    n += 1; t0 = s[0][1]; o = [m - t0 for _, m in s]; t0 %= 1440; k = (t['l'], tuple(x for x, _ in s), t['fast'], t['ac'])
    for c in K[k]:
        if max(abs(a - sum(b)/len(b)) for a, b in zip(o, c[0])) <= 1.5: break
    else: c = [[[] for _ in o], collections.defaultdict(list)]; K[k].append(c)
    for a, b in zip(o, c[0]): b.append(a)
    for w in DAYS[t['ro']]: c[1][w].append(t0*60)
P = []
for (l, st, fast, ac), V in K.items():
    flag = ', '.join(x for x, y in (('fast', fast), ('AC', ac)) if y)
    for offs, days in V:
        off = [round(60*sum(b)/len(b)) for b in offs]
        for i in range(1, len(off)): off[i] = max(off[i], off[i-1] + 20)
        P.append(({'line': LN[l], 'col': COL[LN[l]], 'kind': 'train', 'op': OP, 'stops': [[round(ST[x][2], 5), round(ST[x][3], 5)] for x in st], 'off': off, 'dest': title(ST[st[-1]][0]) + (f' ({flag})' if flag else '')}, days))
def b36(x): return '0' if x == 0 else (b36(x//36) if x >= 36 else '') + '0123456789abcdefghijklmnopqrstuvwxyz'[x % 36]
old = d['sched']
for i, p in enumerate(old['patterns']): # (the metros' estimates stay)
    if p['kind'] == 'train': continue
    day = {}
    for ymd, li in old['days'].items():
        t = 0; s = []
        for x in (old['listsD'][li].get(str(i)) or '').split(','):
            if x: t += int(x, 36); s.append(t)
        day[datetime.date(int(ymd[:4]), int(ymd[4:6]), int(ymd[6:])).isoweekday()] = s
    P.append((p, day))
lists = []; day = {}; t0 = datetime.date.today()
for k in range(7):
    x = t0 + datetime.timedelta(days=k); o = {}
    for i, (p, Dy) in enumerate(P):
        t = sorted(Dy.get(x.isoweekday(), []))
        if t: o[str(i)] = ','.join(b36(a - b) for a, b in zip(t, [0] + t))
    if o not in lists: lists.append(o)
    day[x.strftime('%Y%m%d')] = lists.index(o)
d['sched'] = {'patterns': [p for p, _ in P], 'days': day, 'listsD': lists, 'tz': 'Asia/Kolkata', 'twin': {'src': '_in-Indian-Railways_', 'nos': sorted({x for x, in db.execute('select number from trains')})}} # (twin: the numbers of its trains that the shared timetable of Indian Railways has too: not drawn twice)
json.dump(d, open(F('mumbai'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
Q = [q for l in d['lines'] for q in l['pts']]; box = [round(min(q[0] for q in Q) - 0.04, 3), round(min(q[1] for q in Q) - 0.05, 3), round(max(q[0] for q in Q) + 0.04, 3), round(max(q[1] for q in Q) + 0.05, 3)]
f = os.path.join(H, 'fr-index.json'); ix = json.load(open(f, encoding='utf-8'))
for e in ix:
    if e.get('id') == 'xw-mumbai': e['box'] = box
open(f, 'w', encoding='utf-8', newline='').write(json.dumps(ix, ensure_ascii=False, indent=0))
print(n, 'trains,', mended, 'of', len(cut), 'mended;', len(P), 'patterns,', len(lists), 'day types, box', box, os.path.getsize(F('mumbai'))//1024, 'KB')
