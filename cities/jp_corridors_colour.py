# every Kanto line's corridor from the timetable: per line code, the stop-to-stop paths its trains take, and its stops
import sys, json, urllib.request, datetime, re, time, math; sys.stdout.reconfigure(encoding='utf-8')
now = datetime.datetime.now(datetime.timezone.utc); f = lambda t: t.strftime('%Y-%m-%dT%H:%M:%SZ')
def dec(s, prec):
    out, i, la, lo = [], 0, 0, 0
    while i < len(s):
        for k in (0, 1):
            sh = r = 0
            while True:
                b = ord(s[i]) - 63; i += 1; r |= (b & 31) << sh; sh += 5
                if b < 32: break
            d = ~(r >> 1) if r & 1 else r >> 1
            if k == 0: la += d
            else: lo += d
        out.append((la/prec, lo/prec))
    return out
CODE = re.compile(r'^[A-Z][A-Za-z]{0,2}$')
try: J = json.load(open(sys.argv[1], encoding='utf-8'))
except Exception: J = {'seg': {}, 'stops': {}, 'cols': {}}
S_, W_, N_, E_ = [float(v) for v in sys.argv[2].split(',')]
boxes = []
la = S_
while la < N_:
    lo = W_
    while lo < E_: boxes.append((round(la, 3), round(lo, 3), round(la + 0.35, 3), round(lo + 0.45, 3))); lo += 0.45
    la += 0.35
prec = None
for b in boxes:
    for dt in (0, 25):
        t0 = now + datetime.timedelta(minutes=dt)
        u = f'https://api.transitous.org/api/v1/map/trips?min={b[0]},{b[1]}&max={b[2]},{b[3]}&startTime={f(t0)}&endTime={f(t0 + datetime.timedelta(minutes=12))}&zoom=14'
        try: d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'london-live-map/1.0'}), timeout=90))
        except Exception as e: print('ERR', b, e, flush=True); time.sleep(5); continue
        for x in d:
            if x['mode'] in ('BUS', 'COACH', 'FERRY'): continue
            tid = x['trips'][0]['tripId']
            if '_jp-' not in tid: continue
            A, B = x['from'], x['to']; code = (x.get('routeColor') or '').lower() or 'none'
            for S in (A, B): J['stops'][S['stopId']] = [S['name'], S.get('stopCode') or '', round(S['lat'], 6), round(S['lon'], 6)]
            J['cols'].setdefault(code, {}); J['cols'][code][x.get('routeColor') or ''] = J['cols'][code].get(x.get('routeColor') or '', 0) + 1
            k = code + '|' + A['stopId'] + '>' + B['stopId']
            if k in J['seg']: continue
            if prec is None:
                for p in (1e5, 1e6, 1e7):
                    q = dec(x['polyline'], p)
                    if abs(q[0][0] - A['lat']) < 0.05 and abs(q[0][1] - A['lon']) < 0.05: prec = p; break
                print('precision', prec, flush=True)
            J['seg'][k] = [[round(a, 5), round(c, 5)] for a, c in dec(x['polyline'], prec)]
        time.sleep(1)
    print(b, len(J['seg']), len(J['stops']), flush=True)
    json.dump(J, open(sys.argv[1] + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False); import os; os.replace(sys.argv[1] + '.tmp', sys.argv[1])
print('codes', len(J['cols']))
for c, v in sorted(J['cols'].items()): print(c, v)
