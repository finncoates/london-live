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
import os, json, math, datetime, collections, zlib, time, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'world'); S = os.path.join(B, 'sched'); os.makedirs(S, exist_ok=True)
SKIP = set('jp us ca de fr it es at pt nl ie dk no fi si pl cz sg tw th kr au nz gb ch be se hk hu gr ro bg hr rs sk lt lv ee lu is'.split())
OFF = {'Mariupol', 'Kramatorsk', 'Horlivka', 'Avdiivka', 'Kostiantynivka', 'Druzhkivka', # at war: trams gone or unknown
       'Mecca', # (its metro runs for the week of the Hajj only)
       'Yangon', 'Natal', 'João Pessoa', 'Maceió', 'La Plata', 'Ulaanbaatar', 'Hamhung', # drawn as trams, really a few diesel trains a day
       'Ciudad Juárez', 'xw-istanbul', 'New Cairo'} # El Paso's streetcar, a minibus route (Istanbul's own file, tr-istanbul, has its metro), a monorail not yet open
FORCE = {'madrid': {'3'}, 'xw-hong-kong': {'Hong Kong Tramways Causeway Bay to Shek ', 'Hong Kong Tramways Happy Valley to Kenne', 'Hong Kong Tramways North Point to Shek T', 'Hong Kong Tramways Shau Kei Wan to Happy', 'Hong Kong Tramways Shau Kei Wan to Kenne', 'Hong Kong Tramways Shau Kei Wan to Sheun'}}
TRAMHW = {'xw-hong-kong': (3, 4, 6)} # trams far busier than a town's: Hong Kong's run a minute or two apart along the island (its six routes share one track, so two or three are estimated: see the twin rule) # one line with no timetable in a city that has one for the rest: Madrid's line 3 is not in Metro de Madrid's last open timetable
TOWNS = {'ru', 'kz', 'by', 'ua', 'dz'} # where even small towns have a real tram network
SMALL = {'sarajevo', 'xw-port-louis'}
# Suburban railways as busy as a metro with no open timetable, by name: minutes between trains (peak, daytime, evening), from what the railways say of themselves
TRAINS = {'xw-mumbai': {'W': (4, 5, 8), 'C': (4, 5, 8), 'H': (6, 8, 12), 'T': (10, 12, 15)}, # Western, Central, Harbour, Trans-Harbour (the Uran line's train or two an hour left out)
          'xw-buenos-aires': {'LM': (12, 15, 20), 'LGR': (15, 20, 30), 'LGR6': (12, 15, 20), 'LGR9': (15, 20, 30), 'LBS': (20, 20, 30)}, # Mitre, Roca and its branches, Belgrano Sur
          'xw-avellaneda': {'LGR7': (12, 20, 30)}, 'xw-berazategui': {'LGR5': (15, 24, 30)}, 'xw-gregorio-de-laferrere': {'LS': (10, 15, 20)}, 'xw-isidro-casanova': {'LU': (8, 12, 15)}, 'xw-caseros': {'TC': (20, 20, 30, 22)}, # Roca to Alejandro Korn and La Plata, Sarmiento, Urquiza, the Tren de la Costa
          'xw-jose-c-paz': {'LSM': (12, 18, 25), 'LBN': (8, 12, 20)}, # San Martín, Belgrano Norte
          'xw-vina-del-mar': {'Tren Limache': (8, 12, 18, 22.5)}, 'xw-concepcion': {'L1': (20, 30, 40, 22), 'L2': (12, 20, 30, 22)}, # EFE's trains along Valparaíso's bay, and the Biotren
          'xw-bologna': {'MEX': (8, 8, 11, 23.9)}, 'xw-brescia': {'Metropolitana': (4, 6, 10, 23.9)}, 'xw-bergamo': {'T1': (10, 15, 30, 22)}, 'xw-kosice': {n: (7, 10, 15, 22.5) for n in ('2', '3', '4', '6', '7', '9')}, 'xw-las-vegas': {'M': (6, 8, 10, 24)}, # no open timetable, in countries that otherwise have them
          'xw-ouargla': {"Tramway d'Ouargla": (10, 12, 15, 22)}, 'xw-qingpu': {'T1': (8, 10, 15, 22), 'T2': (8, 10, 15, 22)}, 'xw-jiaxing': {'1': (8, 10, 15, 21)}, 'xw-nanjing': {'QILIN': (10, 12, 15, 22)}, 'xw-hanyang': {'T1': (8, 10, 15, 22)}, 'xw-wuchang': {'L2': (8, 10, 15, 22)}, 'xw-tianhe': {'THP1': (8, 10, 12, 22.5)}, # trams in districts the list of cities gives no population
          'xw-duque-de-caxias': {'Santa Cruz': (10, 15, 20), 'Japeri': (15, 20, 30)}, # SuperVia
          'xw-cape-town': {'Southern Line': (15, 25, 40, 19.5), 'Northern Line': (20, 30, 40, 19.5), 'Central Line': (30, 40, 60, 19.5)}, # Metrorail Western Cape (the other cities' Metrorail is still too irregular)
          'xw-shanghai': {'Suburban Railway Airport Link Line': (12, 15, 20, 22)},
          'xw-ankara': {'B1': (15, 20, 30)}, # Başkentray, Sincan to Kayaş
          'xw-rio-de-janeiro': {'Deodoro': (10, 15, 20), 'Belford Roxo': (25, 30, 40), 'Saracuruna': (20, 25, 30)}, # SuperVia's lines as drawn (Santa Cruz's and Japeri's trains, beyond Deodoro, are not)
          'xw-sandton': {'North-South Commuter Line': (10, 20, 30, 20.5)}, 'xw-johannesburg': {'Airport Line': (12, 20, 30, 20.5)}, # the Gautrain (its East-West line shares the Airport line's track); Metrorail is too irregular to estimate
          'istanbul': {'Marmaray': (15, 15, 20)}, # Halkalı to Gebze every 15 minutes, as TCDD publishes (the Ataköy to Pendik short runs in between left out)
          'xw-moscow': {'14': (4, 8, 10), 'D1': (6, 10, 15), 'D2': (6, 10, 15), 'D3': (10, 15, 20), 'D4': (10, 15, 20)}} # the Central Circle and the Diameters
# Metros known to run far more often than a city of their size usually does (a Moscow train is 90 seconds behind the last at the peak)
MAXKM = {'xw-gregorio-de-laferrere': 40, 'xw-jose-c-paz': 75} # (a name shared with a country branch of a few trains a day: the Sarmiento's beyond Moreno)
HWX = {('xw-bologna', 'MEX'): ((8, 8, 11, 23.9), 13), ('xw-guangzhou', 'APM'): ((4, 5, 7, 23), 9), ('xw-pudong', 'Maglev'): ((15, 15, 20, 21.7), 62), ('xw-changsha', 'Maglev'): ((12, 12, 15, 22.5), 20)} # (two maglevs of two and three stations: minutes between trains, metres a second)
VFAST = {'xw-shanghai': 24, 'xw-sandton': 26, 'xw-johannesburg': 24} # express railways: metres a second between stations (the Gautrain: Hatfield to Park in 42 minutes)
FAST = {'xw-moscow': (2, 3, 4), 'xw-saint-petersburg': (3, 4, 5)} # Tren Nos # a tram network proper in a town under 300,000
NOT = {'ESFECO', 'Dois Irmãos', 'Paula Mattos', 'Aeromovel', 'T1', 'T14'} # Rio's rack railway and heritage trams, a theme park's ride, Hanoi's lines not yet open (the names only where they are: see NOTC; Delhi's 4 is the Vaishali branch, which its real timetable runs as line 3)
NOTC = {'4': 'Delhi', 'ESFECO': 'Rio de Janeiro', 'Dois Irmãos': 'Rio de Janeiro', 'Paula Mattos': 'Rio de Janeiro', 'Aeromovel': 'Jakarta', 'T1': 'Hanoi', 'T14': 'Hanoi'}
import re; RIDE = re.compile(r'sightseeing|expo|tourist|heritage|观光|旅游', re.I) # rides, not transport
SLOW = re.compile(r'RapidX|Intercity|城际|市域|^S\d') # regional express lines: every 10 to 15 minutes, not a metro's 5
DONE = set(); OWNL = {}
ALL = [] # every line taken so far, any city: (kind, box, points): the same track again (the other direction, another name for the line, a neighbouring city's copy) is left out
TZ = {'it': 'Europe/Rome', 'sk': 'Europe/Bratislava', 'us': 'America/Los_Angeles', 'cn': 'Asia/Shanghai', 'ir': 'Asia/Tehran', 'in': 'Asia/Kolkata', 've': 'America/Caracas', 'ar': 'America/Argentina/Buenos_Aires', 'kp': 'Asia/Pyongyang', 'uz': 'Asia/Tashkent', 'kz': 'Asia/Almaty', 'by': 'Europe/Minsk',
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
    while t <= (hw[3] if len(hw) > 3 else 23)*3600: # (a fourth number: the hour of the last train, where it is well before 11 pm)
        out.append(int(t)); h = t/3600; t += 60*(hw[0] if 7 <= h < 9.5 or 17 <= h < 19.5 else hw[2] if h >= 21 else hw[1])
    return out
only = set(sys.argv[1:]); tot = collections.Counter(); today = datetime.date.today()
def probe(la, lo): # what the shared timetable has around a point at Monday noon there (as world_gaps.py)
    f = lambda t: t.strftime('%Y-%m-%dT%H:%M:%SZ'); t = datetime.datetime(2026, 12, 14, 12, tzinfo=datetime.timezone.utc) - datetime.timedelta(hours=round(lo/15))
    u = f'https://api.transitous.org/api/v1/map/trips?min={la-.06:.3f},{lo-.07:.3f}&max={la+.06:.3f},{lo+.07:.3f}&startTime={f(t)}&endTime={f(t + datetime.timedelta(minutes=1))}&zoom=14'
    d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'london-live-map/1.0'}), timeout=60)); time.sleep(0.5); return dict(collections.Counter(x['mode'] for x in d))
def centre(e): return e.get('ctr') or [(e['box'][0] + e['box'][2])/2, (e['box'][1] + e['box'][3])/2]
def near(e): c = centre(e); return min(W['cities'], key=lambda w: (w[1]-c[0])**2 + (w[2]-c[1])**2)
# (and the cities built with Europe's, <cc>-<city>.json, in countries with no shared timetable for them: Istanbul's and Baku's metros, Lviv's trams)
OWN = {e['id'] for e in IX if not e['id'].startswith('xw-') and os.path.basename(e['url'])[2:3] == '-' and os.path.basename(e['url'])[:2] not in SKIP | {'uk', 'cy', 'ad', 'mc', 'md', 'mk', 'al'}}
for e in sorted(IX, key=lambda e: -near(e)[3] if e['id'].startswith('xw-') or e['id'] in OWN or e['id'] in FORCE else 0): # the biggest cities first: a line shared with a suburb's file is the city's
    city = e['id']; own = city in OWN or city in FORCE
    if not (city.startswith('xw-') or own) or only and city not in only: continue
    if e['url'] in DONE: continue # (one file under two names: Zhuhai's and Macau's)
    DONE.add(e['url']); f = os.path.join(H, os.path.basename(e['url'])); d = json.load(open(f, encoding='utf-8')); S0 = d.get('sched'); had = bool(S0 and any('e' in p for p in S0['patterns']))
    if own: # (its place: the middle of its metro and tram stations, not of its box, and the country its file is named for)
        if city not in FORCE and (S0 and not had or not any(l['kind'] in ('metro', 'tram') for l in d['lines'])): continue # (a timetable baked in already by Europe's build: left alone)
        P0 = sorted((s[2], s[3]) for s in d.get('stations', []) if any(r[2] in ('metro', 'tram') for r in s[4])) or [tuple(centre(e))]; ctr = [P0[len(P0)//2][0], sorted(p[1] for p in P0)[len(P0)//2]]
        c = min(W['cities'], key=lambda w: (w[1]-ctr[0])**2 + (w[2]-ctr[1])**2); cc, pop = os.path.basename(f)[:2], c[3]; k = f'{city}|{cc}|own'; g = G.get(k)
        if city in FORCE: g = [cc, '', pop, {}]
        if g is None:
            try: g = G[k] = [cc, '', pop, probe(*ctr)]; json.dump(G, open(os.path.join(B, 'gaps.json'), 'w', encoding='utf-8'), ensure_ascii=False)
            except Exception as x: print(city, 'probe failed', str(x)[:60]); continue
    else: ctr = centre(e); c = near(e); g = G.get(f'{c[0]}|{c[4]}') or (city in TRAINS and [c[4], '', c[3], {}] or None); cc, pop = c[4], c[3] # (a town not probed, with a railway named in TRAINS: Sandton)
    if g is None and had: # (a file renamed since it was probed, Guadalupe's to Monterrey's: asked again, or its estimates would go)
        try: g = G[f'{c[0]}|{c[4]}'] = [cc, '', pop, probe(*ctr)]; json.dump(G, open(os.path.join(B, 'gaps.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        except Exception as x: print(city, 'probe failed', str(x)[:60]); continue
    if S0 and had: # (run again: last time's estimates out first)
        keep = [i for i, p in enumerate(S0['patterns']) if 'e' not in p]; m = {o: n for n, o in enumerate(keep)}
        if 'listsD' in S0: S0 = None
        else:
            S0['patterns'] = [S0['patterns'][i] for i in keep]; S0['lists'] = [[[m[pi], t] for pi, t in L if pi in m] for L in S0['lists']]
            if not S0['patterns']: S0 = None
    real = {(p['line'], p['kind']) for p in S0['patterns']} if S0 else set(); P = []
    if cc == 'dz' and g: g = [*g[:3], {k: v for k, v in g[3].items() if k != 'TRAM'}] # (the shared timetable answers with Milan's trams anywhere in Algeria)
    if g is not None and (cc not in SKIP or city in FORCE or city in TRAINS) and e['name'] not in OFF and city not in OFF and (own or c[0] not in OFF):
        m = g[3]; sub = m.get('SUBWAY', 0) + m.get('METRO', 0); trm = m.get('TRAM', 0) + m.get('SUBWAY', 0) # ('METRO' is how it gives suburban trains: Rabat's trams were left out for two of those)
        names = collections.defaultdict(list)
        for l in d['lines']: # a line with a real timetable: nothing estimated along the same track (Delhi's line 4 shares most of line 3's)
            if (l['name'], l['kind']) in real and len(l['pts']) > 1: ALL.append((l['kind'], [min(p[0] for p in l['pts']) - .002, min(p[1] for p in l['pts']) - .003, max(p[0] for p in l['pts']) + .002, max(p[1] for p in l['pts']) + .003], l['pts']))
        for l in d['lines']:
            if (l['kind'] in ('metro', 'tram') and (cc not in SKIP or city in FORCE) or l['name'] in TRAINS.get(city, ())) and (l['name'], l['kind']) not in real and len(l['pts']) > 1 and NOTC.get(l['name']) != e['name'] and not RIDE.search(l['name']) and (city not in FORCE or l['name'] in FORCE[city]): names[(l['name'], l['kind'])].append(l)
        nm = len({k for k in names if k[1] == 'metro'})
        for (name, kind), V in sorted(names.items()):
            if kind == 'metro' and not (sub < 2 or sub < 2*nm): continue
            if kind == 'tram' and name not in TRAINS.get(city, ()) and not (trm < 2 and (pop >= 300000 or city in SMALL or cc in TOWNS)): continue
            if name in TRAINS.get(city, ()): hw = TRAINS[city][name]
            elif kind == 'tram' and city in TRAMHW: hw = TRAMHW[city]
            else: hw = kind == 'metro' and FAST.get(city) or ((4, 6, 8) if pop >= 5e6 else (5, 7, 10) if pop >= 1.5e6 else (7, 10, 12)) if kind == 'metro' else ((8, 10, 15) if pop >= 1e6 else (10, 12, 15) if pop >= 300000 else (12, 15, 20))
            v, dwell, minL = (11.5, 25, 4000) if kind == 'metro' else (14, 30, 8000) if kind == 'train' else (6.5, 20, 3000)
            if SLOW.search(name) and kind != 'train': hw, v = (10, 12, 15), 16
            if kind == 'train' and city in VFAST: v = VFAST[city]
            if (city, name) in HWX: (hw, v), minL = HWX[city, name], 3000
            if kind == 'tram' and city in TRAMHW: v = 4 # (and slower: Hong Kong's take over an hour end to end)
            for l in sorted(V, key=lambda l: -len(l['pts'])):
                Pm, cum, k = along(l['pts'])
                if cum[-1] < minL or cum[-1] > MAXKM.get(city, 999)*1000: continue
                lo = [min(p[0] for p in l['pts']) - .002, min(p[1] for p in l['pts']) - .003, max(p[0] for p in l['pts']) + .002, max(p[1] for p in l['pts']) + .003]
                smp = l['pts'][::max(1, len(l['pts'])//40)]; twin = False; named = name in TRAINS.get(city, ())
                for kd, bx, pts in (OWNL.setdefault((city, name), []) if named else ALL): # most of it within 80 m of one already taken: one pattern each way does for both
                    if kd != kind or bx[0] > lo[2] or bx[2] < lo[0] or bx[1] > lo[3] or bx[3] < lo[1]: continue
                    KP = [xy(p, k) for p in pts]
                    if sum(1 for q in smp if proj(KP, None, xy(q, k))[0] < 80) >= 0.7*len(smp): twin = True; break
                if twin: continue
                ALL.append((kind, lo, l['pts'])); st = []
                if named: OWNL[city, name].append((kind, lo, l['pts'])) # (a railway named in TRAINS is there by choice: only its own other direction is a twin. The Roca's Alejandro Korn trains share half their track with the Ezeiza ones)
                for s in d.get('stations', []):
                    if not (lo[0] < s[2] < lo[2] and lo[1] < s[3] < lo[3]) or not any(r[0] == name and r[2] == kind for r in s[4]): continue
                    dd, at, pt = proj(Pm, cum, xy((s[2], s[3]), k))
                    if dd < 150: st.append((at, pt, s[1]))
                st.sort(); stops = []
                for s in st:
                    if not stops or s[0] - stops[-1][0] > 250: stops.append(s)
                if len(stops) < (2 if (city, name) in HWX else 3 if kind == 'train' else 4): print('  ', city, name, len(stops), 'stations only'); continue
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
