# City buses whose timetable gives their stops and times but no road shapes, or the wrong ones: the streets between the stops, from FOSSGIS's OSRM
# (one question a second, answers kept in .build/buses/<city>-roads.json). Rewrites .build/buses/<city>.zip, which bus_cities.py
# reads next; trips whose own shape fits keep it. Goa (KTCL, mdb-3630, CC BY 4.0) also gets its signs and its slips put right.
#   python cities/stop_roads.py goa|hubli|san-jose-cr|casablanca      (the feed as published in .build/buses/<city>.src.zip)
import sys; sys.stdout.reconfigure(encoding='utf-8')
import os, io, re, csv, json, math, time, zipfile, urllib.request, urllib.error, collections
H = os.path.dirname(os.path.abspath(__file__)); Z = os.path.join(H, '.build', 'buses'); KEY = sys.argv[1]; OUT = os.path.join(Z, KEY + '.zip'); CF = os.path.join(Z, KEY + '-roads.json')
C = json.load(open(CF, encoding='utf-8')) if os.path.exists(CF) else {}
z = zipfile.ZipFile(os.path.join(Z, KEY + '.src.zip')); names = [n for n in z.namelist() if n.endswith('.txt') and not re.match('fare|timetable|transfer|translation', os.path.basename(n))]
T = {os.path.basename(n)[:-4]: [{(k or '').strip(): (v or '').strip() if not isinstance(v, list) else '' for k, v in r.items()} for r in csv.DictReader(io.TextIOWrapper(z.open(n), 'utf-8-sig'))] for n in names}
pos = {}
for s in T['stops']:
    try: pos[s['stop_id']] = (float(s['stop_lat']), float(s['stop_lon']))
    except ValueError: pass
K = 111320; D = lambda p, q: math.hypot((p[0]-q[0])*K, (p[1]-q[1])*K*math.cos(math.radians(p[0])))
by = collections.defaultdict(list)
for x in T['stop_times']: by[x['trip_id']].append((int(x['stop_sequence']), x['stop_id']))
def ask(P): # the way through these points, by road
    k = ';'.join(f'{b:.5f},{a:.5f}' for a, b in P)
    if k in C: return C[k]
    for n in range(4):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(f'https://routing.openstreetmap.de/routed-car/route/v1/driving/{k}?overview=full&geometries=geojson&continue_straight=true', headers={'User-Agent': 'london-live-map/1.0'}), timeout=60))
            C[k] = [[round(b, 5), round(a, 5)] for a, b in r['routes'][0]['geometry']['coordinates']]; break
        except urllib.error.HTTPError as e:
            if e.code == 400: C[k] = []; break
            time.sleep(15*(n + 1))
        except Exception: time.sleep(10*(n + 1))
    time.sleep(1.1); return C.get(k) or []
long_ = lambda w: sum(D(a, b) for a, b in zip(w, w[1:]))
sys.path.insert(0, H); from bus_bake import along
SH = collections.defaultdict(list); kx = K*math.cos(math.radians(sorted(p[0] for p in pos.values())[len(pos)//2])); FIT = {}
for s in T.get('shapes', []): SH[s['shape_id']].append((int(float(s['shape_pt_sequence'])), float(s['shape_pt_lat'])*K, float(s['shape_pt_lon'])*kx))
def fits(t): # its own drawn way passes its stops in their order, from either end (Hubli's are other routes' ways, San José's often older ones)
    s = t.get('shape_id') or ''; p = tuple(i for _, i in sorted(by[t['trip_id']])); k = (s, p)
    if k not in FIT: S = [x[1:] for x in sorted(SH.get(s, []))]; Q = [(pos[i][0]*K, pos[i][1]*kx) for i in p if i in pos]; FIT[k] = len(S) > 1 and len(Q) > 1 and bool(along(S, Q) or along(S[::-1], Q))
    return FIT[k]
bare = [t for t in T['trips'] if not fits(t)]; shapes, sid, bad = [], {}, 0
pats = collections.Counter(tuple(s for _, s in sorted(by[t['trip_id']])) for t in bare); print(KEY, len(bare), 'of', len(T['trips']), 'trips without roads,', len(pats), 'patterns', flush=True)
for n, p in enumerate(pats):
    P = [pos[s] for s in p if s in pos]; P = [q for i, q in enumerate(P) if not i or D(q, P[i-1]) > 30]
    if len(P) < 2: continue
    way = []
    for i in range(0, len(P) - 1, 24): # (25 points a question)
        seg = P[i:i+25]; w = ask(seg)
        if not w or long_(w) > long_(seg)*2.2 + 2000: # (one stop in the wrong place sends the whole piece round the houses: hop by hop, and straight only where no road makes sense)
            w = []
            for q, r in zip(seg, seg[1:]):
                h = ask([q, r])
                if not h or long_(h) > D(q, r)*4 + 1500: h = [list(q), list(r)]; bad += 1
                w += h if not w else h[1:]
        way += w if not way else w[1:]
    sid[p] = f'osrm{n}'; shapes += [{'shape_id': f'osrm{n}', 'shape_pt_lat': a, 'shape_pt_lon': b, 'shape_pt_sequence': i + 1} for i, (a, b) in enumerate(way)]
    if n % 25 == 0: json.dump(C, open(CF, 'w', encoding='utf-8')); print(n, 'of', len(pats), 'straight hops', bad, flush=True)
json.dump(C, open(CF, 'w', encoding='utf-8'))
for t in bare: t['shape_id'] = sid.get(tuple(s for _, s in sorted(by[t['trip_id']])), '')
if KEY == 'goa':
    nice = lambda s: re.sub(r"[A-Za-z][A-Za-z']*", lambda m: m[0] if m[0] in ('KTC', 'IIT', 'BMB', 'FMD', 'ENG') else m[0][0].upper() + m[0][1:].lower(), s.strip())
    for t in T['trips']: # 'PANAJI-MARCEL-SANKHALI' -> 'Sankhali', a town circular by its middle
        e = [x for x in re.split(r'\s*-\s*', t['trip_headsign']) if x]
        if e: t['trip_headsign'] = nice(e[-1]) if len(e) < 2 or e[0].lower() != e[-1].lower() else 'via ' + nice(e[len(e)//2])
    # a run that 'leaves' at midnight and gets there at 20:30 is the frequency table's, or a slip: left out, or its time by its road at 28 km/h
    tos = lambda x: sum(int(a)*m for a, m in zip(x.split(':'), (3600, 60, 1))); hms = lambda s: f'{s//3600:02d}:{s//60%60:02d}:{s%60:02d}'
    rows = collections.defaultdict(list); F = {f['trip_id'] for f in T['frequencies']}; LEN = collections.defaultdict(float); drop = set(); fixed = 0
    for a, b in zip(shapes, shapes[1:]):
        if a['shape_id'] == b['shape_id']: LEN[a['shape_id']] += D((a['shape_pt_lat'], a['shape_pt_lon']), (b['shape_pt_lat'], b['shape_pt_lon']))
    for x in T['stop_times']: rows[x['trip_id']].append(x)
    for t in T['trips']:
        v = sorted(rows[t['trip_id']], key=lambda x: int(x['stop_sequence'])); w = [x for x in v if x['arrival_time']]; L = LEN[t['shape_id']]
        if len(w) < 2 or not L: continue
        a, b = tos(w[0]['arrival_time']), tos(w[-1]['arrival_time']); kmh = L/max(b - a, 1)*3.6
        if a == 0 and t['trip_id'] not in F: drop.add(t['trip_id']); continue
        if not 8 < kmh < 65:
            fixed += 1; b = a + round(L/28*3.6/60)*60
            for x in v: x['arrival_time'] = x['departure_time'] = ''
            for x, s in ((v[0], a), (v[-1], b)): x['arrival_time'] = x['departure_time'] = hms(s)
    T['trips'] = [t for t in T['trips'] if t['trip_id'] not in drop]; print(len(drop), 'placeholders left out,', fixed, 'running times by the road')
T['shapes'] = T.get('shapes', []) + shapes
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as a:
    for k, v in T.items():
        if not v: continue
        F = [f for f in dict.fromkeys(f for r in (v[0], v[-1]) for f in r) if f]; s = io.StringIO(); w = csv.DictWriter(s, F, extrasaction='ignore', restval=''); w.writeheader(); w.writerows(v); a.writestr(k + '.txt', s.getvalue())
print('done', KEY, len(sid), 'ways,', bad, 'hops straight')
