"""İlan metninden şartları kurala göre çıkarır (yapay zekâ kullanmaz). Emin olmadığını boş bırakır;
uygulama boş bırakılanı uygun saymaz. Çıktı alanları:
 b: ilanda aranan bölümler {ad: alıntı}   g: 'herhangi bir ... mezunu' kabul eden düzeyler {düzey: alıntı}
 f: İİBF/siyasal fakülte alıntısı          bk: bölüm mü belli olmayan genel sözcükler
 l: bölüm yazmadan 'lise/lisans mezunu' geçiyor (belirsiz)
 k: KPSS {tür: [en düşük, en yüksek taban]}                      o: ilanda geçen özel şartlar   e: ehliyet sınıfları   c: yalnızca bu cinsiyet   dg: doğum tarihi aralığı
 y: [yaş, 'doldurmamis'|'gun', herkes_için_mi]"""
import json, os, re
SURUM = 4
_CEV = str.maketrans('çğışöüâîû', 'cgisouaiu')
def nor(s): return s.replace('İ', 'i').replace('I', 'ı').lower().translate(_CEV)
def _kat():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bolumler.json')
    d = {}
    for a in json.load(open(p, encoding='utf8')): d.setdefault(' '.join(re.sub(r'[^a-z0-9 ]', ' ', nor(a)).split()), a)
    return dict(sorted(d.items(), key=lambda x: -len(x[0])))
KAT = _kat()
_RE = re.compile(r'\b(' + '|'.join(re.escape(k).replace(r'\ ', r'[\s\-/,]*\s?') for k in KAT) + r')(?=\b|l[ie]g|y[ei]|n[ie])')
GENIS = {'Diğer', 'Personel', 'Eğitim', 'Tarih', 'Dil Bilgisi', 'Sosyal Güvenlik', 'İletişim', 'Güvenlik', 'Motor', 'Fotoğraf', 'Edebiyat', 'Çevre', 'Endüstri', 'Makine', 'Haberleşme', 'Bilgisayar', 'Yönetim', 'Sağlık'}  # metinde bölüm dışında da geçen sözcükler: tek başına karar verdirmez
SAY = r'(?<![p\d])(\d{2})(?:[.,]\d+)?\s*(?:\([^)]{0,20}\)\s*)?'

OZEL = {   # ilanın bir yerinde istenen özel şartlar
 'guvenlik': r'guvenlik (?:gorevlisi )?(?:kimlik|sertifika)|5188 sayili',
 'ehliyet': r'surucu (?:belge|sertifika)\S*(?: \S+){0,4} (?:sahip|olmak)',
 'sertifika': r'sertifika(?:si|sina|larina|ya)?(?: \S+){0,3} sahip|ustalik belge|mesleki yeterlilik belge|bilgisayar isletmenligi',
 'deneyim': r'(?:en az|asgari) (?:\S+ ){1,4}yil(?:lik)? (?:\S+ ){0,6}?(?:deneyim|tecrube|calismis)|(?:deneyim|tecrube)(?:li|ye|ye| sahibi| sahip)[^.]{0,30}ol(?:mak|masi)',
 'dil': r'\b(?:yds|yokdil|e ?yds)',
 'boy': r'(?:boy uzunlugu|\d{3} ?cm|1[.,]\d\d ?m)',
}
def cikar(ham, baslik=''):
    t = ' '.join(ham.split())
    n = nor(t)
    if len(n) != len(t): t = n
    if len(re.findall(r'[a-z]{3,}', n)) < 80: return {'v': SURUM, 'bos': 1}
    al = lambda a, b, p=60, q=60: t[max(0, a - p):b + q].strip()
    s = {'v': SURUM, 'b': {}, 'g': {}, 'k': {}}
    for m in _RE.finditer(n):
        sonra = n[m.end():m.end() + 420]
        if not re.search(r'mezun|bolum|program|lisans|dalin', sonra): continue
        if len(m[0].split()) == 1 and not re.search(r'bolum|program|mezun|fakulte|lisans', n[max(0, m.start() - 160):m.start()] + sonra[:160]): continue
        if re.match(r'\s*(fakulte|bakan|mudurlu|baskanl|daire|kurul)', sonra): continue
        k = ' '.join(re.sub(r'[^a-z0-9 ]', ' ', m[1]).split())
        ad = KAT.get(k) or next((v for q, v in KAT.items() if q.replace(' ', '') == k.replace(' ', '')), None)
        if ad in GENIS:
            if ad != 'Diğer' and ad not in s.setdefault('bk', []): s['bk'].append(ad)
        elif ad and ad not in s['b'] and len(s['b']) < 120: s['b'][ad] = al(m.start(), m.end(), 40, 50)
    DZ = {'onlisans': r'on ?lisans', 'lisans': r'(?<!on )(?<!yuksek )\blisans', 'ortaogretim': r'(?:lise|ortaogretim|meslek lise)'}
    for d, r in DZ.items():
        m = re.search(r'herhangi bir\s+(?:\S+\s+){0,3}?' + r + r'\S*(?:\s+\S+){0,5}?\s+mezun', n) or (
            re.search(r'(?:on ?lisans)\S* (?:duzeyinde egitim veren \S+ )?herhangi bir (?:bolum|program)\S*', n) if d == 'onlisans' else
            re.search(r'(?<!on )(?<!yuksek )\blisans (?:duzeyinde egitim veren \S+ )?(?:programlarinin )?herhangi bir (?:bolum|program)\S*', n) if d == 'lisans' else
            re.search(r'(?:lise|ortaogretim)\S*[^.]{0,60}herhangi bir (?:alan|bolum)\S*', n))
        if m: s['g'][d] = al(m.start(), m.end(), 20, 60)
    m = re.search(r'(?:iktisadi ve idari bilimler|siyasal bilgiler)[^.;]{0,160}?fakulte', n)
    if m: s['f'] = al(m.start(), m.end(), 60, 80)
    m = re.search(r'\b(?:lise|ortaogretim|ilkokul|ilkogretim|lisans)(?: veya dengi okul\S*)? mezunu|okuryazar', n)
    if m: s['l'] = al(m.start(), m.end())
    genel = re.search(r'kpss[^.]{0,200}?(?:en az|asgari)\s*' + SAY, n)
    for m in re.finditer(r'(?:kpss|\b)[\s/(\-]*p\s?-?(\d{1,3})\b', n):
        p = int(m[1])
        if not 1 <= p <= 120: continue
        x = n[m.end():m.end() + 190]
        q = re.match(r'\s*\)?\s*(\d{2})\b(?!\s*[./])', x) or re.search(r'(?:en az|asgari)\s*' + SAY, x) or re.search(SAY + r'(?:ve (?:uzeri|daha)|puan(?! tur))', x)
        v = int(q[1]) if q else int(genel[1]) if genel else 0
        if not 40 <= v <= 95: v = 0
        e = s['k'].get('P%d' % p)   # [en düşük, en yüksek] taban: kadrolar arasında değişebilir
        s['k']['P%d' % p] = [v, v] if not e or not e[0] else [min(e[0], v), max(e[1], v)] if v else e
    if 'kpss puani aranmaksizin' in n: s['ks'] = 1
    ys = [(int(m[1]), 'gun' if 'gun' in m[0] else 'doldurmamis', m.start()) for m in re.finditer(r'(\d{2})\s*(?:\([^)]{0,20}\)\s*)?yasin\w*\s+(?:gun almamis|doldurmamis)', n)]
    if ys:
        ust = max(ys)
        kad = re.search(r'zabita|itfaiye|mufettis|uzman yardimci|uzmani yardimci|kontrolor|denetmen|denetci|komiser', nor(baslik))
        once = n[max(0, ust[2] - 1800):ust[2]]
        gnl = max(once.rfind('genel sart'), once.rfind('genel kosul'), once.rfind('basvuru sartlari'))
        ozl = max(once.rfind('ozel sart'), once.rfind('ozel kosul'))
        s['y'] = [ust[0], ust[1], 1 if kad or gnl > ozl or 'tum unvanlar' in once[-120:] else 0]
    m = re.search(r'(\d\d)[./](\d\d)[./](\d{4})\s*(?:-|–|ile|ila)\s*(\d\d)[./](\d\d)[./](\d{4}) tarihleri arasinda dog', n)
    if m: s['dg'] = ['%s-%s-%s' % (m[3], m[2], m[1]), '%s-%s-%s' % (m[6], m[5], m[4])]
    if 'cinsiyet' in n:   # 'erkek adaylar için askerlik' cümleleri sayılmaz
        er = [m for m in re.finditer(r'\berkek\b', n) if 'asker' not in n[max(0, m.start() - 150):m.end() + 150]]
        ka = re.search(r'\b(?:kadin|bayan|kiz)', n)
        if er and not ka: s['c'] = 'erkek'
        elif ka and 'erkek' not in n: s['c'] = 'kadin'
    s['e'] = sorted(set(re.findall(r'\(?\b([a-e][12]?e?)\)?\s*sinifi surucu', n)))
    s['o'] = [a for a, r in OZEL.items() if re.search(r, n)]
    return {a: b for a, b in s.items() if b or a == 'v'}

def isle(duyurular):
    for d in duyurular:
        if not d.get('metin') or (d.get('sart') or {}).get('v') == SURUM: continue
        y = os.path.join('metinler', d['metin'] + '.txt')
        if os.path.exists(y): d['sart'] = cikar(open(y, encoding='utf8').read(), d.get('baslik', '') + ' ' + d.get('ozet', '')[:300])
