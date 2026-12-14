# Feeds whose timetable has run out (or hasn't begun yet) in the shared source, Transitous, while a week nearby is there: Taiwan's
# ended on 14 December 2026 and the whole island emptied at midnight; Toronto's TTC had nothing until the 20th. The page then
# asks for the same weekday of the nearest good week (ttWeek in index.html) -> cities/tt-lapsed.json:
#   [{"t": the feed's name in its trip ids, "box": where, "last": its last good day} or {"first": its first good day}]
#   python -u cities/tt_lapsed.py          (about 25 minutes; every few days, and after a city is seen empty)
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, re, json, gzip, time, datetime, collections, urllib.request, concurrent.futures as cf
H = os.path.dirname(os.path.abspath(__file__)); R = .05; SKIP = ('ca-on-TTC',) # (Toronto: live, and with its own timetable file)
def tags(la, lo, day, h): # vehicles out in the middle of town then, by feed
    u = f'https://api.transitous.org/api/v5/map/trips?min={la-R:.3f},{lo-R*1.4:.3f}&max={la+R:.3f},{lo+R*1.4:.3f}&startTime={day}T{h:02d}:00:00Z&endTime={day}T{h:02d}:04:00Z&zoom=14'
    for k in range(3):
        try: q = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'london-live-map/1.0', 'Accept-Encoding': 'gzip'}), timeout=60); b = q.read(); break
        except Exception:
            if k == 2: return None
            time.sleep(2 + 3*k)
    d = json.loads(gzip.decompress(b) if q.headers.get('content-encoding') == 'gzip' else b); c = collections.Counter()
    for t in {x['trips'][0]['tripId'] for x in d}:
        m = re.match(r'\d{8}_\d\d:\d\d_(.+?)_', t)
        if m: c[m[1]] += 1
    return c
if __name__ == '__main__':
    W = json.load(open(os.path.join(H, 'world.json'), encoding='utf-8'))['cities']; P, n = [], collections.Counter(); CAP = {'us': 45, 'de': 20, 'fr': 25, 'jp': 20, 'it': 18, 'es': 18, 'pl': 14, 'ca': 12, 'au': 8, 'in': 8, 'br': 12, 'gb': 4, 'cn': 2}
    for w in sorted(W, key=lambda w: -w[3]): # (the biggest few of each country: the service is run by volunteers, and takes 3 s a question)
        if n[w[4]] < CAP.get(w[4], 5) and not any(abs(w[1] - a) < .5 and abs(w[2] - b) < .6 for a, b in P): n[w[4]] += 1; P.append((w[1], w[2]))
    d0 = datetime.date.today() + datetime.timedelta(days=1); d0 += datetime.timedelta(days=(8 - d0.weekday()) % 7 if d0.weekday() > 3 else 0) # (a working day: holidays and weekends would look like gaps)
    day = lambda n: (d0 + datetime.timedelta(days=n)).isoformat(); bad = collections.defaultdict(list); n = 0; print(len(P), 'places,', day(0))
    def look(p):
        h = round(12 - p[1]/15) % 24; return p, [tags(*p, day(k), h) for k in (0, -7, 7)]
    with cf.ThreadPoolExecutor(3) as ex:
        for p, (a, b, c) in ex.map(look, P):
            n += 1
            if n % 50 == 0: print(n, 'places,', len(bad), 'feeds', flush=True)
            if a is None: continue
            for t in set(b or ()) | set(c or ()):
                x, y, z = a[t], (b or a)[t], (c or a)[t]
                if max(y, z) >= 6 and x < .25*max(y, z): bad[t].append((p, x, y, z))
    out = []; [bad.pop(t, None) for t in SKIP]
    for t, v in sorted(bad.items(), key=lambda x: -sum(max(q[2], q[3]) for q in x[1])):
        s = [sum(q[k] for q in v) for k in (1, 2, 3)]; p = max(v, key=lambda q: max(q[2], q[3]))[0]; h = round(12 - p[1]/15) % 24; back = s[1] >= s[2]; top = max(s[1:])/len(v); e = None
        for k in range(1, 15): # day by day to the last (or first) good one
            c = tags(*p, day(-k if back else k), h); wd = (d0 + datetime.timedelta(days=-k if back else k)).weekday()
            if c and c[t] > (.5 if wd < 5 else .2)*max(max(q[2], q[3]) for q in v if q[0] == p): e = day(-k if back else k); break
        if not e: continue
        B = [round(min(q[0][0] for q in v) - .4, 2), round(min(q[0][1] for q in v) - .5, 2), round(max(q[0][0] for q in v) + .4, 2), round(max(q[0][1] for q in v) + .5, 2)]
        out.append({'t': t, 'box': B, 'last' if back else 'first': e}); print(t, 'today, a week back, a week on:', s, len(v), 'places', e, B, flush=True)
    json.dump(out, open(os.path.join(H, 'tt-lapsed.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(len(out), 'feeds')
