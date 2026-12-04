# Every running track, one line each (the rail map, nr_skel.py, merges tracks side by side into one line per corridor;
# a four-track main line is four tracks here), with the direction trains use it in where OpenStreetMap says so.
#   python -I cities/osm_tracks.py area.osm.pbf cities/tracks/ [minlat,minlon,maxlat,maxlon] [lines]
#   -> cities/tracks/<lat*10>_<lon*10>.json (0.1° squares): [[dir, [[lat, lon], ...], kind(, [line, ...])], ...]
#      lines (London): the TfL lines using the track, from OSM's route relations (jubilee, dlr, elizabeth, mildmay…)
#      dir: 1 trains run first point → last, -1 the other way, 0 both ways / not mapped
#      kind: r railway (trains, Overground, Elizabeth line), l light rail (DLR), s subway (Underground); + t in a tunnel
# Running lines, their junctions and the crossovers between them (so tracks link up); no sidings, yards or spurs.
import sys as _s; _s.stdout.reconfigure(encoding='utf-8', errors='replace')
import sys, os, json, math, osmium
pbf, out = sys.argv[1], sys.argv[2]; box = [float(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 and sys.argv[3] != '-' else None; LINES = len(sys.argv) > 4 and sys.argv[4] == 'lines'
# codes (Japan): each track's lines by their line code (JY, G, OH: a route relation's ref, as the timetable names the
# line), with the line's colour. corridor.json (from the timetable: {seg: {"JY|a>b": [[lat, lon], ...]}, segcol: {...}})
# keeps a code only where that line really runs (a through service's relation runs on over other lines' tracks) and
# gives the colour the timetable's trains have there (two lines can share a code: Tokyo's and Yokohama's G)
#   python -I cities/osm_tracks.py kanto.osm.pbf cities/tracks/ box codes corridor.json
#   -> [[dir, pts, kind, [code, ...], [colour, ...]], ...]
CODES = len(sys.argv) > 4 and sys.argv[4] == 'codes'; CORR = json.load(open(sys.argv[5], encoding='utf-8')) if CODES and len(sys.argv) > 5 else None
# city (Kansai: the timetable has no line codes): each track's lines by the names the city file draws them under
# (a relation's ref, else its name, as osm_city_lines --nameref), kept where the city file draws that line within
# 40 m, in the colour it has there
#   python -I cities/osm_tracks.py kansai.osm.pbf cities/tracks/ box city cities/jp-osaka.json
CITY = json.load(open(sys.argv[5], encoding='utf-8')) if len(sys.argv) > 5 and sys.argv[4] == 'city' else None
if CITY: CODES = True; CITYN = {l['name'] for l in CITY['lines']}
if CODES: LINES = True
os.makedirs(out, exist_ok=True)
KIND = {'rail':'r', 'light_rail':'l', 'subway':'s'} # trains (with the Overground and Elizabeth line), the DLR, the Underground
def keep_way(t):
    if t.get('railway') not in KIND or t.get('service') in ('siding', 'yard', 'spur') or t.get('usage') in ('industrial', 'military', 'tourism', 'test') or t.get('railway:preserved') == 'yes': return None
    pd = t.get('railway:preferred_direction'); d = 1 if pd == 'forward' else -1 if pd == 'backward' else 0
    return (d, KIND[t.get('railway')] + ('t' if t.get('tunnel') in ('yes', 'building_passage') or t.get('layer', '0').startswith('-') else ''))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from osm2pass import read
# London's lines: which TfL line(s) each way carries (route relations: London Underground, DLR, Elizabeth line, Overground, trams)
OVER = ('liberty', 'lioness', 'mildmay', 'suffragette', 'weaver', 'windrush')
import re
CODE_RE = re.compile(r'^[A-Z][A-Za-z]{0,2}$')
def line_of(t):
    if CITY:
        ref = (t.get('ref') or '').strip()
        if not ref and t.get('route') in ('train', 'light_rail', 'monorail'): ref = re.split(r'\s*[(（:：]', t.get('name', ''))[0].strip()
        # (New York: OSM's 'Babylon' is the timetable's 'Babylon Branch'; PATH's services by their ends, as their colours)
        ref = {'HOB–33':'BLU', 'JSQ–33':'YEL', 'JSQ–33 via HOB':'ATW', 'HOB–WTC':'GRE', 'NWK–WTC':'RED'}.get(ref, ref) if t.get('network') == 'PATH' else ref
        if ref not in CITYN and ref + ' Branch' in CITYN: ref += ' Branch'
        # (the subway: an express '<6>' is the timetable's 6X; a late-night variant runs local on another line's tracks)
        if t.get('network') == 'NYC Subway':
            if 'late night' in t.get('name', ''): return None
            m = re.match(r'^<(\w)>$', ref); ref = m.group(1) + 'X' if m else ref
        return ref if ref in CITYN else None
    if CODES: # a line's own relation: one line code; not a through service ('直通') or a named train (S-Train, a liner)
        ref, name = (t.get('ref') or '').strip(), t.get('name', '')
        if not CODE_RE.match(ref) or '直通' in name or 'S-Train' in name or ref == 'Al' or ';' in t.get('network', '') and t.get('passenger') == 'suburban': return None
        return ref
    nw, ref, name = t.get('network', ''), t.get('ref', ''), t.get('name', '').lower()
    if 'Underground' in nw and ref: return ref.lower().replace(' & ', '-').replace(' ', '-')
    if 'Docklands' in nw or name.startswith('dlr'): return 'dlr'
    if 'elizabeth line' in name or ref == 'Elizabeth': return 'elizabeth'
    if 'London Trams' in nw or 'Tramlink' in nw: return 'tram'
    if 'Tyne and Wear Metro' in nw or 'tyne and wear metro' in name: return 'tw-metro' # (beyond London: the systems that share track with main-line trains, Pelaw–Sunderland)
    if 'Supertram' in nw or 'supertram' in name or 'tram train' in name or 'tram-train' in name: return 'supertram' # (Sheffield's tram-train to Rotherham)
    for o in OVER:
        if o in name or o == ref.lower(): return o
    return None
WL = {}
if LINES:
    for r in osmium.FileProcessor(pbf, osmium.osm.RELATION).with_filter(osmium.filter.KeyFilter('route')):
        if r.tags.get('route') not in ('subway', 'light_rail', 'train', 'tram', 'railway'): continue
        ln = line_of(r.tags)
        # nr: a main-line service's track (Southern, Southeastern, GWR, Eurostar…; not TfL's own lines), so a track a
        # line shares with main-line trains is shown as shared, and main-line trains keep off TfL's own
        if CODES and r.tags.get('route') not in ('subway', 'train', 'light_rail'): continue
        if not CODES and not ln and r.tags.get('route') == 'train' and 'Transport for London' not in r.tags.get('operator', '') and r.tags.get('network', '') not in ('London Overground', '') or not ln and r.tags.get('route') == 'train' and r.tags.get('network') == 'Eurostar': ln = 'nr'
        if ln: [WL.setdefault(m.ref, set()).add(ln) for m in r.members if m.type == 'w']
    print(len(WL), 'ways on', len({x for v in WL.values() for x in v}), 'lines')
class H: ways = []
h = H()
for (d, kd), p, wid in read(pbf, keep_way, keys=('railway',), with_id=True)[0]:
    p = [(round(a, 6), round(b, 6), n) for a, b, n in p]
    if len(p) < 2 or box and not any(box[0] <= a <= box[2] and box[1] <= b <= box[3] for a, b, _ in p): continue
    h.ways.append((d, p, kd, sorted(WL.get(wid, ()))))
def rdp(P, eps):
    if len(P) < 3: return P
    k = math.cos(math.radians(P[0][0])); a, b = P[0], P[-1]; dx, dy = (b[1]-a[1])*k, b[0]-a[0]; L = math.hypot(dx, dy) or 1e-12
    i, dm = 0, 0
    for j in range(1, len(P) - 1):
        d = abs(dy*(P[j][1]-a[1])*k - dx*(P[j][0]-a[0]))/L
        if d > dm: i, dm = j, d
    return rdp(P[:i+1], eps)[:-1] + rdp(P[i:], eps) if dm > eps else [a, b]
# split at every junction (a node two tracks share: points, crossovers, where one track's way ends and the next begins),
# so the page can join them into a network of tracks: each piece runs junction to junction, its ends exact (6 decimals)
use = {}
for d, p, kd, _ in h.ways:
    for k, (_, _, n) in enumerate(p): use[n] = use.get(n, 0) + (1 if 0 < k < len(p) - 1 else 2)
PCS = [] # [d, points, kind, lines, (end node, end node), all points]
for d, p, kd, ln in h.ways:
    cut = [0] + [k for k in range(1, len(p) - 1) if use[p[k][2]] >= 2] + [len(p) - 1]
    for a0, a1 in zip(cut, cut[1:]):
        seg = [(a, b) for a, b, _ in p[a0:a1 + 1]]; q = [[a, b] for a, b in rdp(seg, 1.0/111320)]
        PCS.append([d, q, kd, list(ln), (p[a0][2], p[a1][2]), seg])
pieces = len(PCS)
# OSM's route relations often list one direction's tunnel only: the other one gets its line here, so the line is drawn
# (and its trains run) on both. 1. a Tube or DLR track running alongside one of a line, within 35 m for most of its
# length, is that line's; 2. any piece whose two ends both join that line's pieces (a gap, a crossover) is too
if LINES:
    G = {} # ~50 m cells: tagged Tube/DLR points
    def cell(a, b): return (int(a*2000), int(b*1300))
    for P in PCS:
        if P[3] and P[2][0] in 'sl':
            for a, b in P[5][::1] + [P[5][-1]]: G.setdefault(cell(a, b), []).append((a, b, P[2][0], P[3]))
    def dens_ll(S, step=20):
        out = [S[0]]
        for (a, b), (c, e) in zip(S, S[1:]):
            n = max(1, int(math.hypot((c-a)*111320, (e-b)*69000)/step)); out += [(a + (c-a)*i/n, b + (e-b)*i/n) for i in range(1, n + 1)]
        return out
    n1 = 0
    for P in PCS:
        if P[3] or P[2][0] not in 'sl' or CODES: continue # (codes: each direction has its own relation; side by side is another line: Ginza beside Marunouchi)
        S = dens_ll(P[5]); hits = {}
        for a, b in S:
            c0 = cell(a, b); best, near = 35, () # (the nearest tagged track's lines: the District's twin, not the Piccadilly beside it)
            for x in (-1, 0, 1):
                for y in (-1, 0, 1):
                    for (la, lo, k, ln) in G.get((c0[0]+x, c0[1]+y), []):
                        dd = math.hypot((la-a)*111320, (lo-b)*69000)
                        if k == P[2][0] and dd < best: best, near = dd, ln
            for l in near: hits[l] = hits.get(l, 0) + 1
        got = sorted(l for l, c in hits.items() if c >= 0.8*len(S))
        if got: P[3] = got; n1 += 1
    n2 = 0
    for _ in range(4):
        at = {}
        for P in PCS:
            for nd in P[4]: at.setdefault(nd, []).append(P)
        ch = 0
        for P in PCS:
            if P[3]: continue
            A = set(l for Q in at[P[4][0]] if Q is not P and Q[2][0] == P[2][0] for l in Q[3]); B = set(l for Q in at[P[4][1]] if Q is not P and Q[2][0] == P[2][0] for l in Q[3])
            both = sorted(A & B)
            if both and len(P[5]) and math.hypot((P[5][0][0]-P[5][-1][0])*111320, (P[5][0][1]-P[5][-1][1])*69000) < 3000: P[3] = both; ch += 1
        n2 += ch
        if not ch: break
    print(n1, 'tracks given their line by the one beside them,', n2, 'by both ends')
COLS = {} # id(piece) -> colours, one per line
if CITY:
    CG = {} # ~55 m cells: (name, kind) -> colour, where the city file draws it
    for l in CITY['lines']:
        for (a, b), (c, e) in zip(l['pts'], l['pts'][1:]):
            n = max(1, int(math.hypot((c-a)*111320, (e-b)*91000)/25))
            for i in range(n + 1): CG.setdefault((int((a + (c-a)*i/n)*2000), int((b + (e-b)*i/n)*1650)), {})[(l['name'], l['kind'] == 'metro')] = l['col']
    dropped = 0
    for P in PCS:
        if not P[3]: continue
        keep, cols = [], []; sub = P[2][0] == 's'
        for name in P[3]:
            col = None
            for (la, lo) in (P[5][len(P[5])//2], P[5][0], P[5][-1]):
                c0 = (int(la*2000), int(lo*1650))
                for x in (-1, 0, 1):
                    for y in (-1, 0, 1):
                        g = CG.get((c0[0]+x, c0[1]+y), {}); col = col or g.get((name, sub)) or g.get((name, not sub))
                if col: break
            if col: keep.append(name); cols.append(col)
            else: dropped += 1
        P[3] = keep; COLS[id(P)] = cols
    print(dropped, 'line tags dropped where the city file does not draw that line')
    # a running track no relation names (a line mapped only as infrastructure: the Keihan main line) takes the city
    # file's line drawn along it: the one name found beside its middle and both ends
    geo = 0
    for P in PCS:
        if P[3] or P[2][0] not in 'rs' or len(P[5]) < 2: continue
        sub = P[2][0] == 's'; at = []
        for (la, lo) in (P[5][len(P[5])//2], P[5][0], P[5][-1]):
            c0 = (int(la*2000), int(lo*1650)); here = {}
            for x in (-1, 0, 1):
                for y in (-1, 0, 1): here.update({k: v for k, v in CG.get((c0[0]+x, c0[1]+y), {}).items() if k[1] == sub or not any(q[1] == sub for q in CG.get((c0[0]+x, c0[1]+y), {}))})
            at.append(here)
        both = set(at[0]) & set(at[1]) & set(at[2])
        if len({k[0] for k in both}) == 1: k = next(iter(both)); P[3] = [k[0]]; COLS[id(P)] = [at[0][k]]; geo += 1
    print(geo, 'tracks given the line drawn along them')
if CODES and CORR:
    CG = {} # ~200 m cells: each line's corridor segments
    def cc(a, b): return (int(a*500), int(b*400))
    for k, P in CORR['seg'].items():
        code = k.split('|')[0]; col = CORR.get('segcol', {}).get(k) or ''
        for (a, b), (c, e) in zip(P, P[1:]):
            n = max(1, int(math.hypot((c-a)*111320, (e-b)*91000)/100))
            for i in range(n + 1):
                la, lo = a + (c-a)*i/n, b + (e-b)*i/n; CG.setdefault(cc(la, lo), {}).setdefault(code, []).append((la, lo, col))
    known = {k.split('|')[0] for k in CORR['seg']}; dropped = 0
    def near(code, la, lo, lim):
        best = None; c0 = cc(la, lo)
        for x in (-1, 0, 1):
            for y in (-1, 0, 1):
                for (a, b, col) in CG.get((c0[0]+x, c0[1]+y), {}).get(code, ()):
                    dd = math.hypot((a-la)*111320, (b-lo)*91000)
                    if dd < lim and (best is None or dd < best[0]): best = (dd, col)
        return best
    for P in PCS:
        if not P[3]: continue
        m = P[5][len(P[5])//2]; keep, cols = [], []
        for code in P[3]:
            if code not in known: keep.append(code); cols.append(''); continue # (a line the timetable sample has none of: kept as mapped)
            n = near(code, m[0], m[1], 180) or near(code, P[5][0][0], P[5][0][1], 180) or near(code, P[5][-1][0], P[5][-1][1], 180)
            if n: keep.append(code); cols.append('#' + n[1] if n[1] else '')
            else: dropped += 1
        P[3] = keep; COLS[id(P)] = cols
    print(dropped, "line tags dropped outside their line's corridor")
tiles = {}
for P_ in PCS:
    d, q, kd, ln, _, seg = P_
    if CODES:
        for key in {(math.floor(a*10), math.floor(b*10)) for a, b in seg}: tiles.setdefault(key, []).append([d, q, kd] + ([ln, COLS.get(id(P_)) or [''] * len(ln)] if ln else []))
        continue
    for key in {(math.floor(a*10), math.floor(b*10)) for a, b in seg}: tiles.setdefault(key, []).append([d, q, kd] + ([ln] if ln else []))
# merged with what a square already has (a square on a border gets both countries' tracks; a rebuild adds nothing twice)
for (i, j), v in tiles.items():
    f = os.path.join(out, f'{i}_{j}.json'); old = json.load(open(f)) if os.path.exists(f) else []
    K = lambda x: json.dumps(x[:3], separators=(',', ':')) # (the same track again, now with its lines: the new one stays)
    seen = {K(x) for x in v}; v = v + [x for x in old if K(x) not in seen]
    json.dump(v, open(f, 'w'), separators=(',', ':'))
print(sum(1 for w in h.ways if w[3]), 'with lines;', len(h.ways), 'tracks,', pieces, 'pieces junction to junction;', sum(1 for w in h.ways if w[0]), 'with a direction;', len(tiles), 'squares')
