# Live GPS from the world's open GTFS-realtime feeds that need no key (the Mobility Database's catalogue): cities/live/
#   index.json: [[id, name, [south, west, north, east], timetable feed (as Transitous names it, '' none), kinds, its address if browsers may read it], ...]
#   <id>.json:  {route id: [short name, colour or '', kind]}            rail/live-feeds.js: {id: url} (the relay's list)
#   python cities/world_live.py   (after .build/world/probe.py has seen which feeds have vehicles; run again to add more)
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, io, csv, json, re, struct, zlib, time, collections, datetime, urllib.request, concurrent.futures as F
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from gtfsrt import vehicles
B = os.path.join(H, '.build', 'world'); L = os.path.join(H, 'live'); os.makedirs(L, exist_ok=True); UA = {'User-Agent': 'london-live-map/1.0'}
R = {r['id']: r for r in csv.DictReader(open(os.path.join(B, 'mdb.csv'), encoding='utf-8'))}; P = json.load(open(os.path.join(B, 'probe.json')))
# already live on the map: through the London Live server, the relay, or the page itself
HAVE = re.compile(r'OVapi|Roma Servizi|Prazska|Helsingin|TransLink South East|Gruppo Torinese|Miejskiego Pozna|Massachusetts Bay|Toronto Transit|Krak|w Warszawie|Vilnia|Sofia|BKK|Nysse|Tampere|Vy |Entur|STIB|Szczecin|Porto|Zagreb|GTT|Irish|Transport for Ireland|Carris Metropolitana|Renfe|Finland|Susisiekimo|ZDiTM|Dróg i Transportu Miejskiego|Occitanie|Port Authority of Allegheny Co.*light', re.I)
KEYED = re.compile(r'[?&](api[_-]?key|key|token|access_token|app_id|subscription-key)=', re.I) # an address with a key in it, even one the network publishes for all: left out (no keys in this repository)
FIX = {'tokyo-rail': 'https://mkuran.pl/gtfs/tokyo/rail_positions.pb'} # (Tokyo's trains: delays, read by the page's tokyoLive)
def get(u, rng=None, t=60):
    h = dict(UA); h.update({'Range': f'bytes={rng}'} if rng else {}); r = urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=t); return r.read(), r
def member(u, name): # one file out of a zip on the web, reading only its end and that file
    b, r = get(u, '-70000')
    if r.status != 206: z = b
    else:
        size = int(r.headers['Content-Range'].split('/')[-1]); i = b.rfind(b'PK\x05\x06'); n, cs, co = struct.unpack('<HII', b[i+10:i+20]); st = size - len(b)
        cd = b[co-st:co-st+cs] if co >= st else get(u, f'{co}-{co+cs-1}')[0]; p = 0
        for _ in range(n):
            m, cz, uz, nl, el, kl = struct.unpack('<H8xIIHHH', cd[p+10:p+34]); of = struct.unpack('<I', cd[p+42:p+46])[0]; nm = cd[p+46:p+46+nl].decode('utf-8', 'replace'); p += 46 + nl + el + kl
            if nm.split('/')[-1] == name:
                d, _ = get(u, f'{of}-{of+30+nl+el+cz+400}'); a, e = struct.unpack('<HH', d[26:30]); d = d[30+a+e:30+a+e+cz]; return zlib.decompress(d, -15) if m == 8 else d
        raise KeyError(name)
    import zipfile
    z = zipfile.ZipFile(io.BytesIO(z)); return z.read(next(n for n in z.namelist() if n.split('/')[-1] == name))
KIND = lambda t: 'tram' if t in (0, 5, 6, 7) or 900 <= t < 1000 or 1300 <= t < 1500 else 'metro' if t in (1, 12) or 400 <= t < 700 else 'train' if t == 2 or 100 <= t < 200 else 'ferry' if t == 4 or 1000 <= t < 1100 or t == 1200 else 'bus'
def twin(v, box): # the timetable feed with the same trips, where the live ones are
    c = collections.Counter((round(x['lat'], 1), round(x['lon'], 1)) for x in v if x['trip']); now = datetime.datetime.now(datetime.timezone.utc); f = lambda t: t.strftime('%Y-%m-%dT%H:%M:%SZ'); T = {x['trip'] for x in v if x['trip']}; hit = collections.Counter()
    for (la, lo), _ in c.most_common(3):
        try: d = json.loads(get(f'https://api.transitous.org/api/v1/map/trips?min={la-.06},{lo-.07}&max={la+.06},{lo+.07}&startTime={f(now)}&endTime={f(now + datetime.timedelta(minutes=3))}&zoom=15')[0])
        except Exception: continue
        for x in d:
            m = re.match(r'^\d{8}_\d\d:\d\d_(.+)$', x['trips'][0]['tripId'])
            if m:
                fd, _, tr = m[1].partition('_')
                if tr in T: hit[fd] += 1
        if hit: break
        time.sleep(0.4)
    return hit.most_common(1)[0][0] if hit else ''
def nice(n): # 'Autolinee Toscane - BusOne' -> 'Autolinee Toscane'; 'Regional Transportation District (RTD)' -> 'RTD'
    n = {'Kiev': 'Kyiv', 'Belgium National GTFS': 'Belgium (De Lijn, TEC, STIB)', 'motionbuscard': 'Cyprus buses'}.get(n, n)
    if 'Dezvoltare Intercomunitar' in n: return 'STB (Bucharest)'
    n = re.sub(r'\s*-\s*BusOne$|, Î\.M\..*$', '', n); m = re.search(r'\(([A-Z][A-Za-z&-]{1,9})\)', n); return m[1] if m and len(n) > 24 else n[:40]
def one(i):
    r, p = R.get(i), P[i]
    if r and re.match(r'https?://\d+\.\d+\.\d+\.\d+', r['urls.direct_download']): return None # (a bare IP address: the relay's host can't fetch those; Kyiv, Cyprus)
    if r and KEYED.search(r['urls.direct_download']): return None
    if not r or not p.get('n') or p.get('age') is None or p['age'] > 900 or HAVE.search(r['provider'] + ' ' + r['name']): return None
    try:
        t, v = vehicles(get(r['urls.direct_download'], t=30)[0]); now = time.time(); v = [x for x in v if abs(now - (x['t'] or t)) < 1200]
        if not v: return None
        st = R.get((r['static_reference'] or '').split('|')[0]); rt = {}
        for u in ([st['urls.latest'], st['urls.direct_download']] if st else []):
            if not u: continue
            try:
                for q in csv.DictReader(io.StringIO(member(u, 'routes.txt').decode('utf-8-sig', 'replace'))):
                    nm = (q.get('route_short_name') or '').strip() or (q.get('route_long_name') or '').strip()[:24]; co = (q.get('route_color') or '').strip().lstrip('#').lower(); rt[q['route_id'].strip()] = [nm, '' if co in ('ffffff', '000000') or not re.fullmatch('[0-9a-f]{6}', co) else co, KIND(int(q.get('route_type') or 3))]
                break
            except Exception as e: pass
        la, lo = sorted(x['lat'] for x in v), sorted(x['lon'] for x in v); k = len(v)//50; box = [round(la[k] - .06, 3), round(lo[k] - .08, 3), round(la[-1-k] + .06, 3), round(lo[-1-k] + .08, 3)] # (a stray fix or two left out)
        if (box[2] - box[0]) > 12 or (box[3] - box[1]) > 16: return None
        named = sum(1 for x in v if x['route'] in rt); tt = twin(v, box)
        if named < 0.3*len(v) and not tt: return None # (nothing to call them)
        used = {x['route'] for x in v}; return i, nice(r['provider'].strip() or r['name'].strip()), box, tt, ''.join(sorted({rt[x][2][0] if rt[x][2] != 'train' else 'r' for x in used if x in rt} or {'b'})), r['urls.direct_download'], rt, len(v), named
    except Exception as e: return i, 'ERR', str(e)[:80]
IX = os.path.join(L, 'index.json'); UF = os.path.join(H, '..', 'rail', 'live-feeds.js'); TX = 'export default '; I = {x[0]: x for x in json.load(open(IX, encoding='utf-8'))} if os.path.exists(IX) else {}; U = json.loads(open(UF, encoding='utf-8').read().split(TX, 1)[1].rstrip().rstrip(';')) if os.path.exists(UF) else {}
seen = set()
with F.ThreadPoolExecutor(5) as ex:
    for x in ex.map(one, sorted(P, key=lambda k: -P[k].get('n', 0))):
        if not x: continue
        if x[1] == 'ERR': print(x); continue
        i, nm, box, tt, kd, u, rt, n, named = x
        if any(v == u for v in U.values()) and i not in U: continue
        I[i] = [i, nm, box, tt, kd]; U[i] = u; rt.update({r: [v[0], v[1], 'train'] for r, v in rt.items() if i == 'mdb-1427' and isinstance(v, list) and v[0] == '550'}); json.dump(rt, open(os.path.join(L, i + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(i, nm, box, tt or '-', kd, n, 'live', named, 'named', flush=True)
# one network in two feeds (Carris, ACTV): the first (the one with more vehicles) only
P2 = sorted(I.values(), key=lambda x: -P.get(x[0], {}).get('n', 0)); keep = []
for x in P2:
    if R.get(x[0]) and HAVE.search(R[x[0]]['provider'] + ' ' + R[x[0]]['name']) or KEYED.search(U.get(x[0], '')): continue
    if any(y[3] and y[3] == x[3] and abs(y[2][0] - x[2][0]) < .12 and abs(y[2][1] - x[2][1]) < .12 and set(x[4]) <= set(y[4]) or y[2] == x[2] for y in keep): continue
    keep.append(x)
ids = {x[0] for x in keep}; U = {**{k: v for k, v in U.items() if k in ids}, **FIX}
for f in os.listdir(L):
    if f != 'index.json' and f[:-5] not in ids: os.remove(os.path.join(L, f))
def cors(x): # may a page read it by itself? (then its address goes in the index, and the relay isn't needed)
    try:
        q = urllib.request.urlopen(urllib.request.Request(U[x[0]], headers={**UA, 'Origin': 'https://finncoates.github.io'}), timeout=20); return U[x[0]].startswith('https') and q.headers.get('Access-Control-Allow-Origin') in ('*', 'https://finncoates.github.io')
    except Exception: return False
with F.ThreadPoolExecutor(10) as ex: keep = [x[:5] + ([U[x[0]]] if ok else []) for x, ok in zip(keep, ex.map(cors, keep))]
json.dump(sorted(keep), open(IX, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); open(UF, 'w', encoding='utf-8', newline='\n').write('// the world\'s open GTFS-realtime vehicle feeds that need no key (made by cities/world_live.py)\n' + TX + json.dumps(dict(sorted(U.items())), indent=0) + ';\n'); print(len(keep), 'feeds')
