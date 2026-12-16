# China's bus stops in Latin letters. Pinyin learnt from names already here in both scripts (names-cn.json's stations, OpenStreetMap's bus stops
# with name:en): each character's reading, and each pair's where it changes (重庆 Chongqing, 重 alone Zhong); only where that is sure.
# Everyday words in English, as the metro's own signs have them: 'Huaihai Middle Rd. · Shaanxi South Rd.' -> python cities/cn_names.py [--test|city …]
import sys, os, re, json, collections, unicodedata; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
H = os.path.dirname(os.path.abspath(__file__)); CJK = re.compile(r'[一-鿿]'); un = lambda s: re.sub(r'^"|"(@\w+|\^\^.*)?$', '', s)
INI = 'zh ch sh b p m f d t n l g k h j q x r z c s y w'.split(); FIN = 'iang iong uang ang eng ing ong ian iao uan uai ai ei ao ou an en in un ia ie iu ua uo ui ue ve a o e i u v er'.split()
SYL = {a + b for a in INI for b in FIN} | {'a', 'o', 'e', 'ai', 'ei', 'ao', 'ou', 'an', 'en', 'ang', 'eng', 'er'}
OKS = set('''a ai an ang ao ba bai ban bang bao bei ben beng bi bian biao bie bin bing bo bu ca cai can cang cao ce cen ceng cha chai chan chang chao che chen cheng chi chong chou chu chuai chuan chuang chui chun chuo ci cong cou cu cuan cui cun cuo da dai dan dang dao de dei deng di dian diao die ding diu dong dou du duan dui dun duo e en er fa fan fang fei fen feng fo fou fu ga gai gan gang gao ge gei gen geng gong gou gu gua guai guan guang gui gun guo ha hai han hang hao he hei hen heng hong hou hu hua huai huan huang hui hun huo ji jia jian jiang jiao jie jin jing jiong jiu ju juan jue jun ka kai kan kang kao ke ken keng kong kou ku kua kuai kuan kuang kui kun kuo la lai lan lang lao le lei leng li lia lian liang liao lie lin ling liu long lou lu luan lue lun luo lv ma mai man mang mao me mei men meng mi mian miao mie min ming miu mo mou mu na nai nan nang nao ne nei nen neng ni nian niang niao nie nin ning niu nong nu nuan nuo nv o ou pa pai pan pang pao pei pen peng pi pian piao pie pin ping po pou pu qi qia qian qiang qiao qie qin qing qiong qiu qu quan que qun ran rang rao re ren reng ri rong rou ru ruan rui run ruo sa sai san sang sao se sen seng sha shai shan shang shao she shei shen sheng shi shou shu shua shuai shuan shuang shui shun shuo si song sou su suan sui sun suo ta tai tan tang tao te teng ti tian tiao tie ting tong tou tu tuan tui tun tuo wa wai wan wang wei wen weng wo wu xi xia xian xiang xiao xie xin xing xiong xiu xu xuan xue xun ya yan yang yao ye yi yin ying yo yong you yu yuan yue yun za zai zan zang zao ze zei zen zeng zha zhai zhan zhang zhao zhe zhen zheng zhi zhong zhou zhu zhua zhuai zhuan zhuang zhui zhun zhuo zi zong zou zu zuan zui zun zuo'''.split())
def cuts(s, n): # a run of letters as n syllables, every way it can be
    if n == 0: return [[]] if not s else []
    return [[s[:k]] + r for k in range(1, min(6, len(s)) + 1) if s[:k] in OKS for r in cuts(s[k:], n - 1)]
WORDS = [('火车站', 'Railway Station'), ('汽车站', 'Bus Station'), ('客运站', 'Bus Station'), ('客运中心', 'Bus Station'), ('公交总站', 'Bus Terminal'), ('地铁站', 'Metro Station'), ('总站', 'Terminal'), ('东站', 'East Station'), ('西站', 'West Station'), ('南站', 'South Station'), ('北站', 'North Station'), ('枢纽站', 'Hub'), ('公交站', 'Bus Station'),
  ('人民医院', "People's Hospital"), ('中心医院', 'Central Hospital'), ('医院', 'Hospital'), ('小学', 'Primary School'), ('中学', 'Middle School'), ('大学', 'University'), ('学院', 'College'), ('幼儿园', 'Kindergarten'), ('学校', 'School'), ('人民广场', "People's Square"), ('广场', 'Square'), ('人民公园', "People's Park"), ('公园', 'Park'), ('小区', 'Estate'), ('社区', 'Community'), ('新村', 'New Village'), ('花园', 'Garden'), ('大厦', 'Building'), ('市场', 'Market'), ('大桥', 'Bridge'), ('桥', 'Bridge'),
  ('东路', 'East Rd.'), ('西路', 'West Rd.'), ('南路', 'South Rd.'), ('北路', 'North Rd.'), ('中路', 'Middle Rd.'), ('大道', 'Avenue'), ('大街', 'St.'), ('东街', 'East St.'), ('西街', 'West St.'), ('南街', 'South St.'), ('北街', 'North St.'), ('公路', 'Highway'), ('路口', 'Rd.'), ('路', 'Rd.'), ('街', 'St.'), ('工业园', 'Industrial Park'), ('派出所', 'Police Station'), ('邮局', 'Post Office'), ('银行', 'Bank'), ('宾馆', 'Hotel'), ('酒店', 'Hotel'), ('图书馆', 'Library'), ('博物馆', 'Museum'), ('体育馆', 'Gymnasium'), ('体育场', 'Stadium'), ('机场', 'Airport'), ('政府', 'Government'), ('市政府', 'City Government'), ('区政府', 'District Government'), ('加油站', 'Petrol Station'), ('法院', 'Court'), ('超市', 'Supermarket'), ('开发区', 'Development Zone')]
SIDE = {'东口': 'East', '西口': 'West', '南口': 'South', '北口': 'North', '东门': 'East Gate', '西门': 'West Gate', '南门': 'South Gate', '北门': 'North Gate', '正门': 'Main Gate', '东侧': 'East', '西侧': 'West', '南侧': 'South', '北侧': 'North', '东': 'East', '西': 'West', '南': 'South', '北': 'North', '站': '', '口': ''}
WD = dict(WORDS); LONG = max(map(len, WD))
def pairs():
    out = []
    for n, e in json.load(open(os.path.join(H, 'names-cn.json'), encoding='utf-8')).items():
        for x in (e if isinstance(e, list) else [[e]]): out.append((n, x[0] if isinstance(x, list) else x))
    f = os.path.join(H, '.build', 'jpnames', 'osm.tsv')
    for l in open(f, encoding='utf-8').read().split('\n')[1:]:
        p = l.split('\t'); m = re.search(r'([-\d.]+) ([-\d.]+)', p[2]) if len(p) > 2 else None
        if m and 73 < float(m[1]) < 135 and 18 < float(m[2]) < 54 and not (float(m[2]) > 30 and float(m[1]) > 124.5 and float(m[2]) < 41) and not (float(m[2]) < 25.4 and float(m[1]) > 118.5) and not (22.1 < float(m[2]) < 22.6 and 113.8 < float(m[1]) < 114.5): out.append((un(p[0]), un(p[1])))
    return list(dict.fromkeys(out))
ENG = {x for e in WD.values() for x in re.findall('[a-z]+', e.lower())} | set('road rd street st station avenue ave university north south east west middle central new old village town garden plaza center centre gate temple mountain lake river hotel mall port line stop bus metro subway railway exit of the and international no first second'.split())
ZERO = set('安鞍岸案暗庵按昂奥澳傲爱艾埃哀恩鄂峨鹅额恶俄欧鸥殴偶藕儿二尔耳洱阿啊敖袄熬鳌坳黯俺谙嗳蔼矮隘碍娥蛾厄扼遏鳄饵贰呕瓯讴')
def learn(P):
    L = []
    for z, e in P:
        z = re.sub(r'[（(].*?[)）]', '', z).strip(); e = re.sub(r'\(.*?\)', '', e); t = unicodedata.normalize('NFD', e.replace('ü', 'v')); t = ''.join(c for c in t if not unicodedata.combining(c)).lower()
        if not re.fullmatch(r'[\u4e00-\u9fff]{2,10}', z): continue
        for body, tail in [(z, '')] + [(z[:-k], z[-k:]) for k in range(1, min(4, len(z) - 1)) if z[-k:] in WD or z[-k:] == '站']: # ('西藏中路' 'Xizang Road (M)': the part before the ordinary word)
            mine = set(re.findall('[a-z]+', WD.get(tail, '').lower())) | ({'station', 'road', 'rd', 'street', 'st', 'lu', 'jie', 'stop'} if tail else set()); tok = re.findall(r"[a-z']+", t)
            if any(x in ENG and x not in mine for x in tok): continue # ('Minquan North' for 民权北: its last letter isn't read there)
            w = ' '.join(x for x in tok if x not in mine)
            w = re.sub(r"[^a-z]", '', w); c = cuts(w, len(body)) if len(w) <= 6*len(body) else []
            c = [q for q in c if all((r[0] in 'aoe') == (ch in ZERO) for ch, r in zip(body, q))] # ('Nanyuan' for 南园村 left its last letter out: not nan-yu-an)
            if c and (len(body) > 1 or tail): L.append((body, c)); break
    C = None
    for turn in range(8): # (which way a name divides, 'xi'ang' or 'xiang', by how its characters are read in all the others)
        N = collections.defaultdict(collections.Counter); B = collections.defaultdict(collections.Counter)
        for body, c in L:
            V = [.02**sum(r[0] in 'aoe' for r in q[1:]) for q in c] # (inside a word such a syllable is written with an apostrophe: 'xiang' is hardly ever 'xi'ang')
            if C is None: t = sum(V); W = [v/t for v in V]
            else:
                W = []
                for q, w in zip(c, V):
                    for ch, r in zip(body, q): w *= (C[ch][r] + .02)/(T[ch] + 1)
                    W.append(w)
                t = sum(W) or 1; W = [w/t for w in W]
            for q, w in zip(c, W):
                if w < .01: continue
                for k, (ch, r) in enumerate(zip(body, q)):
                    N[ch][r] += w
                    if k: B[body[k-1:k+1]][(q[k-1], r)] += w
        C = N; T = {ch: sum(v.values()) for ch, v in C.items()}
    return C, B, len(L)
def reader(C, B):
    sure = {}
    for c, v in C.items():
        (r, k), t = v.most_common(1)[0], sum(v.values())
        if k >= 1.8 and k/t >= .9: sure[c] = r
    two = {}
    for c, v in B.items():
        (r, k), t = v.most_common(1)[0], sum(v.values())
        if k >= 1.5 and k/t >= .8: two[c] = r
    def syl(s): # -> its syllables, or None
        o = [None]*len(s)
        for i in range(len(s) - 1):
            if s[i:i+2] in two: a, b = two[s[i:i+2]]; o[i] = o[i] or a; o[i+1] = b
        for i, c in enumerate(s):
            if o[i] is None: o[i] = sure.get(c)
        return o if all(o) else None
    def word(s):
        y = syl(s)
        if not y: return None
        o = y[0]
        for x in y[1:]: o += ("'" if x[0] in 'aoe' else '') + x
        return o[0].upper() + o[1:]
    def part(s): # 'a place and what it is'
        for k in range(min(LONG, len(s)), 0, -1):
            w = s[-k:]
            if w in WD and (len(s) > k or k > 2):
                b = s[:-k]
                if not b: return WD[w]
                m = re.fullmatch(r'市?第([一二三四五六七八九十])', b)
                if m: return f"No. {'一二三四五六七八九十'.index(m[1]) + 1} {WD[w]}"
                a = word(b) if len(b) < 5 else part(b) if any(b.endswith(x) for x in WD) else word(b); return a and a + ' ' + WD[w]
        return word(s)
    def name(z):
        s = unicodedata.normalize('NFKC', z).strip(); s = re.sub(r'\s*\((.*?)\)\s*$', '', s); s = re.sub(r'(?<=[一-鿿]{2})站$', '', s) if not any(s.endswith(x) for x in WD) else s; out = []
        for x in re.findall(r'[一-鿿]+|[^一-鿿]+', s):
            if not CJK.match(x): out.append(x.strip(' ·-/')); continue
            q = [y for y in re.split(r'(?<=[一-鿿]{2}公路)|(?<=[一-鿿]{2}大道)|(?<=[一-鿿]{2}大街)|(?<=[一-鿿]{2}路)(?!口)|(?<=[一-鿿]{2}街)(?![道区口])', x) if y] # ('长乐路陕西南路': two roads that meet)
            p = []
            for y in q:
                if p and y in SIDE: p[-1] = p[-1] + ' ' + SIDE[y] if p[-1] else p[-1]; continue
                if p and y in WD: p[-1] = p[-1] and p[-1] + ' ' + WD[y]; continue # ('和平路小学': Heping Rd. Primary School)
                t = next((k for k in SIDE if len(k) > 1 and y.endswith(k) and len(y) > len(k) + 1), '') or (y[-1] if y[-1] in '东西南北' and len(y) > 3 else '')
                v = part(y[:-len(t)] if t else y); p.append(v and (v + ' ' + SIDE[t] if t else v))
            if not all(p): return ''
            out.append(' · '.join(p))
        return re.sub(r'\s+', ' ', ' '.join(o for o in out if o)).strip()[:60]
    return name, word
if __name__ == '__main__':
    P = pairs()
    if '--test' in sys.argv:
        A = [p for i, p in enumerate(P) if i % 5]; C, B, n = learn(A); name, word = reader(C, B); ok = bad = none = 0; ex = []
        F = lambda e: re.sub(r'[^a-z]', '', ''.join(c for c in unicodedata.normalize('NFD', e.replace('ü', 'v').lower()) if not unicodedata.combining(c)))
        for z, e in [p for i, p in enumerate(P) if not i % 5]:
            if not re.fullmatch(r'[一-鿿]{2,8}', z) or not cuts(F(e), len(z)): continue
            w = word(z)
            if not w: none += 1
            elif F(w) == F(e): ok += 1
            else: bad += 1; ex.append((z, e, w))
        print(len(P), 'names,', n, 'learnt from,', len(C), 'characters; on', ok + bad + none, 'others: right', ok, 'wrong', bad, 'not sure', none, ex[:25])
        for z in ('东华园社区', '重庆路', '长乐路陕西南路', '上海火车站', '市第一人民医院', '朝阳门外', '厦门北站', '乐清湾路', '蚌埠路', '西藏中路南京东路', '行知路', '银行', '人民广场(西藏中路)'): print(z, '->', name(z))
    else:
        C, B, n = learn(P); name, word = reader(C, B); tot = [0, 0]; L = collections.Counter(); miss = collections.Counter()
        for e in json.load(open(os.path.join(H, 'fr-index.json'), encoding='utf-8')):
            k = e['id'][3:]; f = os.path.join(H, f'bs-{k}.json')
            if not e['id'].startswith('bs-') or len(sys.argv) > 1 and k not in sys.argv[1:]: continue
            d = json.load(open(f, encoding='utf-8'))
            if d['sched'].get('tz') not in ('Asia/Shanghai', 'Asia/Urumqi'): continue
            h = l = 0; T = {}; LT = {}
            for s in d['stations']:
                if CJK.search(s[1]):
                    h += 1; q = T.get(s[1]) or name(s[1])
                    if q and not CJK.search(q): T[s[1]] = q; s[1] = q
                    else: l += 1; miss.update(c for c in s[1] if CJK.match(c) and c not in C)
            for p in d['sched']['patterns']:
                if CJK.search(p.get('dest') or ''):
                    q = T.get(p['dest']) or name(p['dest']); z = d['stations'][p['s'][-1]][1]
                    if q and not CJK.search(q): p['dest'] = q
                    elif not CJK.search(z): p['dest'] = z
                if CJK.search(p['line']): # ('浦东12路' -> 'Pudong 12', '夜12' 'N12')
                    o = unicodedata.normalize('NFKC', p['line']); m = re.fullmatch(r'([一-鿿]*)([A-Z]{0,2}\d{1,4}[A-Z]{0,2}(?:-\d+)?)(路)?(支线|支|区间|快线|快|专线|线|号线)?', o)
                    if m:
                        a = {'夜': 'N', '夜宵': 'N', '快': 'K', '快线': 'K', '专': 'Z', '专线': 'Z'}.get(m[1]) if m[1] else ''; a = a if a is not None else (word(m[1]) or None) and word(m[1]) + ' '
                        if a is not None: LT[p['line']] = a + m[2] + {'支线': ' branch', '支': ' branch', '区间': ' short', '快线': ' express', '快': ' express'}.get(m[4], '')
                    p['line'] = LT.get(p['line'], p['line'])
                if CJK.search(p['line']): L[re.sub(r'\d+', '#', p['line'])] += 1
            tot[0] += h; tot[1] += l
            for s in d['stations']:
                for q in s[4]: q[0] = LT.get(q[0], q[0])
            if h > l or LT: json.dump(d, open(f, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
            if h > 3000: print(k, h, 'names,', l, 'still in Chinese', [s[1] for s in d['stations'][7:2000:400]], flush=True)
        print(tot, L.most_common(40), ''.join(c for c, _ in miss.most_common(80)))
