# Kolkata's trams: two routes still run (2026), the 5 and the 25; the others on OpenStreetMap are closed, so they are taken off.
#   python cities/kolkata_trams.py       -> cities/xw-kolkata.json. A tram each way about every 30 minutes (Wikipedia, "Trams in Kolkata"); no timetable is
# published, so these are estimates (hours and journey time too). Run it after world_estimate.py and operators.py.
import json, os, math
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'xw-kolkata.json'); d = json.load(open(F, encoding='utf-8')); COL = '#00985F'; OP = 'Calcutta Tramways'
STOPS = {'5': [('Shyambazar', 22.59997, 88.37293), ('Hatibagan', 22.59463, 88.37089), ('College Street', 22.57729, 88.36418), ('Bowbazar', 22.56959, 88.36076), ('Wellington', 22.56308, 88.35868), ('Esplanade', 22.56302, 88.34999)],
         '25': [('Gariahat', 22.52589, 88.36584), ('Park Circus', 22.54250, 88.36597), ('Nonapukur', 22.55046, 88.36281), ('Elliot Road', 22.55257, 88.35614), ('Wellington', 22.56304, 88.35868), ('Esplanade', 22.56302, 88.34999)]}
MIN = {'5': [0, 4, 14, 19, 24, 31], '25': [0, 12, 18, 23, 31, 38]}
P = [[tuple(q) for q in l['pts']] for l in d['lines'] if l['kind'] == 'tram' and l['name'] == '25']; P5 = [[tuple(q) for q in l['pts']] for l in d['lines'] if l['kind'] == 'tram' and l['name'] == '5']
if any(l['kind'] == 'tram' and l['name'] not in STOPS for l in d['lines']): # (the first run after a build: the pieces joined, the closed lines dropped)
    near = lambda L, a, b: min((l for l in L), key=lambda l: abs(l[0][0] - a[0]) + abs(l[0][1] - a[1]) + abs(l[-1][0] - b[0]) + abs(l[-1][1] - b[1]))
    loop = near(P5, (22.563015, 88.349971), (22.565057, 88.349486))
    five = near(P5, (22.599967, 88.372935), (22.577283, 88.364198)) + near(P5, (22.569733, 88.36081), (22.565057, 88.349486)) + loop[::-1][1:]
    tf = near(P, (22.550295, 88.362859), (22.52893, 88.365838))[::-1] + near(P, (22.565057, 88.349486), (22.550295, 88.362859))[::-1][1:] + loop[::-1][1:]
    d['lines'] = [l for l in d['lines'] if l['kind'] != 'tram'] + [{'name': n, 'kind': 'tram', 'col': COL, 'pts': [list(q) for q in p]} for n, p in (('5', five), ('25', [(22.52589, 88.36584)] + tf))]
    S = []
    for s in d['stations']:
        if s[4] and all(x[2] == 'tram' for x in s[4]): continue
        s[4] = [x for x in s[4] if x[2] != 'tram']; S.append(s)
    for n, L in STOPS.items():
        for name, la, lo in L:
            h = next((s for s in S if s[0] == 'kt' + name), None)
            if not h: h = ['kt' + name, name, la, lo, []]; S.append(h)
            h[4].append([n, COL, 'tram'])
    d['stations'] = S
T = d['sched']; b36 = lambda n: ('' if n < 36 else b36(n//36)) + '0123456789abcdefghijklmnopqrstuvwxyz'[n % 36]
keep = [i for i, p in enumerate(T['patterns']) if p['kind'] != 'tram']; new = {str(i): str(k) for k, i in enumerate(keep)}; T['patterns'] = [T['patterns'][i] for i in keep]
T['listsD'] = [{new[k]: v for k, v in l.items() if k in new} for l in T['listsD']]
for n, L in STOPS.items():
    for way in (0, 1):
        s = L[::-1] if way else L; m = [MIN[n][-1] - x for x in MIN[n][::-1]] if way else MIN[n]; t0 = (7*60 + (way*13 + (n == '25')*7))*60; N = 26
        T['patterns'].append({'line': n, 'col': COL, 'kind': 'tram', 'stops': [[la, lo] for _, la, lo in s], 'off': [x*60 for x in m], 'dest': s[-1][0], 'e': 30, 'op': OP})
        for l in T['listsD']: l[str(len(T['patterns']) - 1)] = ','.join([b36(t0)] + [b36(1800)]*(N - 1))
json.dump(d, open(F, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(len(d['lines']), 'lines', len(T['patterns']), 'patterns', [(l['name'], len(l['pts'])) for l in d['lines'] if l['kind'] == 'tram'])
