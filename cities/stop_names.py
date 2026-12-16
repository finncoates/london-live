# The names of the stops of a baked timetable that has only their places (Madrid's EMT, Porto's STCP: a bus's card listed no next stops), from the
# map's own stops (cities/pk/stops), the nearest within 60 m:   python -I cities/stop_names.py es-madrid-emt pt-porto-stcp
# -> sched.names, in the order the stops first come in the patterns
import json, sys, os, math; sys.stdout.reconfigure(encoding='utf-8')
H = os.path.dirname(os.path.abspath(__file__))
for key in sys.argv[1:]:
    F = os.path.join(H, key + '.json'); d = json.load(open(F, encoding='utf-8')); S = d['sched']; U = []; seen = set()
    for p in S['patterns']:
        for q in p['stops']:
            u = (q[0], q[1])
            if u not in seen: seen.add(u); U.append(u)
    G = {}; B = {(math.floor(math.floor(a*20)/4), math.floor(math.floor(b*20)/4)) for a, b in U}
    for y, x in B:
        f = os.path.join(H, 'pk', 'stops', f'{y}_{x}.json')
        if os.path.exists(f):
            for t in json.load(open(f, encoding='utf-8')).values():
                for s in t.get('stops') or []: G.setdefault((int(s[2]*500), int(s[3]*500)), []).append((s[2], s[3], s[1], True))
    out = []
    for a, b in U:
        best = min(((math.hypot((s[0]-a)*111320, (s[1]-b)*111320*math.cos(math.radians(a))) + (0 if s[3] else 30), s[2]) for i in (-1, 0, 1) for k in (-1, 0, 1) for s in G.get((int(a*500)+i, int(b*500)+k), [])), default=(999, '')); out.append(best[1].strip() if best[0] < 60 else '')
    S['names'] = out; json.dump(d, open(F, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(key, len(U), 'stops,', sum(1 for x in out if x), 'named', os.path.getsize(F)//1024, 'KB', out[:5])
