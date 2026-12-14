# The second catalogue's live feeds that need no key and aren't on the map: which send vehicles now, where, and may a browser read them?
#   python cities/rt_atlas.py   (run by day in Europe and again in the American afternoon: adds up)   -> cities/.build/world/rt_atlas.json
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, json, time, urllib.request, collections, concurrent.futures as F
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from gtfsrt import vehicles
B = os.path.join(H, '.build', 'world'); OUT = os.path.join(B, 'rt_atlas.json'); D = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
N = [x for x in json.load(open(os.path.join(H, '.build', 'rev21', 'rt.json'), encoding='utf-8')) if not re.search(r'[?&](api[_-]?key|key|token|access_token|app_id|subscription-key|apikey)=', x[1], re.I)]
def one(x):
    i, u, ops, f = x
    if D.get(i, {}).get('n'): return i, D[i]
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'london-live-map/1.0', 'Origin': 'https://finncoates.github.io'}), timeout=25); b = r.read(20_000_000); t, v = vehicles(b); now = time.time()
        ok = [q for q in v if abs(now - (q['t'] or t)) < 900 and (q['lat'] or q['lon'])]; la = sorted(q['lat'] for q in ok); lo = sorted(q['lon'] for q in ok); m = len(ok)//2
        return i, {'n': len(ok), 'all': len(v), 'at': [round(la[m], 2), round(lo[m], 2)] if ok else None, 'cors': r.headers.get('Access-Control-Allow-Origin'), 'trip': sum(bool(q['trip']) for q in ok), 'u': u, 'op': ops[0][0] if ops else '', 'st': (ops[0][1] or [''])[0] if ops else ''}
    except Exception as e: return i, {'n': 0, 'err': str(e)[:60], 'u': u}
with F.ThreadPoolExecutor(10) as P:
    for i, d in P.map(one, N): D[i] = d
json.dump(D, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False); W = [(i, d) for i, d in D.items() if d['n']]
print(len(N), 'asked;', len(W), 'sending,', sum(bool(d['cors']) for _, d in W), 'readable by browsers;', collections.Counter(d.get('err', 'no vehicles')[:30] for d in D.values() if not d['n']).most_common(6))
for i, d in sorted(W, key=lambda a: -a[1]['n'])[:130]: print(i[:44], '|', (d['op'] or '')[:34], '|', d['n'], 'trips', d['trip'], d['at'], 'CORS' if d['cors'] else '', '|', d['u'][:70])
