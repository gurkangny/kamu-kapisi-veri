import json, os, urllib.request, ssl, datetime
UA = {'User-Agent': 'Mozilla/5.0 (KamuKapisi veri toplayici; github.com/gurkangny/kamu-kapisi-veri)', 'Accept-Language': 'tr'}
d = datetime.date.today()
U = {
 'sbb': 'https://kamuilan.sbb.gov.tr/',
 'kk': 'https://kariyerkapisi.gov.tr/isealim',
 'kk2': 'https://isealimkariyerkapisi.cbiko.gov.tr/',
 'ilangov': 'https://www.ilan.gov.tr/ilan/kategori/8/personel-alimi',
 'rg': 'https://www.resmigazete.gov.tr/',
 'osym': 'https://www.osym.gov.tr/',
}
os.makedirs('kesif/sonuc', exist_ok=True)
oz = {}
for k, u in U.items():
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40)
        b = r.read(400000)
        oz[k] = {'url': u, 'son_url': r.geturl(), 'durum': r.status, 'boyut': len(b), 'tur': r.headers.get('content-type')}
        open('kesif/sonuc/%s.txt' % k, 'wb').write(b)
    except Exception as e:
        oz[k] = {'url': u, 'hata': repr(e)[:300]}
json.dump(oz, open('kesif/sonuc/ozet.json', 'w'), ensure_ascii=False, indent=1)
