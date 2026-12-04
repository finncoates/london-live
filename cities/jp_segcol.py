import json
J = json.load(open('jp_corr.json', encoding='utf-8')); sc = {}
for k in list(J['seg']):  # the Marunouchi line's Honancho branch ('Mb') is the M line on the map
    if k.startswith('Mb|'): J['seg']['M|' + k[3:]] = J['seg'][k]
J['cols'].setdefault('M', {})
maj = {c: max(v, key=v.get) if v else '' for c, v in J['cols'].items()}
for k, P in J['seg'].items():
    code = k.split('|')[0]; la, lo = P[0]; col = maj.get(code, '')
    if code == 'G': col = '00a15a' if la < 35.6 else 'ff9500'
    if code == 'OH': col = 'ff4500' if lo < 139.16 else '0483c8'
    if code == 'SR': col = '008459' if lo > 140.3 else '345caa'
    sc[k] = col
J['segcol'] = sc; json.dump(J, open('jp_corr.json', 'w', encoding='utf-8'), ensure_ascii=False)
print(len(sc), 'segments', len(J['stops']), 'stops', len({k.split('|')[0] for k in sc}), 'codes')
