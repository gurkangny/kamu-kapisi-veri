"""Kamu Kapısı: resmî sitelerden yeni personel ilanlarını toplar ve duyurular.json dosyasını yazar.
Şartları yorumlamaz; her kayıt 'kontrol_edildi: false' olarak eklenir."""
import concurrent.futures, datetime, hashlib, html, json, os, re, subprocess, sys, tempfile, threading, time, urllib.request, urllib.error
import sart
import resim
import osym as _osym

UA = {'User-Agent': 'KamuKapisi/1.0 (+https://github.com/gurkangny/kamu-kapisi-veri)', 'Accept-Language': 'tr'}
RG = 'https://www.resmigazete.gov.tr/ilanlar/eskiilanlar/%s/%s/'
BUGUN = (datetime.datetime.utcnow() + datetime.timedelta(hours=3)).date()
GERIYE, SAKLA = 8, 45
SURE = 55 * 60   # yogun gunlerde 100'den fazla ilan cikiyor; hepsi okunmadan durma
BASLA = time.time()
hatalar = []
ONBELLEK = os.path.join(tempfile.gettempdir(), 'rgonbellek')

KAPI = threading.Semaphore(2)   # siteyi yormamak icin ayni anda en cok iki indirme
def al(u):
    with KAPI: return _al(u)
def _al(u):
    for d in (1, 2, 3):
        try:
            t = time.time()
            veri = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
            print('ok %.1fs %s' % (time.time() - t, u), flush=True)
            return veri
        except urllib.error.HTTPError as e:
            if e.code == 404:
                print('yok', u, flush=True); return None
            son = e
        except Exception as e:
            son = e
        print('hata %.1fs %s %s' % (time.time() - t, u, str(son)[:80]), flush=True)
        time.sleep(4 * d)
    hatalar.append('%s: %s' % (u, str(son)[:120]))
    return None

def duz(x): return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', x)).split())
def kucuk(x): return x.replace('İ', 'i').replace('I', 'ı').lower()

ALIM = re.compile(r'sözleşmeli (\w+ ){0,3}(personel|bilişim|uzman)|personel al[ıi]|personel[^.]{0,40}al[ıi]nacakt[ıi]r|memur al[ıi]|memur[^.]{0,40}al[ıi]nacakt[ıi]r|sürekli işçi|uzman yardımcı|müfettiş yardımcı|denetçi yardımcı|kontrolör yardımcı|aday memur')
AKADEMIK = re.compile(r'öğretim (üyesi|elemanı|görevlisi)|araştırma görevlisi')

def tur_bul(metin):
    m = kucuk(metin)
    if 'başvur' not in m: return None
    if AKADEMIK.search(m[:3000]) and not re.search(r'sözleşmeli personel al[ıi]m', m[:600]): return 'akademik'
    if ALIM.search(m): return 'personel'
    if AKADEMIK.search(m) and 'üniversite' in m[:400]: return 'akademik'
    return None

_metin = {}
def pdf_satirli(veri):
    """PDF metni; sayfa resim olarak konmuşsa yazıyı resimden okur."""
    k = hashlib.sha1(veri).hexdigest()
    if k in _metin: return _metin[k]
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(veri); f.flush()
        t = subprocess.run(['pdftotext', '-layout', f.name, '-'], capture_output=True, text=True, timeout=60).stdout
    if resim.az_yazi(t):
        try:
            r = resim.oku(veri)
            print('resimden okundu: %d -> %d harf' % (len(t), len(r)), flush=True)
            if len(r) > len(t): t = r
        except Exception as e: hatalar.append('resim okunamadı: %s' % str(e)[:100])
    _metin[k] = t
    return t

def pdf_metni(veri): return ' '.join(pdf_satirli(veri).split())

def metin_yaz(u, metin):
    ad = hashlib.sha1(u.encode()).hexdigest()[:12]
    os.makedirs('metinler', exist_ok=True)
    open('metinler/%s.txt' % ad, 'w', encoding='utf8').write(metin)
    return ad

def eksik_metinler(duyurular):
    for d in duyurular:
        if d['kaynak'] != 'Resmî Gazete' or d.get('metin') or time.time() - BASLA > SURE: continue
        veri = al(d['url'])
        if veri: d['metin'] = metin_yaz(d['url'], pdf_satirli(veri))

def metin_temizle(duyurular):
    kalan = {d['metin'] + '.txt' for d in duyurular if d.get('metin')}
    for f in (os.listdir('metinler') if os.path.isdir('metinler') else []):
        if f not in kalan: os.remove('metinler/' + f)

def rg_listesi():
    """Son günlerin Resmî Gazete ilan sayfalarındaki bütün belgeler: [(gün, kurum, adres)], yeniden eskiye"""
    cik = []
    for i in range(GERIYE):
        g = BUGUN - datetime.timedelta(days=i)
        kok = RG % (g.year, '%02d' % g.month)
        for n in (4, 3, 5, 2):
            sayfa = al(kok + '%s-%d.htm' % (g.strftime('%Y%m%d'), n))
            if not sayfa: continue
            s = sayfa.decode('cp1254', 'replace')
            if 'ÇEŞİTLİ İL' not in duz(s).upper(): continue
            for m in re.finditer(r'(?is)<a\b[^>]*href="([^"]+\.pdf)"[^>]*>(.*?)</a>', s):
                u = m[1] if m[1].startswith('http') else kok + m[1]
                kurum = re.sub(r"(n[dt]an|n[dt]en|[dt]an|[dt]en)?\s*:\s*$", '', duz(m[2])).strip()
                if u not in [c[2] for c in cik]: cik.append((g.isoformat(), kurum, u))
            break
    return cik

def rg_oku(is_):
    g, kurum, u = is_
    f = os.path.join(ONBELLEK, hashlib.sha1(u.encode()).hexdigest())   # yükleme çakışırsa ikinci denemede yeniden okunmaz
    if os.path.exists(f): return open(f, encoding='utf8').read()
    if time.time() - BASLA > SURE: return None
    veri = al(u)
    if not veri: return None
    t = pdf_satirli(veri)
    os.makedirs(ONBELLEK, exist_ok=True); open(f, 'w', encoding='utf8').write(t)
    return t

def resmi_gazete(islenen):
    """Belgeler dörderli okunur. Okunan her metin rgmetin/ içinde, dizini resmigazete.json içinde saklanır;
    SBB'de metni resim olan ilanlar şartlarını buradan alır (sart.rg_bagla)."""
    yeni, dizin = [], oku('resmigazete.json', [])
    os.makedirs('rgmetin', exist_ok=True)
    isler = [x for x in rg_listesi() if x[2] not in islenen]
    print('okunacak Resmî Gazete ilanı:', len(isler), flush=True)
    with concurrent.futures.ThreadPoolExecutor(4) as H:
        for (g, kurum, u), ham in zip(isler, H.map(rg_oku, isler)):
            if ham is None: continue
            metin = ' '.join(ham.split()); islenen[u] = g
            tur = tur_bul(metin)
            print('rg', g, len(metin), tur, kurum, flush=True)
            if not tur and 'niversite' not in kurum: continue
            k = hashlib.sha1(u.encode()).hexdigest()[:12]
            open('rgmetin/%s.txt' % k, 'w', encoding='utf8').write(ham)
            dizin = [x for x in dizin if x['u'] != u] + [{'t': g, 'k': kurum, 'u': u, 'm': k, 'r': tur or ''}]
            if not tur: continue
            yeni.append({'tarih': g, 'kaynak': 'Resmî Gazete', 'tur': tur, 'kurum': kurum,
                         'baslik': 'Akademik personel ilanı' if tur == 'akademik' else 'Personel alımı ilanı',
                         'ozet': metin[:300], 'url': u, 'metin': metin_yaz(u, ham), 'kontrol_edildi': False})
    sinir = (BUGUN - datetime.timedelta(days=SAKLA)).isoformat()
    dizin = [x for x in dizin if x['t'] >= sinir]
    for f in os.listdir('rgmetin'):
        if f[:-4] not in {x['m'] for x in dizin}: os.remove('rgmetin/' + f)
    json.dump(dizin, open('resmigazete.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    if len(isler) and time.time() - BASLA > SURE: hatalar.append('Resmî Gazete: süre bitti, kalanlar sonraki çalışmada okunacak')
    return yeni

def osym(islenen):
    sayfa = al('https://www.osym.gov.tr/')
    if not sayfa: return []
    yeni = []
    for m in re.finditer(r'(?is)<a\b[^>]*href="(/[^"]+)"[^>]*>(.*?)</a>', sayfa.decode('utf8', 'replace')):
        yol, b = m[1], duz(m[2])
        k = kucuk(b)
        if len(b) < 30 or not re.search(r'kpss', k) or not re.search(r'tercih|yerleştirme|atama|başvuru', k): continue
        u = 'https://www.osym.gov.tr' + yol
        if u in islenen: continue
        islenen[u] = BUGUN.isoformat()
        yeni.append({'tarih': BUGUN.isoformat(), 'kaynak': 'ÖSYM', 'tur': 'kpss', 'kurum': 'ÖSYM', 'baslik': b,
                     'ozet': '', 'url': u, 'kontrol_edildi': False})
    return yeni

def oku(ad, bos):
    return json.load(open(ad, encoding='utf8')) if os.path.exists(ad) else bos

def main():
    eski = oku('duyurular.json', {'duyurular': []})
    islenen = oku('islenen.json', {})
    yeni = resmi_gazete(islenen) + osym(islenen)
    sinir = (BUGUN - datetime.timedelta(days=SAKLA)).isoformat()
    var = {d['url'] for d in eski['duyurular']}
    yeni = [d for d in yeni if d['url'] not in var]
    tum = sorted([d for d in eski['duyurular'] + yeni if d['tarih'] >= sinir or d.get('bit', '') >= BUGUN.isoformat()], key=lambda d: (d['tarih'], d['kurum']), reverse=True)
    eksik_metinler(tum)
    gizli = eski.get('gizli', [])
    sart.esle(tum, gizli)
    sart.cift_sil(tum, gizli)
    sart.rg_bagla(tum)
    sart.isle(tum)
    sart.rg_tekrar(tum)
    metin_temizle(tum)
    islenen = {k: v for k, v in islenen.items() if v >= sinir}
    if not islenen:
        sys.exit('Hiçbir kaynak okunamadı: ' + '; '.join(hatalar[:5]))
    json.dump({'guncelleme': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ'), 'hatalar': hatalar[:20], 'gizli': gizli, 'osym': _osym.ozet(), 'duyurular': tum},
              open('duyurular.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    json.dump(islenen, open('islenen.json', 'w'), indent=0)
    print(len(yeni), 'yeni,', len(tum), 'toplam,', len(hatalar), 'hata')

if __name__ == '__main__':
    if '--sart' in sys.argv:   # yalnızca yüklenen metinlerden şart çıkar
        d = oku('duyurular.json', {'duyurular': []})
        sart.esle(d['duyurular'], d.setdefault('gizli', []))
        sart.cift_sil(d['duyurular'], d['gizli'])
        sart.rg_bagla(d['duyurular'])
        sart.isle(d['duyurular'])
        sart.rg_tekrar(d['duyurular'])
        d['osym'] = _osym.ozet()
        json.dump(d, open('duyurular.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    else: main()
