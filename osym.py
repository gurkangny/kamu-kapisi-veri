"""ÖSYM tercih kılavuzunu (KPSS-YYYY/N) kendiliğinden bulur, tablolarını okur ve osym.json yazar.
Kişi toplamı veya nitelik kodları tutmazsa hiçbir şey yazmaz: yarım okunan kılavuz yayımlanmaz."""
import datetime, hashlib, html, http.cookiejar, json, os, re, sys, tempfile, time, urllib.request
from multiprocessing import Pool
from sart import nor

SURUM = 2   # okuma kurallari degisince artirilir
KOK = 'https://www.osym.gov.tr'
UA = {'User-Agent': 'KamuKapisi/1.0 (+https://github.com/gurkangny/kamu-kapisi-veri)', 'Accept-Language': 'tr'}
_ac = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
BUGUN = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)).date()
AYLAR = ['ocak', 'subat', 'mart', 'nisan', 'mayis', 'haziran', 'temmuz', 'agustos', 'eylul', 'ekim', 'kasim', 'aralik']
KUCUK = {'ve', 'veya', 'ile', 'için'}

def al(u):
    son = None
    for d in range(3):
        try:
            r = _ac.open(urllib.request.Request(u, headers=UA), timeout=90)
            v = r.read(); print('ok', len(v), r.geturl(), flush=True); time.sleep(1); return v, r.geturl()
        except Exception as e:
            son = e; print('hata', u, str(e)[:90], flush=True); time.sleep(6)
    raise son

def baglar(s, kok):
    for m in re.finditer(r'(?is)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', s):
        u = html.unescape(m[1]); u = kok + u if u.startswith('/') else u
        yield u, ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', m[2])).split())

def bul():
    """Açık tercih döneminin kılavuz sayfasındaki belgeler: (ad, {tur: url}, sayfa)"""
    s = al(KOK + '/SinavGrubu/Menu/335')[0].decode('utf8', 'replace')
    ad = {}
    for u, t in baglar(s, KOK):
        m = re.search(r'KPSS-(\d{4}/\d+)\s*:', t)
        if m and re.search(r'tercih al', nor(t)): ad.setdefault(m[1], []).append((u, re.sub(r'^\d+ \S+ \d{4} ', '', t)))
    for no in sorted(ad, key=lambda x: tuple(map(int, x.split('/'))), reverse=True)[:2]:
        for u, t in ad[no]:
            for sayfa in (u, u.replace('www.', '')):
                s, son = al(sayfa)
                if '/Home/' not in son: break
            aday = [u2 for u2, t2 in baglar(s.decode('utf8', 'replace'), KOK) if no in t2 and 'kilavuz' in nor(t2)] + [sayfa]
            for k in aday:
                s2 = al(k)[0].decode('utf8', 'replace') if k != sayfa else s.decode('utf8', 'replace')
                B = {}
                for p, t3 in baglar(s2, KOK):
                    if not re.search(r'dokuman\.osym\.gov\.tr.*\.pdf', p): continue
                    n = nor(t3); q = re.search(r'tablo\s*-?\s*([123])', n)
                    if q and 'nitelik' not in n: B['t' + q[1]] = p
                    elif 'genel bilgi' in n: B['gb'] = p
                    elif 'nitelik' in n or 'ozel kosul' in n: B.setdefault('nit', []).append(p)
                if 'gb' in B and 'nit' in B and any(x in B for x in ('t1', 't2', 't3')): return no, t, B, k
    return None

def _oku(a):
    import pdfplumber
    d, n = a; R = []
    with pdfplumber.open(d, pages=n) as p:
        for pg in p.pages:
            for tb in pg.extract_tables({'text_x_tolerance': 1.2}):
                for r in tb: R.append([pg.page_number] + [' '.join((c or '').split()) for c in r])
            pg.close()
    return R

def tablolar(d):
    import pdfplumber
    with pdfplumber.open(d) as p: n = len(p.pages)
    with Pool(2) as P: return sum(P.map(_oku, [(d, list(range(i, min(n + 1, i + 12)))) for i in range(1, n + 1, 12)]), [])

def metin(d):
    import subprocess
    return subprocess.run(['pdftotext', '-layout', d, '-'], capture_output=True, text=True).stdout

def tl(s): return s.replace('I', 'ı').replace('İ', 'i').lower()
def tb(s):
    def w(m):
        x = m.group(0)
        if x in ('A.Ş', 'T.C'): return x
        l = tl(x); return l if l in KUCUK else ({'i': 'İ', 'ı': 'I'}.get(l[0], l[0].upper()) + l[1:])
    s = re.sub(r"[^\W\d_][^\W\d_']*", w, re.sub(r'\s+', ' ', s.strip()))
    return s.replace('T.c.', 'T.C.').replace('A.ş.', 'A.Ş.').replace('(Teiaş)', '(TEİAŞ)')

def parcala(m):
    m = re.sub(r'(\w)- (\w)', r'\1-\2', m)
    m = re.sub(r'\s*((ön ?lisans|lisans) )?program(ından|larının birinden|larından birinden).*$', '', m)
    m = re.sub(r' veya Adalet Meslek Yüksekokulundan mezun olmak\.', '', m)
    out, d, b = [], 0, ''
    for t in re.split(r'(\(|\)|, ?| veya )', m):
        if t == '(': d += 1
        if t == ')': d -= 1
        if t.strip() in (',', 'veya') and d == 0: out.append(b.strip()); b = ''
        else: b += t
    return [x for x in out + [b.strip()] if x]

def orta(m):
    m = re.sub(r'(\w)- (\w)', r'\1-\2', m); m = re.sub(r'^Ortaöğretim Kurumlarının ', '', m); m = re.sub(r'\s*\(Anadolu İmam.*$', '', m)
    m = re.sub(r'\s*(birinden )?mezun olmak.*$', '', m)
    kes = lambda x: re.sub(r' ([Dd]al\w*|Alanından)( Mezun Olmak\.)?$', '', x)
    return [kes(x) for x in [re.sub(r' Alanı(?: ve)? ([Dd]allar\w*|[Dd]al\w*)$', '', re.sub(r' Alanı(?=\s*-)', '', x)).strip() for x in re.split(r', | veya ', m)]]

BELGE = {'6225': ['bilgisayar', 'bilgisayar_dersi'], '6205': ['ascilik'], '6251': ['dogalgaz_kalorifer'], '6297': ['kalorifer'], '7229': ['ekat'], '7163': ['isg_c', 'isg_b', 'isg_a'], '7165': ['isg_b', 'isg_a'], '7167': ['isg_a'], '7205': ['avukatlik'], '7202': ['pedagojik'], '7292': ['ccnp'], '7294': ['mcsa'], '7233': ['hafizlik'], '7239': ['kuran_kursu'], '7241': ['imam'], '7243': ['muezzin'], '7187': ['usta_gemici'], '7183': ['stcw'], '7181': ['kaptan'], '7182': ['zabit'], '7184': ['telsiz'], '7180': ['kurbaga']}
EHL = {'6506': ['B', 'BE', 'C1', 'C1E', 'C', 'CE', 'D1', 'D1E', 'D', 'DE'], '6510': ['C', 'CE'], '6514': ['D', 'DE'], '6516': ['G']}
SUT = [('kod', r'^osym kodu'), ('kurum', r'^kurum ad'), ('ist', r'^istihdam'), ('unvan', r'unvan'), ('il', r'^il( adi)?$'), ('ilce', r'^ilce'), ('tes', r'^teskilat'), ('adet', r'sayisi|^adet|kontenjan'), ('acik', r'aciklama')]

def kilavuz(no, baslik, D, U):
    """D: yerel dosyalar, U: aynı belgelerin adresleri"""
    LP = {}
    for l in open('lisans_programlari.txt', encoding='utf8'):
        m = re.match(r'\s*(\d{4})\s+(\S.*)$', l)
        if m: LP[m[1]] = [tb(x) for x in m[2].split(' / ')]
    KOD = {}
    for d, u in zip(D['nit'], U['nit']):
        for r in tablolar(d):
            if re.fullmatch(r'\d{4}', r[1]):
                a = [x for x in r[3:] if re.fullmatch(r'\d{4}', x)]
                if r[1] in KOD: KOD[r[1]]['alan'] += a
                else: KOD[r[1]] = {'metin': r[2], 'sayfa': r[0], 'alan': a, 'url': u}
    G = metin(D['gb']); g1 = ' '.join(nor(G).split())
    yil = no.split('/')[0]
    m = re.search(r'(\d{1,2}) (' + '|'.join(AYLAR) + r')(?: (\d{4}))? ?- ?(\d{1,2}) (' + '|'.join(AYLAR) + r') (\d{4}) tarihleri arasinda', g1) or re.search(r'(\d{1,2})()() ?- ?(\d{1,2}) (' + '|'.join(AYLAR) + r') (\d{4}) tarihleri arasinda', g1)
    if not m: raise ValueError('tercih tarihi okunamadı')
    ay = lambda x: AYLAR.index(x) + 1
    bas = datetime.date(int(m[3] or m[6]), ay(m[2] or m[5]), int(m[1])); bit = datetime.date(int(m[6]), ay(m[5]), int(m[4]))
    C = lambda tip, deger, madde, alinti, sayfa, url: {'tip': tip, 'deger': deger, 'kanit': {'madde': madde, 'alinti': alinti, 'sayfa': sayfa, 'baglanti': url, 'dogrulandi': True, 'yontem': 'pdf_tablosundan_otomatik'}}
    g = lambda tip, deger, madde, q, s: C(tip, deger, madde, q, s, U['gb'])
    kos, idx = [], {}
    def ref(c):
        k = json.dumps(c, sort_keys=True, ensure_ascii=False)
        if k not in idx: idx[k] = len(kos); kos.append(c)
        return idx[k]
    def adlar(c):
        k = KOD[c]
        if c[0] == '4':
            a = [y for x in k['alan'] for y in LP.get(x, [])]
            return a + [x for x in parcala(k['metin']) if nor(x) not in set(map(nor, a))]
        return parcala(k['metin']) if c[0] == '3' else orta(k['metin'])
    def kosullar(t, sozlesmeli, nit, acik):
        d = {1: 'ortaogretim', 2: 'onlisans', 3: 'lisans'}[t]; tur = {1: 'P94', 2: 'P93', 3: 'P3'}[t]
        r = [g('ogrenim', [d], 'Tablo-%d' % t, 'Tablo-%d' % t, 1), g('kpss', {'turler': [tur], 'min': None, 'yil': [int(yil)]}, 'Puan türü', 'KPSS' + tur, 1)]
        if t < 3: r.append(g('osym_duzey', d, 'Kılavuz DİKKAT', 'mezuniyetini bildirmeyen adayların', 4))
        ks = lambda c, tip, v: C(tip, v, 'Nitelik kodu ' + c, KOD[c]['metin'][:170], KOD[c]['sayfa'], KOD[c]['url'])
        ed = [c for c in nit if c[0] in '234']; oz = [c for c in nit if c[0] in '1567']
        yl = [c for c in oz if re.search(r'yuksek lisans', nor(KOD[c]['metin']))]
        ser = [c for c in ed if c in ('2001', '3001', '4001')]
        if ser: r.append(ks(ser[0], 'alan_serbest', True))
        elif ed:
            a = []; [a.append(x) for c in ed for x in adlar(c) if x not in a]
            v = {'duzey': d, 'adlar': a, 'metin': ' | '.join(KOD[c]['metin'] for c in ed)}
            if yl: v['yl'] = True
            r.append(C('program', v, 'Nitelik kodu ' + ', '.join(ed), KOD[ed[0]]['metin'][:170], KOD[ed[0]]['sayfa'], KOD[ed[0]]['url']))
        elif yl: r += [ks(yl[0], 'ogrenim', ['yukseklisans']), ks(yl[0], 'manuel', KOD[yl[0]]['metin'])]
        for c in oz:
            if c in yl:
                if ed: r.append(ks(c, 'bilgi', 'İlgili alanda yüksek lisans veya doktora da kabul edilir'))
            elif c == '1101': r.append(ks(c, 'cinsiyet', 'erkek'))
            elif c == '1103': r.append(ks(c, 'cinsiyet', 'kadin'))
            elif c in BELGE: r.append(ks(c, 'belge', dict(kabul=BELGE[c], **({'ogrenim_yerine': True} if c in ('6205', '6251', '6297') and not ser else {}))))
            elif c in EHL: r.append(ks(c, 'ehliyet', EHL[c]))
            elif c == '6551': r.append(ks(c, 'sertifika', 'ogg'))
            elif c in ('7107', '7113', '7115'): r.append(ks(c, 'yds', {'min': {'7107': 90, '7113': 60, '7115': 50}[c]}))
            else: r.append(ks(c, 'manuel', KOD[c]['metin']))
        if acik: r.append(C('bilgi', acik, 'Açıklamalar', acik[:170], 1, U['t%d' % t]))
        if sozlesmeli: r += [g('beyan', '4b_engeli_yok', 'Açıklamalar', 'bir yıl geçmedikçe', 5), g('beyan', '4b_calismiyor', 'Açıklamalar', 'sözleşmeli personel olarak çalıştığı tespit edilenlerin', 6)]
        return r
    kur, unv, sat, kisi, eksik = [], [], [], 0, set()
    def ix(l, x):
        if x not in l: l.append(x)
        return l.index(x)
    hepsi_soz = 'sozlesmeli personel pozisyonlari, bunlar icin aranan nitelikler' in g1 or 'sozlesmeli' in nor(baslik)
    for t in (1, 2, 3):
        if 't%d' % t not in D: continue
        S = {}
        for r in tablolar(D['t%d' % t]):
            h = [nor(x) for x in r[1:]]
            if any(re.match('osym kodu', x) for x in h):
                S = {}
                for ad, rx in SUT:
                    q = [i + 1 for i, x in enumerate(h) if re.search(rx, x) and i + 1 not in S.values()]
                    if q: S[ad] = q[0]
                continue
            if not S or not re.fullmatch(r'\d{9}', r[S['kod']]): continue
            z = lambda a: r[S[a]] if a in S else ''
            nit = [x for i, x in enumerate(r) if i > S['adet'] and re.fullmatch(r'\d{4}', x)]
            eksik |= {c for c in nit if c not in KOD}
            if not z('adet').isdigit() or not nit: raise ValueError('satır okunamadı: %s' % r)
            if eksik: continue
            ist = z('ist'); ii = '' if z('ilce') in ('', '-', 'TÜM İLÇELER') else tb(z('ilce'))
            i3 = 2 if ist.startswith('KİT') else 1 if 'SÖZLEŞMELİ' in ist or not ist and hepsi_soz else 0
            sat.append([z('kod'), ix(kur, tb(z('kurum'))), ix(unv, tb(z('unvan'))), tb(z('il')), ii, i3, tb(z('tes')), int(z('adet')), t, r[0], [ref(c) for c in kosullar(t, i3 == 1, nit, z('acik'))]])
            kisi += int(z('adet'))
    if eksik: raise ValueError('tanımsız nitelik kodu: %s' % sorted(eksik))
    if len(sat) < 20 or len({s[0] for s in sat}) != len(sat): raise ValueError('tablo eksik ya da mükerrer: %d' % len(sat))
    genel = [g('yas_en_az', 18, 'genel şart', '18 yaşını tamamlamış olmak', 1), g('beyan', 'tc_vatandasi', 'genel şart', 'Türk vatandaşı olmak', 1), g('askerlik', ['yapildi', 'muaf', 'ertelendi', 'cagda_degil'], 'genel şart', '657 sayılı Kanunun 48 inci maddesi', 1), g('beyan', 'kanuni_engel_yok', 'genel şart', '657 sayılı Kanunun 48 inci maddesi', 1)]
    if '65 yasini doldurmus' in g1: genel.append(g('yas_doldurmamis', 65, 'Kılavuz 4.6', '65 yaşını doldurmuş olanlar', 4))
    cok = re.search(r"(\d{2})['’]?(?:u|ü|i|ı|yi|yı|a|e)? gecmemek", g1)
    return {'id': 'OSYM-' + no.replace('/', '-'), 'kaynak': 'ÖSYM', 'kurum': 'ÖSYM (merkezi yerleştirme)', 'baslik': 'KPSS-%s merkezi yerleştirme' % no, 'konu': baslik, 'kisi': kisi,
            'belge_baglantisi': U['gb'], 'basvuru_baglantisi': 'https://ais.osym.gov.tr', 'basvuru_baslangic': bas.isoformat() + 'T00:00', 'basvuru_bitis': bit.isoformat() + 'T23:59', 'belge_durumu': 'tam',
            'genel_sartlar': genel, 'kadrolar': [], 'notlar': 'Taban puan şartı yok; yerleştirme puan ve tercih sırasına göre yapılır.' + (' En çok %s tercih yapılabilir.' % cok[1] if cok else ''),
            'osym': {'kurum': kur, 'unvan': unv, 'kosul': kos, 'satir': sat, 'tablo': {str(t): U['t%d' % t] for t in (1, 2, 3) if 't%d' % t in U}}}

def ozet():
    """duyurular.json icine yazilan kisa bilgi: uygulama osym.json'u yalnizca degisince indirir."""
    if not os.path.exists('osym.json'): return None
    o = json.load(open('osym.json', encoding='utf8')); i = o['ilan']
    return {'v': o.get('v', ''), 'id': i['id'], 'bas': i['basvuru_baslangic'][:10], 'bit': i['basvuru_bitis'][:10], 'kisi': i['kisi']}

def main():
    eski = json.load(open('osym.json', encoding='utf8')) if os.path.exists('osym.json') else {}
    b = bul()
    if not b: print('kılavuz bulunamadı'); return
    no, baslik, B, sayfa = b
    imza = json.dumps(B, sort_keys=True)
    if eski.get('imza') == imza and eski.get('surum') == SURUM: print('değişiklik yok', no); return
    with tempfile.TemporaryDirectory() as T:
        D = {}
        for k, u in B.items():
            L = u if isinstance(u, list) else [u]; F = []
            for i, x in enumerate(L):
                f = '%s/%s%d.pdf' % (T, k, i); open(f, 'wb').write(al(x)[0]); F.append(f)
            D[k] = F if isinstance(u, list) else F[0]
        il = kilavuz(no, baslik, D, B)
    for d in json.load(open('duyurular.json', encoding='utf8'))['duyurular'] if os.path.exists('duyurular.json') else []:
        m = re.match(r'(\d+) ', d.get('baslik', ''))
        if (d.get('sart') or {}).get('m') == 2 and m and d.get('bit') == il['basvuru_bitis'][:10] and int(m[1]) != il['kisi']: raise ValueError('kişi sayısı tutmuyor: %s / %d' % (m[1], il['kisi']))
    json.dump({'v': hashlib.sha1((imza + str(SURUM)).encode()).hexdigest()[:10], 'surum': SURUM, 'imza': imza, 'ilan': il}, open('osym.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    print(no, len(il['osym']['satir']), 'satır', il['kisi'], 'kişi', il['basvuru_baslangic'], il['basvuru_bitis'])

if __name__ == '__main__':
    main()
    d = json.load(open('duyurular.json', encoding='utf8'))
    if d.get('osym') != ozet():
        d['osym'] = ozet(); json.dump(d, open('duyurular.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
