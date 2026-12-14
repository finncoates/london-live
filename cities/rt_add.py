# Live feeds from the second catalogue that a browser may read by itself (no relay needed), into cities/live/ beside world_live.py's.
#   python cities/rt_add.py   (after rt_atlas.py)
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, json, time, datetime, csv, io, zipfile, collections, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from gtfsrt import vehicles
B = os.path.join(H, '.build', 'world'); L = os.path.join(H, 'live'); IX = os.path.join(L, 'index.json'); UF = os.path.join(H, '..', 'rail', 'live-feeds.js'); TX = 'export default '
D = json.load(open(os.path.join(B, 'rt_atlas.json'), encoding='utf-8')); A = {x[0]: x[1] for x in json.load(open(os.path.join(H, '.build', 'rev20', 'atlas.json'), encoding='utf-8'))}
G = 'https://api.data.gov.my/gtfs-static/'; J = 'f-{}~jp'
T = {'my-rapid-kl': ('Rapid KL', 'rapid~bus~kl~rt', G + 'prasarana?category=rapid-bus-kl'), 'my-rapid-feeder': ('MRT feeder buses', 'mrt~feeder~rt', G + 'prasarana?category=rapid-bus-mrtfeeder'), 'my-rapid-penang': ('Rapid Penang', 'penang~rt', G + 'prasarana?category=rapid-bus-penang'), 'my-rapid-kuantan': ('Rapid Kuantan', 'kuantan~rt', G + 'prasarana?category=rapid-bus-kuantan'),
     'my-johor': ('BAS.MY Johor Bahru', 'mybas~jb~rt', G + 'mybas-johor'), 'my-melaka': ('BAS.MY Melaka', 'melaka~rt', G + 'mybas-melaka'), 'my-terengganu': ('BAS.MY Kuala Terengganu', 'terengganu~rt', G + 'mybas-kuala-terengganu'), 'my-alor-setar': ('BAS.MY Alor Setar', 'alor~setar~rt', G + 'mybas-alor-setar'), 'my-kota-bharu': ('BAS.MY Kota Bharu', 'kota~bharu~rt', G + 'mybas-kota-bharu'), 'my-kuching': ('BAS.MY Kuching', 'kuching~rt', G + 'mybas-kuching'), 'my-kangar': ('BAS.MY Kangar', 'kangar~rt', G + 'mybas-kangar'), 'my-ipoh': ('BAS.MY Ipoh', 'ipoh~rt', G + 'mybas-ipoh'), 'my-seremban-a': ('BAS.MY Seremban', 'seremban~a~rt', G + 'mybas-seremban-a'), 'my-seremban-b': ('BAS.MY Seremban', 'seremban~b~rt', G + 'mybas-seremban-b'),
     're-alterneo': ('Alternéo', 'altern', 'altern'), 're-carsud': ('Car Sud', 'zenbus~car~sud~rt', 'zenbus~car~sud'), 'fr-metz': ("Le Met'", 'lemet', 'lemet'),
     'jp-aomori': ('Aomori City Bus', 'aomoricity', 'https://files.mobilitydatabase.org/odpt-AomoriCity-AllLines/latest.zip'), 'jp-fukui': ('Keifuku Bus', 'keifukubus', 'https://files.mobilitydatabase.org/odpt-KeifukuBus-keifuku_rosen/latest.zip'), 'jp-kanetsu': ('Kan-etsu Transportation', 'kan~etsu', 'https://files.mobilitydatabase.org/odpt-Kan_etsuTransportation-AllLines/latest.zip'), 'jp-gunma': ('Gunma Bus', 'gunmabus', 'https://files.mobilitydatabase.org/odpt-GunmaBus-AllLines/latest.zip'), 'jp-uno': ('Uno Bus', 'unobus', 'unobus'), 'jp-hakodate': ('Hakodate Tram', 'hakodate', 'hakodate'), 'jp-kochi-seinan': ('Kochi Seinan Bus', 'kochiseinantraffic~localbus', 'https://files.mobilitydatabase.org/odpt-KochiSeinanTraffic-Localbus/latest.zip'), 'jp-nippon-chuo': ('Nippon Chuo Bus', 'nipponchuobus~maebashi', 'nipponchuobus~maebashi'), 'jp-nagai': ('Nagai Transportation', 'nagaitransportation~alllines', 'nagaitransportation~alllines'), 'jp-joshin': ('Joshin Kanko Bus', 'joshinkankobus', 'https://files.mobilitydatabase.org/odpt-JoshinKankoBus-AllLines/latest.zip'), 'jp-gunma-chuo': ('Gunma Chuo Bus', 'gunmachuobus', 'gunmachuobus')}
# America's, awake in its own daytime (14 Dec 2026), and a few more: the live feed's id -> the operator as riders know it; its timetable is the same id without '~rt'
US = {'u8v-kyivpastrans': 'Kyivpastrans (Kyiv)', 'dhx-palmtran': 'Palm Tran', 'drk-pvta': 'PVTA (Springfield)', 'emel~limassol~cy': 'EMEL (Limassol)', 'dngb-lextran': 'Lextran (Lexington)', 'dn5b-cobbavl': 'CobbLinc',
      'dprp-eriemetropolitantransitauthority': 'the e (Erie)', 'sportran': 'SporTran (Shreveport)', 'stark~area~regional~transit~authority': 'SARTA (Canton)', 'djj2-pascocountypublictransit~fl~us': 'GoPasco', 'sb~transpo~in~us': 'Transpo (South Bend)',
      'drsf-montachusett~ma~us': 'MART (Fitchburg)', 'portage~area~regional~transportation~authority': 'PARTA (Kent)', 'university~of~connecticut': 'UConn', 'bangor~me~us': 'Community Connector (Bangor)', 'c28-islandtransit': 'Island Transit',
      'ewr~airport~shuttles~nj': 'Newark Airport shuttles', 'rivervalley~ct~us': 'River Valley Transit', 'waco~transit': 'Waco Transit', 'dpnz-bcta': 'BCTA (Beaver County)', 'connect~douglas~ga~us': 'Connect Douglas', 'dr1b-harfordtransitlink': 'Harford Transit',
      'las~cruces~road~runner': 'RoadRUNNER (Las Cruces)', '9rb-cherriots': 'Cherriots (Salem)', '9vxz-jatran~ms~us': 'JTRAN (Jackson)', 'cooperative~alliance~for~seacoast~transportation': 'COAST (Seacoast)', 'dhvrs-bullrunner': 'USF Bull Runner',
      'universityofarkansas~ar~us': 'Razorback Transit', 'djjt-suntran~fl~us': 'SunTran (Ocala)', 'chemung~c~tran': 'C TRAN (Elmira)', 'dj3-ecat~fl~us': 'ECAT (Pensacola)', 'edmond~ok~us': 'Citylink Edmond', 'coast~rta~sc~us': 'Coast RTA (Myrtle Beach)',
      'lax~flyaway': 'LAX FlyAway', 'dnq8-ninertransit': 'Niner Transit', 'dnvx-athenspublictransit': 'Athens Public Transit (Ohio)', 'stevens~point~wi': 'Stevens Point Transit', 'tuscaloosa~county~parking~and~transit~authority': 'Tuscaloosa Transit',
      'uga~ga~us': 'UGA Transit', 'schuylkill~transportation~system': 'STS (Schuylkill)', 'beckley~wv~us': 'New River Transit', 'dp89-beloittransit~wi~us': 'Beloit Transit', 'east~tennessee~human~resource~agency~inc': 'ETHRA'}
T.update({'at-' + re.sub(r'[^a-z0-9]+', '-', k): (v, 'f-' + k + '~rt', 'f-' + k) for k, v in US.items()})
if len(sys.argv) > 1: T = {k: v for k, v in T.items() if re.search(sys.argv[1], k)} # (python cities/rt_add.py at-: only these)
get = lambda u, t=60: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'london-live-map/1.0'}), timeout=t).read()
KIND = lambda t: 'tram' if t in (0, 5, 6, 7) or 900 <= t < 1000 else 'metro' if t in (1, 12) or 400 <= t < 700 else 'train' if t == 2 or 100 <= t < 200 else 'ferry' if t == 4 or 1000 <= t < 1100 else 'bus'
def twin(v): # the timetable feed with the same trips, where the live ones are
    c = collections.Counter((round(x['lat'], 1), round(x['lon'], 1)) for x in v if x['trip']); now = datetime.datetime.now(datetime.timezone.utc); f = lambda t: t.strftime('%Y-%m-%dT%H:%M:%SZ'); Tt = {x['trip'] for x in v if x['trip']}; hit = collections.Counter()
    for (la, lo), _ in c.most_common(3):
        try: d = json.loads(get(f'https://api.transitous.org/api/v1/map/trips?min={la-.06},{lo-.07}&max={la+.06},{lo+.07}&startTime={f(now)}&endTime={f(now + datetime.timedelta(minutes=3))}&zoom=15'))
        except Exception: continue
        for x in d:
            m = re.match(r'^\d{8}_\d\d:\d\d_(.+)$', x['trips'][0]['tripId'])
            if m: fd, _, tr = m[1].partition('_'); hit[fd] += tr in Tt
        if sum(hit.values()): break
        time.sleep(.4)
    return hit.most_common(1)[0][0] if sum(hit.values()) else ''
I = {x[0]: x for x in json.load(open(IX, encoding='utf-8'))}; U = json.loads(open(UF, encoding='utf-8').read().split(TX, 1)[1].rstrip().rstrip(';'))
for k, (nm, a, st) in T.items():
    try:
        f = next((i for i in D if a in i), None); u = D[f]['u'] if f else None
        if not u: print(k, 'not in the list'); continue
        if u.startswith('http:') and not os.environ.get('RELAY'): print(k, 'needs the relay: a browser on a secure page will not fetch http'); continue # (Kyiv, Limassol: fine on the test server, blocked on the real site, 14 Dec 2026; RELAY=1 once the relay has them)
        s = st if st.startswith('http') else next(A[i] for i in A if st in i and A[i]); z = zipfile.ZipFile(io.BytesIO(get(s))); rt = {}
        n = next(x for x in z.namelist() if x.split('/')[-1] == 'routes.txt')
        for q in csv.DictReader(io.StringIO(z.read(n).decode('utf-8-sig', 'replace'))):
            co = (q.get('route_color') or '').strip().lstrip('#').lower(); rt[q['route_id'].strip()] = [(q.get('route_short_name') or '').strip() or (q.get('route_long_name') or '').strip()[:24], '' if co in ('ffffff', '000000') or not re.fullmatch('[0-9a-f]{6}', co) else co, KIND(int(q.get('route_type') or 3))]
        t, v = vehicles(get(u)); now = time.time(); v = [x for x in v if abs(now - (x['t'] or t)) < 1200 and (x['lat'] or x['lon'])]; S = [(float(x['stop_lat']), float(x['stop_lon'])) for x in csv.DictReader(io.StringIO(z.read(n.replace('routes.txt', 'stops.txt')).decode('utf-8-sig', 'replace'))) if (x.get('stop_lat') or '').strip()]
        mla, mlo = sorted(x[0] for x in S)[len(S)//2], sorted(x[1] for x in S)[len(S)//2]; S = [x for x in S if abs(x[0] - mla) < 1.5 and abs(x[1] - mlo) < 2]; la, lo = sorted(x[0] for x in S), sorted(x[1] for x in S); c = len(S)//50; box = [round(la[c] - .05, 3), round(lo[c] - .06, 3), round(la[-1-c] + .05, 3), round(lo[-1-c] + .06, 3)]; tt = twin(v) if v else ''; named = sum(x['route'] in rt for x in v)
        if v and named < .3*len(v): # (only the trip is named: its route from the timetable's list of trips)
            W = [(q['trip_id'].strip(), q['route_id'].strip()) for q in csv.DictReader(io.StringIO(z.read(n.replace('routes.txt', 'trips.txt')).decode('utf-8-sig', 'replace')))]; W = dict(W); h = sum(x['trip'] in W for x in v)
            if h > .3*len(v) and len(W) < 12000: ids = {r: str(i) for i, r in enumerate(rt)}; rt = {**{ids[r]: q for r, q in rt.items()}, **{'t:' + t: ids[r] for t, r in W.items() if r in ids}}; named = h
        if v and named < .3*len(v) and not tt: print(k, 'no names', len(v), v[0]['route'], list(rt)[:3]); continue
        kd = ''.join(sorted({r[2][0] if r[2] != 'train' else 'r' for r in rt.values() if isinstance(r, list)})); I[k] = [k, nm, box, tt, kd, u]; U[k] = u; json.dump(rt, open(os.path.join(L, k + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print('+', k, nm, box, tt or '-', kd, len(v), 'live', named, 'named', flush=True)
    except Exception as e: print(k, 'failed', str(e)[:80], flush=True)
json.dump(sorted(I.values()), open(IX, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); open(UF, 'w', encoding='utf-8', newline='\n').write('// the world\'s open GTFS-realtime vehicle feeds that need no key (made by cities/world_live.py)\n' + TX + json.dumps(dict(sorted(U.items())), indent=0) + ';\n'); print(len(I), 'feeds')
