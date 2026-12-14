# Stops for drawn tram lines that have none on file (their route relations in OpenStreetMap list no stops: Samara's 23 lines,
# Shenyang's, Novokuznetsk's), so that world_estimate.py can run trams along them: every named railway=tram_stop within 35 m
# of the line.   python cities/tram_stops.py   (needs .build/world/tram_stops.tsv, one QLever query: see git log), then world_estimate.py <cities>
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, json, math, collections, glob
H = os.path.dirname(os.path.abspath(__file__)); G = collections.defaultdict(list); out = []
for l in open(os.path.join(H, '.build', 'world', 'tram_stops.tsv'), encoding='utf-8'):
    f = l.rstrip('\n').split('\t'); m = re.search(r'POINT\(([-\d.]+) ([-\d.]+)\)', f[-1])
    if m and len(f) > 2: lo, la = float(m[1]), float(m[2]); n = re.sub(r'^"|"(@\w+)?$', '', f[1] if f[1].strip() else f[0]).strip(); G[int(la*100), int(lo*100)].append((la, lo, n))
def off(p, pts):
    k = math.cos(math.radians(p[0])); b = 9e9
    for a, c in zip(pts, pts[1:]):
        if min(abs(a[0]-p[0]), abs(c[0]-p[0])) > .03: continue
        dx, dy = (c[1]-a[1])*k, c[0]-a[0]; L = dx*dx + dy*dy; t = max(0, min(1, ((p[1]-a[1])*k*dx + (p[0]-a[0])*dy)/L)) if L else 0; b = min(b, math.hypot((p[1]-a[1])*k - dx*t, p[0]-a[0] - dy*t)*111320)
    return b
CITY = 'angarsk biysk bursa eskisehir irkutsk jiaxing kamianske nizhnekamsk novokuznetsk novosibirsk pavlodar prokopyevsk samara shenyang stary-oskol tianshui toyama'.split() # (elsewhere the few finds were heritage trams, or cities whose own file has the stops)
for f in sorted(glob.glob(os.path.join(H, 'xw-*.json'))):
    if os.path.basename(f)[3:-5] not in CITY: continue
    d = json.load(open(f, encoding='utf-8')); n = collections.Counter(r[0] for s in d['stations'] for r in s[4] if r[2] == 'tram'); add = {}
    if f.endswith('donetsk.json') or f.endswith('zaporizhzhia.json') or f.endswith('kolkata.json') or f.endswith('alexandria.json'): continue # (at war; closed lines still on the map)
    for l in d['lines']:
        if l['kind'] != 'tram' or n[l['name']] >= 4: continue
        P = l['pts']; km = sum(math.hypot((a[0]-b[0])*111.3, (a[1]-b[1])*111.3*math.cos(math.radians(a[0]))) for a, b in zip(P, P[1:]))
        if km < 3: continue
        la0, la1, lo0, lo1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P); C = [s for y in range(int(la0*100) - 1, int(la1*100) + 2) for x in range(int(lo0*100) - 1, int(lo1*100) + 2) for s in G.get((y, x), [])]
        for s in C:
            if off(s, P) < 35:
                k = next((q for q in add if q[0] == s[2] and abs(q[1] - s[0]) < .004 and abs(q[2] - s[1]) < .006), None) or (s[2], s[0], s[1]); add.setdefault(k, {})[l['name']] = [l['name'], l['col'], 'tram']
    if not add: continue
    for (nm, la, lo), L in add.items():
        o = next((s for s in d['stations'] if s[1] == nm and abs(s[2] - la) < .004 and abs(s[3] - lo) < .006), None)
        if o: o[4] += [r for r in L.values() if not any(x[0] == r[0] for x in o[4])]
        else: d['stations'].append([f'ts{round(la*1e5)}_{round(lo*1e5)}', nm, round(la, 6), round(lo, 6), list(L.values())])
    json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); out.append(os.path.basename(f)[:-5]); print(out[-1], len(add), 'stops for', sorted({x for L in add.values() for x in L})[:12])
print(' '.join(out))
