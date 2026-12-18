# -*- coding: utf-8 -*-
"""
TÓM TẮT TIN CK – trạm biên tập tin chứng khoán (CHẠY ĐỘC LẬP, thư mục riêng TomTatTinCK)
  - Lấy danh sách tin từ bản tin GitHub (.../_state/localStorage.json), tích chọn tin như tab Tin tức
  - ⭐ Chấm tin: Gemini chấm từng tin ĐÁNG ĐỌC / ĐÁNG VIẾT (0–10) + lý do + góc viết gợi ý (cham_tin.py)
  - 2 cách làm: GỘP nhiều tin thành 1 bản tin tổng hợp  |  MỖI TIN 1 BÀI
  - 3 mức: Ngắn gọn / ⚡ Phân tích nhanh / 🔬 Phân tích chuyên sâu (Gemini, có thể tra cứu Google thêm)
  - Viết bài cho: Facebook cá nhân, Nhóm Facebook, Zalo cá nhân, Nhóm Zalo khách hàng (mỗi nơi 1 khuôn riêng)
  - Vẽ ảnh bản tin 4:5 có chỉ số thị trường; đăng Facebook ngay / tự động theo giờ
  - Có sẵn khóa Gemini miễn phí (tự đổi khóa khi hết lượt); đọc bài / viết bài / vẽ ảnh / đăng Facebook nằm trong tt_core.py
Chạy: pythonw tom_tat_tin.py   (cài thư viện + icon: bấm đúp cai_dat_tom_tat.bat)
"""
import os, re, sys, json, time, queue, threading, datetime as dt, subprocess, webbrowser, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE); sys.path.insert(0, HERE)
def _bao_loi_mo(msg):
    import traceback
    try: open(os.path.join(HERE, 'tom_tat_tin_loi.txt'), 'w', encoding='utf-8').write(msg + '\n\n' + traceback.format_exc())
    except Exception: pass
    try:
        import tkinter as _tk; from tkinter import messagebox as _mb
        r = _tk.Tk(); r.withdraw(); _mb.showerror('Tóm Tắt Tin CK', msg); r.destroy()
    except Exception: print(msg)
    sys.exit(1)

try:
    import tt_core as D           # loi xu ly: doc bai, Gemini, viet bai MXH, ve anh, dang Facebook
except Exception as e:
    _bao_loi_mo(f'Thiếu thư viện hoặc file: {e}\n\nChạy lại cai_dat_tom_tat.bat để cài thư viện.')
import cham_tin as CT             # ⭐ cham tin dang doc / dang viet bang Gemini
from PIL import Image, ImageDraw

TEN_APP = 'Tóm Tắt Tin CK'
CH_FILE = os.path.join(HERE, 'tom_tat_tin_cauhinh.json')
KQ_FILE = os.path.join(HERE, 'tom_tat_tin_ketqua.json')
DA_DUNG = os.path.join(HERE, 'tom_tat_tin_da_dung.json')
TU_THEM = os.path.join(HERE, 'tom_tat_tin_link_file.json')
NHOM_MA_HOT = '🔎 Tin mã hot'          # bai lay tren Google News theo ma hot (giu lai khi tai lai ban tin)
NHOM_TU_THEM = ('🔗 Link', '📕 PDF', '📘 Word', '📄 TXT', '📄 File', 'Tự thêm')

def requests_netloc(u):
    from urllib.parse import urlparse
    try: return urlparse(u).netloc
    except Exception: return ''
ICON = os.path.join(HERE, 'icon_tom_tat.ico')
NOI_DANG = list(D.NOI_DANG)        # Facebook cá nhân, Nhóm Facebook / cộng đồng, Zalo cá nhân (nhật ký), Nhóm Zalo khách hàng
MUC = ['Ngắn gọn', 'Phân tích nhanh', 'Phân tích chuyên sâu']
THU = ['THỨ HAI', 'THỨ BA', 'THỨ TƯ', 'THỨ NĂM', 'THỨ SÁU', 'THỨ BẢY', 'CHỦ NHẬT']

CH_MAC_DINH = {
    'key_rieng': '', 'nguon': '', 'cach': 'gop', 'muc': 'Phân tích nhanh', 'tra_cuu': False,
    'noi': ['Facebook cá nhân', 'Nhóm Zalo khách hàng'], 'phong': D.PHONG_MXH[0], 'do_dai': 'Vừa (200–300 từ)',
    've_anh': True, 'mau': 'Xanh navy', 'bieu_tuong': 'Vừa phải',
    'tu_dong': False, 'gio': '07:45, 11:45, 15:20, 20:30', 'nhom_tu_dong': ['Chứng khoán', 'Doanh nghiệp'], 'so_tin_tu_dong': 8,
    'nguon_bc': '', 'dung_pro': False, 'xung': 'Mặc định (theo kiểu bài)', 'goi': 'Mặc định (theo kiểu bài)', 'tu_dang_fb': False, 'dang_thu': True, 'ten_trang': 'Tung Capital', 'phong_cach': '', 'thu_muc': os.path.join(HERE, 'Ban_tin_tong_hop'),
}

# ======================= KHÓA + CẤU HÌNH DÙNG CHUNG =======================
def ch_dang_ca_nhan():   # (ban doc lap) doc cau hinh rieng cua tool
    return D.doc_json(CH_FILE, {})

def khoa_ai(ch):
    """Khóa tự dán (nếu có) > khóa có sẵn của tool. Nhiều khóa -> khoa_ai tự đổi khi hết lượt."""
    k = (ch.get('key_rieng') or '').strip()
    if not k: k = D.KHOA_AI_MAC_DINH + ', ' + D.KHOA_AI_DU_PHONG
    return k

XUNG = ['Mặc định (theo kiểu bài)', 'mình', 'tôi', 'ad', 'em', 'chúng tôi', 'không xưng hô']
GOI = ['Mặc định (theo kiểu bài)', 'anh chị', 'các bạn', 'anh em', 'bạn', 'cả nhà', 'quý nhà đầu tư']

def yc_xung_ho(ch):
    """Yêu cầu xưng hô bắt buộc gửi cho Gemini (rỗng = để AI theo khuôn từng kiểu bài)."""
    x, g = ch.get('xung', XUNG[0]), ch.get('goi', GOI[0])
    if x == XUNG[0] and g == GOI[0]: return ''
    phan = []
    if x == 'không xưng hô': phan.append('viết ở ngôi trung lập, KHÔNG dùng đại từ xưng hô cho người viết (không "tôi", "mình", "em", "ad")')
    elif x != XUNG[0]: phan.append(f'người viết LUÔN xưng "{x}"' + (' (ad = admin của trang)' if x == 'ad' else '') + f'; tuyệt đối không xưng bằng từ khác ("tôi", "mình", "em", "ad"… trừ "{x}")')
    if g != GOI[0]: phan.append(f'gọi người đọc là "{g}"')
    return 'XƯNG HÔ BẮT BUỘC cho toàn bài (cả câu mở, phần góc nhìn và câu chào / câu hỏi cuối bài, thay cả câu mẫu trong khuôn): ' + '; '.join(phan) + '.'

def ap_cau_hinh_chung(ch):
    cd = ch_dang_ca_nhan()
    D.PHONG_CACH['txt'] = '\n'.join(x for x in [ch.get('phong_cach', ''), yc_xung_ho(ch)] if x); D.PHONG_CACH['ap'] = None
    D.TRA_CUU['bat'] = bool(ch.get('tra_cuu'))
    D.UU_TIEN_PRO['bat'] = bool(ch.get('dung_pro'))
    D.KHOA_HIEN['key'] = khoa_ai(ch)
    return cd

def ten_trang():
    return (ch_dang_ca_nhan().get('ten_trang') or D.TEN_MAC_DINH).strip()

# ======================= DỮ LIỆU BẢN TIN =======================
def tai_ban_tin(nguon):
    data = D.doc_ban_tin(nguon or D.BAN_TIN_MAC_DINH)
    tin = D.tat_ca_tin(data)
    co = {x['url'] for x in tin}
    for cp in data.get('cophieu') or []:          # tin rieng tung co phieu trong ban tin (truoc day bi bo sot -> bam ma hot ra danh sach trong)
        for k in ('', '2'):
            u = str(cp.get(f'tin{k}_url') or '')
            if u.startswith('http') and cp.get(f'tin{k}') and u not in co:
                co.add(u)
                tin.append({'nhom': 'Tin cổ phiếu', 'tieude': f"{str(cp.get('ma', '')).upper()}: {' '.join(str(cp.get(f'tin{k}')).split())}", 'url': u,
                            'nguon': cp.get(f'tin{k}_nguon', ''), 'ngay': str(cp.get(f'tin{k}_ngay') or cp.get(f'tin{k}_gio') or ''),
                            'tomtat': cp.get(f'tin{k}_tomtat', ''), 'ma': str(cp.get('ma', '')).upper()})
    for i, x in enumerate(tin): x['tt'] = i
    tai_ban_tin.cophieu = data.get('cophieu') or []
    return tin, data.get('chiso') or [], data.get('nganh') or []

def so(v):
    try: return float(str(v).replace('%', '').replace('+', '').replace(',', '.').strip())
    except Exception: return 0.0

def dong_chiso(c):
    p = so(c.get('pct')); mui = '▲' if p > 0 else '▼' if p < 0 else '■'
    return f"{c.get('chiso', '')} {c.get('diem', '')} {mui} {abs(p):.2f}%".replace('.', ',', 1) if c.get('diem') else str(c.get('chiso', ''))

def boi_canh_thi_truong(chiso, nganh):
    out = []
    if chiso: out.append('Chỉ số: ' + '; '.join(f"{c.get('chiso')} {c.get('diem')} ({c.get('pct')}%), GTGD {c.get('gtgd_ty', '?')} tỷ" for c in chiso[:6]))
    if nganh: out.append('Ngành: ' + '; '.join(f"{n.get('nganh')} {n.get('pct')}%" for n in nganh[:8]))
    return '\n'.join(out) or '(không có)'

def la_hom_nay(ngay):
    h = dt.date.today()
    return str(ngay).startswith(h.strftime('%d/%m')) or str(ngay).startswith(h.strftime('%Y-%m-%d'))

# ======================= GỘP NHIỀU TIN -> 1 BẢN TIN =======================
SCH_GOP = {'type': 'OBJECT', 'properties': {
    'tieude': {'type': 'STRING'}, 'mo_dau': {'type': 'STRING'}, 'tong_quan': {'type': 'STRING'},
    'muc': {'type': 'ARRAY', 'items': {'type': 'OBJECT', 'properties': {'ten': {'type': 'STRING'}, 'y': {'type': 'ARRAY', 'items': {'type': 'STRING'}}}, 'required': ['ten', 'y']}},
    'diem_nhan': {'type': 'ARRAY', 'items': {'type': 'STRING'}}, 'theo_doi': {'type': 'ARRAY', 'items': {'type': 'STRING'}},
    'goc_nhin': {'type': 'STRING'}, 'tacdong': {'type': 'STRING'}, 'ma': {'type': 'ARRAY', 'items': {'type': 'STRING'}}},
    'required': ['tieude', 'tong_quan', 'muc', 'diem_nhan']}

def gop_ban_tin(ds, muc, key, thi_truong, log):
    """ds = [(tin, b, tt)] da phan tich nhanh tung tin. muc chuyen sau -> tong hop day hon + tra cuu Google."""
    sau = muc == 'Phân tích chuyên sâu'
    khoi = []
    for i, (x, b, tt) in enumerate(ds, 1):
        y = '\n'.join(f'   - {v}' for v in (tt.get('y') or [])[:5])
        khoi.append(f"{i}. [{x.get('nhom', '')}] {b.get('tieude') or x['tieude']} ({b.get('nguon') or x.get('nguon', '')}, {x.get('ngay', '')})\n{y}"
                    + (f"\n   Nhận định: {tt['nhandinh']}" if tt.get('nhandinh') else '') + (f"\n   Tác động: {tt.get('tacdong', '')}; mã: {', '.join(tt.get('ma') or [])}"))
    them = ''
    if sau and D.TRA_CUU.get('bat') and not key.startswith('sk-ant'):
        log('🔎 Gemini tra cứu thêm bối cảnh thị trường trên Google…')
        txt, nguon = D.gemini_tra_cuu('Tóm tắt NGẮN (≤150 từ, gạch ý, tiếng Việt) diễn biến thị trường chứng khoán Việt Nam hôm nay và các chủ đề sau: '
                                      + '; '.join((b.get('tieude') or x['tieude'])[:90] for x, b, _ in ds[:8]) + '. Chỉ thông tin có nguồn, ghi thời điểm.', key, log)
        if txt: them = '\nTRA CỨU THÊM (Google):\n' + D.rut(txt, 2000); log('✓ Đã tra cứu' + (': ' + ', '.join(nguon[:3]) if nguon else ''))
    yc = ('4–6 mục, mỗi mục 3–5 ý có số liệu và so sánh; tong_quan 4–5 câu; goc_nhin 4–5 câu gồm 2 kịch bản (tích cực / thận trọng) và điều kiện xác nhận; theo_doi 3–5 mốc cụ thể.'
          if sau else '3–4 mục, mỗi mục 2–3 ý ngắn có số liệu; tong_quan 2–3 câu; goc_nhin 2 câu; theo_doi 2–3 mốc.')
    prompt = f"""Bạn là trưởng phòng phân tích, viết BẢN TIN TỔNG HỢP CHỨNG KHOÁN VIỆT NAM ngày {dt.date.today():%d/%m/%Y} cho nhà đầu tư cá nhân.
DỮ LIỆU THỊ TRƯỜNG TRONG BẢN TIN:
{thi_truong}

{len(ds)} TIN ĐÃ PHÂN TÍCH:
{chr(10).join(khoi)}
{them}

YÊU CẦU:
- GOM THEO CHỦ ĐỀ, nối các tin với nhau (tin này ảnh hưởng tin kia thế nào), KHÔNG liệt kê lại từng tin.
- Mục gợi ý (bỏ mục không có dữ liệu, đặt 1 emoji đầu tên mục): Thị trường & dòng tiền; Vĩ mô – chính sách; Doanh nghiệp nổi bật; Ngành đáng chú ý; Thế giới & hàng hóa; Rủi ro cần lưu ý.
- {yc}
- Mỗi ý ghi mã cổ phiếu liên quan nếu có. Đúng số liệu, không bịa; không khuyến nghị mua/bán cụ thể.
- diem_nhan: đúng 3 ý ngắn nhất (≤ 16 từ, có số) để in lên ảnh.
{D.van_phong('Phân tích chuyên sâu' if sau else 'Phân tích nhanh')}
Trả về JSON: {{"tieude": "tiêu đề bản tin ≤ 14 từ", "mo_dau": "1 câu hook có 1 emoji", "tong_quan": "...", "muc": [{{"ten": "📊 ...", "y": ["..."]}}],
"diem_nhan": ["...", "...", "..."], "theo_doi": ["..."], "goc_nhin": "...", "tacdong": "Tích cực|Tiêu cực|Trung tính", "ma": ["..."]}}"""
    log(f'🤖 Gemini đang gộp {len(ds)} tin thành bản tin ({muc} – ' + ('model mạnh nhất, suy nghĩ kỹ' if sau else 'bản nhẹ, nhanh') + ')…')
    g = D.goi_claude(prompt, key, 6000 if sau else 3500, schema=SCH_GOP, nhe=not sau, manh=sau)
    if not isinstance(g, dict) or not g.get('muc'): raise RuntimeError('AI trả về bản tin rỗng – thử lại')
    log(f"✓ Bản tin xong bằng {D._AI_CUOI.get('model', 'AI')} ({D._AI_CUOI.get('giay', '?')} giây)")
    return g

def chu_ban_tin(g, ds):
    L = [g.get('mo_dau') or ('📌 ' + g.get('tieude', '')), '', g.get('tieude', '').upper(), '', g.get('tong_quan', '')]
    for m in g.get('muc', []):
        if m.get('y'): L += ['', m.get('ten', ''), *[f'▸ {y}' for y in m['y']]]
    if g.get('theo_doi'): L += ['', '👀 Cần theo dõi', *[f'▸ {y}' for y in g['theo_doi']]]
    if g.get('goc_nhin'): L += ['', f"💬 Góc nhìn: {g['goc_nhin']}"]
    L += ['', '🔗 Nguồn: ' + ', '.join(dict.fromkeys((b.get('nguon') or x.get('nguon') or '') for x, b, _ in ds if (b.get('nguon') or x.get('nguon')))),
          '', f'⚠️ {D.MIEN_TRU}', '', ' '.join(['#chungkhoan', '#VNIndex'] + ['#' + re.sub(r'\W', '', m) for m in (g.get('ma') or [])[:5] if m])]
    return '\n'.join(L)

# ======================= ẢNH BẢN TIN 4:5 =======================
def ve_anh_ban_tin(g, chiso, ten, out, mau='Xanh navy', nen_anh=''):
    """nen_anh: ảnh thật (chọn ở 🌐 Quét ảnh mạng) -> đặt nét phía trên, mờ dần vào nền; chữ dời xuống dưới ảnh."""
    W, Hh = 1080, 1350
    NEN1, NEN2, THE, NHAN = D.BANG_MAU.get(mau, D.BANG_MAU['Xanh navy'])
    top = 0
    try: im = Image.blend(D.nen_ve(W, Hh, mau), Image.new('RGB', (W, Hh), NEN1), 0.55)
    except Exception: im = Image.new('RGB', (W, Hh), NEN1)
    if nen_anh and os.path.exists(nen_anh):
        try:
            from cat_anh import cat
            a = Image.open(nen_anh).convert('RGB'); cao = 520
            net = cat(a, W, cao, 0.42); m = Image.new('L', (1, cao))
            for yy in range(cao): m.putpixel((0, yy), int(255 * (1 - max(0, (yy - 300) / (cao - 300)) ** 1.6)))
            im.paste(net, (0, 0), m.resize((W, cao)))
            dm = Image.new('L', (1, 200))   # dai toi tren cung cho ten trang + ngay de doc
            for yy in range(200): dm.putpixel((0, yy), int(170 * (1 - yy / 200)))
            im.paste(Image.new('RGB', (W, 200), (0, 0, 0)), (0, 0), dm.resize((W, 200))); top = 400
        except Exception: top = 0
    d = ImageDraw.Draw(im); F = D.font; X = 64
    h = dt.date.today()
    d.text((X, 70), (ten or 'BẢN TIN').upper(), font=F('x', 34), fill=NHAN)
    d.text((W - X, 70), f'{THU[h.weekday()]} · {h:%d/%m/%Y}', font=F('b', 28), fill=D.MUTED, anchor='ra')
    d.rectangle([X, 124, X + 90, 130], fill=NHAN)
    if not top: d.text((X, 158), 'BẢN TIN CHỨNG KHOÁN', font=F('b', 30), fill=D.MUTED)
    y = top or 206
    ft = F('x', 56 if top else 62)
    for ln in D.bo(d, g.get('tieude', ''), ft, W - 2 * X)[:2 if top else 3]:
        d.text((X, y), ln, font=ft, fill=D.WHITE, stroke_width=2 if top else 0, stroke_fill=(0, 0, 0)); y += 70 if top else 76
    y += 24
    cs = [c for c in chiso if c.get('diem') and 'ngoại' not in str(c.get('chiso', '')).lower()][:4]
    if cs:   # dai chi so: o bo tron, xanh tang / do giam
        gap = 16; bw = (W - 2 * X - gap * (len(cs) - 1)) // len(cs)
        for i, c in enumerate(cs):
            x0 = X + i * (bw + gap); p = so(c.get('pct'))
            mau_p = (46, 204, 113) if p > 0 else (255, 92, 77) if p < 0 else (240, 200, 80)
            d.rounded_rectangle([x0, y, x0 + bw, y + 150], 22, fill=THE)
            d.rectangle([x0, y + 20, x0 + 6, y + 130], fill=mau_p)
            d.text((x0 + 26, y + 22), str(c.get('chiso', ''))[:12], font=F('b', 26), fill=D.MUTED)
            d.text((x0 + 26, y + 58), str(c.get('diem', ''))[:10], font=F('x', 40 if len(cs) < 4 else 34), fill=D.WHITE)
            d.text((x0 + 26, y + 108), f"{'▲' if p > 0 else '▼' if p < 0 else '■'} {abs(p):.2f}%".replace('.', ','), font=F('b', 26), fill=mau_p)
        y += 175 if top else 190
    # 3 diem nhan
    day = Hh - 150; ys = (g.get('diem_nhan') or [])[:3]
    for co in (40, 38, 36, 34, 32, 30):
        fy = F('r', co); lh = int(co * 1.36)
        khoi = [D.bo(d, t, fy, W - 2 * X - 70) for t in ys]
        cao = sum(len(k) * lh + 34 for k in khoi)
        if y + cao <= day: break
    y += max(0, (day - y - cao) // 2)
    for i, k in enumerate(khoi, 1):
        d.ellipse([X, y + 2, X + 44, y + 46], fill=NHAN)
        d.text((X + 22, y + 24), str(i), font=F('x', 26), fill=NEN1, anchor='mm')
        for ln in k: d.text((X + 70, y), ln, font=fy, fill=D.WHITE); y += lh
        y += 34
    td = g.get('tacdong', '')
    if td in D.MAU_TD:
        d.rounded_rectangle([X, Hh - 128, X + 250, Hh - 82], 23, outline=D.MAU_TD[td], width=3)
        d.text((X + 125, Hh - 105), td.upper(), font=F('b', 24), fill=D.MAU_TD[td], anchor='mm')
    d.text((W - X, Hh - 105), 'Thông tin tham khảo, không phải khuyến nghị đầu tư', font=F('r', 22), fill=D.MUTED, anchor='rm')
    im.save(out); return out

# ======================= XỬ LÝ CHÍNH =======================
def doc_san(ds_tin, log, so_luong=4):
    """Đọc trước nội dung các bài song song (không tốn lượt Gemini)."""
    from concurrent.futures import ThreadPoolExecutor
    def mot(x):
        try: return x, D.doc_tho(x['url'], lambda *a: None), ''
        except Exception as e: return x, None, str(e)
    with ThreadPoolExecutor(so_luong) as ex:
        for x, b, loi in ex.map(mot, ds_tin):
            if x.get('bc'):   # bao cao CTCK: dua khuyen nghi / gia muc tieu vao noi dung; doc file loi -> dung tieu de + khuyen nghi
                if b is None:
                    log(f"⚠ Không mở được file báo cáo {x.get('ma', '')} ({D.rut(loi, 60)}) → phân tích từ tiêu đề + khuyến nghị")
                    b = {'url': x['url'], 'tieude': x['tieude'], 'sapo': x.get('tomtat', ''), 'doan': [x['tieude'], x.get('tomtat', '')], 'anh': '', 'nguon': x['nguon']}
                else:
                    b = dict(b); b['sapo'] = (x.get('tomtat', '') + ('. ' if x.get('tomtat') else '') + (b.get('sapo') or '')).strip()
                b['nguon'] = f"{x['nguon']} – báo cáo phân tích {x.get('ma', '')}".strip()
            if b is None: log(f"✗ Không đọc được: {D.rut(x['tieude'], 60)} – {D.rut(loi, 80)}")
            yield x, b

SONG_SONG = 3   # so lenh Gemini chay cung luc (khoa mien phi ~10-15 lan/phut -> 3 la an toan; het luot tu doi khoa / cho)

def viet_cho_noi(b, chu, ds_noi, ch, key, log, dung=lambda: False):
    """Viet bai cho cac noi dang CUNG LUC (truoc day lan luot -> 4 noi = 4 lan cho)."""
    from concurrent.futures import ThreadPoolExecutor
    def mot(noi):
        if dung(): return noi, None
        log(f'✍ Viết bài cho {noi}…'); t0 = time.time()
        try:
            bv = D.lam_dep_bai(D.viet_bai_mxh(b, chu, noi, ch.get('do_dai', 'Vừa (200–300 từ)'), key, log,
                                              bieu_tuong=ch.get('bieu_tuong', 'Vừa phải'), phong=ch.get('phong', ''), them_yc=(yc_xung_ho(ch) + ('\nGÓC KHAI THÁC GỢI Ý (tổng biên tập AI đề xuất khi chấm tin – dùng làm trục bài nếu khớp tài liệu, không bịa thêm số): ' + b['goc_ai'] if b.get('goc_ai') else '')).strip()), dam_tieu_de=True)
            log(f'  ✓ {noi} xong ({time.time() - t0:.0f}s)'); return noi, bv
        except Exception as e:
            log(f'✗ {noi}: {D.rut(str(e), 160)}'); return noi, None
    if not ds_noi: return {}
    with ThreadPoolExecutor(min(SONG_SONG, len(ds_noi))) as ex:
        kq = list(ex.map(mot, ds_noi))
    return {noi: bv for noi, bv in kq if bv}

def chay_gop(ds_tin, ch, chiso, nganh, log, dung=lambda: False, y_rieng=''):
    key = khoa_ai(ch); muc = ch.get('muc', 'Phân tích nhanh')
    from concurrent.futures import ThreadPoolExecutor
    t_dau = time.time()
    doc = [(x, b) for x, b in doc_san(ds_tin, log) if b is not None]
    if dung(): return []
    log(f'📖 Đọc xong {len(doc)}/{len(ds_tin)} bài ({time.time() - t_dau:.0f}s) → phân tích {SONG_SONG} bài cùng lúc…')
    def mot(ib):
        i, (x, b) = ib
        if dung(): return None
        log(f"⚡ [{i}/{len(doc)}] {D.rut(b.get('tieude') or x['tieude'], 70)}")
        _, tt = D.viet_bai(b, 'Ngắn gọn' if muc == 'Ngắn gọn' else 'Phân tích nhanh', key, log)
        return (x, b, tt)
    with ThreadPoolExecutor(SONG_SONG) as ex:
        ds = [r for r in ex.map(mot, enumerate(doc, 1)) if r]   # giu dung thu tu da chon
    if dung(): return []
    if not ds: raise RuntimeError('không đọc được tin nào')
    log(f'⏱ Phân tích {len(ds)} bài xong sau {time.time() - t_dau:.0f}s')
    tt_tt = boi_canh_thi_truong(chiso, nganh)
    goc = tt_tt + '\n' + '\n\n'.join(chu_goc(b, x) for x, b, _ in ds)
    g = gop_ban_tin(ds, muc, key, tt_tt, log)
    chu = chu_ban_tin(g, ds)
    b_gop = {'tieude': g.get('tieude', ''), 'nguon': f'Tổng hợp {len(ds)} nguồn', 'sapo': g.get('tong_quan', ''), 'doan': [], 'url': '', 'y_rieng': y_rieng}
    anh = ''
    if ch.get('ve_anh'):
        try: anh = ve_anh_ban_tin(g, chiso, ten_trang(), D.ten_anh_moi(), ch.get('mau', 'Xanh navy')); log('🖼 Đã vẽ ảnh bản tin')
        except Exception as e: log(f'✗ Vẽ ảnh lỗi: {e}')
    ve = {'kieu': 'gop', 'tieude': g.get('tieude', ''), 'y': list((g.get('diem_nhan') or [])[:3]), 'tacdong': g.get('tacdong', ''), 'mau': ch.get('mau', 'Xanh navy'), 'chiso': chiso}
    them = {'anh': anh, 'url': '', 'goc': goc, 've': ve}
    kq = [dict(them, tieude=g.get('tieude', ''), noi='📄 Bản tin đầy đủ', chu=chu)]
    for noi, bv in viet_cho_noi(b_gop, chu, ch.get('noi') or [], ch, key, log, dung).items():
        kq.append(dict(them, tieude=g.get('tieude', ''), noi=noi, chu=bv))
    return kq

def chay_tung_tin(ds_tin, ch, log, dung=lambda: False, y_rieng=''):
    key = khoa_ai(ch); muc = ch.get('muc', 'Phân tích nhanh'); kq = []
    cd = ch_dang_ca_nhan(); nen = {'mau': ch.get('mau', 'Xanh navy'), 'do_toi': cd.get('do_toi', 70)}
    for i, (x, b) in enumerate(doc_san(ds_tin, log), 1):
        if dung(): break
        if b is None: continue
        if y_rieng: b['y_rieng'] = y_rieng
        if x.get('goc_ai'): b['goc_ai'] = x['goc_ai']
        log(f"🤖 [{i}/{len(ds_tin)}] {muc}: {D.rut(b.get('tieude') or x['tieude'], 70)}")
        chu, tt = D.viet_bai(b, muc, key, log)
        anh = ''
        if ch.get('ve_anh'):
            try: anh = D.tao_anh(b, tt, ten_trang(), D.ten_anh_moi(), **nen)
            except Exception as e: log(f'✗ Vẽ ảnh lỗi: {e}')
        td = b.get('tieude') or x['tieude']
        ve = {'kieu': 'tung', 'tieude': tt.get('tieude_anh') or td, 'y': list((tt.get('y') or [])[:3]), 'tacdong': tt.get('tacdong', ''), 'mau': nen['mau'],
              'do_toi': nen['do_toi'], 'b': dict({k: b.get(k) for k in ('tieude', 'anh', 'anh_file', 'nguon', 'url') if b.get(k)},
                                                  anh_ds=[{'url': a.get('url'), 'chu_thich': a.get('chu_thich', '')} for a in (b.get('anh_ds') or [])[:12] if a.get('url')])}
        them = {'anh': anh, 'url': x['url'], 'goc': chu_goc(b, x), 've': ve}
        kq.append(dict(them, tieude=td, noi=f'📄 Bài phân tích ({muc})', chu=chu))
        for noi, bv in viet_cho_noi(b, chu, ch.get('noi') or [], ch, key, log, dung).items():
            kq.append(dict(them, tieude=td, noi=noi, chu=bv))
    return kq

def luu_ra_thu_muc(kq, thu_muc):
    ngay = os.path.join(thu_muc, dt.date.today().strftime('%Y-%m-%d')); os.makedirs(ngay, exist_ok=True)
    gio = dt.datetime.now().strftime('%H%M'); da_chep = {}
    # 2 lan viet trong cung 1 phut truoc day ghi DE file cua nhau (HHMM_01_...) -> danh so tiep sau cac file da co
    dau = max([int(m.group(1)) for f in os.listdir(ngay) for m in [re.match(re.escape(gio) + r'_(\d+)_', f)] if m] or [0])
    for i, r in enumerate(kq, dau + 1):
        ten = re.sub(r'[^\w\- ]', '', D._khong_dau(r['noi'])).strip().replace(' ', '_')[:40] or 'bai'
        p = os.path.join(ngay, f'{gio}_{i:02d}_{ten}.txt')
        open(p, 'w', encoding='utf-8').write(r['chu']); r['file'] = p
        if r.get('anh') and os.path.exists(r['anh']):   # 1 anh dung chung -> chep 1 lan
            if r['anh'] not in da_chep:
                da_chep[r['anh']] = os.path.join(ngay, f'{gio}_{i:02d}_anh.png'); shutil.copy2(r['anh'], da_chep[r['anh']])
            r['anh_luu'] = da_chep[r['anh']]
        if r.get('goc'): r['goc_id'] = luu_goc(r.pop('goc'))
    return ngay

# ======================= KIỂM TRA SỐ LIỆU (bài viết so với tài liệu gốc) =======================
GOC_DIR = os.path.join(HERE, 'du_lieu_goc')
_RE_SO = re.compile(r'(?<![\w/])[-+]?\d[\d.,]*\d%?|(?<![\w/.,])[-+]?\d%?(?![\w/])')

def _gia_tri(tok):
    """Một chuỗi số -> tập giá trị có thể (VN: 1.234,5 · EN: 1,234.5 · mơ hồ 3.257 = 3257 hoặc 3,257)."""
    t = tok.strip('+-%').strip()
    if not t: return set()
    if ',' in t and '.' in t:
        vn = t.rfind(',') > t.rfind('.')
        t2 = t.replace('.', '').replace(',', '.') if vn else t.replace(',', '')
        try: return {float(t2)}
        except ValueError: return set()
    out = set()
    for sep in (',', '.'):
        if sep in t:
            ps = t.split(sep)
            if all(len(p) == 3 for p in ps[1:]):   # nhom nghin
                try: out.add(float(''.join(ps)))
                except ValueError: pass
            if len(ps) == 2:                       # thap phan
                try: out.add(float(ps[0] + '.' + ps[1]))
                except ValueError: pass
            return out
    try: return {float(t)}
    except ValueError: return set()

def _bo_qua_so(tok, ke):
    """Số không cần kiểm: năm, số thứ tự nhỏ, ngày tháng, quý, giờ, hashtag."""
    t = tok.strip('+-%')
    if re.fullmatch(r'(19|20)\d\d', t): return True                       # nam
    if re.fullmatch(r'\d', t) and '%' not in tok: return True             # 1..9: so thu tu, "3 y"
    if re.search(r'(Q|quý|qu[yý]\s*|tháng|T|năm|Ngày|ngày|lần|phiên|#)\s*$', ke[-8:], re.I) and re.fullmatch(r'\d{1,2}', t): return True
    return False

def kiem_so(chu, goc):
    """Trả về danh sách (vị_trí_đầu, vị_trí_cuối, chuỗi, khớp?) cho các số trong bài."""
    if not goc: return []
    tap = []
    for m in _RE_SO.finditer(goc):
        tap += list(_gia_tri(m.group()))
    tap = set(tap); ds = []
    bo_dong = re.compile(r'^\s*(#|⚠|Thông tin tham khảo|🔗)', re.M)
    for m in _RE_SO.finditer(chu):
        tok = m.group(); dau = chu.rfind('\n', 0, m.start()) + 1
        if bo_dong.match(chu[dau:dau + 40]): continue
        if re.fullmatch(r'\d{1,2}[/.-]\d{1,2}([/.-]\d{2,4})?', tok) or chu[m.end():m.end() + 1] == '/' or chu[max(0, m.start() - 1):m.start()] == '/': continue   # ngay 25/11
        if _bo_qua_so(tok, chu[max(0, m.start() - 12):m.start()]): continue
        vs = _gia_tri(tok)
        if not vs: continue
        khop = any(v in tap for v in vs) or any(abs(v - g) <= max(0.051, abs(g) * 0.006) for v in vs for g in tap if g and abs(g) > 0.1)
        ds.append((m.start(), m.end(), tok, khop))
    return ds

D.KIEM_SO['fn'] = kiem_so   # buoc tu soat so lieu cua Phan tich chuyen sau dung chung ham nay

def luu_goc(goc):
    import hashlib
    if not goc: return ''
    os.makedirs(GOC_DIR, exist_ok=True); k = hashlib.md5(goc.encode('utf-8')).hexdigest()[:16]
    p = os.path.join(GOC_DIR, k + '.txt')
    if not os.path.exists(p): open(p, 'w', encoding='utf-8').write(goc)
    return k

def doc_goc(k):
    try: return open(os.path.join(GOC_DIR, k + '.txt'), encoding='utf-8').read()
    except Exception: return ''

def chu_goc(b, x=None):
    """Toàn bộ chữ của tài liệu gốc (để đối chiếu số)."""
    return '\n'.join(str(v) for v in [b.get('tieude', ''), b.get('sapo', ''), *(b.get('doan') or []), (x or {}).get('tomtat', ''), (x or {}).get('tieude', '')] if v)

# ======================= TIN "ĐÁNG VIẾT" THEO MÃ HOT =======================
_KHONG_PHAI_MA = {'USD', 'GDP', 'CPI', 'FED', 'ETF', 'IPO', 'VND', 'EUR', 'JPY', 'CNY', 'NHNN', 'HOSE', 'HNX', 'TPHCM', 'CEO', 'LNST', 'KQKD', 'BCTC',
                  'SSI', 'TMCP', 'CTCP', 'ADB', 'IMF', 'WTO', 'OPEC', 'EVN', 'AI', 'TP', 'VN', 'Q3', 'Q4', 'PMI', 'FDI', 'ODA', 'BĐS', 'ROE', 'ROA', 'EPS', 'PE', 'PB'}
_TU_NONG = re.compile(r'VN-?Index|khối ngoại|lãi suất|tỷ giá|Fed|nâng hạng|margin|cổ tức|kỷ lục|KRX|giải ngân|đầu tư công|thuế quan', re.I)

def ma_trong(tieude, biet):
    return {m for m in re.findall(r'\b[A-Z][A-Z0-9]{2}\b', tieude or '') if m in biet and m not in _KHONG_PHAI_MA}

def ma_cua_tin(x, biet):
    """Mã CP mà 1 tin nói tới: tìm trong tiêu đề + tóm tắt + trường 'ma' (tin cổ phiếu trong bản tin)."""
    ms = ma_trong(x.get('tieude', ''), biet) | ma_trong(x.get('tomtat', ''), biet)
    m0 = str(x.get('ma') or '').upper().strip()
    if m0 in biet and m0 not in _KHONG_PHAI_MA: ms.add(m0)
    return ms

def _tuoi_tin(ngay):
    """Hệ số mới: hôm nay 1 · hôm qua 0,6 · cũ hơn / không rõ ngày 0,3."""
    if la_hom_nay(ngay): return 1.0
    h = dt.date.today() - dt.timedelta(days=1)
    return 0.6 if str(ngay).startswith((h.strftime('%d/%m'), h.strftime('%Y-%m-%d'))) else 0.3

def tinh_hot(tin, cophieu, bc, da_dung=None):
    """-> (điểm 'đáng viết' theo url, mã hot [(mã, lý do)], {mã: [url tin nói tới mã]}).
    Điểm MÃ = độ "nóng" cộng từ 4 nguồn (không còn kiểu ai đến trước được chỗ):
      • tin tức : mỗi tin nhắc mã +2 × độ mới (hôm nay 1 · hôm qua 0,6 · cũ 0,3), tin nhóm Đọc nhiều +1
      • giá     : biến động ≥ 2% → +1…+4 (càng mạnh càng cao)
      • thanh khoản : top 5 khối lượng trong danh sách cổ phiếu của bản tin +1,5
      • báo cáo CTCK 3 ngày gần nhất : +1,5 mỗi báo cáo (tối đa +3)
    Mã chỉ lên thanh 🔥 khi điểm ≥ 3 → có ít nhất 1 tin hôm nay + 1 tín hiệu khác, hoặc giá chạy mạnh."""
    da_dung = da_dung or {}
    biet = {str(c.get('ma', '')).upper() for c in cophieu if c.get('ma')} | {x['ma'] for x in bc if x.get('ma')}
    diem_ma, tin_ma, dem = {}, {}, {}
    for x in tin:
        w = _tuoi_tin(x.get('ngay', ''))
        for m in ma_cua_tin(x, biet):
            tin_ma.setdefault(m, []).append(x['url']); dem[m] = dem.get(m, 0) + 1
            diem_ma[m] = diem_ma.get(m, 0) + 2 * w + (1 if x.get('nhom') == 'Đọc nhiều' else 0)
    gia = {}
    cp = [c for c in cophieu if c.get('ma')]
    for c in cp:
        m = str(c['ma']).upper(); p = so(c.get('pct')); gia[m] = p
        if abs(p) >= 2: diem_ma[m] = diem_ma.get(m, 0) + min(4, abs(p) / 1.5)
    kl_lon = {str(c['ma']).upper() for c in sorted(cp, key=lambda c: -so(c.get('kl')))[:5] if so(c.get('kl')) > 0}
    for m in kl_lon: diem_ma[m] = diem_ma.get(m, 0) + 1.5
    moc = (dt.date.today() - dt.timedelta(days=3)).isoformat(); bc_moi = {}
    for x in bc:
        if x.get('ma') and x.get('ngay_iso', '') >= moc: bc_moi[x['ma']] = bc_moi.get(x['ma'], 0) + 1
    for m, n in bc_moi.items(): diem_ma[m] = diem_ma.get(m, 0) + min(3, 1.5 * n)
    hot = []
    for m, d in sorted(diem_ma.items(), key=lambda kv: -kv[1]):
        if d < 3 or m in _KHONG_PHAI_MA: continue
        ly = []
        if abs(gia.get(m, 0)) >= 1: ly.append(f"{'+' if gia[m] > 0 else ''}{gia[m]:.1f}%".replace('.', ','))
        ly.append(f'{dem.get(m, 0)} tin')
        if bc_moi.get(m): ly.append(f'{bc_moi[m]} BC')
        if m in kl_lon: ly.append('KL lớn')
        hot.append((m, ' · '.join(ly)))
        if len(hot) >= 10: break
    hot_set = {m for m, _ in hot}; diem = {}
    for x in tin:
        ms = ma_cua_tin(x, biet)
        s = 2 * len(ms & hot_set) + len(ms) + min(3, sum(dem.get(m, 0) - 1 for m in ms))   # nhieu bao cung viet 1 ma = su kien nong
        if x.get('nhom') == 'Đọc nhiều': s += 3
        if la_hom_nay(x.get('ngay', '')): s += 2
        if _TU_NONG.search(x['tieude']): s += 1
        if x['url'] in da_dung: s -= 3                                          # da viet roi -> nhuong cho tin moi
        diem[x['url']] = s
    return diem, hot, tin_ma

# ======================= LẤY BÀI TRÊN MẠNG THEO MÃ (Google News, miễn phí) =======================
def tim_bai_theo_ma(ma, so_ngay=3, toi_da=8, log=print):
    """Google News RSS: bài báo vài ngày gần nhất có nhắc mã -> [{'url','tieude','nguon','ngay','nhom','ma'}].
    Link là link Google News – tool tự giải ra link báo gốc khi đọc bài."""
    import requests, html as H
    from email.utils import parsedate_to_datetime
    r = requests.get('https://news.google.com/rss/search', params={'q': f'"{ma}" cổ phiếu when:{so_ngay}d', 'hl': 'vi', 'gl': 'VN', 'ceid': 'VN:vi'},
                     headers={'User-Agent': D.UA}, timeout=(6, 15))
    r.raise_for_status(); out = []
    for it in re.findall(r'<item>(.*?)</item>', r.text, re.S):
        g = lambda k: H.unescape(re.sub(r'<!\[CDATA\[|\]\]>|<.*?>', '', (re.search(f'<{k}[^>]*>(.*?)</{k}>', it, re.S) or [None, ''])[1])).strip()
        td, u, ng = g('title'), g('link'), g('source')
        if ng and td.endswith(' - ' + ng): td = td[:-len(ng) - 3].strip()
        if not u or not re.search(r'\b' + re.escape(ma) + r'\b', td): continue      # tieu de phai co dung ma (tranh ACB khop ACBS)
        try: ngay = parsedate_to_datetime(g('pubDate')).astimezone().strftime('%d/%m/%Y %H:%M')
        except Exception: ngay = ''
        out.append({'url': u, 'tieude': td, 'nguon': ng or 'Google News', 'ngay': ngay, 'nhom': NHOM_MA_HOT, 'ma': ma, 'tomtat': ''})
        if len(out) >= toi_da: break
    return out

def lua(s): return '🔥🔥🔥' if s >= 7 else '🔥🔥' if s >= 4 else '🔥' if s >= 2 else ''

# ======================= BÁO CÁO PHÂN TÍCH CTCK =======================
BAO_CAO_MAC_DINH = 'https://tungnt36-maker.github.io/Baocaocongtyck-1986/reports.json'

def _so_vn(v):
    try: return f'{float(v):,.0f}'.replace(',', '.')
    except Exception: return ''

def tai_bao_cao(nguon):
    """Đọc reports.json của trang Báo cáo phân tích CTCK -> danh sách dạng tin (dùng chung khung chọn / phân tích)."""
    j = requests_get_json(nguon) if nguon.startswith('http') else json.load(open(nguon, encoding='utf-8'))
    ds = j.get('reports') if isinstance(j, dict) else j
    if isinstance(ds, dict): ds = list(ds.values())
    out, thay = [], set()
    for r in ds or []:
        u = (r.get('pdf_url') or r.get('url') or r.get('link') or '').strip()
        if not u.startswith('http') or u in thay: continue
        thay.add(u)
        ngay = str(r.get('date') or '')[:10]
        try: ngay_vn = dt.date.fromisoformat(ngay).strftime('%d/%m/%Y')
        except Exception: ngay_vn = ngay
        up = r.get('upside')
        kn = r.get('rec') or ''; rk = r.get('rec_kind') or ''
        loai = {'vm': 'Vĩ mô', 'nganh': 'Ngành'}.get(r.get('kind') or '', '')
        tt = ' · '.join(x for x in [f'Khuyến nghị: {kn}' if kn else '', f'Giá mục tiêu: {_so_vn(r["target"])}' if r.get('target') else '',
                                    f'Giá lúc ra BC: {_so_vn(r["price"])}' if r.get('price') else '', f'Upside: {up:+.1f}%' if isinstance(up, (int, float)) else ''] if x)
        out.append({'url': u, 'tieude': ' '.join(str(r.get('title') or '').split()), 'nguon': r.get('source') or '', 'ma': (r.get('ticker') or '').upper(),
                    'nhom': 'BC ' + (loai or 'Doanh nghiệp'), 'ngay': ngay_vn, 'ngay_iso': ngay, 'first_seen': str(r.get('first_seen') or ''),
                    'kind': r.get('kind') or '', 'kn': kn or ('—' if not loai else loai), 'gia': _so_vn(r.get('target')) if r.get('target') else '—',
                    'up': (f'{up:+.1f}%'.replace('.', ',') if isinstance(up, (int, float)) else '—'),
                    'tl': '🔒' if r.get('noread') else ('PDF' if (r.get('pdf') or r.get('pdf_url')) else 'Web'),
                    'rec_tag': 'mua' if rk == 'buy' else 'ban' if rk == 'sell' else '', 'tomtat': tt, 'bc': True,
                    'trang': r.get('link') or r.get('url') or ''})
    out.sort(key=lambda x: (x['ngay_iso'], x['first_seen']), reverse=True)
    return out

def requests_get_json(u):
    import requests
    r = requests.get(u, timeout=60, headers={'Cache-Control': 'no-cache', 'User-Agent': 'Mozilla/5.0'}); r.raise_for_status()
    return r.json()

# ======================= CHÉP ẢNH VÀO BỘ NHỚ WINDOWS =======================
def chep_anh_clipboard(path):
    """Đưa ảnh vào clipboard Windows dạng bitmap (CF_DIB) -> Ctrl+V vào Facebook / Zalo / Word là ra ảnh."""
    import ctypes, io
    from ctypes import wintypes
    im = Image.open(path).convert('RGB')
    buf = io.BytesIO(); im.save(buf, 'BMP'); data = buf.getvalue()[14:]      # bo BITMAPFILEHEADER 14 byte
    u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
    k32.GlobalAlloc.restype = wintypes.HGLOBAL; k32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    k32.GlobalLock.restype = ctypes.c_void_p; k32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    k32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    u32.SetClipboardData.restype = wintypes.HANDLE; u32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    u32.OpenClipboard.argtypes = [wintypes.HWND]
    for _ in range(10):                                                   # clipboard dang bi app khac giu -> thu lai
        if u32.OpenClipboard(None): break
        time.sleep(0.1)
    else: raise RuntimeError('bộ nhớ tạm đang bị chương trình khác giữ, thử lại')
    try:
        u32.EmptyClipboard()
        h = k32.GlobalAlloc(0x0002, len(data)); ptr = k32.GlobalLock(h)   # GMEM_MOVEABLE
        ctypes.memmove(ptr, data, len(data)); k32.GlobalUnlock(h)
        if not u32.SetClipboardData(8, h): raise RuntimeError('không đặt được ảnh vào bộ nhớ tạm')   # CF_DIB
    finally: u32.CloseClipboard()

# ======================= GIAO DIỆN =======================
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

C = dict(nen='#f4f6fa', dau='#0b1831', dau2='#14284f', vang='#e2b034', chu='#1b2333', mo='#6b7689', xanh='#18a058', do='#d64545', the='#ffffff', vien='#dfe4ec')

class App(tk.Tk):
    def __init__(self, auto=False):
        super().__init__()
        self.title(f'{TEN_APP} – trạm biên tập tin chứng khoán'); self.geometry('1320x860'); self.minsize(1100, 720)
        self.configure(bg=C['nen'])
        try:
            if not os.path.exists(ICON): import tao_icon_tom_tat; tao_icon_tom_tat.ve_icon(ICON)
            self.iconbitmap(ICON)
        except Exception: pass
        self.ch = dict(CH_MAC_DINH); self.ch.update(D.doc_json(CH_FILE, {}))
        ap_cau_hinh_chung(self.ch)
        self.q = queue.Queue(); self.ban = False; self.dung_co = False
        self.chiso, self.nganh = [], []
        self.chon = {}                                     # url da tich (giu thu tu chon)
        self.tv_chons, self.l_chons, self.l_dems, self.b_chays, self.t_yrs = [], [], [], [], []
        self.tin = list(D.doc_json(TU_THEM, []))           # link / file tu them lan truoc
        self.bc, self._bc_idx = [], {}                     # bao cao phan tich CTCK
        self.diem, self.hot, self.cophieu, self.tin_ma = {}, [], [], {}     # diem 'dang viet' + ma hot
        self.kq = D.doc_json(KQ_FILE, [])
        self.cham = CT.nap()                               # url -> diem AI dang doc / dang viet (tab ⭐ Chấm tin)
        self.da_dung = D.doc_json(DA_DUNG, {})
        self.lan_chay = set()
        self._kieu(); self._dau(); self._than(); self._duoi()   # _duoi goi sau nhung pack before=self.nb
        self.after(150, self._bom); self.after(400, self.tai_tin); self.after(900, self.tai_bc); self.after(5000, self._dong_ho)
        self.after(900_000, self._tu_tai)
        if auto: self.v_tu.set(True); self.iconify()
        self.protocol('WM_DELETE_WINDOW', self._thoat)
        if os.name == 'nt' and not self.ch.get('da_tao_icon'):
            self.after(2000, self._tao_icon_lan_dau)

    def report_callback_exception(self, exc, val, tb):
        """Lỗi khi bấm nút: ghi nhật ký + file tom_tat_tin_loi.txt (trước đây lỗi im lặng -> chỉ thấy 'bị lỗi')."""
        import traceback
        chi_tiet = ''.join(traceback.format_exception(exc, val, tb))
        try: open(os.path.join(HERE, 'tom_tat_tin_loi.txt'), 'a', encoding='utf-8').write(f'\n==== {dt.datetime.now():%d/%m %H:%M:%S}\n{chi_tiet}')
        except Exception: pass
        try: self.log(f'✗ Lỗi giao diện: {val} – chi tiết trong tom_tat_tin_loi.txt (gửi file này để sửa)'); self.trang_thai(f'✗ Lỗi: {D.rut(str(val), 120)}')
        except Exception: print(chi_tiet)

    # ---------- kiểu dáng ----------
    def _kieu(self):
        s = ttk.Style(self)
        try: s.theme_use('clam')
        except Exception: pass
        F = ('Segoe UI', 10)
        s.configure('.', font=F, background=C['nen'], foreground=C['chu'])
        s.configure('TFrame', background=C['nen']); s.configure('The.TFrame', background=C['the'])
        s.configure('TLabel', background=C['nen']); s.configure('The.TLabel', background=C['the'])
        s.configure('Mo.TLabel', foreground=C['mo'], background=C['the'], font=('Segoe UI', 9))
        s.configure('Muc.TLabel', font=('Segoe UI Semibold', 11), background=C['the'], foreground=C['dau'])
        s.configure('TCheckbutton', background=C['the']); s.configure('TRadiobutton', background=C['the'])
        s.configure('TLabelframe', background=C['the'], bordercolor=C['vien']); s.configure('TLabelframe.Label', background=C['the'], font=('Segoe UI Semibold', 10), foreground=C['dau'])
        s.configure('TButton', padding=(10, 5), background='#e9edf3', bordercolor=C['vien'])
        s.map('TButton', background=[('active', '#dde3ec')])
        s.configure('Vang.TButton', font=('Segoe UI', 11, 'bold'), padding=(16, 9), background=C['vang'], foreground=C['dau'], bordercolor=C['vang'])
        s.map('Vang.TButton', background=[('active', '#f0c450'), ('disabled', '#e8dcb5')])
        s.configure('Xanh.TButton', background=C['dau2'], foreground='white', bordercolor=C['dau2'])
        s.map('Xanh.TButton', background=[('active', C['dau'])])
        s.configure('Treeview', rowheight=28, background=C['the'], fieldbackground=C['the'], bordercolor=C['vien'])
        s.configure('Treeview.Heading', font=('Segoe UI Semibold', 10), background='#e9edf3', relief='flat')
        s.map('Treeview', background=[('selected', '#dce8ff')], foreground=[('selected', C['chu'])])
        s.configure('TNotebook', background=C['nen'], borderwidth=0)
        s.configure('TNotebook.Tab', padding=(18, 8), font=('Segoe UI Semibold', 10), background='#e3e8f0')
        s.map('TNotebook.Tab', background=[('selected', C['the'])], foreground=[('selected', C['dau'])])
        s.configure('Vang.Horizontal.TProgressbar', background=C['vang'], troughcolor='#e3e8f0', bordercolor='#e3e8f0')

    def _dau(self):
        h = tk.Frame(self, bg=C['dau'], height=64); h.pack(fill='x'); h.pack_propagate(False)
        tk.Label(h, text='◆', bg=C['dau'], fg=C['vang'], font=('Segoe UI', 22)).pack(side='left', padx=(18, 6))
        tt = tk.Frame(h, bg=C['dau']); tt.pack(side='left')
        self.l_ten = tk.Label(tt, text=ten_trang().upper(), bg=C['dau'], fg=C['vang'], font=('Segoe UI', 13, 'bold')); self.l_ten.pack(anchor='w')
        tk.Label(tt, text='Trạm biên tập tin chứng khoán', bg=C['dau'], fg='#9fb0cc', font=('Segoe UI', 9)).pack(anchor='w')
        self.f_cs = tk.Frame(h, bg=C['dau']); self.f_cs.pack(side='left', padx=30)
        self.l_gio = tk.Label(h, text='', bg=C['dau'], fg='#9fb0cc', font=('Segoe UI', 9)); self.l_gio.pack(side='right', padx=16)
        tk.Button(h, text='⟳  Tải tin mới', command=self.tai_tin, bg=C['dau2'], fg='white', activebackground=C['vang'], relief='flat',
                  font=('Segoe UI', 10, 'bold'), padx=14, pady=4, cursor='hand2').pack(side='right', padx=6)

    def _ve_chiso(self):
        for w in self.f_cs.winfo_children(): w.destroy()
        for c in [c for c in self.chiso if c.get('diem')][:5]:
            p = so(c.get('pct')); m = '#3ddc84' if p > 0 else '#ff6b6b' if p < 0 else '#f0c850'
            f = tk.Frame(self.f_cs, bg=C['dau']); f.pack(side='left', padx=12)
            tk.Label(f, text=str(c.get('chiso', '')), bg=C['dau'], fg='#9fb0cc', font=('Segoe UI', 8, 'bold')).pack(anchor='w')
            mui = '▲' if p > 0 else '▼' if p < 0 else '■'
            if c.get('pct') in (None, '') or 'ngoại' in str(c.get('chiso', '')).lower():   # khoi ngoai rong: gia tri ty dong, khong co %
                gt = so(c.get('diem')); m = '#3ddc84' if gt > 0 else '#ff6b6b' if gt < 0 else '#f0c850'
                txt = f"{'+' if gt > 0 else ''}{c.get('diem', '')} tỷ"
            else: txt = f"{c.get('diem', '')}  {mui} {abs(p):.2f}%"
            tk.Label(f, text=txt, bg=C['dau'], fg=m, font=('Segoe UI', 10, 'bold')).pack(anchor='w')

    def _than(self):
        self.nb = ttk.Notebook(self); self.nb.pack(fill='both', expand=True, padx=12, pady=(10, 0))
        self._tab_chon(); self._tab_cham(); self._tab_bc(); self._tab_link(); self._tab_bai(); self._tab_luu(); self._tab_tu_dong(); self._tab_cai_dat()

    def _duoi(self):
        # dat O DUOI CUNG truoc cac tab (before=self.nb): truoc day dat sau -> man hinh thap la nhat ky + tien do bi day mat
        f = ttk.Frame(self); f.pack(side='bottom', fill='x', padx=12, pady=(6, 10), before=self.nb)
        top = ttk.Frame(f); top.pack(fill='x')
        self.l_tt = ttk.Label(top, text='Sẵn sàng.', foreground=C['mo']); self.l_tt.pack(side='left')
        self.b_dung = ttk.Button(top, text='■ Dừng', command=self.dung, state='disabled'); self.b_dung.pack(side='right')
        self.pb = ttk.Progressbar(top, mode='indeterminate', length=220, style='Vang.Horizontal.TProgressbar'); self.pb.pack(side='right', padx=8)
        self.v_log = tk.BooleanVar(value=self.ch.get('hien_nhat_ky', False))     # mac dinh AN -> nhuong cho cho danh sach tin
        ttk.Checkbutton(top, text='Nhật ký', variable=self.v_log, command=self._an_hien_log).pack(side='right', padx=(0, 8))
        self.l_ai = tk.Label(top, text='🤖 Gemini: chưa gọi lần nào', bg=C['nen'], fg=C['dau'], font=('Segoe UI', 9, 'bold')); self.l_ai.pack(side='right', padx=12)
        self.l_cuoi = tk.Label(top, text='', bg=C['nen'], fg=C['mo'], font=('Consolas', 9), anchor='w', cursor='hand2')   # dong nhat ky moi nhat (khi an khung)
        self.l_cuoi.pack(side='left', fill='x', expand=True, padx=(16, 8)); self.l_cuoi.bind('<Button-1>', lambda e: (self.v_log.set(True), self._an_hien_log()))
        self.t_log = tk.Text(f, height=5, font=('Consolas', 9), bg='#0f1a2e', fg='#cfd8e6', relief='flat', state='disabled', padx=8, pady=4)
        self._an_hien_log(); self.after(1000, self._nhip_ai)

    def _an_hien_log(self):
        if self.v_log.get(): self.t_log.pack(fill='x', pady=(4, 0)); self.l_cuoi.configure(text='')
        else: self.t_log.pack_forget()
        self.ch['hien_nhat_ky'] = self.v_log.get()

    def _nhip_ai(self):
        """Moi giay: model Gemini dang chay + so giay, khoa thu may; xong thi hien lan goi gan nhat."""
        try:
            a = D._AI_CUOI; k = getattr(sys.modules.get('khoa_ai'), 'DANG', {'i': 1, 'n': 1}); kh = f' · khóa {k["i"]}/{k["n"]}' if k.get('n', 1) > 1 else ''
            if self.ban and a.get('dang'):
                s = int(time.time() - a.get('bd', time.time()))
                self.l_ai.configure(text=f'🤖 {a["dang"]} đang viết… {s}s{kh}', fg=C['do'] if s > 60 else C['xanh'])
            elif a.get('model'):
                self.l_ai.configure(text=f'🤖 Lần cuối: {a["model"]} · {a.get("giay", "?")}s' + (f' · {a["token"]} token' if a.get('token') else '') + kh
                                    + (f' · {a.get("so_lan", 0)} lượt' if a.get('so_lan') else ''), fg=C['dau'])
            elif a.get('loi') and not self.ban: self.l_ai.configure(text='🤖 Gemini lỗi lần trước – xem nhật ký', fg=C['do'])
        except Exception: pass
        self.after(1000, self._nhip_ai)

    # ---------- TAB 1: CHỌN TIN ----------
    # ---------- KHỐI DÙNG CHUNG: khung "Tin đã chọn" + bảng thiết lập (2 tab dùng chung 1 bộ biến) ----------
    def _khung_chon(self, t, row):
        kc = tk.Frame(t, bg='#fff6dc', highlightbackground=C['vang'], highlightthickness=1); kc.grid(row=row, column=0, sticky='ew', pady=(0, 8))
        hc = tk.Frame(kc, bg='#fff6dc'); hc.pack(fill='x', padx=8, pady=(6, 2))
        l = tk.Label(hc, text='📌 TIN ĐÃ CHỌN (0)', bg='#fff6dc', fg=C['dau'], font=('Segoe UI', 10, 'bold')); l.pack(side='left')
        tk.Label(hc, text='  bấm ☑ hoặc ✕ để bỏ · ▲▼ đổi thứ tự · nhấp đúp mở bài', bg='#fff6dc', fg=C['mo'], font=('Segoe UI', 9)).pack(side='left')
        fc = tk.Frame(kc, bg='#fff6dc'); fc.pack(fill='x', padx=8, pady=(0, 8))
        tv = ttk.Treeview(fc, columns=('chon', 'stt', 'nhom', 'nguon', 'tieude', 'xoa'), show='headings', height=4, selectmode='browse')
        for c, ten, w, st in [('chon', '✓', 40, False), ('stt', '#', 36, False), ('nhom', 'Nhóm', 110, False), ('nguon', 'Nguồn', 140, False), ('tieude', 'Tiêu đề', 560, True), ('xoa', '✕', 40, False)]:
            tv.heading(c, text=ten); tv.column(c, width=w, stretch=st, anchor='center' if c in ('chon', 'stt', 'xoa') else 'w')
        sbc = ttk.Scrollbar(fc, orient='vertical', command=tv.yview); tv.configure(yscrollcommand=sbc.set)
        tv.pack(side='left', fill='x', expand=True); sbc.pack(side='left', fill='y')
        tv.tag_configure('trong', foreground=C['mo'])
        tv.bind('<Button-1>', lambda e: self._bam_chon(e, tv)); tv.bind('<Delete>', lambda e: self._bo_chon_dang_chon(tv))
        tv.bind('<Double-1>', lambda e: self._mo_url((tv.selection() or [''])[0]))
        ttk.Button(hc, text='🗑 Bỏ hết', command=self._chon_het_tat).pack(side='right')
        ttk.Button(hc, text='▼', width=3, command=lambda: self._doi_cho(1, tv)).pack(side='right', padx=2)
        ttk.Button(hc, text='▲', width=3, command=lambda: self._doi_cho(-1, tv)).pack(side='right')
        self.tv_chons.append(tv); self.l_chons.append(l)

    def _bang_thiet_lap(self, t, rowspan):
        if not hasattr(self, 'v_cach'):   # bien tao 1 lan, 2 tab dung chung -> doi o tab nay tab kia cung doi
            self.v_cach = tk.StringVar(value=self.ch['cach']); self.v_muc = tk.StringVar(value=self.ch['muc'])
            self.v_tc = tk.BooleanVar(value=self.ch['tra_cuu']); self.v_noi = {n: tk.BooleanVar(value=n in self.ch['noi']) for n in NOI_DANG}
            self.v_phong = tk.StringVar(value=self.ch['phong']); self.v_dai = tk.StringVar(value=self.ch['do_dai'])
            self.v_anh = tk.BooleanVar(value=self.ch['ve_anh']); self.v_mau = tk.StringVar(value=self.ch['mau'])
            self.v_xung = tk.StringVar(value=self.ch.get('xung', XUNG[0])); self.v_goi = tk.StringVar(value=self.ch.get('goi', GOI[0]))
        p = ttk.Frame(t, style='The.TFrame', padding=(12, 10)); p.grid(row=0, column=1, rowspan=rowspan, sticky='ns', padx=(12, 0))
        # nut chinh GHIM DUOI CUNG (pack truoc) -> man hinh thap van luon thay nut, phan bi cat la o giua
        ttk.Label(p, text='Gemini miễn phí: gộp 5–10 tin/lần là vừa.', style='Mo.TLabel').pack(side='bottom', anchor='w', pady=(4, 0))
        b = ttk.Button(p, text='✨  Phân tích & viết bài', style='Vang.TButton', command=self.chay); b.pack(side='bottom', fill='x', pady=(8, 0)); self.b_chays.append(b)
        ttk.Label(p, text='THIẾT LẬP BÀI VIẾT', style='Muc.TLabel').pack(anchor='w')
        l = ttk.Label(p, text='Đã chọn 0 tin', style='Mo.TLabel'); l.pack(anchor='w', pady=(0, 4)); self.l_dems.append(l)
        f1 = ttk.Labelframe(p, text='Cách làm', padding=(8, 3)); f1.pack(fill='x', pady=2)
        ttk.Radiobutton(f1, text='Gộp thành 1 bản tin tổng hợp', value='gop', variable=self.v_cach).pack(anchor='w')
        ttk.Radiobutton(f1, text='Mỗi tin 1 bài riêng (kèm ảnh)', value='tung', variable=self.v_cach).pack(anchor='w')
        f2 = ttk.Labelframe(p, text='Mức phân tích', padding=(8, 3)); f2.pack(fill='x', pady=2)
        for m, nh in zip(MUC, ['📝 Ngắn gọn', '⚡ Phân tích nhanh', '🔬 Phân tích chuyên sâu']):
            ttk.Radiobutton(f2, text=nh, value=m, variable=self.v_muc).pack(anchor='w')
        ttk.Checkbutton(f2, text='Chuyên sâu: tra cứu Google thêm', variable=self.v_tc).pack(anchor='w', padx=(18, 0))
        f3 = ttk.Labelframe(p, text='Viết bài cho', padding=(8, 3)); f3.pack(fill='x', pady=2)
        for n, nh in zip(NOI_DANG, ['📘 Facebook cá nhân', '👥 Nhóm Facebook', '💬 Zalo cá nhân (nhật ký)', '🤝 Nhóm Zalo khách hàng']):
            ttk.Checkbutton(f3, text=nh, variable=self.v_noi[n]).pack(anchor='w')
        f5 = ttk.Labelframe(p, text='Xưng hô', padding=(8, 3)); f5.pack(fill='x', pady=2); f5.columnconfigure(1, weight=1)
        ttk.Label(f5, text='Mình xưng', style='The.TLabel').grid(row=0, column=0, sticky='w')
        ttk.Combobox(f5, textvariable=self.v_xung, values=XUNG, width=22).grid(row=0, column=1, sticky='ew', padx=(6, 0))
        ttk.Label(f5, text='Gọi người đọc', style='The.TLabel').grid(row=1, column=0, sticky='w', pady=(4, 0))
        ttk.Combobox(f5, textvariable=self.v_goi, values=GOI, width=22).grid(row=1, column=1, sticky='ew', padx=(6, 0), pady=(4, 0))
        f4 = ttk.Labelframe(p, text='Giọng & độ dài', padding=(8, 3)); f4.pack(fill='x', pady=2)
        ttk.Combobox(f4, textvariable=self.v_phong, values=D.PHONG_MXH, state='readonly', width=34).pack(fill='x')
        ttk.Combobox(f4, textvariable=self.v_dai, values=list(D.DO_DAI_MXH), state='readonly').pack(fill='x', pady=(4, 0))
        r = ttk.Frame(f4, style='The.TFrame'); r.pack(fill='x', pady=(4, 0))
        ttk.Checkbutton(r, text='Vẽ ảnh 4:5', variable=self.v_anh).pack(side='left')
        ttk.Combobox(r, textvariable=self.v_mau, values=list(D.BANG_MAU), state='readonly', width=12).pack(side='right')
        ttk.Label(p, text='Ý riêng của mình (tùy chọn, AI lồng vào bài):', style='Mo.TLabel').pack(anchor='w', pady=(4, 1))
        ty = tk.Text(p, height=2, width=36, font=('Segoe UI', 9), relief='solid', bd=1, wrap='word'); ty.pack(fill='x'); self.t_yrs.append(ty)

    # ---------- TAB 1: CHỌN TIN ----------
    def _tab_chon(self):
        t = ttk.Frame(self.nb, padding=10); self.nb.add(t, text='📰  Chọn tin')
        t.columnconfigure(0, weight=1); t.rowconfigure(3, weight=1)
        loc = ttk.Frame(t); loc.grid(row=0, column=0, sticky='ew', pady=(0, 6))
        ttk.Label(loc, text='Nhóm').pack(side='left')
        self.v_nhom = tk.StringVar(value='Tất cả'); self.cb_nhom = ttk.Combobox(loc, textvariable=self.v_nhom, state='readonly', width=18, values=['Tất cả'])
        self.cb_nhom.pack(side='left', padx=(4, 12)); self.cb_nhom.bind('<<ComboboxSelected>>', lambda e: self._loc())
        ttk.Label(loc, text='Tìm (mã / chữ)').pack(side='left')
        self.v_tim = tk.StringVar(); ttk.Entry(loc, textvariable=self.v_tim, width=18).pack(side='left', padx=(4, 12))
        self.v_tim.trace_add('write', lambda *a: self._loc())
        self.v_nay = tk.BooleanVar(value=False)
        ttk.Checkbutton(loc, text='Chỉ tin hôm nay', variable=self.v_nay, command=self._loc).pack(side='left')
        self.v_an_cu = tk.BooleanVar(value=False)
        ttk.Checkbutton(loc, text='Ẩn tin đã dùng', variable=self.v_an_cu, command=self._loc).pack(side='left', padx=8)
        self.v_xep_hot = tk.BooleanVar(value=self.ch.get('xep_hot', True))
        ttk.Checkbutton(loc, text='Xếp theo đáng viết 🔥', variable=self.v_xep_hot, command=self._loc).pack(side='left', padx=(0, 8))
        ttk.Button(loc, text='🔗 Thêm link / file → tab Link & File', command=lambda: self.nb.select(self.tab_link)).pack(side='right')
        ttk.Button(loc, text='Bỏ chọn', command=lambda: self._chon_het(False, self.tv)).pack(side='right', padx=4)
        ttk.Button(loc, text='Chọn hết', command=lambda: self._chon_het(True, self.tv)).pack(side='right')
        # thanh MA HOT: hang rieng (truoc day chen chong len hang loc), tu xuong dong khi nhieu ma
        fh = tk.Frame(t, bg=C['nen']); fh.grid(row=1, column=0, sticky='ew', pady=(0, 6)); fh.columnconfigure(1, weight=1)
        tk.Label(fh, text='🔥 Mã hot:', bg=C['nen'], fg=C['do'], font=('Segoe UI', 10, 'bold')).grid(row=0, column=0, sticky='nw', pady=(3, 0))
        self.f_hot = tk.Text(fh, height=1, width=10, bg=C['nen'], relief='flat', bd=0, highlightthickness=0, cursor='arrow', wrap='word',
                             font=('Segoe UI', 13), spacing1=0, spacing3=0)   # 1 dong chu ~ cao 1 nut -> khong du dong trong
        self.f_hot.tag_configure('nho', font=('Segoe UI', 9), foreground=C['mo'])
        self.f_hot.grid(row=0, column=1, sticky='ew', padx=(6, 6)); self.f_hot.configure(state='disabled')
        self.f_hot.bind('<Configure>', lambda e: self.after_idle(self._co_hot))
        nh = tk.Frame(fh, bg=C['nen']); nh.grid(row=0, column=2, sticky='ne')
        ttk.Button(nh, text='🔎 Lấy bài trên mạng', command=self._lay_bai_ma_hot).pack(side='left')
        ttk.Button(nh, text='ⓘ', width=3, command=self._giai_thich_hot).pack(side='left', padx=(4, 0))
        self.l_hot = tk.Label(fh, text='', bg=C['nen'], fg=C['mo'], font=('Segoe UI', 9), anchor='w', justify='left')
        self.l_hot.grid(row=1, column=0, columnspan=3, sticky='ew'); self.l_hot.grid_remove()
        self._khung_chon(t, 2)
        fr = ttk.Frame(t); fr.grid(row=3, column=0, sticky='nsew')
        self.tv = ttk.Treeview(fr, columns=('chon', 'hot', 'nhom', 'ngay', 'nguon', 'tieude'), show='headings', selectmode='extended')
        for c, ten, w, st in [('chon', '✓', 40, False), ('hot', 'Đáng viết', 96, False), ('nhom', 'Nhóm', 110, False), ('ngay', 'Ngày', 70, False), ('nguon', 'Nguồn', 140, False), ('tieude', 'Tiêu đề', 600, True)]:
            self.tv.heading(c, text=ten); self.tv.column(c, width=w, stretch=st, anchor='center' if c in ('chon', 'ngay', 'hot') else 'w')
        sb = ttk.Scrollbar(fr, orient='vertical', command=self.tv.yview); self.tv.configure(yscrollcommand=sb.set)
        self.tv.pack(side='left', fill='both', expand=True); sb.pack(side='left', fill='y')
        self.tv.tag_configure('chon', background='#fff6dc'); self.tv.tag_configure('cu', foreground='#9aa3b2'); self.tv.tag_configure('mang', foreground='#1a5fb4')
        self.tv.bind('<Button-1>', lambda e: self._bam_tv(e, self.tv)); self.tv.bind('<space>', lambda e: self._space(self.tv))
        self.tv.bind('<<TreeviewSelect>>', lambda e: self._xem_tin(self.tv, self.l_xem)); self.tv.bind('<Double-1>', lambda e: self._mo_url((self.tv.selection() or [''])[0]))
        self._keo_chon(self.tv, tich=True)
        self.l_xem = ttk.Label(t, text='Bấm vào ô ☐ để chọn tin (giữ chuột kéo dọc cột ✓ để tích nhiều tin). Nhấp đúp để mở bài gốc.', foreground=C['mo'], wraplength=760, justify='left')
        self.l_xem.grid(row=4, column=0, sticky='ew', pady=(6, 0))
        self._bang_thiet_lap(t, 5)

    # ---------- TAB: ⭐ CHẤM TIN (Gemini chấm đáng đọc / đáng viết) ----------
    PV_CHAM = ['Tin đang hiện ở tab Chọn tin', 'Tin hôm nay', 'Tất cả tin trong bản tin']
    XEP_CHAM = ['Đáng viết ✍', 'Đáng đọc 📖', 'Tổng 2 điểm']

    def _diem_tong(self, u):
        """Điểm xếp 'đáng viết' ở tab Chọn tin: điểm tự tính (🔥) + điểm Gemini (✍) nếu đã chấm."""
        return self.diem.get(u, 0) + self.cham.get(u, {}).get('viet', 0)

    def _cham_toi_da(self):
        try: return max(10, min(200, int(self.v_cham_n.get())))
        except Exception: return 60

    def _tab_cham(self):
        t = ttk.Frame(self.nb, padding=10); self.nb.add(t, text='⭐  Chấm tin'); self.tab_cham = t
        t.columnconfigure(0, weight=1); t.rowconfigure(3, weight=1)
        top = ttk.Frame(t); top.grid(row=0, column=0, sticky='ew', pady=(0, 6))
        ttk.Label(top, text='Chấm').pack(side='left')
        self.v_cham_pv = tk.StringVar(value=self.ch.get('cham_pham_vi') if self.ch.get('cham_pham_vi') in self.PV_CHAM else self.PV_CHAM[1])
        ttk.Combobox(top, textvariable=self.v_cham_pv, values=self.PV_CHAM, state='readonly', width=26).pack(side='left', padx=(4, 8))
        ttk.Label(top, text='tối đa').pack(side='left')
        self.v_cham_n = tk.StringVar(value=str(self.ch.get('cham_toi_da', 60)))
        ttk.Spinbox(top, from_=10, to=200, increment=10, textvariable=self.v_cham_n, width=5).pack(side='left', padx=(4, 2))
        ttk.Label(top, text='tin').pack(side='left', padx=(0, 8))
        self.v_cham_lai = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text='Chấm lại cả tin đã chấm', variable=self.v_cham_lai).pack(side='left')
        b = ttk.Button(top, text='🤖 Gemini chấm tin', style='Xanh.TButton', command=self.cham_ai); b.pack(side='left', padx=8); self.b_chays.append(b)
        ttk.Button(top, text='ⓘ', width=3, command=lambda: messagebox.showinfo(TEN_APP, CT.giai_thich())).pack(side='left')
        ttk.Button(top, text='🗑 Xóa điểm', command=self._xoa_cham).pack(side='right')
        self.v_cham_trung = tk.BooleanVar(value=self.ch.get('cham_an_trung', True))
        ttk.Checkbutton(top, text='Ẩn tin trùng', variable=self.v_cham_trung, command=self._hien_cham).pack(side='right', padx=8)
        self.v_cham_xep = tk.StringVar(value=self.ch.get('cham_xep') if self.ch.get('cham_xep') in self.XEP_CHAM else self.XEP_CHAM[0])
        cb = ttk.Combobox(top, textvariable=self.v_cham_xep, values=self.XEP_CHAM, state='readonly', width=13); cb.pack(side='right')
        cb.bind('<<ComboboxSelected>>', lambda e: self._hien_cham())
        ttk.Label(top, text='Xếp theo').pack(side='right', padx=(0, 4))
        # dong chu de nong + thong ke
        self.l_cham = tk.Label(t, text='', bg=C['nen'], fg=C['dau'], font=('Segoe UI', 9), anchor='w', justify='left', wraplength=900)
        self.l_cham.grid(row=1, column=0, sticky='ew', pady=(0, 6))
        self._khung_chon(t, 2)
        fr = ttk.Frame(t); fr.grid(row=3, column=0, sticky='nsew')
        cot = [('chon', '✓', 40, False), ('doc', '📖 Đọc', 66, False), ('viet', '✍ Viết', 66, False), ('td', 'Tác động', 98, False),
               ('ma', 'Mã', 90, False), ('nhom', 'Nhóm', 96, False), ('tieude', 'Tiêu đề', 500, True)]
        self.tv_cham = ttk.Treeview(fr, columns=[c[0] for c in cot], show='headings', selectmode='extended')
        for c, ten, w, st in cot:
            self.tv_cham.heading(c, text=ten)
            if c in ('doc', 'viet'): self.tv_cham.heading(c, command=lambda c=c: self._xep_cot_cham(c))
            self.tv_cham.column(c, width=w, stretch=st, anchor='w' if c in ('tieude', 'nhom', 'ma') else 'center')
        sb = ttk.Scrollbar(fr, orient='vertical', command=self.tv_cham.yview); self.tv_cham.configure(yscrollcommand=sb.set)
        self.tv_cham.pack(side='left', fill='both', expand=True); sb.pack(side='left', fill='y')
        self.tv_cham.tag_configure('chon', background='#fff6dc'); self.tv_cham.tag_configure('cao', foreground='#0b6b3a')
        self.tv_cham.tag_configure('thap', foreground='#9aa3b2'); self.tv_cham.tag_configure('chua', foreground=C['mo'])
        self.tv_cham.bind('<Button-1>', lambda e: self._bam_tv(e, self.tv_cham)); self.tv_cham.bind('<space>', lambda e: self._space(self.tv_cham))
        self.tv_cham.bind('<<TreeviewSelect>>', lambda e: self._xem_cham()); self.tv_cham.bind('<Double-1>', lambda e: self._mo_url((self.tv_cham.selection() or [''])[0]))
        self._keo_chon(self.tv_cham, tich=True)
        # chi tiet tin dang xem
        ct = ttk.Frame(t, style='The.TFrame', padding=(10, 6)); ct.grid(row=4, column=0, sticky='ew', pady=(6, 0)); ct.columnconfigure(0, weight=1)
        self.t_cham = tk.Text(ct, height=6, font=('Segoe UI', 9), wrap='word', relief='flat', bg='#fbfcfe', padx=8, pady=4)
        self.t_cham.grid(row=0, column=0, columnspan=2, sticky='ew')
        self.t_cham.tag_configure('dam', font=('Segoe UI Semibold', 9), foreground=C['dau']); self.t_cham.tag_configure('mo', foreground=C['mo'])
        self.t_cham.insert('end', 'Bấm 🤖 Gemini chấm tin để chấm điểm, rồi bấm vào 1 tin để xem lý do + góc viết gợi ý.', 'mo'); self.t_cham.configure(state='disabled')
        nut = ttk.Frame(ct, style='The.TFrame'); nut.grid(row=1, column=0, sticky='w', pady=(6, 0))
        ttk.Label(nut, text='Tích', style='The.TLabel').pack(side='left')
        self.v_cham_top = tk.StringVar(value='5')
        ttk.Spinbox(nut, from_=1, to=20, textvariable=self.v_cham_top, width=4).pack(side='left', padx=4)
        ttk.Button(nut, text='☑ tin đáng viết nhất', command=self._tich_top_cham).pack(side='left')
        ttk.Button(nut, text='📌 Đưa góc viết vào Ý riêng', command=self._goc_vao_y_rieng).pack(side='left', padx=6)
        self.v_goc_ai = tk.BooleanVar(value=self.ch.get('dung_goc_ai', True))
        ttk.Checkbutton(nut, text='Viết theo góc AI gợi ý (mỗi tin 1 bài)', variable=self.v_goc_ai).pack(side='left', padx=(8, 0))
        self._bang_thiet_lap(t, 5)
        self._hien_chu_de()

    def _ds_cham(self):
        """Tin thuộc phạm vi đang chọn (chưa lọc theo điểm)."""
        pv = self.v_cham_pv.get()
        if pv == self.PV_CHAM[0]: ds = [x for x in (self._tin_theo_url(u) for u in self.tv.get_children()) if x]
        else: ds = [x for x in self.tin if x.get('nhom') not in NHOM_TU_THEM and (pv == self.PV_CHAM[2] or la_hom_nay(x.get('ngay', '')))]
        thay, kq = set(), []
        for x in ds:
            if x['url'] not in thay: thay.add(x['url']); kq.append(x)
        return kq

    def _xep_cot_cham(self, c):
        self.v_cham_xep.set(self.XEP_CHAM[0] if c == 'viet' else self.XEP_CHAM[1]); self._hien_cham()

    def _hien_cham(self):
        if not hasattr(self, 'tv_cham'): return
        ds = self._ds_cham(); xep = self.v_cham_xep.get()
        def khoa(x):
            a = self.cham.get(x['url'])
            if not a: return (1, 0, 0)
            v, d = a.get('viet', 0), a.get('doc', 0)
            return (0, -(v if xep == self.XEP_CHAM[0] else d if xep == self.XEP_CHAM[1] else v + d), -(d if xep == self.XEP_CHAM[0] else v))
        ds.sort(key=khoa)
        an = 0; co = {x['url'] for x in ds}
        sel = self.tv_cham.selection(); self.tv_cham.delete(*self.tv_cham.get_children())
        for x in ds:
            u = x['url']; a = self.cham.get(u)
            if a and self.v_cham_trung.get() and a.get('trung') in co:   # trung su kien -> chi giu tin diem viet cao hon
                b = self.cham.get(a['trung'])
                if b and (b.get('viet', 0), b.get('doc', 0)) >= (a.get('viet', 0), a.get('doc', 0)): an += 1; continue
            tags = (['chon'] if u in self.chon else [])
            if not a: tags.append('chua'); vals = ('—', '—', '', str(x.get('ma') or ''), x.get('nhom', ''))
            else:
                tags.append('cao' if a['viet'] >= 8 or a['doc'] >= 9 else 'thap' if max(a['viet'], a['doc']) <= 3 else '')
                td = {'Tích cực': '▲ Tích cực', 'Tiêu cực': '▼ Tiêu cực'}.get(a.get('tacdong'), '■ Trung tính')
                vals = (f"{a['doc']}", f"{a['viet']}", td, ' '.join(a.get('ma') or []), x.get('nhom', ''))
            ten = ('≈ ' if a and a.get('trung') else '') + ('✓ ' if u in self.da_dung else '') + x['tieude']
            self.tv_cham.insert('', 'end', iid=u, values=('☑' if u in self.chon else '☐', *vals, ten), tags=[g for g in tags if g])
        con = [u for u in sel if self.tv_cham.exists(u)]
        if con: self.tv_cham.selection_set(con)
        da = sum(1 for x in ds if x['url'] in self.cham)
        self._hien_chu_de(f'{len(ds)} tin trong phạm vi · đã chấm {da}' + (f' · ẩn {an} tin trùng' if an else '') + (f' · chưa chấm {len(ds) - da} (chữ xám)' if da < len(ds) else ''))

    def _hien_chu_de(self, them=''):
        cd = self.ch.get('chu_de_ai') or {}
        nd = ('🔥 Chủ đề nóng (Gemini, ' + cd.get('luc', '') + '): ' + '  ·  '.join(cd.get('ds') or [])) if cd.get('ds') else '⭐ Gemini đóng vai tổng biên tập: chấm 📖 đáng đọc + ✍ đáng viết (0–10) cho từng tin, kèm lý do và góc viết gợi ý.'
        self.l_cham.configure(text=nd + (f'\n{them}' if them else ''))

    def _xem_cham(self):
        s = self.tv_cham.selection(); x = self._tin_theo_url(s[0]) if s else None
        if not x: return
        a = self.cham.get(x['url']); t = self.t_cham; t.configure(state='normal'); t.delete('1.0', 'end')
        t.insert('end', x['tieude'] + '\n', 'dam')
        t.insert('end', f"{x.get('nguon', '')} · {x.get('ngay', '')}" + ('  · ✓ trang đã viết tin này' if x['url'] in self.da_dung else '') + '\n', 'mo')
        if not a: t.insert('end', 'Chưa chấm – bấm 🤖 Gemini chấm tin.' + (f"\n{D.rut(x['tomtat'], 300)}" if x.get('tomtat') else ''), 'mo')
        else:
            t.insert('end', f"📖 Đáng đọc {a['doc']}/10 · ✍ Đáng viết {a['viet']}/10 · {a.get('tacdong', '')}" + (f" · mã {' '.join(a['ma'])}" if a.get('ma') else '') + (f" · nên viết: {a['muc']}" if a.get('muc') else '') + '\n', 'dam')
            if a.get('ly_do'): t.insert('end', 'Lý do: ', 'dam'); t.insert('end', a['ly_do'] + '\n')
            if a.get('goc_viet'): t.insert('end', 'Góc viết: ', 'dam'); t.insert('end', a['goc_viet'] + '\n')
            if a.get('tieu_de'): t.insert('end', 'Tiêu đề gợi ý: ', 'dam'); t.insert('end', a['tieu_de'] + '\n')
            if a.get('trung'):
                b = self._tin_theo_url(a['trung']); t.insert('end', '≈ Trùng sự kiện với: ' + D.rut((b or {}).get('tieude', a['trung']), 110) + '\n', 'mo')
        t.configure(state='disabled')

    def cham_ai(self):
        if self.ban: return
        self._luu_ch(); ch = dict(self.ch)
        ds = self._ds_cham()
        if not self.v_cham_lai.get(): ds = [x for x in ds if x['url'] not in self.cham]
        if not ds: return messagebox.showinfo(TEN_APP, 'Mọi tin trong phạm vi đã chấm rồi.\nTích "Chấm lại cả tin đã chấm" hoặc đổi phạm vi (vd Tất cả tin trong bản tin).')
        ds.sort(key=lambda x: (not la_hom_nay(x.get('ngay', '')), -self.diem.get(x['url'], 0)))   # tin hom nay / dang nong cham truoc
        n = self._cham_toi_da(); bo = max(0, len(ds) - n); ds = ds[:n]
        lo = -(-len(ds) // CT.LO)
        if lo > 4 and not messagebox.askyesno(TEN_APP, f'Chấm {len(ds)} tin = {lo} lượt Gemini. Tiếp tục?'): return
        bc = boi_canh_thi_truong(self.chiso, self.nganh); hot = ', '.join(f'{m} ({ly})' for m, ly in self.hot[:10])
        key = khoa_ai(ch); ten = ten_trang(); dd = dict(self.da_dung); pc = ch.get('phong_cach', '')
        self.log(f'⭐ Chấm {len(ds)} tin ({lo} lô)' + (f' – bỏ {bo} tin cũ / ít nóng vì quá {n} tin' if bo else ''))
        def moi_lo(kq_lo, chu_de, k, tong):
            def cap():
                self.cham.update(kq_lo)
                if chu_de: self.ch['chu_de_ai'] = {'ds': chu_de, 'luc': dt.datetime.now().strftime('%H:%M %d/%m')}
                self._hien_cham(); self._loc(); self.trang_thai(f'⭐ Đã chấm lô {k}/{tong}…')
            self.ui(cap)
        def viec():
            kq, _ = CT.cham(ds, key, bc, hot, ten, dd, pc, self.log, lambda: self.dung_co, moi_lo)
            self.ui(lambda: (CT.luu(self.cham), self._luu_ch(quiet=True)))
            if not kq: raise RuntimeError('Gemini không chấm được tin nào – xem dòng lỗi phía trên.')
            tot = sorted(kq.values(), key=lambda a: -a['viet'])[:3]
            self.log(f'⭐ Xong: chấm {len(kq)} tin. Đáng viết nhất: ' + ' | '.join(f"✍{a['viet']} {D.rut(a['tieude_goc'], 50)}" for a in tot))
            self.ui(lambda: (self.nb.select(self.tab_cham), self.v_cham_xep.set(self.XEP_CHAM[0]), self._hien_cham(), self.bell()))
        self.nb.select(self.tab_cham)
        self.chay_nen(viec, f'⭐ Gemini đang chấm {len(ds)} tin…')

    def _tich_top_cham(self):
        try: n = max(1, min(20, int(self.v_cham_top.get())))
        except Exception: n = 5
        ds = [u for u in self.tv_cham.get_children() if u in self.cham and u not in self.da_dung]
        ds.sort(key=lambda u: (-self.cham[u]['viet'], -self.cham[u]['doc']))
        moi = 0
        for u in ds[:n]:
            if u not in self.chon: self._dao(u); moi += 1
        if not ds: return self.trang_thai('Chưa có tin đã chấm (chưa viết) – bấm 🤖 Gemini chấm tin trước.')
        muc = [self.cham[u].get('muc') for u in ds[:n] if self.cham[u].get('muc')]
        self.trang_thai(f'☑ Đã tích thêm {moi} tin đáng viết nhất – bấm ✨ Phân tích & viết bài.' + (f' (Gemini gợi ý mức: {max(set(muc), key=muc.count)})' if muc else ''))

    def _goc_vao_y_rieng(self):
        s = self.tv_cham.selection(); a = self.cham.get(s[0]) if s else None
        if not a or not a.get('goc_viet'): return self.trang_thai('Chọn 1 tin đã chấm (có góc viết) trước.')
        for ty in self.t_yrs: ty.delete('1.0', 'end'); ty.insert('1.0', a['goc_viet'])
        if a.get('muc') in MUC and hasattr(self, 'v_muc'): self.v_muc.set(a['muc'])
        self.trang_thai('📌 Đã chép góc viết vào ô Ý riêng' + (f' + chọn mức {a["muc"]}' if a.get('muc') in MUC else '') + ' – sửa lại theo ý mình nếu cần.')

    def _xoa_cham(self):
        if not self.cham or not messagebox.askyesno(TEN_APP, f'Xóa điểm Gemini của {len(self.cham)} tin? (lần sau phải chấm lại, tốn lượt Gemini)'): return
        self.cham = {}; self.ch.pop('chu_de_ai', None); CT.luu(self.cham); self._luu_ch(quiet=True); self._loc()

    # ---------- TAB: BÀI ĐÃ LƯU (xem / xóa bài đã phân tích) ----------
    def _tab_luu(self):
        t = ttk.Frame(self.nb, padding=10); self.nb.add(t, text='🗂  Bài đã lưu'); self.tab_luu = t
        t.columnconfigure(1, weight=1); t.rowconfigure(1, weight=1)
        top = ttk.Frame(t); top.grid(row=0, column=0, columnspan=2, sticky='ew', pady=(0, 8))
        ttk.Button(top, text='⟳ Làm mới', command=self.nap_luu).pack(side='left')
        ttk.Button(top, text='📂 Mở thư mục', command=lambda: self._mo(self.ch['thu_muc'])).pack(side='left', padx=4)
        self.l_luu = ttk.Label(top, text='', foreground=C['mo']); self.l_luu.pack(side='left', padx=10)
        ttk.Button(top, text='↺ Bỏ dấu ✓ "đã dùng" của mọi tin / báo cáo', command=self._bo_da_dung).pack(side='right')
        ttk.Label(top, text='ngày').pack(side='right', padx=(4, 12))
        self.v_cu_hon = tk.IntVar(value=7); ttk.Spinbox(top, from_=1, to=365, textvariable=self.v_cu_hon, width=5).pack(side='right')
        ttk.Button(top, text='🗑 Xóa bài cũ hơn', command=self._xoa_cu_hon).pack(side='right', padx=(0, 4))
        trai = ttk.Frame(t); trai.grid(row=1, column=0, sticky='nsw')
        ttk.Label(trai, text='Kéo chuột để quét chọn nhiều · Ctrl / Shift chọn thêm · Delete = xóa · cột "Bài viết" = bài còn ở tab Bài viết',
                  foreground=C['mo'], font=('Segoe UI', 8)).pack(anchor='w')
        fl = ttk.Frame(trai); fl.pack(fill='both', expand=True)
        self.tv_luu = ttk.Treeview(fl, columns=('bv', 'so'), show='tree headings', selectmode='extended', height=22)
        self.tv_luu.heading('#0', text='Ngày / bài'); self.tv_luu.column('#0', width=330)
        self.tv_luu.heading('bv', text='Bài viết'); self.tv_luu.column('bv', width=80, anchor='center', stretch=False)
        self.tv_luu.heading('so', text='Dung lượng'); self.tv_luu.column('so', width=80, anchor='e', stretch=False)
        sb = ttk.Scrollbar(fl, orient='vertical', command=self.tv_luu.yview); self.tv_luu.configure(yscrollcommand=sb.set)
        self.tv_luu.pack(side='left', fill='both', expand=True); sb.pack(side='left', fill='y')
        self.tv_luu.tag_configure('ngay', font=('Segoe UI Semibold', 10), background='#eef2f8'); self.tv_luu.tag_configure('le', foreground='#9aa3b2')
        self.tv_luu.bind('<<TreeviewSelect>>', self._xem_luu); self.tv_luu.bind('<Delete>', lambda e: self._xoa_luu())
        self.tv_luu.bind('<Double-1>', lambda e: self._mo_file_luu())
        self._keo_chon(self.tv_luu)
        phai = ttk.Frame(t, style='The.TFrame', padding=12); phai.grid(row=1, column=1, sticky='nsew', padx=(12, 0))
        phai.columnconfigure(0, weight=1); phai.rowconfigure(1, weight=1)
        self.l_luu_ten = ttk.Label(phai, text='Chọn 1 bài bên trái để xem. Kéo chuột / Ctrl / Shift chọn nhiều rồi bấm Xóa.', style='Muc.TLabel', wraplength=700)
        self.l_luu_ten.grid(row=0, column=0, columnspan=2, sticky='w')
        o_luu = ttk.Frame(phai, style='The.TFrame'); o_luu.grid(row=1, column=0, sticky='nsew', pady=8)
        o_luu.columnconfigure(0, weight=1); o_luu.rowconfigure(0, weight=1)
        self.t_luu = tk.Text(o_luu, font=('Segoe UI', 10), wrap='word', relief='flat', bg='#fbfcfe', padx=10, pady=8, height=8)
        sb_luu = ttk.Scrollbar(o_luu, orient='vertical', command=self.t_luu.yview); self.t_luu.configure(yscrollcommand=sb_luu.set)
        self.t_luu.grid(row=0, column=0, sticky='nsew'); sb_luu.grid(row=0, column=1, sticky='ns')
        self.l_luu_anh = tk.Label(phai, bg=C['the'], text='', fg=C['mo']); self.l_luu_anh.grid(row=1, column=1, sticky='n', padx=(12, 0), pady=8)
        nut = ttk.Frame(phai, style='The.TFrame'); nut.grid(row=2, column=0, columnspan=2, sticky='ew')
        ttk.Button(nut, text='🗑 Xóa mục đang chọn', style='Vang.TButton', command=self._xoa_luu).pack(side='left')
        ttk.Button(nut, text='📋 Sao chép chữ', command=lambda: (self.clipboard_clear(), self.clipboard_append(self.t_luu.get('1.0', 'end').strip()), self.trang_thai('✓ Đã sao chép.'))).pack(side='left', padx=6)
        ttk.Button(nut, text='🖼 Sao chép ảnh', command=self._chep_anh_luu).pack(side='left')
        ttk.Label(nut, text='Xóa ở đây = xóa luôn ở tab Bài viết', style='Mo.TLabel').pack(side='right')
        self.nap_luu()

    def nap_luu(self):
        if not hasattr(self, 'tv_luu'): return
        goc = self.ch.get('thu_muc') or CH_MAC_DINH['thu_muc']
        mo = {d for d in self.tv_luu.get_children() if self.tv_luu.item(d, 'open')}; chon = self.tv_luu.selection()
        self.tv_luu.delete(*self.tv_luu.get_children()); tong = 0
        bv_file = {self._np(r.get('file')) for r in self.kq if r.get('file')}
        bv_anh = {}
        for r in self.kq:
            for k in ('anh_luu', 'anh', 'video'):
                if r.get(k): bv_anh[self._np(r[k])] = bv_anh.get(self._np(r[k]), 0) + 1
        if os.path.isdir(goc):
            for ngay in sorted(os.listdir(goc), reverse=True):
                d = os.path.join(goc, ngay)
                if not os.path.isdir(d): continue
                fs = sorted([f for f in os.listdir(d) if f.lower().endswith(('.txt', '.png', '.jpg', '.mp4'))], reverse=True)
                try: nhan = dt.date.fromisoformat(ngay).strftime('%d/%m/%Y')
                except Exception: nhan = ngay
                kb = sum(os.path.getsize(os.path.join(d, f)) for f in fs) // 1024
                co_bv = sum(1 for f in fs if self._np(os.path.join(d, f)) in bv_file)
                self.tv_luu.insert('', 'end', iid=d, text=f'📅 {nhan}  ({sum(f.endswith(".txt") for f in fs)} bài)', values=(f'{co_bv} bài', f'{kb:,} KB'.replace(',', '.')),
                                   tags=('ngay',), open=(d in mo or (not mo and tong == 0)))
                for f in fs:
                    p = os.path.join(d, f); m = re.match(r'(\d{2})(\d{2})_(\d+)_(.*)\.(\w+)$', f)
                    ten = f'{m.group(1)}:{m.group(2)} · {m.group(4).replace("_", " ")}' if m else f
                    if f.endswith('.txt'): bv = '✓ có' if self._np(p) in bv_file else '—'
                    else: n = bv_anh.get(self._np(p), 0); bv = f'{n} bài' if n else '—'
                    self.tv_luu.insert(d, 'end', iid=p, text=('📝 ' if f.endswith('.txt') else '🎬 ' if f.lower().endswith('.mp4') else '🖼 ') + ten,
                                       values=(bv, f'{os.path.getsize(p) // 1024:,} KB'.replace(',', '.')), tags=() if bv != '—' else ('le',))
                tong += 1
        self.l_luu.configure(text=f'{tong} ngày · thư mục: {goc}')
        con = [x for x in chon if self.tv_luu.exists(x)]
        if con: self.tv_luu.selection_set(con)

    def _xem_luu(self, e=None):
        s = self.tv_luu.selection()
        if not s: return
        p = s[0]; self._anh_luu = None; self._anh_luu_p = ''; self.l_luu_anh.configure(image='', text='')
        if os.path.isdir(p):
            self.l_luu_ten.configure(text=f'{self.tv_luu.item(p, "text")} – bấm Xóa để xóa cả ngày'); self.t_luu.delete('1.0', 'end'); return
        self.l_luu_ten.configure(text=os.path.basename(p))
        self.t_luu.delete('1.0', 'end')
        anh = p if not p.endswith('.txt') else ''
        if p.lower().endswith('.mp4'):   # video: hien 1 khung hinh (anh xem truoc de o thu muc tam, khong lan vao Bai da luu)
            self.t_luu.insert('1.0', f'🎬 Video – bấm "Mở file" để xem.\n{p}'); anh = ''
            import tempfile, hashlib
            kh = os.path.join(tempfile.gettempdir(), 'tt_video_xem_' + hashlib.md5(p.encode()).hexdigest()[:12] + '.jpg')
            try:
                if not os.path.exists(kh):
                    import ffmpeg_tim; subprocess.run([ffmpeg_tim.ffmpeg(), '-loglevel', 'error', '-y', '-ss', '2', '-i', p, '-frames:v', '1', '-vf', 'scale=270:-1', kh],
                                                      creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), timeout=20)
                if os.path.exists(kh): anh = kh
            except Exception: pass
        if p.endswith('.txt'):
            try: self.t_luu.insert('1.0', open(p, encoding='utf-8').read())
            except Exception as ex: self.t_luu.insert('1.0', f'Không đọc được: {ex}')
            ds = [os.path.join(os.path.dirname(p), f) for f in os.listdir(os.path.dirname(p)) if f.endswith('.png') and f[:4] == os.path.basename(p)[:4]]
            anh = ds[0] if ds else ''
        if anh:
            try:
                from PIL import ImageTk
                im = Image.open(anh); im.thumbnail((260, 330)); self._anh_luu = ImageTk.PhotoImage(im); self.l_luu_anh.configure(image=self._anh_luu)
            except Exception: pass
        self._anh_luu_p = anh

    def _chep_anh_luu(self):
        p = getattr(self, '_anh_luu_p', '')
        if not p: return self.trang_thai('Mục này không có ảnh.')
        try: chep_anh_clipboard(p); self.trang_thai('✓ Đã sao chép ảnh – Ctrl+V để dán.')
        except Exception as e: self.trang_thai(f'✗ Không chép được ảnh: {e}')

    def _mo_file_luu(self):
        s = self.tv_luu.selection()
        if s:
            try: os.startfile(s[0])
            except Exception: pass

    def _xoa_duong_dan(self, ds, hoi=None):
        """Xóa file / thư mục ngày (Bài đã lưu) + ĐỒNG BỘ tab Bài viết:
           file chữ bị xóa -> bài tương ứng mất khỏi tab Bài viết; ảnh bị xóa -> các bài dùng ảnh đó thành 'không ảnh';
           ảnh của lần viết không còn bài nào -> xóa kèm. hoi(msg) -> True/False để hỏi trước khi xóa."""
        files = []
        for p in ds:
            if os.path.isdir(p): files += [os.path.join(p, f) for f in os.listdir(p)]
            elif os.path.exists(p): files.append(p)
        files = list(dict.fromkeys(files)); mat = {self._np(f) for f in files}
        bo = [r for r in self.kq if r.get('file') and self._np(r['file']) in mat]                 # bai mat khoi tab Bai viet
        con = [r for r in self.kq if r not in bo]
        mat_anh = [r for r in con if any(r.get(k) and self._np(r[k]) in mat for k in ('anh', 'anh_luu', 'video'))]
        # anh di kem: anh cua cac bai bi xoa ma khong con bai nao dung
        _, anh_kem, _ = self._file_cua_bai(bo, con)
        anh_kem = [a for a in anh_kem if self._np(a) not in mat]
        # anh trong thu muc ngay khong con file chu nao cung lan viet (HHMM_) va khong bai nao dung
        dung = {self._np(r.get(k)) for r in con for k in ('anh', 'anh_luu', 'video') if r.get(k)}
        for d in {os.path.dirname(f) for f in files if f.endswith('.txt')}:
            if not os.path.isdir(d): continue
            con_txt = {f[:5] for f in os.listdir(d) if f.endswith('.txt') and self._np(os.path.join(d, f)) not in mat}
            for f in os.listdir(d):
                p = os.path.join(d, f)
                if f.lower().endswith(('.png', '.jpg')) and f[:5] not in con_txt and self._np(p) not in mat | dung and p not in anh_kem and \
                        any(os.path.basename(x)[:5] == f[:5] for x in files): anh_kem.append(p)
        if hoi:
            n_txt = sum(f.endswith('.txt') for f in files); n_anh = len(files) - n_txt
            msg = f'Xóa {n_txt} file chữ' + (f' + {n_anh} ảnh' if n_anh else '') + (f' + {len(anh_kem)} ảnh đi kèm (không còn bài nào dùng)' if anh_kem else '') + '?'
            msg += f'\n\n• Tab 📝 Bài viết: CÙNG XÓA {len(bo)} bài' if bo else '\n\n• Tab 📝 Bài viết: không có bài nào bị xóa theo'
            if mat_anh: msg += f'\n• {len(mat_anh)} bài ở tab Bài viết sẽ mất ảnh (chữ vẫn giữ)'
            if not hoi(msg + '\n\nKhông khôi phục được.'): return None
        for p in ds:
            if os.path.isdir(p):
                try: shutil.rmtree(p)
                except Exception as e: self.log(f'✗ Không xóa được {p}: {e}')
        for f in files + anh_kem:
            if os.path.exists(f): self._xoa_file(f)
        ban_lam = set()
        for r in mat_anh:   # xoa anh o Bai da luu = bai do bo anh han (ca ban lam viec trong anh_bai_dang)
            mat_hinh = any(r.get(k) and self._np(r[k]) in mat for k in ('anh', 'anh_luu'))
            for k in ('anh', 'anh_luu'):
                if r.get(k) and mat_hinh: ban_lam.add(r[k]); r[k] = ''
            if r.get('video') and self._np(r['video']) in mat: r['video'] = ''   # xoa video o Bai da luu -> bai thanh 'chua co video'
        con_dung = {self._np(r.get(k)) for r in con for k in ('anh', 'anh_luu', 'video') if r.get(k)}
        for f in ban_lam:
            if os.path.exists(f) and self._np(f) not in con_dung: self._xoa_file(f)
        if bo or mat_anh:
            self.kq = con; self._luu_kq(); self.nap_kq()
        self.nap_luu(); self.t_luu.delete('1.0', 'end'); self.l_luu_anh.configure(image='')
        return len(files) + len(anh_kem), len(bo)

    def _xoa_luu(self):
        s = list(self.tv_luu.selection())
        if not s: return self.trang_thai('Chọn bài / ngày cần xóa (kéo chuột quét, hoặc giữ Ctrl / Shift để chọn nhiều).')
        kq = self._xoa_duong_dan(s, hoi=lambda m: messagebox.askyesno(TEN_APP, m))
        if kq: self.trang_thai(f'✓ Đã xóa {kq[0]} file' + (f' · {kq[1]} bài ở tab Bài viết cũng đã xóa' if kq[1] else '') + '.')

    def _xoa_cu_hon(self):
        try: so = max(1, int(self.v_cu_hon.get()))
        except Exception: so = 7
        goc = self.ch.get('thu_muc') or CH_MAC_DINH['thu_muc']; moc = (dt.date.today() - dt.timedelta(days=so)).isoformat()
        ds = [os.path.join(goc, d) for d in os.listdir(goc) if os.path.isdir(os.path.join(goc, d)) and d < moc] if os.path.isdir(goc) else []
        if not ds: return self.trang_thai(f'Không có bài nào cũ hơn {so} ngày.')
        kq = self._xoa_duong_dan(ds, hoi=lambda m: messagebox.askyesno(TEN_APP, f'Xóa {len(ds)} ngày cũ hơn {so} ngày.\n\n' + m))
        if kq: self.trang_thai(f'✓ Đã xóa {len(ds)} ngày ({kq[0]} file, {kq[1]} bài ở tab Bài viết).')

    def _bo_da_dung(self):
        if not self.da_dung: return self.trang_thai('Chưa có tin nào bị đánh dấu đã dùng.')
        if not messagebox.askyesno(TEN_APP, f'Bỏ dấu ✓ "đã dùng" của {len(self.da_dung)} tin / báo cáo?\n(Tin sẽ hiện lại như chưa phân tích; bài đã viết vẫn giữ.)'): return
        self.da_dung = {}; D.ghi_json(DA_DUNG, self.da_dung); self._loc(); self._loc_bc(); self.trang_thai('✓ Đã bỏ dấu đã dùng.')

    # ---------- TAB 1c: BÁO CÁO CTCK (cấu tạo y hệt Chọn tin) ----------
    def _tab_bc(self):
        t = ttk.Frame(self.nb, padding=10); self.nb.add(t, text='📑  Báo cáo CTCK'); self.tab_bc = t
        t.columnconfigure(0, weight=1); t.rowconfigure(2, weight=1)
        loc = ttk.Frame(t); loc.grid(row=0, column=0, sticky='ew', pady=(0, 8))
        r1 = ttk.Frame(loc); r1.pack(fill='x')
        ttk.Label(r1, text='CTCK').pack(side='left')
        self.v_bc_ctck = tk.StringVar(value='Tất cả')
        self.cb_bc_ctck = ttk.Combobox(r1, textvariable=self.v_bc_ctck, state='readonly', width=20, values=['Tất cả']); self.cb_bc_ctck.pack(side='left', padx=(4, 12))
        self.cb_bc_ctck.bind('<<ComboboxSelected>>', lambda e: self._loc_bc())
        ttk.Label(r1, text='Tìm mã / tiêu đề').pack(side='left')
        self.v_bc_tim = tk.StringVar(); ttk.Entry(r1, textvariable=self.v_bc_tim, width=22).pack(side='left', padx=(4, 12))
        self.v_bc_tim.trace_add('write', lambda *a: self._loc_bc())
        self.v_bc_tg = tk.StringVar(value='30 ngày')
        cb = ttk.Combobox(r1, textvariable=self.v_bc_tg, state='readonly', width=12, values=['Hôm nay', '3 ngày', '7 ngày', '30 ngày', '90 ngày', 'Tất cả thời gian'])
        cb.pack(side='left'); cb.bind('<<ComboboxSelected>>', lambda e: self._loc_bc())
        ttk.Button(r1, text='⟳ Tải báo cáo', style='Xanh.TButton', command=self.tai_bc).pack(side='right')
        r2 = ttk.Frame(loc); r2.pack(fill='x', pady=(6, 0))
        self.v_bc_ma = tk.BooleanVar(value=True); self.v_bc_moi = tk.BooleanVar(value=False); self.v_bc_cu = tk.BooleanVar(value=False)
        self.v_bc_pdf = tk.BooleanVar(value=False)
        for txt, v in [('Chỉ báo cáo có mã CP', self.v_bc_ma), ('Chỉ báo cáo mới (24 giờ)', self.v_bc_moi), ('Chỉ có file PDF', self.v_bc_pdf), ('Ẩn báo cáo đã dùng', self.v_bc_cu)]:
            ttk.Checkbutton(r2, text=txt, variable=v, command=self._loc_bc).pack(side='left', padx=(0, 12))
        ttk.Button(r2, text='Bỏ chọn', command=lambda: self._chon_het(False, self.tv_bc)).pack(side='right', padx=4)
        ttk.Button(r2, text='Chọn hết', command=lambda: self._chon_het(True, self.tv_bc)).pack(side='right')
        self.l_bc = ttk.Label(r2, text='', foreground=C['mo']); self.l_bc.pack(side='right', padx=12)
        r0 = tk.Frame(loc, bg=C['nen']); r0.pack(fill='x', pady=(0, 6), before=r1)
        tk.Label(r0, text='Loại báo cáo:', bg=C['nen'], fg=C['dau'], font=('Segoe UI Semibold', 10)).pack(side='left', padx=(0, 8))
        self.v_bc_loai = tk.StringVar(value='cp'); self.b_loai = {}
        for k, ten in [('cp', '🏢 Cổ phiếu'), ('nganh', '🏭 Ngành'), ('vm', '📊 Vĩ mô'), ('all', '📚 Tất cả')]:
            b = tk.Radiobutton(r0, text=ten, value=k, variable=self.v_bc_loai, indicatoron=False, command=self._loc_bc, font=('Segoe UI', 10, 'bold'),
                               bg='#e3e8f0', fg=C['dau'], selectcolor=C['vang'], activebackground='#f0c450', relief='flat', bd=0, padx=16, pady=5, cursor='hand2')
            b.pack(side='left', padx=(0, 6)); self.b_loai[k] = (b, ten)
        self._khung_chon(t, 1)
        fr = ttk.Frame(t); fr.grid(row=2, column=0, sticky='nsew')
        cot = [('chon', '✓', 36, False, 'center'), ('ma', 'Mã', 56, False, 'w'), ('tieude', 'Tiêu đề', 470, True, 'w'), ('nguon', 'Nguồn', 78, False, 'w'),
               ('kn', 'Khuyến nghị', 100, False, 'w'), ('gia', 'Giá mục tiêu', 92, False, 'e'), ('up', 'Upside', 70, False, 'e'),
               ('ngay', 'Ngày', 86, False, 'center'), ('tl', 'Tài liệu', 62, False, 'center')]
        self.tv_bc = ttk.Treeview(fr, columns=[c[0] for c in cot], show='headings', selectmode='extended')
        for c, ten, w, st, an in cot:
            self.tv_bc.heading(c, text=ten); self.tv_bc.column(c, width=w, stretch=st, anchor=an)
        sb = ttk.Scrollbar(fr, orient='vertical', command=self.tv_bc.yview); self.tv_bc.configure(yscrollcommand=sb.set)
        self.tv_bc.pack(side='left', fill='both', expand=True); sb.pack(side='left', fill='y')
        self.tv_bc.tag_configure('chon', background='#fff6dc'); self.tv_bc.tag_configure('cu', foreground='#9aa3b2')
        self.tv_bc.tag_configure('mua', foreground='#13803f'); self.tv_bc.tag_configure('ban', foreground=C['do'])
        self.tv_bc.tag_configure('moi', font=('Segoe UI', 10, 'bold'))
        self.tv_bc.bind('<Button-1>', lambda e: self._bam_tv(e, self.tv_bc)); self.tv_bc.bind('<space>', lambda e: self._space(self.tv_bc))
        self._keo_chon(self.tv_bc, tich=True)
        self.tv_bc.bind('<<TreeviewSelect>>', lambda e: self._xem_tin(self.tv_bc, self.l_xem3)); self.tv_bc.bind('<Double-1>', lambda e: self._mo_url((self.tv_bc.selection() or [''])[0]))
        self.l_xem3 = ttk.Label(t, text='Bấm ô ☐ để chọn báo cáo. Nhấp đúp để mở PDF / trang gốc. 🔒 = CTCK bắt đăng nhập, tool có thể không đọc được.',
                                foreground=C['mo'], wraplength=760, justify='left')
        self.l_xem3.grid(row=3, column=0, sticky='ew', pady=(6, 0))
        self._bang_thiet_lap(t, 4)

    def tai_bc(self):
        nguon = self.ch.get('nguon_bc') or BAO_CAO_MAC_DINH
        self.l_bc.configure(text='đang tải…')
        def w():
            try:
                bc = tai_bao_cao(nguon); self.ui(lambda: self._nhan_bc(bc)); self.log(f'📑 Đã tải {len(bc)} báo cáo CTCK')
            except Exception as e:
                self.log(f'✗ Không tải được báo cáo CTCK: {D.rut(str(e), 200)}'); self.ui(lambda: self.l_bc.configure(text='lỗi tải'))
        threading.Thread(target=w, daemon=True).start()

    def _nhan_bc(self, bc):
        self.bc = bc; self._bc_idx = {x['url']: x for x in bc}
        ds = sorted({x['nguon'] for x in bc if x['nguon']})
        self.cb_bc_ctck.configure(values=['Tất cả'] + ds)
        dem = {'cp': sum(not x['kind'] for x in bc), 'nganh': sum(x['kind'] == 'nganh' for x in bc), 'vm': sum(x['kind'] == 'vm' for x in bc), 'all': len(bc)}
        for k, (b, ten) in self.b_loai.items(): b.configure(text=f'{ten} ({dem[k]})')
        self._tinh_hot(); self._loc(); self._loc_bc(); self._ve_chon()

    def _loc_bc(self):
        if not hasattr(self, 'tv_bc'): return
        n = self.v_bc_ctck.get(); k = D._khong_dau(self.v_bc_tim.get().strip().lower()); loai = self.v_bc_loai.get()
        so_ngay = {'Hôm nay': 0, '3 ngày': 3, '7 ngày': 7, '30 ngày': 30, '90 ngày': 90}.get(self.v_bc_tg.get())
        tu = (dt.date.today() - dt.timedelta(days=so_ngay)).isoformat() if so_ngay is not None else ''
        moi_tu = (dt.datetime.now() - dt.timedelta(hours=24)).isoformat(timespec='seconds')
        ds = []
        for x in self.bc:
            if loai == 'cp' and x['kind']: continue
            if loai in ('nganh', 'vm') and x['kind'] != loai: continue
            if n != 'Tất cả' and x['nguon'] != n: continue
            if self.v_bc_ma.get() and loai == 'cp' and not x['ma']: continue
            if tu and x['ngay_iso'] < tu: continue
            if self.v_bc_moi.get() and x['first_seen'] < moi_tu: continue
            if self.v_bc_pdf.get() and x['tl'] != 'PDF': continue
            if self.v_bc_cu.get() and x['url'] in self.da_dung: continue
            if k and k not in D._khong_dau((x['ma'] + ' ' + x['tieude'] + ' ' + x['nguon']).lower()): continue
            ds.append(x)
        self.tv_bc.delete(*self.tv_bc.get_children())
        for x in ds[:1500]:
            u = x['url']; cu = u in self.da_dung
            tags = (['chon'] if u in self.chon else []) + (['cu'] if cu else []) + ([x['rec_tag']] if x['rec_tag'] and not cu else []) + (['moi'] if x['first_seen'] >= moi_tu else [])
            self.tv_bc.insert('', 'end', iid=u, values=('☑' if u in self.chon else '☐', x['ma'], ('✓ ' if cu else '') + x['tieude'], x['nguon'], x['kn'],
                                                       x['gia'], x['up'], x['ngay'], x['tl']), tags=tags)
        self.l_bc.configure(text=f'hiện {len(ds)}/{len(self.bc)} báo cáo')

    # ---------- TAB 1b: LINK & FILE (cấu tạo y hệt Chọn tin) ----------
    def _tab_link(self):
        t = ttk.Frame(self.nb, padding=10); self.nb.add(t, text='🔗  Link & File'); self.tab_link = t
        t.columnconfigure(0, weight=1); t.rowconfigure(2, weight=1)
        top = ttk.Frame(t); top.grid(row=0, column=0, sticky='ew', pady=(0, 8)); top.columnconfigure(0, weight=1)
        ttk.Label(top, text='Dán link (nhiều link: mỗi dòng 1 link hoặc cách nhau dấu cách) – báo, PDF báo cáo, Google News…').grid(row=0, column=0, columnspan=2, sticky='w')
        self.t_link = tk.Text(top, height=3, font=('Segoe UI', 10), relief='solid', bd=1, wrap='word'); self.t_link.grid(row=1, column=0, sticky='ew', pady=(2, 0))
        self.t_link.bind('<Control-Return>', lambda e: (self._them_link_o(), 'break')[1])
        nb_ = ttk.Frame(top); nb_.grid(row=1, column=1, sticky='ns', padx=(8, 0))
        ttk.Button(nb_, text='＋ Thêm link', style='Xanh.TButton', command=self._them_link_o).pack(fill='x')
        ttk.Button(nb_, text='📋 Dán & thêm', command=self._dan_link).pack(fill='x', pady=(4, 0))
        h2 = ttk.Frame(top); h2.grid(row=2, column=0, columnspan=2, sticky='ew', pady=(6, 0))
        ttk.Button(h2, text='📄 Thêm file (Word / PDF / TXT)…', command=self._them_file).pack(side='left')
        ttk.Button(h2, text='📁 Thêm cả thư mục…', command=self._them_thu_muc).pack(side='left', padx=4)
        ttk.Button(h2, text='🗑 Xóa mục đang chọn', command=self._xoa_link_chon).pack(side='right')
        ttk.Button(h2, text='Bỏ chọn', command=lambda: self._chon_het(False, self.tv_link)).pack(side='right', padx=4)
        ttk.Button(h2, text='Chọn hết', command=lambda: self._chon_het(True, self.tv_link)).pack(side='right')
        self._khung_chon(t, 1)
        fr = ttk.Frame(t); fr.grid(row=2, column=0, sticky='nsew')
        self.tv_link = ttk.Treeview(fr, columns=('chon', 'nhom', 'ngay', 'nguon', 'tieude', 'xoa'), show='headings', selectmode='extended')
        for c, ten, w, st in [('chon', '✓', 40, False), ('nhom', 'Loại', 110, False), ('ngay', 'Ngày', 80, False), ('nguon', 'Nguồn', 160, False), ('tieude', 'Tiêu đề', 560, True), ('xoa', '✕', 40, False)]:
            self.tv_link.heading(c, text=ten); self.tv_link.column(c, width=w, stretch=st, anchor='center' if c in ('chon', 'ngay', 'xoa') else 'w')
        sb = ttk.Scrollbar(fr, orient='vertical', command=self.tv_link.yview); self.tv_link.configure(yscrollcommand=sb.set)
        self.tv_link.pack(side='left', fill='both', expand=True); sb.pack(side='left', fill='y')
        self.tv_link.tag_configure('chon', background='#fff6dc'); self.tv_link.tag_configure('cu', foreground='#9aa3b2'); self.tv_link.tag_configure('dang', foreground=C['mo'])
        self.tv_link.bind('<Button-1>', lambda e: self._bam_tv(e, self.tv_link)); self.tv_link.bind('<space>', lambda e: self._space(self.tv_link))
        self.tv_link.bind('<Delete>', lambda e: self._xoa_link_chon()); self._keo_chon(self.tv_link, tich=True)
        self.tv_link.bind('<<TreeviewSelect>>', lambda e: self._xem_tin(self.tv_link, self.l_xem2)); self.tv_link.bind('<Double-1>', lambda e: self._mo_url((self.tv_link.selection() or [''])[0]))
        self.l_xem2 = ttk.Label(t, text='Link / file thêm vào được tự chọn ☑. Bấm ✕ để xóa hẳn khỏi danh sách. Nhấp đúp để mở.', foreground=C['mo'], wraplength=760, justify='left')
        self.l_xem2.grid(row=3, column=0, sticky='ew', pady=(6, 0))
        self._bang_thiet_lap(t, 4)
        self._hien_link(); self._ve_chon(); self._dem()

    def _hien_link(self):
        if not hasattr(self, 'tv_link'): return
        self.tv_link.delete(*self.tv_link.get_children())
        for x in [x for x in self.tin if x.get('nhom') in NHOM_TU_THEM]:
            u = x['url']; cu = u in self.da_dung
            tags = (['chon'] if u in self.chon else []) + (['cu'] if cu else []) + (['dang'] if x.get('dang_doc') else [])
            self.tv_link.insert('', 'end', iid=u, values=('☑' if u in self.chon else '☐', x.get('nhom', ''), x.get('ngay', ''), D.rut(x.get('nguon', ''), 26),
                                                          ('✓ ' if cu else '') + x['tieude'], '✕'), tags=tags)

    def _loai(self, u):
        if not os.path.exists(u): return '🔗 Link'
        return {'.pdf': '📕 PDF', '.docx': '📘 Word', '.txt': '📄 TXT', '.md': '📄 TXT'}.get(os.path.splitext(u)[1].lower(), '📄 File')

    def _them_muc(self, ds_url):
        moi = 0
        for u in ds_url:
            u = u.strip().strip('"')
            if not u or self._tin_theo_url(u):
                if u: self.chon[u] = True
                continue
            la_file = os.path.exists(u)
            x = {'nhom': self._loai(u), 'tieude': os.path.basename(u) if la_file else u, 'ngay': dt.date.today().strftime('%d/%m'), 'url': u, 'tomtat': '', 'ma': '',
                 'nguon': 'File trên máy' if la_file else re.sub(r'^www\.', '', requests_netloc(u)), 'dang_doc': True}
            self.tin.insert(0, x); self.chon[u] = True; moi += 1
            threading.Thread(target=self._doc_tieu_de, args=(x,), daemon=True).start()
        self._luu_tu_them(); self._hien_link(); self._ve_chon(); self._dem()
        if moi: self.log(f'🔗 Đã thêm {moi} link/file – đang đọc tiêu đề…')

    def _doc_tieu_de(self, x):
        try:
            b = D.doc_tho(x['url'], lambda *a: None)
            x['tieude'] = b.get('tieude') or x['tieude']; x['nguon'] = b.get('nguon') or x['nguon']
            x['tomtat'] = D.rut(b.get('sapo') or ' '.join((b.get('doan') or [])[:2]), 300)
        except Exception as e:
            x['tomtat'] = f'⚠ Chưa đọc được: {D.rut(str(e), 160)}'
        x.pop('dang_doc', None)
        self.ui(lambda: (self._luu_tu_them(), self._hien_link(), self._ve_chon()))

    def _them_link_o(self):
        ds = [u for u in re.split(r'\s+', self.t_link.get('1.0', 'end')) if u.startswith('http')]
        if not ds: return self.trang_thai('Chưa có link nào (link phải bắt đầu bằng http).')
        self.t_link.delete('1.0', 'end'); self._them_muc(ds)

    def _dan_link(self):
        try: t = self.clipboard_get()
        except Exception: t = ''
        ds = [u for u in re.split(r'\s+', t) if u.startswith('http')]
        if not ds: return self.trang_thai('Bộ nhớ tạm không có link.')
        self._them_muc(ds)

    def _them_file(self):
        ds = filedialog.askopenfilenames(title='Chọn file (giữ Ctrl để chọn nhiều)', filetypes=[('Tài liệu', '*.pdf *.docx *.txt *.md'), ('Tất cả', '*.*')])
        if ds: self._them_muc([os.path.normpath(p) for p in ds])

    def _them_thu_muc(self):
        d = filedialog.askdirectory(title='Chọn thư mục chứa file PDF / Word / TXT')
        if not d: return
        ds = [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith(('.pdf', '.docx', '.txt', '.md'))]
        if not ds: return self.trang_thai('Thư mục không có file PDF / Word / TXT.')
        self._them_muc(ds)

    def _xoa_link(self, u):
        self.tin = [x for x in self.tin if x['url'] != u]; self.chon.pop(u, None)
        self._luu_tu_them(); self._hien_link(); self._ve_chon(); self._dem()

    def _xoa_link_chon(self):
        for u in list(self.tv_link.selection()): self._xoa_link(u)

    def _luu_tu_them(self):
        try: D.ghi_json(TU_THEM, [{k: v for k, v in x.items() if k != 'dang_doc'} for x in self.tin if x.get('nhom') in NHOM_TU_THEM][:200])
        except Exception: pass

    # ---------- xử lý chọn (dùng chung 2 tab) ----------
    def _dem(self):
        for l in self.l_dems: l.configure(text=f'Đã chọn {len(self.chon)} tin')

    def _tinh_hot(self):
        try: self.diem, self.hot, self.tin_ma = tinh_hot([x for x in self.tin if x.get('nhom') not in NHOM_TU_THEM], self.cophieu, self.bc, self.da_dung)
        except Exception as e: self.log(f'Tính tin hot lỗi: {e}'); return
        t = self.f_hot; t.configure(state='normal'); t.delete('1.0', 'end')
        for w in t.winfo_children(): w.destroy()
        if not self.hot:
            t.insert('end', '(chưa có mã nào đủ nóng – cần tin hôm nay / giá chạy mạnh / báo cáo CTCK mới)', 'nho'); t.configure(state='disabled', height=1); return
        loc = self.v_tim.get().strip()
        for ma, ly in self.hot:
            b = tk.Button(t, text=f'{ma} · {ly}', relief='flat', bg=C['vang'] if ma == loc else '#fde8e8', fg=C['dau'], activebackground=C['vang'],
                          font=('Segoe UI', 9, 'bold'), cursor='hand2', padx=8, pady=1, command=lambda m=ma: self._bam_ma_hot(m))
            t.window_create('end', window=b, padx=2, pady=1)
        b = tk.Button(t, text='✕ bỏ lọc', relief='flat', bg=C['nen'], fg=C['mo'], cursor='hand2', command=self._bo_loc_ma)
        t.window_create('end', window=b, padx=6)
        t.configure(state='disabled'); self.after(50, self._co_hot)

    def _l_hot(self, txt):
        """Dong thong bao duoi thanh ma hot: trong thi AN han (khong chiem cho cua danh sach tin)."""
        self.l_hot.configure(text=txt)
        if txt: self.l_hot.grid()
        else: self.l_hot.grid_remove()

    def _bo_loc_ma(self):
        m = self.v_tim.get().strip(); self.v_tim.set('')
        if hasattr(self, 'v_bc_tim') and self.v_bc_tim.get().strip() == m: self.v_bc_tim.set('')
        self._l_hot(''); self._tinh_hot()

    def _co_hot(self):
        """Thanh ma hot tu cao len khi nhieu ma phai xuong dong (o Text: chieu cao tinh theo dong chu, khong theo nut)."""
        try:
            import tkinter.font as tkf
            self.f_hot.update_idletasks()
            tong = self.f_hot.count('1.0', 'end', 'update', 'ypixels'); tong = tong[0] if isinstance(tong, (tuple, list)) else int(tong or 0)
            ls = tkf.Font(font=self.f_hot.cget('font')).metrics('linespace')
            n = max(1, min(4, round(tong / ls + 0.25)))
        except Exception: n = 2
        if int(self.f_hot.cget('height')) != n: self.f_hot.configure(height=n)

    def _bam_ma_hot(self, ma):
        """Bấm 1 mã hot: lọc ĐÚNG mã đó (không lẫn ACB với ACBS), bỏ các bộ lọc khác đang che tin; không có tin nào -> tự lấy bài trên mạng."""
        try:
            if self.v_nhom.get() != 'Tất cả': self.v_nhom.set('Tất cả')
            self.v_nay.set(False)
            self.v_tim.set(ma)          # -> _loc (trace)
            co = len(self.tv.get_children()); bc = sum(1 for x in self.bc if x.get('ma') == ma)
            self._l_hot(f'Đang lọc mã {ma}: {co} tin trong danh sách' + (f' · {bc} báo cáo CTCK (tab 📑 Báo cáo CTCK, gõ {ma} ở ô Tìm)' if bc else '')
                                 + ('' if co else ' → đang lấy bài trên mạng…'))
            if hasattr(self, 'v_bc_tim'): self.v_bc_tim.set(ma)
            if not co: self._lay_bai_ma_hot([ma])
            self._tinh_hot()
        except Exception as e:
            self.log(f'✗ Lọc mã {ma} lỗi: {e}'); self._l_hot(f'Lọc mã {ma} lỗi: {e}')

    def _lay_bai_ma_hot(self, ds_ma=None):
        """Google News: lấy link bài 3 ngày gần nhất cho mã đang lọc (hoặc cả thanh mã hot) -> thêm vào danh sách (nhóm 🔎 Tin mã hot)."""
        if ds_ma is None:
            loc = self.v_tim.get().strip()
            ds_ma = [loc] if re.fullmatch(r'[A-Z][A-Z0-9]{2}', loc) else [m for m, _ in self.hot]
        if not ds_ma: return self.trang_thai('Chưa có mã hot – gõ 1 mã (vd HPG) vào ô Tìm rồi bấm 🔎 Lấy bài trên mạng.')
        self.log(f'🔎 Lấy bài trên mạng (Google News, 3 ngày) cho: {", ".join(ds_ma)}')
        def w():
            from concurrent.futures import ThreadPoolExecutor
            def mot(m):
                try: return tim_bai_theo_ma(m, log=self.log)
                except Exception as e: self.log(f'  {m}: lỗi {D.rut(str(e), 80)}'); return []
            with ThreadPoolExecutor(max_workers=5) as ex: kq = list(ex.map(mot, ds_ma))
            self.ui(lambda: self._nhan_bai_ma(ds_ma, kq))
        threading.Thread(target=w, daemon=True).start()

    def _nhan_bai_ma(self, ds_ma, kq):
        co = {x['url'] for x in self.tin}; co_td = {D._khong_dau(x['tieude'])[:60] for x in self.tin}; moi = 0
        for m, ds in zip(ds_ma, kq):
            n = 0
            for x in ds:
                if x['url'] in co or D._khong_dau(x['tieude'])[:60] in co_td: continue   # trung tin da co trong ban tin
                co.add(x['url']); co_td.add(D._khong_dau(x['tieude'])[:60]); self.tin.append(x); n += 1
            self.log(f'  {m}: {len(ds)} bài trên mạng, thêm mới {n}'); moi += n
        self._cap_nhom(); self._tinh_hot(); self._loc()
        msg = f'🔎 Đã thêm {moi} bài trên mạng (nhóm "{NHOM_MA_HOT}", chữ xanh) – tích ☐ để viết như tin thường.' if moi else '🔎 Không có bài mới trên mạng (hoặc đã có sẵn trong danh sách).'
        self.trang_thai(msg); self._l_hot(msg)

    def _giai_thich_hot(self):
        messagebox.showinfo(TEN_APP, """🔥 MÃ HOT – chấm điểm từng mã, cộng từ 4 nguồn:
  • Tin tức: mỗi tin nhắc mã (tiêu đề / tóm tắt / tin cổ phiếu) +2 nếu tin hôm nay, +1,2 hôm qua, +0,6 cũ hơn; tin "Đọc nhiều" +1
  • Giá: biến động ≥ 2% → +1 đến +4 (càng mạnh càng cao)
  • Thanh khoản: top 5 khối lượng → +1,5
  • Báo cáo CTCK 3 ngày gần nhất: +1,5 mỗi báo cáo (tối đa +3)
Mã ≥ 3 điểm mới lên thanh (tối đa 10 mã, điểm cao đứng trước). Nhãn: % giá · số tin · số BC · KL lớn.

Bấm 1 mã = lọc đúng mã đó. Không có tin → tool tự lấy bài trên mạng.
🔎 Lấy bài trên mạng = Google News 3 ngày (mã đang lọc, hoặc cả thanh mã hot) → thêm vào danh sách, chữ xanh.

🔥 CỘT "ĐÁNG VIẾT" của từng tin:
  +2 mỗi mã hot trong tin · +1 mỗi mã khác · +1…3 nếu nhiều báo cùng viết về mã đó
  +3 tin nhóm Đọc nhiều · +2 tin hôm nay · +1 có từ nóng (VN-Index, khối ngoại, lãi suất, tỷ giá, Fed, nâng hạng, margin, cổ tức, kỷ lục, KRX, đầu tư công, thuế quan)
  −3 nếu tin đã dùng viết bài rồi
  🔥 ≥ 2 điểm · 🔥🔥 ≥ 4 · 🔥🔥🔥 ≥ 7. Tích "Xếp theo đáng viết" để tin nóng lên đầu.
  ✍8 = điểm "đáng viết" do Gemini chấm (tab ⭐ Chấm tin) – khi xếp, điểm AI được cộng thêm.""")

    def _hien_tv(self, ds):
        self.tv.delete(*self.tv.get_children()); thay = set()
        for x in ds:
            u = x['url']
            if u in thay: continue
            thay.add(u); cu = u in self.da_dung
            tags = (['chon'] if u in self.chon else []) + (['cu'] if cu else []) + (['mang'] if x.get('nhom') == NHOM_MA_HOT else [])
            ai = self.cham.get(u)
            self.tv.insert('', 'end', iid=u, values=('☑' if u in self.chon else '☐', (lua(self.diem.get(u, 0)) + (f" ✍{ai['viet']}" if ai else '')).strip(), x.get('nhom', ''), str(x.get('ngay', ''))[:10],
                                                     D.rut(x.get('nguon', ''), 22), ('✓ ' if cu else '') + x['tieude']), tags=tags)
        self._dem(); self._ve_chon()

    def _loc(self):
        n, tho = self.v_nhom.get(), self.v_tim.get().strip()
        k = D._khong_dau(tho.lower())
        ma = tho if re.fullmatch(r'[A-Z][A-Z0-9]{2}', tho) else ''     # go / bam DUNG 1 ma viet hoa -> loc dung ma (ACB khong lan ACBS, VIC khong lan "victory")
        re_ma = re.compile(r'\b' + ma + r'\b') if ma else None
        def khop(x):
            if re_ma: return str(x.get('ma') or '').upper() == ma or bool(re_ma.search(x['tieude'] + ' ' + str(x.get('tomtat') or '')))
            return not k or k in D._khong_dau((x['tieude'] + ' ' + str(x.get('ma', '')) + ' ' + x.get('nguon', '')).lower())
        ds = [x for x in self.tin if x.get('nhom') not in NHOM_TU_THEM and (n == 'Tất cả' or x.get('nhom') == n) and khop(x)
              and (not self.v_nay.get() or la_hom_nay(x.get('ngay', '')))
              and (not self.v_an_cu.get() or x['url'] not in self.da_dung)]
        if self.v_xep_hot.get(): ds.sort(key=lambda x: -self._diem_tong(x['url']))
        self._hien_tv(ds); self._hien_link()
        if hasattr(self, 'tv_cham'): self._hien_cham()
        if not ma and hasattr(self, 'l_hot') and self.l_hot.cget('text').startswith('Đang lọc mã'): self._l_hot('')

    def _dao(self, u):
        if u in self.chon: self.chon.pop(u, None)
        else: self.chon[u] = True
        for tv in (self.tv, getattr(self, 'tv_link', None), getattr(self, 'tv_bc', None), getattr(self, 'tv_cham', None)):
            if tv is not None and tv.exists(u):
                tv.set(u, 'chon', '☑' if u in self.chon else '☐')
                tv.item(u, tags=[g for g in tv.item(u, 'tags') if g != 'chon'] + (['chon'] if u in self.chon else []))
        self._dem(); self._ve_chon()

    def _ve_chon(self):
        for tv, l in zip(self.tv_chons, self.l_chons):
            tv.delete(*tv.get_children())
            for i, u in enumerate(self.chon, 1):
                x = self._tin_theo_url(u) or {'tieude': u, 'nhom': '', 'nguon': ''}
                tv.insert('', 'end', iid=u, values=('☑', i, x.get('nhom', ''), D.rut(x.get('nguon', ''), 22), x['tieude'], '✕'))
            if not self.chon:
                tv.insert('', 'end', iid='__trong__', values=('', '', '', '', 'Chưa chọn tin nào – bấm ô ☐ ở danh sách bên dưới để chọn', ''), tags=('trong',))
            l.configure(text=f'📌 TIN ĐÃ CHỌN ({len(self.chon)})')
            h = max(1, min(5, len(self.chon)))   # khung tu co gian: chua chon gi chi chiem 1 dong -> nhuong cho cho danh sach tin
            if int(tv.cget('height')) != h: tv.configure(height=h)

    def _bam_chon(self, e, tv):
        if tv.identify_region(e.x, e.y) != 'cell': return
        u = tv.identify_row(e.y); cot = tv.identify_column(e.x)
        if u and u != '__trong__' and cot in ('#1', '#6'):
            self._dao(u); return 'break'

    def _bo_chon_dang_chon(self, tv):
        s = tv.selection()
        if s and s[0] != '__trong__': self._dao(s[0])

    def _chon_het_tat(self):
        for u in list(self.chon): self._dao(u)

    def _doi_cho(self, buoc, tv):
        s = tv.selection()
        if not s or s[0] not in self.chon: return
        ds = list(self.chon); i = ds.index(s[0]); j = max(0, min(len(ds) - 1, i + buoc))
        ds[i], ds[j] = ds[j], ds[i]; self.chon = {u: True for u in ds}
        self._ve_chon(); tv.selection_set(s[0]); tv.see(s[0])

    def _mo_url(self, u):
        if u.startswith('http'): webbrowser.open(u)
        elif u and os.path.exists(u): os.startfile(u)

    def _bam_tv(self, e, tv):
        if tv.identify_region(e.x, e.y) != 'cell': return
        u = tv.identify_row(e.y); cot = tv.identify_column(e.x)
        if not u: return
        if cot == '#1': self._dao(u); return 'break'
        if tv is getattr(self, 'tv_link', None) and cot == '#6': self._xoa_link(u); return 'break'

    def _space(self, tv):
        for u in tv.selection(): self._dao(u)
        return 'break'

    def _chon_het(self, co, tv):
        for u in tv.get_children():
            if (u in self.chon) != co: self._dao(u)

    def _tin_theo_url(self, u): return next((x for x in self.tin if x['url'] == u), None) or getattr(self, '_bc_idx', {}).get(u)

    def _xem_tin(self, tv, lb):
        s = tv.selection()
        x = self._tin_theo_url(s[0]) if s else None
        if x: lb.configure(text=f"{x['tieude']}\n{x.get('nguon', '')} · {x.get('ngay', '')} · {D.rut(x['url'], 90)}" + (f"\n{D.rut(x['tomtat'], 300)}" if x.get('tomtat') else ''))

    def _cap_nhom(self):
        ds = sorted({x.get('nhom', '') for x in self.tin if x.get('nhom') and x.get('nhom') not in NHOM_TU_THEM})
        self.cb_nhom.configure(values=['Tất cả'] + ds)
        if hasattr(self, 'f_nhom_td'): self._ve_nhom_tu_dong(ds)

    # ---------- TAB 2: BÀI VIẾT ----------
    def _tab_bai(self):
        t = ttk.Frame(self.nb, padding=10); self.nb.add(t, text='📝  Bài viết'); self.tab_bai = t
        t.columnconfigure(1, weight=1); t.rowconfigure(0, weight=1)
        trai = ttk.Frame(t); trai.grid(row=0, column=0, sticky='nsw')
        self.tich_kq = set()                               # id cac bai da tich ☑
        tb = ttk.Frame(trai); tb.pack(fill='x', pady=(0, 4))
        ttk.Button(tb, text='☑ Tích hết', command=lambda: self._tich_het_kq(True)).pack(side='left')
        ttk.Button(tb, text='☐ Bỏ tích', command=lambda: self._tich_het_kq(False)).pack(side='left', padx=4)
        self.b_xoa_kq = ttk.Button(tb, text='🗑 Xóa bài đã chọn', style='Vang.TButton', command=self._xoa_kq); self.b_xoa_kq.pack(side='right')
        ttk.Label(trai, text='Tích ô ☐ (giữ chuột KÉO dọc cột ✓ để tích nhiều bài) · kéo ở cột khác = quét chọn · Ctrl/Shift chọn thêm · phím Delete = xóa',
                  foreground=C['mo'], font=('Segoe UI', 8)).pack(anchor='w')
        fl = ttk.Frame(trai); fl.pack(fill='both', expand=True)
        self.tv_kq = ttk.Treeview(fl, columns=('chon', 'bai', 'gio', 'noi', 'tt'), show='headings', height=20, selectmode='extended')
        for c, ten, w, st in [('chon', '✓', 34, False), ('bai', 'Bài', 300, True), ('gio', 'Giờ', 90, False), ('noi', 'Nơi đăng', 170, False), ('tt', 'Trạng thái', 90, False)]:
            self.tv_kq.heading(c, text=ten); self.tv_kq.column(c, width=w, stretch=st, anchor='center' if c == 'chon' else 'w')
        self.tv_kq.heading('chon', text='✓', command=lambda: self._tich_het_kq(len(self.tich_kq) < len(self.kq)))
        sb = ttk.Scrollbar(fl, orient='vertical', command=self.tv_kq.yview); self.tv_kq.configure(yscrollcommand=sb.set)
        self.tv_kq.pack(side='left', fill='both', expand=True); sb.pack(side='left', fill='y')
        self.tv_kq.bind('<<TreeviewSelect>>', self._xem_kq)
        self.tv_kq.bind('<Button-1>', self._bam_kq)
        self.tv_kq.tag_configure('ok', foreground=C['xanh']); self.tv_kq.tag_configure('loi', foreground=C['do'])
        self.tv_kq.tag_configure('chon', background='#fff6dc'); self.tv_kq.tag_configure('mat', foreground='#9aa3b2')
        self._keo_chon(self.tv_kq, tich=True)
        bt = ttk.Frame(trai); bt.pack(fill='x', pady=(6, 0))
        self.tv_kq.bind('<Delete>', lambda e: self._xoa_kq())
        ttk.Button(bt, text='📂 Thư mục bài', command=lambda: self._mo(self.ch['thu_muc'])).pack(side='left')
        ttk.Button(bt, text='🗂 Xem ở Bài đã lưu', command=self._xem_o_luu).pack(side='left', padx=4)
        ttk.Button(bt, text='🧹 Dọn bài mất file', command=self._don_mat_file).pack(side='left')

        phai = ttk.Frame(t, style='The.TFrame', padding=12); phai.grid(row=0, column=1, sticky='nsew', padx=(12, 0))
        phai.columnconfigure(0, weight=1); phai.rowconfigure(1, weight=1)
        self.l_kq = ttk.Label(phai, text='Chọn 1 bài ở bên trái', style='Muc.TLabel', wraplength=640); self.l_kq.grid(row=0, column=0, columnspan=2, sticky='ew')
        self.l_kq.bind('<Configure>', lambda e: self.l_kq.configure(wraplength=max(300, e.width - 10)))   # tieu de dung het chieu ngang -> it xuong dong
        # o bai viet + THANH CUON doc (truoc day khong co -> chu bi che khong doc het duoc)
        o_bai = ttk.Frame(phai, style='The.TFrame'); o_bai.grid(row=1, column=0, sticky='nsew', pady=6)
        o_bai.columnconfigure(0, weight=1); o_bai.rowconfigure(0, weight=1)
        self.t_bai = tk.Text(o_bai, font=('Segoe UI', 11), wrap='word', relief='flat', bg='#fbfcfe', padx=12, pady=10, undo=True, height=8)
        sb_bai = ttk.Scrollbar(o_bai, orient='vertical', command=self.t_bai.yview); self.t_bai.configure(yscrollcommand=sb_bai.set)
        self.t_bai.grid(row=0, column=0, sticky='nsew'); sb_bai.grid(row=0, column=1, sticky='ns')
        self.t_bai.tag_configure('so_sai', background='#ffd6d6', foreground='#b3261e', font=('Segoe UI', 11, 'bold'))
        self.t_bai.tag_configure('so_dung', foreground='#13803f')
        cot_anh = ttk.Frame(phai, style='The.TFrame'); cot_anh.grid(row=1, column=1, sticky='n', padx=(12, 0), pady=6)
        self.l_anh = tk.Label(cot_anh, bg=C['the'], text='(chưa có ảnh)', fg=C['mo'], cursor='hand2'); self.l_anh.pack()
        self.l_anh.bind('<Button-1>', lambda e: self._mo_anh())
        self.l_anh.bind('<Button-3>', lambda e: self.sao_chep_anh())                      # chuot phai vao anh = chep anh
        ttk.Button(cot_anh, text='🌐 Quét ảnh mạng cho bài…', style='Xanh.TButton', command=self._anh_mang_kq).pack(fill='x', pady=(8, 0))
        ttk.Button(cot_anh, text='🖌 Sửa chữ trên ảnh', command=self._sua_anh).pack(fill='x', pady=(4, 0))
        self.t_bai.bind('<<Modified>>', self._dem_chu)
        # hang nut 1: sao chep + luu sua + kiem tra so (gop 2 hang cu lai cho do ton cho)
        nut = ttk.Frame(phai, style='The.TFrame'); nut.grid(row=2, column=0, columnspan=2, sticky='ew', pady=(2, 0))
        ttk.Button(nut, text='📋 Sao chép chữ', style='Xanh.TButton', command=self.sao_chep).pack(side='left')
        ttk.Button(nut, text='🖼 Sao chép ảnh', style='Xanh.TButton', command=self.sao_chep_anh).pack(side='left', padx=(4, 0))
        ttk.Button(nut, text='💬 Chép & mở Zalo', command=self.mo_zalo).pack(side='left', padx=4)
        ttk.Button(nut, text='📂 Ảnh trong thư mục', command=self._chi_anh).pack(side='left')
        ttk.Button(nut, text='💾 Lưu sửa', command=self._luu_sua).pack(side='left', padx=(12, 0))
        ttk.Button(nut, text='🔍 Kiểm tra số', command=self._kiem_so_bai).pack(side='left', padx=4)
        # hang nut 2: dem chu (trai) + dang Facebook (phai)
        nut2 = ttk.Frame(phai, style='The.TFrame'); nut2.grid(row=3, column=0, columnspan=2, sticky='ew', pady=(4, 0))
        self.v_thu = tk.BooleanVar(value=self.ch.get('dang_thu', True))
        ttk.Checkbutton(nut2, text='Đăng thử (mình tự bấm Đăng)', variable=self.v_thu).pack(side='right')
        ttk.Button(nut2, text='▶ Đăng Facebook cá nhân', style='Vang.TButton', command=self.dang_fb).pack(side='right', padx=6)
        self.l_so = ttk.Label(nut2, text='', style='Mo.TLabel', anchor='w'); self.l_so.pack(side='left', fill='x', expand=True)
        self.l_so.bind('<Configure>', lambda e: self.l_so.configure(wraplength=max(200, e.width - 4)))
        # ---- 🎬 LAM VIDEO TU BAI (giong, anh, nhac nen, che do luu chat luong) ----
        try:
            import lam_video_bai
            self.kv = lam_video_bai.KhungVideo(self, phai, lambda: khoa_ai(self.ch), ten_trang, C, CH_FILE).grid(row=4, column=0, columnspan=2, sticky='ew', pady=(6, 0))
        except Exception as e:
            self.kv = None; self.log(f'✗ Không mở được phần làm video: {e}')
        self.nap_kq()

    # ----- id on dinh cho tung bai (tich / xoa khong lech khi danh sach doi) -----
    def _id_kq(self, r):
        if not r.get('id'):
            self._dem_id = getattr(self, '_dem_id', 0) + 1
            r['id'] = f"{time.strftime('%Y%m%d%H%M%S')}_{self._dem_id}_{id(r) % 100000}"
        return r['id']

    def nap_kq(self, chon_moi=None):
        """chon_moi: chi so trong self.kq (hoac id) cua bai can chon sau khi nap."""
        y = self.tv_kq.yview()[0] if self.tv_kq.get_children() else 0
        self.tv_kq.delete(*self.tv_kq.get_children())
        ids = {self._id_kq(r) for r in self.kq}; self.tich_kq &= ids
        for r in reversed(self.kq):
            k = r['id']; tt = r.get('tt', 'Mới'); mat = bool(r.get('file')) and not os.path.exists(r['file'])
            tags = (['ok'] if tt.startswith('Đã') else ['loi'] if tt.startswith('Lỗi') else []) + (['chon'] if k in self.tich_kq else []) + (['mat'] if mat else [])
            self.tv_kq.insert('', 'end', iid=k, values=('☑' if k in self.tich_kq else '☐', D.rut(r.get('tieude', ''), 48), r.get('gio', ''), r.get('noi', ''),
                                                       tt + (' · mất file' if mat else '')), tags=tags)
        if isinstance(chon_moi, int) and 0 <= chon_moi < len(self.kq): chon_moi = self.kq[chon_moi]['id']
        if chon_moi is not None and self.tv_kq.exists(str(chon_moi)):
            self.tv_kq.selection_set(str(chon_moi)); self.tv_kq.see(str(chon_moi))
        elif y: self.tv_kq.yview_moveto(y)
        self._dem_tich_kq()

    def _dem_tich_kq(self):
        n = len(self.tich_kq) or len(self.tv_kq.selection())
        if getattr(self, 'kv', None): self.kv.dem_tich()
        self.b_xoa_kq.configure(text=f'🗑 Xóa {n} bài' + (' đã tích' if self.tich_kq else ' đang chọn') if n else '🗑 Xóa bài đã chọn')

    def _dat_tich_kq(self, k, co):
        if co: self.tich_kq.add(k)
        else: self.tich_kq.discard(k)
        if self.tv_kq.exists(k):
            self.tv_kq.set(k, 'chon', '☑' if co else '☐')
            self.tv_kq.item(k, tags=[g for g in self.tv_kq.item(k, 'tags') if g != 'chon'] + (['chon'] if co else []))
        self._dem_tich_kq()

    def _bam_kq(self, e):
        if self.tv_kq.identify_region(e.x, e.y) != 'cell': return
        k = self.tv_kq.identify_row(e.y)
        if k and self.tv_kq.identify_column(e.x) == '#1':
            self._dat_tich_kq(k, k not in self.tich_kq); return 'break'
        self.after(1, self._dem_tich_kq)

    def _tich_het_kq(self, co):
        for k in self.tv_kq.get_children(): self._dat_tich_kq(k, co)

    def _bai_chon(self):
        s = self.tv_kq.selection()
        if not s: return None, None
        i = next((j for j, r in enumerate(self.kq) if r.get('id') == s[0]), None)   # chon nhieu -> xem bai dau
        return (i, self.kq[i]) if i is not None else (None, None)

    # ----- QUET CHUOT: keo de chon nhieu dong / keo doc cot ✓ de tich nhieu dong (dung chung moi bang) -----
    def _keo_chon(self, tv, tich=False):
        tag = f'KeoChon{id(tv)}'; tv.bindtags((tag,) + tv.bindtags()); st = {}
        def dong_tai(y):
            ds = tv.get_children()
            if not ds: return '', ds
            u = tv.identify_row(y)
            if not u:   # chuot ra ngoai bang -> tu cuon + lay dong dau / cuoi
                if y < 0: tv.yview_scroll(-1, 'units'); u = tv.identify_row(2) or ds[0]
                else: tv.yview_scroll(1, 'units'); u = tv.identify_row(tv.winfo_height() - 4) or ds[-1]
            return u, ds
        def bam(e):
            st.clear()
            if tv.identify_region(e.x, e.y) not in ('cell', 'tree'): return
            u = tv.identify_row(e.y)
            if not u or u == '__trong__': return
            st['dau'] = u; st['ctrl'] = bool(e.state & 0x0004); st['cu'] = set(tv.selection())
            if tich and tv.identify_column(e.x) == '#1':
                st['tich'] = tv.set(u, 'chon') != '☑'      # gia tri o dau sau khi bam (dong dau duoc handler bam o doi truoc)
        def keo(e):
            if 'dau' not in st: return
            u, ds = dong_tai(e.y)
            if not u or u not in ds or st['dau'] not in ds: return
            i, j = sorted((ds.index(st['dau']), ds.index(u)))
            vung = ds[i:j + 1]
            if 'tich' in st:
                for k in vung:
                    if k == '__trong__': continue
                    if (tv.set(k, 'chon') == '☑') != st['tich']:
                        if tv is getattr(self, 'tv_kq', None): self._dat_tich_kq(k, st['tich'])
                        else: self._dao(k)
            else:
                tv.selection_set(tuple((st['cu'] if st['ctrl'] else set()) | set(vung)))
            return 'break'
        tv.bind_class(tag, '<ButtonPress-1>', bam)
        tv.bind_class(tag, '<B1-Motion>', keo)
        tv.bind_class(tag, '<ButtonRelease-1>', lambda e: (st.clear(), self.after(1, self._dem_tich_kq) if tv is getattr(self, 'tv_kq', None) else None))
        tv.bind('<Control-a>', lambda e: (tv.selection_set(tv.get_children()), 'break')[1])

    def _xem_kq(self, e=None):
        i, r = self._bai_chon()
        if r is None: return
        self.l_kq.configure(text=f"{r.get('noi', '')} · {r.get('tieude', '')}")
        self.t_bai.delete('1.0', 'end'); self.t_bai.insert('1.0', r['chu']); self.t_bai.edit_modified(False); self._dem_chu(); self._kiem_so_bai()
        self._anh_nho = None
        if r.get('anh') and os.path.exists(r['anh']):
            try:
                from PIL import ImageTk
                im = Image.open(r['anh']); im.thumbnail((300, 380)); self._anh_nho = ImageTk.PhotoImage(im)
                self.l_anh.configure(image=self._anh_nho, text='')
            except Exception: self.l_anh.configure(image='', text='(không xem được ảnh)')
        else: self.l_anh.configure(image='', text='(bài này không có ảnh)')
        if getattr(self, 'kv', None): self.kv.nap(r)

    def _dem_chu(self, e=None):
        if e is not None and not self.t_bai.edit_modified(): return
        t = self.t_bai.get('1.0', 'end').strip(); n = len(re.sub(r'#\S+', '', t).split())
        self.l_so.configure(text=f'{n} từ · {len(t)} ký tự')
        self.t_bai.edit_modified(False)

    def _kiem_so_bai(self):
        i, r = self._bai_chon()
        for tg in ('so_sai', 'so_dung'): self.t_bai.tag_remove(tg, '1.0', 'end')
        if r is None: return
        goc = doc_goc(r.get('goc_id', '')) if r.get('goc_id') else r.get('goc', '')
        chu = self.t_bai.get('1.0', 'end-1c'); n = len(re.sub(r'#\S+', '', chu).split())
        if not goc:
            self.l_so.configure(text=f'{n} từ · {len(chu)} ký tự · (bài cũ – chưa có dữ liệu gốc để kiểm số)', foreground=C['mo']); return
        ds = kiem_so(chu, goc); vt = '1.0'
        for _, _, tok, khop in ds:   # tim lan luot trong o chu (an toan voi emoji)
            p = self.t_bai.search(tok, vt, stopindex='end')
            if not p: continue
            cuoi = f'{p}+{len(tok)}c'; self.t_bai.tag_add('so_dung' if khop else 'so_sai', p, cuoi); vt = cuoi
        sai = [t for _, _, t, k in ds if not k]
        if sai:
            self.l_so.configure(text=f'{n} từ · ✓ {len(ds) - len(sai)} số khớp nguồn · ⚠ {len(sai)} số KHÔNG có trong tài liệu gốc (tô đỏ): {", ".join(sai[:8])}'
                                     + (' – có thể do AI tự tính / tra cứu Google, kiểm tra lại trước khi đăng' if sai else ''), foreground=C['do'])
        else: self.l_so.configure(text=f'{n} từ · ✓ cả {len(ds)} số đều khớp tài liệu gốc', foreground=C['xanh'])

    def _sua_anh(self):
        i, r = self._bai_chon()
        if r is None: return messagebox.showinfo(TEN_APP, 'Chọn 1 bài có ảnh ở bên trái trước.')
        ve = r.get('ve')
        if not ve: return messagebox.showinfo(TEN_APP, 'Bài này viết từ bản cũ, chưa lưu dữ liệu ảnh. Viết lại bài để dùng chức năng này.')
        w = tk.Toplevel(self); w.title('🖌 Sửa chữ trên ảnh'); w.geometry('980x700'); w.transient(self); w.configure(bg=C['the'])
        try: w.iconbitmap(ICON)
        except Exception: pass
        trai = ttk.Frame(w, style='The.TFrame', padding=14); trai.pack(side='left', fill='both', expand=True)
        ttk.Label(trai, text='Tiêu đề trên ảnh', style='Muc.TLabel').pack(anchor='w')
        t_td = tk.Text(trai, height=3, font=('Segoe UI', 11), relief='solid', bd=1, wrap='word'); t_td.pack(fill='x', pady=(2, 10)); t_td.insert('1.0', ve.get('tieude', ''))
        o_y = []
        for k in range(3):
            ttk.Label(trai, text=f'Ý {k + 1}', style='Muc.TLabel').pack(anchor='w')
            t = tk.Text(trai, height=2, font=('Segoe UI', 10), relief='solid', bd=1, wrap='word'); t.pack(fill='x', pady=(2, 8))
            t.insert('1.0', (ve.get('y') or ['', '', ''])[k] if k < len(ve.get('y') or []) else ''); o_y.append(t)
        h = ttk.Frame(trai, style='The.TFrame'); h.pack(fill='x', pady=(4, 0))
        ttk.Label(h, text='Tác động', style='The.TLabel').pack(side='left')
        v_td = tk.StringVar(value=ve.get('tacdong', '')); ttk.Combobox(h, textvariable=v_td, values=['', 'Tích cực', 'Trung tính', 'Tiêu cực'], state='readonly', width=12).pack(side='left', padx=(6, 16))
        ttk.Label(h, text='Màu nền', style='The.TLabel').pack(side='left')
        v_mau = tk.StringVar(value=ve.get('mau', 'Xanh navy')); ttk.Combobox(h, textvariable=v_mau, values=list(D.BANG_MAU), state='readonly', width=12).pack(side='left', padx=6)
        ttk.Label(trai, text='Mẹo: ý ngắn ≤ 16 chữ, có con số thì ảnh đẹp nhất.', style='Mo.TLabel').pack(anchor='w', pady=(10, 0))
        phai = tk.Label(w, bg=C['the'], text='(bấm 👁 Vẽ thử)', fg=C['mo']); phai.pack(side='left', padx=14, pady=14)
        st = {'p': r.get('anh', '')}
        def hien(p):
            try:
                from PIL import ImageTk
                im = Image.open(p); im.thumbnail((400, 500)); st['tk'] = ImageTk.PhotoImage(im); phai.configure(image=st['tk'], text='')
            except Exception as e: phai.configure(text=f'Lỗi xem ảnh: {e}')
        if st['p'] and os.path.exists(st['p']): hien(st['p'])
        def ve_thu():
            moi = dict(ve, tieude=' '.join(t_td.get('1.0', 'end').split()), y=[' '.join(t.get('1.0', 'end').split()) for t in o_y if t.get('1.0', 'end').strip()],
                       tacdong=v_td.get(), mau=v_mau.get())
            try: out = self._ve_anh_tu_ve(moi)
            except Exception as e: return messagebox.showerror(TEN_APP, f'Vẽ ảnh lỗi: {e}', parent=w)
            st['p'], st['ve'] = out, moi; hien(out)
        def luu():
            if 've' not in st: ve_thu()
            if 've' not in st: return
            n = self._ap_anh_moi(r, st['p'], st['ve']); w.destroy(); self.trang_thai(f'✓ Đã vẽ lại ảnh cho {n} bài (cùng lần viết) + cập nhật file trong thư mục.')
        b = ttk.Frame(trai, style='The.TFrame'); b.pack(fill='x', side='bottom')
        ttk.Button(b, text='👁 Vẽ thử', style='Xanh.TButton', command=ve_thu).pack(side='left')
        ttk.Button(b, text='💾 Lưu ảnh mới', style='Vang.TButton', command=luu).pack(side='right')

    def _ve_anh_tu_ve(self, moi):
        """Vẽ lại ảnh bài từ dữ liệu 've' đã lưu (tiêu đề, 3 ý, màu, ảnh nền) -> đường dẫn ảnh mới."""
        out = D.ten_anh_moi()
        if moi['kieu'] == 'gop':
            return ve_anh_ban_tin({'tieude': moi['tieude'], 'diem_nhan': moi['y'], 'tacdong': moi['tacdong']}, moi.get('chiso') or self.chiso, ten_trang(), out,
                                  moi['mau'], nen_anh=moi.get('nen_anh', ''))
        return D.tao_anh(dict(moi.get('b') or {}), {'tieude_anh': moi['tieude'], 'y': moi['y'], 'tacdong': moi['tacdong']}, ten_trang(), out,
                         kieu_nen=moi.get('kieu_nen') or D.KIEU_NEN[0], mau=moi['mau'], do_toi=moi.get('do_toi', 70))

    def _ap_anh_moi(self, r, p, ve):
        """Gắn ảnh mới cho bài r + mọi bài cùng lần viết (dùng chung ảnh), chép đè file ảnh trong 🗂 Bài đã lưu."""
        cu = r.get('anh'); n = 0
        for x in self.kq:
            if (cu and x.get('anh') == cu) or x is r:
                x['anh'], x['ve'] = p, ve; n += 1
                if x.get('anh_luu'):
                    try: shutil.copy2(p, x['anh_luu'])
                    except Exception: pass
                elif x.get('file') and os.path.exists(x['file']):   # bai chua co anh trong thu muc -> luu kem
                    dich = re.sub(r'\.txt$', '', x['file']) + '_anh.png'
                    try: shutil.copy2(p, dich); x['anh_luu'] = dich
                    except Exception: pass
        if cu and cu != p and os.path.exists(cu) and self._np(os.path.dirname(cu)) == self._np(D.ANH_DIR) and all(x.get('anh') != cu for x in self.kq):
            try: os.remove(cu)                                              # anh cu khong con bai nao dung -> don
            except Exception: pass
        self._luu_kq(); self._xem_kq(); self.nap_luu(); return n

    def _anh_mang_kq(self):
        """🌐 Quét ảnh mạng liên quan bài đang chọn (báo cùng sự kiện, bản tin, Wikimedia, ảnh trong bài gốc) -> chọn 1 ảnh -> vẽ lại ảnh bài."""
        i, r = self._bai_chon()
        if r is None: return messagebox.showinfo(TEN_APP, 'Chọn 1 bài ở bên trái trước.')
        ve = r.get('ve')
        if not ve: return messagebox.showinfo(TEN_APP, 'Bài này viết từ bản cũ, chưa lưu dữ liệu ảnh. Viết lại bài để dùng chức năng này.')
        if self.ban: return messagebox.showinfo(TEN_APP, 'Đang bận, chờ xong việc hiện tại.')
        import anh_mang, anh_mang_chon as AM
        anh_mang.NGUON_BAN_TIN = self.ch.get('nguon') or D.BAN_TIN_MAC_DINH
        b = dict(ve.get('b') or {}); td = ve.get('tieude') or r.get('tieude', '')
        goc = ' '.join([r.get('tieude', ''), td] + list(ve.get('y') or []))
        # cau tim: tieu de bai + tieu de anh + 3 y chinh (bo cac cau van trong bai FB – truoc day lam ra nhieu anh lac de)
        cau = list(dict.fromkeys(x for x in [r.get('tieude', ''), td] + list(ve.get('y') or []) if x and len(x) > 12))
        chu_de = f"{r.get('tieude', '')}. {'; '.join(ve.get('y') or [])}"; key = khoa_ai(self.ch)
        lan = {'i': -1}
        def tim_them():
            lan['i'] += 1; q = cau[lan['i'] % len(cau)][:150]
            web = anh_mang.tim_anh_mang({'tieude': q, 'url': b.get('url', ''), 'goc': goc}, self.log, toi_da=8)
            ds = [dict(x, chu_thich='🌐 ' + (x.get('chu_thich') or 'ảnh mạng')) for x in AM.tai_anh(web, b.get('url', ''), self.log)]
            return AM.cham_diem(ds, chu_de, key, self.log)      # AI xem anh, loai anh khong lien quan
        dang = (b.get('anh_file') if ve['kieu'] != 'gop' else ve.get('nen_anh')) or ''
        self.log('🌐 Đang quét ảnh liên quan trên mạng cho bài… (5–20 giây, cửa sổ chọn ảnh sẽ tự mở)')
        def viec():
            trong = list(b.get('anh_ds') or [])
            if not trong and b.get('url', '').startswith('http'):
                try: trong = (D.lay_bai(b['url']) or {}).get('anh_ds') or []   # bai cu chua luu danh sach anh -> doc lai bai goc
                except Exception as e: self.log(f'  không đọc lại được bài gốc: {D.rut(str(e), 80)}')
            if not trong and b.get('anh'): trong = [{'url': b['anh'], 'chu_thich': 'ảnh đại diện bài'}]
            ds_trong = [dict(x, chu_thich='📰 ' + (x.get('chu_thich') or 'ảnh trong bài gốc')) for x in AM.tai_anh(trong, b.get('url', ''), self.log)]
            ds_trong = [dict(x, diem=max(x.get('diem', 5), AM.NGUONG)) for x in AM.cham_diem(ds_trong, chu_de, key, self.log)]   # anh bai goc: chi sap xep, khong an
            try: web = tim_them()
            except Exception as e: web = []; self.log(f'  tìm ảnh mạng lỗi: {D.rut(str(e), 80)}')
            self.log(f'🌐 Có {sum(a.get("diem", 5) >= AM.NGUONG for a in web)}/{len(web)} ảnh mạng hợp bài + {len(ds_trong)} ảnh trong bài gốc')
            def mo():
                ds = ([{'p': dang, 'chu_thich': 'ảnh đang dùng'}] if dang and os.path.exists(dang) else []) + sorted(web + ds_trong, key=lambda a: -a.get('diem', 5))
                def xong(p, bc):
                    moi = dict(ve)
                    if ve['kieu'] == 'gop': moi['nen_anh'] = p
                    else:
                        moi['b'] = dict(b, anh_file=p) if p else {k: v for k, v in b.items() if k not in ('anh_file', 'anh')}
                        moi['kieu_nen'] = (D.KIEU_NEN[0] if bc == 'tren' else D.KIEU_NEN[1]) if p else D.KIEU_NEN[4]
                    try: out = self._ve_anh_tu_ve(moi)
                    except Exception as e: return messagebox.showerror(TEN_APP, f'Vẽ ảnh lỗi: {e}')
                    n = self._ap_anh_moi(r, out, moi)
                    self.trang_thai(f'✓ Đã đổi ảnh cho {n} bài (cùng lần viết) – file ảnh trong 🗂 Bài đã lưu cũng đã cập nhật.' if p else f'✓ Đã bỏ ảnh mạng, vẽ nền sẵn cho {n} bài.')
                AM.ChonAnhMang(self, ds, xong, f'🌐 Ảnh trên mạng – {D.rut(td, 70)}', tim_them=tim_them, dang_dung=dang, co_bo_cuc=ve['kieu'] != 'gop',
                               bo_cuc='kin' if 'phủ kín' in str(ve.get('kieu_nen', '')) else 'tren')
            self.ui(mo)
        self.chay_nen(viec, 'Đang quét ảnh mạng…')

    def _luu_sua(self):
        i, r = self._bai_chon()
        if r is None: return
        r['chu'] = self.t_bai.get('1.0', 'end').strip(); self._luu_kq(); self._kiem_so_bai()
        if r.get('file'):
            try: open(r['file'], 'w', encoding='utf-8').write(r['chu'])
            except Exception: pass
        self.trang_thai('Đã lưu bài đã sửa.')

    def sao_chep_anh(self):
        i, r = self._bai_chon()
        if not (r and r.get('anh') and os.path.exists(r['anh'])): return self.trang_thai('Bài này không có ảnh.')
        try:
            chep_anh_clipboard(r['anh'])
            self.trang_thai('✓ Đã sao chép ẢNH – vào Facebook / Zalo bấm Ctrl+V để dán ảnh, rồi bấm 📋 Sao chép chữ để dán chữ.')
        except Exception as e:
            self.trang_thai(f'✗ Không chép được ảnh: {e}'); self._chi_anh()

    def sao_chep(self):
        t = self.t_bai.get('1.0', 'end').strip()
        if not t: return
        self.clipboard_clear(); self.clipboard_append(t); self.trang_thai('✓ Đã sao chép bài – dán (Ctrl+V) vào Facebook / Zalo.')

    def mo_zalo(self):
        self.sao_chep()
        for p in [os.path.expandvars(r'%LOCALAPPDATA%\Programs\Zalo\Zalo.exe'), os.path.expandvars(r'%ProgramFiles%\Zalo\Zalo.exe')]:
            if os.path.exists(p):
                subprocess.Popen([p]); break
        else: webbrowser.open('https://chat.zalo.me/')
        self.trang_thai('✓ Đã chép CHỮ + mở Zalo. Vào nhóm → Ctrl+V dán chữ; quay lại bấm 🖼 Sao chép ảnh → Ctrl+V dán ảnh.')

    def _chi_anh(self, im_lang=False):
        i, r = self._bai_chon()
        if r and r.get('anh') and os.path.exists(r['anh']): subprocess.Popen(f'explorer /select,"{os.path.normpath(r["anh"])}"')
        elif not im_lang: self.trang_thai('Bài này không có ảnh.')

    def _mo_anh(self):
        i, r = self._bai_chon()
        if r and r.get('anh') and os.path.exists(r['anh']): os.startfile(r['anh'])

    def _xoa_kq(self):
        """Xóa bài đã tích (không tích gì thì xóa bài đang chọn) = xóa LUÔN file chữ + ảnh của bài trong 🗂 Bài đã lưu.
        Ảnh dùng chung (1 lần viết ra nhiều bài) chỉ xóa khi không còn bài nào dùng."""
        ids = set(self.tich_kq) or set(self.tv_kq.selection())
        rs = [r for r in self.kq if r.get('id') in ids]
        if not rs: return self.trang_thai('Tích ô ☐ (hoặc kéo chuột quét) các bài cần xóa trước.')
        con = [r for r in self.kq if r.get('id') not in ids]
        txt, anh, giu = self._file_cua_bai(rs, con)
        nv = sum(1 for p in anh if p.lower().endswith('.mp4'))
        msg = f'Xóa {len(rs)} bài khỏi tab Bài viết?\n\nXóa luôn trong 🗂 Bài đã lưu: {len(txt)} file chữ' + (f' + {len(anh) - nv} ảnh' if len(anh) > nv else '') + (f' + {nv} video' if nv else '')
        if giu: msg += f'\n(Giữ {len(giu)} ảnh vì bài khác cùng lần viết vẫn đang dùng)'
        if len(txt) < len(rs): msg += f'\n({len(rs) - len(txt)} bài đã mất file từ trước – chỉ bỏ khỏi danh sách)'
        if not messagebox.askyesno(TEN_APP, msg + '\n\nKhông khôi phục được.'): return
        for f in txt + anh: self._xoa_file(f)
        self.kq = con; self.tich_kq -= ids
        self._luu_kq(); self.nap_kq(); self.t_bai.delete('1.0', 'end'); self.l_anh.configure(image='', text=''); self.nap_luu()
        if getattr(self, 'kv', None): self.kv.nap(None)
        self.trang_thai(f'✓ Đã xóa {len(rs)} bài ({len(txt)} file chữ, {len(anh)} ảnh) – cả ở tab Bài viết và Bài đã lưu.')

    @staticmethod
    def _np(p): return os.path.normcase(os.path.abspath(p)) if p else ''

    def _file_cua_bai(self, rs, con):
        """-> (file chữ cần xóa, ảnh cần xóa, ảnh giữ lại vì bài còn lại vẫn dùng)."""
        dung = {self._np(r.get(k)) for r in con for k in ('anh', 'anh_luu', 'video') if r.get(k)}
        txt = list(dict.fromkeys(r['file'] for r in rs if r.get('file') and os.path.exists(r['file'])))
        anh, giu = [], []
        for r in rs:
            for k in ('anh_luu', 'anh', 'video'):
                p = r.get(k)
                if not p or not os.path.exists(p) or p in anh or p in giu: continue
                (giu if self._np(p) in dung else anh).append(p)
        return txt, anh, [p for p in giu if p.startswith(self.ch.get('thu_muc') or CH_MAC_DINH['thu_muc'])]

    def _xoa_file(self, f):
        try:
            os.remove(f); d = os.path.dirname(f)
            goc = self._np(self.ch.get('thu_muc') or CH_MAC_DINH['thu_muc'])
            if self._np(os.path.dirname(d)) == goc and os.path.isdir(d) and not os.listdir(d): os.rmdir(d)   # thu muc ngay rong -> xoa luon
        except Exception as e: self.log(f'✗ Không xóa được {f}: {e}')

    def _don_mat_file(self):
        mat = [r for r in self.kq if r.get('file') and not os.path.exists(r['file'])]
        if not mat: return self.trang_thai('Không có bài nào mất file.')
        if not messagebox.askyesno(TEN_APP, f'{len(mat)} bài không còn file trong thư mục (đã xóa ở ngoài tool). Bỏ khỏi tab Bài viết?'): return
        self.kq = [r for r in self.kq if r not in mat]; self._luu_kq(); self.nap_kq(); self.trang_thai(f'✓ Đã dọn {len(mat)} bài mất file.')

    def _xem_o_luu(self):
        i, r = self._bai_chon(); self.nap_luu(); self.nb.select(self.tab_luu)
        if r and r.get('file') and self.tv_luu.exists(r['file']):
            self.tv_luu.item(os.path.dirname(r['file']), open=True); self.tv_luu.selection_set(r['file']); self.tv_luu.see(r['file'])

    def _luu_kq(self):
        self.kq = self.kq[-200:]
        try: D.ghi_json(KQ_FILE, self.kq)
        except Exception: pass

    def dang_fb(self):
        i, r = self._bai_chon()
        if r is None: return messagebox.showinfo(TEN_APP, 'Chọn 1 bài ở bên trái trước.')
        if self.ban: return messagebox.showinfo(TEN_APP, 'Đang bận, chờ xong việc hiện tại.')
        if 'Zalo' in r.get('noi', '') and not messagebox.askyesno(TEN_APP, 'Bài này viết cho Zalo. Vẫn đăng lên Facebook?'): return
        chu = self.t_bai.get('1.0', 'end').strip(); r['chu'] = chu; thu = self.v_thu.get()
        self.ch['dang_thu'] = thu; self._luu_ch()
        def viec():
            D.dang_tuong(chu, r.get('anh', ''), self.log, True, thu)
            r['tt'] = 'Đã đăng FB' if not thu else 'Đã soạn FB'; self._luu_kq(); self.ui(lambda: self.nap_kq(i))
        self.chay_nen(viec, 'Đang đăng Facebook…', loi_cb=lambda e: (r.update(tt='Lỗi đăng'), self._luu_kq(), self.ui(lambda: self.nap_kq(i))))

    # ---------- TAB 3: TỰ ĐỘNG ----------
    def _tab_tu_dong(self):
        t = ttk.Frame(self.nb, padding=16); self.nb.add(t, text='⏰  Tự động')
        p = ttk.Frame(t, style='The.TFrame', padding=16); p.pack(fill='x')
        ttk.Label(p, text='BẢN TIN TỰ ĐỘNG THEO GIỜ', style='Muc.TLabel').grid(row=0, column=0, columnspan=3, sticky='w')
        ttk.Label(p, text='Đến giờ: tải bản tin → lấy tin MỚI (chưa dùng) trong các nhóm đã tích → gộp thành bản tin theo thiết lập ở tab Chọn tin '
                          '(mức phân tích, nơi đăng, giọng, ảnh) → lưu vào thư mục bài.', style='Mo.TLabel', wraplength=900).grid(row=1, column=0, columnspan=3, sticky='w', pady=(0, 10))
        self.v_tu = tk.BooleanVar(value=self.ch['tu_dong'])
        ttk.Checkbutton(p, text='BẬT bản tin tự động (để tool mở, có thể thu nhỏ)', variable=self.v_tu, command=self._luu_ch).grid(row=2, column=0, columnspan=3, sticky='w')
        ttk.Label(p, text='Giờ chạy', style='The.TLabel').grid(row=3, column=0, sticky='w', pady=6)
        self.v_gio = tk.StringVar(value=self.ch['gio']); ttk.Entry(p, textvariable=self.v_gio, width=40).grid(row=3, column=1, sticky='w')
        self.l_ke = ttk.Label(p, text='', style='Mo.TLabel'); self.l_ke.grid(row=3, column=2, sticky='w', padx=10)
        ttk.Label(p, text='Số tin mỗi lần', style='The.TLabel').grid(row=4, column=0, sticky='w', pady=6)
        self.v_so_td = tk.IntVar(value=self.ch['so_tin_tu_dong']); ttk.Spinbox(p, from_=2, to=15, textvariable=self.v_so_td, width=6).grid(row=4, column=1, sticky='w')
        ttk.Label(p, text='Lấy tin nhóm', style='The.TLabel').grid(row=5, column=0, sticky='nw', pady=6)
        self.f_nhom_td = ttk.Frame(p, style='The.TFrame'); self.f_nhom_td.grid(row=5, column=1, columnspan=2, sticky='w'); self.v_nhom_td = {}
        self._ve_nhom_tu_dong(self.ch['nhom_tu_dong'])
        self.v_tu_fb = tk.BooleanVar(value=self.ch['tu_dang_fb'])
        ttk.Checkbutton(p, text='Tự đăng bài "Facebook cá nhân" lên tường (theo ô "Đăng thử" ở tab Bài viết)', variable=self.v_tu_fb, command=self._luu_ch).grid(row=6, column=0, columnspan=3, sticky='w', pady=(8, 0))
        ttk.Label(p, text='Facebook cá nhân: nên ≤ 4 bài/ngày, cách nhau ≥ 2 giờ. Zalo không có cách đăng tự động – bài Zalo được viết sẵn để mày Sao chép & mở Zalo.',
                  style='Mo.TLabel', wraplength=900).grid(row=7, column=0, columnspan=3, sticky='w', pady=(4, 10))
        r = ttk.Frame(p, style='The.TFrame'); r.grid(row=8, column=0, columnspan=3, sticky='w')
        ttk.Button(r, text='💾 Lưu', command=lambda: (self._luu_ch(), self.trang_thai('Đã lưu thiết lập tự động.'))).pack(side='left')
        ttk.Button(r, text='▶ Chạy thử 1 lần ngay', style='Xanh.TButton', command=lambda: self.chay_tu_dong(thu_tay=True)).pack(side='left', padx=8)

    def _ve_nhom_tu_dong(self, ds):
        da = [k for k, v in self.v_nhom_td.items() if v.get()] if self.v_nhom_td else self.ch['nhom_tu_dong']
        for w in self.f_nhom_td.winfo_children(): w.destroy()
        self.v_nhom_td = {}
        for i, n in enumerate(sorted(set(ds) | set(self.ch['nhom_tu_dong']))):
            if n in NHOM_TU_THEM: continue
            self.v_nhom_td[n] = tk.BooleanVar(value=n in da)
            ttk.Checkbutton(self.f_nhom_td, text=n, variable=self.v_nhom_td[n]).grid(row=i // 4, column=i % 4, sticky='w', padx=(0, 16))

    def _gio_ds(self):
        out = []
        for g in re.split(r'[,;\s]+', self.v_gio.get()):
            m = re.match(r'^(\d{1,2})[:h](\d{2})$', g.strip())
            if m: out.append((int(m.group(1)), int(m.group(2))))
        return sorted(out)

    def _dong_ho(self):
        now = dt.datetime.now(); self.l_gio.configure(text=now.strftime('%H:%M · %d/%m/%Y'))
        ds = self._gio_ds()
        if self.v_tu.get() and ds:
            ke = next((f'{h:02d}:{m:02d}' for h, m in ds if (h, m) > (now.hour, now.minute)), f'{ds[0][0]:02d}:{ds[0][1]:02d} (mai)')
            self.l_ke.configure(text=f'Lần tới: {ke}')
            nhan = (now.date(), now.hour, now.minute)
            if (now.hour, now.minute) in ds and nhan not in self.lan_chay:
                self.lan_chay.add(nhan)
                if self.ban: self.log('⏰ Đến giờ nhưng đang bận – bỏ qua lần này')
                else: self.chay_tu_dong()
        else: self.l_ke.configure(text='(đang tắt)' if not self.v_tu.get() else 'Chưa đặt giờ')
        self.after(15000, self._dong_ho)

    def chay_tu_dong(self, thu_tay=False):
        if self.ban: return
        self._luu_ch(); ch = dict(self.ch); nhom = [k for k, v in self.v_nhom_td.items() if v.get()]
        def viec():
            self.log('⏰ Bản tin tự động: tải tin…')
            tin, cs, ng = tai_ban_tin(ch['nguon'])
            self.ui(lambda: self._nhan_tin(tin, cs, ng))
            moi = [x for x in tin if x['url'] not in self.da_dung and (not nhom or x.get('nhom') in nhom)]
            if any(x['url'] in self.cham for x in moi):   # da cham AI -> uu tien tin dang viet cao, giu thu tu ban tin cho tin chua cham
                moi.sort(key=lambda x: -self.cham.get(x['url'], {}).get('viet', 5))
                moi = [x for x in moi if self.cham.get(x['url'], {}).get('viet', 5) >= 3]
            moi = moi[:int(ch['so_tin_tu_dong'])]
            if len(moi) < 2: self.log('⏰ Chưa đủ tin mới (cần ≥ 2) – lần sau chạy tiếp.'); return
            kq = chay_gop(moi, ch, cs, ng, self.log, lambda: self.dung_co)
            self._nhan_kq(kq, moi, ch)
            if ch.get('tu_dang_fb'):
                fb = next((r for r in kq if r['noi'] == 'Facebook cá nhân'), None)
                if fb:
                    try:
                        D.dang_tuong(fb['chu'], fb.get('anh', ''), self.log, True, ch.get('dang_thu', True))
                        fb['tt'] = 'Đã đăng FB'
                    except Exception as e: fb['tt'] = 'Lỗi đăng'; self.log(f'✗ Đăng Facebook lỗi: {e}')
                    self._luu_kq(); self.ui(self.nap_kq)
        self.chay_nen(viec, 'Bản tin tự động đang chạy…')

    # ---------- TAB 4: CÀI ĐẶT ----------
    def _tab_cai_dat(self):
        t = ttk.Frame(self.nb, padding=16); self.nb.add(t, text='⚙  Cài đặt')
        p = ttk.Frame(t, style='The.TFrame', padding=16); p.pack(fill='x'); p.columnconfigure(1, weight=1)
        ttk.Label(p, text='API KEY GEMINI (MIỄN PHÍ)', style='Muc.TLabel').grid(row=0, column=0, columnspan=3, sticky='w')
        self.l_khoa = ttk.Label(p, text='', style='Mo.TLabel', wraplength=900); self.l_khoa.grid(row=1, column=0, columnspan=3, sticky='w', pady=(0, 8))
        ks = [k for k in re.split(r'[\s,;|]+', self.ch.get('key_rieng', '')) if k] + ['', '', '']
        self.v_keys = []
        fk = ttk.Frame(p, style='The.TFrame'); fk.grid(row=2, column=0, columnspan=3, sticky='ew'); fk.columnconfigure(1, weight=1)
        for i in range(3):
            ttk.Label(fk, text=f'API key Gemini {i + 1}' + (' (chính)' if i == 0 else ' (dự phòng)'), style='The.TLabel').grid(row=i, column=0, sticky='w', pady=3)
            v = tk.StringVar(value=ks[i]); self.v_keys.append(v)
            ttk.Entry(fk, textvariable=v, font=('Consolas', 10)).grid(row=i, column=1, sticky='ew', padx=8, pady=3)
        fb = ttk.Frame(fk, style='The.TFrame'); fb.grid(row=0, column=2, rowspan=3, sticky='n')
        ttk.Button(fb, text='🔑 Lấy API miễn phí', style='Xanh.TButton', command=lambda: webbrowser.open('https://aistudio.google.com/apikey')).pack(fill='x', pady=2)
        ttk.Button(fb, text='📋 Dán từ bộ nhớ', command=self._dan_khoa).pack(fill='x', pady=2)
        ttk.Button(fb, text='🔎 Kiểm tra khóa', command=self.kiem_khoa).pack(fill='x', pady=2)
        ttk.Label(p, text='Cách lấy: bấm 🔑 Lấy API miễn phí → đăng nhập Gmail → Create API key → Copy → bấm 📋 Dán → 💾 Lưu cài đặt. '
                          'Mỗi Gmail 1 khóa; điền 2–3 khóa từ các Gmail khác nhau để không bị hết lượt. Để trống cả 3 = dùng khóa có sẵn của tool.',
                  style='Mo.TLabel', wraplength=1100).grid(row=3, column=0, columnspan=3, sticky='w', pady=(4, 0))
        ttk.Separator(p).grid(row=4, column=0, columnspan=3, sticky='ew', pady=12)
        ttk.Label(p, text='Nguồn bản tin', style='The.TLabel').grid(row=5, column=0, sticky='w')
        self.v_nguon = tk.StringVar(value=self.ch['nguon'] or D.BAN_TIN_MAC_DINH)
        ttk.Entry(p, textvariable=self.v_nguon).grid(row=5, column=1, sticky='ew', padx=8, pady=4)
        ttk.Label(p, text='Thư mục lưu bài', style='The.TLabel').grid(row=6, column=0, sticky='w')
        self.v_tm = tk.StringVar(value=self.ch['thu_muc']); ttk.Entry(p, textvariable=self.v_tm).grid(row=6, column=1, sticky='ew', padx=8, pady=4)
        ttk.Button(p, text='Chọn…', command=lambda: self.v_tm.set(filedialog.askdirectory() or self.v_tm.get())).grid(row=6, column=2)
        ttk.Label(p, text='Tên trang trên ảnh', style='The.TLabel').grid(row=7, column=0, sticky='w')
        self.v_ten = tk.StringVar(value=self.ch.get('ten_trang', 'Tung Capital')); ttk.Entry(p, textvariable=self.v_ten).grid(row=7, column=1, sticky='ew', padx=8, pady=4)
        ttk.Label(p, text='Giọng văn riêng', style='The.TLabel').grid(row=10, column=0, sticky='nw', pady=(10, 0))
        self.t_pc = tk.Text(p, height=3, font=('Segoe UI', 9), relief='solid', bd=1, wrap='word'); self.t_pc.grid(row=10, column=1, sticky='ew', padx=8, pady=(10, 0))
        self.t_pc.insert('1.0', self.ch.get('phong_cach', ''))
        ttk.Button(p, text='🎨 Chọn phong cách…', command=self._hop_phong_cach).grid(row=10, column=2, sticky='n', pady=(10, 0))
        ttk.Label(p, text='Vd: nói thẳng, xưng "mình", hay so sánh lịch sử, luôn nêu rủi ro… (để trống = giọng mặc định)', style='Mo.TLabel').grid(row=11, column=1, sticky='w', padx=8)
        ttk.Label(p, text='Nguồn báo cáo CTCK', style='The.TLabel').grid(row=12, column=0, sticky='w', pady=(10, 0))
        self.v_nguon_bc = tk.StringVar(value=self.ch.get('nguon_bc') or BAO_CAO_MAC_DINH)
        ttk.Entry(p, textvariable=self.v_nguon_bc).grid(row=12, column=1, sticky='ew', padx=8, pady=(10, 0))
        self.v_pro = tk.BooleanVar(value=self.ch.get('dung_pro', False))
        ttk.Checkbutton(p, text='Chuyên sâu: thử Gemini Pro trước (chất lượng nhỉnh hơn nhưng CHẬM 1–3 phút/bài, khóa miễn phí hay hết lượt) – bỏ tick = Flash, nhanh',
                        variable=self.v_pro).grid(row=13, column=1, sticky='w', padx=8, pady=(10, 0))
        ttk.Separator(p).grid(row=8, column=0, columnspan=3, sticky='ew', pady=12)
        r = ttk.Frame(p, style='The.TFrame'); r.grid(row=9, column=0, columnspan=3, sticky='w')
        ttk.Button(r, text='💾 Lưu cài đặt', style='Vang.TButton', command=self._luu_cd).pack(side='left')
        ttk.Button(r, text='🔑 Đăng nhập Facebook', command=lambda: self.chay_nen(lambda: D.dang_nhap_facebook(self.log), 'Mở Chrome đăng nhập Facebook…')).pack(side='left', padx=8)
        ttk.Button(r, text='🖥 Tạo icon ngoài Desktop', command=self._tao_icon).pack(side='left')
        self.v_kd = tk.BooleanVar(value=self._kd_co())
        ttk.Checkbutton(r, text='Mở cùng Windows (thu nhỏ, chạy bản tin tự động)', variable=self.v_kd, command=self._dat_kd).pack(side='left', padx=12)
        self._hien_khoa()

    def _hien_khoa(self):
        k = khoa_ai(self.ch); ds = [x for x in re.split(r'[\s,;|]+', k) if x]
        nguon = 'API key mày tự điền' if self.ch.get('key_rieng') else 'khóa có sẵn trong tool (chưa điền API riêng)'
        self.l_khoa.configure(text=f'Đang dùng {len(ds)} khóa Gemini – {nguon} ({", ".join(x[:6] + "…" + x[-4:] for x in ds)}). '
                                   'Khóa nào hết lượt sẽ tự chuyển sang khóa kế tiếp.')

    def kiem_khoa(self):
        self._luu_ch(quiet=True)
        def viec():
            kq = D.goi_claude('Trả về JSON {"ok": "xin chào"}', khoa_ai(self.ch), 50, nhe=True)
            self.log(f"✓ Khóa chạy tốt – {D._AI_CUOI.get('model', 'Gemini')} trả lời: {kq}")
        self.chay_nen(viec, 'Đang kiểm tra khóa Gemini…')

    def _dan_khoa(self):
        try: k = self.clipboard_get().strip()
        except Exception: k = ''
        if not k: return self.trang_thai('Bộ nhớ trống – copy API key trước đã.')
        o = next((v for v in self.v_keys if not v.get().strip()), self.v_keys[0])
        o.set(k); self._luu_cd(); self.trang_thai('✓ Đã dán + lưu API key. Bấm 🔎 Kiểm tra khóa để thử.')

    def _hop_phong_cach(self):
        w = tk.Toplevel(self); w.title('🎨 Phong cách / quan điểm riêng – Gemini viết theo giọng này'); w.geometry('1100x640'); w.transient(self); w.configure(bg=C['the'])
        try: w.iconbitmap(ICON)
        except Exception: pass
        ttk.Label(w, text='Tick các đặc điểm muốn có → ô dưới tự ghép (sửa / gõ thêm tự do được). Xưng hô chọn ở ô "Xưng hô" trong bảng Thiết lập bài viết.',
                  style='The.TLabel', foreground='#1f5fbf').pack(anchor='w', padx=14, pady=(12, 6))
        hang = ttk.Frame(w, style='The.TFrame'); hang.pack(fill='x', padx=14)
        cu = self.t_pc.get('1.0', 'end').strip(); vs = {}
        for i, (nhom, ds) in enumerate((k, v) for k, v in D.MAU_PHONG_CACH.items() if k != 'Xưng hô'):
            f = ttk.Labelframe(hang, text=nhom, padding=8); f.grid(row=0, column=i, sticky='nsew', padx=(0, 10)); hang.columnconfigure(i, weight=1)
            for m in ds:
                v = tk.BooleanVar(value=m in cu); vs[m] = (nhom, v)
                ttk.Checkbutton(f, text=m, variable=v, command=lambda: ghep()).pack(anchor='w')
        ttk.Label(w, text='Quan điểm riêng thêm (tự gõ, ví dụ: "ưu tiên ngân hàng và bất động sản khu công nghiệp; không thích cổ phiếu đầu cơ"):', style='The.TLabel').pack(anchor='w', padx=14, pady=(12, 2))
        v_them = tk.StringVar(); e = ttk.Entry(w, textvariable=v_them); e.pack(fill='x', padx=14); v_them.trace_add('write', lambda *a: ghep())
        ttk.Label(w, text='Đoạn phong cách gửi cho Gemini (sửa trực tiếp được):', style='The.TLabel').pack(anchor='w', padx=14, pady=(12, 2))
        t = tk.Text(w, height=6, font=('Segoe UI', 10), relief='solid', bd=1, wrap='word'); t.pack(fill='both', expand=True, padx=14); t.insert('1.0', cu)
        def ghep():
            nh = {}
            for m, (n, v) in vs.items():
                if v.get(): nh.setdefault(n, []).append(m)
            dong = [f'{n}: ' + '; '.join(ms) + '.' for n, ms in nh.items()]
            if v_them.get().strip(): dong.append('Quan điểm riêng: ' + v_them.get().strip())
            t.delete('1.0', 'end'); t.insert('1.0', '\n'.join(dong))
        def ok():
            self.t_pc.delete('1.0', 'end'); self.t_pc.insert('1.0', t.get('1.0', 'end').strip()); self._luu_cd(); w.destroy()
        b = ttk.Frame(w, style='The.TFrame'); b.pack(fill='x', padx=14, pady=12)
        ttk.Button(b, text='Xóa hết', command=lambda: ([v.set(False) for _, v in vs.values()], v_them.set(''), t.delete('1.0', 'end'))).pack(side='left')
        ttk.Button(b, text='💾 Áp dụng & lưu', style='Vang.TButton', command=ok).pack(side='right')

    def _luu_cd(self): self._luu_ch(); self._hien_khoa(); self.trang_thai('Đã lưu cài đặt.')

    def _luu_ch(self, quiet=False):
        self.ch.update(cach=self.v_cach.get(), muc=self.v_muc.get(), tra_cuu=self.v_tc.get(), noi=[n for n, v in self.v_noi.items() if v.get()],
                       phong=self.v_phong.get(), do_dai=self.v_dai.get(), ve_anh=self.v_anh.get(), mau=self.v_mau.get(),
                       xung=self.v_xung.get().strip() or XUNG[0], xep_hot=self.v_xep_hot.get(), goi=self.v_goi.get().strip() or GOI[0],
                       tu_dong=self.v_tu.get(), gio=self.v_gio.get(), so_tin_tu_dong=self._so_tin(),
                       nhom_tu_dong=[k for k, v in self.v_nhom_td.items() if v.get()], tu_dang_fb=self.v_tu_fb.get())
        if hasattr(self, 'v_goc_ai'):
            self.ch.update(dung_goc_ai=self.v_goc_ai.get(), cham_pham_vi=self.v_cham_pv.get(), cham_toi_da=self._cham_toi_da(),
                           cham_xep=self.v_cham_xep.get(), cham_an_trung=self.v_cham_trung.get())
        if hasattr(self, 'v_keys'):
            self.ch.update(key_rieng=', '.join(dict.fromkeys(v.get().strip() for v in self.v_keys if v.get().strip())), nguon=self.v_nguon.get().strip(), nguon_bc=self.v_nguon_bc.get().strip(), dung_pro=self.v_pro.get(), thu_muc=self.v_tm.get().strip() or CH_MAC_DINH['thu_muc'],
                           ten_trang=self.v_ten.get().strip(), phong_cach=self.t_pc.get('1.0', 'end').strip())
            self.l_ten.configure(text=ten_trang().upper())
        ap_cau_hinh_chung(self.ch)
        try: D.ghi_json(CH_FILE, self.ch)
        except Exception as e: self.log(f'Không lưu được cấu hình: {e}')

    def _so_tin(self):
        try: return max(2, min(15, int(self.v_so_td.get())))
        except Exception: return 8

    def _cmd_mo(self):
        pyw = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
        return f'"{pyw if os.path.exists(pyw) else sys.executable}" "{os.path.abspath(__file__)}" --auto'

    def _kd_co(self):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Run') as k: winreg.QueryValueEx(k, 'TomTatTinCK'); return True
        except Exception: return False

    def _dat_kd(self):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Run', 0, winreg.KEY_SET_VALUE) as k:
                if self.v_kd.get(): winreg.SetValueEx(k, 'TomTatTinCK', 0, winreg.REG_SZ, self._cmd_mo())
                else:
                    try: winreg.DeleteValue(k, 'TomTatTinCK')
                    except FileNotFoundError: pass
            self.trang_thai('Đã ' + ('bật' if self.v_kd.get() else 'tắt') + ' mở cùng Windows.')
        except Exception as e: self.log(f'Không đặt được mở cùng Windows: {e}')

    def _tao_icon(self, im_lang=False):
        try:
            ps1 = os.path.join(HERE, 'tao_icon_tom_tat.ps1')
            r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ps1, '-ChiIcon'], capture_output=True, text=True,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)) if os.path.exists(ps1) else None
            if r is None or r.returncode:
                import tao_icon_tom_tat; tao_icon_tom_tat.tao()
            self.ch['da_tao_icon'] = True; D.ghi_json(CH_FILE, self.ch)
            if not im_lang: messagebox.showinfo(TEN_APP, f'Đã tạo icon "{TEN_APP}" ngoài Desktop và trong menu Start.')
            else: self.log(f'✓ Đã tạo icon "{TEN_APP}" ngoài Desktop')
        except Exception as e: self.log(f'✗ Tạo icon lỗi: {e}')

    def _tao_icon_lan_dau(self): self._tao_icon(im_lang=True)

    # ---------- CHẠY ----------
    def chay(self):
        if self.ban: return
        self._luu_ch(); ch = dict(self.ch)
        ds = [x for x in (self._tin_theo_url(u) for u in self.chon) if x]   # dung thu tu da chon
        if not ds: return messagebox.showinfo(TEN_APP, 'Tích chọn ít nhất 1 tin (bấm vào ô ☐ ở cột đầu).')
        if ch['cach'] == 'gop' and len(ds) < 2: ch['cach'] = 'tung'
        if not ch['noi'] and not messagebox.askyesno(TEN_APP, 'Chưa tích nơi đăng nào – chỉ tạo bản phân tích. Tiếp tục?'): return
        if ch['cach'] == 'tung' and len(ds) > 6 and not messagebox.askyesno(TEN_APP, f'{len(ds)} tin × {len(ch["noi"]) + 1} bài = nhiều lượt Gemini. Tiếp tục?'): return
        if ch['cach'] == 'gop' and len(ds) > 15 and not messagebox.askyesno(TEN_APP, f'Gộp {len(ds)} tin hơi nhiều (khuyên ≤ 12). Tiếp tục?'): return
        y = next((t.get('1.0', 'end').strip() for t in self.t_yrs if t.get('1.0', 'end').strip()), '')
        if ch.get('dung_goc_ai', True):   # goc viet AI goi y (tab ⭐ Cham tin) -> gui kem khi viet tung bai
            ds = [dict(x, goc_ai=self.cham[x['url']]['goc_viet']) if self.cham.get(x['url'], {}).get('goc_viet') and self.cham[x['url']].get('viet', 0) >= 4 else x for x in ds]
        def viec():
            kq = (chay_gop(ds, ch, self.chiso, self.nganh, self.log, lambda: self.dung_co, y) if ch['cach'] == 'gop'
                  else chay_tung_tin(ds, ch, self.log, lambda: self.dung_co, y))
            self._nhan_kq(kq, ds, ch)
            self.ui(lambda: (self.chon.clear(), self._loc(), self.nb.select(self.tab_bai)))
        self.chay_nen(viec, 'Đang phân tích & viết bài…')

    def _nhan_kq(self, kq, ds, ch):
        if not kq: self.log('Không có bài nào được tạo.'); return
        thu_muc = luu_ra_thu_muc(kq, ch['thu_muc'])
        gio = dt.datetime.now().strftime('%H:%M %d/%m')
        for r in kq: r['gio'] = gio; r['tt'] = 'Mới'
        self.kq += kq; self._luu_kq()
        for x in ds: self.da_dung[x['url']] = time.time()
        if len(self.da_dung) > 3000: self.da_dung = dict(sorted(self.da_dung.items(), key=lambda kv: kv[1])[-3000:])
        D.ghi_json(DA_DUNG, self.da_dung)
        self.log(f'✓ Xong {len(kq)} bài – đã lưu vào {thu_muc}'); self.ui(self.nap_luu)
        moi = len(self.kq) - len(kq) + (1 if len(kq) > 1 else 0)
        self.ui(lambda: (self.nap_kq(moi), self._xem_kq(), self.bell()))

    def chay_nen(self, viec, nhan, loi_cb=None):
        if self.ban: return
        self.ban = True; self.dung_co = False
        [b.configure(state='disabled') for b in self.b_chays]; self.b_dung.configure(state='normal'); self.pb.start(12); self.trang_thai(nhan)
        def w():
            try: viec(); self.ui(lambda: self.trang_thai('✓ Xong.'))
            except Exception as e:
                self.log(f'✗ Lỗi: {D.rut(str(e), 400)}'); self.ui(lambda: self.trang_thai('✗ Có lỗi – xem nhật ký bên dưới.'))
                if loi_cb: loi_cb(e)
            finally: self.ui(self._xong)
        threading.Thread(target=w, daemon=True).start()

    def _xong(self):
        self.ban = False; self.pb.stop(); [b.configure(state='normal') for b in self.b_chays]; self.b_dung.configure(state='disabled')

    def dung(self): self.dung_co = True; self.log('■ Sẽ dừng sau bước hiện tại…')

    def tai_tin(self):
        nguon = self.ch.get('nguon') or D.BAN_TIN_MAC_DINH
        def w():
            try:
                tin, cs, ng = tai_ban_tin(nguon); self.ui(lambda: self._nhan_tin(tin, cs, ng))
                self.log(f'📰 Đã tải {len(tin)} tin từ bản tin')
            except Exception as e: self.log(f'✗ Không tải được bản tin: {D.rut(str(e), 200)}')
        threading.Thread(target=w, daemon=True).start()

    def _nhan_tin(self, tin, cs, ng):
        tu_them = [x for x in self.tin if x.get('nhom') in NHOM_TU_THEM or x.get('nhom') == NHOM_MA_HOT]   # giu link/file tu them + bai lay tren mang theo ma hot
        da = {y['url'] for y in tu_them}
        self.tin = tu_them + [x for x in tin if x['url'] not in da]
        self.chiso, self.nganh = cs, ng; self.cophieu = getattr(tai_ban_tin, 'cophieu', [])
        self._tinh_hot()
        self.chon = {u: True for u in self.chon if self._tin_theo_url(u)}   # giu ca bao cao CTCK + link/file
        self._ve_chiso(); self._cap_nhom(); self._loc()

    def _tu_tai(self):
        if not self.ban: self.tai_tin()
        self.after(900_000, self._tu_tai)

    # ---------- tiện ích ----------
    def ui(self, fn): self.q.put(fn)

    def log(self, s):
        self.q.put(('log', f"{dt.datetime.now():%H:%M:%S}  {s}"))

    def trang_thai(self, s): self.l_tt.configure(text=s)

    def _bom(self):
        try:
            while True:
                v = self.q.get_nowait()
                if isinstance(v, tuple) and v[0] == 'log':
                    if not self.v_log.get():   # khung nhat ky an -> thanh duoi hien BUOC chinh dang lam + viec con (vd: [2/5] ten tin › Gui Gemini …)
                        noi = v[1][10:]
                        if noi.startswith('  '): self.l_cuoi.configure(text=D.rut(getattr(self, '_buoc', ''), 70) + '  ›  ' + D.rut(noi.strip(), 60))
                        else: self._buoc = noi; self.l_cuoi.configure(text=D.rut(noi, 120))
                    self.t_log.configure(state='normal'); self.t_log.insert('end', v[1] + '\n')
                    if int(self.t_log.index('end-1c').split('.')[0]) > 600: self.t_log.delete('1.0', '200.0')
                    self.t_log.see('end'); self.t_log.configure(state='disabled')
                else:
                    try: v()
                    except Exception as e: print('UI lỗi:', e)
        except queue.Empty: pass
        self.after(150, self._bom)

    def _mo(self, p):
        try: os.makedirs(p, exist_ok=True); os.startfile(p)
        except Exception as e: self.log(f'Không mở được {p}: {e}')

    def _thoat(self):
        if self.v_tu.get() and not messagebox.askyesno(TEN_APP, 'Bản tin tự động đang bật – đóng tool thì sẽ không tự chạy nữa.\nVẫn đóng?'): return
        try: self._luu_ch(quiet=True)
        except Exception: pass
        self.destroy()


if __name__ == '__main__':
    try: App(auto='--auto' in sys.argv).mainloop()
    except SystemExit: raise
    except Exception as e: _bao_loi_mo(f'Tool bị lỗi khi mở: {e}\n\nChi tiết lưu ở tom_tat_tin_loi.txt – gửi file đó để sửa.')
