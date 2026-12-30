#!/usr/bin/env python3
"""Construit site/data/*.json à partir des sources publiques. Bibliothèque standard uniquement.

  python scripts/build.py              télécharge, ajoute un relevé hebdomadaire à history/, écrit site/data
  python scripts/build.py --cache DIR  utilise les fichiers déjà présents dans DIR
"""
import collections, datetime as dt, gzip, json, pathlib, re, statistics as st, sys, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT, HIST = ROOT / 'site' / 'data', ROOT / 'history'
CACHE = pathlib.Path(sys.argv[sys.argv.index('--cache') + 1]) if '--cache' in sys.argv else None
RAW = 'https://raw.githubusercontent.com/'
SRC = {
    'latest.json': RAW + 'ZyzyThePizi/pokemon-price-data/main/prices/latest.json',
    'tcgplayer.json': RAW + 'ZyzyThePizi/pokemon-price-data/main/prices/tcgplayer.json',
    'sealed-prices.json': RAW + 'brentsharon/pokesave-data/main/data/sealed-prices.json',
    'catalog-fr.json': RAW + 'pamatechapps-png/pokepoke-prices/main/catalog-fr.json',
    'catalog-en.json': RAW + 'pamatechapps-png/pokepoke-prices/main/catalog-en.json',
    'card-index.json': RAW + 'pamatechapps-png/pokepoke-prices/main/card-index.json',
}

def download(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'cote-cartes-pokemon'}), timeout=120) as r:
                return r.read()
        except Exception as e:
            if i == 3: raise SystemExit(f'Source indisponible : {url} ({e}). Le site en ligne reste inchangé.')
            time.sleep(5 * (i + 1))

def load(name):
    if CACHE and (CACHE / name).exists(): return json.loads((CACHE / name).read_text(encoding='utf-8'))
    return json.loads(download(SRC[name]))

def usd_rate():
    """Dollars pour 1 euro, taux de référence BCE."""
    try:
        x = urllib.request.urlopen('https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml', timeout=30).read().decode()
        v = float(re.search(r"currency=['\"]USD['\"] rate=['\"]([\d.]+)", x)[1])
        if 0.8 < v < 1.6: return round(v, 4)
    except Exception as e: print('Taux BCE indisponible, taux du 30/12/2026 utilisé :', e)
    return 1.067

p2 = lambda x: None if not x or x <= 0 else round(x, 2) if x < 100 else round(x)
SUB = {'swsh9tg': 'swsh9', 'swsh10tg': 'swsh10', 'swsh11tg': 'swsh11', 'swsh12tg': 'swsh12', 'swsh12.5gg': 'swsh12.5', 'sma': 'sm115', 'swsh4.5sv': 'swsh4.5', 'cel25cc': 'cel25', '30th-c': '30th', 'exu': 'ex10'}
SKIP_SER, SKIP_SET = {'tk', 'tcgp'}, {'sve', 'mee', 'jumbo', 'sp', 'wp', 'rc', 'miscp', 'fut2020'}
PROMO = {'xya', 'ru1', 'bog', 'si1', 'mfb', 'ex5.5', 'xy0', 'np', 'det1'}
ALIAS = {'expedition': 'expeditionbaseset', 'scarletandviolet151': '151', 'xybaseset': 'xy', 'smbaseset': 'sunandmoon', 'scarletandvioletbaseset': 'scarletandviolet', 'swordandshieldbaseset': 'swordandshield'}
BAD = re.compile(r'case|half|set of|art bundle|sleeved|exclusive|pokemon center|code|1st|sam.s|costco|build|bundle|lot|enhanced', re.I)

def norm(x):
    x = re.sub(r'^EX ', '', re.sub(r'^(SV|SWSH|ME|SM|XY)\d*\s*[:-]\s*', '', x))
    x = re.sub(r'[^a-z0-9]', '', x.lower().replace('&', 'and').replace('é', 'e'))
    return ALIAS.get(x, x)

def pick(L, rx, top):
    v = [p['market'] for p in L if re.search(rx, p['name'], re.I) and not BAD.search(p['name']) and p['market'] < top]
    return min(v) if v else None

def write(name, rows):
    (OUT / name).write_text('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in rows) + '\n]', encoding='utf-8')

def main():
    OUT.mkdir(parents=True, exist_ok=True); HIST.mkdir(exist_ok=True)
    cmj, tcg, sealed, fr, en, ix = (load(n) for n in SRC)
    assert len(cmj['rows']) > 20000 and len(tcg['rows']) > 20000 and len(en['cards']) > 20000, 'Source incomplète'
    day = (cmj.get('sourceCreatedAt') or cmj['generatedAt'])[:10]
    cm = {r[0]: r for r in cmj['rows']}; T = collections.defaultdict(dict); pid = {}
    for r in tcg['rows']: T[r[0]][r[1]] = r[2]; pid[r[0]] = r[4]
    sid = lambda c: c['id'][:-(len(c['localId']) + 1)]
    ser = {s['id']: S['id'] for cat in (en, fr) for S in cat['series'] for s in S['sets']}
    frs, frc = {s['id']: s for s in fr['sets']}, {c['id']: c for c in fr['cards']}
    m = collections.defaultdict(collections.Counter)
    for c in en['cards']:
        f = frc.get(c['id'])
        if f and f.get('sourceLanguage') != 'en': m[c['name']][f['name']] += 1
    tr = {k: v.most_common(1)[0][0] for k, v in m.items()}
    rar, art = [], []
    def ident(L, x):
        x = x or ''
        if x not in L: L.append(x)
        return L.index(x)
    cards, cnt, snap = [], collections.Counter(), {}
    for c in en['cards'] + [c for c in fr['cards'] if sid(c) == '2013bw']:
        s = sid(c)
        if ser.get(s) in SKIP_SER or s in SKIP_SET: continue
        k = ix['cards'].get(c['id'], {}); q = k.get('thirdParty', {}).get('cardmarket'); r = cm.get(q) or [0] * 9; t = T.get(c['id'], {})
        std = t.get('n') or t.get('h') or t.get('r'); f = frc.get(c['id'])
        nf = f['name'] if f and f.get('sourceLanguage') != 'en' else tr.get(c['name'], c['name'])
        img = 1 if f and '/fr/' in f.get('image', '') else 2 if 'image' in c else 0
        cat = k.get('category', ''); ty = (k.get('types') or [''])[0][:3] if cat == 'Pokemon' else 'Trn' if cat == 'Trainer' else cat[:3]
        trend = r[2] or r[7]
        cards.append([s, c['localId'], nf, '' if c['name'] == nf else c['name'], ident(rar, k.get('rarity')), ty, ident(art, k.get('illustrator')), img, q or 0, pid.get(c['id'], 0),
                      p2(r[1]), p2(trend), p2(r[4]), p2(r[5] or r[8]), p2(std), p2(t.get('1h') or t.get('1n')), p2(t.get('r')) if t.get('n') or t.get('h') else None, None])
        cnt[s] += 1
        if trend or std: snap[c['id']] = [round((trend or 0) * 100), round((std or 0) * 100)]
    # Historique : un relevé par semaine, conservé dans le dépôt
    files = sorted(HIST.glob('*.json.gz'))
    if not files or (dt.date.fromisoformat(day) - dt.date.fromisoformat(files[-1].name[:10])).days >= 7:
        with open(HIST / f'{day}.json.gz', 'wb') as fh, gzip.GzipFile(fileobj=fh, mode='wb', mtime=0) as g: g.write(json.dumps(snap, separators=(',', ':')).encode())
        print('Relevé hebdomadaire ajouté :', day)
    files = sorted(HIST.glob('*.json.gz'))[-53:]; days = [f.name[:10] for f in files]; H = [json.loads(gzip.decompress(f.read_bytes())) for f in files]
    usd = usd_rate(); hist = [['dates', *days]]
    goal = dt.date.fromisoformat(day) - dt.timedelta(91); base = min(range(len(days)), key=lambda i: abs((dt.date.fromisoformat(days[i]) - goal).days))
    cents = lambda v: 0 if not v else round(v / 100, 2) if v < 10000 else round(v / 100)
    for c in cards:
        k = c[0] + '-' + c[1]; v = [h.get(k, (0, 0)) for h in H]; c[17] = cents(v[base][0]) or None
        a, u = [cents(x[0]) for x in v], [cents(x[1] / usd) for x in v]
        if any(a) or any(u): hist.append([k, a] + ([u] if max(u) >= 1 else []))
    # Scellé et extensions
    G = collections.defaultdict(list)
    for p in sealed['products']:
        if p['market']: G[norm(p['group'])].append(p)
    sets = []
    for s in en['sets'] + [x for x in fr['sets'] if x['id'] == '2013bw']:
        a = s['id']
        if a in SUB or not cnt[a]: continue
        L = G.get(norm(s['name']), [])
        sets.append(dict(id=a, fr=frs.get(a, {}).get('name') or s['name'], en=s['name'], ser=ser[a], date=ix['sets'].get(a, ''), off=s['cardCount']['official'],
                         kind='p' if ser[a] in ('pop', 'mc', 'misc') or 'Promo' in s['name'] or a in PROMO else 'x', sub=[k for k, v in SUB.items() if v == a],
                         bp=pick(L, 'booster pack', 1e4), bb=pick(L, 'booster box|booster display', 5e4), etb=pick(L, 'elite trainer box', 5e4)))
    sets.sort(key=lambda s: s['date'])
    known = json.loads((ROOT / 'scripts' / 'groupes_connus.json').read_text(encoding='utf-8')); have = {norm(s['en']) for s in sets}
    new = sorted({p['group'] for p in sealed['products'] if p['market'] and p['group'] not in known and re.match(r'[A-Z]+\d*:', p['group'])})
    pre = [[g, [[p['name'], p['market']] for p in sealed['products'] if p['group'] == g and p['market']]] for g in new if norm(g) not in have or g.startswith('ME07')]
    names = {'misc': 'Divers', 'ex': 'EX', 'mc': "McDonald's"}
    write('cards.json', cards); write('sets.json', sets); write('history.json', hist)
    (OUT / 'meta.json').write_text(json.dumps(dict(date=day, old=days[base], usd=usd, rar=rar, art=art, path=ser, known=known, pre=pre, series={x['id']: names.get(x['id'], x['name']) for x in fr['series']}), ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'{len(cards)} cartes, {len(sets)} collections, {len(days)} relevés du {days[0]} au {days[-1]}, 1 EUR = {usd} USD')

if __name__ == '__main__': main()
