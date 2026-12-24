import json, os, urllib.request, ssl, datetime
UA = {'User-Agent': 'Mozilla/5.0 (KamuKapisi veri toplayici; github.com/gurkangny/kamu-kapisi-veri)', 'Accept-Language': 'tr'}
d = datetime.date.today()
U = {
 'kkjs': 'https://kariyerkapisi.gov.tr/js/Index/Main.dit3odhcc9.js',
 'ilanjs': 'https://www.ilan.gov.tr/main-es2015.cbf38031e623f595be7a.js',
 'rg4': 'https://www.resmigazete.gov.tr/ilanlar/eskiilanlar/2026/12/20261224-4.htm',
}
os.makedirs('kesif/sonuc', exist_ok=True)
oz = {}
for k, u in U.items():
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40)
        b = r.read(6000000)
        oz[k] = {'url': u, 'son_url': r.geturl(), 'durum': r.status, 'boyut': len(b), 'tur': r.headers.get('content-type')}
        open('kesif/sonuc/%s.txt' % k, 'wb').write(b)
    except Exception as e:
        oz[k] = {'url': u, 'hata': repr(e)[:300]}
json.dump(oz, open('kesif/sonuc/ozet.json', 'w'), ensure_ascii=False, indent=1)
