# Names in Arabic script, Armenian or Burmese in the map's own city files (lines, stations, where a bus goes), by OpenStreetMap's English names
# of the same thing, whole or piece by piece ('پایانه آزادگان': Azadegan Terminal); left as they are where a piece isn't known.
#   python -I cities/ar_names.py      -> cities/names-ar.json {name: English}         (after baking such a city again)
import json, re, os, glob, sys, time, collections, urllib.request, urllib.parse; sys.stdout.reconfigure(encoding='utf-8')
H = os.path.dirname(os.path.abspath(__file__)); RAW = re.compile('[԰-֏؀-ۿက-႟]'); want = collections.Counter()
for f in glob.glob(os.path.join(H, '*.json')):
    if os.path.basename(f).startswith(('names', 'fr-index', 'world', 'london', 'feed')): continue
    try: d = json.load(open(f, encoding='utf-8'))
    except Exception: continue
    if isinstance(d, dict):
        for n in [l.get('name') for l in d.get('lines') or [] if isinstance(l, dict)] + [s[1] for s in d.get('stations') or [] if isinstance(s, list) and len(s) > 1] + [x for p in (d.get('sched') or {}).get('patterns') or [] for x in (p.get('line'), p.get('dest'))]:
            if isinstance(n, str) and RAW.search(n): want[n] += 1
DIG = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
norm = lambda s: re.sub(r'\s+', ' ', s.replace('ي', 'ی').replace('ى', 'ی').replace('ك', 'ک').replace('‌', ' ').replace('ـ', '').translate(DIG)).strip()
# the word that says what it is, before the name: (word, English after the name)
KIND = [('پایانه', 'Terminal'), ('ترمینال', 'Terminal'), ('ایستگاه مترو', 'Metro Station'), ('مترو', 'Metro'), ('ایستگاه', 'Station'), ('میدان', 'Square'), ('خیابان', 'Street'), ('بلوار', 'Boulevard'), ('بزرگراه', 'Expressway'), ('دانشگاه', 'University'), ('دانشکده', 'Faculty'), ('بیمارستان', 'Hospital'), ('پل', 'Bridge'), ('دروازه', 'Gate'), ('شهرک', 'Town'), ('پارک', 'Park'), ('بوستان', 'Park'), ('تقاطع', 'Junction'), ('چهارراه', 'Crossroads'), ('سه راه', 'Junction'), ('کوی', 'Quarter'), ('باغ', 'Garden'), ('فلکه', 'Roundabout'),
        ('شارع', 'Street'), ('ساحة', 'Square'), ('ساحه', 'Square'), ('مستشفی', 'Hospital'), ('مشفی', 'Hospital'), ('محطة', 'Station'), ('جامعة', 'University'), ('جسر', 'Bridge'), ('مطار', 'Airport'), ('سوق', 'Market'), ('حی', 'Quarter'), ('دوار', 'Roundabout'), ('حدیقة', 'Park'), ('مجمع', 'Complex')]
W = {'کتابخانه': 'Library', 'دبیرستان': 'High School', 'مدرسه': 'School', 'بیمارستان': 'Hospital', 'پایانه': 'Terminal', 'ترمینال': 'Terminal', 'حافلات': 'Buses', 'الحافلة': 'Bus', 'کیة': 'Minibus', 'کوستر': 'Coaster', 'المحطة': 'Station', 'ایستگاه': 'Station', 'تندرو': 'BRT', 'خط': 'Line', 'الدورة': 'Dora', 'جبیل': 'Jbeil', 'بیروت': 'Beirut', 'صیدا': 'Sidon', 'المطار': 'Airport', 'مطار دمشق الدولی': 'Damascus International Airport', 'البرامکة': 'Al-Baramkeh', 'باب توما': 'Bab Touma', 'مشفی': 'Hospital', 'مطار': 'Airport', 'رأس العین': 'Ras Al-Ain', 'وادی السیر': 'Wadi Al-Seer', 'عبدون': 'Abdoun', 'ساحة الجمهوریة': 'Place de la République', 'تونس البحریة': 'Tunis Marine', 'بن عروس': 'Ben Arous', 'برج البراجنة': 'Bourj el-Barajneh', 'عین المریسة': 'Ain el-Mreisseh', 'معرض بغداد': 'Baghdad Fair', 'عامریة': 'Amiriya'}
def pieces(n): # every string that could be asked for: the whole, its parts, and each without its first word
    n = norm(n); o = {n}
    for p in re.split(r'\s*(?:[-–/،:()]| به | إلی | الی )\s*', n):
        p = p.strip()
        if p: o.add(p); o |= {p[len(k) + 1:].strip() for k, _ in KIND if p.startswith(k + ' ')} | {re.sub(r'\s*\d+$', '', p)}
    return {x for x in o if x and RAW.search(x)}
ASK = sorted({x for n in want for x in pieces(n)} | set(want)); V = collections.defaultdict(collections.Counter)
var = lambda x: {x, x.replace('ی', 'ي').replace('ک', 'ك'), re.sub('ی(?= |$)', 'ى', x), x.replace('ی', 'ي'), x.replace(' ', '‌')}
A = sorted({v for x in ASK for v in var(x)})
for i in range(0, len(A), 400):
    q = 'PREFIX k: <https://www.openstreetmap.org/wiki/Key:>\nSELECT ?n ?e (COUNT(?s) AS ?c) WHERE { VALUES ?n { ' + ' '.join(json.dumps(x, ensure_ascii=False) for x in A[i:i+400]) + ' } ?s k:name ?n . { ?s k:name:en ?e } UNION { ?s k:int_name ?e } UNION { ?s k:name:fr ?e } } GROUP BY ?n ?e'
    for t in range(5):
        try: r = urllib.request.urlopen(urllib.request.Request('https://qlever.dev/api/osm-planet', urllib.parse.urlencode({'query': q}).encode(), {'User-Agent': 'london-live-map/1.0', 'Accept': 'text/tab-separated-values'}), timeout=200).read().decode('utf-8'); break
        except Exception as e: print('  again', str(e)[:80]); time.sleep(30*(t + 1)); r = ''
    for l in r.split('\n')[1:]:
        c = [re.sub(r'^"(.*)"(@\w+)?(\^\^.*)?$', r'\1', x) for x in l.split('\t')]
        if len(c) > 2 and not RAW.search(c[1]) and re.search('[A-Za-z]', c[1]) and len(c[1]) < 45: V[norm(c[0])][re.sub(r'\s+', ' ', c[1]).strip()] += int(re.sub(r'\D', '', c[2]) or 1)
    time.sleep(2)
best = {n: min(c.items(), key=lambda t: (-t[1], len(t[0])))[0] for n, c in V.items()}
KW = {e.split()[-1].lower() for _, e in KIND} | {'st', 'st.', 'ave', 'blvd'}
for n in list(best): # ('میدان پردیس' called 'Niru Street' by somebody: not what its first word says)
    k = next((e for k, e in KIND if n.startswith(k + ' ')), None); w = set(re.findall(r'[a-z.]+', best[n].lower())) & KW
    if k and w and k.split()[-1].lower() not in w: del best[n]
    elif re.fullmatch(r'[\d\s-]+', n): del best[n]
def one(p):
    p = p.strip()
    if not RAW.search(p): return p
    if p in W: return W[p]
    if p in best: return best[p]
    m = re.match(r'^(.*?)\s*(\d+)$', p)
    if m and m[1]: a = one(m[1]); return a and f'{a} {m[2]}'
    for k, e in KIND:
        if p.startswith(k + ' '):
            a = one(p[len(k) + 1:])
            if a: return a if re.search(r'\b' + e.split()[-1] + r'\b', a, re.I) else f'{a} {e}'
    return None
def name(n):
    n = norm(n)
    if not RAW.search(n): return n
    if n in W or n in best: return W.get(n) or best[n]
    P = re.split(r'(\s*(?:[-–/،:()]| به | إلی | الی )\s*)', n); o = []
    for i, p in enumerate(P):
        if i % 2: o.append({'به': ' - ', 'إلی': ' - ', 'الی': ' - ', '،': ', ', '(': ' (', ')': ')'}.get(p.strip(), p))
        elif p.strip():
            a = one(p)
            if not a: return None
            o.append(a)
    return re.sub(r'\s+', ' ', ''.join(o)).strip()
out = {}; no = []
for n in want:
    e = name(n)
    if e: out[n] = e
    else: no.append(n)
json.dump(out, open(os.path.join(H, 'names-ar.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(len(want), 'names,', len(out), 'found,', len(no), 'not;', os.path.getsize(os.path.join(H, 'names-ar.json'))//1024, 'KB'); print(list(out.items())[::max(1, len(out)//40)]); print(no[::max(1, len(no)//60)])
