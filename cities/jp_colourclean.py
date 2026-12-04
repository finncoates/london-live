# A Japanese city file where the timetable has no line names, only each train's colour (Kansai, from the national
# timetable): each drawn line recoloured as the timetable colours the trains running along it (cities/jp_corridors.py,
# keyed by colour), so a train finds its line by its colour; several names over one track (a line and its expresses,
# the Shinkansen's services) cut to one, the short code first (A, HK) then the longest.
#   python -I cities/jp_colourclean.py cities/jp-osaka.json corridors.json [--dry]
import json, math, sys, collections; sys.stdout.reconfigure(encoding='utf-8')
F = sys.argv[1]; J = json.load(open(F, encoding='utf-8')); C = json.load(open(sys.argv[2], encoding='utf-8'))
D = lambda a, b: math.hypot((a[0]-b[0])*111320, (a[1]-b[1])*91000)
cell = lambda p: (int(p[0]*2000), int(p[1]*1650))  # ~55 m
def dens(P, step=40):
    out = []
    for a, b in zip(P, P[1:]):
        n = max(1, int(D(a, b)/step)); out += [(a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n) for i in range(n)]
    return out or [tuple(P[0])]
CG = {}
for k, P in C['seg'].items():
    col = k.split('|')[0]
    if col == 'none' or len(P) < 3: continue  # (no colour, or a straight hop: says nothing of where the line runs)
    for p in dens(P, 30): CG.setdefault(cell(p), set()).add(col)
def cols_at(p):
    c = cell(p); out = set()
    for x in (-1, 0, 1):
        for y in (-1, 0, 1): out |= CG.get((c[0]+x, c[1]+y), set())
    return out
codey = lambda n: n.isascii() and len(n) <= 3 and ';' not in n  # (A;B: a through service over two lines)
tot = collections.Counter()
for l in J['lines']: tot[(l['kind'], l['name'])] += sum(D(a, b) for a, b in zip(l['pts'], l['pts'][1:]))
# 1. each piece's colour: the timetable colour along most of it (two lines can share a name: JR's A and Kintetsu's A);
# a piece the timetable says nothing clear about takes its name's commonest
newcol, recol, byname = {}, 0, {}
for l in J['lines']:
    v = collections.Counter(); S = dens(l['pts'])
    for p in S:
        for c in cols_at(p): v[c] += 1
    if v and v.most_common(1)[0][1] >= 0.5*len(S):
        c = '#' + v.most_common(1)[0][0].upper(); newcol[id(l)] = c; byname.setdefault((l['kind'], l['name']), collections.Counter())[c] += len(S)
for l in J['lines']:
    c = newcol.get(id(l)) or (byname[(l['kind'], l['name'])].most_common(1)[0][0] if (l['kind'], l['name']) in byname else None)
    if c and l.get('col') != c: l['col'] = c; recol += 1
# 2. one name per track: codes first, then the longest
cov, keep, drop = {}, [], collections.Counter()
for l in sorted(J['lines'], key=lambda l: (not codey(l['name']), id(l) not in newcol, -tot[(l['kind'], l['name'])], l['name'])):
    S = dens(l['pts'], 25); cs = [cell(p) for p in S]
    ov = sum(1 for c in cs if any(n != l['name'] for x in (-1, 0, 1) for y in (-1, 0, 1) for n in cov.get((c[0]+x, c[1]+y), ())))
    if l['kind'] == 'train' and ov/len(S) > 0.85: drop[l['name']] += 1; continue
    keep.append(l)
    if l['kind'] == 'train':
        for c in cs: cov.setdefault(c, set()).add(l['name'])
keep = [l for l in J['lines'] if any(l is x for x in keep)]
print('lines', len(J['lines']), '->', len(keep), 'recoloured', recol, 'of', len(newcol), 'lines with a timetable colour')
print('dropped', dict(drop)); print('kept', sorted({(l['name'], l['kind'], l['col']) for l in keep}))
J['lines'] = keep
cols = {}
cc = {}
for l in keep: cc.setdefault((l['kind'], l['name']), collections.Counter())[l['col']] += len(l['pts'])
cols = {k: v.most_common(1)[0][0] for k, v in cc.items()}
for st in J['stations']:
    st[4] = [[x[0], cols[(x[2], x[0])], x[2]] for x in st[4] if (x[2], x[0]) in cols]
J['stations'] = [st for st in J['stations'] if st[4]]
if '--dry' not in sys.argv: json.dump(J, open(F, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
