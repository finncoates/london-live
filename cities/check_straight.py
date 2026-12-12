# Hand-built city files whose metro, tram or train lines leave the real track (ruled station to station): how much of each
# line lies over 25 m from any OpenStreetMap track of its kind.   python -I cities/check_straight.py [min share]
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, json, math, glob, collections
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'world'); lim = float(sys.argv[1]) if len(sys.argv) > 1 else 0.25
C = 1/2500; G = collections.defaultdict(set) # ~45 m cells holding track
key = lambda la, lo: (int(la/C), int(lo*math.cos(math.radians(round(la)))/C))
def along(p, q, s):
    n = max(1, int(math.hypot((q[0]-p[0])*111320, (q[1]-p[1])*111320*math.cos(math.radians(p[0])))/s)); return [(p[0]+(q[0]-p[0])*i/n, p[1]+(q[1]-p[1])*i/n) for i in range(n+1)]
for r in ('subway', 'light_rail', 'tram', 'monorail', 'funicular', 'train'):
    for l in open(os.path.join(B, f'ql_{r}_geo.tsv'), encoding='utf-8'):
        if '/way/' not in l[:50] or 'LINESTRING' not in l[:90]: continue
        P = [(float(b), float(a)) for a, b in (x.split()[:2] for x in l[l.index('(')+1:l.index(')')].split(','))]
        for p, q in zip(P, P[1:]):
            for c in along(p, q, 30): G['t' if r == 'train' else 'm'].add(key(*c))
OUT = []
for f in glob.glob(os.path.join(H, '*.json')):
    b = os.path.basename(f)
    if b.startswith('xw-') or os.path.getsize(f) < 500: continue
    try: L = json.load(open(f, encoding='utf-8')).get('lines', [])
    except Exception: continue
    S = collections.defaultdict(lambda: [0, 0])
    for l in L:
        if not isinstance(l, dict) or l.get('kind') not in ('metro', 'tram', 'train') or not isinstance(l['pts'][0][0], (int, float)): continue
        for p, q in zip(l['pts'], l['pts'][1:]):
            for c in along(p, q, 60):
                i, j = key(*c); s = S[(l['name'], l['kind'])]; s[0] += 1; s[1] += not any((i+a, j+e) in G[k] for k in 'mt' for a in (-1, 0, 1) for e in (-1, 0, 1))
    n = sum(s[0] for s in S.values()); bad = [(k, round(s[1]/s[0], 2)) for k, s in S.items() if s[0] > 15 and s[1]/s[0] > lim]
    if bad: OUT.append((sum(s[1] for s in S.values())/n, b, len(S), sorted(bad, key=lambda x: -x[1])))
for s, b, n, bad in sorted(OUT, reverse=True): print(f'{b:28} {s:.0%} off · {len(bad)}/{n} lines:', ', '.join(f'{k[0][:14]}({k[1][0]}) {v}' for k, v in bad[:9]))
