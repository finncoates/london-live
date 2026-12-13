# Europe's S-Bahn and other suburban railway lines in their own colours (Munich's S8, Zürich's S12, Milan's S5, Prague's S7…),
# from OpenStreetMap's route relations already fetched for the world (osm_world_lines.py fetch), where no city file draws them
# yet: one file a city, cities/sub-<city>.json, with its entry in fr-index.json (no 'ctr' and no 'bus': the city's own entry
# leads, this one's lines are drawn with it).
#   python cities/eu_suburban.py            -> cities/sub-*.json and fr-index.json
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, json, math, glob, unicodedata, collections
HERE = os.path.dirname(os.path.abspath(__file__)); DRY = '--dry' in sys.argv
for f in glob.glob(os.path.join(HERE, 'sub-*.json')):
    if not DRY: os.remove(f) # (before the world builder's own look at what is drawn already)
src = open(os.path.join(HERE, 'osm_world_lines.py'), encoding='utf-8').read(); sys.argv = ['x', 'build']
src = src[:src.index('C = collections.defaultdict(list); skip = 0')].replace("if gb(la, lo) or r is None and (europe(la, lo) or japan(la, lo)): continue", "if gb(la, lo) or r is not None or not europe(la, lo): continue")
g = {'__file__': os.path.join(HERE, 'osm_world_lines.py')}; exec(compile(src, 'w', 'exec'), g)
rels, geom, join, rdp, cells, km, city, hexcol, name_of, drawn = (g[k] for k in 'rels geom join rdp cells km city hexcol name_of drawn'.split())
# a line by the name on its signs: S8, R2, FL1, REX1, C-5; not a train number, a pair of station codes or a description
OK = re.compile(r'^(S|R|RS|RE|REX|CJX|RL|RG|RT|RB|L|C|FL|FM|SFM|LEX|A|P|D|SKA|TER|M|ŁKA|ŁP|ŁS|U)[ -]?\d{0,3}[A-Za-z]{0,2}$')
PLAIN = re.compile(r'Moravskoslez|Plzeňského|Pražská|BK|Śląskie|Trójmie|Bratislav|Plus') # networks whose lines have no colour in OpenStreetMap, drawn in the plain one
def line_name(t):
    r = re.sub(r'\s*\(.*\)$', '', (t.get('ref') or '').strip()); r = re.sub(r'^(S|SFM|R|P) (?=\d|[A-Z]$)', r'\1', r); return re.sub(r'^([CP])-(?=\d)', r'\1', r)
C = collections.defaultdict(list); skip = bad = 0
for i, (t, la, lo) in rels.items():
    n = line_name(t)
    if not OK.match(n) or not (hexcol(t.get('colour') or t.get('color')) or PLAIN.search(t.get('network', ''))): bad += 1; continue
    G = geom(i); ws = [w for r, w in G['w'] if r in ('', 'member', 'forward', 'backward', 'main', 'route', 'outbound', 'inbound', 'track')]; ps = [p for p in join(ws) if len(p) > 1]
    if not ps: continue
    tot = sum(len(p) for p in ps)
    if sum(drawn(p)*len(p) for p in ps)/tot > 0.6: skip += 1; continue
    C[(t.get('network') or t.get('operator') or '?')].append((n, t, ps, G['s'], la, lo))
# a network is one file, but a network spread over several big cities (Italy's, the Czech regions') is split by the nearest
R = collections.defaultdict(list)
for net, L in C.items():
    for x in L:
        c = city(x[4], x[5]); R[(c[3], round(c[0], 3), round(c[1], 3)) if c else (net, round(x[4], 1), round(x[5], 1))].append(x)
print(bad, 'left out by name or colour;', skip, 'already drawn;', len(R), 'cities')
IX = g['IX']; INDEX = [e for e in json.load(open(IX, encoding='utf-8')) if not e['id'].startswith('sub-')]; ENT = []; used = set(); size = 0
for (name, cla, clo), L in sorted(R.items(), key=lambda a: str(a[0])):
    lines, stations, n_by, cov, grid = [], [], {}, {}, {}
    L.sort(key=lambda x: -sum(len(p) for p in x[2]))
    cg = lambda q: (round(q[0]*1500), round(q[1]*1500*math.cos(math.radians(q[0]))))
    for ref, t, ps, ss, _, _ in L:
        c = hexcol(t.get('colour') or t.get('color')); n_by[ref] = n_by.get(ref, 0) + 1
        if n_by[ref] > 1: # (one look per line: the way back runs on the next track, 5 m off; only a branch not drawn yet is added)
            G, new = cov[ref], []
            for p in ps:
                p = [q for u, v in zip(p, p[1:]) for q in cells(u, v, 40)[:-1]] + [tuple(p[-1])]; F = [not any((i + a, j + e) in G for a in (-1, 0, 1) for e in (-1, 0, 1)) for i, j in map(cg, p)]; i = 0
                while i < len(p):
                    if not F[i]: i += 1; continue
                    j = i
                    while j + 1 < len(p) and (F[j + 1] or any(F[j + 1:j + 5])): j += 1
                    if j - i >= 10: new.append(p[max(0, i - 3):j + 4])
                    i = j + 1
            ps = [x for x in new if len(x) > 1 and sum(km(*u, *v) for u, v in zip(x, x[1:])) > 0.5]
        for p in ps: cov.setdefault(ref, set()).update(cg(q) for u, v in zip(p, p[1:]) for q in cells(u, v, 40))
        cov.setdefault(ref, set())
        for p in ps: lines.append({'name': ref, 'kind': 'train', 'col': c, 'pts': [[round(q[0], 5), round(q[1], 5)] for q in rdp(p, 4)]})
        st = [s for s in ss if s[1].startswith('stop')] or [s for s in ss if s[1].startswith('platform') or s[1] == 'station'] or [s for s in ss if s[1] in ('', 'member')]
        for i, _, la, lo, tg in st:
            n = name_of(tg)
            if not n: continue
            key = n.lower(); hit = next((s for s in grid.get(key, []) if km(la, lo, s[2], s[3]) < 0.4), None)
            if not hit: hit = [f'osm{i}', n, round(la, 5), round(lo, 5), []]; stations.append(hit); grid.setdefault(key, []).append(hit)
            if not any(x[0] == ref for x in hit[4]): hit[4].append([ref, c, 'train'])
    if not lines: continue
    cols = {}
    for l in lines: cols[l['name']] = cols.get(l['name']) or l['col']
    for l in lines: l['col'] = cols[l['name']] or '#7B8794'
    for s in stations:
        for x in s[4]: x[1] = cols.get(x[0]) or '#7B8794'
    slug = re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower()).strip('-') or f'p{int(cla*10)}'; base = slug; k = 2
    while slug in used: slug = f'{base}-{k}'; k += 1
    used.add(slug); Q = [q for l in lines for q in l['pts']]; f = f'sub-{slug}.json'; s = json.dumps({'lines': lines, 'stations': stations, 'op': name}, ensure_ascii=False, separators=(',', ':')); size += len(s)
    if not DRY: open(os.path.join(HERE, f), 'w', encoding='utf-8').write(s)
    ENT.append({'id': 'sub-' + slug, 'name': name, 'box': [round(min(q[0] for q in Q) - 0.02, 3), round(min(q[1] for q in Q) - 0.03, 3), round(max(q[0] for q in Q) + 0.02, 3), round(max(q[1] for q in Q) + 0.03, 3)], 'url': 'cities/' + f})
    print(name, f, len(cols), sorted(cols)[:12], len(stations), 'stations', len(s)//1024, 'KB', round(sum(km(*u, *v) for l in lines for u, v in zip(l['pts'], l['pts'][1:]))), 'km')
if not DRY: json.dump(INDEX + ENT, open(IX, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(ENT), 'cities', size//1024, 'KB')
