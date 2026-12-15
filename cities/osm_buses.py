# City buses where nobody publishes a timetable but OpenStreetMap's volunteers have written down each route and how often it
# runs (the route relation's "interval"): Hanoi, Ho Chi Minh City, Addis Ababa, Manila, cities in China and Russia…
# Estimates, marked as such (the user's decision of 2026-12-12): a bus every so many minutes along the real route.
#   python cities/osm_buses.py [city …]    -> cities/bs-<city>.json (by bus_bake.py, from a small GTFS made here) and fr-index.json
#   python cities/osm_buses.py --all [city …]   the same for cities whose routes are mapped without a frequency: a bus every 20 minutes,
#     marked 'a' (assumed), and the map says how often they run isn't known
#   then bs_net.py <cities> and pack.py, as after bus_cities.py
# Needs .build/world/bus_int_cities.json: [[city, country, lat, lon, people, [relation ids]], …] (which cities have 10 such routes
# and no buses in the shared timetable; made by cand.py, see the notes of 14 Dec 2026)
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, io, csv, json, math, time, zipfile, urllib.request, urllib.error, collections, unicodedata, datetime
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'world'); Z = os.path.join(H, '.build', 'buses'); Q = os.path.join(B, 'osmbus'); os.makedirs(Z, exist_ok=True); os.makedirs(Q, exist_ok=True); sys.path.insert(0, H)
from qlever import q as ql; from bus_bake import bake
IX = os.path.join(H, 'fr-index.json'); slug = lambda s: re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode().lower()).strip('-')
TZ = {'cn': 'Asia/Shanghai', 'in': 'Asia/Kolkata', 've': 'America/Caracas', 'ar': 'America/Argentina/Buenos_Aires', 'uz': 'Asia/Tashkent', 'kz': 'Asia/Almaty', 'by': 'Europe/Minsk', 'tr': 'Europe/Istanbul', 'eg': 'Africa/Cairo', 'sa': 'Asia/Riyadh', 'ae': 'Asia/Dubai',
      'pk': 'Asia/Karachi', 'bd': 'Asia/Dhaka', 'vn': 'Asia/Ho_Chi_Minh', 'ph': 'Asia/Manila', 'id': 'Asia/Jakarta', 'my': 'Asia/Kuala_Lumpur', 'pe': 'America/Lima', 'ec': 'America/Guayaquil', 'co': 'America/Bogota', 'do': 'America/Santo_Domingo', 'pa': 'America/Panama', 'mx': 'America/Mexico_City',
      'dz': 'Africa/Algiers', 'tn': 'Africa/Tunis', 'ma': 'Africa/Casablanca', 'ng': 'Africa/Lagos', 'za': 'Africa/Johannesburg', 'ge': 'Asia/Tbilisi', 'cl': 'America/Santiago', 'cu': 'America/Havana', 'et': 'Africa/Addis_Ababa', 'lk': 'Asia/Colombo', 'np': 'Asia/Kathmandu', 'iq': 'Asia/Baghdad',
      'mo': 'Asia/Macau', 'hk': 'Asia/Hong_Kong', 'tw': 'Asia/Taipei', 'ua': 'Europe/Kyiv', 'rs': 'Europe/Belgrade', 'bg': 'Europe/Sofia', 'ro': 'Europe/Bucharest', 'al': 'Europe/Tirane', 'bo': 'America/La_Paz', 'uy': 'America/Montevideo', 'py': 'America/Asuncion', 'gt': 'America/Guatemala', 'ni': 'America/Managua', 'ba': 'Europe/Sarajevo', 'mk': 'Europe/Skopje', 'md': 'Europe/Chisinau',
      'de': 'Europe/Berlin', 'it': 'Europe/Rome', 'fr': 'Europe/Paris', 'es': 'Europe/Madrid', 'pt': 'Europe/Lisbon', 'pl': 'Europe/Warsaw', 'cz': 'Europe/Prague', 'sk': 'Europe/Bratislava', 'hr': 'Europe/Zagreb', 'gr': 'Europe/Athens', 'gh': 'Africa/Accra', 'ke': 'Africa/Nairobi', 'kh': 'Asia/Phnom_Penh', 'mm': 'Asia/Yangon', 'th': 'Asia/Bangkok', 'mn': 'Asia/Ulaanbaatar', 'kg': 'Asia/Bishkek', 'la': 'Asia/Vientiane', 'jo': 'Asia/Amman', 'lb': 'Asia/Beirut', 'am': 'Asia/Yerevan', 'az': 'Asia/Baku', 'ir': 'Asia/Tehran', 'sn': 'Africa/Dakar', 'mr': 'Africa/Nouakchott', 'sy': 'Asia/Damascus', 'ug': 'Africa/Kampala', 'tz': 'Africa/Dar_es_Salaam', 'rw': 'Africa/Kigali', 'zm': 'Africa/Lusaka', 'cr': 'America/Costa_Rica', 'sv': 'America/El_Salvador', 'hn': 'America/Tegucigalpa', 'bn': 'Asia/Brunei', 'tm': 'Asia/Ashgabat', 'tj': 'Asia/Dushanbe', 'xk': 'Europe/Belgrade', 'me': 'Europe/Podgorica', 'cy': 'Asia/Nicosia', 'il': 'Asia/Jerusalem', 'kp': 'Asia/Pyongyang', 'kr': 'Asia/Seoul', 'jp': 'Asia/Tokyo', 'mu': 'Indian/Mauritius', 'mg': 'Indian/Antananarivo', 'cm': 'Africa/Douala', 'ly': 'Africa/Tripoli', 'ci': 'Africa/Abidjan', 'mz': 'Africa/Maputo', 'qa': 'Asia/Qatar', 'kw': 'Asia/Kuwait', 'om': 'Asia/Muscat', 'bh': 'Asia/Bahrain', 'ye': 'Asia/Aden', 'us': 'America/Chicago', 'cv': 'Atlantic/Cape_Verde', 'na': 'Africa/Windhoek', 'bb': 'America/Barbados', 'bs': 'America/Nassau', 'gy': 'America/Guyana', 'mv': 'Indian/Maldives', 'pr': 'America/Puerto_Rico', 'ml': 'Africa/Bamako'}
def zone(cc, lo, la=0): # (by place: 15 Dec 2026, Kazan, Kirov, Cheboksary, Denpasar, Makassar, Tijuana and eight more ran an hour or more out)
    if cc == 'ru':
        if 46.8 <= lo < 54.2 and (la > 58 or la > 55.1 and lo < 52.9) or lo < 45.5: return 'Europe/Kaliningrad' if lo < 22 else 'Europe/Moscow' # (Tatarstan, Chuvashia, Mari El, Kirov and Komi keep Moscow's time)
        return 'Europe/Samara' if lo < 54 else 'Asia/Yekaterinburg' if lo < 70 or la > 58 and lo < 78 else 'Asia/Omsk' if lo < 78 else 'Asia/Novosibirsk' if lo < 100 else 'Asia/Irkutsk' if lo < 110 else 'Asia/Yakutsk' if lo < 130 else 'Asia/Vladivostok' if lo < 142 else 'Asia/Sakhalin' if lo < 150 else 'Asia/Kamchatka'
    if cc == 'br': return 'America/Manaus' if lo < -53 and not (la < -23.9) else 'America/Sao_Paulo' # (Parana and the south keep Brasilia's)
    if cc == 'mx' and (lo < -114 or lo < -106 and la > 31): return 'America/Tijuana' if lo < -114 else 'America/Denver'
    if cc == 'id' and lo > 114.4: return 'Asia/Makassar' if lo < 126 else 'Asia/Jayapura'
    return TZ[cc]
ALL = '--all' in sys.argv # (also the cities whose routes have no frequency: bus_all_cities.json)
K = 111320; D = lambda p, q: math.hypot((p[0]-q[0])*K, (p[1]-q[1])*K*math.cos(math.radians(p[0])))
un = lambda s: re.sub(r'^"|"(@\w+|\^\^.*)?$', '', s or '').replace('\\"', '"').strip(); latin = lambda s: not re.search(r'[^\x00-ɏḀ-ỿ -⁯]', s or '')
def minutes(s): # '10', '8-12', '00:15', '15;20' -> minutes
    v = []
    for x in re.split(r'[;,/]|(?<=\d)\s*[-–~]\s*', s):
        m = re.fullmatch(r'\s*(?:(\d{1,2}):)?(\d{1,3})(?::00)?\s*(?:min\w*)?\s*', x)
        if m: v.append(int(m[1] or 0)*60 + int(m[2]))
    v = [x for x in v if x]; n = sum(v)/len(v) if v else 0; return n if 2 <= n <= 240 else 0
def keyof(name, cc, la, lo): # the city's file name; two cities of one name (Mexico's Córdoba and Argentina's): the second gets its country's letters
    k = slug(name); e = next((e for e in json.load(open(IX, encoding='utf-8')) if e['id'] == 'bs-' + k and e.get('ctr')), None)
    return k if not e or D(e['ctr'], (la, lo)) < 50000 else f'{k}-{cc}'
def fetch(name, ids):
    out = []
    for i in range(0, len(ids), 50):
        f = os.path.join(Q, f'{name}-{i}.json')
        if not os.path.exists(f):
            v = 'VALUES ?r { ' + ' '.join('osmrel:' + x for x in ids[i:i+50]) + ' } '; got = []
            for s in ('SELECT ?r ?ref ?n ?i ?o ?a ?b ?ne ?op WHERE { ' + v + '?r osmkey:route ?t . OPTIONAL{?r osmkey:interval ?i} OPTIONAL{?r osmkey:ref ?ref} OPTIONAL{?r osmkey:name ?n} OPTIONAL{?r osmkey:opening_hours ?o} OPTIONAL{?r osmkey:from ?a} OPTIONAL{?r osmkey:to ?b} OPTIONAL{?r <https://www.openstreetmap.org/wiki/Key:name:en> ?ne} OPTIONAL{?r osmkey:operator ?op} }',
                      'SELECT ?r ?m ?role ?pos WHERE { ' + v + '?r osmrel:member ?b . ?b osmrel:member_id ?m . ?b osmrel:member_role ?role . ?b osmrel:member_pos ?pos }',
                      'SELECT DISTINCT ?m ?w ?n ?ne WHERE { ' + v + '?r osmrel:member ?b . ?b osmrel:member_id ?m . ?m geo:hasGeometry/geo:asWKT ?w . OPTIONAL{?m osmkey:name ?n} OPTIONAL{?m <https://www.openstreetmap.org/wiki/Key:name:en> ?ne} }'):
                for t in range(3):
                    r = ql(s, 170)
                    if r: break
                    time.sleep(8)
                if not r: raise RuntimeError('no answer')
                got.append([l.split('\t') for l in r.split('\n')[1:] if l]); time.sleep(.5)
            json.dump(got, open(f, 'w', encoding='utf-8'), ensure_ascii=False)
        out.append(json.load(open(f, encoding='utf-8')))
    return out
def chain(ways): # the route's ways in their order, turned the right way round, roundabouts cut where the bus leaves them -> points, metres of gaps
    P = []; gap = 0
    for n, w in enumerate(ways):
        nx = ways[n+1] if n + 1 < len(ways) else None
        if w[0] == w[-1] and len(w) > 3 and P and nx:
            c = w[:-1]; i = min(range(len(c)), key=lambda j: D(c[j], P[-1])); ends = [nx[0], nx[-1]] if nx[0] != nx[-1] else nx; o = min(range(len(c)), key=lambda j: min(D(c[j], e) for e in ends)); w = [c[(i + k) % len(c)] for k in range((o - i) % len(c) + 1)]
        elif not P:
            if nx and min(D(w[0], nx[0]), D(w[0], nx[-1])) < min(D(w[-1], nx[0]), D(w[-1], nx[-1])): w = w[::-1]
        elif D(P[-1], w[-1]) < D(P[-1], w[0]): w = w[::-1]
        if P: gap += max(0, D(P[-1], w[0]) - 5)
        P += [p for k, p in enumerate(w) if k or not P or p != P[-1]]
    return P, gap
def whole(P, ways): # cut where the route jumps more than 250 m with no street under it (a hole in the mapping): its longest unbroken part, and how much of it that is
    E = set(); out, cur = [], P[:1]
    for w in ways:
        for a, b in zip(w, w[1:]): E.add((a, b)); E.add((b, a))
    for a, b in zip(P, P[1:]):
        if (a, b) not in E and D(a, b) > 250: out.append(cur); cur = [b]
        else: cur.append(b)
    out.append(cur); L = lambda q: sum(D(x, y) for x, y in zip(q, q[1:])); best = max(out, key=L); return best, L(best)/(sum(map(L, out)) or 1)
def spaced(P, gap): # points along a way, so far apart
    o, c = [], 0
    for a, b in zip(P, P[1:]):
        c += D(a, b)
        if c >= gap: o.append(b); c = 0
    return o[:-1] if len(o) > 2 else [P[len(P)//3], P[2*len(P)//3]]
NIGHT = re.compile(r'夜|noct|\bnight|ночн', re.I)
def roads(i, st, hop=4000, mid=900): # a route mapped as its stops alone: the streets between them (FOSSGIS's OSRM, one question a second, kept)
    f = os.path.join(B, 'osmbus', 'roads.json'); K = ROADS or ROADS.update(json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}) or ROADS
    q = [st[0]]
    for x in st[1:]:
        if D(q[-1][0], x[0]) > 40: q.append(x)
    air = [D(a[0], b[0]) for a, b in zip(q, q[1:])]
    if len(q) < 6 or max(air) > hop or sorted(air)[len(air)//2] > mid: return None
    if len(q) > 90: q = [x for k, x in enumerate(q) if k % 2 == 0 or k == len(q) - 1]
    for k, by in ((i, 'car'), ('foot' + i, 'foot')): # (on foot where a car would have to go round: stops on the far side of a one-way road or a busway)
        if k not in K:
            try: d = json.load(urllib.request.urlopen(urllib.request.Request(f'https://routing.openstreetmap.de/routed-{by}/route/v1/driving/' + ';'.join(f'{x[0][1]},{x[0][0]}' for x in q) + '?overview=full&geometries=geojson', headers={'User-Agent': 'london-live-map/1.0'}), timeout=40)); K[k] = [[b, a] for a, b in d['routes'][0]['geometry']['coordinates']]
            except urllib.error.HTTPError as e: K[k] = [] if e.code == 400 else None
            except Exception: K[k] = None
            time.sleep(1.1)
            if K[k] is None: del K[k]; continue
            if len(K) % 20 == 0: json.dump(K, open(f, 'w', encoding='utf-8'))
        P = [tuple(x) for x in K[k]]
        if len(P) > 5 and sum(D(a, b) for a, b in zip(P, P[1:])) < (1.45 if by == 'car' else 1.3)*sum(air): return P # (much longer than from stop to stop: the stops are out of order, or on the wrong side of the road)
    return None
ROADS = {}; POP = {}
def through(ways, stops): # a route whose ways are out of order or have holes: from stop to stop along them, whatever their order (holes up to 60 m closed)
    import heapq
    G = collections.defaultdict(dict); ends = []
    for w in ways:
        ends += [w[0], w[-1]]
        for a, b in zip(w, w[1:]):
            if a != b: G[a][b] = G[b][a] = D(a, b)
    cell = collections.defaultdict(list)
    for n in list(G): cell[round(n[0]*1500), round(n[1]*1500)].append(n)
    near = lambda p, r: [n for y in range(-r, r + 1) for x in range(-r, r + 1) for n in cell.get((round(p[0]*1500) + y, round(p[1]*1500) + x), [])]
    for e in set(ends):
        if len(G[e]) < 2:
            c = [n for n in near(e, 1) if n != e and n not in G[e]]
            if c:
                b = min(c, key=lambda n: D(n, e))
                if D(b, e) < 60: G[e][b] = G[b][e] = 2*D(b, e) + 1
    P, hole, last = [], 0, None
    for p, _ in stops:
        c = near(p, 2); n = min(c, key=lambda x: D(x, p), default=None)
        if n is None or D(n, p) > 90: continue
        if last is None: P = [n]; last = n; continue
        d = {last: 0}; pr = {}; h = [(0, last)]; lim = 3*D(last, n) + 800
        while h:
            k, u = heapq.heappop(h)
            if u == n or k > lim: break
            if k > d[u]: continue
            for v, w in G[u].items():
                if k + w < d.get(v, 9e9): d[v] = k + w; pr[v] = u; heapq.heappush(h, (k + w, v))
        if n in pr or n == last:
            q = [n]
            while q[-1] != last: q.append(pr[q[-1]])
            P += q[::-1][1:]
        else: hole += D(last, n); P.append(n)
        last = n
    return P, hole
def city(name, cc, la, lo, ids):
    key = keyof(name, cc, la, lo); tz = zone(cc, lo, la); trips = []; bad = collections.Counter(); ops = collections.Counter(); rid = lambda s: re.search(r'/(\w+)/(\d+)>?$', s)
    for tags, mem, geo in fetch(slug(name) + '-' + cc + ('-all' if ALL else ''), sorted(ids, key=int)):
        W, S = {}, {}
        for m, w, n, *ne in geo:
            x = rid(m); c = [(round(float(b), 6), round(float(a), 6)) for a, b in re.findall(r'([-\d.]+) ([-\d.]+)', w.split('^^')[0])]; nm = un(n); e = un(ne[0]) if ne else ''
            if c: W[x[1] + x[2]] = c; S[x[1] + x[2]] = nm if latin(nm) or not e else e
        M = collections.defaultdict(list)
        for r, m, role, pos in mem: x = rid(m); M[rid(r)[2]].append((int(un(pos)), x[1] + x[2], un(role)))
        seen = set()
        for r, ref, n, iv, oh, a, b, ne, *op in tags:
            if ALL and re.search(r'school|escolar|学生|скольн', un(n), re.I): continue
            i = rid(r)[2]
            if i in seen: continue
            seen.add(i); e = minutes(un(iv)); ref = un(ref) or re.sub(r'\s*[:：].*$', '', un(n))[:12]; mm = sorted(M[i]); ops[un(op[0]) if op else ''] += 1
            known = bool(e)
            if not e:
                if not ALL or un(iv): bad['interval'] += 1; continue
                e = 20 # (nobody has written down how often: one every 20 minutes by day, and the map says the frequency isn't known)
            ways = [W[m] for _, m, role in mm if m[0] == 'w' and not re.match(r'stop|platform', role) and len(W.get(m, [])) > 1]
            st = []
            for want in (r'stop', r'platform'): # the stops themselves; else the platforms beside them
                for _, m, role in mm:
                    if re.match(want, role) and m in W and S.get(m): st.append((W[m][0], S[m]))
                if len(st) > 3: break
                st = []
            if len(ways) < 2:
                P = ALL and len(st) > 5 and roads(i, st)
                if not P: bad['no ways'] += 1; continue
                ways = [P]; bad['by its stops'] += 1
            P, gap = chain(ways); L = sum(D(p, q) for p, q in zip(P, P[1:]))
            P, part = whole(P, ways)
            if part < .97 and len(st) > 3:
                P2, _ = through(ways, st)
                if len(P2) > 2:
                    P2, p2 = whole(P2, ways)
                    if p2 > part and sum(D(p, q) for p, q in zip(P2, P2[1:])) > .8*sum(D(p, q) for p, q in zip(P, P[1:])): P, part = P2, p2; bad['mended'] += 1
            L = sum(D(p, q) for p, q in zip(P, P[1:]))
            if L < 1500 or L > 90000 or part < .5: bad['broken'] += 1; continue
            if part < .97: bad['cut short'] += 1
            to, fr = un(b), un(a)
            if not st: st = [(P[0], (part > .97 and fr) or 'Unnamed stop'), (P[-1], (part > .97 and to) or 'Unnamed stop')]
            else:
                cum = [0]
                for p, q in zip(P, P[1:]): cum.append(cum[-1] + D(p, q))
                o, i0 = [], 0
                for p, nm in st: # in order along the way
                    j = min(range(i0, min(len(P), i0 + max(40, len(P)//2))), key=lambda j: D(P[j], p))
                    if D(P[j], p) < 120 and (not o or cum[j] > o[-1][2] + 60): o.append((p, nm, cum[j])); i0 = j
                if len(o) < 3: st = [(P[0], (part > .97 and fr) or st[0][1]), (P[-1], (part > .97 and to) or st[-1][1])]
                else: st = [(p, nm) for p, nm, _ in o]
            if len(st) == 2 and D(st[0][0], st[1][0]) < .3*L: st = [st[0], *[(q, 'Unnamed stop') for q in spaced(P, 1100)], st[1]] # (round in a circle: a point every kilometre or so on the way, or it takes no time at all and is thrown away: 39 of Pereira's 42 routes)
            h = [int(x)*60 + int(y) for x, y in re.findall(r'(\d{1,2}):(\d{2})', un(oh))[:2]]; h0, h1 = h if len(h) == 2 else (330, 1290) if known else (360, 1260)
            if len(h) != 2 and (NIGHT.search(un(n) + ref) or cc == 'de' and re.match(r'N\d', ref)): h0, h1 = 1380, 1740 # (night buses)
            if cc == 'de' and not known and re.match(r'\d{3}', ref): e = 60 # (country lines)
            if h1 <= h0: h1 += 1440
            trips.append([ref, i, P, st, L, e, h0, h1, known, un(op[0]) if op else ''])
    return build(name, key, tz, trips, ops, bad, la, lo)
def build(name, key, tz, trips, ops, bad, la, lo, src='OpenStreetMap', least=6): # the trips as a small GTFS feed, baked -> cities/bs-<key>.json and its entry in the index
    by = collections.Counter(t[0] for t in trips); more = []
    for t in trips:
        if not t[8] and t[4] > 25000: t[5] = max(t[5], 40 if t[4] < 45000 else 60) # (out into the country)
    for t in trips: # drawn one way only: the other way as well
        if by[t[0]] == 1 and D(t[2][0], t[2][-1]) > 800: more.append([t[0], t[1] + 'b', t[2][::-1], t[3][::-1], *t[4:]])
    trips += more; seen = collections.Counter(); keep = []
    for t in trips: # (variants of one line: each at the interval given, but not five copies of one direction)
        k = (t[0], round(t[2][0][0], 2), round(t[2][0][1], 2), round(t[2][-1][0], 2), round(t[2][-1][1], 2)); seen[k] += 1
        if seen[k] == 1: keep.append(t)
    out_ = lambda kn: sum(t[4]/4.7/60/t[5] for t in keep if t[8] == kn) # no more buses out at once than a busy city has (London: about 90 for every 100,000 people): the assumed ones come less often
    if POP.get(name) and out_(False) > 0:
        room = max(.0009*POP[name] - out_(True), .0003*POP[name]); f = out_(False)/room
        if f > 1:
            for t in keep:
                if not t[8]: t[5] = min(60, t[5]*f)
            bad['made rarer x'] = round(f, 1)
    if len(keep) < least: print(name, 'only', len(keep), 'routes usable', dict(bad)); return None
    T = {n: [] for n in ('agency.txt', 'routes.txt', 'trips.txt', 'stops.txt', 'stop_times.txt', 'shapes.txt', 'frequencies.txt', 'calendar.txt')}; hms = lambda s: f'{int(s)//3600:02d}:{int(s)//60%60:02d}:{int(s)%60:02d}'; sid = {}
    T['agency.txt'] = [['agency_id', 'agency_name', 'agency_url', 'agency_timezone'], ['1', name, 'https://www.openstreetmap.org', tz]]; T['routes.txt'] = [['route_id', 'agency_id', 'route_short_name', 'route_long_name', 'route_type']]; T['trips.txt'] = [['route_id', 'service_id', 'trip_id', 'trip_headsign', 'shape_id']]; T['stops.txt'] = [['stop_id', 'stop_name', 'stop_lat', 'stop_lon']]
    T['stop_times.txt'] = [['trip_id', 'arrival_time', 'departure_time', 'stop_id', 'stop_sequence']]; T['shapes.txt'] = [['shape_id', 'shape_pt_lat', 'shape_pt_lon', 'shape_pt_sequence']]; T['frequencies.txt'] = [['trip_id', 'start_time', 'end_time', 'headway_secs']]; d0 = datetime.date.today() - datetime.timedelta(days=7)
    T['calendar.txt'] = [['service_id', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday', 'start_date', 'end_date'], ['d', *'1111111', d0.strftime('%Y%m%d'), (d0 + datetime.timedelta(days=400)).strftime('%Y%m%d')]]
    for r in sorted({t[0] for t in keep}): T['routes.txt'].append([r, '1', r, '', '3'])
    for n, (ref, i, P, st, L, e, h0, h1, *_) in enumerate(keep):
        T['trips.txt'].append([ref, 'd', i, st[-1][1], i]); cum = 0; at = 0
        for k, (p, nm) in enumerate(st):
            sk = (nm, round(p[0], 4), round(p[1], 4))
            if sk not in sid: sid[sk] = str(len(sid) + 1); T['stops.txt'].append([sid[sk], nm, p[0], p[1]])
        for k, p in enumerate(P): T['shapes.txt'].append([i, p[0], p[1], k])
        q = [0]
        for (p, _), (r, _) in zip(st, st[1:]): q.append(q[-1] + D(p, r))
        dur = L/4.7 # (17 km/h, a city bus with its stops)
        start = h0*60 + int(zlib_crc(i) % int(e*60))
        for k, (p, nm) in enumerate(st): tt = start + round(dur*q[k]/(q[-1] or 1)); T['stop_times.txt'].append([i, hms(tt), hms(tt), sid[(nm, round(p[0], 4), round(p[1], 4))], k + 1])
        T['frequencies.txt'].append([i, hms(start), hms(h1*60), int(e*60)])
    zf = os.path.join(Z, f'osm-{key}.zip')
    with zipfile.ZipFile(zf, 'w', zipfile.ZIP_DEFLATED) as a:
        for n, v in T.items(): s = io.StringIO(); csv.writer(s).writerows(v); a.writestr(n, s.getvalue())
    out = os.path.join(H, f'bs-{key}.json'); op = re.sub(r'\s*[;（(].*$', '', next((o for o, _ in ops.most_common() if o and latin(o)), '')) or f'{name} buses'; print(name, bake(zf, out, op[:40], tz, '#4E6E9E', note=f'route and frequency from {src}' if sum(t[8] for t in keep) > len(keep)/2 else f'route from {src}, how often it runs is not known', live=''), dict(bad), flush=True); os.remove(zf)
    d = json.load(open(out, encoding='utf-8')); E, KN = {}, {}
    for t in keep: E[t[0]] = t[5]; KN[t[0]] = t[8]
    own_ops(d, name, [(t[0], t[9] if len(t) > 9 else '') for t in trips])
    for p in d['sched']['patterns']:
        p['e'] = round(E.get(p['line'], 20))
        if p['dest'] == 'Unnamed stop': p['dest'] = ''
        if not KN.get(p['line']): p['a'] = 1 # (frequency assumed)
    json.dump(d, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); S = d['stations']; A, O = sorted(s[2] for s in S), sorted(s[3] for s in S); qn = lambda v, f: v[int((len(v) - 1)*f)]
    ix = [e for e in json.load(open(IX, encoding='utf-8')) if e['id'] != 'bs-' + key]; ix.append({'id': 'bs-' + key, 'name': name, 'box': [round(qn(A, .01) - .03, 3), round(qn(O, .01) - .04, 3), round(qn(A, .99) + .03, 3), round(qn(O, .99) + .04, 3)], 'url': f'cities/bs-{key}.json', 'ctr': [round(la, 3), round(lo, 3)]}); json.dump(ix, open(IX, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)
    return key
def opclean(o): # an operator's name as a sign would give it: '' if it isn't in Latin letters or is only a number
    o = re.sub(r'\s*[;（(].*$', '', o or ''); o = re.sub(r'\s*-?\s*RUC:?.*$', '', o).strip(' -.,' if not re.search(r'\.[A-Z]\.?$', o) else ' -,')
    if not latin(o) or not re.search(r'[^\W\d_]{2}', o) or re.match(r'(sin|no|not|un)\W*(especificad|especificar|specified|known|identificad)|n/a$|desconocid|varios$|various$', o, re.I): return ''
    return o if len(o) <= 48 else o[:49].rsplit(' ', 1)[0].rstrip(' -,')
def own_ops(d, name, rows): # each line's own operator (rows: [line, operator]); the city's name on the rest: every bus in Buenos Aires said 'La Cabaña S.A.', the company with the most routes
    by = collections.defaultdict(collections.Counter)
    for ref, o in rows:
        for x in {o} if not o else {opclean(o)}: by[re.sub(r'(?<=[\dA-Z)])\s*(?:UP|DOWN|DN)$', '', ref).replace('(+)', '+')[:40]][x] += 1
    L = {k: c.most_common(1)[0][0] for k, c in by.items()}; P = d['sched']['patterns']; lines = {p['line'] for p in P}; n = collections.Counter(L.get(l, '') for l in lines); top, k = n.most_common(1)[0] if n else ('', 0)
    d['op'] = top if top and k == len(lines) else f'{name} buses'
    for p in P:
        p.pop('op', None); o = L.get(p['line'], '')
        if o and o != d['op']: p['op'] = o
import zlib; zlib_crc = lambda s: zlib.crc32(s.encode())
if __name__ == '__main__':
    C = json.load(open(os.path.join(B, 'bus_all_cities.json' if ALL else 'bus_int_cities.json'), encoding='utf-8')); only = set(a for a in sys.argv[1:] if a[0] != '-'); done = []
    if ALL: C = [c for c in C if not os.path.exists(os.path.join(H, f'bs-{keyof(*c[:4])}.json')) or only] # (goes on where it stopped)
    for name, cc, la, lo, pop, ids in C:
        if only and slug(name) not in only: continue
        if slug(name) in ('havana', 'santiago-de-cuba', 'new-taipei', 'gaza', 'mariupol', 'port-au-prince'): continue # (no fuel for most of Cuba's buses in 2026; in Taiwan's timetable already; war and gangs: a guess would show buses that aren't there)
        POP[name] = pop
        try: k = city(name, cc, la, lo, ids)
        except Exception as e: print(name, 'failed:', repr(e)[:160], flush=True); continue
        if k: done.append(k)
        if ROADS: json.dump(ROADS, open(os.path.join(B, 'osmbus', 'roads.json'), 'w', encoding='utf-8'))
    print(' '.join(done))
