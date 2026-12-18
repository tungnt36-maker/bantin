# -*- coding: utf-8 -*-
"""Chon anh cho tung canh video (MIEN PHI):
  1. Tai het anh trong bai bao (anh minh hoa, bieu do, bang so lieu) + anh dai dien.
  2. Gemini (khoa mien phi) NHIN cac anh + doc tung cau -> chon anh hop nhat cho moi canh,
     chi vung can phong to (con so trong bang/bieu do), va goi y tu khoa tim anh Pexels cho canh thieu anh.
  3. Thieu anh -> lay anh Pexels (khoa mien phi) theo tu khoa. Khong co Gemini -> xep anh theo thu tu bai.
Tra ve list theo canh: {'p': duong_dan_anh, 'vung': [x0,y0,x1,y1] | None}"""
import os, io, re, json, base64, hashlib, time, random
import requests
import khoa_ai  # nhieu khoa Gemini, tu doi khoa khi het luot
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
KHO = os.path.join(HERE, 'anh_bai_dang', 'anh_trong_bai')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'


def tai_anh_bai(b, log=print, toi_da=12):
    """Tai anh trong bai -> [{'p', 'chu_thich', 'w', 'h'}]. Bo anh nho / qua dai / trung nhau."""
    os.makedirs(KHO, exist_ok=True)
    ds = list(b.get('anh_ds') or [])
    if not ds and b.get('anh'): ds = [{'url': b['anh'], 'chu_thich': 'ảnh đại diện bài'}]
    out, dau = [], set()
    bo = set(b.get('anh_bo') or ())        # anh may da bo tick trong thu vien anh -> khong dung
    for a in ds:
        if len(out) >= toi_da: break
        url = a.get('url', '')
        p = os.path.join(KHO, hashlib.md5(url.encode()).hexdigest()[:16] + '.jpg')
        if os.path.isfile(url): p = url        # anh lay tu file Word/PDF (da luu tren may)
        if p in bo: continue
        try:
            if not os.path.exists(p):
                r = requests.get(url, headers={'User-Agent': UA, 'Referer': b.get('url', '')}, timeout=20)
                r.raise_for_status()
                im = Image.open(io.BytesIO(r.content)).convert('RGB')
                im.save(p, quality=92)
            im = Image.open(p)
            w, h = im.size
            if w < 320 or h < 200 or w / h > 4 or h / w > 3: continue         # icon, banner dai, anh qua nho
            vt = hashlib.md5(im.convert('L').resize((16, 16)).tobytes()).hexdigest()   # trung anh (cung anh khac co)
            if vt in dau: continue
            dau.add(vt); out.append({'p': p, 'chu_thich': a.get('chu_thich', ''), 'w': w, 'h': h, **({'nguon': 'ảnh mạng'} if a.get('nguon_anh') else {})})
        except Exception as e:
            log(f'  bỏ 1 ảnh không tải được ({str(e)[:50]})')
    return out


def _b64(p, canh=640):
    im = Image.open(p).convert('RGB'); im.thumbnail((canh, canh))
    bio = io.BytesIO(); im.save(bio, 'JPEG', quality=80)
    return base64.b64encode(bio.getvalue()).decode()


def gemini_chon(kb, anh, key, log=print):
    """Gui cau + anh cho Gemini. Tra ve list canh: {'anh': i|-1, 'vung': [..]|None, 'tu_khoa': '...'}"""
    import tt_core as D
    cau = '\n'.join(f'Cảnh {i}: {c.get("doc") or c.get("chu") or ""}' for i, c in enumerate(kb))
    mo_ta = '\n'.join(f'Ảnh {i}: {a["w"]}x{a["h"]}, chú thích: {a["chu_thich"] or "(không có)"}' for i, a in enumerate(anh))
    prompt = f"""Bạn là biên tập viên dựng video tin tức chứng khoán dạng dọc (Reels/TikTok).
Video có {len(kb)} cảnh, mỗi cảnh là 1 câu đọc:
{cau}

Có {len(anh)} ảnh lấy từ bài báo (xem các ảnh đính kèm theo đúng thứ tự):
{mo_ta}

Nhiệm vụ: chọn ảnh cho TỪNG cảnh, sắp xếp sao cho mạch hình ăn khớp mạch bài phân tích.
- Ảnh có chú thích "ẢNH NGƯỜI DÙNG TỰ THÊM" là ảnh chủ trang đã chọn: PHẢI dùng mỗi ảnh này ít nhất 1 lần, đặt vào cảnh hợp nội dung nhất.
- Cảnh 0 (mở đầu): ảnh nổi bật, đúng chủ thể chính của tin (công ty / người / dự án được nhắc trong tiêu đề).
- Chọn ảnh khớp nội dung câu nhất: câu nói về kết quả kinh doanh/số liệu -> ảnh bảng, biểu đồ có số đó; câu về giá cổ phiếu -> biểu đồ giá/bảng điện; câu về con người -> ảnh người đó; câu chung -> ảnh minh họa.
- Hạn chế dùng 1 ảnh cho 2 cảnh liền nhau; KHÔNG chọn ảnh quảng cáo, logo, ảnh không liên quan.
- Nếu không có ảnh hợp: "anh": -1.
- Nếu ảnh là bảng/biểu đồ/infographic và câu nhắc con số cụ thể có trong ảnh: "vung" = [x0,y0,x1,y1] (tỉ lệ 0-1 theo chiều rộng/cao ảnh) bao vùng chứa con số đó, đủ rộng để đọc được (tối thiểu 35% mỗi chiều); không thì null.
- Mọi cảnh đều ghi "tu_khoa": 2-4 từ TIẾNG ANH để tìm ảnh stock minh họa câu đó (vd "stock market screen", "office workers", "oil refinery").
Trả về đúng JSON: {{"canh": [{{"anh": 0, "vung": null, "tu_khoa": "..."}}]}} với đúng {len(kb)} phần tử."""
    parts = [{'text': prompt}] + [{'inline_data': {'mime_type': 'image/jpeg', 'data': _b64(a['p'])}} for a in anh]
    loi = []
    import time as _t
    for m in [x for x in D._gemini_models(key) if 'lite' not in x][:2] or D._gemini_models(key):   # ban manh nhin anh chuan hon
        try:
            t0 = _t.time()
            gc = {'temperature': 0.2, 'maxOutputTokens': 6000, 'responseMimeType': 'application/json', 'thinkingConfig': D._nghi_it(m)}
            goi = lambda: requests.post(f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent', headers={'x-goog-api-key': key}, timeout=(10, 100),
                                        json={'contents': [{'parts': parts}], 'generationConfig': gc})
            r = D._goi_co_nhip(goi, m, log)
            if r.status_code == 400 and 'thinking' in r.text.lower(): gc.pop('thinkingConfig', None); r = D._goi_co_nhip(goi, m, log)
            log(f'  ⏱ {m} xem {len(anh)} ảnh: {_t.time() - t0:.0f}s')
            if r.status_code in (401, 403): raise RuntimeError(f'khóa Gemini bị từ chối ({r.status_code})')
            if r.status_code in (404, 429, 500, 503): loi.append(f'{m}: {r.status_code}'); continue
            r.raise_for_status()
            t = ''.join(p.get('text', '') for c in r.json().get('candidates', []) for p in c.get('content', {}).get('parts', []))
            ds = json.loads(t[t.find('{'): t.rfind('}') + 1]).get('canh') or []
            return ds
        except RuntimeError: raise
        except Exception as e: loi.append(f'{m}: {str(e)[:70]}')
    raise RuntimeError(' | '.join(loi) or 'Gemini không trả lời')


def _vung_ok(v):
    try:
        x0, y0, x1, y1 = [float(t) for t in v]
        if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1): return None
        # mo rong toi thieu 40% moi chieu de doc duoc
        def rong(a, b_):
            if b_ - a < 0.4: c = (a + b_) / 2; a, b_ = max(0, c - 0.2), min(1, c + 0.2)
            return a, b_
        x0, x1 = rong(x0, x1); y0, y1 = rong(y0, y1)
        return [x0, y0, x1, y1]
    except Exception: return None


SO = re.compile(r'(?:gần|khoảng|hơn|trên|dưới|gấp|đạt|tăng|giảm|lên|xuống)?\s*[+\-–]?\d[\d.,]*\s*(?:%|tỷ đồng|nghìn tỷ|triệu đồng|tỷ USD|triệu USD|tỷ|triệu|nghìn|điểm|USD|đồng|lần|cổ phiếu|cp)', re.I)

def ve_the_so(cau, mau='Xanh navy', thu_muc=KHO):
    """Canh khong co anh hop -> tu ve THE SO LIEU: con so lon mau vang + dong mo ta ngan (dep, dung noi dung, khong lac de)."""
    import tt_core as D
    from PIL import ImageDraw
    m = SO.search(cau or '')
    if not m: return ''
    so = m.group(0).strip(); tu_dau = ''
    mm = re.match(r'(gần|khoảng|hơn|trên|dưới|gấp|đạt|tăng|giảm|lên|xuống)\s+', so, re.I)
    if mm: tu_dau = mm.group(1); so = so[mm.end():]       # "gan 1.878 ty dong" -> so "1.878 ty dong", nhan "... dat gan"
    truoc = (cau[:m.start()].strip(' ,.:;–-') + ' ' + tu_dau).strip()
    sau = cau[m.end():].strip(' ,.:;–-')
    if len(truoc.split()) >= 2: nhan = truoc if len(truoc) <= 62 else '… ' + ' '.join(truoc.split()[-9:])   # du 2 dong thi giu tron cau (khong mat chu dau)
    else: nhan = ' '.join(sau.split()[:9])
    n1, n2, the, vang = D.BANG_MAU.get(mau, D.BANG_MAU['Xanh navy'])
    W_, H_ = 1000, 760
    im = Image.new('RGB', (W_, H_), n1); d = ImageDraw.Draw(im)
    for y in range(H_):   # nen chuyen mau nhe
        k = y / H_; d.line([(0, y), (W_, y)], fill=tuple(int(n1[i] * (1 - k) + n2[i] * k) for i in range(3)))
    d.rounded_rectangle([40, 40, W_ - 40, H_ - 40], 36, outline=vang, width=4)
    # so lon (tu thu nho cho vua)
    for co in (190, 160, 135, 115, 95):
        f = D.font('x', co)
        if d.textlength(so, font=f) <= W_ - 140: break
    d.text((W_ // 2, H_ // 2 - 40), so, font=f, fill=vang, anchor='mm')
    if nhan:
        fn = D.font('b', 46); ls = D.bo(d, nhan[:1].upper() + nhan[1:], fn, W_ - 160)[:2]
        for j, ln in enumerate(ls): d.text((W_ // 2, H_ // 2 + 110 + j * 60), ln, font=fn, fill=(235, 238, 245), anchor='mm')
    os.makedirs(thu_muc, exist_ok=True)
    p = os.path.join(thu_muc, 'so_' + hashlib.md5((cau + mau).encode()).hexdigest()[:12] + '.jpg'); im.save(p, quality=92)
    return p


def chon_anh_cho_canh(b, kb, key='', log=print, dung_kho=False, mau='Xanh navy', them=(), tim_mang=True):
    """Ket qua: list dai bang kb, moi phan tu {'p', 'vung'} hoac None (canh do dung nen ve)."""
    import pexels
    anh = tai_anh_bai(b, log)
    log(f'🖼 Ảnh trong bài dùng được: {len(anh)}')
    can = max(3, (len(kb) + 1) // 2)
    if b.get('khong_tim_mang'): tim_mang = False   # may da tu chon anh trong thu vien -> khong tu tim them
    if tim_mang and len(anh) + len(them or ()) < can:   # it anh -> tu tim anh lien quan tren mang
        try:
            import anh_mang
            web = anh_mang.tim_anh_mang(b, log, toi_da=min(8, can - len(anh) + 2))
            if web:
                da = {x['p'] for x in anh}
                anh += [x for x in tai_anh_bai({'url': b.get('url', ''), 'anh_ds': web}, log) if x['p'] not in da]
        except Exception as e: log(f'  tìm ảnh mạng lỗi: {str(e)[:80]}')
    la_clip = lambda p: p.lower().endswith(('.mp4', '.mov', '.m4v', '.webm', '.avi', '.mkv'))
    them = [p for p in (them or []) if p and os.path.exists(p)]
    anh_them, clip_them = [], [p for p in them if la_clip(p)]
    for p in them:
        if la_clip(p): continue
        try:
            w, h = Image.open(p).size; anh_them.append({'p': p, 'chu_thich': 'ẢNH NGƯỜI DÙNG TỰ THÊM – ưu tiên dùng', 'w': w, 'h': h, 'rieng': True})
        except Exception: pass
    if them: log(f'➕ Ảnh/clip mày tự thêm: {len(anh_them)} ảnh, {len(clip_them)} clip')
    anh = anh_them + anh
    ke = None
    if key and anh and not key.strip().startswith('sk-ant'):
        try:
            log(f'🤖 Gemini đang xem {min(len(anh), 14)} ảnh + lời từng cảnh để xếp ảnh hợp nội dung…')
            ke = gemini_chon(kb, anh[:14], key, log)
            if len(ke) < len(kb): ke = ke + [{'anh': -1, 'vung': None, 'tu_khoa': ''}] * (len(kb) - len(ke))
            log('✓ Gemini đã chọn ảnh')
        except Exception as e:
            log(f'✗ Gemini chọn ảnh lỗi → xếp ảnh theo thứ tự bài: {str(e)[:120]}'); ke = None
    out = [None] * len(kb)
    if ke:
        for i, k in enumerate(ke[:len(kb)]):
            try: j = int(k.get('anh', -1))
            except Exception: j = -1
            if 0 <= j < len(anh): out[i] = {'p': anh[j]['p'], 'vung': _vung_ok(k.get('vung')) if k.get('vung') else None, **({'nguon': anh[j]['nguon']} if anh[j].get('nguon') else {})}
    elif anh:   # khong co Gemini: moi anh trong bai dung 1 lan theo thu tu, canh con lai lay anh Pexels (neu co khoa)
        for i in range(min(len(kb), len(anh))):
            out[i] = {'p': anh[i]['p'], 'vung': None, **({'nguon': anh[i]['nguon']} if anh[i].get('nguon') else {})}
    # canh thieu anh -> Pexels theo tu khoa (Gemini goi y) hoac theo chu de bai
    thieu = [i for i, x in enumerate(out) if x is None]
    if thieu and dung_kho and pexels.KHOA and not pexels.la_pixabay():
        kho = 'Pexels'
        log(f'🔎 Tìm {len(thieu)} ảnh minh họa trên {kho}…')
        mac_dinh = pexels.tu_khoa(b, len(thieu) + 2)
        da_dung = set()
        for n, i in enumerate(thieu):
            q = ((ke[i].get('tu_khoa') if ke and i < len(ke) else '') or mac_dinh[n % len(mac_dinh)]).strip()
            try:
                p = ''
                for _ in range(3):
                    p = pexels.tim_anh(q)
                    if p and p not in da_dung: break
                if p: da_dung.add(p); out[i] = {'p': p, 'vung': None, 'nguon': kho}; log(f'  + cảnh {i + 1}: ảnh {kho} "{q}"')
                else: log(f'  – cảnh {i + 1}: {kho} không có ảnh cho "{q}"')
            except Exception as e: log(f'  ✗ {kho} lỗi ({q}): {str(e)[:80]}')
    # canh thieu anh co con so -> the so lieu tu ve
    for i in [i for i, x in enumerate(out) if x is None]:
        p = ve_the_so(kb[i].get('doc') or kb[i].get('chu') or '', mau)
        if p: out[i] = {'p': p, 'vung': None, 'nguon': 'thẻ số liệu'}
    # van thieu -> muon anh canh gan nhat (tranh trung canh lien ke neu duoc)
    co = [x for x in out if x]
    n_bai = sum(1 for x in out if x and not x.get('nguon')); n_kho = sum(1 for x in out if x and x.get('nguon'))
    from collections import Counter
    dem = Counter(x.get('nguon') for x in out if x and x.get('nguon'))
    log(f'🖼 Ảnh cho {len(kb)} cảnh: {n_bai} ảnh từ bài báo' + ''.join(f', {v} {k}' for k, v in dem.items())
        + (f', {len(kb) - n_bai - n_kho} cảnh dùng lại ảnh bài' if len(kb) - n_bai - n_kho > 0 else ''))
    VUNG = [[0, 0, 1, 0.62], [0, 0.38, 1, 1], [0, 0, 0.65, 1], [0.35, 0, 1, 1]]   # dung lai anh -> phong 1 phan khac
    anh_bai = [x for x in co if x.get('nguon') != 'thẻ số liệu'] or co
    for i in range(len(out)):
        if out[i] is None and anh_bai: x_ = anh_bai[i % len(anh_bai)]; out[i] = dict(x_, vung=None, muon=True)   # nguyen anh, khong cat
    # anh/clip tu them: chac chan duoc dung – chen vao canh dung lai anh / canh trong / canh cuoi (khong de canh so lieu, khong canh tieu de)
    def cho_trong(da):
        uu = ([i for i, x in enumerate(out) if i not in da and (x is None or x.get('muon'))] +
              [i for i, x in enumerate(out) if i not in da and i > 0 and x and x.get('nguon') != 'thẻ số liệu'] +
              [i for i in range(len(out)) if i not in da])
        return uu[0] if uu else None
    da = set()
    for a_ in anh_them:
        if any(x and x.get('p') == a_['p'] for x in out): da.update(i for i, x in enumerate(out) if x and x.get('p') == a_['p']); continue
        i = cho_trong(da)
        if i is None: break
        out[i] = {'p': a_['p'], 'vung': None, 'nguon': 'ảnh tự thêm'}; da.add(i)
    for c in clip_them:
        i = cho_trong(da)
        if i is None: break
        out[i] = {'clip': c, 'nguon': 'clip tự thêm'}; da.add(i)
    if them: log('  → đã chèn ' + ', '.join(f'cảnh {i + 1}' for i in sorted(da)))
    for i in range(len(out)):
        if not out[i]: continue
        if out[i].get('p') and any(out[i]['p'] == x['p'] for x in anh_them) and not out[i].get('nguon'): out[i]['nguon'] = 'ảnh tự thêm'
    return out


def vung_an_toan(p, v):
    """Dung lai anh va phong 1 vung: neu anh co mat nguoi -> khong cat (tranh mat bi che nua). Khong co nguoi -> giu vung."""
    try:
        import cat_anh
        if cat_anh.tim_mat(Image.open(p).convert('RGB')): return None
    except Exception: return None
    return v


def ke_theo_thu_tu(kb, media, mau='Xanh navy', log=print):
    """Tab Tu viet: anh/clip cua minh xep DUNG THU TU canh (anh 1 -> canh 1...).
    Canh thua: cau co so -> the so lieu; khong -> dung lai anh cua minh nhung phong vung khac (khong lap y het)."""
    la_clip = lambda p: p.lower().endswith(('.mp4', '.mov', '.m4v', '.webm', '.avi', '.mkv'))
    media = [p for p in (media or []) if p and os.path.exists(p)]
    out = [None] * len(kb)
    for i, p in enumerate(media[:len(kb)]):
        out[i] = {'clip': p} if la_clip(p) else {'p': p, 'vung': None}
    VUNG = [[0, 0, 1, 0.62], [0, 0.38, 1, 1], [0, 0, 0.65, 1], [0.35, 0, 1, 1]]
    anh = [p for p in media if not la_clip(p)]; clip = [p for p in media if la_clip(p)]
    n_so = 0
    for i in range(len(out)):
        if out[i] is not None: continue
        p = ve_the_so(kb[i].get('doc') or kb[i].get('chu') or '', mau)
        if p: out[i] = {'p': p, 'vung': None}; n_so += 1
        elif anh: out[i] = {'p': anh[i % len(anh)], 'vung': None}   # dung lai NGUYEN anh – khong cat (tranh mat mat nhan vat)
        elif clip: out[i] = {'clip': clip[i % len(clip)]}
    log(f'🖼 {len(kb)} cảnh: {min(len(media), len(kb))} ảnh/clip của mày (đúng thứ tự)' + (f', {n_so} thẻ số liệu' if n_so else '')
        + (f' – còn {len(media) - len(kb)} ảnh/clip thừa không dùng (thêm đoạn chữ để có thêm cảnh)' if len(media) > len(kb) else ''))
    return out
