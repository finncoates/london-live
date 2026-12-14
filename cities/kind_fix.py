# Light metros that OpenStreetMap maps as route=light_rail, which the world build draws as trams: elevated or underground
# trains on their own track, counted and drawn as metros (Kuala Lumpur's LRT, Manila's LRT-1 and MRT-3, Seoul's, Busan's
# and Jakarta's light metros…). Street-running light rail stays a tram. Run after osm_world_lines.py build.
#   python -I cities/kind_fix.py
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, json
H = os.path.dirname(os.path.abspath(__file__))
METRO = {'xw-montreal': 'A1 A3 A4', 'xw-kuala-lumpur': 'AG KJ SP 11', 'xw-manila': '*', 'xw-busan': '*', 'xw-seoul': '*', 'xw-jakarta': '*', 'xw-palembang': '*', 'xw-daegu': '*',
         'xw-astana': '*', 'xw-shanghai': '浦江|Pujiang', 'xw-guangzhou': 'APM', 'xw-recife': '', 'xw-incheon': '*', 'xw-gimhae': '*', 'xw-yongin-si': '*', 'xw-uijeongbu-si': '*'}
for f, names in METRO.items():
    p = os.path.join(H, f + '.json')
    if not names or not os.path.exists(p): continue
    d = json.load(open(p, encoding='utf-8')); ok = (lambda n: True) if names == '*' else (lambda n: n in names.replace('|', ' ').split()); c = set()
    for l in d['lines']:
        if l['kind'] == 'tram' and ok(l['name']): l['kind'] = 'metro'; c.add(l['name'])
    for s in d.get('stations', []):
        for x in s[4]:
            if x[2] == 'tram' and ok(x[0]): x[2] = 'metro'
        s[4] = [x for i, x in enumerate(s[4]) if not any(y[0] == x[0] and y[2] == x[2] for y in s[4][:i])]
    for q in d.get('sched', {}).get('patterns', []):
        if q.get('kind') == 'tram' and ok(q['line']): q['kind'] = 'metro'; c.add(q['line'])
    if c: json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f, sorted(c))
# Lines whose OpenStreetMap ref is a list: two lines run as one (Shenzhen's '2;8', Osaka's 'B;K'), drawn and run twice beside
# the line itself; or a list of train numbers, which is no line's name
import math
RENAME = {'xw-beijing': {'24;L2': '24'}, 'xw-fengtai': {'S1;26': 'S1'}, 'xw-encinitas': {'*': 'COASTER'}, 'xw-naga': {'*': 'PNR Bicol'}, 'xw-eslamshahr': {'*': 'Suburban'}, 'xw-pishva': {'*': 'Suburban'}, 'xw-varamin': {'*': 'Suburban'}}
for f, m in RENAME.items():
    p = os.path.join(H, f + '.json')
    if not os.path.exists(p): continue
    d = json.load(open(p, encoding='utf-8')); n = 0; g = lambda x: m.get(x) or (m.get('*') if ';' in x else None)
    for l in d['lines']:
        if g(l['name']): l['name'] = g(l['name']); n += 1
    for s in d.get('stations', []):
        for x in s[4]:
            if g(x[0]): x[0] = g(x[0])
        s[4] = [x for i, x in enumerate(s[4]) if not any(y[0] == x[0] and y[2] == x[2] for y in s[4][:i])]
    for q in d.get('sched', {}).get('patterns', []):
        if g(q['line']): q['line'] = g(q['line']); n += 1
    if n: json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f, n, 'renamed')
p = os.path.join(H, 'xw-shenzhen.json')
if os.path.exists(p):  # lines 2 and 8 run as one line, '2' on the signs west of Liantang: the whole of it, once
    d = json.load(open(p, encoding='utf-8'))
    if any(l['name'] == '2;8' for l in d['lines']):
        d['lines'] = [l for l in d['lines'] if not (l['name'] == '2' and l['kind'] == 'metro')]; S = d.get('sched', {}); P = S.get('patterns', [])
        drop = {i for i, q in enumerate(P) if q['line'] == '2' and q.get('kind') == 'metro'}
        if 'lists' in S: S['lists'] = [[x for x in L if x[0] not in drop] for L in S['lists']]
        if 'listsD' in S: S['listsD'] = [{k: v for k, v in L.items() if int(k) not in drop} for L in S['listsD']]
        for o in [*d['lines'], *[{'q': q} for q in P]]:
            q = o.get('q')
            if q: q['line'] = '2' if q['line'] == '2;8' else q['line']
            elif o['name'] == '2;8': o['name'] = '2'
        for s in d['stations']:
            s[4] = [['2', *x[1:]] if x[0] == '2;8' else x for x in s[4]]; s[4] = [x for i, x in enumerate(s[4]) if not any(y[0] == x[0] and y[2] == x[2] for y in s[4][:i])]
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print('shenzhen: 2;8 is 2; patterns left out', drop)
p = os.path.join(H, 'jp-osaka.json'); d = json.load(open(p, encoding='utf-8'))
if any(l['name'] == 'B;K' for l in d['lines']):  # Kintetsu's trains through the Karasuma subway: both lines are drawn already
    d['lines'] = [l for l in d['lines'] if l['name'] != 'B;K']
    for s in d['stations']: s[4] = [x for x in s[4] if x[0] != 'B;K']
    d['stations'] = [s for s in d['stations'] if s[4]]; json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print('osaka: B;K dropped')
# Lines in OpenStreetMap as running that aren't: still being built or only planned (Hanoi 1, 2 and 14, Dhaka's line 5, Mumbai's
# line 11), or closed (Tashkent's trams, 2016)
DROP = {'xw-bogota': 'Línea 1|Línea 2|Línea 3', 'xw-hanoi': 'T1 T2 T14', 'xw-dhaka': 'MRT Line 5', 'xw-mumbai': 'Mumbai Metro Line 11', 'xw-tashkent': 'tram|17'}
for f, v in DROP.items():
    p = os.path.join(H, f + '.json')
    if not os.path.exists(p): continue
    d = json.load(open(p, encoding='utf-8')); out = (lambda n, k: n in v.split()) if f == 'xw-hanoi' else (lambda n, k: n in v.split('|')) if f == 'xw-bogota' else (lambda n, k: f'{k}|{n}' == v or n == v); n = len(d['lines'])
    d['lines'] = [l for l in d['lines'] if not out(l['name'], l['kind'])]
    for s in d['stations']: s[4] = [x for x in s[4] if not out(x[0], x[2])]
    d['stations'] = [s for s in d['stations'] if s[4]]
    if len(d['lines']) < n: json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f, n - len(d['lines']), 'pieces left out')
# Macau's light rail is in Zhuhai's file (the nearest big city in OpenStreetMap): over Macau the map says Macau
p = os.path.join(H, 'fr-index.json'); ix = json.load(open(p, encoding='utf-8'))
if not any(e['id'] == 'xw-macau' for e in ix):
    ix.append({'id': 'xw-macau', 'name': 'Macau', 'box': [22.1, 113.525, 22.218, 113.61], 'url': 'cities/xw-zhuhai.json', 'ctr': [22.18, 113.55]}); json.dump(ix, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
# a city known by its bigger neighbour's name in OpenStreetMap's places, or spelled out
for i, (n, c) in {'xw-guadalupe': ('Monterrey', [25.67, -100.31]), 'xw-saint-louis': ('St. Louis', [38.63, -90.2]), 'xw-bogota': ('Bogotá', None)}.items():
    for e in ix:
        if e['id'] == i: e['name'] = n; e['ctr'] = c or e['ctr']
json.dump(ix, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
# Buenos Aires's Belgrano Norte stations are mapped once a platform, 'Del Viso a Retiro' and 'Del Viso a Villa Rosa': one station
import re
import glob
for p in glob.glob(os.path.join(H, 'xw-*.json')):
    t = open(p, encoding='utf-8').read()
    if ' a Retiro"' not in t: continue
    d = json.loads(t); N, out, n = {}, [], 0
    for s in d['stations']:
        m = re.sub(r' a (Retiro|Villa Rosa|Grand Bourg|Boulogne|Del Viso)$', '', s[1]); n += m != s[1]; s[1] = m; h = next((o for o in N.get(m.lower(), []) if abs(o[2] - s[2]) < .004 and abs(o[3] - s[3]) < .005), None)
        if h: h[4] += [x for x in s[4] if not any(y[0] == x[0] and y[2] == x[2] for y in h[4])]; continue
        N.setdefault(m.lower(), []).append(s); out.append(s)
    if n: print(os.path.basename(p), len(d['stations']), '->', len(out), 'stations'); d['stations'] = out; json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
# Rotterdam's metro stations its timetable calls 'Onbekend' (unknown)
p = os.path.join(H, 'nl-nl-rotterdam.json'); N = {'stoparea:617462': 'Hoek van Holland Strand', 'stoparea:617474': 'Maassluis Centrum', 'stoparea:617493': 'Steendijkpolder', 'stoparea:617504': 'Vlaardingen Centrum', 'stoparea:650321': 'Rotterdam Centraal'}
if os.path.exists(p):
    d = json.load(open(p, encoding='utf-8')); n = 0
    for s in d['stations']:
        if s[1] == 'Onbekend' and s[0] in N: s[1] = N[s[0]]; n += 1
    if n: json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print('rotterdam', n, 'stations named')
# British Columbia's capital is mapped as a smaller city than its suburb Saanich, and was called by its name
p = os.path.join(H, 'world.json'); d = json.load(open(p, encoding='utf-8'))
for c in d['cities']:
    if c[0] == 'Saanich': c[:3] = ['Victoria', 48.4284, -123.3656]; json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print('Saanich is Victoria')
