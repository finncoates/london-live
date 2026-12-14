# Cities' own cable cars, part of their public transport, that no open timetable has: Medellín's Metrocable, Bogotá, Cali,
# Mexico City's Cablebús, Ecatepec, Uruapan, Santo Domingo, Caracas, Algiers, Roosevelt Island… Cabins run in an endless
# line, so one is drawn every 3 minutes (the two-cabin kind every 8 to 10), marked as estimates, through their usual hours.
#   python cities/cable_cars.py   -> cities/cable-<city>.json and fr-index.json
# Needs .build/world/aerial.tsv: every aerialway=gondola, cable_car, mixed_lift and station in OpenStreetMap (QLever).
# Left out on purpose (14 Dec 2026): Naucalpan's Mexicable 3 (opens 2027), Santiago's Bicentenario (trial runs), Guayaquil's
# and Manizales' line 3 (not sure they run), tourist rides; Toulouse, Portland, Tbilisi, La Paz are in timetables already.
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, json, math, collections
H = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(H, '.build', 'world', 'aerial.tsv')
D = lambda p, q: math.hypot((p[0]-q[0])*111320, (p[1]-q[1])*111320*math.cos(math.radians(p[0])))
# city: name, time zone, operator, [(line, colour, regex of the OSM name, first, last, minutes between cabins, metres a second)]
C = {'medellin': ('Medellín', 'America/Bogota', 'Metro de Medellín', [('K', '#8FB73E', r'^Línea K$', 4.5, 23, 3, 5), ('J', '#F5A623', r'^Línea J$', 4.5, 23, 3, 5), ('H', '#D4509A', r'^Línea H$', 4.5, 23, 3, 5), ('M', '#7E5CA8', r'^Línea M$', 4.5, 23, 3, 5), ('P', '#E2442F', r'^Línea P$', 4.5, 23, 3, 5), ('L', '#A0703C', r'^Línea L$', 9, 18, 3, 6)]),
     'bogota': ('Bogotá', 'America/Bogota', 'TransMilenio', [('TransMiCable', '#E4002B', r'^TransMiCable$', 4.5, 22, 3, 5)]), 'cali': ('Cali', 'America/Bogota', 'MIO', [('MIO Cable', '#1E66B2', r'^MioCable$', 5, 21, 3, 5)]),
     'pereira': ('Pereira', 'America/Bogota', 'Megabús', [('Megacable', '#2E9E5B', r'^Megacable$', 5, 22, 3, 5)]), 'manizales': ('Manizales', 'America/Bogota', 'Cable Aéreo', [('1', '#2E7DB8', r'^Línea 1 Cable', 6, 21.5, 3, 5), ('2', '#D9822B', r'^Línea 2 Cable', 6, 21.5, 3, 5)]),
     'caracas': ('Caracas', 'America/Caracas', 'Metro de Caracas', [('San Agustín', '#C8102E', r'San Agustín', 6, 20, 3, 5), ('Mariche', '#2B7BB9', r'Mariches', 6, 20, 3, 5)]),
     'santo-domingo': ('Santo Domingo', 'America/Santo_Domingo', 'Teleférico de Santo Domingo', [('T1', '#0072BC', r'^Línea T1', 6, 22.5, 3, 5), ('T2', '#E87722', r'^Línea T2', 6, 22.5, 3, 5)]),
     'mexico-city': ('Mexico City', 'America/Mexico_City', 'Cablebús', [('Cablebús 1', '#0BA3DC', r'^Cablebús L[ií]nea 1$', 5, 23, 3, 5.5), ('Cablebús 2', '#1F7A4D', r'^Cablebús L[ií]nea 2$', 5, 23, 3, 5.5), ('Cablebús 3', '#B23A8E', r'^Cablebús L[ií]nea 3$', 5, 23, 3, 5.5)]),
     'ecatepec': ('Ecatepec', 'America/Mexico_City', 'Mexicable', [('Mexicable 1', '#C2185B', r'^Mexicable L[ií]nea 1$', 4.5, 22.5, 3, 5), ('Mexicable 2', '#00897B', r'^Mexicable L[ií]nea 2$', 4.5, 22.5, 3, 5)]), 'uruapan': ('Uruapan', 'America/Mexico_City', 'Teleférico Uruapan', [('Teleférico', '#7B1F3A', r'^Teleférico Uruapan$', 6, 22, 3, 5.5)]),
     'algiers': ('Algiers', 'Africa/Algiers', 'ETAC', [('Oued Koriche', '#1C8C5A', r'Oued Korriche', 6, 19, 3, 5), ("Z'ghara", '#D98A1F', r"Z'ghara", 6, 19, 3, 5)]), 'tizi-ouzou': ('Tizi Ouzou', 'Africa/Algiers', 'ETAC', [('Télécabine', '#1C8C5A', r'^Télécabine de Tizi', 7, 17.5, 3, 5)]),
     'nizhny-novgorod': ('Nizhny Novgorod', 'Europe/Moscow', 'Nizhny Novgorod Cableways', [('Cable car', '#2E6FB7', r'^Нижегородская канатная', 6.75, 22, 3, 5)]), 'chongqing': ('Chongqing', 'Asia/Shanghai', 'Chongqing Ropeway', [('Yangtze River Cableway', '#C0392B', r'^长江索道$', 7.5, 22, 8, 7)]),
     'new-york': ('New York', 'America/New_York', 'RIOC', [('Roosevelt Island Tramway', '#D62D20', r'^Roosevelt Island Tramway$', 6, 26, 8, 7)])}
END = {('medellin', 'K'): 'Acevedo', ('medellin', 'J'): 'San Javier', ('medellin', 'P'): 'Acevedo', ('cali', 'MIO Cable'): 'Cañaveralejo'} # ends with no station on the map
LATIN = {'Борская': 'Bor', 'Нижегородская': 'Nizhny Novgorod', '新华路': 'Xinhua Road', '上新街': 'Shangxinjie'}
tidy = lambda n: re.sub(r'^(Estación Metrocable|MetroCable|Station téléphérique de|Station)\s+', '', LATIN.get(n, n), flags=re.I)
W, ST = [], []
for l in open(A, encoding='utf-8'):
    f = l.rstrip('\n').split('\t'); P = [(round(float(b), 6), round(float(a), 6)) for a, b in re.findall(r'([-\d.]+) ([-\d.]+)', f[3].split('^^')[0])]; n = re.sub(r'^"|"(@\w+)?$', '', f[2])
    if f[0] == 'station': ST.append((sum(p[0] for p in P)/len(P), sum(p[1] for p in P)/len(P), tidy(n)))
    elif '/way/' in f[1] and len(P) > 1: W.append((n, P))
b36 = lambda x: ('' if x < 36 else b36(x//36)) + '0123456789abcdefghijklmnopqrstuvwxyz'[x % 36]; ENT = []
for k, (city, tz, op, LL) in C.items():
    lines, st, pats, o = [], {}, [], {}
    for name, col, rx, a, b, e, v in LL:
        S = [list(w) for n, w in W if re.search(rx, n)]; S.sort(key=lambda w: -sum(D(p, q) for p, q in zip(w, w[1:]))); cur = S.pop(0) if S else None
        if not cur: print('  nothing for', city, name); continue
        while S: # the pieces between stations, end to end; the second rope of a pair left out
            i, side, r, d = min(((i, side, r, D(cur[0] if side else cur[-1], s[-1] if r else s[0])) for i, s in enumerate(S) for side in (0, 1) for r in (0, 1)), key=lambda x: x[3]); s = S.pop(i); s = s[::-1] if r else s
            if d > 250 or min(D(s[-1], p) for p in cur) < 60: continue
            cur = cur + s if not side else s[::-1] + cur
        cum = [0]
        for p, q in zip(cur, cur[1:]): cum.append(cum[-1] + D(p, q))
        stops = []
        for la, lo, n in ST: # the stations along it
            if abs(la - cur[0][0]) > .2 or abs(lo - cur[0][1]) > .25: continue
            best = min(range(len(cur)), key=lambda i: D(cur[i], (la, lo)))
            if D(cur[best], (la, lo)) < 90 and not any(n == x[2] or abs(cum[best] - x[0]) < 150 for x in stops): stops.append((cum[best], cur[best], n))
        for at, p in ((0, cur[0]), (cum[-1], cur[-1])):
            if not any(abs(at - x[0]) < 200 for x in stops): stops.append((at, p, END.get((k, name)) or name))
        if k == 'new-york': stops = [(at, p, 'Manhattan' if p[1] < -73.957 else 'Roosevelt Island') for at, p, n in stops]
        stops.sort(); lines.append({'name': name, 'kind': 'cable', 'col': col, 'pts': [list(p) for p in cur]})
        for at, p, n in stops: st.setdefault((n, p), [])
        for at, p, n in stops: st[n, p].append([name, col, 'cable'])
        for seq in (stops, [(cum[-1] - x[0], x[1], x[2]) for x in stops[::-1]]):
            off = [0]
            for x, y in zip(seq, seq[1:]): off.append(off[-1] + round((y[0] - x[0])/v) + (25 if y is not seq[-1] else 0))
            i = len(pats); pats.append({'line': name, 'col': col, 'kind': 'cable', 'stops': [list(x[1]) for x in seq], 'off': off, 'dest': seq[-1][2], 'e': e}); t = list(range(round(a*3600) + i*41 % 60, round(b*3600), e*60)); o[str(i)] = ','.join(b36(y - x) for x, y in zip([0] + t, t))
        print(city, name, round(cum[-1]/1000, 1), 'km', [x[2] for x in stops], round(off[-1]/60), 'min')
    Q = [p for l in lines for p in l['pts']]; f = f'cable-{k}.json'
    json.dump({'lines': lines, 'stations': [[f'cc{round(p[0]*1e4)}_{round(p[1]*1e4)}', n, p[0], p[1], L] for (n, p), L in st.items()], 'op': op, 'sched': {'patterns': pats, 'days': {f'202612{14 + i}': 0 for i in range(7)}, 'listsD': [o], 'tz': tz}}, open(os.path.join(H, f), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    ENT.append({'id': 'cable-' + k, 'name': city, 'box': [round(min(p[0] for p in Q) - .12, 3), round(min(p[1] for p in Q) - .14, 3), round(max(p[0] for p in Q) + .12, 3), round(max(p[1] for p in Q) + .14, 3)], 'url': 'cities/' + f})
IX = os.path.join(H, 'fr-index.json'); ix = [x for x in json.load(open(IX, encoding='utf-8')) if not x['id'].startswith('cable-')] + ENT; json.dump(ix, open(IX, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0); print(len(ENT), 'cities')
