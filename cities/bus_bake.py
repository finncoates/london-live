# A city's buses (trolleybuses, minibuses, ferries) from its operator's GTFS timetable into one compact file the page runs
# them from, with their stops: for the big cities the shared timetable hasn't got (bus_cities.py calls it).
#   bake(zip, out, op, tz, col, note, live, days=75, sundays=()) -> a line saying what was made
# The file: stations [[id, name, lat, lon, [[line, colour, kind], …]], …]; sched.patterns [{line, col, kind, dest, s: stops by
# their place in stations, off: seconds after leaving, sh, si: its road shape and each stop's point on it}]; sched.shapes
# (encoded polylines, every stop a point of it); sched.days {date: list}; sched.listsD (starts: gaps in base 36).
import zipfile, csv, io, json, collections, datetime, math, os, re
KIND = {**{t: 'bus' for t in ('3', '11', '800', '1500', '1501', '1505')}, **{str(t): 'bus' for t in range(700, 717)}, '4': 'ferry', '1000': 'ferry', '1200': 'ferry', '6': 'cable', '1300': 'cable', '0': 'tram', '900': 'tram'}
COL = {'bus': None, 'ferry': '#00A0E2', 'cable': '#E6007E', 'tram': '#00985F'}
def tos(t): h, m, s = t.strip().split(':'); return int(h)*3600 + int(m)*60 + int(s)
def b36(n):
    a = '0123456789abcdefghijklmnopqrstuvwxyz'; o = ''
    while True:
        n, r = divmod(n, 36); o = a[r] + o
        if not n: return o
def enc(pts):
    out, pl, po = [], 0, 0
    for la, lo in pts:
        a, o = int(round(la*1e5)), int(round(lo*1e5))
        for v in (a - pl, o - po):
            v = ~(v << 1) if v < 0 else v << 1
            while v >= 0x20: out.append(chr((0x20 | (v & 0x1f)) + 63)); v >>= 5
            out.append(chr(v + 63))
        pl, po = a, o
    return ''.join(out)
def rdp(P, tol):
    if len(P) < 3: return P
    keep = [False]*len(P); keep[0] = keep[-1] = True; st = [(0, len(P) - 1)]
    while st:
        a, b = st.pop(); ax, ay = P[a]; dx, dy = P[b][0] - ax, P[b][1] - ay; L = math.hypot(dx, dy); best, bi = tol, -1
        for i in range(a + 1, b):
            px, py = P[i][0] - ax, P[i][1] - ay; d = abs(px*dy - py*dx)/L if L else math.hypot(px, py)
            if d > best: best, bi = d, i
        if bi > 0: keep[bi] = True; st += [(a, bi), (bi, b)]
    return [p for p, f in zip(P, keep) if f]
def dest_of(h, line): # where it is going, as a sign says it: not '10 East Broad', 'to Downtown' or 'Inbound'
    h = re.sub(r'^' + re.escape(line) + r'\s*[-–:]?\s+(?=\S)', '', (h or '').strip()); h = re.sub(r'^(to|towards?)\s+(the\s+)?(?=\S)', '', h, flags=re.I); m = re.match(r'\d\.\d\s*\S.+\S\s*-\s*(\S.{3,})$', h); h = m[1][0].upper() + m[1][1:] if m else h # (Mexico City's '2.2 Miguel Hidalgo-Acueducto': its variant and both ends)
    return '' if re.fullmatch(r'(in|out)bound|loop|north|south|east|west|up|down|ida|volta|vuelta|\d*', h, re.I) else h
def inorder(S, cum, stops): # the same for a way that doubles back (into a village and out again): all the stops placed together, never backwards, as near to each as can be
    rows = []
    for p in stops:
        D = []
        for i in range(len(S) - 1):
            a, b = S[i], S[i+1]; dx, dy = b[0]-a[0], b[1]-a[1]; L2 = dx*dx + dy*dy; t = max(0, min(1, ((p[0]-a[0])*dx + (p[1]-a[1])*dy)/L2)) if L2 else 0
            x, y = a[0] + dx*t, a[1] + dy*t; D.append((math.hypot(p[0]-x, p[1]-y), i, t*math.sqrt(L2), (x, y)))
        m = min(D)[0]
        if m > 250: return None
        c = [d for k, d in enumerate(D) if d[0] < m + 60 and (not k or D[k-1][0] >= d[0]) and (k == len(D) - 1 or D[k+1][0] >= d[0])]
        rows.append(sorted(sorted(c)[:12], key=lambda d: (d[1], d[2])))
    best = [(d[0]**1.5, None) for d in rows[0]]; back = [best]
    for a, b in zip(rows, rows[1:]):
        now = []
        for d in b:
            w = min(((back[-1][k][0], k) for k, e in enumerate(a) if back[-1][k] and (e[1], e[2]) <= (d[1], d[2])), default=None); now.append((w[0] + d[0]**1.5, w[1]) if w else None)
        if not any(now): return None
        back.append(now)
    k = min((v[0], k) for k, v in enumerate(back[-1]) if v)[1]; out = []
    for n in range(len(rows) - 1, -1, -1): out.append(rows[n][k]); k = back[n][k][1]
    return out[::-1]
def along(S, stops): # each stop's place on the shape, in order, and the shape with those points in it
    cum = [0.0]
    for a, b in zip(S, S[1:]): cum.append(cum[-1] + math.hypot(a[0]-b[0], a[1]-b[1]))
    out, i0, u0 = [], 0, 0.0
    for n, p in enumerate(stops):
        hop = math.hypot(p[0]-stops[n-1][0], p[1]-stops[n-1][1]) if n else 3000; lim = cum[i0] + u0 + 3*hop + 600; best = None
        for i in range(i0, len(S) - 1):
            if cum[i] > lim and best: break
            a, b = S[i], S[i+1]; dx, dy = b[0]-a[0], b[1]-a[1]; L2 = dx*dx + dy*dy; t = max(0, min(1, ((p[0]-a[0])*dx + (p[1]-a[1])*dy)/L2)) if L2 else 0
            if i == i0: t = max(t, min(1, u0/(math.sqrt(L2) or 1)))
            x, y = a[0] + dx*t, a[1] + dy*t; d = math.hypot(p[0]-x, p[1]-y)
            if best is None or d < best[0] - 1: best = (d, i, t*math.sqrt(L2), (x, y))
        if best is None or best[0] > 250: out = None; break # (the shape isn't this run's, or it doubles back on itself)
        out.append(best); i0, u0 = best[1], best[2]
    if out is None: out = inorder(S, cum, stops)
    if out is None: return None
    Q, si = [], []
    for n, (d, i, u, q) in enumerate(out):
        if n:
            pd, pi, pu, pq = out[n-1]; seg = rdp([pq] + S[pi+1:i+1] + [q], 7.0); Q += seg[1:]
        else: Q = [q]
        si.append(len(Q) - 1)
    return Q, si
def misplaced(d): # a stop put kilometres from where it is (40 of Ahmedabad's): the bus flew there and back between two neighbours. Left out of the routes that do it -> how many
    X = d['stations']; n = 0
    if not X: return 0
    kx = 111320*math.cos(math.radians(X[len(X)//2][2])); D = lambda a, b: math.hypot((X[a][2]-X[b][2])*111320, (X[a][3]-X[b][3])*kx)
    for p in d['sched']['patterns']:
        if 'sh' in p or p['kind'] != 'bus': continue
        s, o, i = p['s'], p['off'], 1
        while i < len(s) - 1:
            a, b = D(s[i-1], s[i]), D(s[i], s[i+1])
            if min(a, b) > 1500 and D(s[i-1], s[i+1]) < .35*min(a, b) and (a + b)/max(1, o[i+1] - o[i-1]) > 25: del s[i], o[i]; n += 1
            else: i += 1
    return n
def bake(zf, outf, op, tz, col, note='', live='', days=75, sundays=(), kinds=('bus', 'ferry'), drop=None, thin=0, slow=0, name=None, skip=None):
    z = zipfile.ZipFile(zf); names = z.namelist(); TO = {}; rd = lambda n: csv.DictReader(io.TextIOWrapper(z.open(n), 'utf-8-sig')) if n in names else []
    cal = {c['service_id']: c for c in rd('calendar.txt')}; exc = collections.defaultdict(dict)
    for c in rd('calendar_dates.txt'): exc[c['date'].strip()][c['service_id']] = c['exception_type'].strip()
    WD = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']; today = datetime.date.today(); run = {}; wk = datetime.timedelta(days=7); day = lambda x: datetime.datetime.strptime(x.strip(), '%Y%m%d').date()
    cnt = collections.Counter(t['service_id'] for t in rd('trips.txt')); C2 = {s: (day(c['start_date']), day(c['end_date']), [c[w].strip() == '1' for w in WD]) for s, c in cal.items()}
    def on(dt): # the services of a day
        r = {s for s, (a, b, w) in C2.items() if a <= dt <= b and w[dt.weekday()]}
        for s, e in exc.get(dt.strftime('%Y%m%d'), {}).items(): (r.add if e == '1' else r.discard)(s)
        return r
    # the last (and first) week that has most of the timetable: parts of it can run on alone (Mexico City's ended in 2025 but for one line)
    E = {b for a, b, w in C2.values()} | {day(d) for d, e in exc.items() if '1' in e.values()}; B = {a for a, b, w in C2.values()} | {day(d) for d, e in exc.items() if '1' in e.values()}
    full = {d: sum(cnt[s] for k in range(7) for s in on(d - k*datetime.timedelta(days=1))) for d in E}; top = max(full.values()); last = max(d for d, n in full.items() if n >= 0.6*top)
    fb = {d: sum(cnt[s] for k in range(7) for s in on(d + k*datetime.timedelta(days=1))) for d in B}; tb = max(fb.values()); dayn = {d: sum(cnt[s] for s in on(d)) for d in fb}; big = [d for d, n in fb.items() if n >= 0.6*tb]; first = min([d for d in big if dayn[d] >= 0.3*max(dayn.values())] or big) # (the day itself a full one: Asahikawa's ski buses run a month before its timetable starts)
    for k in range(days):
        dt = real = today + datetime.timedelta(days=k); ds0 = dt.strftime('%Y%m%d')
        if ds0 in sundays: dt -= datetime.timedelta(days=(dt.weekday() + 1) % 7)
        if dt > last: dt -= wk*(((dt - last).days + 6)//7)
        if dt < first: dt += wk*(((first - dt).days + 6)//7)
        run[ds0] = frozenset(on(dt) | (on(real) if real > last else set())) or frozenset(on(last)) # (a feed of a single day: that day's, every day)
    ended, starts = (today - last).days > 14, first > today
    if not note and (ended or starts): note = f'timetable that ended {last:%b %Y}' if ended else f'timetable from {first:%b %Y}'
    used = set().union(*run.values())
    R = {}
    for r in rd('routes.txt'):
        k = KIND.get(r['route_type'].strip()); n = (r.get('route_short_name') or '').strip() or (r.get('route_long_name') or '').strip()
        n = re.sub(r'(?<=[\dA-Z)])\s*(?:UP|DOWN|DN)$', '', n).replace('(+)', '+') # (Delhi's '858UP': the 858, one way)
        if name: n, TO[r['route_id']] = name(n)
        if skip and re.search(skip, r['route_id']): continue # (Trieste's Opicina tram, coded as a bus: it runs on its own line, world_sched.py)
        if k in kinds and not (drop and re.search(drop, n)): R[r['route_id']] = (n[:40], k, '#' + r['route_color'].strip().upper() if k == 'cable' and re.fullmatch(r'[0-9A-Fa-f]{6}', (r.get('route_color') or '').strip()) else None)
    T = {t['trip_id']: (t['route_id'], t['service_id'], t.get('trip_headsign') or '', t.get('shape_id') or '') for t in rd('trips.txt') if t['route_id'] in R and t['service_id'] in used}
    X = {}
    for s in rd('stops.txt'):
        try: X[s['stop_id']] = (round(float(s['stop_lat']), 5), round(float(s['stop_lon']), 5), re.sub(r'(,\s*\d+)?\s+- [^-]*, .*\b\d{5}-\d{3}$', '', (s.get('stop_name') or '').strip())) # (Curitiba's stops carry a whole postal address)
        except (ValueError, TypeError): pass
    seq = collections.defaultdict(list)
    for s in rd('stop_times.txt'):
        t = s['trip_id']
        if t in T and s['stop_id'] in X:
            a = s['arrival_time'] or s['departure_time']; seq[t].append((int(s['stop_sequence']), s['stop_id'], tos(a) if a and a.strip() else None))
    F = collections.defaultdict(list)
    for f in rd('frequencies.txt'):
        if f['trip_id'] in T: F[f['trip_id']].append((tos(f['start_time']), tos(f['end_time']), max(60, int(float(f['headway_secs'])))))
    want = {T[t][3] for t in seq if T[t][3]}; shp = collections.defaultdict(list)
    for s in rd('shapes.txt'):
        if s['shape_id'] in want: shp[s['shape_id']].append((int(float(s['shape_pt_sequence'])), float(s['shape_pt_lat']), float(s['shape_pt_lon'])))
    if not X: return 'no stops'
    la0 = sorted(v[0] for v in X.values())[len(X)//2]; kx = 111320*math.cos(math.radians(la0)); xy = lambda la, lo: (lo*kx, la*111320)
    SH = {}
    for s, v in shp.items():
        v.sort(); p = [xy(a, b) for _, a, b in v]; SH[s] = [q for i, q in enumerate(p) if not i or q != p[i-1]]
    # shapes that only join the stops with straight lines (Gqeberha, the BAS.MY towns) are no road shapes: none at all, and the page finds the streets
    us = collections.Counter(); cr = collections.Counter()
    for t, rows in seq.items():
        sh = T[t][3]
        if not SH.get(sh) or sh in us: continue
        Q = [xy(*X[r[1]][:2]) for r in rows]; us[sh] = 1; cr[sh] = len(SH[sh]) < 1.6*len(Q) and sum(any(abs(g[0]-x[0]) < 33 and abs(g[1]-x[1]) < 33 for x in Q) for g in SH[sh]) > 0.8*len(SH[sh])
    if us and sum(cr.values()) > 0.6*len(us): SH = {}
    pix, pats, shapes, by, stix, stations, calls = {}, [], [], collections.defaultdict(list), {}, [], collections.defaultdict(dict); bad = guess = 0
    for t, rows in seq.items():
        rows.sort(); rid, sid, head, sh = T[t]
        if rows[0][2] is None or len(rows) < 2: bad += 1; continue
        if thin and len(rows) > 12: # (a survey with a stop every 50 m, the State of Mexico's 60,000: one every `thin` metres)
            k = [rows[0]]
            for r in rows[1:-1]:
                if math.hypot(*(u - v for u, v in zip(xy(*X[r[1]][:2]), xy(*X[k[-1][1]][:2])))) >= thin and r[2] is not None: k.append(r)
            rows = k + [rows[-1]]
        ss = tuple(r[1] for r in rows); key = (rid, ss); t0 = rows[0][2]
        if key not in pix:
            off = [None if r[2] is None else r[2] - t0 for r in rows] # (times given only at the timing points: shared out by distance between them)
            P = [xy(*X[i][:2]) for i in ss]; i = 0
            if len(off) > 2 and None in off and not any(off): off = [0] + [None]*(len(off) - 1) # (its last stop given the time it set off at)
            if off[-1] is None: # (only when it sets off is published, Curitiba: on from its last known time at 18 km/h, as city buses run, and the cards say so)
                j = max(q for q in range(len(off)) if off[q] is not None); guess += 1
                for q in range(j + 1, len(off)): off[q] = round(off[q-1] + 1.3*math.hypot(P[q][0]-P[q-1][0], P[q][1]-P[q-1][1])/5)
            while i < len(off):
                if off[i] is None:
                    j = next(q for q in range(i, len(off)) if off[q] is not None); D = [0.0]
                    for q in range(i - 1, j): D.append(D[-1] + math.hypot(P[q][0]-P[q+1][0], P[q][1]-P[q+1][1]))
                    for q in range(i, j): off[q] = round(off[i-1] + (off[j] - off[i-1])*(D[q-i+1]/(D[-1] or 1)))
                    i = j
                i += 1
            for i in range(1, len(off)): off[i] = max(off[i], off[i-1])
            if off[-1] <= 0: bad += 1; pix[key] = None; continue
            line, kind, own = R[rid]; c = own or COL[kind] or col
            for i in ss:
                if i not in stix: stix[i] = len(stations); stations.append([i if len(i) < 12 else str(len(stations)), X[i][2], *X[i][:2], []])
                calls[i][(line, c, kind)] = 1
            p = {'line': line, 'col': c, 'kind': kind, 'dest': dest_of(head, line) or TO.get(rid) or X[ss[-1]][2], 's': [stix[i] for i in ss], 'off': off}
            S = SH.get(sh) if kind != 'cable' else P; a = along(S, P) or along(S[::-1], P) if S and len(S) > 1 else None # (or the way drawn from the other end: half of Casablanca's and San José's)  # (a cable car goes straight from station to station)
            if a: p['sh'] = len(shapes); p['si'] = a[1]; shapes.append(enc([(y/111320, x/kx) for x, y in a[0]]))
            pix[key] = len(pats); pats.append(p)
        pi = pix[key]
        if pi is None: continue
        if t in F: by[sid] += [(pi, x) for a, b, h in F[t] for x in range(a, b, max(h, 180) if pats[pi]['kind'] == 'cable' else max(h, slow))] # (cabins seconds apart would lie on top of one another)
        else: by[sid].append((pi, t0))
    if guess > len(pats)/2: note = (note + ', ' if note else '') + 'departures from the timetable, the way on estimated'
    num = lambda n: (0, int(re.match(r'\d+', n[0]).group()), n[0]) if re.match(r'\d', n[0]) else (1, 0, n[0])
    for i, k in stix.items(): stations[k][4] = [list(x) for x in sorted(calls[i], key=num)]
    # a feed with its weekday trips missing (Fortaleza, Skopje, the BAS.MY towns: the weekend's alone): those days run as its fullest day, and the cards say so
    size = {r: sum(len(by.get(x, ())) for x in r) for r in set(run.values())}; dow = lambda ds: datetime.datetime.strptime(ds, '%Y%m%d').weekday(); full = max(size, key=size.get)
    void = {w for w in range(6) if sum(not size[r] for ds, r in run.items() if dow(ds) == w) > 0.7*max(1, sum(dow(ds) == w for ds in run))}
    if size[full] and {0, 1, 2, 3, 4} <= void:
        run = {ds: full if dow(ds) in void and not size[r] else r for ds, r in run.items()}; note = (note + ', ' if note else '') + 'weekend timetable every day (no weekday one published)'
    D, lists, ix = {}, [], {}
    for ds, r in run.items():
        if r not in ix:
            g = collections.defaultdict(set)
            for s in r:
                for pi, x in by.get(s, ()): g[pi].add(x)
            ix[r] = len(lists); lists.append({str(pi): ','.join(b36(x - (v[i-1] if i else 0)) for i, x in enumerate(v)) for pi, ts in sorted(g.items()) for v in [sorted(ts)]})
        D[ds] = ix[r]
    L = {} # (cable cars: their lines drawn, each once)
    for p in pats:
        if p['kind'] == 'cable' and p['line'] not in L: L[p['line']] = {'name': p['line'], 'kind': 'cable', 'col': p['col'], 'pts': [list(stations[i][2:4]) for i in p['s']]}
    d = {'lines': list(L.values()), 'stations': stations, 'op': op, 'sched': {'patterns': pats, 'shapes': shapes, 'days': D, 'listsD': lists, 'tz': tz, **({'note': note} if note else {}), **({'live': live} if live else {})}}
    misplaced(d)
    json.dump(d, open(outf, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
    n = [sum(v.count(',') + 1 for v in L.values()) for L in lists]
    return (note + ': ' if note else '') + f'{len(R)} routes, {len(pats)} patterns, {len(shapes)} on their streets, {len(stations)} stops, {max(n, default=0)} trips a day, {bad} trips unusable, {os.path.getsize(outf)//1024} KB'
