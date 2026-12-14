# What each trip number in Sweden's live feeds stands for (line, kind, where it ends): the live buses carry only the trip's
# number, and the London Live server is refused the timetable that names it (HTTP 403 since December 2026: 3,000 buses in
# Stockholm, Uppsala, Skåne and Östergötland without a line). From the Mobility Database's copy of GTFS Sweden 3 (CC0).
#   python cities/rt_trips.py   -> cities/live/t-<feed>.json = {at: the timetable's version, n: digits kept, g: [[line, kind, end, "ids"], ...]}
#   ids: the last n digits of each trip number, sorted, each as its step from the one before, in base 36. The page reads
#   it only where a live feed gives no lines. Once a week, with the other refreshes: 860 MB fetched, then removed.
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, io, csv, json, zipfile, collections, datetime, urllib.request, shutil
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'se'); os.makedirs(B, exist_ok=True); Z = os.path.join(B, 'se.zip')
U = 'https://files.mobilitydatabase.org/mdb-2939/latest.zip'
FEEDS = {'se-sl': '1401', 'se-ul': '3301', 'se-skane': '1211', 'se-otraf': '5570'} # (each network's trip numbers start with its own four)
KIND = lambda t: 'tram' if t in (0, 5, 6, 7) or 900 <= t < 1000 or 1300 <= t < 1500 else 'metro' if t in (1, 12) or 400 <= t < 700 else 'train' if t == 2 or 100 <= t < 200 else 'ferry' if t == 4 or 1000 <= t < 1100 or t == 1200 else 'bus'
def b36(n):
    s = ''
    while True:
        n, r = divmod(n, 36); s = '0123456789abcdefghijklmnopqrstuvwxyz'[r] + s
        if not n: return s
if __name__ == '__main__':
    if not os.path.exists(Z):
        if shutil.disk_usage(B).free < 2.5e9: raise SystemExit('not enough room on the disk for the 860 MB download')
        with urllib.request.urlopen(urllib.request.Request(U, headers={'User-Agent': 'london-live-map/1.0'}), timeout=600) as r, open(Z, 'wb') as f: shutil.copyfileobj(r, f, 1 << 20)
    z = zipfile.ZipFile(Z); rd = lambda n: csv.DictReader(io.TextIOWrapper(z.open(n), 'utf-8-sig')); pre = {v: k for k, v in FEEDS.items()}
    at = next(rd('feed_info.txt')).get('feed_version', ''); R = {r['route_id']: r for r in rd('routes.txt')}; D0 = datetime.date.today(); span = {(D0 + datetime.timedelta(days=i)).strftime('%Y%m%d') for i in range(-1, 22)}
    on = {r['service_id'] for r in rd('calendar_dates.txt') if r['exception_type'] == '1' and r['date'] in span}; wd = ('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday')
    on |= {r['service_id'] for r in rd('calendar.txt') if any(r[d] == '1' for d in wd) and r['end_date'] >= min(span) and r['start_date'] <= max(span)}
    T = {r['trip_id']: (R[r['route_id']], r['trip_headsign']) for r in rd('trips.txt') if r['trip_id'][:4] in pre and r['service_id'] in on and r['route_id'] in R}; print(at, len(T), 'trips in the next three weeks')
    S = {s['stop_id']: s['stop_name'] for s in rd('stops.txt')}; last = {}
    with z.open('stop_times.txt') as f: # (by hand: a hundred million fields)
        h = f.readline().decode('utf-8-sig').strip().split(','); ti, si, qi = h.index('trip_id'), h.index('stop_id'), h.index('stop_sequence'); hi = h.index('stop_headsign') if 'stop_headsign' in h else None; simple = max(ti, si, qi)
        P4 = tuple(p.encode() for p in pre); first = {}
        for ln in f:
            if ti == 0 and not ln.startswith(P4): continue
            c = ln.decode().rstrip('\r\n').split(',') if b'"' not in ln else next(csv.reader([ln.decode()])); t = c[ti]
            if t in T:
                q = int(c[qi])
                if t not in last or q > last[t][0]: last[t] = (q, c[si])
                if hi is not None and c[hi] and (t not in first or q < first[t][0]): first[t] = (q, c[hi])
    for p, fid in pre.items():
        own = {t: v for t, v in T.items() if t[:4] == p}; n = next(n for n in range(8, 16) if len({t[-n:] for t in own}) == len(own)); G = collections.defaultdict(list)
        for t, (r, hs) in own.items(): G[r['route_short_name'] or r['route_long_name'], KIND(int(r['route_type'])), hs or first.get(t, (0, ''))[1] or S.get(last.get(t, (0, ''))[1], '')].append(int(t[-n:]))
        g = []
        for k, ids in sorted(G.items()): ids.sort(); g.append([*k, ','.join(b36(b - a) for a, b in zip([0] + ids, ids))])
        f = os.path.join(H, 'live', f't-{fid}.json'); json.dump({'at': at, 'n': n, 'g': g}, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(fid, len(own), 'trips', len(g), 'groups, last', n, 'digits', os.path.getsize(f)//1024, 'KB', g[len(g)//2][:3], collections.Counter(x[1] for x in g))
    z.close(); os.remove(Z)
