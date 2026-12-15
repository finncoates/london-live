# City buses the shared timetable (Transitous) hasn't got, from each operator's own open timetable (Mobility Database's
# mirror): one file a city, cities/bs-<city>.json, with its stops, and its entry in fr-index.json. The page runs the buses
# along their road shapes and the stops' boards from it (bus_bake.py).
#   python cities/bus_cities.py [city …]
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, json, urllib.request, zipfile, csv, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from bus_bake import bake
H = os.path.dirname(os.path.abspath(__file__)); Z = os.path.join(H, '.build', 'buses'); os.makedirs(Z, exist_ok=True)
C = { # id: (name, operator, feed, zone, middle[, its live network in index.html, which these give way to])
 'guadalajara': ('Guadalajara', 'Mi Transporte', 'mdb-3632', 'America/Mexico_City', [20.672, -103.338]),
 'new-orleans': ('New Orleans', 'RTA New Orleans', 'ntd-60032', 'America/Chicago', [29.955, -90.07]),
 'tampa': ('Tampa', 'HART', 'mdb-325', 'America/New_York', [27.95, -82.457]),
 'st-petersburg-fl': ('St Petersburg', 'PSTA', 'https://psta.net/latest/google_transit.zip', 'America/New_York', [27.77, -82.64]),
 'oklahoma-city': ('Oklahoma City', 'EMBARK', 'mdb-2062', 'America/Chicago', [35.468, -97.516]),
 'tulsa': ('Tulsa', 'MetroLink Tulsa', 'tld-235', 'America/Chicago', [36.154, -95.99]),
 'buffalo': ('Buffalo', 'NFTA Metro', 'tld-401', 'America/New_York', [42.886, -78.878]),
 'birmingham-al': ('Birmingham', 'MAX Transit', 'mdb-3434', 'America/Chicago', [33.52, -86.81]),
 'jacksonville': ('Jacksonville', 'JTA', 'tld-764', 'America/New_York', [30.33, -81.66]),
 # Milwaukee's MCTS: the mirror's copy ended in August 2025, and its own page asks for its developer terms to be accepted first
 'columbus': ('Columbus', 'COTA', 'mdb-404', 'America/New_York', [39.961, -83.0]),
 'fresno': ('Fresno', 'FAX', 'mdb-90', 'America/Los_Angeles', [36.737, -119.787]),
 'boise': ('Boise', 'Valley Regional Transit', 'mdb-142', 'America/Boise', [43.615, -116.202]),
 'omaha': ('Omaha', 'Metro Omaha', 'mdb-2261', 'America/Chicago', [41.257, -95.934]),
 'des-moines': ('Des Moines', 'DART Des Moines', 'mdb-193', 'America/Chicago', [41.586, -93.625]),
 'providence': ('Providence', 'RIPTA', 'mdb-624', 'America/New_York', [41.824, -71.413], 'Rhode Island Public Transit Authority'),
 'hartford': ('Hartford', 'CTtransit', 'mdb-553', 'America/New_York', [41.764, -72.685], 'Connecticut Transit'),
 'anchorage': ('Anchorage', 'People Mover', 'mdb-225', 'America/Anchorage', [61.217, -149.9]),
 'saskatoon': ('Saskatoon', 'Saskatoon Transit', 'mdb-3503', 'America/Regina', [52.133, -106.67]),
 'delhi': ('Delhi', 'Delhi buses', 'mdb-3666', 'Asia/Kolkata', [28.632, 77.22]),
 'mumbai': ('Mumbai', 'BEST and KDMT', 'mdb-3138', 'Asia/Kolkata', [19.0, 72.85]),
 'chennai': ('Chennai', 'MTC Chennai', 'mdb-3360', 'Asia/Kolkata', [13.08, 80.27]),
 'pune': ('Pune', 'PMPML', 'mdb-3137', 'Asia/Kolkata', [18.52, 73.85]),
 'ahmedabad': ('Ahmedabad', 'AMTS and Janmarg', 'mdb-3131', 'Asia/Kolkata', [23.02, 72.57]),
 'rajkot': ('Rajkot', 'Rajkot Rajpath', 'mdb-3142', 'Asia/Kolkata', [22.3, 70.8]),
 'kochi': ('Kochi', 'Kochi buses and boats', 'mdb-1835', 'Asia/Kolkata', [9.97, 76.28]),
 'athens': ('Athens', 'OASA', 'mdb-3220', 'Europe/Athens', [37.98, 23.73]),
 'izmir': ('İzmir', 'ESHOT', 'mdb-1823', 'Europe/Istanbul', [38.42, 27.14]),
 'dubai': ('Dubai', 'RTA Dubai', 'mdb-3359', 'Asia/Dubai', [25.2, 55.27]),
 'casablanca': ('Casablanca', 'Casabus', 'mdb-3463', 'Africa/Casablanca', [33.59, -7.61]),
 'mexico-city': ('Mexico City', 'Metrobús, RTP, trolleybuses and corridors', 'mdb-1830', 'America/Mexico_City', [19.43, -99.13]),
 'guatemala-city': ('Guatemala City', 'Transmetro and TuBus', 'mdb-3702', 'America/Guatemala', [14.63, -90.51]),
 'fortaleza': ('Fortaleza', 'Etufor', 'mdb-3692', 'America/Fortaleza', [-3.73, -38.52]),
 'cali': ('Cali', 'MIO', 'mdb-3356', 'America/Bogota', [3.44, -76.52]),
 'porto-alegre': ('Porto Alegre', 'EPTC', 'mdb-7', 'America/Sao_Paulo', [-30.03, -51.22]),
 'aguascalientes': ('Aguascalientes', 'YoVoy', 'mdb-3111', 'America/Mexico_City', [21.88, -102.29]),
 'merida': ('Mérida', 'Va y Ven', 'mdb-3650', 'America/Merida', [20.97, -89.62]),
 'kinshasa': ('Kinshasa', 'Kinshasa buses and taxis', 'mdb-1964', 'Africa/Kinshasa', [-4.33, 15.31]),
 'kigali': ('Kigali', 'Kigali buses', 'mdb-1961', 'Africa/Kigali', [-1.95, 30.06]),
 'kampala': ('Kampala', 'Kampala taxis and buses', 'mdb-1813', 'Africa/Kampala', [0.31, 32.58]),
 'harare': ('Harare', 'Harare kombis', 'mdb-1960', 'Africa/Harare', [-17.83, 31.05]), # (its zip holds two zips: the kombis' one goes in .build/buses/harare.zip by hand; WhereIsMyTransport's 2018 survey for the World Bank)
 # Douala's (mdb-2077) is a survey with each route run once: no timetable to run
 'freetown': ('Freetown', 'Freetown poda-podas and buses', 'mdb-1812', 'Africa/Freetown', [8.48, -13.23]),
 'curitiba': ('Curitiba', 'URBS', 'mdb-3225', 'America/Sao_Paulo', [-25.43, -49.27]),
 'mexico-state': ('Toluca', 'State of Mexico buses', 'mdb-2865', 'America/Mexico_City', [19.29, -99.65]),
 'seremban': ('Seremban', 'BAS.MY Seremban', 'mdb-3162', 'Asia/Kuala_Lumpur', [2.73, 101.94]),
 'seremban-b': ('Seremban', 'BAS.MY Seremban', 'mdb-3163', 'Asia/Kuala_Lumpur', [2.73, 101.94]),
 'alor-setar': ('Kangar', 'BAS.MY Kangar and Alor Setar', 'mdb-3157', 'Asia/Kuala_Lumpur', [6.441, 100.198]),
 'sungai-petani': ('Alor Setar', 'BAS.MY Alor Setar', 'mdb-3158', 'Asia/Kuala_Lumpur', [6.12, 100.37]),
 'malacca': ('Malacca', 'BAS.MY Melaka', 'mdb-3164', 'Asia/Kuala_Lumpur', [2.2, 102.25]),
 'kota-bharu': ('Kota Bharu', 'BAS.MY Kota Bharu', 'mdb-3159', 'Asia/Kuala_Lumpur', [6.13, 102.24]),
 'kuala-terengganu': ('Kuala Terengganu', 'BAS.MY Kuala Terengganu', 'mdb-3160', 'Asia/Kuala_Lumpur', [5.33, 103.14]),
 # Douala: its two surveys (mdb-1810, mdb-2077) have 40 trips a day or no route shapes; Vlorë (mdb-3182): one route, no shape
 'tetouan': ('Tétouan', 'Vitalis Transport', 'mdb-1816', 'Africa/Casablanca', [35.57, -5.37]),
 # Accra: its trotro survey (mdb-881) is in the shared timetable already; Kumasi's states no licence
 'kuching': ('Kuching', 'BAS.MY Kuching', 'mdb-3166', 'Asia/Kuala_Lumpur', [1.55, 110.35]),
 'ibague': ('Ibagué', 'SETP Ibagué', 'mdb-3188', 'America/Bogota', [4.44, -75.23]),
 'cuenca': ('Cuenca', 'Cuenca buses', 'mdb-3631', 'America/Guayaquil', [-2.9, -79.0]),
 'skopje': ('Skopje', 'JSP Skopje', 'mdb-3045', 'Europe/Skopje', [41.996, 21.43]),
 'wichita': ('Wichita', 'Wichita Transit', 'tld-395', 'America/Chicago', [37.688, -97.336]),
 'nagasaki': ('Nagasaki', 'Nagasaki Kenei Bus', 'jbda-keneibus-nagasaki-kenei-bus', 'Asia/Tokyo', [32.75, 129.87]),
 'takasaki': ('Takasaki', 'Gunma Chuo Bus', 'odpt-GunmachuoBus-AllLines', 'Asia/Tokyo', [36.32, 139.01]),
 'colombo': ('Colombo', 'Lanka Metro Transit', 'mdb-3490', 'Asia/Colombo', [6.93, 79.85]),
 'los-angeles': ('Los Angeles', 'LA Metro', 'mdb-29', 'America/Los_Angeles', [34.05, -118.25]),
 'santa-monica': ('Los Angeles', 'Big Blue Bus', 'mdb-37', 'America/Los_Angeles', [34.02, -118.48]),
 'la-paz': ('La Paz', 'Mi Teleférico', 'mdb-3491', 'America/La_Paz', [-16.5, -68.14]),
}
J = os.path.join(H, 'bus_cities.json') # (and those the work list's run found: bus_batch.py)
if os.path.exists(J): C.update({k: tuple(v) for k, v in json.load(open(J, encoding='utf-8')).items() if k not in C})
IX = os.path.join(H, 'fr-index.json')
def tidy(z): # the feed as it should be packed (Birmingham's is .csv files in a folder)
    with zipfile.ZipFile(z) as a: n = {os.path.basename(i): a.read(i) for i in a.namelist() if not i.endswith('/')}
    if 'routes.txt' not in n:
        n = {k[:-4] + '.txt': v for k, v in n.items() if k.endswith('.csv')}
        with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as a:
            for k, v in n.items(): a.writestr(k, v)
def cr(n): # Costa Rica's lines have no numbers: 'SJ - SAN MIGUEL - LA CAPRI' and 'LA CAPRI - SAN MIGUEL - SJ' are the La Capri bus -> its name, where this way goes
    sj = lambda x: re.fullmatch(r'SJ|S\.J\.?|SAN JOS[EÉ]', x, re.I)
    def nice(t):
        t = re.sub(r'\s+(POR|X|VIA|VÍA|CON)\s.*$', '', t, flags=re.I); t = re.sub(r'\bSJ\b\s*', '', t).strip(); W = t.split()
        return ' '.join(w.lower() if i and w.lower() in ('de', 'la', 'el', 'los', 'las', 'y', 'del') else w[:1].upper() + w[1:].lower() for i, w in enumerate(W))
    P = [x.strip() for x in re.split(r'(?<!\d)\s*[-–]\s*|\s+[-–]\s*', re.sub(r'\(.*?\)', '', n)) if x.strip()]
    if len(P) < 2: return nice(P[0] if P else n)[:22] or n, ''
    a, b = P[0], P[-1]; out = b if sj(a) else a; return nice(out)[:22] or n[:22], 'San José' if sj(b) else nice(b)
for k in sys.argv[1:] or C:
    name, op, feed, tz, ctr, *live = C[k]; z = os.path.join(Z, k + '.zip'); out = os.path.join(H, f'bs-{k}.json')
    try:
        if not os.path.exists(z):
            with urllib.request.urlopen(urllib.request.Request(feed if feed.startswith('http') else f'https://files.mobilitydatabase.org/{feed}/latest.zip', headers={'User-Agent': 'london-live-map/1.0'}), timeout=120) as r: b = r.read()
            open(z, 'wb').write(b)
        tidy(z); print(k, bake(z, out, op, tz, '#4E6E9E', live=live[0] if live else '', kinds=('bus', 'ferry', 'cable') if k == 'la-paz' else ('bus', 'ferry', 'tram') if k == 'miskolc' else ('bus', 'ferry'), skip='#1:T02[AR]$' if k == 'trieste' else None, thin=500 if k == 'mexico-state' else 300 if k == 'cochabamba' else 0, slow=900 if k == 'cochabamba' else 0, name=cr if k == 'san-jose-cr' else None, note='one cabin drawn every 3 minutes' if k == 'la-paz' else 'estimated every 15 minutes, from volunteers\' map of the routes' if k == 'cochabamba' else '', sundays=() if tz.startswith(('Asia', 'Africa/C')) else ('20261225', '20270101')), flush=True)
        d = json.load(open(out, encoding='utf-8')); S = d['stations']; n = {x: len(d['sched']['listsD'][d['sched']['days'][x]]) for x in ('20261214', '20261219', '20261220') if x in d['sched']['days']}
        la, lo = sorted(s[2] for s in S), sorted(s[3] for s in S); q = lambda v, f: v[int((len(v) - 1)*f)]
        box = [round(q(la, .01) - .03, 3), round(q(lo, .01) - .04, 3), round(q(la, .99) + .03, 3), round(q(lo, .99) + .04, 3)]
        ix = [e for e in json.load(open(IX, encoding='utf-8')) if e['id'] != 'bs-' + k]; ix.append({'id': 'bs-' + k, 'name': name, 'box': box, 'url': f'cities/bs-{k}.json', 'ctr': ctr}); json.dump(ix, open(IX, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    except Exception as e: print(k, 'failed:', str(e)[:120])
