# Railway stations of the countries world_rail.py draws: cities/stn/<lat>_<lon>.json (1° squares): [[id, name, lat, lon], ...]
#   python cities/world_stations.py   (QLever; metro-only stations left out; English name where the own one isn't in Latin letters)
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, json, math, collections
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from qlever import q
src = open(os.path.join(H, 'world_rail.py'), encoding='utf-8').read(); g = {'__file__': os.path.join(H, 'world_rail.py')}; exec(src[:src.index('W = {}\n')], g); country, DONE = g['country'], g['DONE']
K = lambda k: f'<https://www.openstreetmap.org/wiki/Key:{k}>'
x = q('SELECT ?s ?n ?e ?st ?g WHERE { ?s osmkey:railway ?r . VALUES ?r {"station" "halt"} ?s osmkey:name ?n . OPTIONAL { ?s ' + K('name:en') + ' ?e } OPTIONAL { ?s osmkey:station ?st } ?s geo:hasGeometry/geo:asWKT ?g }', 300)
T = collections.defaultdict(list); n = 0; seen = {}
for l in x.split('\n')[1:]:
    c = l.split('\t')
    if len(c) < 5: continue
    m = re.search(r'\((-?[\d.]+) (-?[\d.]+)', c[4])
    if not m or c[3].strip('"') in ('subway', 'light_rail', 'monorail', 'funicular', 'miniature', 'tram'): continue
    la, lo = round(float(m[2]), 5), round(float(m[1]), 5); cc = country(la, lo)
    if cc in DONE or not cc: continue
    nm, en = c[1].strip('"'), c[2].strip('"'); nm = en if en and re.search(r'[^\u0000-\u024F\u1E00-\u1EFF\u2000-\u206F]', nm) else nm
    k = (nm.lower(), round(la*50), round(lo*50))
    if any((nm.lower(), k[1]+a, k[2]+b) in seen for a in (-1, 0, 1) for b in (-1, 0, 1)): continue
    seen[k] = 1; n += 1; T[f'{math.floor(la)}_{math.floor(lo)}'].append(['o' + re.sub(r'\D', '', c[0]), nm, la, lo])
d = os.path.join(H, 'stn'); os.makedirs(d, exist_ok=True)
for t, v in T.items(): json.dump(v, open(os.path.join(d, t + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(n, 'stations,', len(T), 'squares')
