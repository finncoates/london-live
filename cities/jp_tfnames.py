# The bus stops of Japan's shared timetable that are named in Japanese only (Hiroshima's, Kumamoto's, Odakyu's…), in Latin letters where the reading
# is sure: OpenStreetMap's name of the stop there, a name read alike everywhere, or Japan Post's town readings (jp_read.py).
#   python cities/jp_tfnames.py <stops.json>     stops.json: {feed: {name: [lat, lon]}} (cities/.build/rev44/jpsurvey.py asks the timetable for them)
#   -> cities/names-jpbus.json {name: English, or [[English, lat, lon], …] where it is read two ways}
import sys, os, re, json, math, unicodedata, collections; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.stdout.reconfigure(encoding='utf-8')
from jp_names import named, flat, CJK; from jp_read import reader
N = os.path.join(H, '.build', 'jpnames'); un = lambda s: re.sub(r'^"|"(@\w+|\^\^.*)?$', '', s); key = lambda n: unicodedata.normalize('NFKC', n).replace(' ', ''); by = collections.defaultdict(list)
for f, kana in (('osm.tsv', 0), ('osmkana.tsv', 1)):
    f = os.path.join(N, f)
    if not os.path.exists(f): continue
    for l in open(f, encoding='utf-8').read().split('\n'):
        p = l.split('\t'); m = re.search(r'([-\d.]+) ([-\d.]+)', p[2]) if len(p) > 2 else None
        if not m: continue
        n, v = un(p[0]), un(p[1]); e = (named(n, v) if re.search(r'[ぁ-ヿ]', v) else flat(v) if re.search(r'[a-z]', v) and 'sii' not in v else '') if kana else flat(v)
        if e and len(e) > 1 and not CJK.search(e): by[key(n)].append((e, float(m[2]), float(m[1])))
plain = lambda e: re.sub(r'[^a-z0-9]', '', e.lower()).replace('ou', 'o').replace('uu', 'u'); SAME = {}
for n, v in by.items():
    v = [x for x in v if 24 < x[1] < 46 and x[2] > 123]
    if len({plain(x[0]) for x in v}) == 1 and len({(round(x[1], 1), round(x[2], 1)) for x in v}) > 1: SAME[n] = max(v, key=lambda x: len(x[0]))[0]
PREF = dict(x.split(':') for x in ('北海道:43.06,141.35 青森県:40.82,140.74 岩手県:39.70,141.15 宮城県:38.27,140.87 秋田県:39.72,140.10 山形県:38.24,140.36 福島県:37.75,140.47 茨城県:36.34,140.45 栃木県:36.57,139.88 群馬県:36.39,139.06 埼玉県:35.86,139.65 千葉県:35.60,140.12 東京都:35.69,139.69 神奈川県:35.45,139.64 新潟県:37.90,139.02 富山県:36.70,137.21 石川県:36.59,136.63 福井県:36.07,136.22 山梨県:35.66,138.57 長野県:36.65,138.18 岐阜県:35.39,136.72 静岡県:34.98,138.38 愛知県:35.18,136.91 三重県:34.73,136.51 滋賀県:35.00,135.87 京都府:35.02,135.76 大阪府:34.69,135.52 兵庫県:34.69,135.18 奈良県:34.69,135.83 和歌山県:34.23,135.17 鳥取県:35.50,134.24 島根県:35.47,133.05 岡山県:34.66,133.93 広島県:34.40,132.46 山口県:34.19,131.47 徳島県:34.07,134.56 香川県:34.34,134.04 愛媛県:33.84,132.77 高知県:33.56,133.53 福岡県:33.61,130.42 佐賀県:33.25,130.30 長崎県:32.74,129.87 熊本県:32.79,130.74 大分県:33.24,131.61 宮崎県:31.91,131.42 鹿児島県:31.56,130.56 沖縄県:26.21,127.68').split()); PREF = {k: tuple(map(float, v.split(','))) for k, v in PREF.items()}; RD = {}
def read(n, la, lo): # (by the towns of the two prefectures nearest: at a border either may be the one)
    q = tuple(sorted(sorted(PREF, key=lambda p: math.hypot(PREF[p][0] - la, (PREF[p][1] - lo)*.8))[:1 if la > 41.5 else 2]))
    if q not in RD: RD[q] = reader(list(q))
    return RD[q](n)
OLD = json.load(open(os.path.join(H, 'names-jp.json'), encoding='utf-8')); out = collections.defaultdict(list); c = collections.Counter(); no = []
for feed, L in json.load(open(sys.argv[1], encoding='utf-8')).items():
    for n, (la, lo) in L.items():
        n = n.strip(); c['all'] += 1
        if n in OLD: c['known already'] += 1; continue
        k = key(n); near = min(((math.hypot(a - la, (b - lo)*.8), e) for e, a, b in by.get(k, ())), default=(9, ''))
        e = near[1] if near[0] < .03 else SAME.get(k) or ('' if k in by else read(n, la, lo)); how = 'there' if near[0] < .03 else 'everywhere' if k in SAME else 'read'
        e = re.sub(r'\s*\([^)]*\)$', '', e or '') # ("Jido Koen-mae (Children's Park)")
        if e and not CJK.search(e): c[how] += 1; out[n].append([e, la, lo])
        else: c['not sure'] += 1; no.append(n)
R = {n: v[0][0] if len({plain(x[0]) for x in v}) == 1 else v for n, v in sorted(out.items())}
f = os.path.join(H, 'names-jpbus.json'); json.dump(R, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(dict(c), len(R), 'names', os.path.getsize(f)//1024, 'KB'); print([f'{k}={v}' for k, v in list(R.items())[::max(1, len(R)//70)]]); print('not:', no[::max(1, len(no)//40)])
