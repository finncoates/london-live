# City buses the shared timetable (Transitous) hasn't got, from each operator's own open timetable (Mobility Database's
# mirror): one file a city, cities/bs-<city>.json, with its stops, and its entry in fr-index.json. The page runs the buses
# along their road shapes and the stops' boards from it (gtfs_sched_bus.py).
#   python cities/bus_cities.py [city …]
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, json, subprocess, urllib.request, zipfile, csv, io, datetime
H = os.path.dirname(os.path.abspath(__file__)); Z = os.path.join(H, '.build', 'buses'); os.makedirs(Z, exist_ok=True)
C = { # id: (name, operator, feed, zone, middle[, its live network in index.html, which these give way to])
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
}
IX = os.path.join(H, 'fr-index.json')
def tidy(z): # the feed as it should be packed (Birmingham's is .csv files in a folder), and the dates it is for
    with zipfile.ZipFile(z) as a: n = {os.path.basename(i): a.read(i) for i in a.namelist() if not i.endswith('/')}
    if 'routes.txt' not in n:
        n = {k[:-4] + '.txt': v for k, v in n.items() if k.endswith('.csv')}
        with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as a:
            for k, v in n.items(): a.writestr(k, v)
    R = lambda f: list(csv.DictReader(io.StringIO(n[f].decode('utf-8-sig')))) if f in n else []
    D = [x for c in R('calendar.txt') for x in (c['start_date'], c['end_date'])] + [c['date'] for c in R('calendar_dates.txt') if c['exception_type'].strip() == '1']
    return min(D), max(D)
def note(z): # a timetable past its dates, or before them, says so on the buses' cards
    a, b = (datetime.datetime.strptime(x.strip(), '%Y%m%d') for x in tidy(z)); t = datetime.datetime.today()
    return f"timetable that ended {b:%b %Y}" if (t - b).days > 14 else f"timetable from {a:%b %Y}" if a > t else ''
for k in sys.argv[1:] or C:
    name, op, feed, tz, ctr, *live = C[k]; z = os.path.join(Z, k + '.zip'); out = os.path.join(H, f'bs-{k}.json')
    try:
        if not os.path.exists(z):
            with urllib.request.urlopen(urllib.request.Request(feed if feed.startswith('http') else f'https://files.mobilitydatabase.org/{feed}/latest.zip', headers={'User-Agent': 'london-live-map/1.0'}), timeout=120) as r: b = r.read()
            open(z, 'wb').write(b)
        nt = note(z); r = subprocess.run([sys.executable, '-I', os.path.join(H, 'gtfs_sched_bus.py'), z, out, op, tz, '#4E6E9E'], capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'PLAIN': '1', 'DAYS': '75', 'STOPS': '1', 'SUNDAYS': '20261225,20270101', 'NOTE': nt, 'LIVE': live[0] if live else ''})
        print(k, nt, (r.stdout.strip() or r.stderr[-300:])); 
        if r.returncode: continue
        d = json.load(open(out, encoding='utf-8')); S = d['stations']; n = {x: len(d['sched']['listsD'][d['sched']['days'][x]]) for x in ('20261214', '20261219', '20261220') if x in d['sched']['days']}; print('   patterns running Mon, Sat, Sun:', n)
        la, lo = sorted(s[2] for s in S), sorted(s[3] for s in S); q = lambda v, f: v[int((len(v) - 1)*f)]
        box = [round(q(la, .01) - .03, 3), round(q(lo, .01) - .04, 3), round(q(la, .99) + .03, 3), round(q(lo, .99) + .04, 3)]
        ix = [e for e in json.load(open(IX, encoding='utf-8')) if e['id'] != 'bs-' + k]; ix.append({'id': 'bs-' + k, 'name': name, 'box': box, 'url': f'cities/bs-{k}.json', 'ctr': ctr}); json.dump(ix, open(IX, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    except Exception as e: print(k, 'failed:', str(e)[:120])
