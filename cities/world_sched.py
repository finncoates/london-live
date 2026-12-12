# Timetables for lines that the world's shared one (Transitous) lacks, baked into the city files that draw them (xw-*.json)
#   python -I cities/world_sched.py   -> .build/world/sched/<city>.json, which osm_world_lines.py's build puts back in each time
# SRC: city file, feed zip (.build/world/zips), zone, route type, {the feed's route name: [drawn line, kind]}
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import os, json, subprocess, shutil
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build', 'world'); S = os.path.join(B, 'sched'); os.makedirs(S, exist_ok=True)
SRC = [('xw-jakarta', 'mrtj', 'Asia/Jakarta', '1', {'M1': ['M', 'metro']}), ('xw-jakarta', 'lrtj', 'Asia/Jakarta', '0', {'LRT Jakarta': ['S', 'tram']}), ('xw-jakarta', 'jabo', 'Asia/Jakarta', '0', {'Lini Bekasi': ['BK', 'tram'], 'Lini Cibubur': ['CB', 'tram']}),
       ('xw-palembang', 'plb', 'Asia/Jakarta', '0', {'1': ['1', 'tram']}), ('xw-bengaluru', 'blr', 'Asia/Kolkata', '1', {k: [k, 'metro'] for k in ('Pink', 'Green', 'Yellow', 'Purple')}),
       ('xw-casablanca', 'casa', 'Africa/Casablanca', '0', {k: [k, 'tram'] for k in ('T1', 'T2', 'T3', 'T4')})]
OUT = {}
for city, z, tz, typ, names in SRC:
    f = os.path.join(H, city + '.json'); d = json.load(open(f, encoding='utf-8')); col = {l['name']: l['col'] for l in d['lines']}; tmp = os.path.join(S, '_tmp.json'); d.pop('sched', None); json.dump(d, open(tmp, 'w', encoding='utf-8'))
    r = subprocess.run([sys.executable, '-I', os.path.join(H, 'gtfs_sched.py'), os.path.join(B, 'zips', z + '.zip'), tmp, typ + ':x'], env={**os.environ, 'WEEKLY': '1', 'TZ_NAME': tz, 'NAMES': json.dumps({k: [v[0], col.get(v[0], '#2F7EC2'), v[1]] for k, v in names.items()})}, capture_output=True, text=True, encoding='utf-8')
    if r.returncode: print(city, z, r.stderr[-400:]); continue
    n = json.load(open(tmp, encoding='utf-8'))['sched']
    if city in OUT: # two systems in one city: their patterns and days together
        o = OUT[city]; k0 = len(o['patterns']); o['patterns'] += n['patterns']; L, D = [], {}
        for day in o['days']: D[day] = len(L); L.append(sorted(o['lists'][o['days'][day]] + [[p + k0, t] for p, t in n['lists'][n['days'][day]]]))
        ix = {}; o['lists'] = []
        for day, i in D.items():
            k = json.dumps(L[i])
            if k not in ix: ix[k] = len(o['lists']); o['lists'].append(L[i])
            o['days'][day] = ix[k]
    else: OUT[city] = n
    print(city, z, r.stdout.strip())
for city, n in OUT.items():
    json.dump(n, open(os.path.join(S, city + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); f = os.path.join(H, city + '.json'); d = json.load(open(f, encoding='utf-8')); d['sched'] = n; json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(city, len(n['patterns']), 'patterns', [len(x) for x in n['lists']], os.path.getsize(f)//1024, 'KB')
