# Istanbul's ferries: nobody sends their positions (no ship receiver hears the Bosphorus) and the operator's timetable is
# only on its website, so boats at each line's usual frequency, marked as estimates (the user's decision of 2026-12-12).
#   python cities/ist_ferries.py   -> cities/boats-istanbul.json and its entry in fr-index.json
# Lanes: OpenStreetMap's. First and last boats and minutes between them: winter 2026-27, weekdays and weekends alike, as
# listed by feribotseferleri.com.tr and e-yasamrehberi.com on 14 Dec 2026 (the operator's own pages don't let programs in).
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, json, math
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'world'); F = os.path.join(B, 'istanbul_ferries.tsv')
IDS = {'kk': 'osmway:52089510', 'ke': 'osmway:1340119942', 'ue': 'osmway:321201984', 'kb': 'osmway:240577074', 'kt': 'osmway:321391359', 'uy': 'osmway:154145236', 'ki': 'osmway:45850311', 'ad': 'osmrel:4476439', 'ring': 'osmway:23508502', 'ic': 'osmway:485842573'}
if not os.path.exists(F):
    sys.path.insert(0, H); from qlever import q
    r = q('PREFIX osmway: <https://www.openstreetmap.org/way/>\nSELECT ?r ?w WHERE { VALUES ?r { ' + ' '.join(IDS.values()) + ' } ?r geo:hasGeometry/geo:asWKT ?w }'); assert r and r.count('\n') > 9, r
    open(F, 'w', encoding='utf-8').write(r)
G = {}
for l in open(F, encoding='utf-8'):
    m = re.match(r'<https://www\.openstreetmap\.org/(\w)\w*/(\d+)>', l)
    if m: G[m[1] + m[2]] = [[(round(float(y), 5), round(float(x), 5)) for x, y in (c.split() for c in (a or b).split(','))] for a, b in re.findall(r'LINESTRING\(([^)]+)\)|POLYGON\(\(([^)]+)\)', l)]
way = lambda k: G[('r' if 'rel' in IDS[k] else 'w') + IDS[k].split(':')[1]]
D = lambda p, q: math.hypot((p[0]-q[0])*111320, (p[1]-q[1])*111320*math.cos(math.radians(p[0])))
P = {'Kadıköy': (40.9918, 29.0215), 'Karaköy': (41.0211, 28.9768), 'Eminönü': (41.018, 28.974), 'Üsküdar': (41.0272, 29.0145), 'Beşiktaş': (41.04, 29.0057), 'Kabataş': (41.033, 28.994), 'Eyüpsultan': (41.0473, 28.9378), 'Kınalıada': (40.9102, 29.0558), 'Burgazada': (40.8811, 29.0708), 'Heybeliada': (40.8784, 29.1006), 'Büyükada': (40.8747, 29.1256), 'Bostancı': (40.9516, 29.0943), 'İstinye': (41.1125, 29.0592), 'Çubuklu': (41.1085, 29.0819)}
def lane(a, b, *ks): # these ways end to end, from a to b
    S = [list(w) for k in ks for w in way(k)]; out = []; at = P[a]
    while S:
        i, r = min(((i, r) for i in range(len(S)) for r in (0, 1)), key=lambda x: D(at, S[x[0]][-x[1]])); s = S.pop(i); s = s[::-1] if r else s; out += s; at = out[-1]
    assert D(out[0], P[a]) < 400 and D(out[-1], P[b]) < 400, (a, b, round(D(out[0], P[a])), round(D(out[-1], P[b]))); return out
def arc(a, b, k): # the shorter way round a ring
    R = way(k)[0][:-1]; i, j = (min(range(len(R)), key=lambda n: D(R[n], P[x])) for x in (a, b)); n = len(R); X = [R[(i + t) % n] for t in range((j - i) % n + 1)]; Y = [R[(i - t) % n] for t in range((i - j) % n + 1)]
    L = lambda p: sum(D(u, v) for u, v in zip(p, p[1:])); r = min(X, Y, key=L); assert D(r[0], P[a]) < 500 and D(r[-1], P[b]) < 500, (a, b, D(r[0], P[a]), D(r[-1], P[b])); return r
t = lambda s: int(s[:2])*3600 + int(s[3:5])*60
def every(a, b, day, eve, change='20:00'): # first boat, last boat, minutes between them by day and in the evening
    x, z, out = t(a), t(b) + (86400 if t(b) < t(a) else 0), []
    while x <= z: out.append(x); x += (day if x < t(change) else eve)*60
    return out
KB = ['07:10', '08:25', '09:25', '10:30', '11:30', '12:25', '14:25', '16:55', '18:00', '19:25', '20:05', '22:05', '23:55']; BO = ['07:05', '07:45', '09:25', '11:00', '12:55', '15:10', '17:55', '18:35', '20:00', '21:45']; OB = ['06:20', '07:25', '08:00', '08:50', '09:35', '11:05', '12:20', '13:05', '14:05', '15:20', '16:15', '17:25', '18:15', '19:20', '20:35', '21:50']
L = [ # name, colour, stops, minutes from the first stop, lane, boats out, boats back, minutes between boats (shown on the card)
 ('Kadıköy – Karaköy – Eminönü', '#1F9BCF', ['Kadıköy', 'Karaköy', 'Eminönü'], [0, 20, 26], lane('Kadıköy', 'Eminönü', 'kk', 'ke'), every('06:10', '01:00', 20, 30), every('06:30', '00:55', 20, 30), 20),
 ('Üsküdar – Eminönü', '#2BB3A3', ['Üsküdar', 'Eminönü'], [0, 18], lane('Üsküdar', 'Eminönü', 'ue'), every('06:25', '22:00', 20, 30), every('06:40', '22:30', 20, 30), 20),
 ('Kadıköy – Beşiktaş', '#5B8DEF', ['Kadıköy', 'Beşiktaş'], [0, 25], lane('Kadıköy', 'Beşiktaş', 'kb'), every('06:45', '23:15', 30, 30), every('07:15', '23:45', 30, 30), 30),
 ('Kadıköy – Kabataş', '#7A9CC6', ['Kadıköy', 'Kabataş'], [0, 20], lane('Kadıköy', 'Kabataş', 'kt'), every('07:10', '20:40', 30, 30), every('07:40', '21:10', 30, 30), 30),
 ('Üsküdar – Eyüpsultan', '#4FB286', ['Üsküdar', 'Eyüpsultan'], [0, 55], lane('Üsküdar', 'Eyüpsultan', 'uy'), every('07:30', '19:45', 60, 60), every('07:30', '19:45', 60, 60), 60),
 ('Kadıköy – Adalar', '#3C7FB1', ['Kadıköy', 'Kınalıada', 'Burgazada', 'Heybeliada', 'Büyükada'], [0, 35, 50, 65, 80], lane('Kadıköy', 'Büyükada', 'ki', 'ad'), [t(x) for x in KB], [t(x) for x in ('15:15', '16:15', '17:15')], 80),
 ('Bostancı – Büyükada', '#6AA5D8', ['Bostancı', 'Büyükada'], [0, 35], arc('Bostancı', 'Büyükada', 'ring'), [t(x) for x in BO], [t(x) for x in OB], 80),
 ('İstinye – Çubuklu', '#8FA7BF', ['İstinye', 'Çubuklu'], [0, 15], lane('İstinye', 'Çubuklu', 'ic'), every('07:15', '21:00', 16, 16), every('07:15', '21:00', 16, 16), 16)]
lines, pats, day, on = [], [], [], {}
for nm, col, st, mn, pts, out, back, e in L:
    pts = [list(p) for i, p in enumerate(pts) if not i or p != pts[i-1]]; lines.append({'name': nm, 'kind': 'ferry', 'col': col, 'pts': pts}); km = sum(D(a, b) for a, b in zip(pts, pts[1:]))/1000
    print(nm, round(km, 1), 'km,', round(km/mn[-1]*60), 'km/h,', len(out), '+', len(back), 'boats')
    at = [min(pts, key=lambda p: D(p, P[s])) for s in st]
    for s, p in zip(st, at): on.setdefault(s, [p, []])[1].append([nm, col, 'ferry'])
    for S, A, M, T in ((st, at, mn, out), (st[::-1], at[::-1], [mn[-1] - m for m in mn[::-1]], back)):
        pats.append({'line': nm, 'col': col, 'kind': 'ferry', 'op': 'Şehir Hatları', 'stops': A, 'off': [m*60 for m in M], 'dest': S[-1], 'e': e}); day += [[len(pats) - 1, x] for x in T]
days = {f'202612{14 + i}': 0 for i in range(7)}
d = {'lines': lines, 'stations': [['ihf:' + str(i), n, *p, l] for i, (n, (p, l)) in enumerate(on.items())], 'op': 'Şehir Hatları', 'sched': {'patterns': pats, 'days': days, 'lists': [sorted(day)], 'tz': 'Europe/Istanbul'}}
json.dump(d, open(os.path.join(H, 'boats-istanbul.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
IX = os.path.join(H, 'fr-index.json'); ix = [x for x in json.load(open(IX, encoding='utf-8')) if x['id'] != 'boats-istanbul'] + [{'id': 'boats-istanbul', 'name': 'Istanbul', 'box': [40.75, 28.85, 41.2, 29.25], 'url': 'cities/boats-istanbul.json'}]
json.dump(ix, open(IX, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0); print(os.path.getsize(os.path.join(H, 'boats-istanbul.json'))//1024, 'KB')
