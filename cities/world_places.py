# The world's cities for the map's search and its Explore menu: cities/world.json
#   {"countries": {cc: [name, continent, lat, lon]}, "cities": [[name, lat, lon, population, cc, kinds, own name?], ...]}
# every place=city over 100,000 people (OpenStreetMap, .build/world/places.json) and every city drawn from OpenStreetMap
# (xw-*: kinds m metro, t tram, r suburban trains, x no open timetable; b: buses only, bs-*). Countries: Natural Earth (.build/world/ne.geojson, public domain).
#   python -I cities/world_places.py
import sys; sys.stdout.reconfigure(encoding='utf-8')
import json, os, re, math, unicodedata
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'world'); load = lambda p: json.load(open(p, encoding='utf-8'))
N = []
for f in load(os.path.join(B, 'ne.geojson'))['features']:
    p = f['properties']; cc = p['ISO_A2_EH'] if p['ISO_A2_EH'] != '-99' else p['ISO_A2'] if p['ISO_A2'] != '-99' else {'Kosovo': 'XK', 'N. Cyprus': 'CY', 'Somaliland': 'SO'}.get(p['NAME'], '')
    g = f['geometry']; P = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
    for r in P: N.append((min(q[0] for q in r[0]), min(q[1] for q in r[0]), max(q[0] for q in r[0]), max(q[1] for q in r[0]), r[0], cc.lower(), p))
def inside(x, y, R):
    c = False; j = len(R) - 1
    for i in range(len(R)):
        if (R[i][1] > y) != (R[j][1] > y) and x < (R[j][0]-R[i][0])*(y-R[i][1])/(R[j][1]-R[i][1]) + R[i][0]: c = not c
        j = i
    return c
def country(la, lo):
    for a, b, c, d, R, cc, p in N:
        if a <= lo <= c and b <= la <= d and inside(lo, la, R): return cc, p
    best = None # (a port just off the simplified coast: the nearest country within 60 km)
    for a, b, c, d, R, cc, p in N:
        if a-1 <= lo <= c+1 and b-1 <= la <= d+1:
            m = min(math.hypot((q[0]-lo)*math.cos(math.radians(la)), q[1]-la) for q in R)
            if m < 0.55 and (not best or m < best[0]): best = (m, cc, p)
    return best[1:] if best else ('', None)
plain = lambda t: re.sub(r'^saint ', 'st ', re.sub(r'[.\-]', '', ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if not unicodedata.combining(c))))
CO = {}; OUT = {}
def add(name, la, lo, pop, kinds, own=''):
    cc, p = country(la, lo)
    if not cc: return
    if cc not in CO: CO[cc] = [p['NAME_EN'] if len(p['NAME_EN']) < 26 else p['NAME'], 'Asia' if cc == 'mv' else {'Seven seas (open ocean)': 'Africa'}.get(p['CONTINENT'], p['CONTINENT']), round(p['LABEL_Y'], 2), round(p['LABEL_X'], 2)]
    k = next((k for k in OUT if math.hypot(k[1]-la, k[2]-lo) < 0.5 and plain(name) in (plain(k[0]), plain((OUT[k] + [''])[6]))), None) # ('Bogotá' is 'Bogota', 'St. Louis' is 'St Louis')
    if k: OUT[k][3] = max(pop, OUT[k][3]); OUT[k][5] = ''.join(sorted(set(OUT[k][5] + kinds)))
    else: OUT[(name, la, lo)] = [name, round(la, 4), round(lo, 4), pop, cc, kinds] + ([own] if own and own != name else [])
for x in load(os.path.join(B, 'places.json'))['elements']:
    t = x['tags']; pop = int(re.sub(r'\D', '', t.get('population', '') or '')[:9] or 0); n = (t.get('name:en') or t.get('name', '')).split(';')[0]; n = re.sub(r'\s+[\u0600-\u06ff\u2d30-\u2d7f].*$', '', n) if re.match(r'[A-Za-zÀ-ɏ]', n) else n # (Morocco's own names carry three scripts, 'Tétouan ⵜⵉⵟⵟⴰⵡⵉⵏ تطوان': the Latin one)
    if n == 'Saanich': n, x['lat'], x['lon'] = 'Victoria', 48.4284, -123.3656 # (the city's own name, not its biggest suburb's)
    if n and 100000 <= pop < 50e6: add(n, x['lat'], x['lon'], pop, '', t.get('name', ''))
for e in load(os.path.join(H, 'fr-index.json')):
    if not e['id'].startswith('xw-'): continue
    K = {l['kind'][0].replace('t', 't') if l['kind'] != 'train' else 'r' for l in load(os.path.join(H, os.path.basename(e['url'])))['lines']}; add(e['name'], *e['ctr'], 0, ''.join(sorted(K)))
# x: no open timetable (world_gaps.py found nothing but coaches at a weekday noon, and none is baked in)
gf = os.path.join(B, 'gaps.json'); GAP = load(gf) if os.path.exists(gf) else {}
for c in OUT.values():
    g = GAP.get(f'{c[0]}|{c[4]}')
    if c[5] and g and not set(g[3]) - {'COACH'} and not os.path.exists(os.path.join(B, 'sched', 'xw-' + re.sub(r'[^a-z0-9]+', '-', c[0].lower()) + '.json')): c[5] += 'x'
# b: towns whose buses alone are drawn (bs-*), so that the Explore menu has them and their countries too (Africa listed 9)
for e in load(os.path.join(H, 'fr-index.json')):
    if e['id'].startswith('bs-'): add(e['name'], *e['ctr'], 0, 'b')
# (and those whose buses come from the shared timetable: only where they were seen on the map or asked for with both ends of the trip near the
# city. Milan's test trams, 'UMBTESTIMP', pass through half of Africa on their way to 0,0 and made 130 cities look served, 15 Dec 2026)
TTBUS = {'Accra|gh', 'Abidjan|ci', 'Bamako|ml', 'Managua|ni', 'Bogota|co', 'Victoria|ca'}
tf = os.path.join(B, 'ttbus.json'); TTBUS |= set(load(tf)) if os.path.exists(tf) else set()
for c in OUT.values():
    if not c[5] and f'{c[0]}|{c[4]}' in TTBUS: c[5] = 'b'
for c in OUT.values():
    if 'b' in c[5]: c[5] = c[5].replace('x', '') # (buses run there: not 'lines only')
C = sorted(OUT.values(), key=lambda c: -c[3])
json.dump({'countries': CO, 'cities': C}, open(os.path.join(H, 'world.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(CO), 'countries', len(C), 'cities', sum(1 for c in C if c[5]), 'with lines', os.path.getsize(os.path.join(H, 'world.json'))//1024, 'KB'); print(C[:4], [c for c in C if c[0] in ('Singapore', 'Seoul', 'Bergen')])
