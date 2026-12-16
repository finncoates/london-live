# How a Japanese bus stop's name is read, where nobody has written it down: the place in it by Japan Post's own readings of every town
# (utf_ken_all.zip, free of rights), the rest from a list of everyday words ('in front of the primary school'). reader(prefectures)(name) -> Latin letters
import sys, os, re, io, csv, zipfile, unicodedata, collections
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, '.build'); sys.path += [H, os.path.join(B, 'pylib')]
from jp_names import named, cap, romaji, CJK
hira = lambda k: ''.join(chr(ord(c) - 0x60) if 'ァ' <= c <= 'ヶ' else c for c in unicodedata.normalize('NFKC', k))
DIG = '一二三四五六七八九十'; _T = {}
def towns(prefs): # {a town's name: its reading}, where all the prefecture's towns of that name are read alike, or nearly all
    if not _T:
        for r in csv.reader(io.TextIOWrapper(zipfile.ZipFile(os.path.join(B, 'jpnames', 'ken.zip')).open('utf_ken_all.csv'), 'utf-8')):
            n, k = re.sub(r'（.*', '', r[8]), re.sub(r'[（(].*', '', unicodedata.normalize('NFKC', r[5])); c, ck = re.sub(r'^.*?[市郡](?=.+[区町村]$)', '', r[7]), ''
            for a, b in ((n, k), (re.sub(r'^大字', '', n), k)):
                if CJK.search(a) and '以下に' not in a and '、' not in a and len(a) > 1: _T.setdefault(r[6], collections.defaultdict(collections.Counter))[a][hira(b)] += 1
    o = collections.defaultdict(collections.Counter)
    for p in prefs:
        for n, c in _T[p].items(): o[n].update(c); m = re.match(r'(.{2,})[町]$', n); m and [o[m[1]].update({re.sub(r'(ちょう|まち)$', '', k): v}) for k, v in c.items()]
    return {n: re.sub('しよ$', 'しょ', c.most_common(1)[0][0]) for n, c in o.items() if c.most_common(1)[0][1] >= .7*sum(c.values())}
WORD = dict(x.split(':') for x in ('小学校:しょうがっこう 中学校:ちゅうがっこう 高等学校:こうとうがっこう 高校:こうこう 大学:だいがく 大学前:だいがくまえ 病院:びょういん 公園:こうえん 郵便局:ゆうびんきょく 中央:ちゅうおう 神社:じんじゃ 団地:だんち 営業所:えいぎょうしょ 入口:いりぐち 前:まえ 通り:どおり 市役所:しやくしょ 区役所:くやくしょ 町役場:まちやくば 役場:やくば 支所:ししょ 公民館:こうみんかん 会館:かいかん 図書館:としょかん 体育館:たいいくかん 保育園:ほいくえん 保育所:ほいくしょ 幼稚園:ようちえん 消防署:しょうぼうしょ 警察署:けいさつしょ 交番:こうばん 工業団地:こうぎょうだんち 工場:こうじょう 住宅:じゅうたく 県営住宅:けんえいじゅうたく 市営住宅:しえいじゅうたく 車庫:しゃこ 操車場:そうしゃじょう 東口:ひがしぐち 西口:にしぐち 南口:みなみぐち 北口:きたぐち 第一:だいいち 第二:だいに 第三:だいさん 総合:そうごう 医療センター:いりょうせんたー 市民:しみん 運動公園:うんどうこうえん 総合運動公園:そうごううんどうこうえん 球場:きゅうじょう 競技場:きょうぎじょう 美術館:びじゅつかん 博物館:はくぶつかん 動物園:どうぶつえん 植物園:しょくぶつえん 浄水場:じょうすいじょう 農協:のうきょう 駅:えき 駅前:えきまえ 市民病院:しみんびょういん 総合病院:そうごうびょういん 中央公園:ちゅうおうこうえん 文化会館:ぶんかかいかん 市民会館:しみんかいかん 集会所:しゅうかいしょ 自治会館:じちかいかん 学園:がくえん 女子:じょし 霊園:れいえん 墓地:ぼち 斎場:さいじょう 温泉:おんせん 空港:くうこう 港:こう 市場:いちば 検車場:けんしゃじょう 自動車学校:じどうしゃがっこう 裁判所:さいばんしょ 税務署:ぜいむしょ 保健所:ほけんじょ 県庁:けんちょう 県庁前:けんちょうまえ 地下鉄:ちかてつ 新町:しんまち 本町:ほんまち 栄町:さかえちょう 緑地:りょくち 給食センター:きゅうしょくせんたー 東:ひがし 西:にし 南:みなみ 北:きた 循環:じゅんかん 工業高校:こうぎょうこうこう 商業高校:しょうぎょうこうこう 養護学校:ようごがっこう 支援学校:しえんがっこう 研究所:けんきゅうじょ 変電所:へんでんしょ 配水場:はいすいじょう 児童公園:じどうこうえん 児童館:じどうかん 記念館:きねんかん 資料館:しりょうかん 老人ホーム:ろうじんほーむ 条:じょう 条通:じょうどおり 自治会:じちかい').split())
def reader(prefs, extra=None): # only what is sure: a name made of the prefecture's towns and everyday words, else '' (guessed word by word, one in three came out wrong: 'Heigen' for Hirahara)
    T = {**towns(prefs), **(extra or {})}; top = max(map(len, T)); wide = max(map(len, WORD))
    def kana(s): # -> its reading in kana, the longest pieces first
        best = {len(s): ''}
        for i in range(len(s) - 1, -1, -1):
            if not CJK.match(s[i]) or 'ァ' <= s[i] <= 'ー':
                j = i + 1
                if j in best: best[i] = hira(s[i]) + best[j]; continue
            for n in range(min(max(top, wide), len(s) - i), 0, -1):
                w = s[i:i+n]; r = WORD.get(w) if i or n > 1 else {'東': 'ひがし', '西': 'にし', '南': 'みなみ', '北': 'きた'}.get(w)
                if r is None and n > 1 and (i == 0 or s[i-1] in '東西南北' and i == 1): r = T.get(w)
                if r and i + n in best: best[i] = r + best[i+n]; break
        return best.get(0, '')
    def read(ja):
        s = unicodedata.normalize('NFKC', ja).strip(); s = re.sub(r'\s*[(〔\[].*?[)〕\]]\s*$', '', s); m = re.fullmatch(r'(.*?)([' + DIG + r']|\d{1,2})丁目(.*)', s)
        if m and m[1]: a = read(m[1]); n = DIG.find(m[2]) + 1 or int(m[2]); b = read(m[3]) if m[3] else ''; return f'{a} {n}-chome' + (' ' + b if b else '') if a and (b or not m[3]) else ''
        out = []
        for x in re.split(r'[・\s]+', s):
            if not x: continue
            if CJK.search(x): k = kana(x); x = named(x, k) if k else ''
            if not x: return ''
            out.append(x)
        r = ' '.join(out); return '' if CJK.search(r) or not r else r
    return read
if __name__ == '__main__': # how good it is, on names whose reading is known
    import json; sys.stdout.reconfigure(encoding='utf-8'); P = lambda e: re.sub(r'[^a-z0-9]', '', e.lower().replace('station', 'sta').replace('ekimae', 'sta')).replace('ou', 'o').replace('uu', 'u').replace('mb', 'nb').replace('mp', 'np').replace('mm', 'nm')
    for k, p in (('nagasaki', '長崎県'), ('okayama', '岡山県'), ('okayama-2', '岡山県'), ('takasaki', '群馬県'), ('wakayama', '和歌山県'), ('akita', '秋田県')):
        T = {n: e for n, e in json.load(open(os.path.join(B, 'jpnames', k + '.json'), encoding='utf-8')).items() if '線' not in n and not re.search(r'(?i)school|hosp|univ|center|office|shrine|park|museum|hall|plaza|bldg|college|junior', e)}; R = reader([p]); ok = miss = 0; bad = []
        for n, e in T.items():
            g = R(n)
            if not g: miss += 1
            elif P(g) == P(e): ok += 1
            else: bad.append((n, e, g))
        print(k, len(T), 'read', len(T) - miss, 'right', ok, round(ok/max(1, len(T) - miss), 2), bad[::max(1, len(bad)//14)])
