# -*- coding: utf-8 -*-
"""
VIDEO NGAN 9:16 TU 1 BAI TIN (dung cho tab "Dang bai ca nhan")
  Claude viet kich ban 4-6 canh (khong co key thi tu dung tu y chinh) -> doc giong tieng Viet (edge-tts)
  -> anh nen tu thu muc (zoom cham) + chu hien tung dong, so lieu to mau vang -> nhac nen -> MP4 1080x1920.
Giong doc: FPT.AI (console.fpt.ai) / Zalo AI (zalo.ai) can khoa API; Microsoft mien phi (pip install edge-tts).
Can: pip install edge-tts pillow ; ffmpeg trong PATH (https://www.gyan.dev/ffmpeg/builds/ -> giai nen, them thu muc bin vao PATH).
Thu nhanh: python video_ngan.py <link bai bao>
"""
import asyncio, os, random, re, shutil, subprocess, sys, tempfile, json, time
from PIL import Image, ImageDraw, ImageFilter
import tt_core as D   # (ban Tom Tat Tin CK) loi chung: font, mau, Gemini, doc bai

W, H, FPS = 1080, 1920, 30
RFPS = 15   # so khung Python ve moi giay (ffmpeg nhan doi len 30) -> nhanh gap doi
GIONG = {   # ten hien tren tool -> ma giong ("dich vu:giong")
    'FPT – Ban Mai (nữ Bắc)': 'fpt:banmai', 'FPT – Thu Minh (nữ Bắc)': 'fpt:thuminh', 'FPT – Lê Minh (nam Bắc)': 'fpt:leminh',
    'FPT – Mỹ An (nữ Trung)': 'fpt:myan', 'FPT – Gia Huy (nam Trung)': 'fpt:giahuy',
    'FPT – Lan Nhi (nữ Nam)': 'fpt:lannhi', 'FPT – Linh San (nữ Nam)': 'fpt:linhsan',
    'Zalo – nữ Bắc': 'zalo:2', 'Zalo – nam Bắc': 'zalo:4', 'Zalo – nữ Nam': 'zalo:1', 'Zalo – nam Nam': 'zalo:3',
    'Microsoft – Nam Minh (nam, miễn phí)': 'edge:vi-VN-NamMinhNeural',
    'Microsoft – Nam Minh chậm rãi (đọc tin)': 'edge:vi-VN-NamMinhNeural|rate=+0%',
    'Microsoft – Nam Minh nhanh (Reels)': 'edge:vi-VN-NamMinhNeural|rate=+18%',
    'Microsoft – Hoài My (nữ, miễn phí)': 'edge:vi-VN-HoaiMyNeural',
    'Microsoft – Hoài My chậm rãi': 'edge:vi-VN-HoaiMyNeural|rate=+0%',
    'Microsoft – Hoài My nhanh (Reels)': 'edge:vi-VN-HoaiMyNeural|rate=+18%',
    'Google – nữ (miễn phí, rất ổn định)': 'google:vi',
    'Microsoft – Andrew đa ngôn ngữ (nam, hơi lơ lớ – thử)': 'edge:en-US-AndrewMultilingualNeural',
    'Microsoft – Ava đa ngôn ngữ (nữ, hơi lơ lớ – thử)': 'edge:en-US-AvaMultilingualNeural',
    'Không đọc': '',
    'Nữ (Hoài My)': 'edge:vi-VN-HoaiMyNeural', 'Nam (Nam Minh)': 'edge:vi-VN-NamMinhNeural',   # ten cu, giu cho cai dat cu
}
NAM, NU = 'Giọng nam (Microsoft Nam Minh)', 'Giọng nữ (Microsoft Hoài My)'
GIONG[NAM] = 'edge:vi-VN-NamMinhNeural'; GIONG[NU] = 'edge:vi-VN-HoaiMyNeural'
for _k in list(GIONG):                      # moi ten Microsoft cu (cham rai/nhanh...) -> giong goc, khong chinh toc do
    if _k.startswith('Microsoft') and 'vi-VN' in GIONG[_k]: GIONG[_k] = GIONG[_k].split('|')[0]
MAC_DINH = NAM
VBEE_MAC_DINH = [   # (ten hien, ma giong) – bam "Lay danh sach giong Vbee" o tab Cai dat de cap nhat du
    ('Vbee – Ngọc Huyền (nữ Hà Nội)', 'hn_female_ngochuyen_full_48k-fhg'),
    ('Vbee – Mai Phương (nữ Hà Nội)', 'hn_female_maiphuong_vdts_48k-fhg'),
    ('Vbee – Lan Trinh (nữ Sài Gòn)', 'sg_female_lantrinh_vdts_48k-fhg'),
    ('Vbee – Hương Giang (nữ Huế)', 'hue_female_huonggiang_full_48k-fhg'),
    ('Vbee – Thanh Long (nam Hà Nội)', 'hn_male_thanhlong_talk_48k-fhg'),
    ('Vbee – Trung Kiên (nam Sài Gòn)', 'sg_male_trungkien_vdts_48k-fhg'),
    ('Vbee – Chí Đạt (nam Sài Gòn)', 'sg_male_chidat_ebook_48k-phg'),
    ('Vbee – Duy Phương (nam Huế)', 'hue_male_duyphuong_full_48k-fhg')]
VBEE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vbee_giong.json')
GIONG_RIENG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'giong_rieng.json')   # [[ten hien, ma giong Vbee nhan ban]]

GIONG_CO_DINH = [   # giong RIENG cua chu trang – LUON dung DAU danh sach (ke ca khi tai lai danh sach Vbee)
    ('Vbee – Giọng Tùng (nam Hà Nội, giọng riêng)', 'n_hanoi_male_tungbeo2029_education_vc'),
]

def _nap_vbee():
    try: ds = [tuple(x) for x in json.load(open(VBEE_FILE, encoding='utf-8'))]   # danh sach that cua tai khoan
    except Exception: ds = []
    if not ds: ds = list(VBEE_MAC_DINH)
    for ten, ma in VBEE_MAC_DINH: GIONG.setdefault(ten, 'vbee:' + ma)   # ten cu da luu van doc duoc
    for ten, ma in ds: GIONG[ten] = 'vbee:' + ma
    rieng = []
    try: rieng = [tuple(x) for x in json.load(open(GIONG_RIENG_FILE, encoding='utf-8')) if x and x[1]]   # giong NHAN BAN cua chu trang -> dau danh sach
    except Exception: pass
    for ten, ma in rieng: GIONG[ten] = 'vbee:' + ma
    for ten, ma in GIONG_CO_DINH: GIONG[ten] = 'vbee:' + ma
    dau = list(GIONG_CO_DINH) + [x for x in rieng if x[1] not in {m for _, m in GIONG_CO_DINH}]
    ma_dau, ten_dau = {m for _, m in dau}, {t for t, _ in dau}
    return [t for t, _ in dau] + [t for t, m in ds if m not in ma_dau and t not in ten_dau]   # khong lap giong da dua len dau
GIONG_HIEN = _nap_vbee() + ['Không đọc']   # CHI giong Vbee (da mua); Microsoft chi con la du phong an khi bo tick "chi dung Vbee"
VBEE_NU, VBEE_NAM = 'Vbee – Ngọc Huyền (nữ Hà Nội)', 'Vbee – Thanh Long (nam Hà Nội)'
MAC_DINH = VBEE_NU

def giong_mac_dinh(ch):
    """Giong da luu -> 1 giong trong danh sach. Giong cu (Microsoft, FPT...) / giong khong con -> giong Vbee cung gioi tinh."""
    g = ch.get('giong') or ''
    if not g and GIONG_CO_DINH: return GIONG_CO_DINH[0][0]   # chua chon giong nao -> giong rieng cua chu trang
    if g in GIONG_HIEN or (g in GIONG and GIONG[g].startswith('vbee:')): return g
    nu = bool(re.search(r'nữ|Hoài My|Ava|female', g, re.I)) or not g
    ds = [x for x in GIONG_HIEN if x != 'Không đọc']
    hop = [x for x in ds if ('(nữ' in x) == nu]
    if nu and any('Ngọc Huyền' in x for x in hop): return next(x for x in hop if 'Ngọc Huyền' in x)
    return (hop or ds or [MAC_DINH])[0]

# CHE DO LUU VIDEO (chat luong): khung Python ve / giay, co phong, preset + crf x264, bitrate tieng
CHAT_LUONG = {
    '⚡ Nháp nhanh – 540p (xem thử, file nhẹ)':           {'scale': '540:960',  'preset': 'ultrafast', 'crf': 30, 'rfps': 12, 'ab': '128k'},
    '📱 Chuẩn – 720p (nhẹ, gửi Zalo nhanh)':              {'scale': '720:1280', 'preset': 'veryfast',  'crf': 23, 'rfps': 15, 'ab': '128k'},
    '✨ Đẹp – 1080p (đăng Facebook / Reels)':             {'scale': '',         'preset': 'veryfast',  'crf': 21, 'rfps': 15, 'ab': '160k'},
    '💎 Cao nhất – 1080p mượt 30 hình/giây (dựng lâu ~2–3 lần)': {'scale': '',  'preset': 'medium',    'crf': 18, 'rfps': 30, 'ab': '192k'},
}
CL_MAC_DINH = '✨ Đẹp – 1080p (đăng Facebook / Reels)'

SO_RE = re.compile(r'^[+\-–]?\d[\d.,]*%?$|^\d[\d.,]*(tỷ|triệu|nghìn|điểm|USD|đồng|lần)$', re.I)

# ---------------- 1. KICH BAN ----------------
def kich_ban(b, tt, key=''):
    if tt.get('tu_chu') and tt.get('y_du'):   # doc DUNG noi dung bai (da sua tay) – khong de AI viet lai
        kb = [{'chu': D.rut(tt.get('mo_dau') or b['tieude'], 120), 'doc': tt.get('mo_dau') or b['tieude']}]
        for y in tt['y_du']:   # doan van dai -> tach tung cau thanh tung canh (chu tren man hinh khop giong doc)
            cau = [c.strip() for c in re.split(r'(?<=[.!?…])\s+', y) if c.strip()] if len(y) > 160 else [y]
            gop = []
            for c in cau:   # cau qua ngan thi gop voi cau truoc
                if gop and len(gop[-1]) + len(c) < 150: gop[-1] += ' ' + c
                else: gop.append(c)
            kb += [{'chu': D.rut(c, 270), 'doc': c} for c in gop]
        if tt.get('nhandinh'): kb.append({'chu': D.rut(tt['nhandinh'], 130), 'doc': tt['nhandinh']})
        return kb
    if key:
        try:
            sau = bool(tt.get('muc'))
            prompt = f"""Viết kịch bản video ngắn dọc (Reels) {'60-90' if sau else '25-40'} giây, tiếng Việt, giọng kể tự nhiên, về tin chứng khoán sau.
Tiêu đề: {b['tieude']}\nNguồn: {b['nguon']}\nNội dung: {D.rut(b['sapo'] + ' ' + ' '.join(b['doan']), 8000 if sau else 5000)}
{('Dàn ý phân tích đã có (phải nói đủ các ý này): ' + ' | '.join(tt.get('y_du') or [])) if sau else ''}
Yêu cầu: {'9-12 cảnh, đi lần lượt: bối cảnh → số liệu chính → ý nghĩa, tác động → điểm cần theo dõi → kết luận' if sau else '5 cảnh'}.
{D.van_phong()} Cảnh 1 là câu mở gây tò mò (dưới 15 từ). Các cảnh giữa mỗi cảnh 1 ý có số liệu cụ thể. Cảnh cuối nhận định ngắn. KHÔNG có câu mời theo dõi/like/share ở cuối.
Viết bằng lời của mình, không chép nguyên câu bài báo, không khuyến nghị mua/bán. Trả về đúng JSON:
{{"canh": [{{"chu": "chữ hiện trên màn hình, tối đa 14 từ", "doc": "câu đọc lồng tiếng, tối đa 30 từ"}}]}}"""
            kb = D.goi_claude(prompt, key, 3000 if sau else 1200)['canh']
            if kb: return kb
        except Exception as e:
            print('Claude loi, dung kich ban tu dong:', e)
    kb = [{'chu': tt.get('mo_dau') or tt['tieude_anh'], 'doc': tt.get('mo_dau') or b['tieude']}]
    ds = tt.get('y_du') or tt['y'][:3]          # phan tich chuyen sau: doc DU tat ca cac y
    for y in ds: kb.append({'chu': D.rut(y, 130), 'doc': y})
    if tt.get('nhandinh'): kb.append({'chu': tt['nhandinh'], 'doc': tt['nhandinh']})   # khong them cau "theo doi moi ngay"
    return kb

# ---------------- 2. GIONG DOC ----------------
def _sach(t): return re.sub(r'[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]', '', t).strip()

def _tai_ve(url, p, cho=40):
    """FPT tao file bat dong bo: hoi lai link toi khi co file."""
    for _ in range(cho):
        try:
            r = D.requests.get(url, timeout=20)
            if r.status_code == 200 and len(r.content) > 2000:
                open(p, 'wb').write(r.content); return p
        except Exception: pass
        time.sleep(1.5)
    raise RuntimeError('chờ file giọng đọc quá lâu')

def giong_fpt(text, giong, key, p, toc_do=0):
    r = D.requests.post('https://api.fpt.ai/hmi/tts/v5', data=_sach(text).encode('utf-8'), timeout=30,
                        headers={'api_key': key, 'api-key': key, 'voice': giong, 'speed': str(toc_do), 'format': 'mp3', 'Cache-Control': 'no-cache'})
    j = r.json()
    if j.get('error') not in (0, None) or not j.get('async'): raise RuntimeError('FPT.AI: ' + str(j.get('message') or j))
    return _tai_ve(j['async'], p)

def giong_zalo(text, sp, key, p, toc_do=1.0):
    r = D.requests.post('https://api.zalo.ai/v1/tts/synthesize', headers={'apikey': key}, timeout=30,
                        data={'input': _sach(text), 'speaker_id': sp, 'speed': toc_do, 'encode_type': 1})
    j = r.json()
    if j.get('error_code') not in (0, None) or not (j.get('data') or {}).get('url'): raise RuntimeError('Zalo AI: ' + str(j.get('error_message') or j))
    return _tai_ve(j['data']['url'], p, 20)

VBEE = 'https://api.vbee.vn/v1/tts'
def _vbee_h(app, tok): return {'Authorization': 'Bearer ' + tok.strip(), 'App-Id': app.strip(), 'Content-Type': 'application/json'}

def _vbee_loi(r):
    """Loi Vbee -> cau tieng Viet de hieu + ma goc."""
    try: e = r.json().get('error') or r.json(); goc = f"{e.get('code', r.status_code)}: {e.get('message', '')}"
    except Exception: goc = f'HTTP {r.status_code} {r.text[:120]}'
    g = goc.lower()
    if r.status_code == 401 or 'unauthorized' in g: y = 'sai App ID / Token hoặc token hết hạn – tạo lại ứng dụng ở studio.vbee.vn/apps rồi dán lại'
    elif 'credit' in g or 'balance' in g or 'insufficient' in g: y = 'tài khoản hết credit dùng cho API (gói mua trên Studio có thể không tính cho API – xem mục Tích hợp API / Mua gói cước)'
    elif 'voice' in g: y = 'giọng này không dùng được qua API với tài khoản của mày – bấm 🎙 Lấy danh sách giọng Vbee rồi chọn lại'
    elif r.status_code == 429: y = 'gửi quá nhiều yêu cầu cùng lúc – đợi chút rồi thử lại'
    elif 'inactive' in g or 'not active' in g or 'disabled' in g: y = 'ứng dụng API đang "Không hoạt động" – kích hoạt / mua gói API'
    else: y = 'Vbee báo lỗi'
    return f'{y} [{goc}]'

def giong_vbee(text, ma, app, tok, p, toc=1.0):
    """1 doan -> mp3. Thu che do tuc thi (<=300 ky tu); giong/doan khong ho tro thi gui che do cho roi hoi lai ket qua."""
    t = _sach(text)
    if len(t) <= 300:
        r = D.requests.post(VBEE, headers=_vbee_h(app, tok), timeout=60,
                            json={'text': t, 'voiceCode': ma, 'outputFormat': 'mp3', 'bitrate': 128, 'speed': toc, 'mode': 'sync'})
        if r.status_code == 200 and 'json' not in r.headers.get('Content-Type', '') and len(r.content) > 1000:
            open(p, 'wb').write(r.content); return p
        if r.status_code in (401, 403): raise RuntimeError('Vbee: ' + _vbee_loi(r))
        if r.status_code >= 300 and 'credit' in r.text.lower(): raise RuntimeError('Vbee: ' + _vbee_loi(r))
    r = D.requests.post(VBEE, headers=_vbee_h(app, tok), timeout=60,
                        json={'text': t, 'voiceCode': ma, 'outputFormat': 'mp3', 'bitrate': 128, 'speed': toc, 'mode': 'async',
                              'webhookUrl': 'https://example.com/vbee-khong-dung'})
    if r.status_code >= 300: raise RuntimeError('Vbee: ' + _vbee_loi(r))
    rid = r.json().get('requestId') or (r.json().get('result') or {}).get('requestId')
    if not rid: raise RuntimeError('Vbee: không nhận được mã yêu cầu – ' + r.text[:150])
    for _ in range(90):
        time.sleep(1.5)
        g = D.requests.get(f'{VBEE}/requests/{rid}', headers=_vbee_h(app, tok), timeout=30)
        j = g.json() if g.content else {}
        j = j.get('result', j)
        if j.get('audioLink'):
            a = D.requests.get(j['audioLink'], timeout=60); open(p, 'wb').write(a.content); return p
        if j.get('error') or str(j.get('status', '')).upper() == 'FAILED': raise RuntimeError('Vbee: ' + str(j.get('error') or j)[:150])
    raise RuntimeError('Vbee: chờ giọng đọc quá lâu')

def lay_giong_vbee(app, tok, log=print):
    """Tai DU danh sach giong tieng Viet cua tai khoan Vbee (giong Vbee moi nhat: Pro/Beta/2.0, cong dong, giong rieng)
    -> luu vbee_giong.json. Tra ve so giong."""
    h = {'Authorization': 'Bearer ' + tok.strip(), 'App-Id': app.strip(), 'app-id': app.strip()}
    ds, thay, loi = [], set(), ''
    for so_huu in ('VBEE', 'PERSONAL', 'COMMUNITY', None):
        cur = None
        for _ in range(20):
            q = {'limit': 100}
            if so_huu: q.update(voice_ownership=so_huu, voiceOwnership=so_huu)
            if cur: q['cursor'] = cur
            try: r = D.requests.get('https://vbee.vn/api/public/v1/voices', params=q, headers=h, timeout=30)
            except Exception as e: loi = str(e); break
            if r.status_code >= 300:
                loi = _vbee_loi(r)
                if r.status_code in (401, 403): raise RuntimeError('Vbee: ' + loi)
                break
            kq = r.json().get('result', {}) if isinstance(r.json(), dict) else {}
            for g in kq.get('voices', []):
                ma = g.get('code') or ''
                lang = (g.get('language_code') or g.get('languageCode') or 'vi-VN')
                if not ma or ma in thay or not str(lang).lower().startswith('vi'): continue
                thay.add(ma)
                gt = 'nam' if str(g.get('gender', '')).lower().startswith('m') else 'nữ'
                ten = g.get('name') or ma
                vung = {'hn': 'Hà Nội', 'sg': 'Sài Gòn', 'hue': 'Huế'}.get(ma.split('_')[0], '')
                if not re.search(r'Hà Nội|Sài Gòn|Huế', ten): ten = re.sub(r'^(HN|SG|Huế)\s*-\s*', '', ten)
                hs = g.get('credit_factor') or g.get('creditFactor') or 1
                nhom = {'PERSONAL': ' – giọng riêng', 'COMMUNITY': ' – cộng đồng'}.get(so_huu or '', '')
                ds.append((f'Vbee – {ten} ({gt}{" " + vung if vung and vung not in ten else ""}{", x" + str(hs) + " điểm" if hs and float(hs) > 1 else ""}{nhom})', ma))
            pg = kq.get('pagination', {})
            if not pg.get('has_next_page') or not pg.get('next_cursor'): break
            cur = pg.get('next_cursor')
    if not ds: raise RuntimeError('Vbee không trả về giọng nào' + (f' ({loi})' if loi else ''))
    json.dump(ds, open(VBEE_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    log(f'Vbee: {len(ds)} giọng tiếng Việt')
    return len(ds)

_DA_CAP_NHAT_EDGE = False
CNW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)

def _tach(ten):
    """'vi-VN-NamMinhNeural|rate=+8%' -> (giong, toc do, cao do luon +0Hz – khong chinh cao do)"""
    ph = ten.split('|'); o = dict(x.split('=', 1) for x in ph[1:] if '=' in x)
    return ph[0], o.get('rate', '+0%'), '+0Hz'   # khong chinh cao do (giu giong goc nhu buoi sang)

def _edge_trong(kb, ten, thu_muc):
    """Goi edge-tts ben trong tool – gui giong het buoi sang (chi giong + toc do), chi them cao do khi that su can."""
    import edge_tts
    ten, toc, cao = _tach(ten)
    async def mot(txt, p, kieu):
        kw = {'rate': toc} if (kieu == 0 and toc not in ('+0%', '0%')) else {}   # giong het lenh chay tay trong cmd
        try: cm = edge_tts.Communicate(txt, ten, **kw)
        except TypeError: cm = edge_tts.Communicate(txt, ten, rate=toc)
        await cm.save(p)
    async def chay():
        out = []
        for i, c in enumerate(kb):
            txt = _sach(c.get('doc') or c.get('chu') or '')
            if not re.search(r'\w', txt): out.append(None); continue     # doan trong -> canh nay im (giu dung thu tu canh)
            p = os.path.join(thu_muc, f'g{i}.mp3'); loi = None
            for kieu in (0, 1, 2):                                        # loi 'No audio' -> bot tham so roi thu lai
                try:
                    await mot(txt, p, kieu)
                    if os.path.exists(p) and os.path.getsize(p) > 1000: loi = None; break
                    loi = RuntimeError('file giọng rỗng')
                except Exception as e: loi = e
            if loi: raise loi
            out.append(p)
        if not any(out): raise RuntimeError('không có câu nào để đọc')
        return out
    return asyncio.run(chay())

def _cac_python():
    """Cac Python co the chay edge-tts: Python cua tool, roi 'python'/'py' trong cmd (cach chay tay thanh cong)."""
    py = sys.executable
    if py.lower().endswith('pythonw.exe') and os.path.exists(py[:-5] + '.exe'): py = py[:-5] + '.exe'
    ds = [[py]]
    for ten in ('python', 'py', 'python3'):
        w = shutil.which(ten)
        if w and os.path.normcase(w) != os.path.normcase(py) and not any(x[0] == w for x in ds): ds.append([w] + (['-3'] if ten == 'py' else []))
    return ds

def _edge_cli(kb, ten, thu_muc, log=print):
    """Goi edge-tts bang lenh (giong lenh chay tay trong cmd). Thu lan luot tung Python tren may."""
    ten, toc, cao = _tach(ten); loi = []
    for py in _cac_python():
        out = []
        try:
            for i, c in enumerate(kb):
                p = os.path.join(thu_muc, f'g{i}.mp3'); tx = os.path.join(thu_muc, f'g{i}.txt')
                if not re.search(r'\w', _sach(c.get('doc') or c.get('chu') or '')): out.append(None); continue
                open(tx, 'w', encoding='utf-8').write(_sach(c.get('doc') or c.get('chu') or ''))
                lenh = py + ['-m', 'edge_tts', '--voice', ten] + ([f'--rate={toc}'] if toc not in ('+0%', '0%') else []) + ['-f', tx, '--write-media', p]
                r = subprocess.run(lenh, capture_output=True, text=True, errors='ignore', creationflags=CNW)
                if r.returncode or not os.path.exists(p) or os.path.getsize(p) < 1000:   # ban cu chua co --pitch
                    r = subprocess.run([x for x in lenh if not x.startswith('--pitch')], capture_output=True, text=True, errors='ignore', creationflags=CNW)
                if r.returncode or not os.path.exists(p) or os.path.getsize(p) < 1000: raise RuntimeError((r.stderr or r.stdout or 'lỗi')[-200:])
                out.append(p)
            if len(_cac_python()) > 1: log(f'  (giọng Microsoft qua {py[0]})')
            return out
        except Exception as e: loi.append(f'{py[0]}: {str(e)[:120]}')
    raise RuntimeError(' / '.join(loi))

def giong_edge(kb, ten, thu_muc, log=print):
    """Giong Microsoft: thu 3 vong (trong tool -> bang lenh), nghi giua cac vong; van loi thi cap nhat edge-tts roi thu lan cuoi.
    Muc dich: KHONG bi doi sang giong khac chi vi mang chap chon 1 lan."""
    global _DA_CAP_NHAT_EDGE
    loi = ''
    for vong in range(3):
        if vong: log(f'  Microsoft chưa được, thử lại lần {vong + 1}…'); time.sleep(3 * vong)
        try: return _edge_trong(kb, ten, thu_muc)
        except Exception as e: loi = str(e)
        try: return _edge_cli(kb, ten, thu_muc, log)
        except Exception as e: loi = str(e)
    log(f'  Microsoft lỗi: {loi[:120]}')
    if _DA_CAP_NHAT_EDGE: raise RuntimeError(loi)
    log('→ đang cập nhật thư viện giọng đọc edge-tts (1 lần)…'); _DA_CAP_NHAT_EDGE = True
    for py in _cac_python():
        subprocess.run(py + ['-m', 'pip', 'install', '-U', 'edge-tts'], capture_output=True, text=True, creationflags=CNW)
    log('→ thử lại giọng Microsoft…'); return _edge_cli(kb, ten, thu_muc, log)

def _pip(goi):
    r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-U', goi], capture_output=True, text=True, creationflags=CNW)
    if r.returncode: raise RuntimeError(f'không cài được {goi}: ' + (r.stderr or r.stdout or '')[-150:])

def giong_google(kb, thu_muc, log=print):
    """Giong Google (nu, mien phi, khong can khoa)."""
    try: from gtts import gTTS
    except ImportError:
        log('→ cài thư viện giọng Google (gTTS, 1 lần)…'); _pip('gTTS')
        import importlib; importlib.invalidate_caches(); from gtts import gTTS
    out = []
    for i, c in enumerate(kb):
        p0 = os.path.join(thu_muc, f'gg{i}.mp3'); p = os.path.join(thu_muc, f'g{i}.mp3')
        gTTS(_sach(c['doc']), lang='vi').save(p0)
        # Google doc hoi cham -> tang toc 12% cho tu nhien
        r = subprocess.run([tim_ffmpeg(), '-loglevel', 'error', '-y', '-i', p0, '-filter:a', 'atempo=1.12', p], creationflags=CNW)
        out.append(p if r.returncode == 0 and os.path.exists(p) else p0)
    return out

def giong_windows(kb, thu_muc, nam=False):
    """Giong co san trong Windows (khong can mang). Chi dung khi may co giong tieng Viet (vd 'Microsoft An')."""
    if os.name != 'nt': raise RuntimeError('không phải Windows')
    out = []
    for i, c in enumerate(kb):
        tx = os.path.join(thu_muc, f'w{i}.txt'); p = os.path.join(thu_muc, f'w{i}.wav')
        open(tx, 'w', encoding='utf-8').write(_sach(c['doc']))
        ps = (f"Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; "
              f"$v=$s.GetInstalledVoices() | ? {{ $_.VoiceInfo.Culture.Name -eq 'vi-VN' }}; if(-not $v){{ exit 3 }}; "
              f"$s.SelectVoice($v[0].VoiceInfo.Name); $s.Rate=1; $s.SetOutputToWaveFile('{p}'); "
              f"$s.Speak([IO.File]::ReadAllText('{tx}',[Text.Encoding]::UTF8)); $s.Dispose()")
        r = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True, creationflags=CNW)
        if r.returncode == 3: raise RuntimeError('Windows không có giọng tiếng Việt (cài thêm: Settings > Time & language > Speech > Add voices > Tiếng Việt)')
        if r.returncode or not os.path.exists(p): raise RuntimeError('giọng Windows lỗi: ' + (r.stderr or '')[-150:])
        out.append(p)
    return out

def kiem_tra_giong(khoa=None):
    """Thu tung giong, tra ve bao cao chi tiet (de gui ho tro)."""
    import tempfile, platform, traceback
    tmp = tempfile.mkdtemp(prefix='ktg_'); kb = [{'doc': 'Xin chào, đây là giọng đọc thử.'}]
    L = [f'Python: {sys.executable}', f'Hệ điều hành: {platform.platform()}', f'Giờ máy: {time.strftime("%d/%m/%Y %H:%M:%S")} (phải đúng giờ thật)']
    try:
        import edge_tts; L.append(f'edge-tts: {getattr(edge_tts, "__version__", "?")}')
    except Exception as e: L.append(f'edge-tts: CHƯA CÀI ({e})')
    for ten, f in (('Microsoft Nam Minh', lambda: _edge_trong(kb, 'vi-VN-NamMinhNeural', tmp)),
                   ('Microsoft Nam Minh (CLI)', lambda: _edge_cli(kb, 'vi-VN-NamMinhNeural', tmp)),
                   ('Google', lambda: giong_google(kb, tmp, lambda *a: None)),
                   ('Windows tiếng Việt', lambda: giong_windows(kb, tmp))):
        try: f(); L.append(f'✓ {ten}: OK')
        except Exception as e: L.append(f'✗ {ten}: {type(e).__name__}: {str(e)[:300]}')
    if (khoa or {}).get('vbee_app') and (khoa or {}).get('vbee_token'):
        try: giong_vbee('Xin chào', VBEE_MAC_DINH[0][1], khoa['vbee_app'], khoa['vbee_token'], os.path.join(tmp, 'v.mp3')); L.append('✓ Vbee: OK')
        except Exception as e: L.append(f'✗ Vbee: {str(e)[:200]}')
    if (khoa or {}).get('fpt'):
        try: giong_fpt('Xin chào', 'leminh', khoa['fpt'], os.path.join(tmp, 'f.mp3')); L.append('✓ FPT: OK')
        except Exception as e: L.append(f'✗ FPT: {str(e)[:200]}')
    return '\n'.join(L)

def doc_giong(kb, giong, thu_muc, khoa=None, log=print):
    """giong = 'fpt:banmai' | 'zalo:2' | 'edge:vi-VN-HoaiMyNeural' | ''. khoa = {'fpt': key, 'zalo': key}.
    Thu lan luot: giong da chon -> Microsoft (tu cap nhat neu loi) -> giong tieng Viet cua Windows. Het cach -> bao ro ly do."""
    if not giong: return []
    khoa = khoa or {}
    dv, _, ten = giong.partition(':')
    if not _: dv, ten = 'edge', giong   # ma cu kieu 'vi-VN-HoaiMyNeural'
    nam = giong in ('fpt:leminh', 'fpt:giahuy', 'zalo:3', 'zalo:4') or 'NamMinh' in giong or 'Andrew' in giong or '_male_' in giong
    ly_do = []
    if dv == 'vbee':
        try:
            app, tok = khoa.get('vbee_app', ''), khoa.get('vbee_token', '')
            if not app or not tok: raise RuntimeError('chưa nhập App ID / Token Vbee ở tab ⚙ Cài đặt')
            import hashlib, shutil
            from concurrent.futures import ThreadPoolExecutor
            toc = float(khoa.get('toc_do') or 1.0)
            kho = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anh_bai_dang', 'giong_da_doc'); os.makedirs(kho, exist_ok=True)
            t0, dem = time.time(), {'luu': 0}
            def mot(i, c):   # 1 doan: lay tu kho neu da doc roi (cung giong/toc do/chu), khong thi goi Vbee
                txt = c.get('doc') or c.get('chu') or ''
                if not re.search(r'\w', _sach(txt)): return None
                p_ = os.path.join(thu_muc, f'g{i}.mp3')
                k = os.path.join(kho, hashlib.md5(f'{ten}|{toc}|{txt}'.encode()).hexdigest()[:20] + '.mp3')
                if os.path.exists(k) and os.path.getsize(k) > 500: shutil.copy2(k, p_); dem['luu'] += 1; return p_
                for lan in range(3):   # mang chap chon / qua tai -> thu lai, khong doi giong
                    try:
                        r_ = giong_vbee(txt, ten, app, tok, p_, toc)
                        try: shutil.copy2(r_, k)
                        except Exception: pass
                        return r_
                    except Exception as e2:
                        if lan == 2 or re.search(r'App ID|Token|credit|giọng này', str(e2)): raise
                        log(f'  Vbee đoạn {i + 1} chưa được ({D.rut(str(e2), 60)}) – thử lại lần {lan + 2}…'); time.sleep(2 + 2 * lan)
            with ThreadPoolExecutor(max_workers=3) as ex:   # 3 doan cung luc -> nhanh hon doc lan luot
                out = list(ex.map(lambda ic: mot(*ic), enumerate(kb)))
            log(f'🎤 Giọng đã dùng: Vbee {ten} · {len([o for o in out if o])} đoạn trong {round(time.time() - t0)} giây'
                + (f' ({dem["luu"]} đoạn lấy lại từ lần trước, không tốn ký tự Vbee)' if dem['luu'] else '')); return out
        except Exception as e:
            if khoa.get('chi_vbee'):   # da tat giong Microsoft du phong -> dung lai, bao ro
                log(f'✗ Giọng Vbee lỗi: {e}')
                raise RuntimeError('Vbee lỗi nên KHÔNG dựng video (đã tắt giọng Microsoft dự phòng): ' + str(e).replace('Vbee: ', ''))
            ly_do.append(f'Vbee: {str(e)[:150]}'); log(f'✗ Giọng Vbee lỗi: {e}')
            ten = 'vi-VN-NamMinhNeural' if nam else 'vi-VN-HoaiMyNeural'; dv = 'edge'
            log(f'⚠ Vbee lỗi ({D.rut(str(e).replace("Vbee: ", ""), 110)}) → tạm đọc bằng Microsoft ' + ('NAM' if nam else 'NỮ'))
    if dv in ('fpt', 'zalo'):
        try:
            if not khoa.get(dv): raise RuntimeError(f'chưa nhập khóa {dv.upper()} ở tab ⚙ Cài đặt')
            if dv == 'fpt' and khoa['fpt'].strip().startswith('sk-'): raise RuntimeError('khóa sk-… là của FPT Token Factory, không dùng cho giọng đọc – lấy khóa ở console.fpt.ai')
            out = []
            for i, c in enumerate(kb):
                p = os.path.join(thu_muc, f'g{i}.mp3')
                out.append(giong_fpt(c['doc'], ten, khoa['fpt'], p) if dv == 'fpt' else giong_zalo(c['doc'], int(ten), khoa['zalo'], p))
            log(f'🎤 Giọng đã dùng: {dv.upper()} {ten}'); return out
        except Exception as e:
            ly_do.append(f'{dv.upper()}: {str(e)[:120]}'); log(f'Giọng {dv.upper()} lỗi: {e}')
            ten = 'vi-VN-NamMinhNeural' if nam else 'vi-VN-HoaiMyNeural'
            log('→ dùng giọng Microsoft ' + ('NAM (Nam Minh)' if nam else 'NỮ (Hoài My)'))
    if dv == 'google':
        try: o_ = giong_google(kb, thu_muc, log); log('🎤 Giọng đã dùng: Google (nữ)'); return o_
        except Exception as e: ly_do.append(f'Google: {str(e)[:150]}'); log(f'Giọng Google lỗi: {e}'); ten = 'vi-VN-NamMinhNeural' if nam else 'vi-VN-HoaiMyNeural'
    else:
        try: o_ = giong_edge(kb, ten, thu_muc, log); log('🎤 Giọng đã dùng: Microsoft ' + ten.split('|')[0].replace('vi-VN-', '').replace('Neural', '') + (' – vì ' + ly_do[0].split(':')[0] + ' lỗi (xem 📜 Nhật ký)' if ly_do else '')); return o_
        except Exception as e:
            m = str(e); ly_do.append(f'Microsoft: {m[:160]}')
            if '403' in m or 'Invalid response status' in m: log('  (Microsoft từ chối kết nối – hay gặp khi ĐỒNG HỒ máy tính sai giờ/ngày, hoặc edge-tts cũ)')
        try:
            log('→ thử giọng Google (nữ)…'); o_ = giong_google(kb, thu_muc, log); log('🎤 Giọng đã dùng: Google (nữ) – vì Microsoft lỗi'); return o_
        except Exception as e: ly_do.append(f'Google: {str(e)[:150]}')
    try:
        log('→ thử giọng tiếng Việt có sẵn trong Windows…'); o_ = giong_windows(kb, thu_muc, nam); log('🎤 Giọng đã dùng: Windows – vì Microsoft/Google lỗi'); return o_
    except Exception as e: ly_do.append(f'Windows: {str(e)[:150]}')
    log('⚠ VIDEO KHÔNG CÓ GIỌNG ĐỌC – ' + ' | '.join(ly_do)); return []

from ffmpeg_tim import do_dai, ffmpeg as tim_ffmpeg
# ---------------- 3. KHUNG HINH ----------------
def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3

def chuan_bi_nen(paths, mau, do_toi, ve_san=False):
    NEN1, NEN2, _, _ = D.BANG_MAU.get(mau, D.BANG_MAU['Xanh navy'])
    out = []
    for p in paths:
        try:
            from cat_anh import cat
            a = cat(Image.open(p).convert('RGB'), int(W * 1.12), int(H * 1.12), 0.3)
            a = Image.blend(a, Image.new('RGB', a.size, (0, 0, 0)), max(0.2, min(0.85, do_toi / 100 - 0.15)))
            out.append(a)
        except Exception: pass
    if not out:   # khong co anh -> moi canh 1 nen ve san khac kieu
        from nen_dep import KIEU
        ks = KIEU[:]; random.shuffle(ks)
        out = [D.nen_ve(int(W * 1.12), int(H * 1.12), mau, kieu=k) for k in ks]
    return out

def nen_zoom(a, k, huong):
    z = 1.12 - 0.1 * k if huong else 1.02 + 0.1 * k          # zoom vao / zoom ra
    w, h = int(W * z), int(H * z)
    x, y = (a.width - w) // 2, (a.height - h) // 2
    return a.crop((x, y, x + w, y + h)).resize((W, H), Image.BILINEAR)

def chuyen_canh(a, b_, k, kieu='mo'):
    """Chuyen canh kieu CapCut: mo (cross-fade), truot (day ngang), truot_doc (day len), phong (phong to tu canh cu)."""
    k = ease(k)
    if kieu == 'truot':   # canh cu day sang trai, canh moi vao tu phai
        dx = max(1, int(W * k)); out = Image.new('RGB', (W, H))
        if dx < W: out.paste(a.crop((dx, 0, W, H)), (0, 0))
        out.paste(b_.crop((0, 0, dx, H)), (W - dx, 0)); return out
    if kieu == 'truot_doc':   # canh moi day len tu duoi
        dy = max(1, int(H * k)); out = Image.new('RGB', (W, H))
        if dy < H: out.paste(a.crop((0, dy, W, H)), (0, 0))
        out.paste(b_.crop((0, 0, W, dy)), (0, H - dy)); return out
    if kieu == 'phong':
        z = 1 + 0.25 * k; w, h = int(W / z), int(H / z)
        x, y = (W - w) // 2, (H - h) // 2
        return Image.blend(a.crop((x, y, x + w, y + h)).resize((W, H), Image.BILINEAR), b_, k)
    return Image.blend(a, b_, k)

def bo_cuc_chu(chu, lon=False, vung=None):
    d = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    co_ds = ((92, 84, 76, 68) if lon else (72, 66, 60, 54)) if not vung else ((74, 68, 62, 56) if lon else (60, 56, 52, 48, 44))
    toi_da = (5 if lon else 6) if not vung else max(3, int((vung[1] - vung[0]) / 70))
    for co in co_ds:
        f = D.font('x', co); ls = D.bo(d, chu, f, W - 130)
        if len(ls) <= toi_da: break
    ls = ls[:toi_da + 1]
    lh = int(f.size * 1.28)
    y0 = (H - lh * len(ls)) // 2 if not vung else int(vung[0] + max(0, (vung[1] - vung[0] - lh * len(ls)) / 2))
    return f, ls, lh, y0

def ve_hop(lop, chu, lon=False, vung=None):
    """Kieu phu de 'hop nen toi': ve khung bo goc mo phia sau chu (len lop RGBA tinh cua canh)."""
    if not chu: return
    f, ls, lh, y0 = bo_cuc_chu(chu, lon, vung)
    d = ImageDraw.Draw(lop)
    rong = max(d.textlength(ln, font=f) for ln in ls)
    d.rounded_rectangle([(W - rong) / 2 - 36, y0 - 22, (W + rong) / 2 + 36, y0 + lh * len(ls) + 4], 28, fill=(0, 0, 0, 165))

def ve_chu(im, chu, t, NHAN, lon=False, vung=None, kara=None):
    """vung = (tren, duoi): ve chu can giua trong khoang nay (che do anh-the); None = giua man hinh.
    kara = 0..1 tien do loi doc -> kieu karaoke: chu da doc trang, chu dang doc to nen mau, chu sap doc xam."""
    d = ImageDraw.Draw(im)
    f, ls, lh, y0 = bo_cuc_chu(chu, lon, vung)
    tong_tu = sum(len(ln.split(' ')) for ln in ls); dang = int(kara * tong_tu) if kara is not None else -1
    stt = 0
    for j, ln in enumerate(ls):
        a = ease((t - 0.18 * j) / 0.45)
        if a <= 0: continue
        dy = int(40 * (1 - a)); tu = ln.split(' ')
        wsum = d.textlength(ln, font=f); x = (W - wsum) / 2; sp = d.textlength(' ', font=f)
        for w_ in tu:
            so = SO_RE.match(w_.strip(',.:;')) or re.search(r'\d', w_)
            mau = NHAN if so else D.WHITE
            ww = d.textlength(w_, font=f)
            if kara is not None:
                if stt == dang:   # chu dang doc: to nen mau nhan, chu toi
                    d.rounded_rectangle([x - 8, y0 + j * lh + dy - 2, x + ww + 8, y0 + j * lh + dy + f.size * 1.18], 12, fill=NHAN)
                    mau = (20, 20, 20)
                elif stt > dang: mau = (175, 175, 175) if not so else tuple(int(c * 0.75) for c in NHAN)
            mau = tuple(int(v * a) for v in mau)
            d.text((x, y0 + j * lh + dy), w_, font=f, fill=mau, stroke_width=0 if (kara is not None and stt == dang) else 3, stroke_fill=(0, 0, 0))
            x += ww + sp; stt += 1
    return y0 + lh * len(ls)

def _bo_goc(w, h, r):
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=255); return m

def chuan_bi_the(item, do_toi):
    """Canh kieu video tin tuc: nen = chinh anh phong to lam mo + toi; anh that dat giua (khong cat mat noi dung), bo goc, zoom cham.
    item = {'p', 'vung'}: vung = phan anh can phong to (con so trong bang/bieu do)."""
    from PIL import ImageFilter
    a = Image.open(item['p']).convert('RGB')
    if item.get('vung'):
        x0, y0, x1, y1 = item['vung']; a = a.crop((int(x0 * a.width), int(y0 * a.height), int(x1 * a.width), int(y1 * a.height)))
    # nen mo
    k = max(W * 1.12 / a.width, H * 1.12 / a.height)
    nen = a.resize((int(a.width * k) + 1, int(a.height * k) + 1), Image.BILINEAR)
    x, y = (nen.width - int(W * 1.12)) // 2, (nen.height - int(H * 1.12)) // 2
    nen = nen.crop((x, y, x + int(W * 1.12), y + int(H * 1.12))).filter(ImageFilter.GaussianBlur(38))
    nen = Image.blend(nen, Image.new('RGB', nen.size, (0, 0, 0)), max(0.35, min(0.75, do_toi / 100)))
    # the anh: vua khung toi da 960 x 900, giu ti le
    tw, th = W - 120, int(H * (0.47 if a.width >= a.height else 0.42))
    s = min(tw / a.width, th / a.height)
    cw, ch = int(a.width * s), int(a.height * s)
    big = a.resize((int(cw * 1.08) + 2, int(ch * 1.08) + 2), Image.LANCZOS)
    top = 260 if ch < th * 0.85 else 230
    return {'nen': nen, 'big': big, 'cw': cw, 'ch': ch, 'x': (W - cw) // 2, 'y': top, 'mask': _bo_goc(cw, ch, 26),
            'vien': _bo_goc(cw + 12, ch + 12, 30)}

def _cua_so(k, kieu, bw, bh, vw0, vh0):
    """Vi tri/khung nhin theo kieu chuyen dong (kieu ProShow): tra ve (x, y, vw, vh) tren anh lon."""
    k = ease(k)
    if kieu == 'zoom_ra': z = 1.08 - 0.08 * k
    elif kieu in ('dung_yen',): z = 1.0
    elif kieu in ('lia_trai', 'lia_phai', 'lia_len', 'lia_xuong'): z = 1.06
    else: z = 1.0 + 0.035 * k if kieu in ('', 'tu_dong', None) else 1.0 + 0.08 * k   # zoom_vao manh hon
    vw, vh = int(vw0 / z), int(vh0 / z)
    cx, cy = (bw - vw) / 2, (bh - vh) / 2
    if kieu == 'lia_trai': cx = (bw - vw) * (1 - k)          # anh troi sang trai
    elif kieu == 'lia_phai': cx = (bw - vw) * k
    elif kieu == 'lia_len': cy = (bh - vh) * (1 - k)
    elif kieu == 'lia_xuong': cy = (bh - vh) * k
    return int(cx), int(cy), vw, vh

def ve_the(im, T, k, kieu='tu_dong'):
    """Dan the anh len khung, k = 0..1 tien do canh; kieu = chuyen dong (zoom vao/ra, lia trai/phai/len/xuong, dung yen)."""
    bw, bh = T['big'].size
    x, y, vw, vh = _cua_so(k, kieu, bw, bh, int(T['cw'] * 1.08), int(T['ch'] * 1.08))
    crop = T['big'].crop((x, y, x + vw, y + vh)).resize((T['cw'], T['ch']), Image.BILINEAR)
    bong = Image.new('RGB', (T['cw'] + 12, T['ch'] + 12), (255, 255, 255))
    im.paste(bong, (T['x'] - 6, T['y'] - 6), T['vien'])
    im.paste(crop, (T['x'], T['y']), T['mask'])
    return im

def chuan_bi_phu(p, do_toi):
    """Bo cuc 'phu kin man hinh': anh cat vua 9:16 GIU MAT NGUOI (cat_anh), lam toi nhe de doc chu."""
    try:
        import cat_anh
        a = cat_anh.cat(Image.open(p).convert('RGB'), int(W * 1.12), int(H * 1.12), 0.4)
    except Exception:
        a = Image.open(p).convert('RGB'); k = max(W * 1.12 / a.width, H * 1.12 / a.height)
        a = a.resize((int(a.width * k) + 1, int(a.height * k) + 1)); x, y = (a.width - int(W * 1.12)) // 2, (a.height - int(H * 1.12)) // 2
        a = a.crop((x, y, x + int(W * 1.12), y + int(H * 1.12)))
    return Image.blend(a, Image.new('RGB', a.size, (0, 0, 0)), max(0.2, min(0.6, do_toi / 100 - 0.15)))

def phu_zoom(a, k, kieu):
    x, y, vw, vh = _cua_so(k, kieu, a.width, a.height, W, H) if kieu not in ('', 'tu_dong', None) else (None,) * 4
    if x is None: return nen_zoom(a, k, 0)
    return a.crop((x, y, x + vw, y + vh)).resize((W, H), Image.BILINEAR)

def video_ngan(b, tt, out, key='', giong='edge:vi-VN-HoaiMyNeural', khoa_giong=None, thu_muc_nen='', thu_muc_nhac='', mau='Xanh navy', do_toi=70, ten_trang='', log=print, kieu_nen='', dung_kho_anh=False, media_them=(), am_nhac=12, nhac_bd=0.0, ke_tay=None, hieu_ung=None, tim_anh_mang=True,
               kb_san=None, mp3_san=None, ke_san=None, thu_tu_tay=None, chat_luong=''):
    """Video tu 1 bai bao: viet kich ban -> chon nen -> dung. kb_san/mp3_san: kich ban + giong doc da lam san o chuong trinh chinh."""
    if kb_san: kb = kb_san
    else: log('Viết kịch bản…'); kb = kich_ban(b, tt, key)
    anh = []
    if thu_muc_nen and os.path.isdir(thu_muc_nen):
        ds = [os.path.join(thu_muc_nen, f) for f in os.listdir(thu_muc_nen) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp', '.mp4', '.mov'))]
        random.shuffle(ds); anh = ds[:len(kb)]
    if not anh and not kieu_nen.startswith('Pexels') and not kieu_nen.startswith('Nền vẽ'):
        try:   # MOI CANH 1 ANH: anh trong bai + Gemini chon + Pexels bu (mien phi)
            import anh_video
            if thu_tu_tay:   # chu trang tu xep thu tu anh: anh #1 -> canh 1, #2 -> canh 2… (thieu anh -> the so lieu)
                log(f'✋ Xếp ảnh ĐÚNG THỨ TỰ mày chọn ({len(thu_tu_tay)} ảnh / {len(kb)} cảnh)'); ke = anh_video.ke_theo_thu_tu(kb, thu_tu_tay, mau, log)
            else: ke = ke_san if ke_san is not None else anh_video.chon_anh_cho_canh(b, kb, key, log, dung_kho_anh, mau, media_them, tim_anh_mang)
            ke = ap_ke_tay(ke, ke_tay, log)
            if any(ke):
                return dung_video(kb, out, ke, giong, khoa_giong, thu_muc_nhac, mau, do_toi, ten_trang, '', log, mp3_san=mp3_san, am_nhac=am_nhac, nhac_bd=nhac_bd, hieu_ung=hieu_ung, chat_luong=chat_luong)
        except Exception as e: log(f'Chọn ảnh từng cảnh lỗi → dùng ảnh đại diện: {str(e)[:120]}')
    if not anh and D.anh_bai_bao(b): anh = [D.anh_bai_bao(b)]
    clips = []
    if kieu_nen.startswith('Pexels'):
        import pexels
        if pexels.KHOA:
            log('Tìm clip nền trên Pexels…'); clips = pexels.clip_theo_tin(b, min(3, len(kb))); log(f'  lấy được {len(clips)} clip')
        if not clips and not anh:
            p0 = pexels.anh_theo_tin(b) if pexels.KHOA else ''
            anh = [p0] if p0 else []
    chan = 'Clip: Pexels' if clips else ''
    if ke_tay and any(ke_tay):   # co gan tay ma che do nen khac -> van theo gan tay cho canh do
        import anh_video
        auto = [{'clip': (clips or anh)[i % len(clips or anh)]} if (clips and (clips or anh)) else ({'p': (clips or anh)[i % len(clips or anh)], 'vung': None} if (clips or anh) else None) for i in range(len(kb))]
        return dung_video(kb, out, ap_ke_tay(auto, ke_tay, log), giong, khoa_giong, thu_muc_nhac, mau, do_toi, ten_trang, chan, log, mp3_san=mp3_san, am_nhac=am_nhac, nhac_bd=nhac_bd, hieu_ung=hieu_ung, chat_luong=chat_luong)
    return dung_video(kb, out, clips or anh, giong, khoa_giong, thu_muc_nhac, mau, do_toi, ten_trang, chan, log, mp3_san=mp3_san, am_nhac=am_nhac, nhac_bd=nhac_bd, hieu_ung=hieu_ung, chat_luong=chat_luong)

def ap_ke_tay(ke, ke_tay, log=print):
    """Gan tay (cua so Dung chi tiet) de len ke hoach tu dong: ke_tay[i] = duong dan anh/clip hoac None (= tu dong)."""
    if not ke_tay: return ke
    ke = list(ke) + [None] * max(0, len(ke_tay) - len(ke))
    n = 0
    for i, p in enumerate(ke_tay):
        if p and os.path.exists(p):
            ke[i] = {'clip': p} if p.lower().endswith(('.mp4', '.mov', '.m4v', '.webm', '.avi', '.mkv')) else {'p': p, 'vung': None}; n += 1
    if n: log(f'✋ {n} cảnh dùng ảnh/clip mày gán tay')
    return ke

def dung_video(kb, out, media=(), giong='edge:vi-VN-HoaiMyNeural', khoa_giong=None, thu_muc_nhac='', mau='Xanh navy', do_toi=70,
               ten_trang='', chan='', log=print, theo_thu_tu=False, mp3_san=None, am_nhac=12, nhac_bd=0.0, hieu_ung=None, chat_luong=''):
    """kb = [{'chu': chu tren man hinh, 'doc': cau doc}], media = anh (.jpg/.png) va/hoac clip (.mp4) lam nen, canh i dung media[i]."""
    global RFPS
    CL = CHAT_LUONG.get(chat_luong) or CHAT_LUONG[CL_MAC_DINH]
    NHAP = CL['preset'] == 'ultrafast'
    RFPS = CL['rfps']
    log(f'🎞 Chế độ lưu: {chat_luong or CL_MAC_DINH}')
    t_bd = time.time()
    ff = tim_ffmpeg(log)
    tmp = tempfile.mkdtemp(prefix='vid_')
    try:
        if mp3_san is not None: mp3 = [m if (m and os.path.exists(m)) else None for m in mp3_san]   # giong da tao o chuong trinh chinh
        else: mp3 = None
        if mp3 is not None:
            mp3 = list(mp3) + [None] * max(0, len(kb) - len(mp3))
            for i_, c_ in enumerate(kb):   # canh long tieng bang file ghi am cua minh (co the chi lay 1 doan)
                if c_.get('am_rieng') and os.path.isfile(c_['am_rieng']):
                    if c_.get('am_bd') or c_.get('am_kt'):
                        o_ = os.path.join(tmp, f'long_tieng_{i_}.wav')
                        r_ = subprocess.run([ff, '-y', '-loglevel', 'error'] + (['-ss', f"{float(c_.get('am_bd') or 0):.2f}"]) +
                                            (['-to', f"{float(c_['am_kt']):.2f}"] if c_.get('am_kt') else []) + ['-i', c_['am_rieng'], '-vn', '-ac', '2', '-ar', '44100', o_],
                                            capture_output=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                        mp3[i_] = o_ if os.path.exists(o_) else c_['am_rieng']
                    else: mp3[i_] = c_['am_rieng']
        if mp3 is None: log('Tạo giọng đọc…' if giong else 'Không dùng giọng đọc'); mp3 = doc_giong(kb, giong, tmp, khoa_giong, log)
        dur = []
        for i, c in enumerate(kb):
            g = do_dai(mp3[i]) if i < len(mp3) and mp3[i] else 0
            if c.get('giay'): dur.append(max(float(c['giay']), g + 0.5 if g else 0, 0.8)); continue   # canh chen tay: thoi luong co dinh
            dur.append(max(2.8, g + 0.5) if g else max(2.8, 1.2 + len(c.get('chu') or '') / 14))
        EMO = re.compile('[\U0001F000-\U0001FFFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u20E3]')
        for c in kb:   # font khong ve duoc emoji -> o vuong; bo emoji khoi chu tren man hinh (giong doc khong doi)
            if c.get('chu'): c['chu'] = re.sub(r'\s{2,}', ' ', EMO.sub('', c['chu'])).strip()
        THE, CLIP_CANH, PHU = {}, {}, {}
        if media and any(isinstance(x, dict) for x in media):   # che do moi canh 1 the anh
            for i_, it in enumerate(media):
                if it and it.get('clip') and os.path.exists(it['clip']): CLIP_CANH[i_] = it['clip']; continue
                if it and os.path.exists(it.get('p', '')) and i_ < len(kb) and kb[i_].get('bo_cuc') == 'phu':
                    try: PHU[i_] = chuan_bi_phu(it['p'], do_toi)
                    except Exception as e: log(f'  ảnh cảnh {i_ + 1} lỗi: {str(e)[:60]}')
                    continue
                if it and os.path.exists(it.get('p', '')):
                    try: THE[i_] = chuan_bi_the(it, do_toi)
                    except Exception as e: log(f'  ảnh cảnh {i_ + 1} lỗi: {str(e)[:60]}')
            media = []
        media = [m for m in media if m and os.path.exists(m)]
        la_clip = lambda m: m.lower().endswith(('.mp4', '.mov', '.m4v', '.webm', '.avi'))
        anh = [m for m in media if not la_clip(m)]
        NENS = chuan_bi_nen(anh, mau, do_toi); nen_cua = {m: NENS[j] for j, m in enumerate(anh) if j < len(NENS)}
        toi = max(0.25, min(0.8, do_toi / 100 - 0.1))
        NHAN = D.BANG_MAU.get(mau, D.BANG_MAU['Xanh navy'])[3]
        HU = dict(hieu_ung or {})
        kieu_pd, kieu_cc = HU.get('phu_de', 'thuong'), HU.get('chuyen', 'mo')
        LOGO = None
        if HU.get('logo') and os.path.isfile(HU['logo']):
            try:
                LOGO = Image.open(HU['logo']).convert('RGBA'); LOGO.thumbnail((int(HU.get('co_logo', 170)), int(HU.get('co_logo', 170))))
            except Exception: LOGO = None
        g_dai = [do_dai(mp3[i]) if i < len(mp3) and mp3[i] else 0 for i in range(len(kb))]
        tong = sum(dur); log(f'Dựng {len(kb)} cảnh, {tong:.0f} giây…' + (' – ⚡ BẢN NHÁP NHANH (540p) – ưng rồi chọn chế độ Đẹp / Cao nhất, tạo lại bản để đăng' if NHAP else ''))
        vid = os.path.join(tmp, 'v.mp4')
        p = subprocess.Popen([ff, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(RFPS), '-i', '-',
                              '-r', str(FPS), *(['-vf', f"scale={CL['scale']}:flags=lanczos"] if CL['scale'] else []), '-preset', CL['preset'], '-crf', str(CL['crf']),
                              '-pix_fmt', 'yuv420p', vid],
                             stdin=subprocess.PIPE, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        da_qua, truoc, tong_khung, da_ve, moc = 0.0, None, sum(int(x * RFPS) for x in dur), 0, 0
        den = Image.new('RGB', (W, H), (0, 0, 0))
        for i, c in enumerate(kb):
            m = media[i % len(media)] if media else ''
            nen = nen_cua.get(m) or NENS[i % len(NENS)]; n = int(dur[i] * RFPS)
            cc_canh = c.get('chuyen') or kieu_cc
            if cc_canh == 'ngau': cc_canh = random.choice(['mo', 'truot', 'phong', 'truot_doc'])
            cd = c.get('chuyen_dong') or 'tu_dong'
            clip = None
            if CLIP_CANH.get(i): m = CLIP_CANH[i]
            if m and la_clip(m):
                import pexels
                clip = pexels.DocClip(m, W, H, RFPS, float(c.get('clip_bd') or 0))
            # lop chu dau/cuoi trang + lop chu day du: ve 1 lan cho ca canh
            hf = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dh = ImageDraw.Draw(hf)
            if ten_trang:
                dh.text((W // 2, 150), ten_trang.upper(), font=D.font('b', 36), anchor='mm', fill=NHAN, stroke_width=2, stroke_fill=(0, 0, 0))
            if chan: dh.text((W // 2, H - 170), chan, font=D.font('b', 30), anchor='mm', fill=(220, 220, 220), stroke_width=2, stroke_fill=(0, 0, 0))
            if LOGO is not None:   # logo / watermark goc tren
                gx = W - LOGO.width - 40 if HU.get('goc_logo', 'phai') == 'phai' else 40
                hf.paste(LOGO, (gx, 40), LOGO)
            T = THE.get(i)
            vung_chu = (T['y'] + T['ch'] + 50, H - 230) if T else None
            if T: nen = T['nen']
            if kieu_pd == 'hop' and c.get('chu'): ve_hop(hf, c['chu'], lon=(i == 0), vung=vung_chu)
            day_du = hf.copy()
            so_dong = 0
            if c.get('chu'):
                ve_chu(day_du, c['chu'], 99, NHAN, lon=(i == 0), vung=vung_chu)
                so_dong = min(7, len(D.bo(ImageDraw.Draw(den), c['chu'], D.font('x', 54), W - 150)))
            xong = 0.18 * max(0, so_dong - 1) + 0.5
            for fi in range(n):
                t = fi / RFPS
                k = clip.khung() if clip else None
                if k: im = Image.blend(k, den, toi)
                elif PHU.get(i) is not None: im = phu_zoom(PHU[i], t / dur[i], cd)
                else: im = nen_zoom(nen, t / dur[i], i % 2)
                if T: ve_the(im, T, t / dur[i], cd)
                if kieu_pd == 'karaoke' and c.get('chu') and g_dai[i] and i > 0:   # karaoke: to tung chu theo giong doc
                    im.paste(hf, (0, 0), hf); ve_chu(im, c['chu'], max(t, xong), NHAN, lon=False, vung=vung_chu, kara=max(0.0, min(0.999, (t - 0.25) / g_dai[i])))
                elif t >= xong or not c.get('chu'):
                    im.paste(day_du, (0, 0), day_du)
                else:
                    im.paste(hf, (0, 0), hf); ve_chu(im, c['chu'], t, NHAN, lon=(i == 0), vung=vung_chu)
                ImageDraw.Draw(im).rectangle([0, 0, int(W * (da_qua + t) / tong), 12], fill=NHAN)   # thanh tien do
                if truoc is not None and fi < 5 and cc_canh != 'cat': im = chuyen_canh(truoc, im, (fi + 1) / 5, cc_canh)
                p.stdin.write(im.tobytes()); da_ve += 1
                pt = int(100 * da_ve / max(1, tong_khung))
                if pt >= moc + 10: moc = pt - pt % 10; log(f'Đang dựng video… {moc}%')
            truoc = im; da_qua += dur[i]
            if clip: clip.dong()
        p.stdin.close(); p.wait()
        # ---- am thanh: giong doc dat dung dau moi canh + nhac nen nho ----
        nhac = ''
        if thu_muc_nhac and os.path.isdir(thu_muc_nhac):
            ds = [os.path.join(thu_muc_nhac, f) for f in os.listdir(thu_muc_nhac) if f.lower().endswith(('.mp3', '.m4a', '.wav', '.aac', '.ogg'))]
            nhac = random.choice(ds) if ds else ''
        elif thu_muc_nhac and os.path.isfile(thu_muc_nhac): nhac = thu_muc_nhac
        cmd = [ff, '-y', '-loglevel', 'error', '-i', vid]; loc, nhan_a, bd = [], [], 0.0
        so_vao = 0
        for i, m in enumerate(mp3):
            if i >= len(dur): break
            if m:
                so_vao += 1; cmd += ['-i', m]; ms = int(bd * 1000) + 250
                loc.append(f'[{so_vao}:a]adelay={ms}|{ms},aformat=channel_layouts=stereo[g{i}]'); nhan_a.append(f'[g{i}]')
            bd += dur[i]
        if nhac:
            k = so_vao + 1; cmd += ['-stream_loop', '-1', '-i', nhac]
            co_giong = any(mp3)
            am = max(0.0, min(2.0, float(am_nhac) / 100.0)) if am_nhac is not None else (0.12 if co_giong else 0.6)
            bd_ms = int(max(0.0, float(nhac_bd or 0)) * 1000)
            loc.append(f'[{k}:a]volume={am:.3f},afade=t=in:st=0:d=1.5,adelay={bd_ms}|{bd_ms},afade=t=out:st={max(0, tong - 2):.2f}:d=2,aformat=channel_layouts=stereo[nh]'); nhan_a.append('[nh]')
            log(f'🎵 Nhạc nền: {os.path.basename(nhac)} – âm lượng {int(am * 100)}% so với giọng, bắt đầu từ giây {bd_ms / 1000:g}')
        giong_nh = [x for x in nhan_a if x != '[nh]']
        if not nhan_a:
            cmd += ['-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo']; loc.append('[1:a]anull[a]')
        elif HU.get('giam_nhac', True) and nhac and giong_nh:   # tu giam nhac khi co giong doc (ducking)
            loc.append(''.join(giong_nh) + f'amix=inputs={len(giong_nh)}:duration=longest:normalize=0,asplit=2[gv][gk]')
            loc.append('[nh][gk]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=500[nhd]')
            loc.append('[gv][nhd]amix=inputs=2:duration=longest:normalize=0[a]')
            log('🎚 Tự giảm nhạc khi có giọng đọc')
        else:
            loc.append(''.join(nhan_a) + f'amix=inputs={len(nhan_a)}:duration=longest:normalize=0[a]')
        cmd += ['-filter_complex', ';'.join(loc), '-map', '0:v', '-map', '[a]', '-t', f'{tong:.2f}',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', CL['ab'], '-movflags', '+faststart', out]
        r = subprocess.run(cmd, capture_output=True, text=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if r.returncode: raise RuntimeError('ffmpeg ghép tiếng lỗi: ' + r.stderr[-300:])
        log(f'✓ Video xong{" (NHÁP)" if NHAP else ""}: {os.path.basename(out)} ({tong:.0f}s) – dựng mất {round(time.time() - t_bd)} giây')
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

def kich_ban_tu_chu(van_ban, tieu_de=''):
    """Moi doan (cach nhau dong trong, hoac moi dong) = 1 canh. Viet 'chu hien | cau doc' neu muon chu hien khac cau doc."""
    doan = [x.strip() for x in re.split(r'\n\s*\n', van_ban.strip()) if x.strip()]
    if len(doan) <= 1: doan = [x.strip() for x in van_ban.strip().split('\n') if x.strip()]
    kb = [{'chu': tieu_de, 'doc': tieu_de}] if tieu_de else []
    for x in doan:
        x = ' '.join(x.split())
        if '|' in x:
            a, b_ = x.split('|', 1); kb.append({'chu': a.strip(), 'doc': b_.strip() or a.strip()})
        else:   # doan dai -> tach tung cau thanh tung canh (chu tren man hinh khop giong doc, khong bi dai)
            cau = [c.strip() for c in re.split(r'(?<=[.!?…])\s+', x) if c.strip()] if len(x) > 160 else [x]
            tach = []
            for c in cau:   # 1 cau QUA dai (>260 ky tu) -> cat 1 lan o dau phay gan giua nhat (2 ve deu du nghia)
                if len(c) <= 260: tach.append(c); continue
                vt = [m.end() for m in re.finditer(r',\s+', c) if 80 <= m.end() <= len(c) - 80]
                if not vt: tach.append(c); continue
                k_ = min(vt, key=lambda x: abs(x - len(c) / 2)); tach += [c[:k_].strip().rstrip(',') + '…', c[k_:].strip()]
            cau = tach
            gop = []
            for c in cau:
                if gop and len(gop[-1]) + len(c) < 150: gop[-1] += ' ' + c
                else: gop.append(c)
            kb += [{'chu': D.rut(c, 270), 'doc': c} for c in gop]
    return kb


# ---------------- CHAY O TIEN TRINH RIENG (khong lam do cua so tool) ----------------
def chay_rieng(ham, kw, log=print):
    """Chay video_ngan / dung_video o tien trinh Python rieng, chuyen dong trang thai ve log. Tra ve duong dan video."""
    import pexels
    job = os.path.join(tempfile.gettempdir(), f'job_video_{os.getpid()}_{int(time.time() * 1000)}.json')
    kw = dict(kw); kw.pop('log', None)
    # Tao kich ban + GIONG DOC ngay o chuong trinh chinh (giong cac ban truoc – chay on dinh hon o tien trinh rieng)
    thu_giong = tempfile.mkdtemp(prefix='giong_')
    if ham == 'video_ngan' and not kw.get('kb_san'):
        log('Viết kịch bản…'); kw['kb_san'] = kich_ban(kw['b'], kw['tt'], kw.get('key', ''))
    kb_ = kw.get('kb_san') if ham == 'video_ngan' else kw.get('kb')
    # CHON ANH cho tung canh (tim anh mang, Gemini xem anh) CHAY CUNG LUC voi TAO GIONG DOC -> do cho
    t_anh, kq_anh = None, {}
    kn = kw.get('kieu_nen', '') or ''
    if ham == 'video_ngan' and not kw.get('thu_tu_tay') and not (kw.get('thu_muc_nen') and os.path.isdir(kw['thu_muc_nen'])) and not kn.startswith('Pexels') and not kn.startswith('Nền vẽ'):
        import threading
        def _chon():
            try:
                import anh_video
                kq_anh['ke'] = anh_video.chon_anh_cho_canh(kw['b'], kb_, kw.get('key', ''), log, kw.get('dung_kho_anh', False), kw.get('mau', 'Xanh navy'),
                                                          kw.get('media_them') or (), kw.get('tim_anh_mang', True))
            except Exception as e: log(f'Chọn ảnh từng cảnh lỗi: {str(e)[:120]}')
        t_anh = threading.Thread(target=_chon, daemon=True); t_anh.start()
    t0 = time.time()
    if kw.get('giong') and kw.get('mp3_san') is None:
        kb_doc = [dict(c, doc=' ', chu='') if (c.get('im_lang') or c.get('am_rieng')) else c for c in kb_]   # canh im lang / long tieng file rieng: khong tao giong AI
        log('Tạo giọng đọc…'); kw['mp3_san'] = doc_giong(kb_doc, kw['giong'], thu_giong, kw.get('khoa_giong'), log)
    elif not kw.get('giong'): kw['mp3_san'] = []
    if t_anh:
        t_anh.join()
        if kq_anh.get('ke') is not None: kw['ke_san'] = kq_anh['ke']
    log(f'⏱ Giọng đọc + chọn ảnh (chạy song song): {time.time() - t0:.0f}s – bắt đầu dựng hình…')
    json.dump({'ham': ham, 'kw': kw, 'pexels': pexels.KHOA}, open(job, 'w', encoding='utf-8'), ensure_ascii=False)
    py = sys.executable
    if py.lower().endswith('pythonw.exe') and os.path.exists(py[:-5] + '.exe'): py = py[:-5] + '.exe'
    pr = subprocess.Popen([py, '-u', os.path.abspath(__file__), '--job', job], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          cwd=os.path.dirname(os.path.abspath(__file__)), creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
                          env=dict(os.environ, PYTHONIOENCODING='utf-8'))
    ket, cuoi = '', []
    for dong in iter(pr.stdout.readline, b''):
        t = dong.decode('utf-8', 'ignore').rstrip()
        if not t: continue
        if t.startswith('@@KET@@'): ket = t[7:]
        else: cuoi = (cuoi + [t])[-6:]; log(t)
    pr.wait()
    try: os.remove(job)
    except Exception: pass
    shutil.rmtree(thu_giong, ignore_errors=True)
    if pr.returncode or not ket: raise RuntimeError('dựng video lỗi: ' + ' / '.join(cuoi[-3:]))
    return ket

def _chay_job(job):
    import pexels
    j = json.load(open(job, encoding='utf-8')); pexels.KHOA = pexels.khoa_hop_le(j.get('pexels', ''))
    kw = j['kw']; kw['log'] = lambda s: print(s, flush=True)
    out = (video_ngan if j['ham'] == 'video_ngan' else dung_video)(**kw)
    print('@@KET@@' + out, flush=True)

if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--job':
        _chay_job(sys.argv[2]); sys.exit(0)
    b = D.lay_bai(sys.argv[1]); chu, tt = D.viet_bai(b, 'Phân tích nhanh')
    print(video_ngan(b, tt, 'video_thu.mp4'))
