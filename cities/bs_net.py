# The streets the buses of cities/bs-*.json run along, as the rest of the world's bus maps: cities/busnet/<lat10>_<lon10>.json,
# each street once however many routes use it. Only where every bus has its road shape (Mumbai's, Chennai's… have none), and
# only what a tile hasn't got yet. Run after bus_cities.py.
#   python cities/bs_net.py [city …]
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, json, glob, math, collections
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from bus_bake import enc, b36; N = os.path.join(H, 'busnet'); IX = os.path.join(H, 'fr-index.json')
def dec(s):
    out, i, la, lo = [], 0, 0, 0
    while i < len(s):
        for k in (0, 1):
            sh = r = 0
            while True:
                b = ord(s[i]) - 63; i += 1; r |= (b & 31) << sh; sh += 5
                if b < 32: break
            d = ~(r >> 1) if r & 1 else r >> 1
            if k: lo += d
            else: la += d
        out.append((la/1e5, lo/1e5))
    return out
def rdp(P, tol):
    if len(P) < 3: return P
    keep = [False]*len(P); keep[0] = keep[-1] = True; st = [(0, len(P) - 1)]
    while st:
        a, b = st.pop(); ax, ay = P[a]; dx, dy = P[b][0]-ax, P[b][1]-ay; L = math.hypot(dx, dy); best, bi = tol, -1
        for i in range(a + 1, b):
            px, py = P[i][0]-ax, P[i][1]-ay; d = abs(px*dy - py*dx)/L if L else math.hypot(px, py)
            if d > best: best, bi = d, i
        if bi > 0: keep[bi] = True; st += [(a, bi), (bi, b)]
    return [p for p, f in zip(P, keep) if f]
if __name__ != '__main__': raise SystemExit
done = []
for f in sorted(glob.glob(os.path.join(H, 'bs-*.json'))):
    k = os.path.basename(f)[3:-5]
    if len(sys.argv) > 1 and k not in sys.argv[1:]: continue
    d = json.load(open(f, encoding='utf-8')); S = d['sched']; P = [p for p in S['patterns'] if p['kind'] == 'bus']; sh = [S['shapes'][p['sh']] for p in P if 'sh' in p]; W = S.get('ways') or {}; seqs = {tuple(p['s']) for p in P if 'sh' not in p} if W else set()
    for q in seqs: # (the streets between the stops, road_ways.py: each route's pieces joined, apart where one is missing)
        cur = []
        for a, b in zip(q, q[1:]):
            w = W.get(b36(a) + '_' + b36(b))
            if w: cur += dec(w)
            elif cur: sh.append(enc(cur)); cur = []
        if len(cur) > 1: sh.append(enc(cur))
    if not P or not W and len(sh) < 0.8*len(P): print(k, 'no road shapes'); continue
    la0 = sorted(s[2] for s in d['stations'])[len(d['stations'])//2]; kx = 111320*math.cos(math.radians(la0)); R = 14.0; G = collections.defaultdict(list); cell = lambda x, y: (int(x//25), int(y//25))
    def add(a, b): # a drawn piece, in every cell it passes
        n = max(1, int(math.hypot(b[0]-a[0], b[1]-a[1])/12))
        for c in {cell(a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n) for i in range(n + 1)}: G[c].append((a, b))
    def near(x, y, ux, uy): # on a street drawn already, and along it (not only crossing it)
        cx, cy = cell(x, y)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for a, b in G.get((cx + i, cy + j), ()):
                    dx, dy = b[0]-a[0], b[1]-a[1]; L2 = dx*dx + dy*dy
                    if not L2: continue
                    t = max(0, min(1, ((x-a[0])*dx + (y-a[1])*dy)/L2))
                    if math.hypot(a[0] + dx*t - x, a[1] + dy*t - y) < R and abs(dx*ux + dy*uy) > 0.8*math.sqrt(L2): return True
        return False
    tiles = collections.defaultdict(list); had = {}
    def old(x, y): # what another city's map drew here before
        t = (math.floor(y/111320*10), math.floor(x/kx*10))
        if t in had: return
        p = os.path.join(N, f'{t[0]}_{t[1]}.json'); had[t] = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else []
        for L in had[t]:
            q = [(b*kx, a*111320) for a, b in L]
            for u, v in zip(q, q[1:]): add(u, v)
    km = 0
    for s in sorted(set(sh), key=len, reverse=True):
        p = [(b*kx, a*111320) for a, b in dec(s)]; q = []
        for u, v in zip(p, p[1:]):
            L = math.hypot(v[0]-u[0], v[1]-u[1]); n = max(1, int(L/15))
            if L: q += [(u[0] + (v[0]-u[0])*i/n, u[1] + (v[1]-u[1])*i/n, (v[0]-u[0])/L, (v[1]-u[1])/L) for i in range(n)]
        if not q: continue
        q.append((*p[-1], q[-1][2], q[-1][3]))
        for x in q[::40]: old(x[0], x[1])
        F = [not near(*x) for x in q]; i = 0; new = []
        while i < len(q):
            if not F[i]: i += 1; continue
            j = i
            while j + 1 < len(q) and (F[j+1] or any(F[j+1:j+4])): j += 1
            if j - i >= 3: new.append([x[:2] for x in q[max(0, i-1):j+2]])
            i = j + 1
        for r in new:
            r = rdp(r, 4.0)
            for a, b in zip(r, r[1:]): add(a, b); km += math.hypot(b[0]-a[0], b[1]-a[1])/1000
            cur, ct = [r[0]], None # cut into its tiles, a point shared at each edge
            for a, b in zip(r, r[1:]):
                t = (math.floor((a[1]+b[1])/2/111320*10), math.floor((a[0]+b[0])/2/kx*10))
                if ct is not None and t != ct: tiles[ct].append(cur); cur = [a]
                ct = t; cur.append(b)
            tiles[ct].append(cur)
    size = 0
    for t, L in tiles.items():
        p = os.path.join(N, f'{t[0]}_{t[1]}.json'); o = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else []
        txt = json.dumps(o + [[[round(y/111320, 5), round(x/kx, 5)] for x, y in l] for l in L], separators=(',', ':')); open(p, 'w', encoding='utf-8').write(txt); size += len(txt)
    print(k, round(km), 'km of streets in', len(tiles), 'tiles,', size//1024, 'KB', flush=True); done.append(k)
ix = json.load(open(IX, encoding='utf-8'))
for e in ix:
    if e['id'].startswith('bs-') and e['id'][3:] in done: e['bus'] = ['#4E6E9E', '#97A6BF']
json.dump(ix, open(IX, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
