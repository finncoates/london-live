# Japan's bus stops in Latin letters: the operators' own English names, or the readings their timetables give in kana ('えきまえどおり' ->
# 'Ekimae-dori'), from each feed's translations.txt; where a feed has none, OpenStreetMap's English name of the stop at that place.
#   python cities/jp_names.py [city …]     every cities/bs-*.json in Japan still with Japanese names (bus_cities.json, bus_cities.py have their feeds)
# The readings are kept in .build/jpnames/<city>.json. bus_bake.py calls names_of() itself for what is baked from now on.
import sys, os, re, io, csv, json, math, zipfile, unicodedata, collections, difflib
H = os.path.dirname(os.path.abspath(__file__)); CJK = re.compile(r'[ぁ-ヿ一-鿿々]')
KA = dict(zip('あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわゐゑをんがぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽゔぁぃぅぇぉゃゅょゎ',
    'a i u e o ka ki ku ke ko sa shi su se so ta chi tsu te to na ni nu ne no ha hi fu he ho ma mi mu me mo ya yu yo ra ri ru re ro wa i e o n ga gi gu ge go za ji zu ze zo da ji zu de do ba bi bu be bo pa pi pu pe po vu a i u e o ya yu yo wa'.split()))
def romaji(k): # Hepburn, no long-vowel marks, as the stations on the map are written (Otemachi, Shimbashi)
    k = ''.join(chr(ord(c) - 0x60) if 'ァ' <= c <= 'ヶ' else c for c in unicodedata.normalize('NFKC', k)); o = ''; dbl = False; i = 0
    while i < len(k):
        c = k[i]; n = k[i+1] if i + 1 < len(k) else ''; r = KA.get(c)
        if c == 'っ': dbl = True; i += 1; continue
        if c == 'ー': i += 1; continue
        if r is None: o += c; dbl = False; i += 1; continue
        if n and n in 'ゃゅょ' and r[-1] == 'i' and len(r) > 1: r = (r[:-1] if r[:-1] in ('sh', 'ch', 'j') else r[:-1] + 'y') + KA[n][1:]; i += 1
        elif n and n in 'ぁぃぅぇぉ' and len(r) > 1: r = {'fu': 'f', 'vu': 'v', 'te': 't', 'de': 'd', 'shi': 'sh', 'chi': 'ch', 'ji': 'j', 'tsu': 'ts', 'u': 'w', 'to': 't', 'do': 'd'}.get(r, r[:-1]) + KA[n]; i += 1
        if dbl: r = ('t' if r.startswith('ch') else r[0]) + r; dbl = False
        o += r; i += 1
    return re.sub(r'(?<=[a-z])ou|oo(?![a-z]*oo)', lambda m: 'o' if m[0][0] == 'o' else 'o', re.sub(r'uu', 'u', re.sub(r'ou|oo', 'o', o)))
END = [(r'駅(東口|西口|南口|北口|前)?$', 'eki', None), (r'前$', 'mae', '-mae'), (r'入口$', 'iriguchi', '-iriguchi'), (r'(通り|通)$', 'dori', '-dori'), (r'小学校$', 'shogakko', '-shogakko'), (r'中学校$', 'chugakko', '-chugakko'), (r'高校$', 'koko', '-koko'), (r'大学$', 'daigaku', '-daigaku'), (r'病院$', 'byoin', '-byoin'), (r'公園$', 'koen', '-koen'), (r'団地$', 'danchi', '-danchi'), (r'営業所$', 'eigyosho', '-eigyosho'), (r'神社$', 'jinja', '-jinja'), (r'公民館$', 'kominkan', '-kominkan'), (r'市役所$', 'shiyakusho', '-shiyakusho'), (r'役場$', 'yakuba', '-yakuba'), (r'団地$', 'danchi', '-danchi'), (r'車庫$', 'shako', '-shako'), (r'温泉$', 'onsen', ' Onsen')]
NUM = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}; RN = {1: 'ichi|it', 2: 'ni', 3: 'san', 4: 'yon|shi', 5: 'go', 6: 'roku', 7: 'nana|shichi', 8: 'hachi|hat', 9: 'kyu|ku', 10: 'ju'}
def named(ja, kana): # a stop's reading as its sign would have it: 'Chuo 2-chome', 'Oita Sta.', 'Shimin-byoin-mae'
    s = unicodedata.normalize('NFKC', ja).strip(); w = romaji(kana).strip().lower(); tail = ''
    if not w or CJK.search(w) or not re.search('[a-z]', w): return ''
    for a, b, c in LOAN:
        if a in s and b in w: w = w.replace(b, ' ' + c + ' ', 1); s = s.replace(a, '', 1)
    if re.search(r'\d条', s): w = re.sub(r'(\d+)\s*jo', r' \1-jo ', w, count=1) # (Sapporo's and Asahikawa's streets: 'Kita 5-jo Nishi 1-chome')
    w = re.sub(r'\s+', ' ', w).strip()
    m = re.search(r'([一二三四五六七八九十]|\d{1,2})丁目$', s)
    if m:
        n = NUM.get(m[1]) or int(m[1]); x = re.sub(r'(?:' + RN.get(n, 'xx') + r'|' + str(n) + r')\s*-?c?chome$', '', w)
        if x != w: return cap(x) + f' {n}-chome' if x.strip() else f'{n}-chome'
        w = re.sub(r'(?<=[a-z])c?chome$', '-chome', w)
    m = re.search(r'駅(東口|西口|南口|北口|前)?$', s)
    if m:
        side = {None: ('', ''), '前': ('mae', ''), '東口': ('higashiguchi', ' East'), '西口': ('nishiguchi', ' West'), '南口': ('minamiguchi', ' South'), '北口': ('kitaguchi', ' North')}[m[1]]; x = re.sub(r'\s*eki\s*' + side[0] + '$', '', w)
        if x != w and x: return cap(x) + ' Sta.' + side[1]
    for _ in range(3):
        for rx, rd, put in END:
            if put and re.search(rx, s) and w.endswith(rd) and len(w) > len(rd) + 1: tail = put + tail; w = w[:-len(rd)].rstrip(' -'); s = re.sub(rx, '', s); break
        else: break
    return cap(w) + tail
LOAN = [('バスセンター', 'basusenta', 'Bus Center'), ('バスターミナル', 'basutaminaru', 'Bus Terminal'), ('センター', 'senta', 'Center'), ('ターミナル', 'taminaru', 'Terminal'), ('ホテル', 'hoteru', 'Hotel'), ('ニュータウン', 'nyutaun', 'New Town'), ('スポーツ', 'supotsu', 'Sports'), ('プラザ', 'puraza', 'Plaza'), ('パーク', 'paku', 'Park'), ('ゴルフ', 'gorufu', 'Golf'), ('テニス', 'tenisu', 'Tennis'), ('プール', 'puru', 'Pool'), ('グランド', 'gurando', 'Ground'), ('クリニック', 'kurinikku', 'Clinic'), ('イオン', 'ion', 'Aeon'), ('モール', 'moru', 'Mall'), ('ショッピング', 'shoppingu', 'Shopping'), ('タウン', 'taun', 'Town'), ('ハイツ', 'haitsu', 'Heights'), ('ビル', 'biru', 'Bldg.')]
cap = lambda w: re.sub(r'n(?=[bmp][a-z])', 'm', re.sub(r'(^|[\s(/・])([a-z])', lambda m: m[1] + m[2].upper(), w.strip(' -')))
flat = lambda s: unicodedata.normalize('NFC', unicodedata.normalize('NFD', s).replace('̄', '')).strip()
ENG = re.compile(r'(?i)sta\b|station|school|hosp|univ|center|centre|office|shrine|temple|park|museum|hall|plaza|bldg|college|junior|near|bridge|street|town|city|chome|hotel|\d')
def names_of(z): # {a name in Japanese: in Latin letters} from a feed's translations, in the old format or the new one
    N = next((n for n in z.namelist() if n.endswith('translations.txt')), None); en, ka, ja, out = {}, {}, {}, {}
    if not N: return {}
    rd = lambda n: csv.DictReader(io.TextIOWrapper(z.open(n), 'utf-8-sig')); ST = {}
    if 'stops.txt' in z.namelist(): ST = {s['stop_id']: s['stop_name'] for s in rd('stops.txt')}
    for r in rd(N):
        l = (r.get('lang') or r.get('language') or '').strip().lower(); v = (r.get('translation') or '').strip()
        if 'trans_id' in r: k = r['trans_id']
        elif r.get('field_name') in ('stop_name', 'trip_headsign', 'stop_headsign', 'agency_name'): k = r.get('field_value') or (r['table_name'], r['field_name'], r.get('record_id'), r.get('record_sub_id'))
        else: continue
        if not v: continue
        if l == 'ja': ja[k] = v
        elif l == 'en': en[k] = v
        elif l == 'ja-hrkt': ka[k] = v
    if ka and en: # (a feed whose English is a machine's guess, not its reading: Akita's 桜町, Sakuramachi, was 'Chilling': the readings alone)
        P = lambda e: re.sub(r'[^a-z]', '', e.lower()).replace('ou', 'o').replace('uu', 'u').replace('oo', 'o'); nm = lambda k: k if isinstance(k, str) else ja.get(k) or ''
        R = {k: difflib.SequenceMatcher(None, P(en[k]), P(romaji(ka[k]))).ratio() for k in ka if en.get(k) and CJK.search(nm(k)) and not re.search('[ァ-ヴ]', nm(k)) and not ENG.search(en[k])}; low = [k for k, v in R.items() if v < .72]
        if len(R) > 20 and len(low) > .08*len(R): print('  its English left out:', len(low), 'of', len(R), 'nothing like their readings', [(nm(k), en[k]) for k in low[:3]]); low = [k for k in en if not re.search('[ァ-ヴ]', nm(k))]
        for k in low: del en[k]
    for k in {**ka, **en}:
        n = k if isinstance(k, str) else ja.get(k) or (ST.get(k[2]) if k[0] == 'stops' else None)
        if not n or not CJK.search(n): continue
        e = flat(en.get(k, '')); m = re.match(r'^(.*\S)\s*\((.+)\)$', e)
        if m: e = re.sub(r' (\d+)$', r' \1-chome', m[2]) if '丁目' in n else re.sub(r' Station$', ' Sta.', m[2])
        e = re.sub(r'\s+Eki[ -]?[Mm]ae$', ' Sta.', e)
        if not e or CJK.search(e) or len(e) < 2: e = named(n, ka.get(k, ''))
        elif e == e.lower() or e == e.upper() and len(e) > 4: e = cap(e.lower())
        e = re.sub(r'[ -]?(\d+) ?-?ch[oō]u?me\b', r' \1-chome', re.sub(r'^For (?=[A-Z])', '', e), flags=re.I).strip()
        if e: out.setdefault(n.strip(), e[:48])
    return out
PREF = {'yokohama': '神奈川県', 'kawasaki': '神奈川県', 'fujisawa': '神奈川県', 'machida': '東京都 神奈川県', 'osaka': '大阪府 兵庫県', 'sakai': '大阪府', 'hirakata': '大阪府', 'kobe': '兵庫県', 'himeji': '兵庫県', 'nishinomiya': '兵庫県', 'kyoto': '京都府', 'saitama': '埼玉県', 'chiba': '千葉県', 'kashiwa': '千葉県 茨城県', 'utsunomiya': '栃木県', 'nagoya': '愛知県', 'fukuoka': '福岡県', 'kitakyushu': '福岡県 山口県', 'matsuyama': '愛媛県', 'niigata': '新潟県', 'naha': '沖縄県', 'asahikawa': '北海道', 'kagoshima': '鹿児島県'}
def apply(d, T, by=None, la=None): # the names put into a baked city -> how many it had, and how many are still in Japanese
    near = lambda s: next((e for e, a, b in (by or {}).get(unicodedata.normalize('NFKC', s[1]).replace(' ', ''), ()) if math.hypot(a - s[2], (b - s[3])*.8) < .02), None); had = left = 0
    for s in d['stations']:
        if not CJK.search(s[1]): continue
        had += 1; e = T.get(s[1].strip()) or T.get(re.sub(r'方面$', '', s[1].strip())) or T.get(re.sub(r'\s*[(（].*?[)）]$', '', s[1])) or near(s)
        if e: T.setdefault(s[1].strip(), e); s[1] = e
        else: left += 1
    for p in d['sched']['patterns']:
        if CJK.search(p.get('dest') or ''):
            e = T.get(p['dest'].strip()); z = d['stations'][p['s'][-1]][1]
            if e: p['dest'] = e
            elif not CJK.search(z) and p['line'] not in z: p['dest'] = z
    return had, left
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); import urllib.request
    N = os.path.join(H, '.build', 'jpnames'); os.makedirs(N, exist_ok=True); F = {k: v for k, v in json.load(open(os.path.join(H, 'bus_cities.json'), encoding='utf-8')).items()}
    for m in re.finditer(r"^\s*'([\w-]+)': \('[^']*', '[^']*', '([^']+)', 'Asia/Tokyo'", open(os.path.join(H, 'bus_cities.py'), encoding='utf-8').read(), re.M): F.setdefault(m[1], ['', '', m[2], 'Asia/Tokyo'])
    by = collections.defaultdict(list); tsv = os.path.join(N, 'osm.tsv')
    if os.path.exists(tsv): # (OpenStreetMap's bus stops with name and name:en, by qlever.py)
        un = lambda s: re.sub(r'^"|"(@\w+|\^\^.*)?$', '', s)
        for l in open(tsv, encoding='utf-8').read().split('\n')[1:]:
            p = l.split('\t'); m = re.search(r'([-\d.]+) ([-\d.]+)', p[2]) if len(p) > 2 else None
            if m and not CJK.search(un(p[1])) and len(un(p[1])) > 1: by[unicodedata.normalize('NFKC', un(p[0])).replace(' ', '')].append((flat(un(p[1])), float(m[2]), float(m[1])))
        if os.path.exists(tsv.replace('osm.', 'osmkana.')): # (and those with a reading in kana, name:ja-Hira, or in Latin letters, name:ja_rm: 28,000 stops)
            for l in open(tsv.replace('osm.', 'osmkana.'), encoding='utf-8').read().split('\n'):
                p = l.split('\t'); m = re.search(r'([-\d.]+) ([-\d.]+)', p[2]) if len(p) > 2 else None
                if not m: continue
                n, v = un(p[0]), un(p[1]); kana = re.search(r'[\u3041-\u30ff]', v); e = named(n, v) if kana else flat(v) if re.search(r'[a-z]', v) and 'sii' not in v else ''
                if e and not CJK.search(e): by[unicodedata.normalize('NFKC', n).replace(' ', '')].append((e, float(m[2]), float(m[1])))
    plain = lambda e: re.sub(r'[^a-z0-9]', '', e.lower()).replace('ou', 'o').replace('uu', 'u'); ALL = collections.defaultdict(list) # a name read one way wherever it is known, in two places or more: 市役所前
    for n, v in by.items():
        if 24 < v[0][1] < 46 and v[0][2] > 123: ALL[n] += [(x[0], round(x[1], 1), round(x[2], 1)) for x in v]
    for c in os.scandir(N):
        if c.name.endswith('.json'):
            for n, e in json.load(open(c.path, encoding='utf-8')).items(): ALL[unicodedata.normalize('NFKC', n).replace(' ', '')].append((e, c.name, 0))
    SAME = {n: max(v, key=lambda x: len(x[0]))[0] for n, v in ALL.items() if len({plain(x[0]) for x in v}) == 1 and len({x[1:] for x in v}) > 1}; print(len(by), 'names by place,', len(SAME), 'the same everywhere')
    tot = [0, 0]
    for e in json.load(open(os.path.join(H, 'fr-index.json'), encoding='utf-8')):
        k = e['id'][3:]; f = os.path.join(H, f'bs-{k}.json')
        if not e['id'].startswith('bs-') or len(sys.argv) > 1 and k not in sys.argv[1:]: continue
        d = json.load(open(f, encoding='utf-8'))
        if d['sched'].get('tz') != 'Asia/Tokyo' or not any(CJK.search(s[1]) for s in d['stations']): continue
        c = os.path.join(N, k + '.json'); T = {}; src = 'no feed'
        if os.path.exists(c): T = json.load(open(c, encoding='utf-8')); src = 'kept'
        elif k in F:
            u = F[k][2]; u = u if u.startswith('http') else f'https://files.mobilitydatabase.org/{u}/latest.zip'
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'london-live-map/1.0'}), timeout=120) as r: T = names_of(zipfile.ZipFile(io.BytesIO(r.read())))
                json.dump(T, open(c, 'w', encoding='utf-8'), ensure_ascii=False); src = f'{len(T)} in its feed'
            except Exception as x: src = 'failed: ' + str(x)[:80]
        for s in d['stations']:
            q = unicodedata.normalize('NFKC', s[1]).replace(' ', '')
            if CJK.search(s[1]) and s[1].strip() not in T and q in SAME and not any(math.hypot(a - s[2], (b - s[3])*.8) < .02 for _, a, b in by.get(q, ())): T[s[1].strip()] = SAME[q]
        if k in PREF: # (the rest by the postcode list's readings and everyday words, where that is sure: jp_read.py)
            from jp_read import reader
            R = reader(PREF[k].split())
            for s in d['stations']:
                q = unicodedata.normalize('NFKC', s[1]).replace(' ', '')
                if CJK.search(s[1]) and s[1].strip() not in T and not any(math.hypot(a - s[2], (b - s[3])*.8) < .02 for _, a, b in by.get(q, ())):
                    e = R(s[1])
                    if e: T[s[1].strip()] = e
        h, l = apply(d, T, by); tot[0] += h; tot[1] += l
        if l < h: json.dump(d, open(f, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
        print(k, h, 'names,', l, 'still in Japanese;', src, [s[1] for s in d['stations'][5:400:80]], flush=True)
    print(tot)
