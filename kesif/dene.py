import json, os, urllib.request, subprocess, time
os.makedirs('kesif/metin', exist_ok=True)
L = [d for d in json.load(open('kesif/liste.json'))['duyurular'] if d['tur'] == 'personel']
for d in L:
    ad = d['url'].rsplit('/', 1)[1][:-4]
    try:
        b = urllib.request.urlopen(urllib.request.Request(d['url'], headers={'User-Agent': 'KamuKapisi/1.0'}), timeout=30).read()
        open('/tmp/a.pdf', 'wb').write(b)
        subprocess.run(['pdftotext', '-layout', '/tmp/a.pdf', 'kesif/metin/%s.txt' % ad], check=True)
    except Exception as e:
        print(ad, e)
    time.sleep(1)
