# Whoosh, the high-speed line from Jakarta to Bandung: its 62 trains a day by the Transport Ministry's timetable decree (KP-DJKA 2/2025).
#   python cities/whoosh.py DIR [--fetch]      DIR: KAIStream's public/data (github.com/kaivyy/KAIStream, MIT, (c) 2026 Kaivy, KAIStream Contributors; its track is OpenStreetMap's)
# Only its Whoosh trains: the rest of its timetable comes by way of AluRail, "all rights reserved". -> cities/xw-whoosh.json and its entry in fr-index.json
import sys, os, json, collections, datetime, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); D = sys.argv[1]; J = lambda f: json.load(open(os.path.join(D, f + '.json'), encoding='utf-8'))
if '--fetch' in sys.argv:
    for f in ('timetable', 'stations', 'routes'): open(os.path.join(D, f + '.json'), 'wb').write(urllib.request.urlopen(urllib.request.Request(f'https://raw.githubusercontent.com/kaivyy/KAIStream/HEAD/public/data/{f}.json', headers={'User-Agent': 'london-live-map/1.0'}), timeout=120).read())
NAME = {'HLM': 'Halim', 'KRW': 'Karawang', 'PDL': 'Padalarang', 'TGLR': 'Tegalluar Summarecon'}; COL = '#D71920'; K = ['Whoosh', COL, 'train']
at = {s['code']: (round(s['lat'], 5), round(s['lon'], 5)) for s in J('stations') if s['code'] in NAME}; T = [t for t in J('timetable') if t['category'] == 'highspeed']; R = {r['id']: r['coords'] for r in J('routes')}
P = collections.defaultdict(list)
for t in T:
    s = t['stops']; t0 = s[0]['depSec']; P[tuple(x['stationCode'] for x in s), tuple((x['depSec'] if x['depSec'] is not None else x['arrSec']) - t0 for x in s)].append(t0)
def b36(x): return '0' if x == 0 else (b36(x//36) if x >= 36 else '') + '0123456789abcdefghijklmnopqrstuvwxyz'[x % 36]
pats = []; o = {}
for (st, off), V in P.items():
    V.sort(); o[str(len(pats))] = ','.join(b36(a - b) for a, b in zip(V, [0] + V)); pats.append({'line': 'Whoosh', 'col': COL, 'kind': 'train', 'stops': [list(at[c]) for c in st], 'off': list(off), 'dest': NAME[st[-1]]})
lines = [{'name': 'Whoosh', 'kind': 'train', 'col': COL, 'pts': [[round(b, 6), round(a, 6)] for a, b in R[i]]} for i in sorted({t['shapeId'] for t in T})]; day = datetime.date.today()
json.dump({'lines': lines, 'stations': [['wh' + c, NAME[c], *at[c], [K]] for c in NAME], 'op': 'KCIC', 'sched': {'patterns': pats, 'days': {(day + datetime.timedelta(days=k)).strftime('%Y%m%d'): 0 for k in range(7)}, 'listsD': [o], 'tz': 'Asia/Jakarta'}}, open(os.path.join(H, 'xw-whoosh.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
Q = [q for l in lines for q in l['pts']]; e = {'id': 'xw-whoosh', 'name': 'Karawang', 'box': [round(min(q[0] for q in Q) - 0.04, 3), round(min(q[1] for q in Q) - 0.05, 3), round(max(q[0] for q in Q) + 0.04, 3), round(max(q[1] for q in Q) + 0.05, 3)], 'url': 'cities/xw-whoosh.json', 'ctr': [-6.365, 107.25]}
f = os.path.join(H, 'fr-index.json'); ix = [x for x in json.load(open(f, encoding='utf-8')) if x.get('id') != e['id']] + [e]; open(f, 'w', encoding='utf-8', newline='').write(json.dumps(ix, ensure_ascii=False, indent=0)); print(len(T), 'trains', len(pats), 'patterns', e['box'], at)
