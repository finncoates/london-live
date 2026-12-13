# The rest of the work list (bus_gaps.py): for every city with an open timetable and no buses, its biggest feed (and a second
# big one) looked at, and kept in cities/bus_cities.json for bus_cities.py where it is a real city network.
#   python cities/bus_batch.py [most]
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, csv, io, json, zipfile, unicodedata, urllib.request, collections
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'world'); Z = os.path.join(H, '.build', 'buses'); os.makedirs(Z, exist_ok=True); T = os.path.join(H, 'bus_cities.json')
G = json.load(open(os.path.join(B, 'bus_gaps.json'), encoding='utf-8')); K = json.load(open(T, encoding='utf-8')) if os.path.exists(T) else {}; NO = os.path.join(B, 'bus_no.json'); no = json.load(open(NO, encoding='utf-8')) if os.path.exists(NO) else {}
used = set(re.findall(r"'((?:mdb|tld|ntd|jbda|odpt)-[^']+)'", open(os.path.join(H, 'bus_cities.py'), encoding='utf-8').read())) | {v[2] for v in K.values()}; top = int(sys.argv[1]) if len(sys.argv) > 1 else 40; n = 0
for k, (cc, pop, la, lo, buses, F) in sorted(G.items(), key=lambda a: -a[1][1]):
    if buses >= 3 or n >= top: continue
    for f in F[:4]:
        if f in used or f in no: continue
        n += 1; z = os.path.join(Z, f + '.zip')
        try:
            with urllib.request.urlopen(urllib.request.Request(f'https://files.mobilitydatabase.org/{f}/latest.zip', headers={'User-Agent': 'london-live-map/1.0'}), timeout=120) as r: open(z, 'wb').write(r.read())
            a = zipfile.ZipFile(io.BytesIO(open(z, 'rb').read())); N = a.namelist(); R = lambda t: csv.DictReader(io.TextIOWrapper(a.open(t), 'utf-8-sig')) if t in N else []
            ag = list(R('agency.txt')); rt = {x['route_id'] for x in R('routes.txt') if x['route_type'].strip() in ('3', '11', '700', '701', '702', '704', '800')}; C = list(R('calendar.txt')); D = [x['date'] for x in R('calendar_dates.txt') if x['exception_type'].strip() == '1']; end = max([x['end_date'].strip() for x in C] + D)
            tr = collections.Counter(x['service_id'] for x in R('trips.txt') if x['route_id'] in rt); wk = sum(v for s, v in tr.items() if not C or any(c['service_id'] == s and c.get('wednesday', '0').strip() == '1' for c in C)); S = [(float(x['stop_lat']), float(x['stop_lon'])) for x in R('stops.txt') if (x.get('stop_lat') or '').strip()]; fr = 'frequencies.txt' in N
            mla, mlo = sorted(x[0] for x in S)[len(S)//2], sorted(x[1] for x in S)[len(S)//2]; nm = ag[0]['agency_name'].strip(); why = ''
            if len(rt) < 4: why = f'{len(rt)} routes'
            elif wk < 80 and not fr: why = f'{wk} trips'
            elif end < '20240601': why = 'ended ' + end
            elif re.search(r'universit|college|shuttle|airport|daytrip|flixbus|greyhound|intercity|amtrak', nm, re.I): why = nm
        except Exception as e: why = str(e)[:60]
        if why: no[f] = why; print('-', k, f, why, flush=True); os.path.exists(z) and os.remove(z); continue
        slug = re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', k.split('|')[0]).encode('ascii', 'ignore').decode().lower()).strip('-'); s = slug if slug not in K and f" '{slug}': (" not in open(os.path.join(H, 'bus_cities.py'), encoding='utf-8').read() else slug + '-' + re.sub(r'[^a-z0-9]+', '-', f.lower())[-24:].strip('-'); used.add(f)
        K[s] = [k.split('|')[0], nm[:60], f, ag[0]['agency_timezone'].strip(), [round(la if abs(la-mla) + abs(lo-mlo) < .4 else mla, 3), round(lo if abs(la-mla) + abs(lo-mlo) < .4 else mlo, 3)]]; os.replace(z, os.path.join(Z, s + '.zip')); print('+', s, K[s], len(rt), 'routes', wk, 'trips', end, flush=True)
    json.dump(K, open(T, 'w', encoding='utf-8'), ensure_ascii=False, indent=0); json.dump(no, open(NO, 'w', encoding='utf-8'), ensure_ascii=False)
