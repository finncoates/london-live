# Metro-North's branch lines drawn from where they leave the New Haven line (Stamford, South Norwalk), not from Grand
# Central over the main line: there every New Haven line train, all one colour, was named after a branch
#   python -I cities/us_mnr_branches.py cities/us-nyc-mnr.json
import sys, json, math
f = sys.argv[1]; J = json.load(open(f, encoding='utf-8'))
JUNC = {'New Canaan': (41.0466, -73.5419), 'Danbury': (41.0956, -73.4217), 'Waterbury': (41.1945, -73.1316)}
for l in J['lines']:
    j = JUNC.get(l['name'])
    if not j: continue
    P = l['pts']; i = min(range(len(P)), key=lambda k: math.hypot(P[k][0] - j[0], (P[k][1] - j[1])*0.76))
    GCT = (40.7532, -73.9774) # (the half kept: the one away from Grand Central)
    if math.hypot(P[0][0] - GCT[0], P[0][1] - GCT[1]) > math.hypot(P[-1][0] - GCT[0], P[-1][1] - GCT[1]): P = P[::-1]; i = len(P) - 1 - i
    print(l['name'], len(l['pts']), '->', len(P) - i, round(math.hypot(P[i][0] - j[0], (P[i][1] - j[1])*0.76)*111, 2), 'km off')
    l['pts'] = P[i:]
json.dump(J, open(f, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
