# The train lines of Japan's cities that are named in Japanese only (JR東海道本線), by OpenStreetMap's English names, into names-jp.json,
# where the page looks them up:   python -I cities/jp_rail_lines.py        (after osm_world_lines.py)
import json, re, os, glob, sys, collections, urllib.request, urllib.parse; sys.stdout.reconfigure(encoding='utf-8')
H = os.path.dirname(os.path.abspath(__file__)); CJK = re.compile(r'[ぁ-ヿ一-鿿]')
NJ = json.load(open(os.path.join(H, 'names-jp.json'), encoding='utf-8')); want = collections.Counter()
for e in json.load(open(os.path.join(H, 'fr-index.json'), encoding='utf-8')):
    b = e.get('box'); f = os.path.join(H, os.path.basename(e['url']))
    if not b or not (24 < b[0] < 46 and 122 < b[1] < 146) or not os.path.exists(f) or (b[0] < 39 and b[1] < 130 and b[0] > 33.0 and b[1] > 125.5 and b[3] < 129.6): continue
    for l in json.load(open(f, encoding='utf-8')).get('lines') or []:
        if CJK.search(l['name']) and l['name'] not in NJ and '号线' not in l['name'] and '轨' not in l['name']: want[l['name']] += 1
q = '''PREFIX k: <https://www.openstreetmap.org/wiki/Key:>
SELECT ?n ?e (COUNT(?s) AS ?c) WHERE { ?s k:route ?r . VALUES ?r {"railway" "train" "light_rail" "subway" "tram" "monorail"} ?s k:name ?n . ?s k:name:en ?e . FILTER(REGEX(?n, "[ぁ-ヿ一-鿿]")) } GROUP BY ?n ?e'''
r = urllib.request.urlopen(urllib.request.Request('https://qlever.dev/api/osm-planet?' + urllib.parse.urlencode({'query': q}), headers={'User-Agent': 'london-live-map/1.0', 'Accept': 'text/tab-separated-values'}), timeout=300).read().decode('utf-8').split('\n')[1:]
base = lambda n: re.sub(r'^(JR|近鉄|名古屋鉄道|名鉄|阪急|阪神|京阪|南海|東武|西武|京成|京急|小田急|東急|京王|相鉄|西鉄|JR西日本|JR東日本|JR東海|JR九州|JR北海道|JR四国)\s*', '', re.sub(r'[\s(（:：].*$', '', n))
E = collections.defaultdict(collections.Counter); EB = collections.defaultdict(collections.Counter)
for l in r:
    c = [re.sub(r'^"(.*)"(@\w+)?$', r'\1', x) for x in l.split('\t')]
    if len(c) < 2 or CJK.search(c[1]): continue
    e = re.sub(r'\s*[(:：].*$', '', c[1]).strip(); e = re.sub(r'\bMain Line$', 'Line', e); e = re.sub(r'^JR (East|West|Central|Kyushu|Hokkaido|Shikoku) ', 'JR ', e)
    if 3 < len(e) < 30: E[c[0]][e] += 1; EB[base(c[0])][e] += 1
got = {}
MORE = {'JR東海道本線': 'JR Tokaido Line', '相鉄新横浜線': 'Sotetsu Shin-Yokohama Line', '近鉄特急ひのとり': 'Hinotori', 'まいづる': 'Maizuru', 'きのさき': 'Kinosaki', '水間鉄道': 'Mizuma Railway', '摩耶ケーブル線': 'Maya Cable Car', '叡山ケーブル': 'Eizan Cable Car', '山万': 'Yamaman Yukarigaoka Line', '相鉄厚木線': 'Sotetsu Atsugi Line', 'JR阪和線東羽衣支線': 'JR Hagoromo Line', '総武本線': 'Sobu Line', '山陽本線': 'Sanyo Line', '東海交通事業城北線': 'TKJ Johoku Line'}
for n in want:
    x = E.get(n) or EB.get(base(n)) or EB.get(base(n).replace('本線', '線'))
    if n in MORE: got[n] = MORE[n]
    elif x: got[n] = min(x.items(), key=lambda t: (-t[1], len(t[0])))[0]
print(len(want), 'lines in Japanese only,', len(got), 'found'); print([f'{k}={v}' for k, v in list(got.items())[:40]]); print('not:', [k for k in want if k not in got][:60])
NJ.update(got); json.dump(NJ, open(os.path.join(H, 'names-jp.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
