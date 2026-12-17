# Trains along OpenStreetMap's rails: the way from station to station over the tracks. Used by the makers of single railways (myanmar_rail.py); mumbai_trains.py has its own copy.
import re, math, heapq, collections
def km(a, b): return math.hypot((a[0] - b[0])*111.2, (a[1] - b[1])*111.2*math.cos(math.radians(a[0])))
def rdp(P, e=2.5e-5):
    keep = {0, len(P) - 1}; st = [(0, len(P) - 1)]
    while st:
        a, b = st.pop(); A, B = P[a], P[b]; k = math.cos(math.radians(A[0])); dx, dy = (B[1] - A[1])*k, B[0] - A[0]; L = math.hypot(dx, dy); m, j = 0, None
        for i in range(a + 1, b):
            d = abs((P[i][1] - A[1])*k*dy - (P[i][0] - A[0])*dx)/L if L > 1e-9 else math.hypot(P[i][0] - A[0], P[i][1] - A[1])
            if d > m: m, j = d, i
        if m > e: keep.add(j); st += [(a, j), (j, b)]
    return [P[i] for i in sorted(keep)]
class Rails:
    def __init__(s, tsv): # (QLever's answer: way, geometry, service, usage)
        s.G = collections.defaultdict(dict); s.cell = collections.defaultdict(list)
        for l in open(tsv, encoding='utf-8').read().split('\n')[1:]:
            c = l.split('\t')
            if len(c) < 4 or 'LINESTRING' not in c[1]: continue
            P = [(float(b), float(a)) for a, b in re.findall(r'(-?[\d.]+) (-?[\d.]+)', c[1])]; w = 3 if c[2].strip('"') else 1
            for a, b in zip(P, P[1:]): s.G[a][b] = s.G[b][a] = min(s.G[a].get(b, 9e9), km(a, b)*w + 1e-9)
        for n in s.G: s.cell[int(n[0]*100), int(n[1]*100)].append(n)
    def near(s, p, r=0.4): return sorted((km(p, n), n) for i in (-1, 0, 1) for j in (-1, 0, 1) for n in s.cell[int(p[0]*100) + i, int(p[1]*100) + j] if km(p, n) < r)[:40]
    def hop(s, a, b, far=3.0): # the shortest way between two points near the tracks: [points], or None where it is much longer than the crow flies
        A, B = s.near(a), s.near(b)
        if not A or not B: return None
        goal = {n: e*2 for e, n in B}; dist = {n: e*2 for e, n in A}; prev = {}; Q = [(v, n) for n, v in dist.items()]; heapq.heapify(Q); cap = km(a, b)*far + 5; best = None
        while Q:
            v, n = heapq.heappop(Q)
            if v > dist.get(n, 9e9): continue
            if v > cap or best and v > best[0]: break
            if n in goal and (best is None or v + goal[n] < best[0]): best = (v + goal[n], n)
            for m, w in s.G[n].items():
                x = v + w
                if x < dist.get(m, 9e9): dist[m] = x; prev[m] = n; heapq.heappush(Q, (x, m))
        if not best: return None
        n = best[1]; P = [n]
        while n in prev: n = prev[n]; P.append(n)
        return P[::-1]
