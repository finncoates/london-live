# Big cities whose buses are few for their size (bus_thin.py can't see national timetables or feeds over 2 degrees wide): the
# buses in the shared timetable in a city's middle at noon on a Monday, per 100,000 people, lowest first; and whether a bs- file is there.
#   python cities/bus_wide.py [least population]  -> cities/.build/world/bus_wide.json {city: [cc, pop, lat, lon, buses]}
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, json, time, datetime, urllib.request
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'world'); OUT = os.path.join(B, 'bus_wide.json'); least = int(sys.argv[1]) if len(sys.argv) > 1 else 400000
W = [x for x in json.load(open(os.path.join(H, 'world.json'), encoding='utf-8'))['cities'] if x[3] >= least and x[4] != 'cn']; R = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}; f = lambda t: t.strftime('%Y-%m-%dT%H:%M:%SZ')
G = json.load(open(os.path.join(B, 'bus_gaps.json'), encoding='utf-8'))
IX = [e for e in json.load(open(os.path.join(H, 'fr-index.json'), encoding='utf-8')) if e['id'].startswith('bs-') or e['id'] in ('pt-porto', 'es-madrid')]
def one(x):
    k = f'{x[0]}|{x[4]}'
    if k in R: return
    if k in G: R[k] = [x[4], x[3], x[1], x[2], G[k][4]]; return
    t = datetime.datetime(2026, 12, 14, 12) - datetime.timedelta(hours=round(x[2]/15)); u = f'https://api.transitous.org/api/v1/map/trips?min={x[1]-.06:.3f},{x[2]-.07:.3f}&max={x[1]+.06:.3f},{x[2]+.07:.3f}&startTime={f(t)}&endTime={f(t + datetime.timedelta(minutes=2))}&zoom=15'
    for i in range(3):
        try: R[k] = [x[4], x[3], x[1], x[2], sum(q['mode'] == 'BUS' for q in json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'london-live-map/1.0'}), timeout=60)))]; break
        except Exception as e: time.sleep(3)
    if len(R) % 25 == 0: json.dump(dict(R), open(OUT, 'w', encoding='utf-8'), ensure_ascii=False); print('..', len(R), 'of', len(W), flush=True)
    time.sleep(.4)
with ThreadPoolExecutor(2) as P: list(P.map(one, W))
json.dump(R, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
inb = lambda a, b: any(e['box'][0] < a < e['box'][2] and e['box'][1] < b < e['box'][3] for e in IX)
for k, v in sorted(R.items(), key=lambda a: a[1][4]/a[1][1]):
    if v[4]/v[1]*1e5 < 4 and v[1] >= least: print(f'{k:34} {v[1]:>10} people {v[4]:>5} buses', 'own file' if inb(v[2], v[3]) else '')
