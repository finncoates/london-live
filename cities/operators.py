# Who runs each worldwide city's metro and trams, by the name people know (a card said "Noida", the district, for the Delhi Metro), from OpenStreetMap's
# routes:   python -I -X utf8 cities/operators.py DIR [--fetch] [--show]      DIR holds the answers, one .tsv a kind; --fetch asks QLever again
# Only files with a timetable or an estimate of their own show the name: their "op", and a pattern's "op" where a line is run by another.
import sys, re, json, glob, os, math, collections, time, urllib.request, urllib.parse, unicodedata
H = os.path.dirname(os.path.abspath(__file__)); D = sys.argv[1]; SHOW = '--show' in sys.argv; KINDS = ('subway', 'light_rail', 'monorail', 'tram')
if '--fetch' in sys.argv:
    for r in KINDS:
        q = '''PREFIX k: <https://www.openstreetmap.org/wiki/Key:>
PREFIX geo: <http://www.opengis.net/ont/geosparql#>
PREFIX osmrel: <https://www.openstreetmap.org/relation/>
SELECT ?s ?ref ?n ?o ?oe ?w ?we (SAMPLE(?x) AS ?g) WHERE { ?s k:route "%s" . ?s osmrel:member ?b . ?b osmrel:member_pos 0 . ?b osmrel:member_id ?m . ?m geo:hasGeometry/geo:asWKT ?x . OPTIONAL { ?s k:ref ?ref } OPTIONAL { ?s k:name ?n } OPTIONAL { ?s k:operator ?o } OPTIONAL { ?s <https://www.openstreetmap.org/wiki/Key:operator:en> ?oe } OPTIONAL { ?s k:network ?w } OPTIONAL { ?s <https://www.openstreetmap.org/wiki/Key:network:en> ?we } } GROUP BY ?s ?ref ?n ?o ?oe ?w ?we''' % r
        open(f'{D}/{r}.tsv', 'wb').write(urllib.request.urlopen(urllib.request.Request('https://qlever.dev/api/osm-planet?' + urllib.parse.urlencode({'query': q}), headers={'User-Agent': 'london-live-map/1.0', 'Accept': 'text/tab-separated-values'}), timeout=300).read()); time.sleep(15)
un = lambda x: re.sub(r'^"(.*)"(@[\w-]+)?$', r'\1', x).replace('\\"', '"').strip()
latin = lambda t: bool(t) and not re.search(r'[^\x00-\u024f\u1e00-\u1eff\u2010-\u201f]', t)
CYR = dict(zip('абвгдежзийклмнопрстуфхцчшщъыьэюяіїєґў', 'a b v g d e zh z i y k l m n o p r s t u f kh ts ch sh shch _ y _ e yu ya i yi ye g u'.split())); CYR['ё'] = 'yo'
def lat(t): return ''.join((lambda r: '' if r == '_' else r.capitalize() if c.isupper() and r else r)(CYR.get(c.lower(), c)) for c in t)
G = collections.defaultdict(list); EN = collections.defaultdict(collections.Counter)
for r in KINDS:
    for l in open(f'{D}/{r}.tsv', encoding='utf-8').read().split('\n')[1:]:
        c = l.split('\t')
        if len(c) < 8: continue
        m = re.search(r'(-?[\d.]+) (-?[\d.]+)', c[7]); ref, n, o, oe, w, we = map(un, c[1:7])
        if not m or not (o or oe or w or we): continue
        if w and we: EN[w][we] += 1
        if o and oe: EN[o][oe] += 1
        G[(round(float(m[2])), round(float(m[1])))].append((float(m[2]), float(m[1]), ref, n, o, oe, w, we))
EN = {k: v.most_common(1)[0][0] for k, v in EN.items()}
# names that are no names, and those the rule below gets wrong or cannot write in our letters
JUNK = re.compile(r'^(?:\w\w:.*|local|city|municipal|vlt|tramvai|tramway|mr|trams?|metro|light rail)$', re.I)
FIX = {'宁波市轨道交通': 'Ningbo Rail Transit', '济南轨道交通': 'Jinan Metro', '沈阳有轨电车': 'Shenyang Tram', '南京有轨电车': 'Nanjing Tram', '嘉兴有轨电车': 'Jiaxing Tram', 'متروی تهران': 'Tehran Metro', 'قطار شهری مشهد': 'Mashhad Urban Railway',
  'نقل تونس': 'Transtu', 'الشركة المصرية لإدارة وتشغيل المترو': 'Cairo Metro', '평양 궤도전차': 'Pyongyang Tram', '평양 지하철도': 'Pyongyang Metro', '広島電鉄': 'Hiroshima Electric Railway', 'WBTC': 'West Bengal Transport Corporation', 'PTV - Metropolitan Trams': 'Yarra Trams',
  'STC Metro': 'Mexico City Metro (STC)', 'Transdev': '', 'RATP-DEV': '', 'Mitre': '', 'COTPA': 'Oklahoma City Streetcar', 'Alcaldía de Cuenca': 'Tranvía de Cuenca', 'Kayseri Ulaşım A.Ş.': 'Kayseray', 'Tabriz Urban Railway Organization': 'Tabriz Metro', 'STRS': 'Rabat-Salé Tramway', 'Serco Group': 'Dubai Tram',
  'Комитет по Транспорту Санкт-Петербурга': 'Gorelektrotrans', 'Миколаївелектротранс': 'Mykolaiv Tram', 'Миколаївський трамвай': 'Mykolaiv Tram', 'Estram': 'EsTram', 'Московский метрополитен': 'Moscow Metro'}
# districts and suburbs whose lines are a bigger neighbour's, and cities where nothing is recorded but the name would be wrong as "<city> Metro"
PART = {'pudong': 'Shanghai', 'hanyang': 'Wuhan', 'xinzheng': 'Zhengzhou', 'zhengzhou-airport-economy-zone': 'Zhengzhou', 'zhangqiu': 'Jinan', 'ziyang': 'Chengdu', 'wenling': 'Taizhou'}; NODEF = set('avellaneda berazategui caseros duque-de-caxias gregorio-de-laferrere isidro-casanova jose-c-paz concepcion vina-del-mar johannesburg sandton cape-town p530-910 port-louis nashville albuquerque xiangshan'.split())
def nice(o, oe, w, we): # the network's name first (the "Delhi Metro", not its company), but not a tariff union's
    for a, b in ((we, w), (oe, o)):
        if b in FIX or a in FIX: return FIX.get(b) or FIX.get(a) or ''
        t = a or EN.get(b) or (b if latin(b) else '')
        t = re.sub(r'\s+', ' ', t.split(';')[0]).strip()
        if t and not latin(t): t = ''
        if t and not JUNK.match(t) and not (b == w and re.search(r'verbund|ilfov', t, re.I) and (o or oe)): return t
    for b in (o, w): # (Cyrillic: the name in the quotes, else what is left without the legal form)
        if not re.search(r'[а-яА-ЯіїєІЇЄ]', b) or re.search(r'[^\x00-\u052f\u2010-\u201f№]', b): continue
        b = b.split(';')[0]; m = re.search(r'[«“"]+([^»”"]+)', b); t = m[1] if m else re.sub(r'^(?:МУП|МП|ГУП|ГП|АО|ОАО|ООО|КП|КТП|ДП|МКП|МБУ|МАУ|ЕМУП)\s+', '', b)
        if re.search(r'метрополитен|метро$', t, re.I): return '* Metro'
        if len(t) > 3: t = lat(t.strip()); return '* Tram' if ' ' in t or re.search(r'^(?:gor|city)?elektrotransport', t, re.I) else t
    return ''
km = lambda a, b, c, d: math.hypot((a - c)*111.2, (b - d)*111.2*math.cos(math.radians(a))); done = 0; seen = collections.defaultdict(set); none = []
for f in sorted(glob.glob(H + '/xw-*.json')):
    d = json.load(open(f, encoding='utf-8')); S = d.get('sched'); key = os.path.basename(f)
    if not S: continue
    L = collections.defaultdict(list)
    for l in d['lines']:
        if l['kind'] in ('metro', 'tram'): L[(l['kind'], l['name'])].append(l['pts'])
    old = d.get('op'); slug = key[3:-5]; city = PART.get(slug) or d.get('opn') or old; N = {}; A = collections.defaultdict(collections.Counter)
    for k, P in L.items():
        V = collections.Counter(); cells = {(int(round(p[0])) + i, int(round(p[1])) + j) for q in P for p in q[::10] for i in (-1, 0, 1) for j in (-1, 0, 1)}
        for c in cells:
            for x in G.get(c, ()):
                if not (x[2] == k[1] or k[1] in x[3]) or min(km(x[0], x[1], *p) for q in P for p in q) > 0.8: continue
                t = nice(*x[4:])
                if re.search(r'tramva[yi]|^\* Tram', t): t = '* Tram'
                if t: V[t.replace('*', city)] += 1
        if V: N[k] = V.most_common(1)[0][0]; A[k[0]][N[k]] += 1
    top = {k: c.most_common(1)[0][0] for k, c in A.items()}; every = sum(A.values(), collections.Counter())
    P = [p for p in S['patterns'] if p['kind'] in ('metro', 'tram')]
    if not every: none.append(key)
    if not P or not every and slug in NODEF: continue
    who = [N.get((p['kind'], p['line'])) or top.get(p['kind']) or (city if slug in NODEF else f"{city} {p['kind'].capitalize()}") for p in P]; best = collections.Counter(who).most_common(1)[0][0]
    if old and os.path.basename(f)[3:-5] != re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', old).encode('ascii', 'ignore').decode().lower()).strip('-') and not d.get('opn'): continue # (named by hand, or by its own timetable)
    for p in S['patterns']:
        if p['kind'] not in ('metro', 'tram') and not p.get('op') and not d.get('opn'): p['op'] = old
    for p, w in zip(P, who):
        p.pop('op', None)
        if w != best: p['op'] = w
    d['op'] = best; d['opn'] = d.get('opn') or old; done += 1; seen[' / '.join(sorted(set(who)))].add(key[3:-5])
    if not SHOW: json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(done, 'files named;', len(none), 'without a name:', ' '.join(x[3:-5] for x in none))
if SHOW:
    for k, v in sorted(seen.items()): print(k, '<-', ', '.join(sorted(v)))
