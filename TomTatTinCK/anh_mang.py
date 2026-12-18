# -*- coding: utf-8 -*-
"""TU TIM ANH LIEN QUAN TREN MANG khi bai khong co / it anh (mien phi, khong can khoa):
  1. Bao khac dua CUNG SU KIEN (Google News) -> lay anh dai dien cua cac bai do (anh that ve doanh nghiep / nhan vat / su kien).
  2. Wikimedia Commons (anh tu do ban quyen): logo, tru so, nhan vat, toa nha...
  Gemini (neu co khoa) sau do XEM cac anh va chon anh hop tung canh."""
import re, html as H
import requests

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
RAC = re.compile(r'logo|icon|avatar|banner|default|no[-_]?image|placeholder|sprite|\.svg|\.gif', re.I)


def tu_khoa(tieu_de):
    """Tieu de -> cau tim ngan (bo tu dem, giu ten rieng / ma CK / chu de)."""
    t = re.sub(r'["“”‘’\'«»():]', ' ', tieu_de or '')
    t = re.sub(r'\s+', ' ', t).strip()
    return ' '.join(t.split()[:12])


def _khong_dau(s):
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFD', (s or '').lower().replace('đ', 'd')) if unicodedata.category(c) != 'Mn')

_KHONG_MA = {'CEO', 'GDP', 'USD', 'VND', 'EPS', 'ROE', 'ROA', 'IPO', 'ETF', 'FDI', 'CPI', 'HCM', 'TPHCM', 'ESG', 'NIM', 'CAR', 'BCTC', 'LNST', 'HĐQT', 'ĐHĐCĐ', 'UBND', 'UBCKNN', 'VNINDEX', 'HOSE', 'HNX', 'AI', 'USA', 'EU', 'QIII', 'III'}
# tu viet hoa dau cau / sau dau ':' nhung KHONG phai ten rieng -> truoc day lot vao bo loc (vd 'Ngành' -> anh 'Phù hiệu ngành Thuế')
_KHONG_TEN = {'ngành', 'nhóm', 'thị', 'trường', 'giá', 'cổ', 'phiếu', 'chứng', 'khoán', 'dòng', 'tiền', 'nhà', 'đầu', 'tư', 'doanh', 'nghiệp', 'lợi', 'nhuận',
              'kinh', 'tế', 'vĩ', 'mô', 'thuế', 'quan', 'xuất', 'khẩu', 'nhập', 'lãi', 'suất', 'tỷ', 'giá', 'kết', 'quả', 'báo', 'cáo', 'bản', 'tin', 'phiên',
              'tuần', 'tháng', 'quý', 'năm', 'hôm', 'nay', 'sáng', 'chiều', 'vì', 'sao', 'điều', 'gì', 'nào', 'ai', 'khi', 'nếu', 'đâu', 'top', 'mã', 'loạt',
              'hàng', 'loạt', 'khối', 'ngoại', 'tự', 'doanh', 'áp', 'lực', 'rủi', 'ro', 'cơ', 'hội', 'kịch', 'chiến', 'lược', 'nhận', 'định', 'góc', 'nhìn'}
_TU_CHUNG = {'tập', 'đoàn', 'công', 'ty', 'cổ', 'phần', 'ngân', 'hàng', 'tổng', 'thương', 'mại', 'tnhh', 'quỹ', 'chứng', 'khoán', 'việt', 'nam'}

def thuc_the(tieu_de):
    """Ten rieng cua bai: ma co phieu (CMG, HBC…) + cum ten rieng viet hoa (Hòa Bình, Jensen Huang…). Dung de LOC anh khong lien quan."""
    t = re.sub(r'[:?!.;]\s*', '. ', tieu_de or '')       # sau dau ':' '?' coi nhu dau cau moi
    ma = [m for m in re.findall(r'\b[A-ZĐ][A-Z0-9Đ]{2,4}\b', t) if m not in _KHONG_MA]
    ten, cum = [], []
    tu = re.findall(r'[\wÀ-ỹ]+', t)
    for i, w in enumerate(tu + ['.']):
        hoa = w[:1].isupper() and not w.isdigit() and i < len(tu)
        if hoa and not (i == 0 and len(tu) > 1 and not tu[1][:1].isupper()): cum.append(w); continue   # tu dau cau don le = khong phai ten
        if hoa and i == 0: cum.append(w); continue
        w_ = [x for x in cum if x.lower() not in _TU_CHUNG and x.lower() not in _KHONG_TEN and x not in ma]
        dau = bool(cum) and tu.index(cum[0]) == 0
        if len(w_) >= 2 or (len(w_) == 1 and len(w_[0]) >= 4 and (not dau or _khong_dau(w_[0]) == w_[0].lower())): ten.append(' '.join(w_))   # tu dau cau: chi nhan ten khong dau (Vingroup, Nvidia)
        cum = []
    return list(dict.fromkeys(ma + ten))

def khop(tieu_de, tt):
    """Tieu de bai khac co nhac toi it nhat 1 ten rieng cua bai goc khong (khong dau, khong phan biet hoa thuong)."""
    if not tt: return True
    k = _khong_dau(tieu_de)
    return any(re.search(r'\b' + re.escape(_khong_dau(x)) + r'\b', k) for x in tt)

_TU_NHO = set('va voi cua cho tai trong tren duoi nhung cac mot nhieu da dang se bi duoc thi la co khong nay do khi nao gi sao ve ra vao len xuong hon nhat rat cung con chi theo tu den nam thang quy tuan ngay phien'.split())

def _tu_khoa_chinh(t):
    """Tu khoa co nghia (khong dau, >= 3 ky tu, bo tu noi) – so khop chu de khi tin khong co ten rieng."""
    return {w for w in re.findall(r'[a-z0-9]+', _khong_dau(t)) if len(w) >= 3 and w not in _TU_NHO}

_CUM_CHUNG = {'co phieu', 'thi truong', 'chung khoan', 'nha dau', 'dau tu', 'doanh nghiep', 'viet nam', 'ngan hang', 'loi nhuan', 'tang truong', 'gia tri',
              'nganh nao', 'dieu gi', 'vi sao', 'the nao', 'hom nay', 'nam nay', 'thang toi', 'gan day', 'trieu dong', 'ty dong', 'ty usd', 'rui ro'}

def _cum_tu(t):
    """Cum 2 tu lien nhau (tieng Viet 1 tu = 1 am tiet nen phai ghep cap moi co nghia): 'thue quan', 'cong suat'..."""
    w = [x for x in re.findall(r'[a-z0-9]+', _khong_dau(t))]
    return {f'{a} {b}' for a, b in zip(w, w[1:]) if a not in _TU_NHO and b not in _TU_NHO} - _CUM_CHUNG

def _og_image(url):
    """Anh dai dien (og:image) cua 1 trang. Chi doc phan <head> (~200KB dau) cho nhanh."""
    try:
        r = requests.get(url, headers={'User-Agent': UA}, timeout=(5, 8), stream=True)
        t = b''
        for k in r.iter_content(16384):
            t += k
            if b'</head>' in t or len(t) > 200000: break
        r.close(); t = t.decode('utf-8', 'ignore')
        m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', t, re.I) or \
            re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image', t, re.I)
        return H.unescape(m.group(1)) if m else ''
    except Exception: return ''


def tu_bao_khac(tieu_de, log=print, toi_da=4, bo_url='', tt=None):
    """Google News: cac bai bao khac cung su kien -> anh dai dien cua tung bai. tt = ten rieng bat buoc co trong tieu de bai khac."""
    q = tu_khoa(tieu_de)
    if tt and not khop(q, tt): q = (tt[0] + ' ' + q)[:150]   # cau tim luon co ten rieng chinh
    if not q: return []
    try:
        r = requests.get('https://news.google.com/rss/search', params={'q': q, 'hl': 'vi', 'gl': 'VN', 'ceid': 'VN:vi'},
                         headers={'User-Agent': UA}, timeout=(5, 12))
        items = re.findall(r'<item>(.*?)</item>', r.text, re.S)
    except Exception as e:
        log(f'  tìm báo cùng sự kiện lỗi: {str(e)[:60]}'); return []
    try: import tt_core as D
    except Exception: D = None
    def mot(it):   # 1 bai bao: giai link Google News -> lay og:image (chay song song nhieu bai cung luc)
        link = re.search(r'<link>(.*?)</link>', it, re.S); src = re.search(r'<source[^>]*>(.*?)</source>', it, re.S)
        ten = H.unescape(re.sub(r'<.*?>', '', re.search(r'<title>(.*?)</title>', it, re.S).group(1))) if '<title>' in it else ''
        if not link: return None
        if tt and not khop(ten, tt): return None          # bai khong nhac ten rieng cua tin -> anh khong lien quan, bo
        if not tt and not (_cum_tu(ten) & _cum_tu(tieu_de)): return None   # tin chu de (khong ten rieng): bai khac phai chung 1 cum tu co nghia (vd 'thue quan', 'du thua cong suat')
        u = H.unescape(link.group(1).strip())
        try:
            if D and 'news.google' in u: u = D.giai_link_google(u, lambda *a: None)
        except Exception: pass
        if not u or 'news.google' in u or (bo_url and u.split('?')[0] == bo_url.split('?')[0]): return None
        anh = _og_image(u)
        if not anh or RAC.search(anh): return None
        bao = H.unescape(src.group(1)) if src else re.sub(r'^www\.', '', requests.utils.urlparse(u).netloc)
        return {'url': anh, 'chu_thich': f'ảnh bài "{ten[:80]}" – {bao}', 'nguon_anh': bao}
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=6) as ex:
        kq = list(ex.map(mot, items[:toi_da * 2]))
    out = []
    for x in kq:
        if x and len(out) < toi_da and all(x['url'] != y['url'] for y in out): out.append(x)
    return out


def tu_wikimedia(q, log=print, toi_da=4):
    """Wikimedia Commons – anh tu do ban quyen."""
    try:
        r = requests.get('https://commons.wikimedia.org/w/api.php', headers={'User-Agent': 'FB-DangCaNhan/1.0'}, timeout=(5, 12), params={
            'action': 'query', 'generator': 'search', 'gsrsearch': f'{q} filetype:bitmap', 'gsrnamespace': 6, 'gsrlimit': 12,
            'prop': 'imageinfo', 'iiprop': 'url|size|mime', 'iiurlwidth': 1280, 'format': 'json'})
        ds = sorted((r.json().get('query') or {}).get('pages', {}).values(), key=lambda x: x.get('index', 99))
    except Exception as e:
        log(f'  Wikimedia lỗi: {str(e)[:60]}'); return []
    out = []
    for p in ds:
        ii = (p.get('imageinfo') or [{}])[0]
        if ii.get('mime') not in ('image/jpeg', 'image/png') or (ii.get('width') or 0) < 500: continue
        u = ii.get('thumburl') or ii.get('url')
        if u and not RAC.search(u): out.append({'url': u, 'chu_thich': 'Wikimedia: ' + p.get('title', '').replace('File:', '')[:80], 'nguon_anh': 'Wikimedia Commons'})
        if len(out) >= toi_da: break
    return out


NGUON_BAN_TIN = ''          # link localStorage.json ban tin (app gan theo Cai dat); trong = mac dinh
_BT = {'t': 0, 'ds': []}

def _tin_ban_tin(log=print):
    """Danh sach tin trong ban tin (cache 10 phut): [(tieu_de, url, nguon)] tu muc tin, doc nhieu, tin tung co phieu."""
    import time
    if time.time() - _BT['t'] < 600 and _BT['ds']: return _BT['ds']
    import tt_core as D
    data = D.doc_ban_tin(NGUON_BAN_TIN or D.BAN_TIN_MAC_DINH)
    ds = []
    for x in (data.get('tin') or []) + (data.get('docnhieu') or []):
        if x.get('url') and x.get('tieude'): ds.append((x['tieude'], x['url'], x.get('nguon', '')))
    for cp in data.get('cophieu') or []:
        for k in ('', '2'):
            if cp.get(f'tin{k}_url') and cp.get(f'tin{k}'):
                ds.append((f"{cp.get('ma', '')} {cp.get(f'tin{k}')} {cp.get(f'tin{k}_tomtat', '')}", cp[f'tin{k}_url'], cp.get(f'tin{k}_nguon', '')))
    _BT.update(t=time.time(), ds=ds)
    return ds


def tu_ban_tin(b, log=print, toi_da=4, bo_url=''):
    """Anh tu cac bai trong BAN TIN cung chu de (trung ma co phieu / tu khoa tieu de) -> og:image cua bai do."""
    try: ds = _tin_ban_tin(log)
    except Exception as e: log(f'  bản tin: không đọc được ({str(e)[:60]})'); return []
    tt = b.get('_tt') if b.get('_tt') is not None else thuc_the(b.get('goc') or b.get('tieude', ''))
    if not tt: return []          # tin khong co ten rieng (ma CP / ten cong ty / nguoi) -> khong doan bua tu ban tin
    diem = []
    for td, u, ng in ds:
        if bo_url and u.split('?')[0] == bo_url.split('?')[0]: continue
        d_ = sum(1 for x in tt if khop(td, [x]))
        if d_: diem.append((d_, td, u, ng))
    diem.sort(key=lambda x: -x[0])
    if not diem: return []
    try: import tt_core as D
    except Exception: D = None
    def mot(x):
        _, td, u, ng = x
        try:
            if D and 'news.google' in u: u = D.giai_link_google(u, lambda *a: None)
        except Exception: pass
        anh = _og_image(u) if u and 'news.google' not in u else ''
        return {'url': anh, 'chu_thich': f'bản tin: "{td[:70]}" – {ng}', 'nguon_anh': ng or 'bản tin'} if anh and not RAC.search(anh) else None
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=6) as ex: kq = [x for x in ex.map(mot, diem[:toi_da * 2]) if x]
    out = []
    for x in kq:
        if len(out) < toi_da and all(x['url'] != y['url'] for y in out): out.append(x)
    log(f'  📰 bản tin: {len(diem)} tin cùng chủ đề → {len(out)} ảnh')
    return out

def tim_anh_mang(b, log=print, toi_da=6, chu_de_them=()):
    """Tra ve danh sach {'url','chu_thich','nguon_anh'} – anh lien quan tu bao khac cung su kien + Wikimedia."""
    log('🌐 Tìm ảnh liên quan trên mạng (báo cùng sự kiện, Wikimedia)…')
    import time as _t; from concurrent.futures import ThreadPoolExecutor
    t0 = _t.time()
    # Wikimedia: ten rieng / ma co phieu trong tieu de + chu de Gemini goi y – tim CUNG LUC voi bao khac
    tt = thuc_the(b.get('goc') or b.get('tieude', ''))   # ten rieng cua TIN GOC – moi anh phai lien quan toi ten nay
    b = dict(b, _tt=tt)
    if tt: log(f'  lọc ảnh theo tên riêng: {", ".join(tt[:4])}')
    qs = list(dict.fromkeys(list(chu_de_them) + [x for x in tt if not re.fullmatch(r'[A-Z0-9Đ]{3,5}', x)]))[:2]   # Wikimedia: ten nguoi / cong ty (ma CP de nham)
    with ThreadPoolExecutor(max_workers=5) as ex:
        f_bt = ex.submit(tu_ban_tin, b, log, max(2, toi_da // 2), b.get('url', ''))   # bai cung chu de trong BAN TIN cua minh
        f_bao = ex.submit(tu_bao_khac, b.get('tieude', ''), log, max(2, toi_da - 2), b.get('url', ''), tt)
        f_wk = [ex.submit(lambda q=q: [x for x in tu_wikimedia(q, log, 4) if khop(x['chu_thich'], [q])][:2]) for q in qs]   # anh Wikimedia phai mang dung ten
        out = []
        for f in (f_bt, f_bao):
            try: out += [x for x in f.result() if all(x['url'] != y['url'] for y in out)]
            except Exception: pass
        out = out[:toi_da + 2]
        for f in f_wk:
            if len(out) >= toi_da: break
            try: out += [x for x in f.result() if all(x['url'] != y['url'] for y in out)]
            except Exception: pass
    log(f'  (tìm ảnh mạng mất {round(_t.time() - t0)} giây)')
    log(f'🌐 Tìm được {len(out)} ảnh trên mạng')
    return out[:toi_da]
