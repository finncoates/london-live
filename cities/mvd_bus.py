# Montevideo's city buses (STM): the council publishes when every bus passes every stop, the stops and the routes, in files of
# its own (datos-abiertos.montevideo.gub.uy, renewed daily) -> a GTFS for bus_cities.py. The shared timetable has Uruguay's
# long-distance buses alone, which looked like a city with 187 buses (14 Dec 2026).
#   python cities/mvd_bus.py && python cities/bus_cities.py montevideo && python cities/bs_net.py montevideo && python cities/pack.py
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, io, csv, math, struct, zipfile, datetime, collections, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'mvd'); os.makedirs(B, exist_ok=True); Z = os.path.join(H, '.build', 'buses'); os.makedirs(Z, exist_ok=True)
def get(u, f=None):
    b = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'london-live-map/1.0'}), timeout=300).read()
    if f: open(os.path.join(B, f), 'wb').write(b)
if '--kept' not in sys.argv:
    for a, f in (('uptu_pasada_variante', 'pv.zip'), ('uptu_pasada_circular', 'pc.zip')): get(f'https://datos-abiertos.montevideo.gub.uy/{a}.zip', f)
    for t in ('v_uptu_paradas', 'v_uptu_lsv', 'v_uptu_lsv_destinos', 'uptu_variante_no_maximal'): get(f'https://intgis.montevideo.gub.uy/sit/php/common/datos/generar_zip2.php?nom_tab={t}&tipo=gis'); get(f'https://intgis.montevideo.gub.uy/sit/tmp/{t}.zip', t + '.zip')
def utm(x, y): # zone 21 south -> latitude, longitude
    a, f, k0 = 6378137.0, 1/298.257223563, .9996; e2 = f*(2 - f); ep = e2/(1 - e2); x -= 500000; y -= 10000000; M = y/k0; mu = M/(a*(1 - e2/4 - 3*e2**2/64 - 5*e2**3/256)); e1 = (1 - math.sqrt(1 - e2))/(1 + math.sqrt(1 - e2))
    p = mu + (3*e1/2 - 27*e1**3/32)*math.sin(2*mu) + (21*e1**2/16 - 55*e1**4/32)*math.sin(4*mu) + 151*e1**3/96*math.sin(6*mu); C = ep*math.cos(p)**2; T = math.tan(p)**2; N = a/math.sqrt(1 - e2*math.sin(p)**2); R = a*(1 - e2)/(1 - e2*math.sin(p)**2)**1.5; D = x/(N*k0)
    la = p - N*math.tan(p)/R*(D**2/2 - (5 + 3*T + 10*C - 4*C**2 - 9*ep)*D**4/24 + (61 + 90*T + 298*C + 45*T**2 - 252*ep - 3*C**2)*D**6/720); lo = (D - (1 + 2*T + C)*D**3/6 + (5 - 2*C + 28*T - 3*C**2 + 8*ep + 24*T**2)*D**5/120)/math.cos(p)
    return round(math.degrees(la), 6), round(-57 + math.degrees(lo), 6)
def table(t): # a shapefile's rows, and its lines
    z = zipfile.ZipFile(os.path.join(B, t + '.zip')); b = z.read(t + '.dbf'); n, h, r = struct.unpack('<IHH', b[4:12]); F = []; i = 32; out = []
    while b[i] != 13: F.append((b[i:i+11].split(b'\0')[0].decode(), b[i+16])); i += 32
    for k in range(n):
        p = h + k*r + 1; d = {}
        for f, l in F: d[f] = b[p:p+l].decode('utf-8', 'replace').strip(); p += l
        out.append(d)
    s = z.read(t + '.shp'); i = 100; G = []
    while i < len(s):
        L = struct.unpack('>I', s[i+4:i+8])[0]*2; c = s[i+8:i+8+L]; i += 8 + L; ty = struct.unpack('<I', c[:4])[0]
        if ty in (3, 13, 23): np, nq = struct.unpack('<II', c[36:44]); o = 44 + 4*np; G.append([struct.unpack('<dd', c[o+16*k:o+16*k+16]) for k in range(nq)])
        else: G.append(None)
    return out, G
nice = lambda s: ' '.join(w if any(c.isdigit() for c in w) else w.lower() if w.lower() in ('y', 'de', 'del', 'la', 'el', 'los', 'las') and i else w[:1].upper() + w[1:].lower() for i, w in enumerate(s.split()))
P, _ = table('v_uptu_paradas'); ST = {int(r['COD_UBIC_P']): (*utm(float(r['X']), float(r['Y'])), nice(r['CALLE']) + (' / ' + nice(r['ESQUINA']) if r['ESQUINA'] else '')) for r in P}; line = {int(r['COD_VARIAN']): r['DESC_LINEA'] for r in P}
R, G = table('v_uptu_lsv'); SH = {int(r['COD_VARIAN']): [utm(*p) for p in g] for r, g in zip(R, G) if g}; line.update({int(r['COD_VARIAN']): r['DESC_LINEA'] for r in R})
R, G = table('v_uptu_lsv_destinos'); DE = {}
for r, g in zip(R, G):
    for k in ('COD_VAR_01', 'COD_VARIAN'):
        if r[k].lstrip('-').isdigit():
            v = int(r[k]); DE.setdefault(v, nice(r['DESC_DESTI'])); line.setdefault(v, r['DESC_LINEA'])
            if g and v not in SH: SH[v] = [utm(*p) for p in g]
            break
for r, _ in zip(*table('uptu_variante_no_maximal')): # (short runs of a longer route)
    v, m = int(r['COD_VARIAN']), int(r['COD_VAR_01'])
    if m in line: line.setdefault(v, line[m])
    if m in SH: SH.setdefault(v, SH[m])
mins = lambda x: int(x)//100*60 + int(x) % 100; T = collections.defaultdict(list)
def rows(f): z = zipfile.ZipFile(os.path.join(B, f)); return csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), 'latin-1'), delimiter=';')
for r in rows('pv.zip'): T[int(r['tipo_dia']), 'v', int(r['cod_variante']), int(r['frecuencia'])].append((0, int(r['ordinal']), int(r['cod_ubic_parada']), mins(r['hora']), int(r['cod_variante'])))
for r in rows('pc.zip'): T[int(r['tipo_dia']), 'c', int(r['cod_circular']), int(r['frecuencia'])].append((int(r['parte']), int(r['ordinal']), int(r['cod_ubic_parada']), mins(r['hora']), int(r['cod_variante'])))
print(len(ST), 'stops', len(SH), 'routes drawn', len(T), 'journeys')
O = {n: io.StringIO() for n in ('agency.txt', 'routes.txt', 'trips.txt', 'stops.txt', 'stop_times.txt', 'shapes.txt', 'calendar.txt')}; w = {n: csv.writer(s) for n, s in O.items()}; t0 = datetime.date.today() - datetime.timedelta(days=7); hms = lambda m: f'{m//60:02d}:{m%60:02d}:00'
w['agency.txt'].writerows([['agency_id', 'agency_name', 'agency_url', 'agency_timezone'], ['1', 'STM Montevideo', 'https://montevideo.gub.uy', 'America/Montevideo']]); w['routes.txt'].writerow(['route_id', 'agency_id', 'route_short_name', 'route_long_name', 'route_type']); w['trips.txt'].writerow(['route_id', 'service_id', 'trip_id', 'trip_headsign', 'shape_id'])
w['stops.txt'].writerow(['stop_id', 'stop_name', 'stop_lat', 'stop_lon']); w['stop_times.txt'].writerow(['trip_id', 'arrival_time', 'departure_time', 'stop_id', 'stop_sequence']); w['shapes.txt'].writerow(['shape_id', 'shape_pt_lat', 'shape_pt_lon', 'shape_pt_sequence']); w['calendar.txt'].writerow(['service_id', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday', 'start_date', 'end_date'])
for k, d in (('1', '1111100'), ('2', '0000010'), ('3', '0000001')): w['calendar.txt'].writerow([k, *d, t0.strftime('%Y%m%d'), (t0 + datetime.timedelta(days=200)).strftime('%Y%m%d')])
used, shp, rt, n, bad, why = set(), {}, set(), 0, 0, collections.Counter()
for (day, ty, code, fr), v in T.items():
    v = sorted(v); v = [x for i, x in enumerate(v) if x[2] in ST and (not i or x[2] != v[i-1][2])]
    if len(v) < 3: bad += 1; why[ty + ' few stops'] += 1; continue
    ln = line.get(v[0][4])
    if not ln: bad += 1; why[ty + ' no line'] += 1; continue
    t, o = [], 0
    for x in v:
        while t and x[3] + o < t[-1] - 120: o += 1440
        t.append(max(x[3] + o, t[-1] if t else 0))
    if t[-1] - t[0] > 240: bad += 1; why[ty + ' too long'] += 1; continue
    vs = tuple(dict.fromkeys(x[4] for x in v)); s = '-'.join(map(str, vs))
    if s not in shp:
        q = [p for a in vs for p in SH.get(a, [])]; shp[s] = bool(q) and all(a in SH for a in vs)
        if shp[s]: w['shapes.txt'].writerows([s, *p, i] for i, p in enumerate(q))
    if ln not in rt: rt.add(ln); w['routes.txt'].writerow([ln, '1', ln, '', '3'])
    i = f'{day}{ty}{code}_{fr}'; n += 1; w['trips.txt'].writerow([ln, str(day), i, DE.get(vs[-1]) or ST[v[-1][2]][2], s if shp[s] else ''])
    # (times are whole minutes: spread over the stops that share one)
    k = 0
    while k < len(v):
        j = k
        while j < len(v) and t[j] == t[k]: j += 1
        for m in range(k, j): sec = t[k]*60 + 60*(m - k)//(j - k); used.add(v[m][2]); w['stop_times.txt'].writerow([i, *[f'{sec//3600:02d}:{sec//60%60:02d}:{sec%60:02d}']*2, v[m][2], m + 1])
        k = j
for s in used: w['stops.txt'].writerow([s, ST[s][2], ST[s][0], ST[s][1]])
with zipfile.ZipFile(os.path.join(Z, 'montevideo.zip'), 'w', zipfile.ZIP_DEFLATED) as a:
    for n2, s in O.items(): a.writestr(n2, s.getvalue())
print(n, 'journeys written,', bad, 'left out', dict(why), len(rt), 'lines,', sum(shp.values()), 'of', len(shp), 'routes with their streets')
