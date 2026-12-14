# Which drawn metro, tram and railway lines run no vehicles? Northern Ireland's trains were missing for weeks and nobody
# had noticed (14 Dec 2026): every city file's lines against the shared timetable (Transitous) at Monday 13:00 local time
# and the file's own baked one.    python -I cities/line_gaps.py [word in the file's name]
#   -> cities/.build/world/line_gaps.json  {file: {n: lines, dark: [[line, kind, km], ...]}}; run again to go on where it stopped
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, gzip, json, math, time, datetime, collections, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, '.build', 'world', 'line_gaps.json'); R = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
IX = json.load(open(os.path.join(H, 'fr-index.json'), encoding='utf-8')); only = sys.argv[1] if len(sys.argv) > 1 else ''
K = 111320; D = lambda a, b: math.hypot((a[0]-b[0])*K, (a[1]-b[1])*K*math.cos(math.radians(a[0]))); fm = lambda t: t.strftime('%Y-%m-%dT%H:%M:%SZ')
RAIL = {'TRAM': 't', 'SUBWAY': 'm', 'METRO': 'm', 'REGIONAL_RAIL': 'r', 'REGIONAL_FAST_RAIL': 'r', 'SUBURBAN': 'r', 'HIGHSPEED_RAIL': 'r', 'LONG_DISTANCE': 'r', 'NIGHT_RAIL': 'r', 'RAIL': 'r', 'FUNICULAR': 'm', 'CABLE_CAR': 'm'}
def near(p, cells): y, x = round(p[0]*250), round(p[1]*250*math.cos(math.radians(round(p[0])))); return any((y+i, x+j) in cells for i in (-1, 0, 1) for j in (-1, 0, 1))
t0 = time.time(); n = 0
for c in IX:
    for u in c.get('urls') or [c.get('url')]:
        f = os.path.join(H, os.path.basename(u or '')); k = os.path.basename(u or '')
        if not u or k in R or k.startswith('bs-') or only not in k or not os.path.exists(f): continue
        d = json.load(open(f, encoding='utf-8')); L = collections.defaultdict(list)
        for l in d.get('lines') or []:
            if l['kind'] in ('metro', 'tram', 'train') and len(l['pts']) > 1: L[l['name'], l['kind']].append(l['pts'])
        if not L: R[k] = {'n': 0, 'dark': []}; continue
        own = {(p['line'], p['kind']) for p in (d.get('sched') or {}).get('patterns', [])}; Q = [p for v in L.values() for x in v for p in x]; la0, la1, lo0, lo1 = min(p[0] for p in Q), max(p[0] for p in Q), min(p[1] for p in Q), max(p[1] for p in Q)
        t = datetime.datetime(2026, 12, 14, 13, tzinfo=datetime.timezone.utc) - datetime.timedelta(hours=round((lo0 + lo1)/30))
        rail = all(k2[1] == 'train' for k2 in L); T = []; ok = True # (railways alone: the zoom that leaves buses out; else short looks, for a busy city's answer is megabytes)
        for m0, w in ([(0, 20), (40, 20)] if rail else [(0, 3), (17, 3), (36, 3)]):
            for w in (w, max(1, w//3)):
                u2 = f'https://api.transitous.org/api/v6/map/trips?min={la0-.005:.4f},{lo0-.005:.4f}&max={la1+.005:.4f},{lo1+.005:.4f}&startTime={fm(t + datetime.timedelta(minutes=m0))}&endTime={fm(t + datetime.timedelta(minutes=m0 + w))}&zoom={8 if rail else 10}'
                try: r = urllib.request.urlopen(urllib.request.Request(u2, headers={'User-Agent': 'london-live-map/1.0', 'Accept-Encoding': 'gzip'}), timeout=90); b = r.read(); T += json.loads(gzip.decompress(b) if r.headers.get('content-encoding') == 'gzip' else b); break
                except Exception as e: err = e; time.sleep(1)
            else: ok = False
        if not ok: print(k, repr(err)[:80], flush=True); continue
        seg = {((round(x['from']['lat'], 4), round(x['from']['lon'], 4)), (round(x['to']['lat'], 4), round(x['to']['lon'], 4))) for x in T if x['mode'] in RAIL}; dark = []
        for (nm, kd), P in L.items():
            if (nm, kd) in own: continue
            cells = set(); km = 0
            for p in P:
                for a, b in zip(p, p[1:]):
                    dd = D(a, b); km += dd/1000
                    for i in range(int(dd/300) + 1): q = i/(int(dd/300) + 1); y = a[0] + (b[0]-a[0])*q; x = a[1] + (b[1]-a[1])*q; cells.add((round(y*250), round(x*250*math.cos(math.radians(round(y))))))
            if not any(near(a, cells) and near(b, cells) for a, b in seg): dark.append([nm, kd, round(km/len(P), 1)])
        R[k] = {'n': len(L), 'dark': dark, 'name': c['name']}; n += 1
        if dark and len(dark) > 0.25*len(L): print(k, c['name'], len(dark), 'of', len(L), [x[0] for x in dark][:5], flush=True)
        if n % 25 == 0: json.dump(R, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
        time.sleep(0.4)
json.dump(R, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False); print(len(R), 'files,', sum(len(v['dark']) for v in R.values()), 'dark lines of', sum(v['n'] for v in R.values()), round(time.time() - t0), 's')
# (a line here may run from another file: Miskolc's trams are in bs-miskolc, a suburb's metro in its city's. Look before adding a timetable)
