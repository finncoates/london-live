# Where osm_buses.py is needed: cities with 10 or more bus routes whose frequency OpenStreetMap knows and no buses in the shared timetable.
#   python -u cities/osm_buses_where.py   (about 25 minutes; needs .build/world/bus_interval.tsv and bus_int_pts.tsv, two QLever queries: route=bus relations with an interval, and a point of each)
import json,re,math,collections,sys,urllib.request,gzip,time
sys.stdout.reconfigure(encoding='utf-8')
W=json.load(open('cities/world.json',encoding='utf-8'))['cities']; IX=json.load(open('cities/fr-index.json',encoding='utf-8')); G={}
for w in W: G.setdefault((int(w[1]),int(w[2])),[]).append(w)
I={}
for l in open('cities/.build/world/bus_interval.tsv',encoding='utf-8').read().split('\n')[1:]:
    x=l.split('\t')
    if len(x)>5: I[re.search(r'(\d+)>',x[0])[1]]=x
D=lambda a,b:math.hypot((a[0]-b[0])*111.3,(a[1]-b[1])*111.3*math.cos(math.radians(a[0])))
C=collections.defaultdict(list)
for l in open('cities/.build/world/bus_int_pts.tsv',encoding='utf-8').read().split('\n')[1:]:
    m=re.search(r'relation/(\d+)>\s+"?POINT\(([-\d.]+) ([-\d.]+)',l)
    if not m or m[1] not in I: continue
    p=(float(m[3]),float(m[2])); c=[w for y in (-1,0,1) for x in (-1,0,1) for w in G.get((int(p[0])+y,int(p[1])+x),[]) if D(p,w[1:3])<30]
    if c: w=max(c,key=lambda w:w[3]/(1+D(p,w[1:3])/8)**2); C[w[0],w[4],w[1],w[2],w[3]].append(m[1])
EU='de ch at nl be fr it es pt gb ie dk no se fi cz pl hu sk si lu li ee lv lt us ca au nz jp kr'.split()
out=[]
for k,v in sorted(C.items(),key=lambda x:-len(x[1])):
    if len(v)<10 or k[1] in EU[:0]: continue
    b=[e['id'] for e in IX if e['id'].startswith('bs-') and e.get('ctr') and D(e['ctr'],k[2:4])<15]
    h=(12-round(k[3]/15))%24
    try:
        la,lo=k[2],k[3]; d=json.loads(gzip.decompress(urllib.request.urlopen(urllib.request.Request(f'https://api.transitous.org/api/v6/map/trips?min={la-.04:.3f},{lo-.05:.3f}&max={la+.04:.3f},{lo+.05:.3f}&startTime=2026-12-15T{h:02d}:00:00Z&endTime=2026-12-15T{h:02d}:02:00Z&zoom=14',headers={'User-Agent':'london-live-map/1.0','Accept-Encoding':'gzip'}),timeout=40).read())); n=sum(x['mode']=='BUS' for x in d)
    except Exception as e: n=repr(e)[:20]
    if not b and (n==0 or isinstance(n,int) and n<10): out.append([*k,v]); print(k[0],k[1],k[4],'relations',len(v),'shared',n)
    time.sleep(.15)
json.dump(out,open('cities/.build/world/bus_int_cities.json','w',encoding='utf-8'),ensure_ascii=False); print(len(out),sum(len(o[5]) for o in out),'of',len(C))
