# Myanmar's trains: Yangon's circular railway and the lines to Mandalay, Pyay, Bagan, Mawlamyine, Pathein and others, by Myanma Railways' timetable.
#   python cities/myanmar_rail.py DIR      DIR: route.json, station.json, train.json (github.com/shinkhantmaung/myanmar-railway-transit-data json/*-data-by-id.json, CC BY-SA 4.0,
#   the Ministry's timetable as of January 2024), rail.tsv and sta.tsv (OpenStreetMap's tracks and stations, by QLever)      -> cities/xw-myanmar.json and its entry in fr-index.json
# A stop whose place nobody has recorded is left out (the train passes it at the right time all the same). Left out too: the Sittwe shuttles (war), the Gokteik viaduct's train, one that runs every fifth day.
import sys, os, re, json, collections, datetime, unicodedata, difflib; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rails import Rails, km, rdp
H = os.path.dirname(os.path.abspath(__file__)); D = sys.argv[1]; J = lambda f: json.load(open(f'{D}/{f}.json', encoding='utf-8')); R = Rails(D + '/rail.tsv'); COL = '#1F6FB5'; CIRC = '#E2231A'
my = lambda t: re.sub(r'[\s\u200b]|ဘူတာ?ာ?ကြီး|ဘူတာာ?|ြို့ပတ်', '', unicodedata.normalize('NFC', t or '')).replace('ဥ်', 'ဉ်').replace('့်', '့်').replace('့်', '့်')
en = lambda t: re.sub(r'[^a-z]', '', re.sub(r'\b(?:railway|station|statio|train|halt)\b', '', (t or '').lower()))
O = collections.defaultdict(list)
for l in open(D + '/sta.tsv', encoding='utf-8').read().split('\n'):
    c = [x.strip('"') for x in l.split('\t')]; m = re.search(r'(-?[\d.]+) (-?[\d.]+)', c[1]) if len(c) > 3 else None
    if not m: continue
    p = (float(m[2]), float(m[1]))
    for k in {('m', my(c[2])), ('e', en(c[2])), ('e', en(c[3]))}:
        if len(k[1]) > 2: O[k].append(p)
S = {}; NM = {}; ZH = {}; LIKE = {}
for s in J('station'):
    ZH[s['id']] = s['name_mm']
    NM[s['id']] = re.sub(r'\s+', ' ', re.sub(r'\bStatio\w*|\(.*?\)', '', s['name_en'] or '')).strip()
    S[s['id']] = [tuple(float(x) for x in s['lat_long'].split(','))] if s['lat_long'] else O.get(('m', my(s['name_mm']))) or O.get(('e', en(s['name_en']))) or []
S['101'] = [(19.848721, 96.196785)] # (Naypyidaw's, 'Napyitaw Central')
TOWN = {'Nay Pyi Taw': 'Naypyidaw', 'Mawlamyaing': 'Mawlamyine', 'Hlaw Kar': 'Hlawga', 'Taung Dwin Gyi': 'Taungdwingyi', 'Shwe Nyaung': 'Shwenyaung', 'Aung Lan': 'Aunglan', 'Kyauk Pa Daung': 'Kyaukpadaung', 'Sin Mi Zwe': 'Hsinmizwe'}; NM = {k: TOWN.get(v, v) for k, v in NM.items()}
DAYS = {'နေ့စဉ်': range(1, 8), 'ရက်ခြား': (1, 3, 5, 7), 'တနင်္ဂနွေနေ့': (7,), 'တနင်္လာနေ့': (1,), 'သောကြာနေ့': (5,), 'အင်္ဂါနေ့': (2,)}; by = collections.defaultdict(list)
for r in J('route'): by[r['trainId']].append(r)
t2 = lambda x: int(x.split(':')[0])*60 + int(x.split(':')[1]) if x and ':' in x else None
used = collections.OrderedDict(); P = []; HOP = {}; lost = set(); WAYS = []
for t in J('train'):
    note = t['note'].replace('််', '်'); no = t['name_en'].split('\n')[0]
    if note not in DAYS or no.startswith('P-') or no.split()[0] in ('131', '132'): print('left out:', no); continue
    s = []; add = 0; last = None
    for r in sorted(by[t['id']], key=lambda x: x['path_order']):
        x = t2(r['departure_time']); x = t2(r['arrival_time']) if x is None else x
        if x is None: continue
        x += add
        if last is not None and x < last - 1: add += 1440; x += 1440 # (past midnight)
        last = max(x, last or 0); s.append((r['stationId'], last))
    # each stop's place: of several of that name, the one on the way from the last
    q = []; 
    for k, (i, x) in enumerate(s):
        C = S[i]
        if not C: # (spelt another way: the likest name of a station that lies between the stops before and after)
            a = q[-1][2] if q else None; b = next((S[j][0] for j, _ in s[k+1:] if S[j]), None)
            if a and b:
                key = (my(ZH[i]), en(NM[i])); best = max(((max(difflib.SequenceMatcher(None, key[0 if n[0] == 'm' else 1], n[1]).ratio(), 0), p) for n, ps in O.items() for p in ps if km(a, p) + km(p, b) < 1.2*km(a, b) + 4), default=(0, None))
                if best[0] >= 0.74: C = S[i] = [best[1]]; LIKE[NM[i]] = round(best[0], 2)
        if not C: lost.add(NM[i]); continue
        prev = q[-1] if q else None; nxt = next((S[j][0] for j, _ in s[k+1:] if len(S[j]) == 1), None)
        p = min(C, key=lambda c: (km(prev[2], c) if prev else 0) + (km(nxt, c) if nxt else 0))
        if prev and km(prev[2], p)/max(1, x - prev[1]) > 1.6: lost.add(NM[i] + '?'); continue # (faster than 96 km/h: not that one)
        q.append((i, x, p))
    run = [q[0]] if q else []
    for b in q[1:]: # (on from the last stop reached: one that would take the train faster than 90 km/h over the rails is in the wrong place)
        a = run[-1]; k = (a[0], b[0]); h = HOP[k] if k in HOP else HOP.setdefault(k, R.hop(a[2], b[2])); n = sum(km(x, y) for x, y in zip(h, h[1:])) if h else None
        if n is None or n > 3 and n/max(1, b[1] - a[1]) > 1.5: print('   not reached:', no, NM[a[0]], '->', NM[b[0]], n and round(n), 'km', b[1] - a[1], 'min'); lost.add(NM[b[0]] + '?'); continue
        run.append(b)
    if len(run) < 2 or run[-1][0] != s[-1][0]: print('left out (no track):', no); continue
    circ = not no[0].isdigit(); ln = 'Circular' if circ else no.split()[0].split('-')[0]; col = CIRC if circ else COL; end = run[-1]
    stops = [HOP[a[0], b[0]][0] for a, b in zip(run, run[1:])] + [HOP[run[-2][0], run[-1][0]][-1]]
    off = [(x - run[0][1])*60 for _, x, _ in run]
    for i in range(1, len(off)): off[i] = max(off[i], off[i-1] + 20)
    for (i, _, _), p in zip(run, stops): e = used.setdefault(i, ['mm' + i, NM[i] or 'Station', round(p[0], 5), round(p[1], 5), []]); e[4].append([ln, col, 'train']) if not any(z[0] == ln for z in e[4]) else 0
    way = []
    for a, b in zip(run, run[1:]): way += HOP[a[0], b[0]][1 if way and way[-1] == HOP[a[0], b[0]][0] else 0:]
    WAYS.append((ln, way))
    dest = NM[end[0]]; dest = 'Circle, back to Yangon Central' if circ and run[0][0] == end[0] == '1' else dest; t0 = run[0][1]
    P.append(({'line': ln, 'col': col, 'kind': 'train', 'stops': [[round(a, 5), round(b, 5)] for a, b in stops], 'off': off, 'dest': dest}, {w: [(t0 % 1440)*60] for w in DAYS[note]}))
    print(no, NM[run[0][0]], '->', dest, len(run), 'of', len(by[t['id']]), 'stops', round(sum(km(a, b) for k in zip(run, run[1:]) for a, b in zip(HOP[k[0][0], k[1][0]], HOP[k[0][0], k[1][0]][1:]))), 'km', off[-1]//60, 'min')
L = []; seen = set(); edges = lambda w: [(x, y) if x < y else (y, x) for x, y in zip(w, w[1:])]
for ln, w in sorted(WAYS, key=lambda z: -len(z[1]) + (z[0] == 'Circular')*-1e6): # (each track once: a train's whole way, where most of three kilometres of it are not drawn yet)
    new = sum(km(x, y) for x, y in zip(w, w[1:]) if ((x, y) if x < y else (y, x)) not in seen)
    if new > 3: L.append((ln, w)); seen |= set(edges(w))
out = [{'name': n, 'kind': 'train', 'col': CIRC if n == 'Circular' else COL, 'pts': [[round(a, 6), round(b, 6)] for a, b in rdp(p, 6e-5)]} for n, p in L]
def b36(x): return '0' if x == 0 else (b36(x//36) if x >= 36 else '') + '0123456789abcdefghijklmnopqrstuvwxyz'[x % 36]
for s in used.values(): s[4].sort(key=lambda z: z[0] != 'Circular')
lists = []; day = {}
for k in range(7):
    x = datetime.date.today() + datetime.timedelta(days=k); o = {}
    for i, (p, Dy) in enumerate(P):
        t = sorted(Dy.get(x.isoweekday(), []))
        if t: o[str(i)] = ','.join(b36(a - b) for a, b in zip(t, [0] + t))
    if o not in lists: lists.append(o)
    day[x.strftime('%Y%m%d')] = lists.index(o)
F = os.path.join(H, 'xw-myanmar.json'); json.dump({'lines': out, 'stations': list(used.values()), 'op': 'Myanma Railways', 'sched': {'patterns': [p for p, _ in P], 'days': day, 'listsD': lists, 'tz': 'Asia/Yangon', 'note': 'timetable of January 2024'}}, open(F, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
Q = [q for l in out for q in l['pts']]; e = {'id': 'xw-myanmar', 'name': 'Myanmar', 'box': [round(min(q[0] for q in Q) - 0.04, 3), round(min(q[1] for q in Q) - 0.05, 3), round(max(q[0] for q in Q) + 0.04, 3), round(max(q[1] for q in Q) + 0.05, 3)], 'url': 'cities/xw-myanmar.json', 'ctr': [19.75, 96.1]}
f = os.path.join(H, 'fr-index.json'); ix = [x for x in json.load(open(f, encoding='utf-8')) if x.get('id') != e['id']] + [e]; open(f, 'w', encoding='utf-8', newline='').write(json.dumps(ix, ensure_ascii=False, indent=0))
y = os.path.join(H, 'xw-yangon.json'); d = json.load(open(y, encoding='utf-8')); gone = {'Circular', 'Insein - Hlaw Karr'}; d['lines'] = [l for l in d['lines'] if l['name'] not in gone]
for s in d['stations']: s[4] = [x for x in s[4] if x[0] not in gone]
d['stations'] = [s for s in d['stations'] if s[4]]; json.dump(d, open(y, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')) # (the circle is in the new file, with its trains)
print('by a like name:', LIKE); print(len(P), 'trains', len(used), 'stations', len(out), 'pieces of line', e['box'], os.path.getsize(F)//1024, 'KB; not placed:', len(lost), sorted(lost))
