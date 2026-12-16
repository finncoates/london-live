# Where a surveyed or published route line jumps straight across the blocks (the surveyor's GPS lost for a while: Kampala's minibuses over Mulago
# hill), that piece put on the streets: OpenStreetMap's roads about it are read from Overpass, and a straight piece of over 250 m that is
# mostly off every road is replaced by the way round between its ends. Stops keep their place on the line.
#   python -I cities/road_gaps.py <city> …      then bs_net.py <city>, pack.py          (not needed for lines made from OpenStreetMap)
import sys, os; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.stdout.reconfigure(encoding='utf-8')
import json, math
from bus_bake import enc, rdp; from road_ways import K, Net, osm
def dec(s):
    o = []; v = [0, 0]; i = k = 0
    while i < len(s):
        r = h = 0
        while True:
            b = ord(s[i]) - 63; i += 1; r |= (b & 31) << h; h += 5
            if b < 32: break
        v[k] += ~(r >> 1) if r & 1 else r >> 1
        if k: o.append((v[0]/1e5, v[1]/1e5))
        k ^= 1
    return o
def city(key):
    F = os.path.join(H, f'bs-{key}.json'); d = json.load(open(F, encoding='utf-8')); S = d['sched']; X = [dec(s) for s in S['shapes']]; kx = K*math.cos(math.radians(X[0][0][0])); m = lambda a, b: math.hypot((a[0]-b[0])*K, (a[1]-b[1])*kx)
    segs = {(tuple(a), tuple(b)) for L in X for a, b in zip(L, L[1:]) if 250 < m(a, b) < 8000}
    if not segs: print(key, 'no long pieces'); return
    N = Net(osm(key, list(segs)), kx); new = {}; off_ = far = 0; near = lambda p: (lambda o: o[0][0] if o else 999)(N.spots(p[1]*kx, p[0]*K, 1))
    for a, b in segs:
        L = m(a, b); n = int(L//25); o = sum(near((a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n)) > 25 for i in range(1, n))
        if o < .4*(n - 1): continue
        off_ += 1; best = None; B = N.spots(b[1]*kx, b[0]*K, 4)
        for s in N.spots(a[1]*kx, a[0]*K, 4):
            if s[0] > 60: continue
            for t, w in zip(B, N.ways(s, B, 3*L + 1500)):
                if w and t[0] <= 60 and (best is None or w[0] + 4*(s[0] + t[0]) < best[0]): best = (w[0] + 4*(s[0] + t[0]), s, t, w[1])
        if best: P = N.line(best[1], best[2], best[3]); W = sum(math.hypot(p[0]-q[0], p[1]-q[1]) for p, q in zip(P, P[1:]))
        if not best or W > 1.8*L + 300: far += 1; continue
        new[a, b] = [(y/K, x/kx) for x, y in rdp([p for i, p in enumerate(P) if not i or p != P[i-1]], 5.0)]
    ch = set()
    for k, L in enumerate(X):
        o = [L[0]]; at = [0]
        for a, b in zip(L, L[1:]): o += new.get((tuple(a), tuple(b)), []); ch |= {k} if (tuple(a), tuple(b)) in new else set(); o.append(b); at.append(len(o) - 1)
        if k in ch:
            S['shapes'][k] = enc(o)
            for p in S['patterns']:
                if p.get('sh') == k: p['si'] = [at[i] for i in p['si']]
    if new: json.dump(d, open(F, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
    print(key, len(segs), 'long pieces,', off_, 'off the roads:', len(new), 'put on them,', far, 'left (no way that makes sense);', len(ch), 'of', len(X), 'lines mended', flush=True)
for k in sys.argv[1:]: city(k)
