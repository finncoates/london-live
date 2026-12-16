# Dhaka's metro (MRT Line 6) at the frequencies its operator DMTCL publishes, in place of an estimate of ours (16 Dec 2026).
# Data: MetroPoth (https://metropoth.com), https://github.com/iamgazimasud/dhaka-metro-open-data, CC BY 4.0: trains leave each
# end every so many minutes between two times, by day (Sunday to Thursday, Saturday, Friday). DMTCL's timetable, 1 Sep 2026.
#   python cities/dhaka_metro.py timetable.json   -> xw-dhaka.json's "sched" and .build/world/sched/xw-dhaka.json
# The stations, and the time between them, are the estimate's own, stretched to the 38 minutes DMTCL gives for the whole line.
# Run again if world_estimate.py or osm_world_lines.py has written the file afresh.
import os, sys, json, datetime
H = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(H, 'xw-dhaka.json'); END = 38*60
T = json.load(open(sys.argv[1], encoding='utf-8'))['days']; d = json.load(open(F, encoding='utf-8')); P = [p for p in d['sched']['patterns'] if p['line'] == '6']; assert len(P) == 2, len(P)
hm = lambda s: int(s[:2])*3600 + int(s[3:])*60
def b36(x): return '0' if x == 0 else (b36(x//36) if x >= 36 else '') + '0123456789abcdefghijklmnopqrstuvwxyz'[x % 36]
def starts(R): # (each stretch goes on from the last train of the one before, so no two trains leave within a minute of each other)
    out = []
    for r in R:
        a, b, e = hm(r['from']), hm(r['to']), r['every']*60; t = a if not out else max(a, out[-1] + e if a - out[-1] < e else a)
        while t <= b: out.append(t); t += e
    out[-1] = hm(R[-1]['to']) # (the last train is the published one)
    return out
for p in P:
    k = END/p['off'][-1]; p['off'] = [round(x*k) for x in p['off']]; p.pop('e', None)
L = []
for day in ('sunday_to_thursday', 'friday', 'saturday'):
    o = {}
    for i, p in enumerate(P):
        t = starts(T[day]['fromUttara' if p['dest'] == 'Motijheel' else 'fromMotijheel']); o[str(i)] = ','.join(b36(a - b) for a, b in zip(t, [0] + t)); print(day, 'to', p['dest'], len(t), 'trains', '%d:%02d to %d:%02d' % (t[0]//3600, t[0]//60 % 60, t[-1]//3600, t[-1]//60 % 60))
    L.append(o)
t0 = datetime.date.today(); days = [t0 + datetime.timedelta(days=k) for k in range(7)]
d['sched'] = {'patterns': P, 'days': {x.strftime('%Y%m%d'): {4: 1, 5: 2}.get(x.weekday(), 0) for x in days}, 'listsD': L, 'tz': 'Asia/Dhaka', 'note': 'timetable: how often trains run, as DMTCL publishes it (Sept 2026)'}
d['op'] = 'Dhaka Metro Rail'
json.dump(d, open(F, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); json.dump(d['sched'], open(os.path.join(H, '.build', 'world', 'sched', 'xw-dhaka.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
