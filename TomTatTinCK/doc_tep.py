# -*- coding: utf-8 -*-
"""Doc file Word (.docx), PDF, TXT/MD thanh 'bai bao' de tool phan tich nhu link web:
   tieu de, sapo, cac doan van + anh trong file (anh trong Word / anh nhung trong PDF)."""
import os, re, io, sys, zipfile, hashlib, subprocess, html as H

HERE = os.path.dirname(os.path.abspath(__file__))
KHO = os.path.join(HERE, 'anh_bai_dang', 'anh_trong_file')
DUOI = ('.docx', '.pdf', '.txt', '.md')


def la_file(u):
    u = (u or '').strip()
    if u.lower().startswith('file:'): u = re.sub(r'^file:/*', '', u)
    return u if (os.path.isfile(u) and u.lower().endswith(DUOI)) else ''


def _luu_anh(du_lieu, ten, ds, chu_thich=''):
    from PIL import Image
    try:
        im = Image.open(io.BytesIO(du_lieu)).convert('RGB')
        if im.width < 300 or im.height < 180: return             # icon, logo nho
        os.makedirs(KHO, exist_ok=True)
        p = os.path.join(KHO, hashlib.md5(du_lieu[:4096] + ten.encode()).hexdigest()[:16] + '.jpg')
        if not os.path.exists(p): im.save(p, quality=92)
        if all(x['url'] != p for x in ds): ds.append({'url': p, 'chu_thich': chu_thich})
    except Exception: pass


# ---------------- WORD ----------------
def doc_word(p):
    z = zipfile.ZipFile(p)
    x = z.read('word/document.xml').decode('utf-8', 'ignore')
    doan, tieu = [], ''
    for para in re.findall(r'<w:p[ >].*?</w:p>', x, re.S):
        t = H.unescape(''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', para))).strip()
        if not t: continue
        kieu = re.search(r'<w:pStyle w:val="([^"]+)"', para)
        if not tieu and kieu and re.search(r'Title|Heading1|TieuDe|Tiu', kieu.group(1), re.I): tieu = t; continue
        doan.append(t)
    anh = []
    for ten in sorted(z.namelist()):
        if ten.startswith('word/media/') and ten.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp')):
            _luu_anh(z.read(ten), p + ten, anh, 'ảnh trong file Word')
    return tieu, doan, anh


# ---------------- PDF ----------------
def _pypdf():
    try:
        import pypdf; return pypdf
    except ImportError:
        exe = sys.executable.replace('pythonw.exe', 'python.exe')
        subprocess.run([exe, '-m', 'pip', 'install', '-q', 'pypdf'], capture_output=True,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        import importlib; importlib.invalidate_caches()
        import pypdf; return pypdf


def _gop_dong(dong):
    """PDF bi ngat dong giua cau -> noi lai thanh doan van."""
    doan, cur = [], ''
    for d in dong:
        d = d.strip()
        if not d:
            if cur: doan.append(cur); cur = ''
            continue
        bat_dau_moi = re.match(r'^([•▪●\-–+*]|\d+[.)]\s|[A-ZĐ][A-ZĐ\s]{6,}$)', d)
        cur_tieu_de = cur and len(cur) < 120 and cur.upper() == cur and re.search(r'[A-ZĐ]', cur)
        if cur and (re.search(r'[.!?:;…"”]$', cur) and (d[:1].isupper() or bat_dau_moi) or bat_dau_moi or cur_tieu_de):
            doan.append(cur); cur = d
        else:
            cur = (cur[:-1] + d) if cur.endswith('-') and d[:1].islower() else (cur + ' ' + d).strip()
    if cur: doan.append(cur)
    return doan


def doc_pdf(p, log=print):
    pypdf = _pypdf()
    r = pypdf.PdfReader(p)
    trang = []
    for pg in r.pages[:40]:
        try: trang.append((pg.extract_text() or '').split('\n'))
        except Exception: trang.append([])
    # bo dong lap lai o nhieu trang (header/footer, so trang)
    from collections import Counter
    dem = Counter(d.strip() for t in trang for d in set(t) if d.strip())
    lap = {d for d, n in dem.items() if len(trang) >= 2 and n >= max(2, len(trang) * 0.5) and len(d) < 100}   # header/footer lap moi trang
    dong = []
    for t in trang:
        dong += [d for d in t if d.strip() not in lap and not re.fullmatch(r'\s*(Trang\s*)?\d+(\s*/\s*\d+)?\s*', d, re.I)] + ['']
    doan = [d for d in _gop_dong(dong) if len(d) > 2]
    tieu = ''
    meta = (r.metadata or {}) if hasattr(r, 'metadata') else {}
    try: tieu = (meta.get('/Title') or '').strip()
    except Exception: tieu = ''
    if re.search(r'^(untitled|document|microsoft word|tài liệu|presentation)|\.(docx?|pdf)$', tieu, re.I) or len(tieu) < 6: tieu = ''
    anh = []
    for i, pg in enumerate(r.pages[:20]):
        try:
            for im in pg.images: _luu_anh(im.data, f'{p}{i}{im.name}', anh, f'ảnh trang {i + 1}')
        except Exception: pass
        if len(anh) >= 12: break
    return tieu, doan, anh


# ---------------- PDF KHO DOC -> GEMINI DOC HO ----------------
def chu_hong(doan):
    """Chu lay tu PDF bi loi font (ky tu la, (cid:..)) hoac qua it -> True."""
    t = ' '.join(doan)
    if len(t) < 600: return True
    if '(cid:' in t: return True
    la = sum(1 for ch in t if not (ch.isalnum() or ch.isspace() or ch in '.,;:!?%()[]/-–+*&"\'“”‘’…•=<>#@$€'))
    return la / max(1, len(t)) > 0.12


def doc_pdf_gemini(p, key, log=print):
    """Gui ca file PDF cho Gemini doc (doc duoc ca ban scan, bang bieu, font loi). Tra ve (tieu_de, doan[])."""
    import base64, json, requests
    import tt_core as D
    du = open(p, 'rb').read()
    if len(du) > 18 * 1024 * 1024: raise RuntimeError('PDF lớn hơn 18MB – Gemini không nhận qua cách này')
    prompt = """Đọc toàn bộ tài liệu PDF đính kèm (báo cáo tài chính / phân tích chứng khoán / tin tức). Trích xuất NỘI DUNG CHÍNH bằng tiếng Việt
(nếu tài liệu tiếng Anh thì dịch sang tiếng Việt), giữ ĐÚNG mọi con số, tên, ngày tháng. Bảng số liệu thì chuyển thành câu nêu các số quan trọng
(kỳ này, cùng kỳ, % thay đổi). Bỏ phần miễn trừ trách nhiệm, thông tin liên hệ, mục lục.
Trả về đúng JSON: {"tieu_de": "tiêu đề tài liệu", "doan": ["đoạn 1 (2-4 câu)", "đoạn 2", "... tối đa 30 đoạn, theo thứ tự tài liệu"]}"""
    loi = []
    for m in D._gemini_models(key):
        try:
            r = requests.post(f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent', headers={'x-goog-api-key': key}, timeout=(15, 180),
                              json={'contents': [{'parts': [{'inline_data': {'mime_type': 'application/pdf', 'data': base64.b64encode(du).decode()}}, {'text': prompt}]}],
                                    'generationConfig': {'temperature': 0.1, 'maxOutputTokens': 8000, 'responseMimeType': 'application/json'}})
            if r.status_code in (404, 429, 500, 503): loi.append(f'{m}: {r.status_code}'); continue
            if r.status_code >= 300: raise RuntimeError(r.text[:200])
            t = ''.join(x.get('text', '') for c in r.json().get('candidates', []) for x in c.get('content', {}).get('parts', []))
            j = json.loads(t[t.find('{'): t.rfind('}') + 1])
            doan = [str(x).strip() for x in (j.get('doan') or []) if str(x).strip()]
            if doan: return (j.get('tieu_de') or '').strip(), doan
            loi.append(f'{m}: rỗng')
        except Exception as e: loi.append(f'{m}: {str(e)[:80]}')
    raise RuntimeError(' | '.join(loi))


# ---------------- CHUNG ----------------
def doc_file(path, log=print, key=''):
    p = la_file(path) or path
    ten = os.path.basename(p); duoi = p.lower().rsplit('.', 1)[-1]
    log(f'📄 Đọc file {ten}…')
    if duoi == 'docx': tieu, doan, anh = doc_word(p)
    elif duoi == 'pdf':
        try: tieu, doan, anh = doc_pdf(p, log)
        except Exception as e: log(f'Đọc chữ PDF lỗi ({str(e)[:80]})'); tieu, doan, anh = '', [], []
        if chu_hong(doan):
            if key:
                log('🤖 PDF khó đọc (bản scan / lỗi font / ít chữ) → nhờ Gemini đọc cả file…')
                try:
                    t2, d2 = doc_pdf_gemini(p, key, log); tieu, doan = (t2 or tieu), d2
                    log(f'✓ Gemini đọc được {len(d2)} đoạn')
                except Exception as e: log(f'✗ Gemini đọc PDF lỗi: {str(e)[:150]}')
            else: log('⚠ PDF khó đọc – dán khóa Gemini ở tab Cài đặt để Gemini đọc hộ.')
    else:
        txt = open(p, encoding='utf-8', errors='ignore').read()
        doan = [x.strip() for x in re.split(r'\n\s*\n', txt) if x.strip()]
        if len(doan) <= 1: doan = [x.strip() for x in txt.split('\n') if x.strip()]
        tieu, anh = '', []
    doan = list(dict.fromkeys(' '.join(x.split()) for x in doan if x.strip()))   # bo doan trung
    if not tieu and doan and len(doan[0]) <= 200: tieu = doan.pop(0).rstrip('.')
    if not tieu and doan:   # khong co tieu de -> cau dau cua doan dau
        c0 = re.split(r'(?<=[.!?])\s+', doan[0])[0]; tieu = c0 if len(c0) <= 160 else c0[:150].rsplit(' ', 1)[0] + '…'
    if not tieu: tieu = os.path.splitext(ten)[0].replace('_', ' ')
    sapo = doan.pop(0) if doan and len(doan[0]) > 60 else ''
    log(f'Đọc được {len(doan)} đoạn ({sum(len(d) for d in doan)} ký tự)' + (f', {len(anh)} ảnh trong file' if anh else ''))
    return {'url': p, 'tieude': ' '.join(tieu.split()), 'sapo': sapo, 'doan': doan, 'anh': anh[0]['url'] if anh else '',
            'nguon': 'tài liệu ' + ten, 'anh_ds': anh, 'la_file': True}
