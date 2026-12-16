# Taiwan's bus stops in English, from OpenStreetMap (its mappers took them from the operators' signs): cities/names-twbus.json {name: English},
# loaded when buses there are in view. Needs .build/jpnames/osm.tsv (bus stops with name and name:en, by qlever.py: see jp_names.py)
import os, re, json, collections
H = os.path.dirname(os.path.abspath(__file__)); un = lambda s: re.sub(r'^"|"(@\w+|\^\^.*)?$', '', s); cjk = re.compile(r'[ぁ-ヿ一-鿿]'); T = collections.defaultdict(collections.Counter); old = json.load(open(os.path.join(H, 'names-tw.json'), encoding='utf-8'))
for l in open(os.path.join(H, '.build', 'jpnames', 'osm.tsv'), encoding='utf-8').read().split('\n')[1:]:
    p = l.split('\t'); m = re.search(r'([-\d.]+) ([-\d.]+)', p[2]) if len(p) > 2 else None
    if not m or not (21.8 < float(m[2]) < 25.4 and 119.9 < float(m[1]) < 122.1): continue
    n, e = un(p[0]).strip(), un(p[1]).strip()
    if cjk.search(e) or not cjk.search(n) or len(e) < 2: continue
    for a, b in ((r'\s*\(', ' ('), (r'Intersection', 'Int.'), (r'(Elementary|Primary) School', 'Elem. School'), (r'Junior High School', 'Jr. High School'), (r'Senior High School', 'High School'), (r'\bRoad\b', 'Rd.'), (r'\bStreet\b', 'St.'), (r'\bStation\b', 'Sta.'), (r'\bUniversity\b', 'Univ.'), (r'\bCommunity\b', 'Comm.'), (r'\s+', ' ')): e = re.sub(a, b, e)
    T[n][e] += 1
o = {}
for n, c in sorted(T.items()):
    e = c.most_common(1)[0][0]
    if n not in old and len(e) < 60: o[n] = e
for n in list(o): # (臺 and 台 are one letter, and stops' names carry their side street in brackets)
    for k in (n.replace('台', '臺'), n.replace('臺', '台')): o.setdefault(k, o[n]) if k not in old and n[0] in '台臺' else None
json.dump(o, open(os.path.join(H, 'names-twbus.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':')); print(len(o), os.path.getsize(os.path.join(H, 'names-twbus.json'))//1024, 'KB')
