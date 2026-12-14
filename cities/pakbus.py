# Pakistan's city buses that PakBus lists without times (Lahore's Speedo, Multan's feeders, Karachi's Peoples Bus, Peshawar's BRT, the
# Punjab's Green Electric buses): from stop to stop along the streets, as estimates. Its routes with times are in the shared timetable
# already (pk-pakbus). Data: PakBus (pakbus.app), free for non-commercial use.
#   python -u cities/pakbus.py      (about 10 minutes the first time: one question a second about the streets)
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, io, csv, json, zipfile, collections, statistics, urllib.request
sys.argv = [sys.argv[0], '--all']; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import osm_buses as ob
Z = os.path.join(H, '.build', 'buses', 'pakbus.zip')
open(Z, 'wb').write(urllib.request.urlopen(urllib.request.Request('https://pakbus.app/gtfs/pakbus.zip', headers={'User-Agent': 'london-live-map/1.0'}), timeout=120).read())
z = zipfile.ZipFile(Z); g = lambda n: list(csv.DictReader(io.TextIOWrapper(z.open(n), 'utf-8-sig')))
R = {r['route_id']: r for r in g('routes.txt')}; timed = {t['route_id'] for t in g('trips.txt')}; S = {s['stop_id']: (s['stop_name'], (float(s['stop_lat']), float(s['stop_lon']))) for s in g('stops.txt') if s['stop_lat']}
PS = collections.defaultdict(list)
for x in g('pakbus_pattern_stops.txt'):
    if x['location_usable'] == '1' and x['stop_id'] in S: PS[x['pattern_id']].append((int(x['stop_sequence']), x['stop_id']))
C = collections.defaultdict(list); bad = collections.defaultdict(collections.Counter); ops = collections.defaultdict(collections.Counter)
for p in g('pakbus_patterns.txt'):
    r = R[p['route_id']]; d = r['route_desc']; m = re.match(r'(.+?), ([^.,]+)\.\s*(?:About every (\d+) min(?:, (\d+):(\d+) to (\d+):(\d+))?)?', d)
    if p['route_id'] in timed or p['restricted_access'] == '1' or r['route_type'] != '3' or not m: continue
    town = m[2]; st = [(S[i][1], S[i][0]) for _, i in sorted(PS[p['pattern_id']])]
    if len(st) < 4: bad[town]['few stops'] += 1; continue
    P = ob.roads('pak' + p['pattern_id'], st, hop=9000, mid=2500)
    if not P: bad[town]['no way along the streets'] += 1; continue
    L = sum(ob.D(a, b) for a, b in zip(P, P[1:])); e = int(m[3]) if m[3] else 0; h = [int(m[4])*60 + int(m[5]), int(m[6])*60 + int(m[7])] if m[4] else [360, 1290]
    if L < 1500: bad[town]['short'] += 1; continue
    ops[town][m[1]] += 1; C[town].append([r['route_short_name'] or r['route_long_name'][:22], p['pattern_id'], P, st, L, e or 20, h[0], h[1], bool(e)])
json.dump(ob.ROADS, open(os.path.join(ob.B, 'osmbus', 'roads.json'), 'w', encoding='utf-8'))
W = {w[0]: w for w in json.load(open(os.path.join(H, 'world.json'), encoding='utf-8'))['cities'] if w[4] == 'pk'}; done = []
for town, t in sorted(C.items(), key=lambda x: -len(x[1])):
    la, lo = (W[town][1], W[town][2]) if town in W else [statistics.median(q[k] for x in t for q, _ in x[3]) for k in (0, 1)]; ob.POP[town] = W[town][3] if town in W else 0
    k = ob.build(town, ob.slug(town) + ('-pk' if town in ('Hyderabad',) else ''), 'Asia/Karachi', t, ops[town], bad[town], la, lo, src='PakBus', least=2)
    if k: done.append(k)
print(' '.join(done))
