import json, os, urllib.request, ssl, datetime
UA = {'User-Agent': 'Mozilla/5.0 (KamuKapisi veri toplayici; github.com/gurkangny/kamu-kapisi-veri)', 'Accept-Language': 'tr'}
d = datetime.date.today()
U = {'robots': 'https://api.kariyerkapisi.gov.tr/robots.txt'}
P = {'kkapi': ('https://api.kariyerkapisi.gov.tr/api/ilan/GetIseAlimPage', {'krM_ID': 0, 'searchText': '', 'il': '0', 'ilanTuru': '0'})}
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
