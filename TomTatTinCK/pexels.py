# -*- coding: utf-8 -*-
"""Lay anh / clip MIEN PHI tu Pexels (pexels.com/api - lay khoa mien phi) theo chu de tin. Co bo nho dem, khong tai lai.
(Da BO Pixabay vi bi loi - khoa dang Pixabay se bi bo qua.)"""
import os, random, re, subprocess, shutil
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'pexels_cache')
KHOA = ''   # tab gan khoa vao day

# tu khoa tieng Viet trong tin -> cac tu tim tieng Anh
CHU_DE = [
    (r'ngân hàng|tín dụng|lãi suất|NHNN|VCB|ACB|STB|HDB|VPB|TCB|MBB|BID|CTG', ['bank building', 'banking finance', 'money counting']),
    (r'dầu|xăng|PVS|GAS|PLX|năng lượng', ['oil rig', 'oil refinery', 'gas station night']),
    (r'vàng|SJC|kim loại quý', ['gold bars', 'gold jewelry', 'gold coins']),
    (r'bất động sản|nhà ở|dự án|Novaland|VHM|NVL|KDH|xây dựng', ['city construction', 'apartment buildings aerial', 'skyscraper construction']),
    (r'thép|HPG|HSG|quặng', ['steel factory', 'steel mill', 'industrial factory']),
    (r'cà phê|cao su|gạo|nông sản|thủy sản|xuất khẩu', ['coffee beans', 'cargo ship port', 'container port']),
    (r'tỷ giá|USD|đô la|Fed|lãi suất Mỹ', ['us dollar bills', 'currency exchange', 'federal reserve']),
    (r'khối ngoại|quỹ ngoại|nước ngoài|FTSE|MSCI|nâng hạng', ['stock market trading', 'trader screens', 'wall street']),
    (r'công nghệ|FPT|AI|chip|bán dẫn|Nvidia', ['technology data center', 'computer chip', 'coding screen']),
    (r'bán lẻ|MWG|PNJ|tiêu dùng|siêu thị', ['shopping mall', 'supermarket shopping', 'retail store']),
    (r'chứng khoán|VN-?Index|cổ phiếu|thị trường|phiên', ['stock market chart', 'stock exchange screen', 'trading candlestick', 'city skyline night']),
]
MAC_DINH = ['stock market chart', 'city skyline night', 'business district', 'financial data screen', 'trader screens']

def tu_khoa(b, n=3):
    txt = ' '.join([b.get('tieude', ''), b.get('sapo', '')] + list(b.get('doan', []))[:5])
    q = []
    for mau, ds in CHU_DE:
        if re.search(mau, txt, re.I): q += ds
    q = list(dict.fromkeys(q)) or MAC_DINH[:]
    random.shuffle(q)
    return (q + random.sample(MAC_DINH, len(MAC_DINH)))[:n]

def _get(path, params):
    for goc in ('https://api.pexels.com/v1/', 'https://api.pexels.com/'):
        r = requests.get(goc + path, params=params, headers={'Authorization': KHOA}, timeout=20)
        if r.status_code == 404: continue
        r.raise_for_status(); return r.json()
    raise RuntimeError('Pexels API không trả lời')

def _tai(url, p):
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True)
        with requests.get(url, stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(p + '.tmp', 'wb') as f:
                for c in r.iter_content(1 << 16): f.write(c)
        os.replace(p + '.tmp', p)
    return p

def la_pixabay(k=None): return bool(re.match(r'^\d+-[0-9a-f]{16,}$', ((KHOA if k is None else k) or '').strip()))   # khoa Pixabay dang 12345678-abc123...

def khoa_hop_le(k):
    """Tra ve khoa Pexels dung duoc; khoa Pixabay (da bo) -> ''."""
    k = (k or '').strip()
    return '' if la_pixabay(k) else k

def tim_anh(q):
    if not KHOA or la_pixabay(): return ''
    ds = _get('search', {'query': q, 'orientation': 'portrait', 'per_page': 20}).get('photos') or []
    if not ds: return ''
    a = random.choice(ds[:15]); url = a['src'].get('large2x') or a['src'].get('portrait') or a['src']['original']
    return _tai(url, os.path.join(CACHE, f"anh_{a['id']}.jpg"))

def tim_clip(q, toi_thieu=6):
    if not KHOA or la_pixabay(): return ''
    ds = _get('videos/search', {'query': q, 'orientation': 'portrait', 'per_page': 20, 'size': 'medium'}).get('videos') or []
    ds = [v for v in ds if v.get('duration', 0) >= toi_thieu] or ds
    if not ds: return ''
    v = random.choice(ds[:15])
    tep = [f for f in v.get('video_files', []) if f.get('file_type') == 'video/mp4' and (f.get('height') or 0) >= (f.get('width') or 1)]
    tep = sorted(tep, key=lambda f: abs((f.get('height') or 0) - 1920))   # gan 1080x1920 nhat
    if not tep: return ''
    return _tai(tep[0]['link'], os.path.join(CACHE, f"clip_{v['id']}_{tep[0].get('height')}.mp4"))

def anh_theo_tin(b):
    for q in tu_khoa(b, 3):
        try:
            p = tim_anh(q)
            if p: return p
        except Exception as e: print('Pexels ảnh lỗi:', e)
    return ''

def clip_theo_tin(b, so):
    out = []
    for q in tu_khoa(b, so + 2):
        if len(out) >= so: break
        try:
            p = tim_clip(q)
            if p and p not in out: out.append(p)
        except Exception as e: print('Pexels clip lỗi:', e)
    return out

class DocClip:
    """Doc tung khung hinh 1080x1920 tu clip (cat vua khung, lap lai neu clip ngan)."""
    def __init__(self, p, W=1080, H=1920, fps=30, bd=0.0):
        self.n = W * H * 3; self.W, self.H = W, H
        self.pr = subprocess.Popen([__import__('ffmpeg_tim').ffmpeg(), '-loglevel', 'error', '-stream_loop', '-1'] + (['-ss', f'{float(bd):.2f}'] if bd else []) + ['-i', p, '-an',
                                    '-vf', f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps}',
                                    '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    def khung(self):
        from PIL import Image
        b = self.pr.stdout.read(self.n)
        return Image.frombytes('RGB', (self.W, self.H), b) if len(b) == self.n else None
    def dong(self):
        try: self.pr.kill()
        except Exception: pass
