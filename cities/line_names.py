# What people call the lines that a city's map knows by a code only (Tokyo's JY is the Yamanote Line, G the Ginza Line), from OpenStreetMap's
# routes, for the search box:   python -I -X utf8 cities/line_names.py       -> cities/line-names.json {"jp-tokyo.json": {"JY": ["Yamanote Line"]}; "=" before a name: sure, though the code has others}
# A route counts for a city's line when the code is the same and it begins beside that line (or inside the city's box).
import unicodedata, json, os, re, glob, sys, time, math, collections, urllib.request, urllib.parse; H = os.path.dirname(os.path.abspath(__file__)); sys.stdout.reconfigure(encoding='utf-8')
CACHE = sys.argv[1] if len(sys.argv) > 1 else None
def ask(r):
    if CACHE and os.path.exists(f'{CACHE}/{r}.tsv'): return open(f'{CACHE}/{r}.tsv', encoding='utf-8').read()
    q = '''PREFIX k: <https://www.openstreetmap.org/wiki/Key:>
PREFIX geo: <http://www.opengis.net/ont/geosparql#>
PREFIX osmrel: <https://www.openstreetmap.org/relation/>
SELECT ?s ?ref ?n (SAMPLE(?e0) AS ?e) (SAMPLE(?w) AS ?g) WHERE { ?s k:route "%s" . ?s k:ref ?ref . ?s k:name ?n . OPTIONAL { ?s k:name:en ?e0 } ?s osmrel:member ?b . ?b osmrel:member_pos 0 . ?b osmrel:member_id ?m . ?m geo:hasGeometry/geo:asWKT ?w } GROUP BY ?s ?ref ?n''' % r
    time.sleep(5); return urllib.request.urlopen(urllib.request.Request('https://qlever.dev/api/osm-planet?' + urllib.parse.urlencode({'query': q}), headers={'User-Agent': 'london-live-map/1.0', 'Accept': 'text/tab-separated-values'}), timeout=300).read().decode('utf-8')
un = lambda x: re.sub(r'^"(.*)"(@[\w-]+)?$', r'\1', x).replace('\\"', '"').strip(); LATIN = re.compile(r'^[\x00-ɏḀ-ỿ‐-’]*$')
GEN = set('line lines linea línea línia linha ligne linie linia linka lijn lini linja linje metro métro mrt lrt subway train trains rail railway light rapid transit tram u bahn s ubahn sbahn u-bahn s-bahn rer ter bts commuter regional express local via to the de la du of and rt jr cr route suburban city north south east west northbound southbound eastbound westbound up down inbound outbound loop branch section zug treno vlak tog stog trem tren train vlaky campuslinie ruta roja verde tunnelbana stadtbahn monorail canadian phase airport shuttle biotren linha fun'.split())
LW = re.compile(r'\b(?:lines?|l[ií]nea|l[ií]nia|linha|ligne|linie|linia|linka|lijn|lini|linja|linje|corridor|loop|shuttle|monorail|express|railway|connector)\b', re.I)
R = collections.defaultdict(list)
fold = lambda t: re.sub(r'[^a-z0-9]+', ' ', unicodedata.normalize('NFD', t.lower()).encode('ascii', 'ignore').decode()).strip()
for r in ('subway', 'light_rail', 'monorail', 'train'):
    for l in ask(r).split('\n')[1:]:
        c = l.split('\t')
        if len(c) < 5: continue
        ref, n, e = un(c[1]), un(c[2]), un(c[3]); m = re.search(r'(-?[\d.]+) (-?[\d.]+)', c[4])
        if not m or not ref or len(ref) > 5: continue
        for x in (e, n):
            if not x or not LATIN.match(x): continue
            S = re.split(r'\s*([(（:：\[;→⇒↔⇄•|/,]|=>|->|<->|>|–|—|\s-\s|\s(?:to|via|for)\s)\s*', x); hit = None
            for i in range(0, len(S), 2): # (the first part that calls itself a line; else what stands before a colon: never a mere destination)
                y = S[i].strip(' -)]'); y = re.sub(r'\s+', ' ', y); y = re.sub(r'\s+(?:Semi[- ]?Express|Limited Express|Express|Local|Rapid|Commuter|Through|Service|Regional|Special(?: Rapid)?|Shuttle|Semi-Exp\.|Ltd\.Exp\.|Nonstop|Northbound|Southbound|Eastbound|Westbound|Inbound|Outbound|\d)+$', '', y) if LW.search(re.sub(r'\s+\S+$', '', y)) else y
                y = re.sub(r'\bMain Line$', 'Line', y); y = re.sub(r'^JR (?:East |West |Central |Kyushu |Hokkaido |Shikoku )?', '', y); y = re.sub(r'^(?:Tokyo Metro|Toei(?: Subway)?|Osaka (?:Metro|Municipal Subway)|Tokyo subway) (?=.* Line)', '', y, flags=re.I)
                if y.startswith(ref + ' '): y = y[len(ref) + 1:]
                w = [t for t in re.split(r'[^\w]+', y.lower()) if t and t not in GEN and not re.search(r'\d', t) and t != ref.lower()]
                if re.search(r'bypass|\bstation$|\bsection line|^[a-z]+$', y, re.I): continue # (a track of the mappers', a station)
                if not (4 < len(y) < 34 and any(len(t) > 2 for t in w)): continue
                if LW.search(y) or i == 0 and len(S) > 1 and S[1] in (':', '：'): hit = (y, w); break
            if hit: R[ref].append((hit[0], float(m[2]), float(m[1]), hit[1])); break
out = {}; n = 0
for e in json.load(open(os.path.join(H, 'fr-index.json'), encoding='utf-8')):
    b = e.get('box'); f = os.path.join(H, os.path.basename(e.get('url') or '')) ; key = os.path.basename(f)
    if not b or key in out or not os.path.isfile(f): continue
    try: L = json.load(open(f, encoding='utf-8')).get('lines') or []
    except Exception: continue
    P = collections.defaultdict(list)
    for l in L:
        if l.get('kind') in ('train', 'metro') and l.get('name') in R: P[l['name']] += [p[:2] for p in l.get('pts') or []]
    got = {}
    for name, pts in P.items():
        C = collections.Counter(); kx = math.cos(math.radians(b[0])); N = {}; town = set(fold(e.get('name') or '').split()) | {'operator', 'municipal', 'system', 'network'}
        for x, la, lo, w in R[name]:
            if not (b[0] - .6 < la < b[2] + .6 and b[1] - .9 < lo < b[3] + .9) or not {fold(t) for t in w} - town: continue
            d = min((math.hypot(la - p[0], (lo - p[1])*kx) for p in pts if isinstance(p[0], (int, float))), default=9)*111
            if d < 1.5: C[fold(x)] += 1; N.setdefault(fold(x), x)
        C = collections.Counter({k: c for k, c in C.items() if not re.search(r'\d', name) or not re.fullmatch(r'\w[\w-]*\s+' + re.escape(name) + r'(?:\s+\w+)?', N[k])}) # ('Tåg 41' says no more than 41)
        if C: got[name] = [N[k] for k, _ in C.most_common(5)]
    if got: out[key] = dict(sorted(got.items())); n += len(got)
# the everyday names the routes do not give, or give one end's half of
MORE = {'jp-osaka.json': {'M': 'Midosuji Line', 'T': 'Tanimachi Line', 'Y': 'Yotsubashi Line', 'C': 'Chūō Line', 'S': 'Sennichimae Line', 'K': 'Sakaisuji Line', 'N': 'Nagahori Tsurumi-ryokuchi Line', 'I': 'Imazatosuji Line'},
  'jp-tokyo.json': {'G': 'Ginza Line', 'T': 'Tōzai Line', 'S': 'Shinjuku Line', 'Z': 'Hanzōmon Line', 'C': 'Chiyoda Line', 'E': 'Ōedo Line', 'JK': 'Keihin-Tōhoku Line', 'JA': 'Saikyō Line', 'JE': 'Keiyō Line', 'JO': 'Yokosuka Line|Sōbu Rapid Line', 'JM': 'Musashino Line', 'JI': 'Tsurumi Line', 'JL': 'Jōban Local Line', 'U': 'Yurikamome', 'R': 'Rinkai Line', 'NT': 'Nippori-Toneri Liner', 'SO': 'Sōtetsu Line', 'DT': 'Tōkyū Den-en-toshi Line', 'TY': 'Tōkyū Tōyoko Line', 'MG': 'Tōkyū Meguro Line', 'SG': 'Tōkyū Setagaya Line', 'KK': 'Keikyū Line', 'KO': 'Keiō Line', 'OH': 'Odakyū Odawara Line', 'TS': 'Tōbu Skytree Line', 'SI': 'Seibu Ikebukuro Line', 'SS': 'Seibu Shinjuku Line', 'JC': 'Chūō Line', 'JU': 'Ueno-Tōkyō Line'},
'xw-delhi.json': {'1': 'Red Line', '2': 'Yellow Line', '3': 'Blue Line', '4': 'Blue Line', '5': 'Green Line', '7': 'Pink Line', '8': 'Magenta Line', 'AEx': 'Airport Express|Orange Line'}, 'xw-mumbai.json': {'W': 'Western Line', 'C': 'Central Line|Main Line', 'H': 'Harbour Line', 'T': 'Trans-Harbour Line', 'U': 'Uran Line|Port Line'}, 'xw-noida.json': {'6': 'Violet Line'}, 'xw-gurgaon.json': {'9': 'Grey Line', 'RMGL': 'Rapid Metro Gurgaon|Rapid Metro'},
  'xw-beijing.json': {'24': 'Yizhuang Line', 'L1': 'Capital Airport Express|Airport Express|Airport Line', 'Xijiao': 'Xijiao Line|Western Suburban Line', '1': '~Batong Line|Line 1 and Batong Line', '4': '~Daxing Line|Line 4 and Daxing Line'}, 'xw-changping.json': {'27': 'Changping Line'}, 'xw-daxing.json': {'25N': 'Fangshan Line', 'T1': 'Yizhuang T1 Line'}, 'xw-fangshan.json': {'25S': 'Yanfang Line'}, 'xw-fengtai.json': {'S1': 'Line S1|Mentougou Line'},
  'xw-taipei.json': {'BL': 'Bannan Line|Blue Line', 'R': 'Tamsui-Xinyi Line|Red Line', 'G': 'Songshan-Xindian Line|Green Line', 'O': 'Zhonghe-Xinlu Line|Orange Line', 'BR': 'Wenhu Line|Brown Line', 'Y': 'Circular Line|Yellow Line'}}
for k, m in MORE.items():
    for c, v in m.items(): v = v.split('|'); v[0] = v[0][1:] if v[0][0] == '~' else ('' if c in ('JO', 'JU', 'SI', 'SS', 'OH', 'TS', 'KK') else '=') + v[0]; L = out.setdefault(k, {}).get(c) or []; out[k][c] = (v + [x for x in L if not any(fold(x).split()[-2:] == fold(y).split()[-2:] for y in v)])[:6]
json.dump(out, open(os.path.join(H, 'line-names.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(len(out), 'cities', n, 'lines', os.path.getsize(os.path.join(H, 'line-names.json')), 'bytes')
