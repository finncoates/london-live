# Railways a Japanese city file leaves out: OpenStreetMap often maps a line only as infrastructure (route=railway: the
# Keihan main line) or under a service the builder dropped, so its trains had no line to run on. Every train/railway/
# subway/light_rail/monorail relation in the box whose track the file does not already draw (over 40% of its length more
# than 40 m from any drawn line) is added, cut to the stretches not drawn yet, coloured as the timetable colours the
# trains along it (corridors file, keyed by colour) or else OSM's colour, named by its ref or short name.
#   python -I cities/jp_addmissing.py region.osm.pbf cities/jp-osaka.json corridors.json "S,W,N,E" [--dry]
import sys, os, re, json, math, collections, osmium; sys.stdout.reconfigure(encoding='utf-8')
pbf, F, CF = sys.argv[1], sys.argv[2], sys.argv[3]; S, W, N, E = [float(x) for x in sys.argv[4].split(',')]
J = json.load(open(F, encoding='utf-8')); C = json.load(open(CF, encoding='utf-8'))
D = lambda a, b: math.hypot((a[0]-b[0])*111320, (a[1]-b[1])*91000)
cell = lambda p: (int(p[0]*2700), int(p[1]*2250))  # ~40 m
def dens(P, step=20):
    out = []
    for a, b in zip(P, P[1:]):
        n = max(1, int(D(a, b)/step)); out += [(a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n) for i in range(n)]
    return out + [tuple(P[-1])] if P else []
have = set()
for l in J['lines']:
    for p in dens(l['pts']): have.add(cell(p))
near = lambda p: any((cell(p)[0]+x, cell(p)[1]+y) in have for x in (-1, 0, 1) for y in (-1, 0, 1))
CG = collections.defaultdict(collections.Counter)
for k, P in C['seg'].items():
    col = k.split('|')[0]
    if col != 'none' and len(P) >= 3:
        for p in dens(P, 30): CG[(int(p[0]*1100), int(p[1]*900))][col] += 1
SHORT = {'京阪本線': 'KH', '中之島線': 'KH', '鴨東線': 'KH', '石山坂本線': 'OT', '京津線': 'OT', '関西空港線': 'S', '関西本線': 'Q'}
KIND = {'train': 'train', 'railway': 'train', 'subway': 'metro', 'light_rail': 'tram', 'monorail': 'metro'}
rels = []
for r in osmium.FileProcessor(pbf, osmium.osm.RELATION).with_filter(osmium.filter.KeyFilter('route')):
    t = r.tags; rt = t.get('route')
    if rt not in KIND or t.get('type') != 'route' or t.get('usage') in ('freight', 'industrial') or '貨物' in t.get('name', '') or 'トンネル' in t.get('name', '') or '跡' in t.get('name', ''): continue
    if any(k.startswith(('disused', 'abandoned', 'construction', 'proposed')) for k in dict(t)): continue
    ways = [m.ref for m in r.members if m.type == 'w' and m.role in ('', 'forward', 'backward', 'main', 'route')]
    if ways: rels.append((t.get('ref', '').strip(), re.split(r'\s*[(（:：]', t.get('name', ''))[0].strip(), KIND[rt], (t.get('colour') or '').strip(), ways))
need = {w for x in rels for w in x[4]}; wn = {}
for w in osmium.FileProcessor(pbf, osmium.osm.WAY).with_filter(osmium.filter.IdFilter(need)):
    if w.tags.get('railway') in ('rail', 'subway', 'light_rail', 'monorail', 'narrow_gauge', 'tram') and w.tags.get('service') not in ('siding', 'yard', 'spur'): wn[w.id] = [n.ref for n in w.nodes]
nn = {n for v in wn.values() for n in v}; loc = {}
for n in osmium.FileProcessor(pbf, osmium.osm.NODE).with_filter(osmium.filter.IdFilter(nn)):
    if n.location.valid(): loc[n.id] = (round(n.location.lat, 6), round(n.location.lon, 6))
def pieces(ws):  # ways joined end to end where they meet
    segs = [[loc[n] for n in wn[w] if n in loc] for w in ws if w in wn]; segs = [s for s in segs if len(s) > 1]; out = []
    while segs:
        cur = segs.pop(0); grew = True
        while grew:
            grew = False
            for i, s in enumerate(segs):
                if s[0] == cur[-1]: cur += s[1:]
                elif s[-1] == cur[-1]: cur += s[::-1][1:]
                elif s[-1] == cur[0]: cur = s[:-1] + cur
                elif s[0] == cur[0]: cur = s[::-1][:-1] + cur
                else: continue
                segs.pop(i); grew = True; break
        out.append(cur)
    return out
added, taken = [], set()
for ref, name, kind, ocol, ws in sorted(rels, key=lambda x: -len(x[4])):
    nm = ref if ref and ref.isascii() and len(ref) <= 4 else name
    for k, v in SHORT.items():  # (a short code where the railway has one: as its trains' labels read)
        if k in nm: nm = v; break
    if not nm: continue
    for P in pieces(ws):
        if not any(S <= p[0] <= N and W <= p[1] <= E for p in P): continue
        Q = dens(P); out = [i for i, p in enumerate(Q) if not near(p) and cell(p) not in taken]
        if len(out) < 0.4*len(Q) or len(out)*20 < 500: continue  # (drawn already, or under 500 m new)
        # the undrawn stretches, as pieces of their own
        runs, cur = [], []
        for i, p in enumerate(Q):
            if i in set(out): cur.append(p)
            elif cur: runs.append(cur); cur = []
        if cur: runs.append(cur)
        for R in runs:
            if len(R)*20 < 400: continue
            v = collections.Counter()
            for p in R[::3]: v.update(CG.get((int(p[0]*1100), int(p[1]*900)), {}))
            col = '#' + v.most_common(1)[0][0].upper() if v else (ocol.upper() if re.fullmatch(r'#[0-9a-fA-F]{6}', ocol) else '#8A8A8A')
            pts = [list(R[0])] + [list(p) for i, p in enumerate(R[1:-1], 1) if i % 2 == 0] + [list(R[-1])]
            added.append({'name': nm, 'kind': kind, 'col': col, 'pts': pts})
            for p in R: taken.add(cell(p))
print('added', len(added), 'pieces,', round(sum(D(a, b) for l in added for a, b in zip(l['pts'], l['pts'][1:]))/1000), 'km:',
      sorted(collections.Counter((l['name'], l['kind'], l['col']) for l in added).items(), key=lambda x: -x[1])[:60])
if '--dry' not in sys.argv:
    J['lines'] += added; json.dump(J, open(F, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
