# Which of the world's cities have vehicles in the open timetables (Transitous), at noon local time on Monday?
#   python -I cities/world_gaps.py  -> cities/.build/world/gaps.json  {city: [cc, kinds drawn, pop, {mode: vehicles}]}
import sys; sys.stdout.reconfigure(encoding='utf-8')
import json, os, time, datetime, collections, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); W = json.load(open(os.path.join(H, 'world.json'), encoding='utf-8')); out = os.path.join(H, '.build', 'world', 'gaps.json')
R = json.load(open(out, encoding='utf-8')) if os.path.exists(out) else {}; f = lambda t: t.strftime('%Y-%m-%dT%H:%M:%SZ')
C = [c for c in W['cities'] if c[5] and set(c[5]) & set('mt') or c[3] > 2e6]; print(len(C), 'cities', flush=True)
d0 = datetime.datetime(2026, 12, 14, 12, tzinfo=datetime.timezone.utc)
for i, c in enumerate(C):
    k = f'{c[0]}|{c[4]}'
    if k in R: continue
    t = d0 - datetime.timedelta(hours=round(c[2]/15)); u = f'https://api.transitous.org/api/v1/map/trips?min={c[1]-.06:.3f},{c[2]-.07:.3f}&max={c[1]+.06:.3f},{c[2]+.07:.3f}&startTime={f(t)}&endTime={f(t + datetime.timedelta(minutes=1))}&zoom=14'
    try: d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'london-live-map/1.0'}), timeout=60))
    except Exception as e: print(c[0], str(e)[:60], flush=True); time.sleep(4); continue
    R[k] = [c[4], c[5], c[3], dict(collections.Counter(x['mode'] for x in d))]; time.sleep(0.5)
    if i % 40 == 0: json.dump(R, open(out, 'w', encoding='utf-8'), ensure_ascii=False); print(i, flush=True)
json.dump(R, open(out, 'w', encoding='utf-8'), ensure_ascii=False); print('done', len(R))
