# Northern Ireland Railways: its timetable (Translink's TransXChange file, OpenDataNI, Open Government Licence; the shared
# timetable has the Enterprise alone) on OpenStreetMap's tracks -> cities/ni.json: lines, stations, sched.
#   python cities/ni_rail.py      (downloads to .build/nir)
# A timetable past its end date keeps its ordinary week: for each weekday, the day most often run in the file's weeks.
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, io, json, math, heapq, zipfile, datetime, collections, urllib.request
import xml.etree.ElementTree as ET
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'nir'); os.makedirs(B, exist_ok=True)
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'london-live-map/1.0'}), timeout=120).read()
PKG = 'https://admin.opendatani.gov.uk/api/3/action/package_show?id=nir20160126v2'
try:
    u = next(r['url'] for r in json.loads(get(PKG))['result']['resources'] if r['url'].endswith('.zip')); open(os.path.join(B, 'nir2.zip'), 'wb').write(get(u))
except Exception as e: print('kept the last download:', repr(e)[:120])
z = zipfile.ZipFile(os.path.join(B, 'nir2.zip')); R = ET.fromstring(z.read(next(n for n in z.namelist() if n.endswith('.xml')))); N = '{http://www.transxchange.org.uk/}'
tx = lambda e, p: (lambda x: x.text if x is not None else None)(e.find(p.replace('/', '/' + N).replace('.//' + N, './/' + N) if p.startswith('.') else N + p.replace('/', '/' + N)))
LINES = {'90-1-_': ('Bangor Line', '#F4C20D'), '90-2-_': ('Larne Line', '#E4002B'), '90-3-_': ('Derry~Londonderry Line', '#00A3DA'), '90-4-_': ('Portadown Line', '#3AAA35'), '90-1-Y': ('Portadown Line', '#3AAA35')} # (colours as in OpenStreetMap; the Enterprise is in the shared timetable)
nm = lambda s: re.sub(r' (Train|Rail) Station$| Station$', '', s)
# stops: one point a station
SP, at = {}, collections.defaultdict(list)
for s in R.iter(N + 'StopPoint'):
    n = nm(s.find('.//' + N + 'CommonName').text); SP[s.find(N + 'AtcoCode').text] = n; at[n].append((float(s.find('.//' + N + 'Latitude').text), float(s.find('.//' + N + 'Longitude').text)))
ST = {n: (sum(p[0] for p in v)/len(v), sum(p[1] for p in v)/len(v)) for n, v in at.items()}
# rails -> a graph; loose ends are joined to the track they stop short of
K = 111320; D = lambda p, q: math.hypot((p[0]-q[0])*K, (p[1]-q[1])*K*math.cos(math.radians(p[0])))
G = collections.defaultdict(dict); ends = []
def join(a, b, f=1): w = D(a, b)*f + 0.01; G[a][b] = G[b][a] = min(w, G[a].get(b, 9e9))
RT = os.path.join(B, 'rails.tsv') # the tracks of its route relations: Newry, Bangor, Larne, Derry, Portrush and the Enterprise
if not os.path.exists(RT):
    sys.path.insert(0, H); from qlever import q as ql
    r = ql('SELECT DISTINCT ?m ?w WHERE { VALUES ?r { ' + ' '.join('osmrel:' + x for x in ('275874', '275877', '275882', '281411', '547214', '16344723', '281417')) + ' } ?r osmrel:member ?b . ?b osmrel:member_id ?m . ?m osmkey:railway ?k . ?m geo:hasGeometry/geo:asWKT ?w . FILTER(?k = "rail") }')
    if not r or r.count('LINESTRING') < 50: raise SystemExit('no rails: ' + str(r)[:300])
    open(RT, 'w', encoding='utf-8').write(r)
for w in re.findall(r'LINESTRING\(([^)]+)\)', open(RT, encoding='utf-8').read()):
    l = [(round(float(y), 5), round(float(x), 5)) for x, y in (c.split() for c in w.split(','))]
    if l[0][0] < 54.0: continue # (south of the border: the Republic's own)
    ends += [l[0], l[-1]]
    for a, b in zip(l, l[1:]):
        if a != b: join(a, b)
print(len(G), 'points of track')
def foot(q, r): # the nearest point of any stretch within r metres: (distance, point, stretch)
    best = None; kx = math.cos(math.radians(q[0]))
    for a in list(G):
        if abs(a[0]-q[0]) > .06 or abs(a[1]-q[1]) > .1: continue
        for b in G[a]:
            dx, dy = (b[1]-a[1])*kx, b[0]-a[0]; L = dx*dx + dy*dy; t = max(0, min(1, ((q[1]-a[1])*kx*dx + (q[0]-a[0])*dy)/L)) if L else 0; p = (a[0] + dy*t, a[1] + (b[1]-a[1])*t); d = D(q, p)
            if d < r and (best is None or d < best[0]) and p != q: best = (d, p, a, b)
    return best
for e in set(ends):
    for a in [a for a in list(G) if a != e and abs(a[0]-e[0]) < .002 and abs(a[1]-e[1]) < .003 and D(a, e) < 90]: join(a, e, 3)
NODE = {}
for n, p in ST.items():
    f = foot(p, 400)
    if not f: continue
    d, q, a, b = f; q = (round(q[0], 5), round(q[1], 5)); join(a, q); join(q, b); NODE[n] = q
    if q not in (a, b): G[a].pop(b, 0); G[b].pop(a, 0) # (the way runs through the station's own point)
    if d > 80: print('  ', n, round(d), 'm from the track')
def way(a, b):
    S, T = NODE[a], NODE[b]; dist = {S: 0}; prev = {}; h = [(0, S)]
    while h:
        d, u = heapq.heappop(h)
        if u == T: break
        if d > dist[u]: continue
        for v, w in G[u].items():
            if d + w < dist.get(v, 9e9): dist[v] = d + w; prev[v] = u; heapq.heappush(h, (d + w, v))
    if T not in dist: return None
    p = [T]
    while p[-1] != S: p.append(prev[p[-1]])
    L = sum(D(x, y) for x, y in zip(p, p[1:])); s = D(S, T)
    if L > 1.8*s + 1500: print('  a long way round:', a, b, round(L), 'for', round(s))
    return p[::-1]
# patterns: stops with seconds from the start (arrival at each, waits counted)
dur = lambda t: (lambda m: int(m[1] or 0)*3600 + int(m[2] or 0)*60 + int(m[3] or 0))(re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$', t)) if t else 0
JPS = {}
for s in R.iter(N + 'JourneyPatternSection'):
    JPS[s.get('id')] = [(SP[l.find(N + 'From/' + N + 'StopPointRef').text], SP[l.find(N + 'To/' + N + 'StopPointRef').text], dur(l.findtext(N + 'RunTime')), dur(l.findtext(N + 'From/' + N + 'WaitTime')), dur(l.findtext(N + 'To/' + N + 'WaitTime')), l.findtext(N + 'To/' + N + 'Activity')) for l in s.iter(N + 'JourneyPatternTimingLink')]
JP, SV = {}, {}
for s in R.iter(N + 'Service'):
    c = s.findtext(N + 'ServiceCode'); op = s.find(N + 'OperatingPeriod'); SV[c] = (op.findtext(N + 'StartDate'), op.findtext(N + 'EndDate'))
    for j in s.iter(N + 'JourneyPattern'):
        L = [x for r in j.iter(N + 'JourneyPatternSectionRefs') for x in JPS[r.text]]; S, O, t = [L[0][0]], [0], 0
        for a, b, run, w0, w1, act in L: t += run + (w0 if t else 0); S.append(b); O.append(t); t += w1
        JP[j.get('id')] = (S, O)
WD = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']; day = datetime.date.fromisoformat
VJ = {v.findtext(N + 'VehicleJourneyCode'): v for v in R.iter(N + 'VehicleJourney')}; P, ix, W, use = [], {}, collections.defaultdict(list), collections.Counter()
def spans(v, tag): return [(day(r.findtext(N + 'StartDate')), day(r.findtext(N + 'EndDate'))) for d in v.iter(N + tag) for r in d.iter(N + 'DateRange')]
T = []
for c, v in VJ.items():
    k = next((x for x in LINES if v.findtext(N + 'LineRef').startswith(x)), None)
    if not k: continue
    jp = v.findtext(N + 'JourneyPatternRef') or VJ[v.findtext(N + 'VehicleJourneyRef')].findtext(N + 'JourneyPatternRef'); h, m, s = map(int, v.findtext(N + 'DepartureTime').split(':'))
    d = {x.tag.split('}')[1] for q in v.iter(N + 'DaysOfWeek') for x in q}; wk = set()
    for x in d: wk |= set(range(0, 5)) if x == 'MondayToFriday' else set(range(7)) if x == 'MondayToSunday' else {WD.index(x)} if x in WD else (print('  unknown day', x) or set())
    T.append((k, jp, h*3600 + m*60 + s, wk, spans(v, 'DaysOfNonOperation'), spans(v, 'DaysOfOperation'), SV[v.findtext(N + 'ServiceRef')]))
a0, b0 = min(day(t[6][0]) for t in T), max(day(t[6][1]) for t in T); byday = collections.defaultdict(list)
for i in range((b0 - a0).days + 1):
    dt = a0 + datetime.timedelta(days=i)
    byday[dt.weekday()].append(tuple(sorted(n for n, t in enumerate(T) if dt.weekday() in t[3] and not any(a <= dt <= b for a, b in t[4]) or any(a <= dt <= b for a, b in t[5]))))
week = {k: max(reversed(v), key=lambda s: (collections.Counter(v)[s], len(s))) for k, v in byday.items()}
print({WD[k]: (len(s), collections.Counter(byday[k])[s], 'of', len(byday[k])) for k, s in week.items()})
# a line's drawing: the rails under its trains, each stretch once
HOP, done, lines = {}, set(), []
for k in sorted(LINES, key=lambda k: k == '90-1-Y'):
    seqs = collections.Counter(tuple(JP[t[1]][0]) for s in week.values() for t in (T[n] for n in s) if t[0] == k)
    for s in sorted(seqs, key=lambda s: (-len(s), -seqs[s])):
        hp = [(a, b) for a, b in zip(s, s[1:])]; new = [h for h in hp if (LINES[k][0], frozenset(h)) not in done and not any(l['name'] == LINES[k][0] and NODE[h[0]] in l['_'] and NODE[h[1]] in l['_'] for l in lines)] # (a fast train's jump along a line drawn already)
        if not new: continue
        i0, i1 = hp.index(new[0]), hp.index(new[-1]); pts = []
        for a, b in hp[i0:i1+1]:
            w = HOP.get((a, b)) or way(a, b); HOP[a, b] = w
            if w: pts += w if not pts else w[1:]
            else: print('  no rails', a, b)
            done.add((LINES[k][0], frozenset((a, b))))
        lines.append({'name': LINES[k][0], 'kind': 'train', 'col': LINES[k][1], 'pts': [list(p) for p in pts], '_': set(pts)}); print('  ', LINES[k][0], s[i0], '-', s[i1+1], len(pts), 'points')
for l in lines: del l['_']
on = collections.defaultdict(dict)
for k, s in week.items():
    for n in s:
        c, jp, t0 = T[n][:3]; S, O = JP[jp]; L, col = LINES[c]; key = (L, tuple(S), tuple(O))
        if key not in ix: ix[key] = len(P); P.append({'line': L, 'col': col, 'kind': 'train', 'stops': [[round(x, 5) for x in NODE[a]] for a in S], 'off': O, 'dest': S[-1]})
        W[k].append([ix[key], t0])
        for a in S: on[a][L] = [L, col, 'train']
today = datetime.date.today(); days, lists, seen = {}, [], {}
for k in range(7): W[k].sort()
for i in range(28):
    dt = today + datetime.timedelta(days=i); v = [] if (dt.month, dt.day) == (12, 25) else W[dt.weekday()]; key = json.dumps(v)
    if key not in seen: seen[key] = len(lists); lists.append(v)
    days[dt.strftime('%Y%m%d')] = seen[key]
out = {'lines': lines, 'stations': [['nir:' + re.sub(r'\W+', '-', a.lower()), a, round(NODE[a][0], 5), round(NODE[a][1], 5), list(on[a].values())] for a in sorted(on)], 'op': 'NI Railways', 'sched': {'patterns': P, 'days': days, 'lists': lists, 'tz': 'Europe/London'}}
if b0 < today: out['sched']['note'] = 'timetable to ' + f'{b0.day} {b0:%b %Y}'
json.dump(out, open(os.path.join(H, 'ni.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(lines), 'lines', len(out['stations']), 'stations', len(P), 'patterns', [len(x) for x in lists], os.path.getsize(os.path.join(H, 'ni.json'))//1024, 'KB')
