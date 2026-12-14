# Timetables for rail lines that the world's shared one (Transitous) lacks, baked into the city files that draw them
#   python cities/world_sched.py [city …]  -> .build/world/sched/<city>.json, and each city file's "sched" (osm_world_lines.py's
#   build puts them back into xw files). A feed past its dates keeps its last full week's pattern. Each trip's line is the
#   drawn one its stops lie along, so the feed's own names don't matter. SRC: city file, zone, feeds (a catalogue id of the
#   Mobility Database). Left out as too old to be true: Buenos Aires' trains (2020, a lockdown timetable), Manila's (2014: both lines longer since)
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, io, re, csv, json, math, zipfile, datetime, collections, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'world'); S = os.path.join(B, 'sched'); Z = os.path.join(B, 'zips'); os.makedirs(S, exist_ok=True); os.makedirs(Z, exist_ok=True)
MH = 'https://modahub.petakpeta.com/gtfs/'
SRC = {'xw-jakarta': ('Asia/Jakarta', ['mdb-3723', 'mdb-3724', 'mdb-3693']), 'xw-palembang': ('Asia/Jakarta', ['mdb-3642']), 'xw-bengaluru': ('Asia/Kolkata', ['mdb-3634']), 'xw-casablanca': ('Africa/Casablanca', ['mdb-3462']),
       'xw-delhi': ('Asia/Kolkata', ['mdb-3668']), 'xw-noida': ('Asia/Kolkata', ['mdb-3668']), 'xw-gurgaon': ('Asia/Kolkata', ['mdb-3668']), 'xw-ghaziabad': ('Asia/Kolkata', ['mdb-3668']), 'xw-mexico-city': ('America/Mexico_City', ['mdb-1830']), 'xw-dubai': ('Asia/Dubai', ['mdb-3359']), 'xw-chennai': ('Asia/Kolkata', ['mdb-3360']),
       'xw-kochi-2': ('Asia/Kolkata', ['tld-1031']), 'xw-guadalajara': ('America/Mexico_City', ['mdb-3632']), 'xw-recife': ('America/Recife', ['mdb-3704']), 'xw-fortaleza': ('America/Fortaleza', ['mdb-2367']),
       'xw-addis-ababa': ('Africa/Addis_Ababa', ['tld-6782']), 'tr-izmir': ('Europe/Istanbul', ['mdb-1824', 'mdb-1829', 'mdb-1828']), 'xw-gaziantep': ('Europe/Istanbul', ['mdb-3401']), 'tr-antalya': ('Europe/Istanbul', ['mdb-3406']), 'tr-kocaeli': ('Europe/Istanbul', ['mdb-3398']), 'xw-buenos-aires': ('America/Argentina/Buenos_Aires', ['mdb-6']), 'xw-hyderabad': ('Asia/Kolkata', ['mdb-2457']), 'ca-toronto-ttc': ('America/Toronto', ['mdb-732']),
       'xw-new-orleans': ('America/Chicago', ['ntd-60032']), 'xw-buffalo': ('America/New_York', ['tld-6748']), 'xw-tampa': ('America/New_York', ['mdb-325']), 'xw-oklahoma-city': ('America/Chicago', ['mdb-2062']),
       'es-tenerife': ('Atlantic/Canary', ['mdb-788']), 'it-trieste': ('Europe/Rome', ['mdb-3566']), 'fr-corse': ('Europe/Paris', ['cfc']), 'xw-albuquerque': ('America/Denver', ['railrunner']), 'xw-ciudad-juarez': ('America/Denver', ['mdb-148']), 'xw-toyama': ('Asia/Tokyo', ['jbda-chitetsu-chitetsushinaidensha']), 'xw-oradea': ('Europe/Bucharest', ['mdb-2101']), 'xw-messina': ('Europe/Rome', ['mdb-896']), 'xw-nashville': ('America/Chicago', ['mdb-360'])} # (Atlanta's and Miami's rail is in the shared timetable; Little Rock's and Milwaukee's operators publish none with trams in)
DAILY = {'xw-delhi', 'xw-gurgaon', 'xw-noida', 'xw-ghaziabad', 'xw-chennai'}
URL = {'cfc': 'https://www.data.gouv.fr/api/1/datasets/r/69c3db8a-a5fd-471f-b59f-46b9faded381', 'railrunner': 'https://mjcaction.com/MJC_GTFS_Public/nmrailrunner_google_transit.zip'} # (feeds the Mobility Database hasn't got or has broken: Corsica's railway, New Mexico's)
ROUTES = {'xw-chennai': 'CMRL-', 'xw-ciudad-juarez': '15554', 'it-trieste': 'TPLFVG#1:T02', 'xw-nashville': '90'} # only these routes of the feed (Chennai's suburban trains are in the shared timetable already: they ran twice)
STALE = {'xw-chennai', 'xw-buenos-aires'} # a service past its dates still runs to its weekly pattern, and the map says which year's timetable it is (Chennai's metro's is from 2021, the same two lines as now; Buenos Aires' underground's too, its six lines every few minutes)
TYPES = {'ca-toronto-ttc': {'1'}, 'xw-ciudad-juarez': {'3'}, 'it-trieste': {'3'}, 'xw-toyama': {'3'}, 'xw-nashville': {'3'}} # only these kinds of route (Toronto: the subway; its streetcars and buses are live)
CLEAN = {'ca-toronto-ttc': r' Station( - .*)?$', 'xw-dubai': r' Metro Station( \d)?$', 'xw-tampa': r' Station( #\d+)?$', 'xw-buffalo': r' Station$'} # (a destination as riders say it: 'Kennedy', not 'Kennedy Station - Subway Platform')
PLAIN = {'ca-toronto-ttc'} # its plain week, whatever dates the feed covers
FB = {'ca-toronto-ttc'} # a stand-in: the shared timetable has this network, with gaps (Toronto's starts a week late each time a new one is published); the page runs these trains only while the shared one has none
RAIL = {'0', '1', '2', '5', '7', '12', '100', '106', '109', '400', '401', '402', '403', '405', '900'}
MDB = {r['id']: r for r in csv.DictReader(open(os.path.join(B, 'mdb.csv'), encoding='utf-8'))}
def feed(i):
    f = os.path.join(Z, i + '.zip')
    if not os.path.exists(f): # (the catalogue's own copy: it outlives a dead address)
        b = urllib.request.urlopen(urllib.request.Request(URL.get(i) or MDB[i]['urls.latest'], headers={'User-Agent': 'london-live-map/1.0'}), timeout=300).read(); open(f, 'wb').write(b)
    z = zipfile.ZipFile(f); n = z.namelist()
    if len(n) == 1 and z.read(n[0])[:2] == b'PK': z = zipfile.ZipFile(io.BytesIO(z.read(n[0]))) # (a timetable zipped inside a zip: Buenos Aires')
    return z
km = lambda a, b: math.hypot((a[0]-b[0])*111.32, (a[1]-b[1])*111.32*math.cos(math.radians(a[0])))
def seg(p, a, b):
    k = math.cos(math.radians(p[0])); dx, dy = (b[1]-a[1])*k, b[0]-a[0]; L = dx*dx + dy*dy; t = max(0, min(1, ((p[1]-a[1])*k*dx + (p[0]-a[0])*dy)/L)) if L else 0; return math.hypot((p[1]-a[1])*k - dx*t, p[0]-a[0]-dy*t)*111320
def tos(t):
    try: h, m, s = t.strip().split(':'); return int(h)*3600 + int(m)*60 + int(s)
    except ValueError: return None
def bake(i, lines, P, W, city=''): # this feed's patterns into P, its trips into W[weekday]; -> the year of a timetable past its dates
    z = feed(i); nm = {n.split('/')[-1]: n for n in z.namelist()}; rd = lambda n: csv.DictReader(io.TextIOWrapper(z.open(nm[n]), 'utf-8-sig', errors='replace')) if n in nm else []
    R = {r['route_id'] for r in rd('routes.txt') if (r.get('route_type') or '').strip() in TYPES.get(city, RAIL) and r['route_id'].startswith(ROUTES.get(city, ''))}; T = {t['trip_id']: (t['service_id'], t.get('trip_headsign') or '') for t in rd('trips.txt') if t['route_id'] in R}
    stops = {s['stop_id']: (float(s['stop_lat']), float(s['stop_lon']), s['stop_name']) for s in rd('stops.txt') if s.get('stop_lat', '').strip()}
    seq = collections.defaultdict(list)
    for s in rd('stop_times.txt'):
        if s['trip_id'] in T and s['stop_id'] in stops: seq[s['trip_id']].append((int(s['stop_sequence']), s['stop_id'], tos(s.get('arrival_time') or '') if (s.get('arrival_time') or '').strip() else tos(s.get('departure_time') or '')))
    F = collections.defaultdict(list)
    for f in rd('frequencies.txt'):
        if f['trip_id'] in T: F[f['trip_id']].append((tos(f['start_time']), tos(f['end_time']), max(60, int(f['headway_secs']))))
    cal = list(rd('calendar.txt')); ex = list(rd('calendar_dates.txt')); ends = [c['end_date'] for c in cal] + [c['date'] for c in ex if c['exception_type'] == '1']; D = lambda s: datetime.date(int(s[:4]), int(s[4:6]), int(s[6:8])); last = D(max(ends)); today = datetime.date.today()
    wd = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']; use = collections.Counter(v[0] for v in T.values()); best = None
    def week(ref):
        run = {}
        for k in range(7):
            d = ref + datetime.timedelta(days=k); ds = d.strftime('%Y%m%d'); s = {c['service_id'] for c in cal if c['start_date'] <= ds <= c['end_date'] and c[wd[d.weekday()]].strip() == '1'}
            for c in ex:
                if c['date'] == ds: (s.add if c['exception_type'] == '1' else s.discard)(c['service_id'])
            run[d.weekday()] = {x for x in s if x in use}
        return run
    for w in [0, -1, -2, -3] + list(range(1, 60)): # this week's pattern; else the next weeks' (a timetable published before it starts: Toronto's); else the latest one with trains on the most days (a feed past its dates, a holiday week)
        ref = min(today, last - datetime.timedelta(days=6)) - datetime.timedelta(days=7*w); r = week(ref); n = sum(1 for v in r.values() if v)
        if best is None or n > best[0]: best = (n, r)
        if n == 7: break
    run = best[1]
    if city in PLAIN: run = {k: {c['service_id'] for c in cal if c[wd[k]].strip() == '1' and c['service_id'] in use} for k in range(7)} # (a stand-in runs to the plain week, not to the holiday days its feed happens to cover)
    old = str(last.year) if (today - last).days > 365 else None # (more than a year past its dates: the map says which year's timetable it is)
    if city in STALE:
        for c in cal:
            if c['service_id'] in use and not any(c['service_id'] in v for v in run.values()):
                old = max(old or '', c['end_date'][:4])
                for k in range(7):
                    if c[wd[k]].strip() == '1': run[k].add(c['service_id'])
    near = {} # stop -> the drawn lines within 350 m
    def at(sid):
        if sid not in near: p = stops[sid]; near[sid] = {(l['name'], l['kind']): m for l in lines for m in [min((seg(p, a, b) for a, b in zip(l['pts'], l['pts'][1:]) if abs(a[0]-p[0]) < .05 or abs(b[0]-p[0]) < .05), default=9e9)] if m < 350}
        return near[sid]
    ix = {}; n = miss = 0
    for tid, rows in seq.items():
        rows.sort(); got = [r for r in rows if r[2] is not None]
        if len(got) < 2: continue
        if len(got) < len(rows): # (times at some stops only: the others in between, evenly)
            tm = [r[2] for r in rows]; kn = [j for j, t in enumerate(tm) if t is not None]; rows = rows[kn[0]:kn[-1]+1]; tm = tm[kn[0]:kn[-1]+1]; kn = [j - kn[0] for j in kn]
            for a, b in zip(kn, kn[1:]):
                for j in range(a+1, b): tm[j] = tm[a] + (tm[b]-tm[a])*(j-a)//(b-a)
            rows = [(r[0], r[1], t) for r, t in zip(rows, tm)]
        t0 = rows[0][2]; key = (tuple(r[1] for r in rows), tuple(r[2] - t0 for r in rows), T[tid][1])
        if key not in ix:
            V = collections.Counter(); far = collections.Counter()
            for s in key[0]:
                for l, m in at(s).items(): V[l] += 1; far[l] += m
            best = max(V, key=lambda l: (V[l] - far[l]/V[l]/350*0.5), default=None); ix[key] = None
            if best and V[best] >= 0.7*len(key[0]):
                c = next(l['col'] for l in lines if (l['name'], l['kind']) == best); ix[key] = len(P); P.append({'line': best[0], 'col': c, 'kind': best[1], 'stops': [[round(stops[s][0], 5), round(stops[s][1], 5)] for s in key[0]], 'off': list(key[1]), 'dest': re.sub(CLEAN.get(city, '$^'), '', stops[key[0][-1]][2])})
        if ix[key] is None: miss += 1; continue
        n += 1; st = [t for a, b, h in F[tid] for t in range(a, b, h)] if tid in F else [t0]
        for k, s in run.items():
            if T[tid][0] in s: W[k] += [[ix[key], t] for t in st]
    print('  ', i, MDB.get(i, {}).get('provider', i)[:40], 'until', last, '|', n, 'trips on a line,', miss, 'on none;', len([v for v in ix.values() if v is not None]), 'patterns', old or '')
    return old if n else None
only = set(sys.argv[1:])
for city, (tz, feeds) in SRC.items():
    f = os.path.join(H, city + '.json')
    if only and city not in only: continue
    if not os.path.exists(f): print(city, 'no file'); continue
    d = json.load(open(f, encoding='utf-8')); P, W = [], collections.defaultdict(list); old = None
    for i in feeds:
        try: old = bake(i, [l for l in d['lines'] if l['kind'] in ('metro', 'tram', 'train')], P, W, city) or old
        except Exception as e: print('  ', i, 'failed:', repr(e)[:140])
    if not P: print(city, 'nothing'); continue
    if city in DAILY: # (runs every day, its feed gives weekdays: the others take the fullest day's)
        m = max(range(7), key=lambda k: len(W[k]))
        for k in range(7):
            if len(W[k]) < 0.1*len(W[m]): W[k] = W[m]
    today = datetime.date.today(); days, L = {}, []; seen = {}
    for k in range(7):
        dt = today + datetime.timedelta(days=k); v = sorted(W[dt.weekday()]); key = json.dumps(v)
        if key not in seen: seen[key] = len(L); L.append(v)
        days[dt.strftime('%Y%m%d')] = seen[key]
    n = {'patterns': P, 'days': days, 'lists': L, 'tz': tz}; d['sched'] = n
    if old: n['note'] = old + ' timetable'
    if city in FB: n['fb'] = 1
    for g, x in ((os.path.join(S, city + '.json'), n), (f, d)): json.dump(x, open(g, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(city, len(P), 'patterns', [len(x) for x in L], sorted({p['line'] for p in P}), os.path.getsize(f)//1024, 'KB')
