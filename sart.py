"""İlan metninden şartları kurala göre çıkarır (yapay zekâ kullanmaz). Emin olmadığını boş bırakır;
uygulama boş bırakılanı uygun saymaz. Çıktı alanları:
 b: ilanda aranan bölümler {ad: alıntı}   g: 'herhangi bir ... mezunu' kabul eden düzeyler {düzey: alıntı}
 f: İİBF/siyasal fakülte alıntısı          bk: bölüm mü belli olmayan genel sözcükler
 ek: o bölümün satırında geçen özel şartlar ('zi': yalnızca zabıta/itfaiye)   m: ÖSYM yerleştirmesi   dis: şart metinde yok
 l: bölüm yazmadan 'lise/lisans mezunu' geçiyor (belirsiz)
 k: KPSS {tür: [en düşük, en yüksek taban]}                      o: ilanda geçen özel şartlar   e: ehliyet sınıfları   c: yalnızca bu cinsiyet   dg: doğum tarihi aralığı
 y: [yaş, 'doldurmamis'|'gun', herkes_için_mi]"""
import datetime, json, os, re
SURUM = 37
AY = 'ocak subat mart nisan mayis haziran temmuz agustos eylul ekim kasim aralik'.split()
_CEV = str.maketrans('çğışöüâîû', 'cgisouaiu')
def nor(s): return s.replace('İ', 'i').replace('I', 'ı').lower().translate(_CEV)
def _kat():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bolumler.json')
    d = {}
    for a in json.load(open(p, encoding='utf8')): d.setdefault(' '.join(re.sub(r'[^a-z0-9 ]', ' ', nor(a)).split()), a)
    return dict(sorted(d.items(), key=lambda x: -len(x[0])))
KAT = _kat()
_RE = re.compile(r'\b(' + '|'.join(re.escape(k).replace(r'\ ', r'(?:\s*-\s*|\s+)') for k in KAT) + r')(?=\b|l[ie]g|y[ei]|n[ie])')
GENIS = {'Diğer', 'Personel', 'Eğitim', 'Tarih', 'Dil Bilgisi', 'Sosyal Güvenlik', 'İletişim', 'Güvenlik', 'Motor', 'Fotoğraf', 'Edebiyat', 'Çevre', 'Endüstri', 'Makine', 'Haberleşme', 'Bilgisayar', 'Yönetim', 'Sağlık', 'Elektronik', 'Enerji', 'Finans', 'Muhasebe', 'Sanat', 'Sosyal', 'Toprak', 'Tarım', 'Medya ve İletişim', 'Sosyal Politika', 'Çevre Koruma', 'İnsan Kaynakları', 'Yabancı Dil', 'İngilizce', 'Türkçe', 'Bankacılık', 'Kargo', 'Malzeme', 'Kompozisyon', 'Dokuma', 'Rehberlik', 'Ulaştırma', 'İkmal', 'İstihkam', 'Hava Savunma', 'Veteriner', 'Yunanca', 'Turizm', 'Maden', 'İdari Bilimler', 'Yönetim Bilimleri', 'Matematik'}  # metinde bölüm dışında da geçen sözcükler: tek başına karar verdirmez
SAY = r'(?<![p\d])\(?(\d{2})(?:[.,]\d+)?\)?\s*(?:\([^)]{0,20}\)\s*)?'

OZEL = {   # ilanın bir yerinde istenen özel şartlar
 'guvenlik': r'guvenlik (?:gorevlisi )?(?:kimlik|sertifika)|5188 sayili',
 'ehliyet': r'surucu (?:belge|sertifika)\S*(?: \S+){0,4} (?:sahip|olmak)',
 'sertifika': r'sertifika(?:si|sina|larina|ya)?(?: \S+){0,3} sahip|ustalik belge|mesleki yeterlilik belge|bilgisayar isletmenligi',
 'deneyim': r'(?:en az|asgari) (?:\S+ ){1,4}yil(?:lik)? (?:\S+ ){0,6}?(?:deneyim|tecrube|calismis)|(?:deneyim|tecrube)(?:li|ye|ye| sahibi| sahip)[^.]{0,30}ol(?:mak|masi)|calistigini (?:\S+ )?belge|\b(?:gun|yil|ay)\)?(?:lik)? (?:deneyim|tecrube) sahibi|\byil(?: \S+){0,4} calis(?:mis ol|tigini)',
 'dil': r'\b(?:yds|yokdil|e ?yds)(?! bilgi)',
 'ruhsat': r'ruhsat\w* sahip',
 'boy': r'(?:boy uzunlugu|\d{3} ?cm|1[.,]\d\d ?m)',
}
def ad_model(ad, n, i): return nor(ad).strip() == 'model' and 'canli model' in n

def cikar(ham, baslik='', parca=False):
    t = ' '.join(ham.split())
    n = nor(t)
    if len(n) != len(t): t = n
    if not parca and len(re.findall(r'[a-z]{3,}', n)) < 80: return {'v': SURUM, 'bos': 1}
    al = lambda a, b, p=60, q=60: t[max(0, a - p):b + q].strip()
    s = {'v': SURUM, 'b': {}, 'g': {}, 'k': {}}
    YER = []
    HEP = list(_RE.finditer(n))
    for i, m in enumerate(HEP):
        sonra = n[m.end():m.end() + 420]
        # yan yana sayilan bolum adlari (tablo) ya da ardindan 'mezun/bolum/program' gecen adlar
        liste = sum(1 for q in HEP[max(0, i - 3):i + 4] if q is not m and abs(q.start() - m.start()) < 130) >= 2
        if not liste and not re.search(r'mezun|bolum|program|lisans|dalin', sonra): continue
        if re.match(r'\S*\s+(?:kural|mevzuat|kanun|tedbir|onlem|egitim|belge|uzman|hizmet|konu|yonetmelik|sertifika)', sonra): continue
        if not liste and len(m[0].split()) == 1 and not re.search(r'bolum|program|mezun|fakulte|lisans', n[max(0, m.start() - 160):m.start()] + sonra[:160]): continue
        if ad_model(m[0], n, m.start()): continue
        if re.match(r'\s*(fakulte|bakan|mudurlu|baskanl|daire|kurul)', sonra): continue
        k = ' '.join(re.sub(r'[^a-z0-9 ]', ' ', m[1]).split())
        ad = KAT.get(k) or next((v for q, v in KAT.items() if q.replace(' ', '') == k.replace(' ', '')), None)
        if ad == 'Kamu Yönetimi' and re.search(r'siyaset (?:\S+ ){0,2}bilimi ve $', n[max(0, m.start() - 40):m.start()]): ad = 'Siyaset Bilimi ve Kamu Yönetimi'
        if ad in GENIS:
            # yalnizca kadro satirinda ve hemen ardindan 'bolumu/programi ... mezun' geliyorsa gercek bolumdur
            if ad not in ('Diğer', 'Genel Kültür', 'Eğitim', 'Endüstri', 'Personel', 'Güvenlik') and (parca or liste) and re.match(r'\S*(?:[^.;:]{0,200}?)(?:bolum|program|lisans)\S*[^.;:]{0,60}mezun', sonra) and not re.match(r'\S*\s+(?:genel|daire|birim|baskan|mudur)', sonra): s['b'].setdefault(ad, al(m.start(), m.end(), 40, 50))
            elif ad != 'Diğer' and ad not in s.setdefault('bk', []): s['bk'].append(ad)
        elif ad:
            if ad not in s['b'] and len(s['b']) < 120: s['b'][ad] = al(m.start(), m.end(), 40, 50)
            if ad in s['b']: YER.append(('b', ad, m.start(), m.end()))
    DZ = {'onlisans': r'on ?lisans', 'lisans': r'(?<!on )(?<!yuksek )\blisans', 'ortaogretim': r'(?:lise|ortaogretim|meslek lise)'}
    for d, r in DZ.items():
        m = re.search(r'herhangi bir\s+(?:\S+\s+){0,3}?' + r + r'\S*(?:\s+\S+){0,5}?\s+mezun(?!iyet)', n) or (
            re.search(r'(?:on ?lisans)\S* (?:duzeyinde egitim veren \S+ )?herhangi bir (?:bolum|program)\S*', n) if d == 'onlisans' else
            re.search(r'(?<!on )(?<!yuksek )\blisans (?:duzeyinde egitim veren \S+ )?(?:programlarinin )?herhangi bir (?:bolum|program)\S*', n) if d == 'lisans' else
            re.search(r'(?:lise|ortaogretim)\S*[^.]{0,60}herhangi bir (?:alan|bolum)\S*', n))
        if not m and d == 'onlisans': m = re.search(r'herhangi bir on ?lisans (?:program|bolum)\S*', n)
        if not m and d == 'onlisans': m = re.search(r'on ?lisans duzeyinde egitim veren bolumleri ile', n)
        if not m and d == 'ortaogretim': m = re.search(r'ortaogretim (?:kurumlarindan )?\(lise ve dengi\) (?:kurumlarindan )?mezun\S*|lise ve dengi okul\S* mezunu? olmak', n)
        if not m and d == 'lisans': m = re.search(r'(?<!on )lisans duzeyinde egitim veren bolumlerinden mezun', n)
        if m and re.search(r'kayitli|ogrenci|mezunu? olmamak', m[0] + n[m.end():m.end() + 9]): m = None   # 'lisans programlarinda kayitli ogrenci ve mezun olmamak' aranan ogrenim degildir
        if m: s['g'][d] = al(m.start(), m.end(), 20, 60); YER.append(('g', d, m.start(), m.end()))
    if parca or not s['b']:
        m = re.search(r'\bhukuk fakulte(?:lerinden|sinden|si mezunu)', n)
        if m: s['b'].setdefault('Hukuk', al(m.start(), m.end(), 60, 60))
    m = re.search(r'(?:iktisadi ve idari bilimler|siyasal bilgiler)[^.;]{0,160}?fakulte', n)
    if m: s['f'] = al(m.start(), m.end(), 60, 80); YER.append(('f', '', m.start(), m.end()))
    m = re.search(r'\b(?:lise|ortaogretim|ilkokul|ilkogretim|lisans)(?: veya dengi okul\S*)? mezunu|okuryazar', n)
    if m: s['l'] = al(m.start(), m.end())
    GN = sorted({int(m[1]) for m in re.finditer(r'(?:en az|asgari)\s*' + SAY + r'(?:ve \S+ )?(?:puan|kpss)', n) if 40 <= int(m[1]) <= 95 and re.search(r'kpss|puan tur|kamu personel', n[max(0, m.start() - 320):m.start()]) and not re.search(r'yds|yabanci dil|yazili|sozlu|basarili', n[max(0, m.start() - 110):m.start()])}
        | {int(m[1]) for m in re.finditer(r'(?<!\d)(\d{2}) puandan (?:az|asagi)', n) if 40 <= int(m[1]) <= 95}
        | {int(m[1]) for m in re.finditer(r'puan tur\S* (?:icin|bazinda|itibariyla) (?:en az )?(\d{2}) (?:\([^)]{0,16}\) )?ve (?:uzeri|uzerinde)', n) if 40 <= int(m[1]) <= 95})
    for m in re.finditer(r'(?:kpss|\b)[\s/(\-]*p\s?-?\(?(\d{1,3})\b', n):
        p = int(m[1])
        if not 1 <= p <= 120: continue
        x = n[m.end():m.end() + 190]
        x2 = re.sub(r'^(?:[\s,;/]*(?:ve |veya )?(?:kpss)?[\s-]?p ?\d{1,3}\b)+', '', x)   # 'P1, P2, P3 ... 70': puan listenin sonunda
        q = re.match(r'\s*\)?\s*(\d{2})\b(?!\s*[./])', x2) or min((z for z in (re.search(r'(?:en az|asgari)\s*' + SAY + r'(?!\s*cm)', x), re.search(SAY + r'(?:ve (?:uzeri|daha)|puan(?! tur))', x)) if z), key=lambda z: z.start(1), default=None)
        v = int(q[1]) if q else 0
        if not 40 <= v <= 95: v = 0
        if not v and GN:   # kendi yaninda yazmiyorsa ilandaki butun KPSS tabanlarinin araligi
            e = s['k'].get('P%d' % p); r0 = [GN[0], GN[-1]]
            s['k']['P%d' % p] = r0 if not e or not e[0] else [min(e[0], r0[0]), max(e[1], r0[1])]
            continue
        e = s['k'].get('P%d' % p)   # [en düşük, en yüksek] taban: kadrolar arasında değişebilir
        s['k']['P%d' % p] = [v, v] if not e or not e[0] else [min(e[0], v), max(e[1], v)] if v else e
    if re.search(r'kpss puani aranmaksizin|kpss sar[tl][il] aranmamaktadir', n): s['ks'] = 1
    if re.search(r'en az lise mezunu olmak', n) and not re.search(r'mezunu olmamak', n):   # lise ve uzeri herkes
        for d in DZ: s['g'].setdefault(d, 'En az lise mezunu olmak')
    ny = n
    for a, b in (('yirmi yedi', '27'), ('yirmi sekiz', '28'), ('otuz bes', '35'), ('otuz alti', '36'), ('otuz', '30'), ('kirk bes', '45'), ('kirk', '40')): ny = re.sub(r'\b%s\b(?= (?:\(\d\d\) )?yas)' % a, b, ny)
    ys = [(int(m[1]), 'gun' if 'gun' in m[0] else 'doldurmamis', m.start()) for m in re.finditer(r'(\d{2})\s*(?:\([^)]{0,20}\)\s*)?yasin\w*\s+(?:gun almamis|doldurmamis|doldurmus olmamak|bitirmemis)', ny)]
    if ys:
        ust = max(ys)
        kad = re.search(r'zabita|itfaiye|mufettis|uzman yardimci|uzmani yardimci|kontrolor|denetmen|denetci|komiser|uzman erbas|sozlesmeli er|subay|astsubay', nor(baslik))
        once = ny[max(0, ust[2] - 1800):ust[2]]
        yakin = ny[max(0, ust[2] - 600):ust[2] + 600]
        gnl = max(once.rfind('genel sart'), once.rfind('genel kosul'), once.rfind('basvuru sartlari'))
        ozl = max(once.rfind('ozel sart'), once.rfind('ozel kosul'))
        s['y'] = [ust[0], ust[1], 1 if kad or gnl > ozl or 'tum unvanlar' in once[-120:] else 0]
        if not kad and re.search(r'zabita|itfaiye', n) and re.search(r'tartilma|\bboy|kapali mekan|fobi', yakin): s['y'][2] = 0; s['y'].append(1)   # yaş yalnızca zabıta/itfaiye için
    m = re.search(r'(\d\d)[./](\d\d)[./](\d{4}) tarihinden sonra doganlar', n)
    if m and s.get('y'):   # açık doğum tarihi sınırı yaştan daha kesindir
        s.pop('y'); g = datetime.date(int(m[3]), int(m[2]), int(m[1])) + datetime.timedelta(days=1); s['dg'] = [g.isoformat(), '9999-12-31']
    m = re.search(r'\b1 ocak (\d{4}) oncesi dogumlu olmak', n)
    if m: s['dg'] = ['0000-01-01', '%d-12-31' % (int(m[1]) - 1)]
    m = re.search(r'(\d\d)[./](\d\d)[./](\d{4})\s*(?:-|–|ile|ila)\s*(\d\d)[./](\d\d)[./](\d{4}) tarihleri arasinda dog', n)
    if m: s['dg'] = ['%s-%s-%s' % (m[3], m[2], m[1]), '%s-%s-%s' % (m[6], m[5], m[4])]
    if 'cinsiyet' in n:   # 'erkek adaylar için askerlik' cümleleri sayılmaz
        er = [m for m in re.finditer(r'\berkek\b', n) if 'asker' not in n[max(0, m.start() - 150):m.end() + 150]]
        ka = re.search(r'\b(?:kadin|bayan|kiz)', n)
        if er and not ka and not re.search(r'/ ?erkek|erkek ?/|erkek ve', n): s['c'] = 'erkek'
        elif ka and 'erkek' not in n: s['c'] = 'kadin'
    if re.search(r'vatandasi ve erkek olmak', n): s['c'] = 'erkek'
    elif s.get('c'): pass
    elif re.search(r'\berkek olmak', n) and not re.search(r'\b(?:kadin|bayan|kiz)\b', n): s['c'] = 'erkek'
    elif parca and re.search(r'\bkadin olmak', n) and not re.search(r'\berkek olmak', n): s['c'] = 'kadin'
    if not s.get('y') and not s.get('dg') and not re.search(r'zabita|itfaiye', n):
        m = re.search(r'(\d\d)[./](\d\d)[./](\d{4}) tarihinde (?:ve|veya) (?:bu tarihten|daha) sonra\w* (?:tarihlerde )?dog', n)
        if m: s['dg'] = ['%s-%s-%s' % (m[3], m[2], m[1]), '9999-12-31']
    if not s.get('dg'):   # '01.01.1991 ve sonrasinda dogmus', '13 Ocak 2002 ve oncesi dogumlu'
        ta = {}
        for m in re.finditer(r'(\d{1,2})(?:[./](\d{1,2})[./]| (' + '|'.join(AY) + r') )(\d{4})(?: tarihi)? ve (?:daha )?(sonra|once)\S* dog', n):
            if 1950 <= int(m[4]) <= 2012: ta.setdefault(m[5], set()).add('%s-%02d-%02d' % (m[4], int(m[2]) if m[2] else AY.index(m[3]) + 1, int(m[1])))
        if ta and all(len(v) == 1 for v in ta.values()):
            s['dg'] = [min(ta['sonra']) if 'sonra' in ta else '0000-01-01', min(ta['once']) if 'once' in ta else '9999-12-31']
            if 'sonra' in ta: s.pop('y', None)   # acik tarih yastan kesindir
    if re.search(r'osym tarafindan yapilacak merkezi yerlestirme', n) and 'tercih kilavuz' in n: s = {'v': SURUM, 'b': {}, 'g': {}, 'k': {}, 'm': 2}   # sartlar OSYM kilavuzunda
    if re.search(r'yeterlik belgesi sinav', nor(baslik)): s['m'] = 1; s.pop('dis', None)   # belge sinavi: personel alimi degil
    if re.search(r'personel alim ilani olmayip', n): s['m'] = 1; s.pop('dis', None)
    if re.search(r'osym tarafindan (?:merkezi )?yerlestirme|merkezi yerlestirme', n) and not s['b'] and not s['g'] and not s.get('f'): s.setdefault('m', 1)
    if len(n) < 3500 and not s['b'] and not s['g'] and not s.get('f') and not s['k']: s['dis'] = 1
    # her bolum/duzey icin: yanindaki satirda gecen ozel sartlar ve yalnizca zabita/itfaiye kadrosu mu
    son = {}
    for tip, ad, a, b in YER:
        w = n[max(0, a - 110):b + 270]
        ek = {q for q in ('guvenlik', 'ehliyet', 'boy', 'sertifika') if re.search(OZEL[q], w)}
        zi = bool(re.search(r'zabita|itfaiye', w))
        e = son.get(tip + ad)
        son[tip + ad] = (ek, zi) if e is None else (e[0] & ek, e[1] and zi)
    s['ek'] = {q: sorted(v[0]) + (['zi'] if v[1] else []) for q, v in son.items() if v[0] or v[1]}
    s['e'] = sorted(set(re.findall(r'\(?\b([a-e][12]?e?)\)?\s*sinif(?:i|inda)(?: [\d.]+ tarihi oncesinde alinmis)?(?: gecerli)? surucu', n)) | set(re.findall(r'\b([a-e][12]?e?) (?:veya|ya da) [a-e][12]?e? sinifi surucu', n)))
    s['o'] = [a for a, r in OZEL.items() if re.search(r, n)]
    if re.search(r'fakultelerin muhendislik bolumlerinden|muhendislik bolumleri p ?\d', n): s['mh'] = 1
    if re.search(r'ogrenim duzeyinin ustunde|programlardan mezun olan adaylar basvuru yapamaz|on ?lisans mezuniyeti bulunmamak|on ?lisans, lisans veya lisansustu programlarindan mezun olmamak|yuksek ?ogretim mezunu olmamak', n): s['ust'] = 1
    if re.search(r'puaninin yuzde yetmisi|%70', n) and any(not v[1] for v in s['k'].values()): s['kv'] = 1   # taban yok, puan siralamada kullaniliyor
    if re.search(r'dini yuksekogrenim', n):
        for z in ('İlahiyat', 'İslami İlimler', 'Dini İlimler'): s['b'][z] = 'En az dört yıllık dini yükseköğrenim mezunu olmak'
    if 'tercihleri arasinda gosterebilecegi kadro' in n: s = {'v': SURUM, 'b': {}, 'g': {}, 'k': {}, 'm': 1}
    if 'iskur.gov.tr' in n and not s['b'] and not s['g'] and not s['k']: s['ik'] = 1; s.pop('dis', None)
    if 'esube.iskur.gov.tr' in n: s['isk'] = 1
    elif 'kariyerkapisi' in n: s['kk'] = 1
    return {a: b for a, b in s.items() if b or a == 'v'}

SINIF = r'(?:GİH|GIH|TH|SH|SHS|SAĞ|AH|YH|EÖH|EÖHS|DH)'
KOD = r'\s*(?:\d{1,3}|\d{4}/ ?[\d -]{1,6}|[A-ZÇĞİÖŞÜ]{1,6}[-./ ]?\d[\w./-]*)\t'
def _satir_birlestir(L, n):
    """Hucre icinde alt satira gecen tablolar: 'SP2026-5 / 1' gibi kodla baslayan satir, sutun sayisi dolana kadar birlestirilir."""
    cik, i = [], 0
    while i < len(L):
        l = L[i]; i += 1
        if re.match(KOD, l):
            k = 0; b, b0 = l, i
            while b.count('\t') < n - 1 and i < len(L) and k < 60 and not re.match(KOD, L[i]):
                b += '\n' + L[i]; i += 1; k += 1
            if b.count('\t') >= n - 1: l = b
            else: i = b0
        cik.append(l)
    return cik

def _basliklar(L):
    """Tablo baslik satirlari; hucreleri alt satira gecmisse birlestirilir. (hucreler, ilk veri satiri)"""
    for i in range(len(L)):
        for j in range(5):
            if j and (i + j >= len(L) or re.match(KOD, L[i + j]) or not L[i].strip() or ('\t' not in L[i] and len(L[i]) > 30)): break
            b = '\n'.join(L[i:i + j + 1])
            if b.count('\t') < 3 and not (b.count('\t') == 2 and re.search(r'unvan', nor(b)) and re.search(r'\badet|adedi', nor(b))): continue
            ns = L[i + j + 1].split('\t') if i + j + 1 < len(L) else []
            if j and not (ns and (re.match(KOD, L[i + j + 1]) or len(ns) == b.count('\t') + 1 and any(re.fullmatch(r'\s*\d{1,3}\s*', x) for x in ns))): continue
            yield [' '.join(nor(x).split()) for x in b.split('\t')], i + j + 1

def tablo(ham):
    """ilan.gov.tr tablosu (sekmeyle ayrılmış): başlık satırından sütunları tanır, her satır bir kadrodur."""
    L = ham.split('\n')
    for h, i in _basliklar(L):
        bul = lambda r: next((j for j, x in enumerate(h) if re.search(r, x)), None)
        u = bul(r'^(?!.*kod).*unvan')
        if u is None: u = bul(r'^(?:kadro ?/ ?)?pozisyon(?! kod| sayi)')
        a, kon = bul(r'\badet|adedi|^kadro$|alinacak sayi|isci sayisi|personel sayisi'), False
        if a is None: a = bul(r'kontenjan'); kon = True
        q = bul(r'nitelik(?! kod)|sartlar|ogrenim dallari')
        if u is None or a is None or q is None or u == a: continue
        c = bul(r'cinsiyet'); il = bul(r'^il\b')
        def adet(x):
            if x.strip() in ('I', 'l', '|', 'İ'): return 1   # resimden okunan '1'; kisi toplami basliktaki sayiyla ayrica sinanir
            if not kon or re.fullmatch(r'\s*\d{1,3}\s*', x): return int(x) if re.fullmatch(r'\d{1,3}', x.strip()) else 0
            return sum(int(y) for y in re.findall(r'\((\d{1,3})\)', x))
        R = []
        for l2 in _satir_birlestir(L[i:], len(h)):
            z = l2.split('\t')
            if len(z) >= len(h) and adet(z[a]) and z[u].strip(): R.append([z, [l2], adet(z[a]), []])
            elif R and il and len(z) == 2 and adet(z[1]) and re.match(r'[A-ZÇĞİÖŞÜ][A-ZÇĞİÖŞÜ /.()-]+$', z[0].strip()) and not z[0].startswith('TOPLAM'): R[-1][2] += adet(z[1]); R[-1][3].append(z[0].strip())   # 'AĞRI 1': ayni kadronun diger illeri
            elif [' '.join(nor(x).split()) for x in z][:2] == h[:2]: continue
            elif re.match(r'\s*(?:\d{1,2}|[A-ZÇĞİÖŞÜ]|I{1,3}|IV)\s?[.)-]+\s*[A-ZÇĞİÖŞÜ ]{6}|TOPLAM|GENEL|BAŞVURU|AÇIKLAMA', l2): break
            elif R: R[-1][1].append(l2)
        if not R: continue
        cik = []
        for z, sat, say, _ in R:
            cn = nor(z[c]) if c is not None else nor(z[u])
            if c == u or c is None: cn = cn if re.search('erkek|kadin', cn) else ''
            ad = re.sub(r'\s*-\s*(?:ERKEK|KADIN)\)$', ')', ' '.join(z[u].split()))
            ad = re.sub(r'\s*[/(]\s*(?:Kadın|Erkek|KADIN|ERKEK).*$', '', ad).rstrip('*')
            cik.append((ad, say, 'erkek' if 'erkek' in cn and 'kadin' not in cn else 'kadin' if 'kadin' in cn and 'erkek' not in cn else '', '\n'.join(sat)))
        return cik
    return []

def bolumlu(ham):
    """'a) BÜRO PERSONELİ (KOD) ... 2 sözleşmeli personel alınacaktır' biçimindeki ilanlar."""
    harf = list(re.finditer(r'(?m)^\s*[A-ZÇĞİÖŞÜ]\)\s+([A-ZÇĞİÖŞÜ][A-ZÇĞİÖŞÜ /-]+(?:\([A-ZÇĞİÖŞÜ ]+\))?)\s*(?:\(\d\))?\s*:\s+Bu\s+pozisyona', ham))
    if len(harf) > 1:
        cik = []
        for i, m in enumerate(harf):
            uc = harf[i + 1].start() if i + 1 < len(harf) else len(ham)
            son = re.search(r'(?m)^\s*(?:\d{1,2}\s?[-.]|[IVX]+[-.)])\s?[A-ZÇĞİÖŞÜ /-]{12}', ham[m.end():uc])
            g = ham[m.start():m.end() + son.start() if son else uc]
            n = re.search(r'\((\d{1,3})\)\s+(?:sözleşmeli\s+)?personel\s+alınacaktır', g)
            if not n: return []
            cik.append((' '.join(m[1].split()), int(n[1]), '', g))
        return cik
    # '2- 2026/4-2 Büro Personeli (3 Kişi)' biçimindeki numaralı pozisyon başlıkları
    no = list(re.finditer(r'(?m)^\s*(\d{1,2})\s?[-.)]\s*(?:\d{4}/[\d-]+\s+)?([A-ZÇĞİÖŞÜ][^\n]{2,90}?)\s*\(\s*(\d{1,3})\s*(?:\([^)\n]*\)\s*)?(?:kişi|adet|Kişi|Adet|KİŞİ|ADET)\s*\)\s*:?\s*$', ham))
    if len(no) > 1 and [int(m[1]) for m in no] == list(range(1, len(no) + 1)):
        cik = []
        for i, m in enumerate(no):
            uc = no[i + 1].start() if i + 1 < len(no) else len(ham)
            son = re.search(r'(?m)^\s*(?:[A-ZÇĞİÖŞÜ]|[IVX]+)\s?[-.)]\s+[A-ZÇĞİÖŞÜ][A-ZÇĞİÖŞÜ ,/-]{10}|^\s*(?:GENEL ŞART|BAŞVURU)', ham[m.end():uc])
            g = ham[m.end():m.end() + son.start() if son else uc]
            ad = ' '.join(m[2].split()); cn = 'erkek' if re.search(r'(?i)\([^)]*erkek\)', ad) else 'kadin' if re.search(r'(?i)\([^)]*kadın\)', ad) else ''
            cik.append((ad, int(m[3]), cn, g))
        return cik
    bas = list(re.finditer(r'(?m)^\s*[a-zçğış]\)\s?([A-ZÇĞİÖŞÜ /-]{5,60}?)\s*(?:\([^)\n]{2,20}\))?\s*$', ham))
    cik = []
    for i, m in enumerate(bas):
        uc = bas[i + 1].start() if i + 1 < len(bas) else len(ham)
        son = re.search(r'(?m)^\s*\d{1,2}\. ?[A-ZÇĞİÖŞÜ /0-9-]{15}', ham[m.end():uc])
        g = ham[m.end():m.end() + son.start() if son else uc]
        n = re.search(r'(\d{1,3})\s*(?:\([^)]*\)\s*)?(?:adet )?sözleşmeli personel alınacaktır', g)
        if not n: return []
        cn = 'erkek' if re.search(r'(?m)^\s*(?:\d{1,2}\.)?\s*Erkek olmak', g) else 'kadin' if re.search(r'(?m)^\s*(?:\d{1,2}\.)?\s*Kadın olmak', g) else ''
        cik.append((' '.join(re.sub(r'\s(?:ERKEK|KADIN)$', '', m[1].strip()).split()), int(n[1]), cn, g))
    return cik

def taban_yok(ham):
    """Ilanin hicbir yerinde taban puan yazmiyorsa True: KPSS yalnizca siralamada kullaniliyor."""
    n = ' '.join(nor(ham).split())
    sinav = r'sozlu|yazili|mulakat|sinav kurulu|komisyon|aritmetik|basarili|uygulama|yds|yabanci dil|esdeger|soru|konu|tam puan'
    for m in re.finditer(r'(?<![\d.])[4-9]\d(?:[.,]\d+)? ?(?:\([^)]{0,16}\) ?)?(?:puan|ve (?:uzeri|daha))|(?:en az|asgari|taban|en dusuk)[^.;]{0,80}?\b[4-9]\d\b', n):
        c = n[max(0, m.start() - 160):m.end() + 60]
        if re.search(r'puan|kpss', c) and not re.search(sinav, c): return False
        if re.search(r'kpss', n[max(0, m.start() - 60):m.end() + 40]) and not re.search(r'aritmetik|sozlu sinav puan', c): return False
    return True

def kadro_metinden(ham, baslik):
    ham = ham.replace('\xa0', ' ')
    """Tablo/bölüm satırları. Kişi toplamı ilan başlığındaki sayıyla tutmuyorsa ya da bir satır okunamazsa boş döner."""
    say = re.match(r'\s*(\d+)', baslik)
    for f in (tablo, bolumlu):
        R = f(ham)
        if not R or not say or sum(r[1] for r in R) != int(say[1]): continue
        kd, dis = [], ham
        for r in R: dis = dis.replace(r[3], '\n')
        dis = cikar(dis, baslik)
        if dis.get('y') and len(dis['y']) < 4: dis['y'][2] = 1
        puansiz = taban_yok(ham)
        for ad, n, c, g in R:
            q = cikar(g, ad, True)
            if not (q.get('b') or q.get('g') or q.get('f')): kd = []; break
            if not q.get('k') and dis.get('k'):   # puan türü ortak şartlarda: satırın öğrenim düzeyine göre al
                gn = nor(g); dz = [p for p, r in (('P93', r'on ?lisans'), ('P94', r'ortaogretim|\blise\b'), ('P3', r'(?<!on )(?<!yuksek )\blisans')) if re.search(r, gn)]
                if len(dis['k']) == 1: q['k'] = dis['k']
                elif len(dz) == 1 and dz[0] in dis['k']: q['k'] = {dz[0]: dis['k'][dz[0]]}
            if q.get('y'): q['y'] = q['y'][:2] + [1]
            if q.get('ks') or 'kpss puani aranmaksizin' in ' '.join(nor(g).split()): q['ks'] = 1; q.pop('k', None)
            elif q.get('k') and puansiz: q['kv'] = 1; q['k'] = {a: [0, 0] for a in q['k']}
            elif not q.get('k') or any(not v[0] or v[0] != v[1] for v in q['k'].values()): kd = []; break
            na = nor(ad)   # 'ozel sartlar' ayri bolumde yazilmis olabilir
            for o, r1 in (('guvenlik', 'guvenlik'), ('boy', 'guvenlik'), ('ehliyet', 'sofor'), ('ruhsat', 'avukat')):
                if o in dis.get('o', []) and o not in q.get('o', []) and (len(R) == 1 or r1 in na):
                    q.setdefault('o', []).append(o)
                    if o == 'ehliyet' and dis.get('e') and not q.get('e'): q['e'] = dis['e']
            c = c or q.get('c') or ''
            q.pop('c', None)
            if c: q['c'] = c
            for z in ('m', 'dis', 'v', 'bk', 'l', 'ek', 'kk', 'ik'): q.pop(z, None)
            for z in ('y', 'dg'):
                if dis.get(z) and z not in q: q[z] = dis[z]
            kd.append({'ad': ad if ad != ad.upper() else buyut(ad), 'n': n, 's': q})
        if kd: return kd
    return []

def buyut(s):
    f = lambda w: w[:1] + w[1:].replace('İ', 'i').replace('I', 'ı').lower()
    return ' '.join(f(w) if len(w) > 3 or w == s.split()[0] else w.lower() if w in ('VE', 'İLE') else w for w in s.split())

def kadrolar(ham, baslik=''):
    """İlanı kadrolarına ayırır. Bir kadro bile tam okunamazsa boş döner (yanlış kesin karar vermemek için)."""
    t = ' '.join(ham.split())
    U = r'[A-ZÇĞİÖŞÜ]'
    satir = list(re.finditer(r'(?<!\S)\d{1,2}\s(' + U + r'[^\d.:;]{2,45}?)\s' + SINIF + r'\s\d{1,2}\s(\d{1,3})\s', t))
    if satir:
        # karisik PDF tablosu: adetten sonra nitelik cumlesi baslamiyorsa hic bolme
        if any(not re.match(r'[-•]|(?!Kadın|Erkek|Bay)[A-ZÇĞİÖŞÜ]', t[m.end():m.end() + 12].strip()) for m in satir): return []
        bas = [(m.start(), m[1], m[2]) for m in satir]
        son = re.compile(r'BAŞVURU GENEL|GENEL (?:VE ÖZEL )?ŞARTLAR|BAŞVURU ŞARTLARI')
    else:
        bas = [(m.start(), m[1], None) for m in re.finditer(r'(?<![\d./])\d{1,2}\s?[-)]\s?(' + U + r'[^:;]{2,70}?)(?: pozisyonu için)?\s?:\s?a\)', t)]
        bas = [b for b in bas if not re.search(r'ŞART|BAŞVURU|BELGE|SINAV|GENEL|DEĞERLENDİR', b[1])]
        if len(bas) < 2: return []
        son = re.compile(r'(?<!\S)(?:Ç|D|E|II|III|IV)[.)]\s?' + U + r'{4}|BAŞVURU (?:ŞEKLİ|YERİ|TARİH)|GENEL ŞARTLAR|İSTENİLEN BELGELER')
    if not bas: return []
    m = son.search(t, bas[-1][0] + 20)
    uc = m.start() if m else min(len(t), bas[-1][0] + 1500)
    kd = []
    for i, (p, ad, adet) in enumerate(bas):
        q = cikar(t[p:bas[i + 1][0] if i + 1 < len(bas) else uc], ad, True)
        if not (q.get('b') or q.get('g') or q.get('f')) or not q.get('k') or any(not v[0] or v[0] != v[1] for v in q['k'].values()): return []
        if adet:
            c = re.findall(r'(Kadın|Erkek)?\s?/?\s?(Kadın|Erkek)\s?(?=P\d)', t[p:bas[i + 1][0] if i + 1 < len(bas) else uc])
            if c and not c[-1][0]: q['c'] = 'kadin' if c[-1][1] == 'Kadın' else 'erkek'
        for z in ('m', 'dis', 'v', 'bk', 'l', 'ek', 'kk', 'ik'): q.pop(z, None)
        kd.append({'ad': ' '.join(ad.split()), **({'n': int(adet)} if adet else {}), 's': q})
    dis = cikar(t[:bas[0][0]] + ' ' + t[uc:], baslik)
    if dis.get('y') and len(dis['y']) < 4: dis['y'][2] = 1   # kadro satirlarinin disinda yazan yas siniri hepsi icindir
    for k in kd:
        zi = re.search(r'zabita|itfaiye', nor(k['ad']))
        if dis.get('y') and (zi or len(dis['y']) < 4) and 'y' not in k['s']: k['s']['y'] = dis['y'][:2] + [1]
        if zi and 'boy' in dis.get('o', []): k['s']['o'] = sorted(set(k['s'].get('o', [])) | {'boy'})
        if dis.get('dg') and 'dg' not in k['s']: k['s']['dg'] = dis['dg']
    return kd

GENEL = {'alaca', 'perso', 'sozle', 'alim', 'alimi', 'ilani', 'ilan', 'surek', 'isci', 'alina', 'memur', 'duzel', 'adayi', 'komut', 'yili', 'donem', 'kuvve', 'kara', 'hava', 'tarih', 'adet', 'sinav', 'giris'}
def baslik_uyuyor(d, t):
    n, ku = nor(' '.join(t.split()))[:8000], nor(d['kurum'])
    if len(n) < 1500 or re.search('iptal|duzeltme|uzatim', nor(d.get('baslik', ''))): return True
    w = [q[:5] for q in re.findall(r'[a-z]{4,}', nor(d.get('baslik', ''))) if q[:5] not in GENEL and q[:5] not in ku]
    return not w or sum(q in n for q in w) * 2 > len(w)

META = ('baslik', 'bas', 'bit', 'pdf', 'ozel_baslik', 'yayim')
def _oku(d):
    y = os.path.join('metinler', (d.get('metin') or '-') + '.txt')
    return open(y, encoding='utf8').read() if os.path.exists(y) else ''
def _tarih_var(t, n):
    if not t: return 0
    y, a, g = t.split('-')
    return 1 if re.search(r'(?<!\d)0?%d\s*[./]\s*0?%d\s*[./]\s*%s' % (int(g), int(a), y), n) or re.search(r'(?<!\d)0?%d\s*(?:[-–]\s*\d{1,2}\s*)?%s' % (int(g), AY[int(a) - 1]), n) else 0
def _puan(m, n):
    """SBB başlığı ve tarihleri bu metne ne kadar uyuyor?"""
    b = nor(m.get('baslik') or ''); bas = n[:1500]
    w = {q[:6] for q in re.findall(r'[a-z]{4,}', b) if q[:5] not in GENEL}
    p = 4 * sum(q in bas for q in w) / len(w) if w else 0
    s = re.match(r'(\d+)', b)
    if s and re.search(r'(?<![\d./])%s(?![\d./])\s*(?:\(|adet|[a-z])|[:\t]\s*%s\s' % (s[1], s[1]), n[:4000]): p += 2
    return p + _tarih_var(m.get('bas'), n) + _tarih_var(m.get('bit'), n)
def esle(duyurular, gizli):
    """Toplayıcı, aynı kurumun aynı gün verdiği ilanları birbirine karıştırabilir. Metin esas alınır:
    başlık/tarih ve Resmî Gazete kaydı, metne en çok uyan ilana taşınır. Aynı alımın ikinci kaydı atılır."""
    from itertools import permutations
    A = [d for d in duyurular if d.get('mk') == 'ilan' and d['tur'] == 'personel' and _oku(d)]
    ku = lambda d: ' '.join(re.sub(r'^t\.?c\.? ', '', nor(d['kurum'])).split())
    N = {id(d): ' '.join(nor(_oku(d)).split()) for d in A}
    gor = set(); degisen = []
    for d in A:
        if id(d) in gor: continue
        G = [x for x in A if id(x) not in gor and (ku(x).startswith(ku(d)) or ku(d).startswith(ku(x)))]
        gor |= {id(x) for x in G}
        if not 2 <= len(G) <= 6: continue
        M = [{k: x[k] for k in META if k in x} for x in G]
        R = [{k: x.get(k) for k in ('url', 'ozet', 'tarih')} if x['kaynak'] == 'Resmî Gazete' else None for x in G]
        def en_iyi(P):   # P[i][j]: j parcasi i metnine ne kadar uyuyor
            t = lambda p: sum(P[i][j] for i, j in enumerate(p))
            kim = tuple(range(len(G))); p = max(permutations(kim), key=lambda p: (t(p), p == kim))
            return p if t(p) >= t(kim) + 2 else kim
        pm = en_iyi([[_puan(m, N[id(x)]) if m.get('bit') else 0 for m in M] for x in G])
        def ben(r, n):
            if not r: return 0
            w = {q for q in re.findall(r'[a-z]{4,}', nor(r['ozet']))}
            return 10 * sum(q in n[:900] for q in w) / max(1, len(w))
        pr = en_iyi([[ben(r, N[id(x)]) for r in R] for x in G])
        if pm == pr == tuple(range(len(G))): continue
        for i, x in enumerate(G):
            for k in META: x.pop(k, None)
            x.update(M[pm[i]]); x.pop('sart', None); r = R[pr[i]]
            if r: x.update(r, kaynak='Resmî Gazete'); x.pop('goruldu', None)
            elif x['kaynak'] == 'Resmî Gazete': x.update(kaynak='ilan.gov.tr', ozet='', goruldu=True, url='https://www.ilan.gov.tr/ilan/%s/ilan' % x['ilan_no'])
        degisen.append(G[0]['kurum'])
    at = []
    for i, x in enumerate(A):   # ayni metnin ikinci kaydi
        for y in A[i + 1:]:
            if x in at or y in at: continue
            a, b = (re.sub(r'\W', '', N[id(q)])[:1500] for q in (x, y))
            if len(a) > 800 and a[:900] == b[:900] and len({x.get('bit'), y.get('bit')} - {None}) < 2:
                z = y if x.get('bit') or not y.get('bit') else x
                at.append(z); no = z.get('ilan_no') or (re.search(r'/ilan/(\d+)', z['url']) or [0, 0])[1]
                if no and no not in gizli: gizli.append(no)
    for z in at: duyurular.remove(z)
    if degisen or at: print('eslesme duzeltildi:', degisen, 'tekrar:', [z['kurum'] for z in at])

def _cekirdek(k):
    k = re.sub(r'\([^)]*\)', ' ', nor(k))
    k = re.sub(r'^\s*t\.?c\.? |^\s*\S+ ili |baskanligi|rektorlugu', ' ', k)
    return ' '.join(k.split())
def _ayni_kurum(a, b):
    a, b = _cekirdek(a), _cekirdek(b)
    return a == b or min(len(a.split()), len(b.split())) >= 2 and ((a + ' ').startswith(b + ' ') or (b + ' ').startswith(a + ' '))

def cift_sil(duyurular, gizli):
    """ilan.gov.tr ve SBB'de ayri ayri duran ayni alim: SBB'nin basligi ve tarihi, ilan.gov.tr'nin duzgun metni ve baglantisi kalir."""
    for d in duyurular:   # 'yuksekogretim' sozcugu yuzunden akademik sayilan uzman alimlari
        if d['tur'] == 'akademik' and re.search(r'uzman yardimci|memur|surekli isci', nor(d.get('baslik', ''))) and not re.search(r'ogretim (?:uye|eleman|gorev)|arastirma gorev', nor(d.get('baslik', ''))): d['tur'] = 'personel'; d.pop('sart', None)
    k = lambda t: {t[i:i + 40] for i in range(0, len(t) - 40, 7)}
    M = {}
    def m(d):
        if id(d) not in M: M[id(d)] = re.sub(r'\W', '', nor(_oku(d)))
        return M[id(d)]
    no = lambda d: d.get('ilan_no') or (re.search(r'ilan\.gov\.tr/ilan/(\d+)', d.get('url') or '') or [0, 0])[1]
    at = []
    I = [d for d in duyurular if no(d) and (d['kaynak'] == 'ilan.gov.tr' or d['kaynak'] == 'Resmî Gazete' and not d.get('bit')) and d['tur'] == 'personel']
    for d in I:
        t = m(d)
        for x in duyurular:
            if x is d or x in at or d in at or x['tur'] != 'personel' or x['kaynak'] == 'Resmî Gazete' or not x.get('bit') or not _ayni_kurum(x['kurum'], d['kurum']): continue
            if d.get('bit') and d['bit'] != x['bit']: continue
            if len(t) > 1500:
                g = {t[i:i + 40] for i in range(0, len(t) - 40, 40)}; u = m(x)
                if len(u) < 1500: continue
                oran = sum(q in u for q in g) / len(g); say = re.match(r'\s*(\d+)', x.get('baslik', ''))
                kisi = sum(k.get('n') or 0 for k in ((d.get('sart') or {}).get('kd') or []))
                n = ' '.join(nor(_oku(d)).split())
                # ayni kurumun ayni kaliptaki baska ilani degil: metin neredeyse birebir ya da tarih ve kisi sayisi tutuyor
                if not (oran >= .93 or oran >= .6 and say and kisi == int(say[1]) and _tarih_var(x['bas'], n) and _tarih_var(x['bit'], n)): continue
            elif t or d.get('bit') or not (set(re.findall(r'uzman yardimci|mufettis yardimci|denetci yardimci', nor(d['baslik']))) & set(re.findall(r'uzman yardimci|mufettis yardimci|denetci yardimci', nor(x['baslik'])))): continue
            if t and no(x) is None or t and not no(x):
                x.update(metin=d['metin'], mk=d.get('mk', 'ilan'), ilan_no=no(d)); x.pop('sart', None); M.pop(id(x), None)
                if 'sbb.gov' in (x.get('url') or ''): x['url'] = d['url']
            elif no(d) not in gizli: gizli.append(no(d))
            print('cift: %s | %s -> %s' % (d['kurum'], d['baslik'], x['baslik'])); at.append(d); break
    for d in at: duyurular.remove(d)

def rg_tekrar(duyurular):
    """Ayni alim hem SBB/ilan.gov.tr'de hem Resmî Gazete'de cikar. Tarihsiz Resmî Gazete kaydi asil kayda katilir:
    calisan belge baglantisi ve (asil kayit okunamadiysa) sartlar ondan alinir."""
    def gun(t): return datetime.date.fromisoformat(t)
    at, yeniden = [], []
    for r in [d for d in duyurular if d['kaynak'] == 'Resmî Gazete' and d['tur'] == 'personel' and d.get('baslik') == 'Personel alımı ilanı' and not d.get('bit')]:
        rs = r.get('sart') or {}
        t = re.sub(r'\W', '', nor(_oku(r))); g = {t[i:i + 25] for i in range(0, len(t) - 25, 25)}; n = ' '.join(nor(_oku(r)).split())
        if len(g) > 40:
            def oran(x): u = re.sub(r'\W', '', nor(_oku(x))); return sum(q in u for q in g) / len(g) if len(u) > 1000 else 0
            Y = [x for x in duyurular if x is not r and x['tur'] == 'personel' and x.get('bit') and _ayni_kurum(x['kurum'], r['kurum']) and (_tarih_var(x['bit'], n) or _tarih_var(x['bas'], n)) and oran(x) > .7]
            if len(Y) == 1:
                if 'sbb.gov' in Y[0]['url']: Y[0]['url'] = r['url']
                at.append(r); continue
        if not rs.get('b') and not rs.get('g'): continue
        A = [x for x in duyurular if x is not r and x['tur'] == 'personel' and x.get('bit') and _ayni_kurum(x['kurum'], r['kurum'])
             and abs((gun(x['tarih']) - gun(r['tarih'])).days) <= 10]
        A = [x for x in A if (x.get('sart') or {}).get('bos') or (set((x.get('sart') or {}).get('b') or {}) == set(rs.get('b') or {}) and (x.get('sart') or {}).get('k') == rs.get('k'))]
        if len(A) != 1: continue
        x = A[0]
        if (x.get('sart') or {}).get('bos'):
            x.pop('sart', None); x['metin'] = r['metin']; yeniden.append(x)   # kisi sayisi asil basliktan: yeniden okunur
        x['url'], x['ozet'] = r['url'], r.get('ozet', '')
        at.append(r)
    for r in at: duyurular.remove(r)
    if yeniden: isle(yeniden)
    for x in duyurular: x.pop('duz', None)
    for r in duyurular:   # duzeltme ilani asil ilana baglanir
        if not (r.get('sart') or {}).get('duz'): continue
        A = [x for x in duyurular if x is not r and x.get('bit') and x['tur'] == r['tur'] and _cekirdek(x['kurum']) == _cekirdek(r['kurum']) and not (x.get('sart') or {}).get('m') and x['tarih'] <= r['tarih']]
        if len(A) == 1: A[0]['duz'] = r['url']
    if at: print('Resmî Gazete tekrari birlestirildi:', [r['kurum'] for r in at])

def _bolumler(ham):
    """Aynı belgede birden çok ilan olabilir ('... Rektörlüğünden:' başlıklarıyla ayrılır)."""
    b = [m.start() for m in re.finditer(r'(?m)^[^\n:]{6,110}(?:lığından|liğinden|luğundan|lüğünden|sından|ndan|nden)\s*:\s*$', ham)]
    P = [ham[x:y] for x, y in zip(b, b[1:] + [len(ham)])] if len(b) > 1 else [ham]
    P = [p for p in P if len(re.sub(r'\s', '', p)) > 700]
    return P or [ham]

def _tur(m):
    n = ' '.join(nor(m).split())
    c = lambda r: len(re.findall(r, n))
    u, g = c(r'ogretim uyesi|dr\. ?ogr|docent|profesor'), c(r'ogretim gorevlisi|arastirma gorevlisi|ogretim elemani|\bales\b')
    p = c(r'sozlesmeli personel|\bkpss\b|surekli isci|memur alim|ek 2|4/b')
    return 'personel' if p > (u + g) / 2 else 'uye' if u > g else 'eleman'

def _isaret(m): return set(re.findall(r'(?m)(\d{5})\s?/\s?(?:\d\s?/\s?)?\d\s?-\s?\d', m))

def rg_bagla(duyurular):
    """SBB'deki belgesi resim olan (metni bos) ilanin sartlari, ayni belgenin Resmî Gazete'de resimden okunmus metninden alinir.
    Metni okunmus ilanlara da calisan belge baglantisi eklenir."""
    import resim
    if not os.path.exists('resmigazete.json'): return
    D = json.load(open('resmigazete.json', encoding='utf8'))
    for x in D: x['c'] = _cekirdek(x['k'])
    gun = datetime.date.fromisoformat
    ham = {}
    def rg(x):
        if x['m'] not in ham:
            y = 'rgmetin/%s.txt' % x['m']; ham[x['m']] = open(y, encoding='utf8').read() if os.path.exists(y) else ''
        return ham[x['m']]
    dz = {}
    def duz(x):
        if x['m'] not in dz: dz[x['m']] = re.sub(r'\W', '', nor(rg(x)))
        return dz[x['m']]
    al, kalan = [], []
    for d in duyurular:
        if d['kaynak'] == 'ÖSYM' or not d.get('bit'): continue
        t = _oku(d); bos = not t or resim.az_yazi(t)
        if not bos and d['tur'] == 'personel' and not baslik_uyuyor(d, t):
            U = [x for x in D if _ayni_kurum(x['k'], d['kurum']) and abs((gun(x['t']) - gun(d['tarih'])).days) <= 10 and len(rg(x)) > 1500 and baslik_uyuyor(d, rg(x))]
            if len(U) == 1:
                d['metin'] = U[0]['m']; open('metinler/%s.txt' % U[0]['m'], 'w', encoding='utf8').write(rg(U[0]))
                d.update(mk='rg', url=U[0]['u'], rgk=1); d.pop('sart', None); al.append(d); continue
        A = [x for x in D if x['c'] == _cekirdek(d['kurum']) and abs((gun(x['t']) - gun(d['tarih'])).days) <= 3]
        if not A or re.search('iptal|duzeltme', nor(d.get('baslik', ''))): 
            if bos and d['tur'] == 'personel': kalan.append(d)
            continue
        if not bos:
            k = lambda m: {m[i:i + 40] for i in range(0, max(1, len(m) - 40), 40)}
            z = re.sub(r'\W', '', nor(t)); p = k(z[300:4000])
            O = sorted(((sum(q in duz(x) for q in p) / max(1, len(p)), x['u']) for x in A), reverse=True)
            su = next((o for o, u in O if u == d['url']), 0)   # eldeki baglanti da ayni derecede uyuyorsa degistirme
            if O[0][0] > max(.4, su + .1) and 'ilan.gov.tr/ilan/' not in d['url']: d['url'] = O[0][1]; d['rgk'] = 1
            continue
        i = _isaret(t)
        B = [x for x in A if i & _isaret(rg(x))] or ([x for x in A if x['t'] == d['tarih']] if not i else []) or A
        if len(B) != 1: kalan.append(d); continue
        x = B[0]; say = re.match(r'\s*(\d+)', d.get('baslik', '')); b = nor(d.get('baslik', ''))
        P = _bolumler(rg(x)); T = [(_tur(p), p) for p in P]
        ist = 'uye' if 'ogretim uyesi' in b else 'eleman' if re.search('ogretim|arastirma', b) else 'personel' if re.search('personel|isci|memur|uzman', b) else ''
        U = [p for q, p in T if q == ist] if ist else P
        if len(U) > 1 and say: U = [p for p in U if re.search(r'(?<!\d)%s ?(?:\([^)]{2,20}\) ?)?(?:adet|kisi|sozlesmeli|ogretim|arastirma|personel)' % say[1], ' '.join(nor(p).split()))] or U
        m = U[0] if len(U) == 1 else rg(x)
        if len(P) == 1 and ist == 'personel' and T[0][0] != 'personel': kalan.append(d); continue
        if d.get('metin'): open('metinler/%s.txt' % d['metin'], 'w', encoding='utf8').write(m)
        else: d['metin'] = x['m']; open('metinler/%s.txt' % x['m'], 'w', encoding='utf8').write(m)
        d.update(mk='rg', url=x['u'], rgk=1); d.pop('sart', None); al.append(d)
    if al: print('Resmî Gazete metniyle okundu:', [(d['kurum'], d['baslik']) for d in al])
    if kalan: print('metni hala yok:', [(d['kurum'], d['baslik']) for d in kalan])
    # ayni belgenin Resmî Gazete'den gelen tarihsiz kaydi artik gereksiz
    kul = {d['url'] for d in duyurular if d.get('rgk')}
    for r in [r for r in duyurular if r['kaynak'] == 'Resmî Gazete' and not r.get('bit') and r['url'] in kul]: duyurular.remove(r)

TOPLU = re.compile(r'^(\d+)? ?(?:(?:surekli|gecici|sozlesmeli|engelli|eski|hukumlu|ve|kamu) )*(?:personel|memur|isci|personeli)?(?: alimi| alacak\w*| alinacak\w*| ilani| alim)*$')
def toplu(s, baslik):
    """Kadrolarina ayrilamayan, birden cok unvanli olabilecek ilan. Ehliyet, sertifika gibi sartlar yalnizca bir kadroya
    ait olabilir; bunlar 'uymuyor' dedirtmez, kisiye sorulur."""
    b = ' '.join(re.sub(r'[^a-z0-9 ]', ' ', nor(baslik)).split())
    if s.get('m') or s.get('bos') or s.get('dis') or s.get('ik') or not TOPLU.match(b) or re.match(r'1 ', b): return
    ad = {'guvenlik': 'güvenlik kartı', 'boy': 'boy/kilo ölçüsü', 'sertifika': 'sertifika veya belge', 'deneyim': 'iş deneyimi', 'dil': 'yabancı dil puanı', 'ruhsat': 'ruhsat'}
    ek = s.get('ek') or {}; hepsi = [q + z for q in 'bg' for z in s.get(q, {})]
    ortak = set.intersection(*[set(ek.get(z, [])) for z in hepsi]) if len(hepsi) > 1 else set()   # her kadroda yazan sart kesindir
    say = [x for x in s.get('o', []) if x not in ortak]
    for x in {y for v in ek.values() for y in v} - {'zi'} - ortak - set(say): say.append(x)
    L = [('%s sınıfı ehliyet' % ' veya '.join(q.upper() for q in s.get('e') or ['b']) if x == 'ehliyet' else ad.get(x, x)) for x in say]
    if s.get('c'): L.append('yalnızca %s aday' % ('kadın' if s['c'] == 'kadin' else 'erkek'))
    if s.get('dg'): L.append('doğum tarihi sınırı')
    if s.get('ust'): L.append('üst öğrenim mezunu olmamak')
    if not L: return
    s['o'] = [x for x in s.get('o', []) if x in ortak]
    s['ek'] = {z: [y for y in v if y == 'zi' or y in ortak] for z, v in ek.items()}
    if 'zi' not in {y for v in s['ek'].values() for y in v} and not ortak: s.pop('ek', None)
    s.pop('c', None); s.pop('ust', None); s.pop('dg', None)
    if not s['o']: s.pop('o')
    s.setdefault('sr', []).append({'k': 'kadrosart', 'a': 'Kadroya özel şart', 't': 'Bazı kadrolarda isteniyor: ' + ', '.join(L),
        'q': 'Bu ilanda birden çok kadro olabilir. Bazılarında şunlar isteniyor: %s. Resmî ilana bak: öğrenimine uyan kadronun şartlarını taşıyor musun?' % ', '.join(L)})

def isle(duyurular):
    import resim
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'elle.json')
    ELLE = json.load(open(p, encoding='utf8')) if os.path.exists(p) else {}
    for d in duyurular:
        if not d.get('metin') or (d.get('sart') or {}).get('v') == SURUM: continue
        y = os.path.join('metinler', d['metin'] + '.txt')
        if not os.path.exists(y): continue
        t, b = open(y, encoding='utf8').read(), d.get('baslik', '') + ' ' + d.get('ozet', '')[:300]
        if resim.bozuk(t): d['sart'] = {'v': SURUM, 'bos': 1}; continue
        d['sart'] = cikar(t, b)
        nt = nor(t)
        if d['tur'] == 'personel' and re.match(r'\s*\d+ alacak', nor(d.get('baslik', ''))) and re.search(r'ogretim (?:uyesi|elemani|gorevlisi)|arastirma gorevlisi', nt[:4000]): d['tur'] = 'akademik'
        if d['tur'] == 'personel' and re.search(r'duzeltme', nor(d.get('baslik', ''))) and re.search(r'ogretim (?:uyesi|elemani|gorevlisi)|arastirma gorevlisi|anabilim dali', nt): d['tur'] = 'akademik'
        if len(nt) < 6000 and not d['sart'].get('g') and re.search(r'seklinde duzeltil|duzeltme ilani', nt): d['sart'] = {'v': SURUM, 'm': 1, 'duz': 1}
        elif d['sart'].get('k') and not any(v[0] for v in d['sart']['k'].values()) and taban_yok(t): d['sart']['kv'] = 1
        if d['sart'].get('duz'): continue
        if d['tur'] == 'personel' and not baslik_uyuyor(d, t):   # metin baska bir ilana ait olabilir: karar verme
            d['sart'] = {'v': SURUM, 'bos': 1}; continue
        kd = (kadro_metinden(t, d.get('baslik', '')) or kadrolar(t, b)) if d['tur'] == 'personel' else []
        say = re.match(r'\s*(\d+) ', d.get('baslik', ''))
        if kd and say and all(k.get('n') for k in kd) and sum(k['n'] for k in kd) != int(say[1]):   # kisi toplami tutmuyorsa bolme guvenilmez
            print('kadro toplami tutmadi:', d['kurum'], d['baslik'], sum(k.get('n') or 0 for k in kd)); kd = []
        if d['tur'] == 'personel':   # elle okunup dogrulanan ilanlar
            for q, v in ELLE.items():
                q = q.split('|')
                if q[0] in nor(d['kurum']) and d.get('bit') == q[1] and (len(q) < 3 or d.get('baslik', '').startswith(q[2])): kd = v
        if kd: d['sart']['kd'] = kd
        elif d['tur'] == 'personel' and len(tablo(t)) != 1: toplu(d['sart'], d.get('baslik', ''))
