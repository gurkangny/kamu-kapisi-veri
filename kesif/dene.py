import urllib.request, os
os.makedirs('kesif/sonuc', exist_ok=True)
for ad, u in [('tg', 'https://t.me/s/kariyerhaberleri'), ('tgrobots', 'https://t.me/robots.txt')]:
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'KamuKapisi/1.0'}), timeout=30)
        open('kesif/sonuc/%s.txt' % ad, 'wb').write(r.read(2000000))
    except Exception as e:
        open('kesif/sonuc/%s.txt' % ad, 'w').write('HATA ' + repr(e))
