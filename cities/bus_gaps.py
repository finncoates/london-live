# Which cities have an open timetable of their own (Mobility Database) but no buses in the shared one (Transitous)?
#   python -I cities/bus_gaps.py   -> cities/.build/world/bus_gaps.json  {city: [cc, pop, lat, lon, buses, [feed ids]]}
import sys; sys.stdout.reconfigure(encoding='utf-8')
import os, csv, json, time, datetime, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'world'); out = os.path.join(B, 'bus_gaps.json')
R = json.load(open(out, encoding='utf-8')) if os.path.exists(out) else {}; W = json.load(open(os.path.join(H, 'world.json'), encoding='utf-8'))['cities']
done = {e['id'] for e in json.load(open(os.path.join(H, 'fr-index.json'), encoding='utf-8')) if e['id'].startswith('bs-')}; C = {}
for r in csv.DictReader(open(os.path.join(B, 'mdb.csv'), encoding='utf-8')):
    if r['data_type'] != 'gtfs' or r['status'] not in ('active', 'inactive', 'future') or r['urls.authentication_type'] not in ('0', '') or not r['location.bounding_box.minimum_latitude']: continue
    if r['location.country_code'] in ('GB', 'FR', 'DE', 'NL', 'CH', 'NO', 'SE', 'DK', 'FI', 'BE', 'LU', 'AT'): continue # (national timetables)
    a, b, c, d = (float(r['location.bounding_box.' + k]) for k in ('minimum_latitude', 'maximum_latitude', 'minimum_longitude', 'maximum_longitude'))
    if b - a > 2 or d - c > 2.5: continue
    I = [x for x in W if a - .02 <= x[1] <= b + .02 and c - .02 <= x[2] <= d + .02]
    if I: x = max(I, key=lambda x: x[3]); C.setdefault(f'{x[0]}|{x[4]}', [x, []])[1].append(r['id'])
print(len(C), 'cities with a feed'); f = lambda t: t.strftime('%Y-%m-%dT%H:%M:%SZ')
for i, (k, (x, F)) in enumerate(sorted(C.items(), key=lambda a: -a[1][0][3])):
    if k in R: continue
    t = datetime.datetime(2026, 12, 14, 12) - datetime.timedelta(hours=round(x[2]/15)); u = f'https://api.transitous.org/api/v1/map/trips?min={x[1]-.06:.3f},{x[2]-.07:.3f}&max={x[1]+.06:.3f},{x[2]+.07:.3f}&startTime={f(t)}&endTime={f(t + datetime.timedelta(minutes=2))}&zoom=15'
    try: n = sum(q['mode'] == 'BUS' for q in json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'london-live-map/1.0'}), timeout=60)))
    except Exception as e: print(k, str(e)[:60], flush=True); time.sleep(3); continue
    R[k] = [x[4], x[3], x[1], x[2], n, F]; time.sleep(.35)
    if i % 25 == 0: json.dump(R, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(R, open(out, 'w', encoding='utf-8'), ensure_ascii=False); Z = {k: v for k, v in R.items() if v[4] < 3}; print(len(R), 'asked;', len(Z), 'with no buses')
for k, v in Z.items(): print(k, v[1], v[5][:4])
