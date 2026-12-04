# Tokyo's city file: lines recoloured as the timetable colours their trains (per place: two lines share 'G'), and
# named services that only run over other lines' tracks (あずさ, N'EX, a through service) taken out
import json, math, sys, collections; sys.stdout.reconfigure(encoding='utf-8')
F = sys.argv[1]; J = json.load(open(F, encoding='utf-8')); C = json.load(open('jp_corr.json', encoding='utf-8'))
D = lambda a, b: math.hypot((a[0]-b[0])*111320, (a[1]-b[1])*91000)
codes = {k.split('|')[0] for k in C['seg']}
CG = {}
for k, P in C['seg'].items():
    code = k.split('|')[0]
    for (a, b), (c, e) in zip(P, P[1:]):
        n = max(1, int(D((a, b), (c, e))/100))
        for i in range(n + 1): la, lo = a + (c-a)*i/n, b + (e-b)*i/n; CG.setdefault((int(la*500), int(lo*400)), {}).setdefault(code, C['segcol'][k])
def colat(code, p):
    c0 = (int(p[0]*500), int(p[1]*400))
    for r in (0, 1, 2):
        for x in range(-r, r + 1):
            for y in range(-r, r + 1):
                v = CG.get((c0[0]+x, c0[1]+y), {}).get(code)
                if v: return v
    return None
def dens(P, step=40):
    out = []
    for a, b in zip(P, P[1:]):
        n = max(1, int(D(a, b)/step)); out += [(a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n) for i in range(n)]
    return out
G = {}  # 25 m cells -> names drawn there
for l in J['lines']:
    for p in dens(l['pts'], 15): G.setdefault((int(p[0]*4000), int(p[1]*3300)), set()).add(l['name'])
keep, drop, recol = [], collections.Counter(), 0
for l in J['lines']:
    nm = l['name']; S = dens(l['pts'])
    if nm in codes:
        # in its own corridor? (a through relation under one line's code, running on over another's tracks)
        ins = [colat(nm, p) for p in S[::3]]; share = sum(1 for x in ins if x)/max(1, len(ins))
        if share < 0.5 and len(S) > 10: drop[nm + ' (outside its corridor)'] += 1; continue
        cc = collections.Counter(x for x in ins if x).most_common(1)
        if cc and l.get('col', '').lower() != '#' + cc[0][0]: l['col'] = '#' + cc[0][0].upper(); recol += 1
        keep.append(l); continue
    if l['kind'] == 'train' or ';' in nm or '-' in nm:
        oth = sum(1 for p in S if any(n != nm and (n in codes or n.isascii() is False and n != nm) for x in (-1, 0, 1) for y in (-1, 0, 1) for n in G.get((int(p[0]*4000) + x, int(p[1]*3300) + y), ())))
        if S and oth/len(S) > 0.85 and (not nm.isascii() or ';' in nm or '-' in nm or "'" in nm or nm in ('Al',)):
            # only over other lines' tracks; a real line named in Japanese (八高線) has tracks of its own
            oc = sum(1 for p in S if any(n != nm and n in codes for x in (-1, 0, 1) for y in (-1, 0, 1) for n in G.get((int(p[0]*4000) + x, int(p[1]*3300) + y), ())))
            if oc/len(S) > 0.85: drop[nm] += 1; continue
    keep.append(l)
# several names over one track (the Shinkansen's services: のぞみ, こだま, とき…; a line and its rapid): the longest kept
K2, cov = [], {}
tot = collections.Counter()
for l in keep: tot[l['name']] += len(l['pts'])
for l in sorted(keep, key=lambda l: (l['name'] not in codes, -tot[l['name']], l['name'])):
    S = dens(l['pts'], 25); cells = [(int(p[0]*4000), int(p[1]*3300)) for p in S]
    if l['name'] not in codes and l['kind'] == 'train' and S:
        ov = sum(1 for c in cells if any(n != l['name'] for x in (-1, 0, 1) for y in (-1, 0, 1) for n in cov.get((c[0]+x, c[1]+y), ())))
        if ov/len(S) > 0.85: drop[l['name'] + ' (over another line)'] += 1; continue
    K2.append(l)
    for c in cells: cov.setdefault(c, set()).add(l['name'])
keep = [l for l in keep if any(l is x for x in K2)]
print('lines', len(J['lines']), '->', len(keep), 'recoloured', recol); print('dropped', dict(drop))
print('kept non-code names', sorted({l['name'] for l in keep if l['name'] not in codes}))
J['lines'] = keep
# stations: each line's colour there, as its line's
cols = {}
for l in keep: cols.setdefault((l['kind'], l['name']), collections.Counter())[l['col']] += len(l['pts'])
for st in J['stations']:
    for x in st[4]:
        c = cols.get((x[2], x[0]))
        if c: x[1] = c.most_common(1)[0][0]
    st[4] = [x for x in st[4] if (x[2], x[0]) in cols]
J['stations'] = [st for st in J['stations'] if st[4]]
if '--dry' not in sys.argv: json.dump(J, open(F, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
