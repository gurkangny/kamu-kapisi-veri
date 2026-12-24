import json, os, urllib.request, ssl, datetime
UA = {'User-Agent': 'Mozilla/5.0 (KamuKapisi veri toplayici; github.com/gurkangny/kamu-kapisi-veri)', 'Accept-Language': 'tr'}
d = datetime.date.today()
U = {
 'infra': 'https://kariyerkapisi.gov.tr/js/Infrastructure.ncmia0gyd4.js',
 'kk': 'https://kariyerkapisi.gov.tr/isealim',
}
P = {}
for n, t in [('ilan_a', {'txv': [9]}), ('ilan_b', {'aci': [3]}), ('ilan_c', {})]:
    P[n] = ('https://www.ilan.gov.tr/api/api/services/app/Ad/AdsByFilter', {'keys': t, 'skipCount': 0, 'maxResultCount': 12})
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
for k, (u, g) in P.items():
    try:
        h = dict(UA); h['Content-Type'] = 'application/json'
        r = urllib.request.urlopen(urllib.request.Request(u, data=json.dumps(g).encode(), headers=h), timeout=40)
        b = r.read(6000000); oz[k] = {'durum': r.status, 'boyut': len(b)}
        open('kesif/sonuc/%s.txt' % k, 'wb').write(b)
    except Exception as e:
        oz[k] = {'hata': repr(e)[:300]}
json.dump(oz, open('kesif/sonuc/ozet.json', 'w'), ensure_ascii=False, indent=1)
