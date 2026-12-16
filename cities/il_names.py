# Israel's stops, stations and towns by their English names (from OpenStreetMap: name, name:en), for the timetable's Hebrew ones:
#   python -I cities/il_names.py      -> cities/names-il.json {Hebrew: English}
import json, re, os, urllib.request, urllib.parse, collections, sys; sys.stdout.reconfigure(encoding='utf-8')
H = os.path.dirname(os.path.abspath(__file__)); PRE = 'PREFIX k: <https://www.openstreetmap.org/wiki/Key:>\n'
def ask(q):
    r = urllib.request.Request('https://qlever.dev/api/osm-planet?' + urllib.parse.urlencode({'query': PRE + q}), headers={'User-Agent': 'london-live-map/1.0', 'Accept': 'text/tab-separated-values'})
    L = urllib.request.urlopen(r, timeout=300).read().decode('utf-8').split('\n')[1:]
    return [[re.sub(r'^"(.*)"(@\w+)?$', r'\1', c).replace('\\"', '"') for c in l.split('\t')] for l in L if l.count('\t')]
PLAIN = {'הורדה': 'Drop-off', 'איסוף': 'Pick-up', 'רציפים': 'Platforms', 'הורדה בלבד': 'Drop-off only', 'מסוף': 'Terminal', 'צפון': 'North', 'דרום': 'South', 'מערב': 'West', 'מזרח': 'East', 'מרכז': 'Centre', 'נתב"ג': 'Ben Gurion Airport', 'תל אביב מרכז': 'Tel Aviv - Savidor Central', 'תל אביב האוניברסיטה - אקספו': 'Tel Aviv - University (Expo)', 'תל אביב ההגנה': 'Tel Aviv - HaHagana', 'תל אביב השלום': 'Tel Aviv - HaShalom', 'בלינסון': 'Beilinson', 'וולפסון': 'Wolfson', 'קוממיות': 'Komemiyut', 'גני אביב': 'Ganei Aviv', 'יציאה': 'Exit', 'תל אביב יפו': 'Tel Aviv Yafo', 'רכבת האוניברסיטה': 'University Railway Station', 'מכללת לוינסקי': 'Levinsky College', 'ביה"ח איכילוב': 'Ichilov Hospital', 'רכבת': 'Railway Station', 'נמל תעופה בן גוריון': 'Ben Gurion Airport', 'טרמינל 3': 'Terminal 3', 'טרמינל 1': 'Terminal 1', 'רשל"צ': 'Rishon LeZion', 'משה דיין': 'Moshe Dayan', 'צומת קסם': 'Kesem Junction'}
norm = lambda s: re.sub(r'\s+', ' ', s.replace('״', '"').replace('׳', "'").replace('־', '-')).strip()
C = collections.defaultdict(collections.Counter)
for tag, w in (('k:highway "bus_stop"', 1), ('k:railway ?r', 5), ('k:public_transport ?p', 2), ('k:place ?p', 50), ('k:amenity "bus_station"', 5), ('k:highway ?h . ?s k:lit|k:surface|k:maxspeed ?x', .01)):
    R = ask(f'SELECT ?n ?e WHERE {{ ?s {tag} . ?s k:name ?n . ?s k:name:en ?e . FILTER(REGEX(?n, "[א-ת]")) }}'); print(tag, len(R))
    for n, e in R:
        e = re.sub(r'\s+', ' ', e).strip()
        if re.search('[א-ת]', e) or len(e) < 2: continue
        C[norm(n)][e] += w
out = {n: max(c.items(), key=lambda x: (x[1], -len(x[0])))[0] for n, c in sorted(C.items())}
out.update({k: v for k, v in PLAIN.items() if k not in out})
for n in [n for n in out if '/' in n]: # (a corner whose two streets are both known is put together by the page)
    a = [out.get(x.strip()) for x in n.split('/')]
    if all(a) and '/'.join(a) == re.sub(r'\s*/\s*', '/', out[n]): del out[n]
json.dump(out, open(os.path.join(H, 'names-il.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(len(out), 'names', os.path.getsize(os.path.join(H, 'names-il.json'))//1024, 'KB')
