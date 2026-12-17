# Kharkiv's metro by its own timetable, in place of estimates: every departure at every station, weekdays and weekends.
#   python cities/kharkiv_metro.py FILE [--fetch]     FILE: github.com/T0riU/KharkivMetroSchedule data/scraped_data.json (MIT, (c) 2026 T0riU; the times are from metro.kharkiv.ua)
# -> cities/xw-kharkiv.json (its trams' estimates stay). Run after world_estimate.py and operators.py.
import sys, os, json, collections, datetime, urllib.request, urllib.parse
H = os.path.dirname(os.path.abspath(__file__)); SRC = sys.argv[1]; F = os.path.join(H, 'xw-kharkiv.json')
if '--fetch' in sys.argv: open(SRC, 'wb').write(urllib.request.urlopen(urllib.request.Request('https://raw.githubusercontent.com/T0riU/KharkivMetroSchedule/HEAD/data/scraped_data.json', headers={'User-Agent': 'london-live-map/1.0'}), timeout=60).read())
LAT = {'Метробудівників': 'Metrobudivnykiv', 'Metrobudіvnykіv': 'Metrobudivnykiv', 'Захисників України': 'Zakhysnykiv Ukrainy', 'Архітектора Бекетова': 'Arkhitektora Beketova', 'Держпром': 'Derzhprom', 'Наукова': 'Naukova', 'Ботанічний сад': 'Botanichnyi Sad', '23 серпня': '23 Serpnia', 'Олексіївська': 'Oleksiivska', 'Перемога': 'Peremoha',
       'іm. O.S. Maselskoho': 'Im. O.S. Maselskoho', 'Akademіka Barabashova': 'Akademika Barabashova', 'Akademіka Pavlova': 'Akademika Pavlova', 'University': 'Universytet', 'Tsentralny Rynok': 'Tsentralnyi Rynok', 'Yaroslava Mudroho': 'Yaroslava Mudroho'}
LINES = {'kholodno': ('Kholodnohirsko-Zavodska', ['Kholodna Hora', 'Vokzalna', 'Tsentralnyi Rynok', 'Maidan Konstytutsii', 'Levada', 'Sportyvna', 'Zavodska', 'Turboatom', 'Palats Sportu', 'Armiiska', 'Im. O.S. Maselskoho', 'Traktornyi Zavod', 'Industrialna']),
         'saltivska': ('Saltivska', ['Istorychnyi Muzei', 'Universytet', 'Yaroslava Mudroho', 'Kyivska', 'Akademika Barabashova', 'Akademika Pavlova', 'Studentska', 'Saltivska']),
         'oleksiivska': ('Oleksiivska', ['Peremoha', 'Oleksiivska', '23 Serpnia', 'Botanichnyi Sad', 'Naukova', 'Derzhprom', 'Arkhitektora Beketova', 'Zakhysnykiv Ukrainy', 'Metrobudivnykiv'])}
d = json.load(open(F, encoding='utf-8'))
def ln(n): return next((v[0] for k, v in LINES.items() if k[:6] in n.lower()), n)
for l in d['lines']:
    if l['kind'] == 'metro': l['name'] = ln(l['name'])
col = {l['name']: l['col'] for l in d['lines'] if l['kind'] == 'metro'}; at = {}; S = []
for s in d['stations']:
    if any(x[2] == 'metro' for x in s[4]):
        s[1] = LAT.get(s[1], s[1])
        if s[1] in at: continue
        at[s[1]] = s[2:4]; s[4] = [list(x) for x in dict.fromkeys((ln(x[0]) if x[2] == 'metro' else x[0], x[1], x[2]) for x in s[4])]
    S.append(s)
d['stations'] = S; J = json.load(open(SRC, encoding='utf-8')); m = lambda t: int(t.split(':')[0])*60 + int(t.split(':')[1]); K = collections.defaultdict(list); n = 0
for plan, A in J.items():
    wd = (6, 7) if 'vykhidni' in plan else (1, 2, 3, 4, 5)
    for key, B in A.items():
        name, st = next(v for k, v in LINES.items() if k in key); T = list(B.values()); assert len(T) == len(st), (key, len(T))
        for way in (0, 1): # (the first table of a station is for trains from the line's first station, the second for those back; a terminus has one, and nothing for trains that end there)
            O = list(range(len(st)))[::-1] if way else list(range(len(st))); runs = []; live = []
            for k, i in enumerate(O[:-1]):
                tab = T[i][0] if len(T[i]) == 1 else T[i][way]; t = sorted((x + 1440 if x < 180 else x) for x in map(m, tab)); nxt = []
                for r in live:
                    c = next((x for x in t if 0 < x - r[-1][1] <= 7), None)
                    if c is not None: t.remove(c); r.append((i, c)); nxt.append(r)
                for x in t: r = [(i, x)]; runs.append(r); nxt.append(r) # (a train from the depot, or the first of the day from here)
                live = nxt
            for r in live: r.append((O[-1], r[-1][1] + 3))
            for r in runs:
                if len(r) < 3: continue
                n += 1; o = [x - r[0][1] for _, x in r]; k = (name, tuple(st[i] for i, _ in r))
                for c in K[k]:
                    if max(abs(a - sum(b)/len(b)) for a, b in zip(o, c[0])) <= 1.5: break
                else: c = [[[] for _ in o], collections.defaultdict(list)]; K[k].append(c)
                for a, b in zip(o, c[0]): b.append(a)
                for w in wd: c[1][w].append(r[0][1]*60)
P = []
for (name, st), V in K.items():
    for offs, days in V: P.append(({'line': name, 'col': col[name], 'kind': 'metro', 'op': 'Kharkiv Metro', 'stops': [[round(x, 5) for x in at[s]] for s in st], 'off': [round(60*sum(b)/len(b)) for b in offs], 'dest': st[-1]}, days))
def b36(x): return '0' if x == 0 else (b36(x//36) if x >= 36 else '') + '0123456789abcdefghijklmnopqrstuvwxyz'[x % 36]
old = d['sched']
for i, p in enumerate(old['patterns']):
    if p['kind'] == 'metro': continue
    day = {}
    for ymd, li in old['days'].items():
        t = 0; s = []
        for x in (old['listsD'][li].get(str(i)) or '').split(','):
            if x: t += int(x, 36); s.append(t)
        day[datetime.date(int(ymd[:4]), int(ymd[4:6]), int(ymd[6:])).isoweekday()] = s
    P.append((p, day))
lists = []; day = {}
for k in range(7):
    x = datetime.date.today() + datetime.timedelta(days=k); o = {}
    for i, (p, D) in enumerate(P):
        t = sorted(D.get(x.isoweekday(), []))
        if t: o[str(i)] = ','.join(b36(a - b) for a, b in zip(t, [0] + t))
    if o not in lists: lists.append(o)
    day[x.strftime('%Y%m%d')] = lists.index(o)
d['sched'] = {**{k: v for k, v in old.items() if k not in ('lists', 'listsD', 'days', 'patterns')}, 'patterns': [p for p, _ in P], 'days': day, 'listsD': lists}
json.dump(d, open(F, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(n, 'runs', len(P), 'patterns', collections.Counter(len(k[1]) for k, V in K.items() for c in V for _ in range(sum(map(len, c[1].values())))), os.path.getsize(F)//1024, 'KB', d['sched'].get('tz'), d['sched'].get('note'))
