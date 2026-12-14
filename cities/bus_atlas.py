# The second open catalogue (Transitland Atlas) for timetables the first hasn't got: each feed with a plain address, against what the
# shared timetable shows at noon on a Monday around the middle of its stops.
#   python cities/bus_atlas.py   -> cities/.build/world/bus_atlas.json {id: [agency, routes, expected, shown, lat, lon, end, url]}
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, csv, io, json, zipfile, time, datetime, urllib.request, urllib.parse
from concurrent.futures import ProcessPoolExecutor, as_completed
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'world'); OUT = os.path.join(B, 'bus_atlas.json'); UA = {'User-Agent': 'london-live-map/1.0'}
sec = lambda t: int(t.split(':')[0])*3600 + int(t.split(':')[1])*60
def one(j):
    f, u = j
    try:
        with urllib.request.urlopen(urllib.request.Request(u.split('#')[0], headers=UA), timeout=40) as r: b = r.read(60_000_001)
        if len(b) > 60_000_000: return f, ['too big', 0, -1, 0, 0, 0, '', u]
        a = zipfile.ZipFile(io.BytesIO(b)); N = {os.path.basename(n): n for n in a.namelist()}; R = lambda t: csv.DictReader(io.TextIOWrapper(a.open(N[t]), 'utf-8-sig')) if t in N else []
        rt = {x['route_id'] for x in R('routes.txt') if (x['route_type'] or '').strip() in ('3', '11', '700', '701', '702', '704', '800')}; S = {x['stop_id']: (float(x['stop_lat']), float(x['stop_lon'])) for x in R('stops.txt') if (x.get('stop_lat') or '').strip()}
        C = list(R('calendar.txt')); X = [x for x in R('calendar_dates.txt') if x['exception_type'].strip() == '1']; end = max([x['end_date'].strip() for x in C] + [x['date'].strip() for x in X] or ['0'])
        on = {x['service_id'] for x in C if x['monday'].strip() == '1'} or {x['service_id'] for x in X if datetime.datetime.strptime(x['date'].strip(), '%Y%m%d').weekday() == 0}
        T = {x['trip_id'] for x in R('trips.txt') if x['route_id'] in rt and x['service_id'] in on}; ag = list(R('agency.txt')); nm = (ag[0]['agency_name'] if ag else '')[:50]
        if len(rt) < 3 or len(T) < 40: return f, [nm, len(rt), 0, 0, 0, 0, end, u]
        la, lo = sorted(v[0] for v in S.values())[len(S)//2], sorted(v[1] for v in S.values())[len(S)//2]; M = {}
        F = {x['trip_id'] for x in R('frequencies.txt')}
        for x in R('stop_times.txt'):
            t = x['trip_id']; p = S.get(x['stop_id'])
            if t in T and p and abs(p[0]-la) < .06 and abs(p[1]-lo) < .07 and (x['departure_time'] or '').strip():
                s = sec(x['departure_time']); m = M.get(t); M[t] = (s, s) if not m else (min(m[0], s), max(m[1], s))
        e = sum(p <= 43200 <= q for p, q in M.values()) or len(F)
        if not e: return f, [nm, len(rt), 0, 0, la, lo, end, u]
        t = datetime.datetime(2026, 12, 14, 12) - datetime.timedelta(hours=round(lo/15)); z = lambda t: t.strftime('%Y-%m-%dT%H:%M:%SZ')
        q = json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.transitous.org/api/v1/map/trips?min={la-.06:.3f},{lo-.07:.3f}&max={la+.06:.3f},{lo+.07:.3f}&startTime={z(t)}&endTime={z(t + datetime.timedelta(minutes=2))}&zoom=15', headers=UA), timeout=60)); time.sleep(1)
        return f, [nm, len(rt), e, sum(x['mode'] == 'BUS' for x in q), round(la, 4), round(lo, 4), end, u]
    except Exception as x: return f, [str(x)[:60], 0, -1, 0, 0, 0, '', u]
if __name__ == '__main__':
    mdb = open(os.path.join(B, 'mdb.csv'), encoding='utf-8').read(); D = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}; J = []
    for i, u, auth, o, f, h in json.load(open(os.path.join(H, '.build', 'rev20', 'atlas.json'), encoding='utf-8')):
        if i in D or auth or not u.startswith('http') or u in mdb or re.search(r'key=|token=|gtfs\.de|data\.gouv|transport\.data\.gouv|pysae|zenbus|enroute\.mobi|ratpdev|ridesystems|tripshot|transloc|flix|\.fr/', u, re.I): continue
        J.append((i, u))
    print(len(J), 'feeds', flush=True)
    with ProcessPoolExecutor(4) as P:
        for n, r in enumerate(as_completed([P.submit(one, j) for j in J])):
            f, v = r.result(); D[f] = v
            if v[2] > 7 and v[2] > .75*v[3]: print(f, v, flush=True)
            if n % 25 == 0: json.dump(D, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(D, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False); print('done', len(D), 'of them unread', sum(v[2] < 0 for v in D.values()))
