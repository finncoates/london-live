# A line run from its OpenStreetMap route relations, at the frequency its operator states, where no timetable is open:
# Nottingham's trams and Dakar's new railway (TER). Marked as estimates, like world_estimate.py's.
#   python cities/rel_lines.py   -> cities/nottingham.json (sched and lines), cities/xw-dakar.json and its fr-index.json entry
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, json, math, heapq, collections
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'world')
D = lambda p, q: math.hypot((p[0]-q[0])*111320, (p[1]-q[1])*111320*math.cos(math.radians(p[0])))
def ql(name, q):
    f = os.path.join(B, name)
    if not os.path.exists(f):
        sys.path.insert(0, H); from qlever import q as ask
        r = ask(q); assert r and r.count('\n') > 3, r; open(f, 'w', encoding='utf-8').write(r)
    return open(f, encoding='utf-8').read().split('\n')[1:]
def rails(ids, name, gap=70): # ways of these relations -> graph; stops (name, point)
    v = ' '.join('osmrel:' + i for i in ids); G = collections.defaultdict(dict); ends = []; st = {}
    for l in ql(name + '_ways.tsv', 'SELECT DISTINCT ?m ?w WHERE { VALUES ?r { ' + v + ' } ?r osmrel:member ?b . ?b osmrel:member_id ?m . ?m osmkey:railway ?k . ?m geo:hasGeometry/geo:asWKT ?w . FILTER(?k = "rail" || ?k = "tram" || ?k = "light_rail") }'):
        for w in re.findall(r'LINESTRING\(([^)]+)\)', l):
            p = [(round(float(y), 6), round(float(x), 6)) for x, y in (c.split() for c in w.split(','))]; ends += [p[0], p[-1]]
            for a, b in zip(p, p[1:]):
                if a != b: G[a][b] = G[b][a] = D(a, b)
    for l in ql(name + '_stops.tsv', 'SELECT DISTINCT ?n ?w WHERE { VALUES ?r { ' + v + ' } ?r osmrel:member ?b . ?b osmrel:member_id ?m . ?m osmkey:name ?n . ?m geo:hasGeometry/geo:asWKT ?w . FILTER(REGEX(STR(?m), "node")) }'):
        m = re.search(r'POINT\(([-\d.]+) ([-\d.]+)\)', l)
        if m: st.setdefault(re.sub(r'^"|"(@\w+)?$', '', l.split('\t')[0]), (float(m[2]), float(m[1])))
    for e in set(ends): # loose ends joined to what they stop short of
        for a in [a for a in list(G) if a != e and abs(a[0]-e[0]) < gap/8e4 and abs(a[1]-e[1]) < gap/5e4 and D(a, e) < gap]: G[a][e] = G[e][a] = min(3*D(a, e) + 1, G[a].get(e, 9e9))
    return G, st
def way(G, a, b):
    S, T = (min(G, key=lambda n: D(n, p)) for p in (a, b)); d = {S: 0}; pr = {}; h = [(0, S)]
    while h:
        c, u = heapq.heappop(h)
        if u == T: break
        if c > d[u]: continue
        for v, w in G[u].items():
            if c + w < d.get(v, 9e9): d[v] = c + w; pr[v] = u; heapq.heappush(h, (c + w, v))
    assert T in d, (a, b); p = [T]
    while p[-1] != S: p.append(pr[p[-1]])
    return p[::-1]
def bridge(G, a, b): # a break in the mapped track: the nearest pair of points reachable from either side, joined
    def reach(p, r):
        S = min(G, key=lambda n: D(n, p)); d = {S: 0}; h = [(0, S)]
        while h:
            c, u = heapq.heappop(h)
            if c > d[u]: continue
            for v, w in G[u].items():
                if c + w < r and c + w < d.get(v, 9e9): d[v] = c + w; heapq.heappush(h, (c + w, v))
        return d
    r = 1.2*D(a, b); A, B = reach(a, r), reach(b, r); x, y = min(((x, y) for x in A for y in B), key=lambda q: A[q[0]] + B[q[1]] + 3*D(*q)); G[x][y] = G[y][x] = D(x, y); print('  joined a gap of', round(D(x, y)), 'm')
def thin(p): # points within 2 m of the straight line between their neighbours left out
    if len(p) < 3: return p
    k = math.cos(math.radians(p[0][0])); a, b = p[0], p[-1]; dx, dy = (b[1]-a[1])*k, b[0]-a[0]; L = math.hypot(dx, dy) or 1e-12
    i, m = max(((i, abs(dx*(q[0]-a[0]) - dy*(q[1]-a[1])*k)/L*111320) for i, q in enumerate(p[1:-1], 1)), key=lambda x: x[1])
    return [a, b] if m < 2 else thin(p[:i+1])[:-1] + thin(p[i:])
def build(G, ST, name, kind, col, stops, v, dwell, runs): # runs: [(first stop, last stop, first hour, last hour, (peak, day, evening) minutes, start offset)]
    P = []; cum = [0]; pts = []
    for a, b in zip(stops, stops[1:]):
        w = way(G, ST[a], ST[b]); k = sum(D(x, y) for x, y in zip(w, w[1:])); k > 1.25*D(ST[a], ST[b]) + 100 and print('  long:', a, b, round(k), 'for', round(D(ST[a], ST[b])))
        if k > 3*D(ST[a], ST[b]) + 500: bridge(G, ST[a], ST[b]); w = way(G, ST[a], ST[b])
        pts += w if not pts else w[1:]; cum.append(cum[-1] + sum(D(x, y) for x, y in zip(w, w[1:])))
    at = [min(pts, key=lambda p: D(p, ST[s])) for s in stops]; pat, o = [], []
    for a, b, h0, h1, hw, ph in runs:
        i, j = stops.index(a), stops.index(b); seq = list(range(i, j + 1)) if j > i else list(range(i, j - 1, -1)); off = [0]
        for x, y in zip(seq, seq[1:]): off.append(off[-1] + round(abs(cum[y] - cum[x])/v) + dwell)
        t = h0*3600 + ph*60; T = []
        while t <= h1*3600: T.append(int(t)); h = t/3600; t += 60*(hw[0] if 7 <= h < 9.5 or 16 <= h < 18.5 else hw[2] if h >= 20 or h < 7 else hw[1])
        pat.append({'line': name, 'col': col, 'kind': kind, 'stops': [[round(q, 5) for q in at[n]] for n in seq], 'off': off, 'dest': stops[seq[-1]], 'e': hw[1]}); o.append(T)
        print(name, a, '-', b, round(abs(cum[j]-cum[i])/1000, 1), 'km', round(off[-1]/60), 'min', len(T), 'a day')
    return [list(p) for p in thin(pts)], pat, o, at
def sched(parts, tz): # several lines' patterns into one timetable, the same every day
    pat = [p for x in parts for p in x[0]]; T = [t for x in parts for t in x[1]]
    return {'patterns': pat, 'days': {f'202612{14 + i}': 0 for i in range(7)}, 'lists': [sorted([i, t] for i, L in enumerate(T) for t in L)], 'tz': tz}
# Nottingham: every 10 minutes by day and 15 early and late on each line, 30 November 2026 to 31 January 2027 (thetram.net)
f = os.path.join(H, 'nottingham.json'); d = json.load(open(f, encoding='utf-8')); G = collections.defaultdict(dict); ends = []
G, _ = rails(['170076', '1984324', '1984359'] , 'net')
for l in d['lines']: # (and the tracks on file: line 2 to Clifton)
    for a, b in zip(l['pts'], l['pts'][1:]):
        a, b = tuple(a), tuple(b)
        if a != b: G[a][b] = G[b][a] = min(D(a, b)*1.05, G[a].get(b, 9e9))
N = list(G)
for a in N:
    if len(G[a]) < 2:
        b = min((b for b in N if b != a and b not in G[a]), key=lambda b: D(a, b))
        if D(a, b) < 120: G[a][b] = G[b][a] = 2*D(a, b) + 1
ST = {s[1]: (s[2], s[3]) for s in d['stations']}; ST['Highbury Vale'] = ST.get('Highbury Vale') or ST['Highbury Vale A']
core = ['Highbury Vale', 'David Lane', 'Basford', 'Wilkinson Street', 'Radford Road', 'Hyson Green Market', 'The Forest', 'High School', 'Nottingham Trent University', 'Royal Centre', 'Old Market Square', 'Lace Market', 'Nottingham Station']
L1 = ['Hucknall', "Butler's Hill", 'Moor Bridge', 'Bulwell Forest', 'Bulwell'] + core + ['Meadows Way West', 'NG2', 'Gregory Street', 'Queens Medical Centre', 'University of Nottingham', 'University Boulevard', 'Middle Street', 'Beeston Centre', 'Chilwell Road', 'High Road - Central College', 'Cator Lane', 'Bramcote Lane', 'Eskdale Drive', 'Inham Road', 'Toton Lane']
L2 = ['Phoenix Park', 'Cinderhill'] + core + ['Queens Walk', 'Meadows Embankment', 'Wilford Village', 'Wilford Lane', 'Compton Acres', 'Ruddington Lane', 'Southchurch Drive North', 'Rivergreen', 'Clifton Centre', 'Holy Trinity', 'Summerwood Lane', 'Clifton South']
W = (10, 10, 15); A = build(G, ST, '1', 'tram', '#00843D', L1, 8.5, 25, [(L1[0], L1[-1], 6, 23.5, W, 0), (L1[-1], L1[0], 6, 23.5, W, 4)]); C = build(G, ST, '2', 'tram', '#7B2D8B', L2, 8.5, 25, [(L2[0], L2[-1], 6, 23.5, W, 5), (L2[-1], L2[0], 6, 23.5, W, 9)])
d['lines'] = [{'name': '1', 'kind': 'tram', 'col': '#00843D', 'pts': A[0]}, {'name': '2', 'kind': 'tram', 'col': '#7B2D8B', 'pts': C[0]}]
for s in d['stations']:
    n = re.sub(r' [AB]$', '', s[1]); s[4] = [x for x, L in ((['1', '#00843D', 'tram'], L1), (['2', '#7B2D8B', 'tram'], L2)) if n in L]
d['sched'] = sched([A[1:3], C[1:3]], 'Europe/London'); json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
# Dakar: a train every 8 minutes to Diamniadio, one in three on to the airport (since 28 September 2026)
G, ST = rails(['13645077', '13645076'], 'ter', 700); L = ['Dakar', 'Colobane', 'Hann', 'Dalifort', 'Baux Maraîchers', 'Pikine', 'Thiaroye', 'Yeumbeul', 'Mbao', 'PNR', 'Rufisque', 'Bargny', 'Diamniadio', 'AIBD']
W, X = (8, 8, 12), (24, 24, 24); col = '#8A5A3C'; A = build(G, ST, 'TER', 'train', col, L, 19, 35, [('Dakar', 'Diamniadio', 6, 22, W, 0), ('Diamniadio', 'Dakar', 6, 22, W, 3), ('Diamniadio', 'AIBD', 6.7, 22, X, 6), ('AIBD', 'Diamniadio', 6, 22, X, 2)])
json.dump({'lines': [{'name': 'TER', 'kind': 'train', 'col': col, 'pts': A[0]}], 'stations': [['ter:' + re.sub(r'\W+', '-', n.lower()), {'AIBD': 'Blaise Diagne Airport (AIBD)'}.get(n, n), *[round(q, 5) for q in p], [['TER', col, 'train']]] for n, p in zip(L, A[3])], 'op': 'TER Dakar', 'sched': sched([A[1:3]], 'Africa/Dakar')}, open(os.path.join(H, 'sn-dakar.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
IX = os.path.join(H, 'fr-index.json'); Q = A[0]; ix = [x for x in json.load(open(IX, encoding='utf-8')) if x['id'] != 'dakar'] + [{'id': 'dakar', 'name': 'Dakar', 'box': [round(min(p[0] for p in Q) - .1, 3), round(min(p[1] for p in Q) - .1, 3), round(max(p[0] for p in Q) + .1, 3), round(max(p[1] for p in Q) + .1, 3)], 'url': 'cities/sn-dakar.json', 'ctr': [14.693, -17.447]}]
json.dump(ix, open(IX, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)
