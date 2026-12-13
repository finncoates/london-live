# Cities where buses run in the shared timetable but a main operator is missing (as Los Angeles was): the buses each open feed
# should have on the road at noon on a Monday inside the city's box, against what Transitous shows there (bus_gaps.py's count).
#   python cities/bus_thin.py   -> cities/.build/world/bus_thin.json  {feed: [city, pop, expected, shown, routes, end, agency]}
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, csv, io, json, zipfile, urllib.request
from concurrent.futures import ProcessPoolExecutor, as_completed
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'world'); OUT = os.path.join(B, 'bus_thin.json')
def sec(t): p = t.strip().split(':'); return int(p[0])*3600 + int(p[1])*60 if len(p) > 1 else None
def one(j):
    k, f, pop, la, lo, n = j
    try:
        a = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(urllib.request.Request(f'https://files.mobilitydatabase.org/{f}/latest.zip', headers={'User-Agent': 'london-live-map/1.0'}), timeout=180).read())); N = a.namelist()
        R = lambda t: csv.DictReader(io.TextIOWrapper(a.open(t), 'utf-8-sig')) if t in N else []
        rt = {x['route_id'] for x in R('routes.txt') if x['route_type'].strip() in ('3', '11', '700', '701', '702', '704', '800')}
        C = list(R('calendar.txt')); X = [x for x in R('calendar_dates.txt') if x['exception_type'].strip() == '1']; end = max([x['end_date'].strip() for x in C] + [x['date'].strip() for x in X] or ['0'])
        day = '20261214'; on = {x['service_id'] for x in C if x['monday'].strip() == '1' and x['start_date'].strip() <= day <= x['end_date'].strip()} | {x['service_id'] for x in X if x['date'].strip() == day}
        if not on: on = {x['service_id'] for x in C if x['monday'].strip() == '1' and x['end_date'].strip() == max(y['end_date'].strip() for y in C)}
        T = {x['trip_id'] for x in R('trips.txt') if x['route_id'] in rt and x['service_id'] in on}
        S = {x['stop_id'] for x in R('stops.txt') if (x.get('stop_lat') or '').strip() and abs(float(x['stop_lat'])-la) < .06 and abs(float(x['stop_lon'])-lo) < .07}
        F = {}
        for x in R('frequencies.txt'):
            F.setdefault(x['trip_id'], 0)
            if sec(x['start_time']) <= 43200 < sec(x['end_time']): F[x['trip_id']] = max(60, int(x['headway_secs']))
        M = {}; I = {}
        for x in R('stop_times.txt'):
            t = x['trip_id']
            if t not in T: continue
            try: s = sec(x['departure_time'] or x['arrival_time'])
            except Exception: s = None
            if s is None: continue
            m = M.get(t); M[t] = [s, s] if not m else [min(m[0], s), max(m[1], s)]
            if x['stop_id'] in S: i = I.get(t); I[t] = [s, s] if not i else [min(i[0], s), max(i[1], s)]
        e = sum(((b-a)/F[t] if F[t] else 0) if t in F else (a <= 43200 <= b) for t, (a, b) in I.items()); ag = list(R('agency.txt'))
        return f, [k, pop, round(e), n, len(rt), end, (ag[0]['agency_name'] if ag else '')[:50]]
    except Exception as x: return f, [k, pop, -1, n, 0, '', str(x)[:60]]
if __name__ == '__main__':
    G = json.load(open(os.path.join(B, 'bus_gaps.json'), encoding='utf-8')); D = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
    J = [(k, f, pop, la, lo, n) for k, (cc, pop, la, lo, n, F) in sorted(G.items(), key=lambda a: -a[1][1]) if n >= 3 for f in F if f not in D]; print(len(J), 'feeds', flush=True)
    with ProcessPoolExecutor(5) as P:
        for i, r in enumerate(as_completed([P.submit(one, j) for j in J])):
            f, v = r.result(); D[f] = v
            if v[2] > max(8, v[3]*.5): print(f, v, flush=True)
            if i % 20 == 0: json.dump(D, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False); print('..', i, flush=True)
    json.dump(D, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False); print('done', len(D))
