# -*- coding: utf-8 -*-
"""Cat anh thong minh: tim mat nguoi (OpenCV) de khong cat mat; khong dat duoc thi dat ca anh + nen mo."""
import os, subprocess, sys
from PIL import Image, ImageFilter

_CV = None          # module cv2 (None = chua thu, False = khong co)
_CACHE = {}         # id anh -> danh sach mat

def _cv():
    global _CV
    if _CV is None:
        try:
            import cv2; _CV = cv2
        except ImportError:
            try:   # tu cai 1 lan (ban gon, khong giao dien)
                subprocess.run([sys.executable, '-m', 'pip', 'install', 'opencv-python-headless'], capture_output=True,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), timeout=300)
                import importlib; importlib.invalidate_caches(); import cv2; _CV = cv2
            except Exception: _CV = False
    return _CV

def tim_mat(a):
    """Tra ve [(x, y, w, h)] cac khuon mat (toa do anh goc). Khong co OpenCV -> []."""
    k = (a.size, a.tobytes()[:2048])
    if k in _CACHE: return _CACHE[k]
    cv2 = _cv(); out = []
    if cv2:
        try:
            import numpy as np
            r = min(1.0, 900 / max(a.size)); nho = a.convert('L').resize((max(1, int(a.width * r)), max(1, int(a.height * r))))
            g = np.array(nho)
            for ten in ('haarcascade_frontalface_default.xml', 'haarcascade_profileface.xml'):
                cc = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, ten))
                for (x, y, w, h) in cc.detectMultiScale(g, scaleFactor=1.1, minNeighbors=6, minSize=(int(24), int(24))):
                    out.append((x / r, y / r, w / r, h / r))
                if out: break
            # bo mat qua nho (nguoi o xa) so voi mat lon nhat
            if out:
                lon = max(w for _, _, w, _ in out); out = [m for m in out if m[2] >= lon * 0.35]
        except Exception: out = []
    _CACHE[k] = out
    return out

def cat(a, W, H, vi_tri_y=0.35, cho_phep_dat=True):
    """Cat anh a vua khung W x H.
    - Co mat: khung chua tron cac mat, tam mat dat o khoang vi_tri_y chieu cao khung.
    - Mat dan rong qua khong cat vua -> dat ca anh theo be ngang + nen mo (neu cho_phep_dat).
    - Khong co mat: cat lech len tren."""
    a = a.convert('RGB')
    r = max(W / a.width, H / a.height); cw, ch = W / r, H / r          # kich thuoc khung cat tren anh goc
    mat = tim_mat(a)
    if mat:
        x0 = min(x for x, _, _, _ in mat); y0 = min(y for _, y, _, _ in mat)
        x1 = max(x + w for x, _, w, _ in mat); y1 = max(y + h for _, y, _, h in mat)
        # noi rong them toc + vai cho khong sat mat
        pw, ph = (x1 - x0) * 0.25 + 10, (y1 - y0) * 0.45 + 10
        x0, x1, y0, y1 = x0 - pw, x1 + pw, y0 - ph, y1 + ph * 0.6
        if (x1 - x0 > cw or y1 - y0 > ch) and cho_phep_dat:
            return dat_ca_anh(a, W, H)
        cx = (x0 + x1) / 2; cy = (y0 + y1) / 2
        left = min(max(cx - cw / 2, 0), a.width - cw)
        top = min(max(cy - ch * vi_tri_y, 0), a.height - ch)
        left = min(max(left, x1 - cw), x0) if x1 - x0 <= cw else left    # dam bao mat trong khung
        left = min(max(left, 0), a.width - cw)
        top = min(max(top, y1 - ch), y0) if y1 - y0 <= ch else top
        top = min(max(top, 0), a.height - ch)
    else:
        left = (a.width - cw) / 2; top = (a.height - ch) * 0.3           # lech len tren
    return a.crop((int(left), int(top), int(left + cw), int(top + ch))).resize((W, H), Image.LANCZOS)

def dat_ca_anh(a, W, H, y=0):
    """Giu nguyen ca anh (theo be ngang) o phia tren, phan con lai la chinh anh do lam mo."""
    nen = a.resize((int(a.width * max(W / a.width, H / a.height)) + 1, int(a.height * max(W / a.width, H / a.height)) + 1))
    nen = nen.crop(((nen.width - W) // 2, (nen.height - H) // 2, (nen.width - W) // 2 + W, (nen.height - H) // 2 + H)).filter(ImageFilter.GaussianBlur(30))
    r = W / a.width; anh = a.resize((W, max(1, int(a.height * r))), Image.LANCZOS)
    if anh.height > H: anh = anh.crop((0, 0, W, H))
    nen.paste(anh, (0, y)); return nen
