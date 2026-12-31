"""Resim olarak yayımlanan (taranmış) ilanları okur. Çizgili tablolar hücre hücre okunup sekmeyle ayrılır."""
import glob, os, re, subprocess, tempfile

def _yazi(img, psm):
    import cv2
    img = cv2.copyMakeBorder(img, 12, 12, 12, 12, cv2.BORDER_CONSTANT, value=255)
    ok, b = cv2.imencode('.png', img)
    r = subprocess.run(['tesseract', '-', '-', '-l', 'tur', '--psm', str(psm), '--dpi', '300'], input=b.tobytes(), capture_output=True, timeout=120, env=dict(os.environ, OMP_THREAD_LIMIT='1'))
    return r.stdout.decode('utf8', 'replace').replace('\x0c', '').strip()

def _tablolar(g):
    """Sayfadaki çizgili tablolar: [(x, y, w, h, [satırlar: [hücre kutuları]])]"""
    import cv2
    b = cv2.threshold(g, 160, 255, cv2.THRESH_BINARY_INV)[1]
    H, W = g.shape
    y = cv2.morphologyEx(b, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (W // 22, 1)))
    d = cv2.morphologyEx(b, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, H // 70)))
    m = cv2.dilate(cv2.bitwise_or(y, d), cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5)))
    T = []
    for c in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        x, yy, w, h = cv2.boundingRect(c)
        if w < W * 0.25 or h < 60: continue
        ic = cv2.bitwise_not(m[yy:yy + h, x:x + w])
        kutu = []
        for c2 in cv2.findContours(ic, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)[0]:
            a, e, p, q = cv2.boundingRect(c2)
            if p > 25 and q > 22 and not (p > w * 0.98 and q > h * 0.98): kutu.append((a, e, p, q))
        if len(kutu) < 4: continue
        kutu.sort(key=lambda k: (k[1], k[0])); satir = []
        for k in kutu:
            for s in satir:
                if abs(s[0][1] - k[1]) < 14: s.append(k); break
            else: satir.append([k])
        T.append((x, yy, w, h, [sorted(s) for s in satir]))
    return T

def oku(veri, en_cok=12):
    """PDF baytlarından metin"""
    import cv2
    cik = []
    with tempfile.TemporaryDirectory() as K:
        open(K + '/a.pdf', 'wb').write(veri)
        subprocess.run(['pdftoppm', '-r', '300', '-gray', '-l', str(en_cok), K + '/a.pdf', K + '/s'], timeout=180, check=True)
        for f in sorted(glob.glob(K + '/s*.pgm')):
            g = cv2.imread(f, 0); par = []; kalan = g.copy()
            for x, y, w, h, S in _tablolar(g):
                L = ['\t'.join(' '.join(_yazi(g[y + e + 3:y + e + q - 3, x + a + 3:x + a + p - 3], 6).split('\n')) for a, e, p, q in s) for s in S]
                par.append((y, '\n'.join(re.sub(r' +', ' ', l) for l in L))); kalan[max(0, y - 3):y + h + 3, max(0, x - 3):x + w + 3] = 255
            once = 0
            for y, t in sorted(par) + [(g.shape[0], None)]:
                p = kalan[once:y]
                if p.shape[0] > 40 and (p < 128).sum() > 200: cik.append(_yazi(p, 6))
                if t: cik.append(t)
                once = y
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(cik))

def bozuk(metin):
    """Harfleri yanlış kodlanmış belge: uzun görünür ama içinde Türkçe sözcük yoktur."""
    n = len(re.sub(r'\s', '', metin))
    return n >= 700 and len(re.findall(r'(?i)\b(?:ve|ile|olarak|olmak|için|başvuru|ilan|üniversite\w*|en az)\b', metin)) < n / 1500 + 3

def az_yazi(metin): return len(re.sub(r'\s', '', metin)) < 700 or bozuk(metin)
