# Beijing's metro to the minute: every train of 30 lines, in place of our estimates (16 Dec 2026).
# Data: Beijing-Subway-Tools (https://github.com/Mick235711/Beijing-Subway-Tools), (c) 2025 Yihe Li, MIT licence: each station's
# departures as the operators publish them, with which trains turn back early, skip stations or run through. data/beijing/*.json5.
#   python cities/beijing_metro.py <folder with the json5 files>   -> "sched" of the xw files that draw the lines, and .build/world/sched
# The k-th train of a route at one station is the k-th at the next (their own rule). The times are whole minutes: trains of one route
# within a minute or so of each other all along share a pattern of their average times, so they run evenly instead of in jerks.
# Run it again after world_estimate.py or osm_world_lines.py has written those files.
import os, re, sys, json, glob, datetime, collections, statistics
sys.stdout.reconfigure(encoding='utf-8')
H = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(H, '.build', 'world'); SRC = sys.argv[1]
def j5(s): # (JSON with comments, bare keys and spare commas)
    T = [t for t in re.findall(r'\s+|//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|[{}\[\]:,]|[^\s{}\[\]:,"/]+', s, re.S) if t.strip() and t[:2] not in ('//', '/*')]
    return json.loads(''.join(json.dumps(t) if t[0] not in '{}[]:,"' and T[k+1:k+2] == [':'] else '' if t == ',' and T[k+1] in '}]' else t for k, t in enumerate(T)))
def hm(x, nd=0): h, m = x.split(':'); return int(h)*60 + int(m) + nd
def delta(L): return [y for x in L for y in ([x] if isinstance(x, int) else delta(x[1])*x[0])]
norm = lambda s: re.sub(r'[\s（(].*|站$', '', s)
class Line:
    def __init__(s, d):
        s.d = d; s.st = [x['name'] for x in d['stations']] if 'stations' in d else d['station_names']; s.loop = d.get('loop', False); s.R = {}; s.memo = {}; s.base = {}; s.all = {}
        for di, v in d['train_routes'].items():
            st = s.st[::-1] if v.get('reversed') else s.st[:]
            if s.loop and v.get('reversed'): st = [s.st[0]] + s.st[:0:-1] if 0 else st
            for n, r in v.items():
                if not isinstance(r, dict): continue
                S = r.get('stations') or st[st.index(r['starts_with']) if 'starts_with' in r else 0:][:]
                if 'ends_with' in r and 'stations' not in r: S = S[:S.index(r['ends_with']) + 1]
                s.R[di, n] = {'st': S, 'skip': set(r.get('skip', [])), 'loop': r.get('loop', s.loop) and S[-1] == st[-1]}
                if di not in s.base and S == st and not r.get('skip'): s.base[di] = n
            s.base.setdefault(di, next(n for n in v if isinstance(v[n], dict))); s.all[di] = st
    def groups(s, station, di): # the date groups a station and direction has, its own or taken from another
        T = s.d['timetable'][station]; out = []
        if 'derive_from' in T: out += s.groups(T['derive_from']['name'], di) if di in s.dirs(T['derive_from']['name']) else []
        D = T.get(di, {})
        if 'derive_from' in D: out += s.groups(D['derive_from'].get('station', station), D['derive_from']['name'])
        return list(dict.fromkeys(out + [k for k in D if k != 'derive_from']))
    def dirs(s, station):
        T = s.d['timetable'].get(station, {}); out = s.dirs(T['derive_from']['name']) if 'derive_from' in T else []
        return list(dict.fromkeys(out + [k for k in T if k != 'derive_from']))
    def table(s, station, di, g): # {minute: the routes of the train leaving then}
        k = (station, di, g)
        if k in s.memo: return s.memo[k]
        T = s.d['timetable'][station]; D = T.get(di, {}); G = D.get(g, {}); out = {}
        ref = G.get('derive_from') and (station, di, G['derive_from']['name'], G['derive_from']) or D.get('derive_from') and (D['derive_from'].get('station', station), D['derive_from']['name'], g, D['derive_from']) or T.get('derive_from') and (T['derive_from']['name'], di, g, T['derive_from'])
        if ref and ref[1] in s.dirs(ref[0]) and ref[2] in s.groups(ref[0], ref[1]):
            for t, r in s.table(*ref[:3]).items():
                r = tuple(s.base[di] if x == s.base[ref[1]] else x for x in r)
                if not set(r) & set(ref[3].get('exclude', [])): out[t + ref[3].get('offset', 0)] = r
        own = {}; last = None
        for e in G.get('schedule', []):
            if 'trains' in e: ts = [hm(x) for x in e['trains']]
            else:
                t = hm(e['first_train']); t += 1440 if last is not None and last % 1440 > t and t < 1440 else 0; last = t; ts = [t]
                for x in delta(e.get('delta', [])): ts.append(ts[-1] + x)
            for i, t in enumerate(ts):
                if i and t < ts[i-1]: t += 1440; ts[i] = t
                own[t] = ()
        K = sorted(own); find = lambda x: next(t for t in (hm(x), hm(x) + 1440) if t in own)
        for e in G.get('filters', []):
            if 'trains' in e: P = [find(x) for x in e['trains']]
            else:
                a = K.index(find(e['first_train'])) if 'first_train' in e else 0; b = K.index(find(e['until'])) if 'until' in e else len(K) - 1; sk = e.get('skip_trains', 0) + 1
                P = K[a::sk][:e['count']] if 'count' in e else K[a:b+1:sk]
            for t in P: own[t] += (e['plan'],)
        for t, r in own.items(): out[t] = tuple(sorted(r)) or (s.base[di],)
        s.memo[k] = out; return out
    def trains(s, di, g): # [[(station, minute), …], …], a loop's laps each on to the first station again
        by = collections.defaultdict(dict)
        for x in s.all[di]:
            if di in s.dirs(x) and g in s.groups(x, di):
                for t, r in sorted(s.table(x, di, g).items()): by[r].setdefault(x, []).append(t)
        out = []; laps = []
        for r, B in by.items():
            Rs = [s.R[di, n] for n in r]; st = [x for x in max((R['st'] for R in Rs), key=len) if all(x in R['st'] for R in Rs)]; skip = set().union(*(R['skip'] for R in Rs)); S = [x for x in st if x not in skip and x in B]; N = {len(B[x]) for x in S}
            if len(N) != 1: print('   !', s.d['name'], di, g, r, {x: len(B[x]) for x in S}); continue
            for i in range(N.pop()): out.append([(x, B[x][i]) for x in S]); laps.append(all(R['loop'] for R in Rs))
        if s.loop: # (each lap ends where the next train to leave the first station starts)
            A = sorted(t[0][1] for t in out if t[0][0] == s.all[di][0]); seg = s.d['loop_last_segment']
            for t, lap in sorted(zip(out, laps), key=lambda z: z[0][-1][1]):
                if lap: t.append((s.all[di][0], t[-1][1] + seg))
        if s.d['train_routes'][di].get('end_circle'): out = [sorted(t, key=lambda x: x[1]) for t in out] # (the airport express: out by Terminal 3 to Terminal 2)
        for t in out:
            if any(b[1] < a[1] for a, b in zip(t, t[1:])): print('   ! backwards', s.d['name'], di, g, t[:3])
        return [t for t in out if len(t) > 1]
# ---- where the stations are: the map's own files, by the stations' Chinese names
zh = collections.defaultdict(set)
for r in ('subway', 'light_rail', 'tram', 'monorail'):
    for l in open(os.path.join(W, f'ql_{r}_nam.tsv'), encoding='utf-8'):
        p = l.rstrip('\n').split('\t'); m = re.search(r'/node/(\d+)', p[0])
        if m: zh['osm' + m.group(1)].add(norm(p[1].strip('"')))
WHERE = {'首都机场线': ('xw-beijing', 'L1'), '昌平线': ('xw-changping', '27'), '大兴机场线': ('xw-daxing', 'Daxing Airport Express'), '房山线': ('xw-daxing', '25N'), 'S1线': ('xw-fengtai', 'S1'), '11号线': ('xw-fengtai', '11'), '12号线': ('xw-beijing', '12'), '15号线': ('xw-chaoyang', '15'),
         '西郊线': ('xw-beijing', 'Xijiao'), '燕房线': ('xw-fangshan', '25S'), '亦庄线': ('xw-beijing', '24'), '亦庄T1线': ('xw-daxing', 'T1')}
NEW18 = [('13410014896', 'Shangdi Software Park', 40.043537, 116.280567), ('13410014897', 'Dongbeiwang', 40.051835, 116.288722), ('13354529561', 'Longzexi', 40.071479, 116.304043), ('13410014898', 'Huilongguan Xidajie', 40.077278, 116.324592), ('13410014899', 'Wenhualu', 40.078840, 116.335661)]
F = {}; OUT = collections.defaultdict(list) # file: [(pattern, {weekday: [seconds]})]
def b36(x): return '0' if x == 0 else (b36(x//36) if x >= 36 else '') + '0123456789abcdefghijklmnopqrstuvwxyz'[x % 36]
for f in sorted(glob.glob(os.path.join(SRC, '*line*.json5')) + glob.glob(os.path.join(SRC, '*express.json5'))):
    L = Line(j5(open(f, encoding='utf-8').read())); nm = L.d['name']; file, ln = WHERE.get(nm) or ('xw-beijing', nm.replace('号线', ''))
    d = F.setdefault(file, json.load(open(os.path.join(H, file + '.json'), encoding='utf-8')))
    if file == 'xw-beijing': # (OpenStreetMap's name for the line has the word for metro in it)
        for l in d['lines']: l['name'] = '12' if l['name'] == '地铁 12号线' else l['name']
        for s in d['stations']:
            for r in s[4]: r[0] = '12' if r[0] == '地铁 12号线' else r[0]
    if ln == '18' and not any(x[0] == 'osm13354529561' for x in d['stations']): # (five stations that opened with the line and were not yet marked as its stops)
        c = next(l['col'] for l in d['lines'] if l['name'] == '18')
        for i, n, la, lo in NEW18: d['stations'].append(['osm' + i, n, la, lo, [['18', c, 'metro']]])
    at = {}; own = [l for l in d['lines'] if l['name'] == ln]; assert own, (file, ln); col, kind = own[0]['col'], own[0]['kind']
    for s in d['stations']:
        for r in s[4]:
            if r[0] == ln:
                for n in zh.get(s[0], set()) | {norm(s[1])}: at.setdefault(n, (round(s[2], 5), round(s[3], 5), s[1]))
    if nm == '首都机场线':
        for s in d['stations']:
            for k, w in (('2号航站楼', 'Terminal 2'), ('3号航站楼', 'Terminal 3')):
                if w in s[1] and any(r[0] == ln for r in s[4]): at[k] = (round(s[2], 5), round(s[3], 5), s[1])
    miss = [x for x in L.st if norm(x) not in at]; n0 = 0; pats = 0
    for di in L.all:
        gr = list(dict.fromkeys(g for x in L.all[di] if di in L.dirs(x) for g in L.groups(x, di))); C = collections.defaultdict(list) # stations: [[offsets…], {weekday: starts}]
        for g in gr:
            wd = L.d['date_groups'][g].get('weekday', list(range(1, 8)))
            for t in L.trains(di, g):
                t = [(x, m) for x, m in t if norm(x) in at]
                if len(t) < 2: continue
                n0 += 1; k = tuple(x for x, _ in t); o = [m - t[0][1] for _, m in t]
                for c in C[k]: # (the nearest pattern so far, all its times within a minute and a half)
                    if max(abs(a - sum(b)/len(b)) for a, b in zip(o, c[0])) <= 1.5: break
                else: c = [[[] for _ in o], collections.defaultdict(list)]; C[k].append(c)
                for a, b in zip(o, c[0]): b.append(a)
                for w in wd: c[1][w].append(t[0][1]*60)
        for k, V in C.items():
            for offs, days in V:
                off = [round(60*sum(b)/len(b)) for b in offs]; pats += 1
                for i in range(1, len(off)): off[i] = max(off[i], off[i-1] + 20)
                end = at[norm(k[-1])][2]; lap = L.loop and k[0] == k[-1]
                dest = {'内环': 'Inner loop', '外环': 'Outer loop'}[di] if lap else end
                OUT[file].append(({'line': ln, 'col': col, 'kind': kind, 'stops': [list(at[norm(x)][:2]) for x in k], 'off': off, 'dest': dest}, days))
    print(nm, '->', file, ln, len(L.st), 'stations', 'without: ' + ' '.join(miss) if miss else '', n0, 'trains', pats, 'patterns')
t0 = datetime.date.today(); days = [t0 + datetime.timedelta(days=k) for k in range(7)]
for file, P in OUT.items():
    d = F[file]; done = {p['line'] for p, _ in P}; old = d.get('sched') or {}; keep = []
    for i, p in enumerate(old.get('patterns', [])): # (estimates of lines not in the data stay)
        if p['line'] not in done and p['line'] != '地铁 12号线':
            s = collections.defaultdict(list); t = 0
            for x in old['listsD'][0][str(i)].split(','): t += int(x, 36); s[0].append(t)
            keep.append((p, {w: s[0] for w in range(1, 8)}))
    P = P + keep; lists = []; day = {}
    for x in days:
        o = {}
        for i, (p, D) in enumerate(P):
            t = sorted(D.get(x.isoweekday(), []))
            if t: o[str(i)] = ','.join(b36(a - b) for a, b in zip(t, [0] + t))
        if o not in lists: lists.append(o)
        day[x.strftime('%Y%m%d')] = lists.index(o)
    d['op'] = 'Beijing Subway'; d['sched'] = {'patterns': [p for p, _ in P], 'days': day, 'listsD': lists, 'tz': 'Asia/Shanghai'}; p = os.path.join(H, file + '.json')
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); json.dump(d['sched'], open(os.path.join(W, 'sched', file + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(file, len(P), 'patterns', len(lists), 'day types', 'kept: ' + ' '.join(sorted({p['line'] for p, _ in keep})), os.path.getsize(p)//1024, 'KB')
