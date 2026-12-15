# Every metro, tram, light rail, monorail, funicular and suburban railway line in the world that no city file draws yet,
# from OpenStreetMap's route relations (Overpass), one file a city: cities/xw-<city>.json, with its entry in fr-index.json.
#   python cities/osm_world_lines.py fetch    -> cities/.build/world/ql_*.tsv (members, geometry, names: QLever, ~2 min)
#   python -I cities/osm_world_lines.py build    -> cities/xw-*.json and fr-index.json
# Needs cities/.build/world/r_<route>.json, sub.json (the relations' tags and bounds) and places.json (place=city nodes).
# A line is named by its ref (as the timetables name it), in OSM's colour. Names not in Latin letters take OSM's English one.
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, json, math, time, glob, unicodedata, urllib.request, urllib.parse, collections
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(HERE, '.build', 'world')
load = lambda p: json.load(open(p, encoding='utf-8'))
KIND = {'tram': 'tram', 'light_rail': 'tram', 'subway': 'metro', 'monorail': 'metro', 'train': 'train', 'funicular': 'metro'}
DEF = {'metro': '#2F7EC2', 'tram': '#00985F', 'train': '#7B8794'}
IX = os.path.join(HERE, 'fr-index.json'); INDEX = [e for e in load(IX) if not e['id'].startswith('xw-')]
def gb(la, lo): return 49.8 < la < 61 and -8.6 < lo < 1.9 and not (la < 51.1 and lo > 1.4)
def europe(la, lo): return 36 < la < 71.5 and -11 < lo < 32
def japan(la, lo): return 30 < la < 46 and 129.5 < lo < 146
rels = {}
for r in ('subway', 'light_rail', 'monorail', 'funicular', 'tram', None):
    for x in load(os.path.join(B, f'r_{r}.json' if r else 'sub.json'))['elements']:
        t, b = x.get('tags', {}), x.get('bounds')
        if not b or t.get('state') in ('proposed', 'construction', 'disused', 'abandoned') or any(k.startswith(('proposed', 'construction', 'disused', 'abandoned', 'razed')) for k in t): continue
        if re.search(r'heritage|museum|tourist|historic', ' '.join([t.get('service', ''), t.get('passenger', ''), t.get('usage', '')]), re.I): continue
        la, lo = (b['minlat'] + b['maxlat'])/2, (b['minlon'] + b['maxlon'])/2
        if gb(la, lo) or r is None and (europe(la, lo) or japan(la, lo)): continue # (Britain has its own; Europe's and Japan's railways are drawn already)
        if r is None and max(b['maxlat'] - b['minlat'], (b['maxlon'] - b['minlon'])*math.cos(math.radians(la))) > 2.2: continue # (a long-distance train)
        rels[x['id']] = (t, la, lo)
print(len(rels), 'relations')
if sys.argv[1] == 'fetch':
    sys.path.insert(0, HERE); from qlever import q
    for r in ('monorail', 'funicular', 'subway', 'light_rail', 'tram', 'train'):
        ex = '' if r != 'train' else '{?r osmkey:service ?s . FILTER REGEX(?s,"commuter|suburban|urban|rapid")} UNION {?r osmkey:passenger ?s . FILTER REGEX(?s,"suburban|urban|commuter")}'
        W = f'?r osmkey:type "route" . ?r osmkey:route "{r}" . {ex} ?r osmrel:member ?m . ?m osmrel:member_id ?id .'
        for k, sel in {'mem': f'SELECT DISTINCT ?r ?id ?role ?pos WHERE {{ {W} ?m osmrel:member_pos ?pos . OPTIONAL {{ ?m osmrel:member_role ?role }} }}', 'geo': f'SELECT DISTINCT ?id ?w WHERE {{ {W} ?id geo:hasGeometry/geo:asWKT ?w }}',
                       'nam': f'SELECT DISTINCT ?id ?n ?e WHERE {{ {W} ?id a osm:node . ?id osmkey:name ?n . OPTIONAL {{ ?id <https://www.openstreetmap.org/wiki/Key:name:en> ?e }} }}'}.items():
            x = q(sel, 600); assert x and x.count('\n') > 5, (r, k); open(os.path.join(B, f'ql_{r}_{k}.tsv'), 'w', encoding='utf-8').write(x); print(r, k, x.count('\n'), flush=True); time.sleep(2)
    sys.exit()

# ---------- build ----------
M = 111320
def cells(p, q, size=40): # points along a piece, every `size` m
    n = max(1, int(math.hypot((q[0]-p[0])*M, (q[1]-p[1])*M*math.cos(math.radians(p[0])))/size))
    return [(p[0] + (q[0]-p[0])*i/n, p[1] + (q[1]-p[1])*i/n) for i in range(n + 1)]
cell = lambda la, lo: (int(la*1200 // 1), int(lo*1200*math.cos(math.radians(round(la))) // 1)) # ~90 m
have = set() # where a city file draws a rail line already
for f in glob.glob(os.path.join(HERE, '*.json')):
    b = os.path.basename(f)
    if b.startswith('xw-') or b in ('fr-index.json',) or os.path.getsize(f) < 60: continue
    try: L = load(f).get('lines', [])
    except Exception: continue
    for l in L:
        if not isinstance(l, dict) or l.get('kind') not in ('metro', 'tram', 'train', 'cable'): continue
        for p, q in zip(l['pts'], l['pts'][1:]):
            if isinstance(p[0], (int, float)) and abs(p[0]-q[0]) < 0.3: have.update(cell(*c) for c in cells(p, q, 60))
def drawn(pts): # share of a line already drawn
    k = n = 0
    for p, q in zip(pts, pts[1:]):
        for la, lo in cells(p, q, 120):
            i, j = cell(la, lo); n += 1; k += any((i + a, j + c) in have for a in (-1, 0, 1) for c in (-1, 0, 1))
    return k/max(n, 1)
def join(ws): # ways joined end to end where they meet; a gap starts a new piece
    out, pts = [], []
    for k, w in enumerate(ws):
        if len(w) < 2: continue
        w = list(map(tuple, w))
        if not pts: pts = w[:]; first = True; continue
        if w[0] == pts[-1]: pts += w[1:]
        elif w[-1] == pts[-1]: pts += w[::-1][1:]
        elif first and w[0] == pts[0]: pts = pts[::-1] + w[1:]
        elif first and w[-1] == pts[0]: pts = pts[::-1] + w[::-1][1:]
        else: out.append(pts); pts = w[:]; first = True; continue
        first = False
    if pts: out.append(pts)
    return out
def rdp(P, eps=2.5):
    if len(P) < 3: return P
    keep = {0, len(P)-1}; st = [(0, len(P)-1)]; k = math.cos(math.radians(P[0][0]))
    while st:
        a, b = st.pop(); ax, ay = P[a][1]*k, P[a][0]; dx, dy = P[b][1]*k - ax, P[b][0] - ay; L = math.hypot(dx, dy); m, dm = 0, 0
        for j in range(a+1, b):
            x, y = P[j][1]*k - ax, P[j][0] - ay; d = (abs(dy*x - dx*y)/L if L else math.hypot(x, y))*M
            if d > dm: m, dm = j, d
        if dm > eps: keep.add(m); st += [(a, m), (m, b)]
    return [P[i] for i in sorted(keep)]
def hexcol(c):
    c = (c or '').strip()
    if re.fullmatch(r'#?[0-9a-fA-F]{6}', c): return '#' + c.lstrip('#').upper()
    if re.fullmatch(r'#?[0-9a-fA-F]{3}', c): return '#' + ''.join(ch*2 for ch in c.lstrip('#')).upper()
    return {'red': '#E2231A', 'blue': '#0072BC', 'green': '#00985F', 'yellow': '#FFCC00', 'orange': '#F7941D', 'purple': '#8E3A96', 'violet': '#8E3A96', 'brown': '#8B5A2B', 'grey': '#8A8A8A', 'gray': '#8A8A8A', 'pink': '#EC619F', 'black': '#333333', 'lightblue': '#6CB8E6', 'lightgreen': '#8CC63F', 'darkblue': '#003F87', 'darkgreen': '#00573F', 'turquoise': '#30B7BC', 'cyan': '#00AEEF', 'magenta': '#D6006E', 'teal': '#008080', 'gold': '#D4A017', 'silver': '#A7A9AC', 'white': '#CFD4D9'}.get(c.lower().replace(' ', '').replace('_', ''))
latin = lambda s: not re.search(r'[^\u0000-ɏḀ-ỿ -⁯]', s or '')
def name_of(t):
    n = t.get('name', ''); return n if latin(n) and n else t.get('name:en') or t.get('int_name') or n
def ref_of(t):
    r = (t.get('ref') or '').strip()
    if r and latin(r): return r
    n = name_of(t) or r; n = re.split(r'\s*(?:[(（:：]|=>|→|–>|->| - | – )', n)[0].strip()
    n = t.get('ref:en') or n or r; return n if len(n) <= 60 else n[:60].rsplit(' ', 1)[0]
P = []
for x in load(os.path.join(B, 'places.json'))['elements']:
    t = x['tags']; pop = re.sub(r'\D', '', t.get('population', '') or '')[:9]; en = t.get('name:en', '').split(';')[0]
    if en not in ('New Taipei', 'New Delhi'): P.append((x['lat'], x['lon'], int(pop or 0)*(4 if t.get('capital') in ('yes', '2') else 1), en or name_of(t)))
def km(a, b, c, d): return math.hypot((a-c)*111.3, (b-d)*111.3*math.cos(math.radians(a)))
def city(la, lo):
    n = [(p, km(la, lo, p[0], p[1])) for p in P if abs(p[0]-la) < 1 and abs(p[1]-lo) < 1.6]
    for r in (18, 40, 75):
        c = [p for p, d in n if d < r]
        if c: return max(c, key=lambda p: p[2])
    return None
WAY, NODE, NAME, MEM = {}, {}, {}, collections.defaultdict(list)
idof = lambda u: (u.rsplit('/', 2)[1][0], int(u.rstrip('>').rsplit('/', 1)[1])) # n / w / r, number
for r in ('monorail', 'funicular', 'subway', 'light_rail', 'tram', 'train'):
    rd = lambda k: (l.rstrip('\n').split('\t') for l in list(open(os.path.join(B, f'ql_{r}_{k}.tsv'), encoding='utf-8'))[1:])
    for u, w in rd('geo'):
        w = w.lstrip('"')
        k, i = idof(u); pts = [[round(float(y), 6), round(float(x), 6)] for x, y in (p.split()[:2] for p in re.findall(r'-?[\d.]+ -?[\d.]+', w))]
        if k == 'n' and pts: NODE[i] = pts[0]
        elif k == 'w' and w.startswith('LINESTRING'): WAY[i] = pts
        elif k == 'w' and w.startswith('POLYGON'): WAY[i] = pts
    for u, n, e in rd('nam'): NAME[idof(u)[1]] = {'name': n.strip('"'), 'name:en': e.strip('"')}
    for u, m, role, pos in rd('mem'): MEM[idof(u)[1]].append((int(pos), *idof(m), role.strip('"')))
def geom(i):
    L = sorted(set(MEM.get(i, ()))); return {'w': [[r, WAY[m]] for _, k, m, r in L if k == 'w' and m in WAY], 's': [[m, r, *NODE[m], NAME.get(m, {})] for _, k, m, r in L if k == 'n' and m in NODE]}
C = collections.defaultdict(list); skip = 0
for i, (t, la, lo) in rels.items():
    g = geom(i); ws = [w for r, w in g['w'] if r in ('', 'member', 'forward', 'backward', 'main', 'route', 'outbound', 'inbound', 'track')]; ps = [p for p in join(ws) if len(p) > 1]
    if not ps: continue
    tot = sum(len(p) for p in ps)
    if sum(drawn(p)*len(p) for p in ps)/tot > 0.6: skip += 1; continue
    c = city(la, lo); name = c[3] if c else (name_of({'name': t.get('network', '')}) or ref_of(t)); C[(round(c[0], 3), round(c[1], 3), name) if c else (round(la), round(lo), name)].append((t, ps, g['s']))
print(skip, 'already drawn;', len(C), 'cities')
for f in glob.glob(os.path.join(HERE, 'xw-*.json')): os.remove(f)
used, ENT, nl = set(), [], 0
for (cla, clo, name), L in sorted(C.items(), key=lambda a: str(a[0])):
    lines, stations, n_by, cov = [], [], {}, {}; grid = {}
    L.sort(key=lambda x: -sum(len(p) for p in x[1]))
    for t, ps, ss in L:
        ref, kind = ref_of(t), KIND[t['route']]
        if not ref: continue
        k = (ref, kind); n_by[k] = n_by.get(k, 0) + 1; c = hexcol(t.get('colour') or t.get('color'))
        sm = lambda P: [q for u, v in zip(P, P[1:]) for q in cells(u, v, 40)]; cg = lambda q: (round(q[0]*1500), round(q[1]*1500*math.cos(math.radians(q[0])))) # ~75 m
        if n_by[k] > 2: # a third variant or more (a branch, a short working, a loop's other half): only the stretches not drawn yet
            g = cov[k]; new = []
            for p in ps:
                p = [q for u, v in zip(p, p[1:]) for q in cells(u, v, 40)[:-1]] + [tuple(p[-1])]; F = [not any((i + a, j + c) in g for a in (-1, 0, 1) for c in (-1, 0, 1)) for i, j in map(cg, p)]; i = 0
                while i < len(p):
                    if not F[i]: i += 1; continue
                    j = i
                    while j + 1 < len(p) and (F[j + 1] or any(F[j + 1:j + 5])): j += 1
                    if j - i >= 6: new.append(p[max(0, i - 6):j + 7]) # (with the ~240 m each side that bring it to the line drawn)
                    i = j + 1
            ps = [x for x in new if len(x) > 1 and sum(km(*u, *v) for u, v in zip(x, x[1:])) > 0.3]
        for p in ps: cov.setdefault(k, set()).update(cg(q) for q in sm(p))
        for p in ps: lines.append({'name': ref, 'kind': kind, 'col': c, 'pts': [list(q) for q in rdp(p)]})
        st = [s for s in ss if s[1].startswith('stop')] or [s for s in ss if s[1].startswith('platform') or s[1] == 'station'] or [s for s in ss if s[1] in ('', 'member')]
        for i, _, la, lo, tg in st:
            n = name_of(tg)
            if not n: continue
            key = n.lower(); hit = next((s for s in grid.get(key, []) if km(la, lo, s[2], s[3]) < 0.4), None)
            if not hit: hit = [f'osm{i}', n, la, lo, []]; stations.append(hit); grid.setdefault(key, []).append(hit)
            if not any(x[0] == ref and x[2] == kind for x in hit[4]): hit[4].append([ref, c, kind])
    if not lines: continue
    cols = {}
    for l in lines: cols[(l['name'], l['kind'])] = cols.get((l['name'], l['kind'])) or l['col']
    for l in lines: l['col'] = cols[(l['name'], l['kind'])] or DEF[l['kind']]
    for s in stations:
        for x in s[4]: x[1] = cols.get((x[0], x[2])) or DEF[x[2]]
    slug = re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower()).strip('-') or f'p{int(cla*10)}-{int(clo*10)}'
    base = slug; k = 2
    while slug in used: slug = f'{base}-{k}'; k += 1
    used.add(slug); Q = [q for l in lines for q in l['pts']]; f = f'xw-{slug}.json'; nl += len(cols)
    sc = os.path.join(B, 'sched', f); extra = {'sched': load(sc)} if os.path.exists(sc) else {} # (its baked timetable: world_sched.py)
    json.dump({'lines': lines, 'stations': stations, 'op': name, **extra}, open(os.path.join(HERE, f), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    ENT.append({'id': 'xw-' + slug, 'name': name, 'box': [round(min(q[0] for q in Q) - 0.04, 3), round(min(q[1] for q in Q) - 0.05, 3), round(max(q[0] for q in Q) + 0.04, 3), round(max(q[1] for q in Q) + 0.05, 3)], 'url': 'cities/' + f, 'ctr': [cla, clo]})
    print(name, f, {k: sum(1 for x in cols if x[1] == k) for k in ('metro', 'tram', 'train')}, len(stations), 'stations', os.path.getsize(os.path.join(HERE, f))//1024, 'KB')
json.dump(INDEX + ENT, open(IX, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(ENT), 'cities,', nl, 'lines')
