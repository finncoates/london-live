# The map's small tiles (stops, tracks, National Rail's and the world's railways, stations, bus streets) bundled for the site:
# cities/pk/<kind>/<a>_<b>.json holds the tiles of a 4 x 4 block (3 x 3 for bus streets) as {"<tile>": its content}. 127,000
# small files made GitHub Pages copy for 20 minutes after every publish, and one file in fifty arrived empty meanwhile
# (13 Dec 2026). The small tiles stay on this computer only (.gitignore), where the build scripts read and write them.
#   python cities/pack.py            bundle what has changed (after any script that writes tiles)
#   python cities/pack.py --check    only say whether the bundles are behind (exit 1; the pre-push hook asks)
#   python cities/pack.py --unpack   the small tiles back from the bundles (a fresh clone)
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, json, collections
H = os.path.dirname(os.path.abspath(__file__)); KIND = {'stops': 4, 'tracks': 4, 'nr': 4, 'stn': 4, 'busnet': 3} # (the page's PACK has the same)
NOTE = os.path.join(H, '.build', 'pk.json'); T = re.compile(r'(-?\d+)_(-?\d+)\.json$')
if '--unpack' in sys.argv:
    n = 0
    for d in KIND:
        os.makedirs(os.path.join(H, d), exist_ok=True)
        for e in os.scandir(os.path.join(H, 'pk', d)):
            for k, v in json.load(open(e.path, encoding='utf-8')).items():
                p = os.path.join(H, d, k + '.json')
                if not os.path.exists(p): open(p, 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False, separators=(',', ':'))); n += 1
    print(n, 'tiles written'); raise SystemExit
was = json.load(open(NOTE, encoding='utf-8')) if os.path.exists(NOTE) else {}; now = {}; late = 0
for d, g in KIND.items():
    G = collections.defaultdict(list)
    if not os.path.isdir(os.path.join(H, d)): continue
    for e in os.scandir(os.path.join(H, d)):
        m = T.match(e.name)
        if m: s = e.stat(); G[int(m[1])//g, int(m[2])//g].append((int(m[1]), int(m[2]), s.st_size, s.st_mtime_ns))
    if not G: continue
    os.makedirs(os.path.join(H, 'pk', d), exist_ok=True); n = 0
    for (a, b), L in G.items():
        k = f'{d}/{a}_{b}'; L.sort(); now[k] = [len(L), sum(x[2] for x in L), max(x[3] for x in L)]; p = os.path.join(H, 'pk', k + '.json')
        if now[k] == was.get(k) and os.path.exists(p): continue
        late += 1; n += 1
        if '--check' in sys.argv: continue
        out = []
        for i, j, *_ in L:
            t = open(os.path.join(H, d, f'{i}_{j}.json'), encoding='utf-8').read().strip()
            if t: out.append(f'"{i}_{j}":{t}')
        t = '{' + ',\n'.join(out) + '}'
        try: json.loads(t)
        except ValueError as e: print('  a tile of', k, 'is not whole:', str(e)[:80]); sys.exit(1)
        open(p, 'w', encoding='utf-8', newline='').write(t)
    for e in list(os.scandir(os.path.join(H, 'pk', d))):
        if f'{d}/{e.name[:-5]}' not in now:
            late += 1
            if '--check' not in sys.argv: os.remove(e.path)
    print(d, sum(len(L) for L in G.values()), 'tiles in', len(G), 'bundles,', n, 'behind' if '--check' in sys.argv else 'written')
if '--check' in sys.argv: sys.exit(late > 0)
json.dump(now, open(NOTE, 'w', encoding='utf-8'))
