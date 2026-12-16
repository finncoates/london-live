# Japan's bus lines that have a name and no number ('ネオ瀬戸線', '循環線左回り') in Latin letters: the operator's own English name for the line, else
# the same sure readings as the stops' (jp_names.py, jp_read.py). What has a number keeps it: the page shows that alone.   python cities/jp_lines.py [city …]
import sys, os, re, json, unicodedata, collections; sys.stdout.reconfigure(encoding='utf-8')
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from jp_names import CJK, PREF; from jp_read import reader, towns
import jp_read
PRE = {'nagasaki': '長崎県', 'okayama': '岡山県', 'okayama-2': '岡山県', 'okayama-3': '岡山県', 'takasaki': '群馬県', 'takasaki-alllines': '群馬県', 'takasaki-joshin-bus': '群馬県', 'maebashi': '群馬県', 'aomori': '青森県', 'aomori-alllines': '青森県', 'towada': '青森県', 'kushiro': '北海道', 'kitami': '北海道', 'asahikawa': '北海道', 'asahikawa-2': '北海道', 'sapporo': '北海道', 'sapporo-2': '北海道', 'wakayama': '和歌山県', 'akita': '秋田県', 'yurihonjo': '秋田県', 'nagaoka': '新潟県', 'toyohashi': '愛知県', 'okazaki': '愛知県', 'oita': '大分県', 'ube': '山口県', 'fukuyama': '広島県', 'fukuyama-2': '広島県', 'takamatsu': '香川県', 'hitachinaka': '茨城県', 'ota': '群馬県', 'tsuruga': '福井県', 'miyakonojo': '宮崎県', 'sendai': '宮城県', **PREF}
TAIL = [('循環線左回り', ' Loop (anticlockwise)'), ('循環線右回り', ' Loop (clockwise)'), ('循環線', ' Loop'), ('循環', ' Loop'), ('高速シャトルバス', ' Express Shuttle'), ('シャトルバス', ' Shuttle'), ('高速線', ' Express'), ('急行線', ' Express'), ('本線', ' Main Line'), ('団地線', '-danchi Line'), ('線', ' Line')]
tot = [0, 0]; left = collections.Counter()
for e in json.load(open(os.path.join(H, 'fr-index.json'), encoding='utf-8')):
    k = e['id'][3:]; f = os.path.join(H, f'bs-{k}.json')
    if not e['id'].startswith('bs-') or len(sys.argv) > 1 and k not in sys.argv[1:]: continue
    d = json.load(open(f, encoding='utf-8'))
    if d['sched'].get('tz') != 'Asia/Tokyo': continue
    L = {p['line'] for p in d['sched']['patterns'] if CJK.search(p['line']) and not re.search(r'\d', unicodedata.normalize('NFKC', p['line']))}
    if not L: continue
    c = os.path.join(H, '.build', 'jpnames', k + '.json'); T = json.load(open(c, encoding='utf-8')) if os.path.exists(c) else {}; R = reader(PRE[k].split()) if k in PRE else lambda s: ''; N = {}
    OWN = {'南北': 'Namboku', '東西': 'Tozai', '市内': 'City', '空港': 'Airport', '病院': 'Hospital', '市民病院': 'City Hospital', '駅前': 'Station'}; get = lambda s: OWN.get(s) or T.get(s) or R(s)
    for l in L:
        s = unicodedata.normalize('NFKC', l).strip(); s = re.sub(r'\s*[(\[【].*?[)\]】]\s*$', '', s); o = T.get(l) or T.get(s) or ''
        if not o:
            for t, en in TAIL:
                if s.endswith(t):
                    b = s[:-len(t)]; w = [get(x) for x in re.split('[・･]', b) if x] if b else ['']; o = '–'.join(w).strip(' –') + en if all(w) or not b else ''; o = o.strip(); break
        o = re.sub(r'(?<=[a-z]{3})sen$', ' Line', re.sub(r'^(Bound for|For) ', '', o)).replace('（', ' (').replace('）', ')') if l.rstrip('）)').endswith('線') or '（' in o or o.startswith(('Bound', 'For ')) else o
        if o and not CJK.search(o) and len(o) <= 40: N[l] = o[0].upper() + o[1:]
        else: left[l] += 1
    tot[0] += len(L); tot[1] += len(N)
    if not N: continue
    for p in d['sched']['patterns']: p['line'] = N.get(p['line'], p['line'])
    for s in d['stations']:
        for q in s[4]: q[0] = N.get(q[0], q[0])
    json.dump(d, open(f, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False); print(k, len(L), '->', len(N), list(N.items())[:5], flush=True)
print(tot, [l for l, _ in left.most_common(40)])
