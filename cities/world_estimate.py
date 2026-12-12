# Trains at a line's usual frequency where nobody publishes a timetable (the user's decision of 2026-12-12: estimates,
# labelled as estimates). For every metro and tram line of a world city file (xw-*) that neither the shared timetable
# (Transitous: .build/world/gaps.json) nor a baked one (world_sched.py) covers: its stations in order along the drawn
# line, a train each way every few minutes (by the size of the city and the time of day), 06:00 to 23:00 local time.
#   python cities/world_estimate.py [city …]   -> each city file's "sched" gains patterns marked e (minutes between
#   trains), and .build/world/sched/<city>.json (which osm_world_lines.py's build puts back). Run it again after
#   world_sched.py, which writes a city's sched afresh. The page draws these hollow and says "estimated" on the card,
#   and drops a line's estimates as soon as a timetable or live vehicle of that line shows up.
# Not estimated: countries whose networks are in the shared timetable or have their own published ones to bake (SKIP),
# lines under 4 stations or a few km (people movers, funiculars), trams in towns under 300,000, cities at war (OFF).
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, json, math, datetime, collections, zlib
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'world'); S = os.path.join(B, 'sched'); os.makedirs(S, exist_ok=True)
SKIP = set('jp us ca de fr it es at pt nl ie dk no fi si pl cz sg tw th kr au nz gb ch be se hk hu gr ro bg hr rs sk lt lv ee lu is'.split())
OFF = {'Mariupol', 'Kramatorsk', 'Horlivka', 'Avdiivka', 'Kostiantynivka', 'Druzhkivka', # at war: trams gone or unknown
       'Mecca', # (its metro runs for the week of the Hajj only)
       'Yangon', 'Natal', 'João Pessoa', 'Maceió', 'La Plata', 'Ulaanbaatar', 'Hamhung', # drawn as trams, really a few diesel trains a day
       'Ciudad Juárez', 'Istanbul', 'New Cairo'} # El Paso's streetcar, a minibus route, a monorail not yet open
NOT = {'ESFECO', 'Dois Irmãos', 'Paula Mattos', 'Aeromovel', 'T1', 'T14'} # Rio's rack railway and heritage trams, a theme park's ride, Hanoi's lines not yet open (the names only where they are: see NOTC; Delhi's 4 is the Vaishali branch, which its real timetable runs as line 3)
NOTC = {'4': 'Delhi', 'ESFECO': 'Rio de Janeiro', 'Dois Irmãos': 'Rio de Janeiro', 'Paula Mattos': 'Rio de Janeiro', 'Aeromovel': 'Jakarta', 'T1': 'Hanoi', 'T14': 'Hanoi'}
import re; RIDE = re.compile(r'sightseeing|expo|tourist|heritage|观光|旅游', re.I) # rides, not transport
SLOW = re.compile(r'RapidX|Intercity|城际|市域|^S\d') # regional express lines: every 10 to 15 minutes, not a metro's 5
ALL = [] # every line taken so far, any city: (kind, box, points): the same track again (the other direction, another name for the line, a neighbouring city's copy) is left out
TZ = {'cn': 'Asia/Shanghai', 'ir': 'Asia/Tehran', 'in': 'Asia/Kolkata', 've': 'America/Caracas', 'ar': 'America/Argentina/Buenos_Aires', 'kp': 'Asia/Pyongyang', 'uz': 'Asia/Tashkent', 'kz': 'Asia/Almaty', 'by': 'Europe/Minsk',
      'ua': 'Europe/Kyiv', 'tr': 'Europe/Istanbul', 'eg': 'Africa/Cairo', 'sa': 'Asia/Riyadh', 'ae': 'Asia/Dubai', 'qa': 'Asia/Qatar', 'kw': 'Asia/Kuwait', 'pk': 'Asia/Karachi', 'bd': 'Asia/Dhaka', 'vn': 'Asia/Ho_Chi_Minh', 'ph': 'Asia/Manila',
      'mm': 'Asia/Yangon', 'id': 'Asia/Jakarta', 'my': 'Asia/Kuala_Lumpur', 'pe': 'America/Lima', 'ec': 'America/Guayaquil', 'co': 'America/Bogota', 'do': 'America/Santo_Domingo', 'pa': 'America/Panama', 'mx': 'America/Mexico_City',
      'dz': 'Africa/Algiers', 'tn': 'Africa/Tunis', 'ma': 'Africa/Casablanca', 'ng': 'Africa/Lagos', 'za': 'Africa/Johannesburg', 'ge': 'Asia/Tbilisi', 'il': 'Asia/Jerusalem', 'mn': 'Asia/Ulaanbaatar', 'am': 'Asia/Yerevan', 'az': 'Asia/Baku',
      'cl': 'America/Santiago', 'cu': 'America/Havana', 'et': 'Africa/Addis_Ababa', 'mu': 'Indian/Mauritius', 'lk': 'Asia/Colombo', 'np': 'Asia/Kathmandu', 'iq': 'Asia/Baghdad', 'sy': 'Asia/Damascus', 'jo': 'Asia/Amman', 'lb': 'Asia/Beirut'}
MSK = {'Kazan', 'Nizhnekamsk', 'Naberezhnye Chelny'}
def zone(cc, lon, name):
    if cc == 'ru': return 'Europe/Kaliningrad' if lon < 22 else 'Europe/Moscow' if lon < 45.5 or name in MSK else 'Europe/Samara' if lon < 54 else 'Asia/Yekaterinburg' if lon < 70 else 'Asia/Omsk' if lon < 78 else 'Asia/Novosibirsk' if lon < 100 else 'Asia/Irkutsk' if lon < 115 else 'Asia/Yakutsk' if lon < 130 else 'Asia/Vladivostok'
    if cc == 'br': return 'America/Manaus' if lon < -53 else 'America/Sao_Paulo'
    if cc in TZ: return TZ[cc]
    h = round(lon/15); return 'Etc/GMT' + ('-' if h > 0 else '+') + str(abs(h)) if h else 'Etc/GMT' # (the sign is the other way round in these names)
W = json.load(open(os.path.join(H, 'world.json'), encoding='utf-8')); G = json.load(open(os.path.join(B, 'gaps.json'), encoding='utf-8'))
ix = json.load(open(os.path.join(H, 'fr-index.json'), encoding='utf-8')); IX = ix if isinstance(ix, list) else ix['cities']
def xy(p, k): return (p[1]*k*111320, p[0]*111320)
def along(pts): # the line in metres: points, distance so far at each
    k = math.cos(math.radians(pts[0][0])); P = [xy(p, k) for p in pts]; c = [0.0]
    for a, b in zip(P, P[1:]): c.append(c[-1] + math.hypot(b[0]-a[0], b[1]-a[1]))
    return P, c, k
def proj(P, c, q): # the nearest point of the line to q: metres off, metres along, the point
    best = (9e9, 0, None)
    for i in range(1, len(P)):
        a, b = P[i-1], P[i]; dx, dy = b[0]-a[0], b[1]-a[1]; L2 = dx*dx + dy*dy
        t = max(0, min(1, ((q[0]-a[0])*dx + (q[1]-a[1])*dy)/L2)) if L2 else 0; x, y = a[0] + dx*t, a[1] + dy*t; d = math.hypot(q[0]-x, q[1]-y)
        if d < best[0]: best = (d, c[i-1] + math.sqrt(L2)*t if c else 0, (x, y))
    return best
def starts(hw, phase): # start times through the day: peak, daytime, evening headways (minutes)
    out = []; t = 6*3600 + phase
    while t <= 23*3600:
        out.append(int(t)); h = t/3600; t += 60*(hw[0] if 7 <= h < 9.5 or 17 <= h < 19.5 else hw[2] if h >= 21 else hw[1])
    return out
only = set(sys.argv[1:]); tot = collections.Counter(); today = datetime.date.today()
for e in sorted(IX, key=lambda e: -min(W['cities'], key=lambda c: (c[1]-(e.get('ctr') or [0, 0])[0])**2 + (c[2]-(e.get('ctr') or [0, 0])[1])**2)[3] if e['id'].startswith('xw-') else 0): # the biggest cities first: a line shared with a suburb's file is the city's
    city = e['id']
    if not city.startswith('xw-') or only and city not in only: continue
    ctr = e.get('ctr') or [(e['box'][0] + e['box'][2])/2, (e['box'][1] + e['box'][3])/2]; c = min(W['cities'], key=lambda c: (c[1]-ctr[0])**2 + (c[2]-ctr[1])**2); g = G.get(f'{c[0]}|{c[4]}'); cc, pop = c[4], c[3]
    f = os.path.join(H, city + '.json'); d = json.load(open(f, encoding='utf-8')); S0 = d.get('sched'); had = bool(S0 and any('e' in p for p in S0['patterns']))
    if S0 and had: # (run again: last time's estimates out first)
        keep = [i for i, p in enumerate(S0['patterns']) if 'e' not in p]; m = {o: n for n, o in enumerate(keep)}
        if 'listsD' in S0: S0 = None
        else:
            S0['patterns'] = [S0['patterns'][i] for i in keep]; S0['lists'] = [[[m[pi], t] for pi, t in L if pi in m] for L in S0['lists']]
            if not S0['patterns']: S0 = None
    real = {(p['line'], p['kind']) for p in S0['patterns']} if S0 else set(); P = []
    if g is not None and cc not in SKIP and e['name'] not in OFF and c[0] not in OFF:
        m = g[3]; sub = m.get('SUBWAY', 0) + m.get('METRO', 0); trm = m.get('TRAM', 0) + sub
        names = collections.defaultdict(list)
        for l in d['lines']: # a line with a real timetable: nothing estimated along the same track (Delhi's line 4 shares most of line 3's)
            if (l['name'], l['kind']) in real and len(l['pts']) > 1: ALL.append((l['kind'], [min(p[0] for p in l['pts']) - .002, min(p[1] for p in l['pts']) - .003, max(p[0] for p in l['pts']) + .002, max(p[1] for p in l['pts']) + .003], l['pts']))
        for l in d['lines']:
            if l['kind'] in ('metro', 'tram') and (l['name'], l['kind']) not in real and len(l['pts']) > 1 and NOTC.get(l['name']) != e['name'] and not RIDE.search(l['name']): names[(l['name'], l['kind'])].append(l)
        nm = len({k for k in names if k[1] == 'metro'})
        for (name, kind), V in sorted(names.items()):
            if kind == 'metro' and not (sub < 2 or sub < 2*nm): continue
            if kind == 'tram' and not (trm < 2 and pop >= 300000): continue
            hw = ((4, 6, 8) if pop >= 5e6 else (5, 7, 10) if pop >= 1.5e6 else (7, 10, 12)) if kind == 'metro' else ((8, 10, 15) if pop >= 1e6 else (10, 12, 15))
            v, dwell, minL = (11.5, 25, 4000) if kind == 'metro' else (6.5, 20, 3000)
            if SLOW.search(name): hw, v = (10, 12, 15), 16
            for l in sorted(V, key=lambda l: -len(l['pts'])):
                Pm, cum, k = along(l['pts'])
                if cum[-1] < minL: continue
                lo = [min(p[0] for p in l['pts']) - .002, min(p[1] for p in l['pts']) - .003, max(p[0] for p in l['pts']) + .002, max(p[1] for p in l['pts']) + .003]
                smp = l['pts'][::max(1, len(l['pts'])//40)]; twin = False
                for kd, bx, pts in ALL: # most of it within 80 m of one already taken: one pattern each way does for both
                    if kd != kind or bx[0] > lo[2] or bx[2] < lo[0] or bx[1] > lo[3] or bx[3] < lo[1]: continue
                    KP = [xy(p, k) for p in pts]
                    if sum(1 for q in smp if proj(KP, None, xy(q, k))[0] < 80) >= 0.7*len(smp): twin = True; break
                if twin: continue
                ALL.append((kind, lo, l['pts'])); st = []
                for s in d.get('stations', []):
                    if not (lo[0] < s[2] < lo[2] and lo[1] < s[3] < lo[3]) or not any(r[0] == name and r[2] == kind for r in s[4]): continue
                    dd, at, pt = proj(Pm, cum, xy((s[2], s[3]), k))
                    if dd < 150: st.append((at, pt, s[1]))
                st.sort(); stops = []
                for s in st:
                    if not stops or s[0] - stops[-1][0] > 250: stops.append(s)
                if len(stops) < 4: continue
                for seq in (stops, [(stops[-1][0] - s[0], s[1], s[2]) for s in reversed(stops)]):
                    off = [0]
                    for a, b in zip(seq, seq[1:]): off.append(off[-1] + int((b[0]-a[0])/v) + dwell)
                    P.append({'line': name, 'col': l['col'], 'kind': kind, 'stops': [[round(s[1][1]/111320, 5), round(s[1][0]/k/111320, 5)] for s in seq], 'off': off, 'dest': seq[-1][2], 'e': hw[1], '_hw': hw})
    if not P and not had: continue
    tz = (S0 or {}).get('tz') or zone(cc, c[2], c[0])
    if S0: # with a real timetable for other lines: the estimates join each day's list
        n0 = len(S0['patterns'])
        for L in S0['lists']:
            for i, p in enumerate(P): L += [[n0 + i, t] for t in starts(p['_hw'], zlib.crc32((p['line'] + str(i)).encode()) % (p['_hw'][1]*60))]
            L.sort()
        for p in P: del p['_hw']
        S0['patterns'] += P; n = S0
    elif P: # estimates only: start times kept compact (the page's listsD), the same every day
        o = {}
        for i, p in enumerate(P):
            t = starts(p['_hw'], zlib.crc32((p['line'] + str(i)).encode()) % (p['_hw'][1]*60)); b36 = lambda x: (lambda f: f(f, x))(lambda f, x: '0' if x == 0 else (f(f, x//36) if x >= 36 else '') + '0123456789abcdefghijklmnopqrstuvwxyz'[x % 36])
            o[str(i)] = ','.join(b36(a - b) for a, b in zip(t, [0] + t)); del p['_hw']
        n = {'patterns': P, 'days': {(today + datetime.timedelta(days=k)).strftime('%Y%m%d'): 0 for k in range(7)}, 'listsD': [o], 'tz': tz}
    else: n = None
    if n: d['sched'] = n
    else: d.pop('sched', None)
    json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    g2 = os.path.join(S, city + '.json')
    if n: json.dump(n, open(g2, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    elif os.path.exists(g2): os.remove(g2)
    if P: tot[cc] += 1; tot['lines'] += len({(p['line'], p['kind']) for p in P}); print(city, cc, pop//1000, 'k', tz, '|', ' '.join(sorted({p['line'] + ('' if p['kind'] == 'metro' else '(t)') for p in P}))[:150], '|', os.path.getsize(f)//1024, 'KB')
print(dict(tot))
