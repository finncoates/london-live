# The estimated metro and tram lines (world_estimate.py) with the hours, the minutes between trains and the time end to end that
# OpenStreetMap records for them, in place of the guess by the size of the city (16 Dec 2026). They stay estimates.
#   python cities/estimate_hours.py [--fetch]   -> the xw files' "sched" and .build/world/sched. Run it after world_estimate.py.
# --fetch asks QLever again (three light questions a kind, some seconds apart) and matches each route to our line by its stops.
# Not believed: hours shorter than 12 or starting before 4 or after 8:30, trains over 25 minutes apart (trams 40; China's metros 12: Hefei's '15' is not so), a trip time over 1.6 times ours or under 0.6.
import os, re, sys, json, glob, time, collections, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding='utf-8'); H = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(H, '.build', 'world'); CF = os.path.join(W, 'osm_hours.json')
if '--fetch' in sys.argv:
    info = collections.defaultdict(dict); mem = collections.defaultdict(set); node = collections.defaultdict(set)
    for rt in ('subway', 'light_rail', 'tram'):
        for key in ('interval', 'opening_hours', 'duration'):
            q = f'PREFIX osmkey: <https://www.openstreetmap.org/wiki/Key:> SELECT ?r ?v WHERE {{ ?r osmkey:route "{rt}" . ?r osmkey:type "route" . ?r osmkey:{key} ?v }}'
            r = urllib.request.Request('https://qlever.dev/api/osm-planet', data=urllib.parse.urlencode({'query': q}).encode(), headers={'User-Agent': 'london-live-map/1.0', 'Accept': 'text/tab-separated-values'})
            for l in urllib.request.urlopen(r, timeout=120).read().decode().splitlines()[1:]:
                a, v = l.split('\t'); info[re.search(r'\d+', a).group()][key] = v.strip('"')
            time.sleep(10)
        for l in open(os.path.join(W, f'ql_{rt}_mem.tsv'), encoding='utf-8'):
            m = re.search(r'relation/(\d+)>\t<\S*/node/(\d+)', l)
            if m and m.group(1) in info: mem[m.group(1)].add('osm' + m.group(2))
    for r, S in mem.items():
        for s in S: node[s].add(r)
    out = {}
    for f in sorted(glob.glob(os.path.join(H, '*.json'))):
        d = json.load(open(f, encoding='utf-8')); s = d.get('sched') if isinstance(d, dict) else None
        if not isinstance(s, dict): continue
        for ln, k in sorted({(p['line'], p['kind']) for p in s.get('patterns', []) if 'e' in p and not p.get('a') and p['kind'] in ('metro', 'tram')}):
            St = [x[0] for x in d.get('stations', []) if any(r[0] == ln and r[2] == k for r in x[4])]; c = collections.Counter(r for x in St for r in node.get(x, ()))
            ok = [r for r, n in c.items() if n >= .8*len(mem[r]) and len(mem[r]) >= .5*len(St)]
            if ok: out[os.path.basename(f)[:-5] + '|' + ln] = [info[r] for r in ok]
    json.dump(out, open(CF, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
def mins(v, top): # '10', '00:10', '05:30' (minutes and seconds where hours make no sense), '00:18:00', '15-20', '8 min'
    n = [int(x) for x in re.findall(r'\d+', v)]
    if not n: return None
    if ':' in v: m = n[0]*60 + n[1] + (n[2]/60 if len(n) > 2 else 0); m = n[0] + n[1]/60 if m > top*1.5 and len(n) == 2 else m
    elif '-' in v and len(n) == 2: m = sum(n)/2
    else: m = n[0]
    return m if 2 <= m <= top else None
def hours(v): # the longest stretch of a weekday: seconds from midnight
    best = None
    for part in v.split(';'):
        if re.match(r'\s*(Sa|Su|PH|Fr)\b(?!-)', part) and not re.match(r'\s*Sa-(We|Th)', part): continue
        for a, b, c, d in re.findall(r'(\d{1,2}):(\d\d)\s*-\s*(\d{1,2}):(\d\d)', part):
            s, e = int(a)*60 + int(b), int(c)*60 + int(d); e += 1440 if e <= s else 0
            if e - s >= 720 and 240 <= s <= 510 and (not best or e - s > best[1] - best[0]): best = (s, e)
    return best and (best[0]*60, min(best[1], 1500)*60)
def b36(x): return '0' if x == 0 else (b36(x//36) if x >= 36 else '') + '0123456789abcdefghijklmnopqrstuvwxyz'[x % 36]
N = collections.Counter(); by = collections.defaultdict(dict)
for k, V in json.load(open(CF, encoding='utf-8')).items(): f, ln = k.split('|', 1); by[f][ln] = V
for f, L in by.items():
    p = os.path.join(H, f + '.json'); d = json.load(open(p, encoding='utf-8')); S = d.get('sched'); did = []
    if not S: continue
    for i, pt in enumerate(S['patterns']):
        V = L.get(pt['line'])
        if not V or 'e' not in pt or pt.get('a'): continue
        top = 40 if pt['kind'] == 'tram' else 12 if S.get('tz') == 'Asia/Shanghai' else 25; iv = [x for x in (mins(v['interval'], top) for v in V if 'interval' in v) if x]; oh = [x for x in (hours(v['opening_hours']) for v in V if 'opening_hours' in v) if x]; mine = pt['off'][-1]/60
        du = [x for x in (mins(v['duration'], 200) for v in V if 'duration' in v) if x and .6 <= x/mine <= 1.6]
        if du: k = min(du, key=lambda x: abs(x - mine))/mine; pt['off'] = [round(x*k) for x in pt['off']]; N['trip time'] += 1
        if iv or oh:
            a, b = max(oh, key=lambda x: x[1] - x[0]) if oh else (6*3600, 23*3600); old = None; ph = 0 if i % 2 == 0 else 1
            if iv: e = min(iv); T = [int(t) for t in (a + 60*e*(n + ph/2) for n in range(2000)) if t <= b]; pt['e'] = round(e) if e >= 2 else 2; N['interval'] += 1
            else: # (our own minutes between trains, over its own hours)
                if 'listsD' in S: t = 0; old = [t := t + int(x, 36) for x in S['listsD'][0].get(str(i), '0').split(',')]
                else: old = [t for j, t in S['lists'][0] if j == i]
                T = [t for t in old if a <= t <= b]; g0 = T[1] - T[0]; g1 = T[-1] - T[-2]
                while T[0] - g0 >= a: T.insert(0, T[0] - max(g0, 60*pt['e']))
                while T[0] < a: T.pop(0)
                while T[-1] + g1 <= b: T.append(T[-1] + g1)
            N['hours'] += bool(oh)
            if 'listsD' in S:
                for o in S['listsD']:
                    if str(i) in o: o[str(i)] = ','.join(b36(y - x) for x, y in zip([0] + T, T))
            else: S['lists'] = [sorted([x for x in l if x[0] != i] + [[i, t] for t in T], key=lambda x: (x[1], x[0])) for l in S['lists']]
            did.append(f"{pt['line']} every {pt['e']} min, {T[0]//3600}:{T[0]//60 % 60:02d} to {T[-1]//3600}:{T[-1]//60 % 60:02d}, {pt['off'][-1]//60} min end to end")
        elif du: did.append(f"{pt['line']} {pt['off'][-1]//60} min end to end")
    if did:
        print(f, '|', ' | '.join(dict.fromkeys(did))); json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        if f.startswith('xw-'): json.dump(S, open(os.path.join(W, 'sched', f + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(dict(N))
