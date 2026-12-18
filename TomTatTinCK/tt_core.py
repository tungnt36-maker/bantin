# -*- coding: utf-8 -*-
"""
LOI XU LY CHO "TOM TAT TIN CK" (tach tu Dang bai ca nhan, chay doc lap)
CHUONG TRINH GOC "DANG BAI CA NHAN" (chay rieng, thu muc FB_DangCaNhan)
  - Dan link bai bao -> tu tom tat (Ngan gon) hoac phan tich (Phan tich nhanh) -> tu ve anh 4:5 -> len lich dang tuong ca nhan
  - Tu quet tin tu ban tin chung khoan (GitHub) -> tu tao bai + anh -> rai lich trong ngay
  - Co khoa Claude API (khong bat buoc) thi bai viet tu nhien hon; khong co thi tom tat tu dong bang quy tac

Cai 1 lan:  pip install requests beautifulsoup4 pillow playwright
            python -m playwright install chromium
Chay rieng: python dang_ca_nhan.py
Lan dau bam "Dang nhap Facebook" de dang nhap 1 lan (luu trong thu muc fb_profile, lan sau khong hoi nua).
"""
import json, os, re, random, threading, time, datetime as dt, queue, io, html as H, shutil, subprocess, sys

import requests
import khoa_ai  # nhieu khoa Gemini, tu doi khoa khi het luot
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
CAU_HINH = os.path.join(HERE, 'tom_tat_tin_cauhinh.json')
LICH = os.path.join(HERE, 'lich_dang.json')
DA_DUNG = os.path.join(HERE, 'tin_da_dang.json')
ANH_DIR = os.path.join(HERE, 'anh_bai_dang')
PROFILE = os.path.join(HERE, 'fb_profile')
BAN_TIN_MAC_DINH = 'https://tungnt36-maker.github.io/bantin/_state/localStorage.json'
TEN_MAC_DINH = 'Tung Capital'   # ten hien tren anh / video mac dinh
KHOA_AI_MAC_DINH = 'AQ.Ab8RN6JuNdCBnTg2qx09GLB-UlpkWMQnBWOtDsKZbGcK0Pd-hA'
KHOA_AI_DU_PHONG = 'AQ.Ab8RN6KsE60253_K7GvOnEtpH3lhg7LLMiv_cGAY6bhxLrYvyQ'   # khoa Gemini tai khoan 2 (khoa 1 het luot tu dung khoa nay)   # khoa Gemini cua tool (o Khoa AI de trong thi dung khoa nay)
KHOA_ANH_MAC_DINH = ''   # da BO Pixabay (bi loi); chi dung Pexels neu tu nhap khoa Pexels
VBEE_APP_MAC_DINH = '378a121e-be65-4731-b430-79207af4ba06'   # App ID Vbee (o Cai dat de trong thi dung)
VBEE_TOKEN_MAC_DINH = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpYXQiOjE3OTU0Mjc0Nzh9.DsCcfU8qxjcXG_iPXafEgbu3veLKhh8ohoBwibmqvHI'   # Token Vbee
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
MIEN_TRU = 'Thông tin tham khảo, không phải khuyến nghị mua bán.'
CK_RE = re.compile(r'\b(?:VN-?Index|VN30|HNX|UPCoM|cổ phiếu|chứng khoán|khối ngoại)\b', re.I)

def doc_json(p, mac_dinh):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return mac_dinh
def ghi_json(p, v):
    tmp = p + '.tmp'; json.dump(v, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(tmp, p)

# ======================= 1. LAY BAI TU LINK =======================
def _ld_article_body(s):
    """Noi dung bai trong JSON-LD (nhieu bao co san truong articleBody)."""
    def tim(x):
        if isinstance(x, dict):
            if isinstance(x.get('articleBody'), str) and len(x['articleBody']) > 300: return x['articleBody']
            for v in x.values():
                r = tim(v)
                if r: return r
        elif isinstance(x, list):
            for v in x:
                r = tim(v)
                if r: return r
        return ''
    for sc in s.find_all('script', attrs={'type': 'application/ld+json'}):
        try: r = tim(json.loads(sc.string or sc.get_text() or ''))
        except Exception: r = ''
        if r: return H.unescape(re.sub(r'<[^>]+>', ' ', r))
    return ''

RAC = re.compile(r'(bản quyền|đăng ký nhận|theo dõi chúng tôi|liên hệ quảng cáo|Copyright|©|Xem thêm:|Tin liên quan|Đọc thêm)', re.I)

def _mat_do_link(e):
    """Ti le chu nam trong link (tin lien quan / doc them thuong gan 100%)."""
    t = len(e.get_text(' ', strip=True)) or 1
    return sum(len(a.get_text(' ', strip=True)) for a in e.find_all('a')) / t

def _la_cau_van(x): return bool(re.search(r'[.!?…:;]["”’)]?$', x.strip())) or len(x) > 160

def _diem_noi_dung(ps):
    """Cham diem 1 bo doan: tinh chu trong cau van that (co dau cau), khong tinh dong tieu de/link vun."""
    return sum(len(x) for x in ps[:40] if _la_cau_van(x))

def _bang(goc):
    """Bang trong bai (thong bao chao ban, ket qua kinh doanh...): moi hang -> 'muc – gia tri'."""
    out = []
    for tr in goc.find_all('tr'):
        o = [re.sub(r'\s+', ' ', td.get_text(' ', strip=True)) for td in tr.find_all(['td', 'th'])]
        o = [x for x in o if x]
        if len(o) >= 2 and 15 < len(' '.join(o)) < 300: out.append(' – '.join(o[:4]) + '.')
    return out[:12]

PHU = re.compile(r'relate|lien-?quan|sidebar|aside|box-?news|news-?list|tin-?khac|most|moi-?nhat|xem-?them|comment|binh-?luan|footer|menu|banner|quang-?cao|ads?\b|tag', re.I)

def _trong_phu(p, k):
    """Doan p nam trong khung phu (tin lien quan, sidebar...) ben trong khoi k?"""
    for a in p.parents:
        if a is k or a is None: return False
        if PHU.search(' '.join(a.get('class', []) or []) + ' ' + (a.get('id') or '')): return True
    return False

def _chu_p(k):
    """Tong chu cua cac doan van that trong khoi k (bo doan ngan, doan toan link, doan nam trong khung tin lien quan)."""
    n = 0
    for p in k.find_all('p'):
        t = p.get_text(' ', strip=True)
        if len(t) < 40 or _mat_do_link(p) > 0.5: continue
        if _trong_phu(p, k): continue
        n += len(t)
    return n

def _leo_len(goc):
    """Bai bi chia nhieu khung (vd bao chen bieu do/anh o giua) -> leo len khung cha neu cha chua them nhieu doan van that.
    Tranh truong hop chi lay duoc phan truoc bieu do."""
    co = _chu_p(goc)
    for _ in range(4):
        cha = goc.parent
        if cha is None or cha.name in ('body', 'html', '[document]'): break
        if PHU.search(' '.join(cha.get('class', [])) + ' ' + (cha.get('id') or '')): break
        moi = _chu_p(cha)
        if moi >= co * 1.25 and moi - co > 300: goc, co = cha, moi
        else: break
    return goc

def _than_bai(s, ld=''):
    """Tim khoi chua bai: khoi co tong do dai cac doan <p> dai nhat (khong phu thuoc ten class cua tung bao)."""
    diem = {}
    for p in s.find_all('p'):
        t = p.get_text(' ', strip=True)
        if len(t) < 40 or _mat_do_link(p) > 0.5: continue
        cha = p.parent
        for k, he_so in ((cha, 1.0), (cha.parent if cha else None, 0.5)):
            if k is not None: diem[id(k)] = (k, diem.get(id(k), (k, 0))[1] + len(t) * he_so)
    ps = []
    if diem:
        goc = max(diem.values(), key=lambda x: x[1])[0]
        goc = _leo_len(goc)
        for p in goc.find_all('p'):
            t = re.sub(r'\s+', ' ', p.get_text(' ', strip=True))
            if len(t) > 50 and _mat_do_link(p) <= 0.5 and not (len(t) < 160 and RAC.search(t)) and t not in ps and not _trong_phu(p, goc): ps.append(t)
        ps += [x for x in _bang(goc) if x not in ps]
    if sum(len(x) for x in ps) < 400:   # it qua -> thu JSON-LD
        body = ld
        if body:
            ps = [x.strip() for x in re.split(r'\n+|(?<=[.!?])\s{2,}', body) if len(x.strip()) > 50] or [body]
    return ps


CHON_CU = ['.article__body', '.cms-body', '.article-body', 'article', '[itemprop=articleBody]', '.detail-content', '.fck_detail', '.article-content', '.content-detail', '.detail__content',
           '.detail__body', '.news-content', '.singular-content', '.knc-content', '.post-content', '.entry-content', '.article__body', '#content', 'main']

def _theo_cach_cu(s):
    """Cach cu: tim khung theo ten class quen thuoc cua cac bao."""
    for sel in CHON_CU:
        for goc in s.select(sel):
            ps = [re.sub(r'\s+', ' ', p.get_text(' ', strip=True)) for p in goc.find_all('p') if _mat_do_link(p) <= 0.5]
            ps = [x for x in ps if len(x) > 50 and not (len(x) < 160 and RAC.search(x))] + _bang(goc)
            if _diem_noi_dung(ps) > 300: return ps
    return []

def _theo_khoi_div(s):
    """Bao khong dung the <p>: lay cac khoi div/span la (khong chua khoi con) co nhieu chu."""
    out = []
    for e in s.find_all(['div', 'span', 'li']):
        if e.find(['div', 'p', 'li', 'ul', 'table']) or _mat_do_link(e) > 0.3: continue
        t = re.sub(r'\s+', ' ', e.get_text(' ', strip=True))
        if len(t) > 80 and _la_cau_van(t) and not RAC.search(t[:60]) and t not in out: out.append(t)
    return out

ANH_RAC = re.compile(r'logo|icon|avatar|banner|/ads?/|[-_/]qc[-_/.]|sprite|emoji|loading|placeholder|blank|1x1|pixel|tracking|\.gif|\.svg|data:image|author|tac-gia|thumb_?\d{2,3}x|w50|w80|w100\b', re.I)

def _anh_trong_bai(s):
    """Lay cac anh nam trong khung bai viet (anh minh hoa, bieu do, bang so lieu) kem chu thich. Bo logo, quang cao, anh tin lien quan."""
    diem = {}
    for p in s.find_all('p'):
        t = p.get_text(' ', strip=True)
        if len(t) < 40 or _mat_do_link(p) > 0.5: continue
        for k, hs in ((p.parent, 1.0), (p.parent.parent if p.parent else None, 0.5)):
            if k is not None: diem[id(k)] = (k, diem.get(id(k), (k, 0))[1] + len(t) * hs)
    if not diem: return []
    goc = _leo_len(max(diem.values(), key=lambda x: x[1])[0])
    vung = goc.parent if goc.parent is not None and goc.parent.name not in ('body', 'html', '[document]') else goc   # anh/figure hay nam canh khung chu
    out, thay = [], set()
    for img in vung.find_all('img'):
        if _trong_phu(img, vung): continue
        if img.find_parent('a') is not None and _mat_do_link(img.find_parent('a').parent or img) > 0.6: continue   # anh trong khung tin lien quan
        url = ''
        for k in ('data-original', 'data-src', 'data-lazy-src', 'data-srcset', 'srcset', 'src'):
            v = (img.get(k) or '').strip()
            if not v: continue
            if 'srcset' in k: v = sorted([x.strip().split(' ') for x in v.split(',') if x.strip()], key=lambda x: float(re.sub(r'[^\d.]', '', x[1]) or 0) if len(x) > 1 else 0)[-1][0]
            url = v; break
        if not url or ANH_RAC.search(url) or url in thay: continue
        try:
            w_ = int(re.sub(r'\D', '', str(img.get('width') or '0')) or 0)
            if 0 < w_ < 250: continue
        except Exception: pass
        cap = img.get('alt') or img.get('title') or ''
        fig = img.find_parent('figure')
        if fig is not None and fig.find('figcaption') is not None: cap = fig.find('figcaption').get_text(' ', strip=True) or cap
        thay.add(url); out.append({'url': url, 'chu_thich': rut(H.unescape(cap), 160)})
    return out[:15]

def _phan_tich_html(html):
    from bs4 import BeautifulSoup
    s = BeautifulSoup(html, 'html.parser')
    meta = lambda *ks: next((m.get('content', '').strip() for k in ks for m in [s.find('meta', attrs={'property': k}) or s.find('meta', attrs={'name': k})] if m and m.get('content')), '')
    tieude = meta('og:title') or (s.title.string.strip() if s.title and s.title.string else '')
    tieude = re.split(r'\s+[|–-]\s+(?=[^|–-]{2,40}$)', tieude)[0].strip()
    info = {'tieude': H.unescape(tieude), 'sapo': H.unescape(meta('og:description', 'description')), 'anh': meta('og:image'), 'site': meta('og:site_name')}
    try: ld = _ld_article_body(s)
    except Exception: ld = ''
    try: info['anh_ds'] = _anh_trong_bai(s)          # moi anh trong than bai (truoc khi bo the figure)
    except Exception: info['anh_ds'] = []
    for t in s(['script', 'style', 'noscript', 'figure', 'figcaption', 'aside', 'nav', 'footer', 'header', 'form']): t.decompose()
    cach = []
    for f in (lambda: _than_bai(s, ''), lambda: _theo_cach_cu(s), lambda: [x for x in re.split(r'\n+', ld) if len(x.strip()) > 50] if ld else [], lambda: _theo_khoi_div(s)):
        try: cach.append(f())
        except Exception: cach.append([])
    ps = max(cach, key=_diem_noi_dung)
    info['doan'] = ps[:40]
    return info

def _tai_bang_trinh_duyet(url):
    """Mo trang bang Chrome an (doc duoc ca bao dung JavaScript)."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try: br = p.chromium.launch(channel='chrome', headless=True)
        except Exception: br = p.chromium.launch(headless=True)
        try:
            pg = br.new_page(user_agent=UA, locale='vi-VN'); pg.goto(url, wait_until='domcontentloaded', timeout=45000)
            pg.wait_for_timeout(3500)
            for _ in range(3): pg.mouse.wheel(0, 3000); pg.wait_for_timeout(600)   # cuon de bao tai noi dung
            return pg.content()
        finally: br.close()

def giai_link_google(url, log=None):
    """Link Google News (news.google.com/rss/articles/...) chi la link chuyen huong -> tim link bai bao that."""
    if 'news.google.' not in url: return url
    log = log or (lambda *a: None)
    m = re.search(r'/articles/([^?/#]+)', url)
    if not m: return url
    gid = m.group(1)
    # cach 1: kieu cu - link bai nam san trong ma (base64)
    try:
        import base64
        raw = base64.urlsafe_b64decode(gid + '=' * (-len(gid) % 4))
        mm = re.search(rb'https?://[\x21-\x7e]+', raw)
        if mm and b'news.google' not in mm.group(0) and not raw[4:].startswith(b'AU_yqL'):
            u = mm.group(0).decode('ascii', 'ignore').rstrip('\x00').split('\xd2')[0]
            if re.match(r'https?://[^/]+\.[a-z]{2,}', u): return u
    except Exception: pass
    # cach 2: hoi Google (giong trinh duyet khi bam vao link)
    try:
        h = {'User-Agent': UA}
        t = requests.get(f'https://news.google.com/articles/{gid}', headers=h, timeout=20).text
        sg = re.search(r'data-n-a-sg="([^"]+)"', t).group(1); ts = re.search(r'data-n-a-ts="([^"]+)"', t).group(1)
        req = ['Fbv4je', '["garturlreq",[["X","X",["X","X"],null,null,1,1,"US:en",null,1,null,null,null,null,null,0,1],"X","X",1,[1,1,1],1,1,null,0,0,null,0],"%s",%s,"%s"]' % (gid, ts, sg)]
        from urllib.parse import quote
        r = requests.post('https://news.google.com/_/DotsSplashUi/data/batchexecute', timeout=20,
                          headers=dict(h, **{'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8'}),
                          data='f.req=' + quote(json.dumps([[req]])))
        u = json.loads(json.loads(r.text.split('\n\n')[1])[0][2])[1]
        if u.startswith('http'): return u
    except Exception as e: log(f'  giải link Google cách 2 lỗi: {rut(str(e), 60)}')
    # cach 3: mo bang trinh duyet an, cho chuyen sang trang bao
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            try: br = p.chromium.launch(channel='chrome', headless=True)
            except Exception: br = p.chromium.launch(headless=True)
            try:
                pg = br.new_page(user_agent=UA); pg.goto(url, wait_until='domcontentloaded', timeout=30000)
                for _ in range(30):
                    if 'google.' not in pg.url: return pg.url
                    pg.wait_for_timeout(500)
            finally: br.close()
    except Exception as e: log(f'  giải link Google cách 3 lỗi: {rut(str(e), 60)}')
    return url

def _doc_pdf_web(url, r, log):
    """Link tai thang file PDF -> luu tam -> doc nhu file PDF tren may, giu link goc lam nguon."""
    import doc_tep, hashlib
    goc = requests.utils.urlparse(url); ref = f'{goc.scheme}://{goc.netloc}/'
    if r.content[:5] != b'%PDF-':
        r = requests.get(url, headers={'User-Agent': UA, 'Referer': ref, 'Accept': 'application/pdf,*/*'}, timeout=90, allow_redirects=True)
    if r.content[:5] != b'%PDF-':   # trang HTML boc file PDF -> tim link .pdf / iframe ben trong
        m = re.search(r'(?:src|href|data)=["\']([^"\']+\.pdf[^"\']*)', r.text if hasattr(r, 'text') else '', re.I)
        if m:
            from urllib.parse import urljoin
            r = requests.get(urljoin(url, m.group(1)), headers={'User-Agent': UA, 'Referer': ref}, timeout=90)
    if r.content[:5] != b'%PDF-':   # web chan tai bang may -> tai bang trinh duyet that (Chrome an)
        log('Web chặn tải trực tiếp → thử tải bằng trình duyệt ẩn…')
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                try: br = pw.chromium.launch(channel='chrome', headless=True)
                except Exception: br = pw.chromium.launch(headless=True)
                ctx = br.new_context(accept_downloads=True, user_agent=UA)
                pg = ctx.new_page()
                try: pg.goto(ref, timeout=30000)
                except Exception: pass
                rr = ctx.request.get(url, headers={'Referer': ref}, timeout=90000)
                body = rr.body()
                br.close()
            if body[:5] == b'%PDF-':
                class _R: pass
                r = _R(); r.content = body
        except Exception as e: log(f'  trình duyệt ẩn lỗi: {str(e)[:100]}')
    if r.content[:5] != b'%PDF-':
        raise RuntimeError('web này không cho tải file tự động (cần đăng nhập hoặc chặn máy). Cách làm: mở link bằng Chrome → tải file PDF về máy → '
                           'bấm 📄 Thêm file Word / PDF… rồi chọn file vừa tải – tool + Gemini sẽ đọc được')
    thu = os.path.join(ANH_DIR, 'pdf_tai_ve'); os.makedirs(thu, exist_ok=True)
    ten = re.sub(r'[^\w.-]+', '_', os.path.basename(requests.utils.urlparse(url).path) or 'tai_lieu.pdf')
    if not ten.lower().endswith('.pdf'): ten += '.pdf'
    p = os.path.join(thu, hashlib.md5(url.encode()).hexdigest()[:8] + '_' + ten)
    open(p, 'wb').write(r.content)
    log(f'📄 Link là file PDF ({len(r.content) // 1024} KB) – đang đọc…')
    b = doc_tep.doc_file(p, log, KHOA_HIEN.get('key') or (KHOA_AI_MAC_DINH + ', ' + KHOA_AI_DU_PHONG))
    dom = re.sub(r'^www\.', '', requests.utils.urlparse(url).netloc)
    b.update(url=url, nguon=dom + ' (PDF)', la_file=False)
    return b

def lay_bai(url, log=None):
    log = log or (lambda *a: None)
    import doc_tep
    if doc_tep.la_file(url): return doc_tep.doc_file(url, log, KHOA_HIEN.get('key') or (KHOA_AI_MAC_DINH + ', ' + KHOA_AI_DU_PHONG))     # file Word / PDF / TXT
    goc = url
    url = giai_link_google(url, log)
    if url != goc: log('Link Google News → ' + rut(url, 80))
    info, loi = None, ''
    try:
        r = requests.get(url, headers={'User-Agent': UA, 'Accept-Language': 'vi-VN,vi;q=0.9', 'Accept': 'text/html,application/xhtml+xml,application/pdf;q=0.9,*/*;q=0.8'}, timeout=60)
        if 'pdf' in r.headers.get('Content-Type', '').lower() or r.content[:5] == b'%PDF-' or re.search(r'\.pdf($|\?)', url, re.I):
            return _doc_pdf_web(url, r, log)          # link la file PDF (bao cao phan tich, BCTC...)
        r.encoding = r.apparent_encoding if not r.encoding or r.encoding.lower() == 'iso-8859-1' else r.encoding
        info = _phan_tich_html(r.text)
        try:   # luu trang vua doc (gui file nay khi bai bi lay sai noi dung)
            os.makedirs(ANH_DIR, exist_ok=True); open(os.path.join(ANH_DIR, 'trang_bao_cuoi.html'), 'w', encoding='utf-8').write(r.text)
        except Exception: pass
    except Exception as e: loi = str(e)
    if loi and re.search(r'\.pdf($|\?)', url, re.I):   # link PDF loi -> bao ro ly do, khong mo trinh duyet an
        raise RuntimeError('không tải/đọc được file PDF: ' + rut(loi, 160))
    if not info or _diem_noi_dung(info['doan']) < 400:
        log('Trang đọc được ít chữ → mở bằng trình duyệt ẩn để đọc lại…')
        try:
            i2 = _phan_tich_html(_tai_bang_trinh_duyet(url))
            if not info or _diem_noi_dung(i2['doan']) > _diem_noi_dung(info['doan']):
                i2['tieude'] = i2['tieude'] or (info or {}).get('tieude', ''); i2['sapo'] = i2['sapo'] or (info or {}).get('sapo', ''); info = i2
        except Exception as e: loi = loi or str(e); log(f'Trình duyệt ẩn lỗi: {rut(str(e), 80)}')
    if not info: raise RuntimeError('không tải được trang: ' + rut(loi, 100))
    n, c = len(info['doan']), sum(len(x) for x in info['doan'])
    log(f'Đọc được {n} đoạn ({c} ký tự)' + (' – báo này chặn hoặc giấu nội dung, chỉ có tiêu đề + tóm tắt' if c < 200 else ''))
    nguon = info['site'] or re.sub(r'^www\.', '', requests.utils.urlparse(url).netloc)
    from urllib.parse import urljoin
    anh_ds = [dict(a, url=urljoin(url, a['url'])) for a in info.get('anh_ds', []) if a.get('url')]
    if info.get('anh') and all(x['url'] != info['anh'] for x in anh_ds): anh_ds.insert(0, {'url': urljoin(url, info['anh']), 'chu_thich': 'ảnh đại diện bài'})
    if anh_ds: log(f'Lấy được {len(anh_ds)} ảnh trong bài')
    return {'url': url, 'tieude': info['tieude'], 'sapo': info['sapo'], 'doan': info['doan'], 'anh': info['anh'], 'nguon': nguon, 'anh_ds': anh_ds}

# ======================= 2. TOM TAT / PHAN TICH =======================
TOT = 'tăng|lãi|lợi nhuận tăng|mua ròng|kỷ lục cao|hồi phục|bứt phá|khởi sắc|tích cực|nâng hạng|vượt kế hoạch|cổ tức|tăng trưởng|hút tiền|đột biến tăng'
XAU = 'giảm|lỗ|bán ròng|bán tháo|sụt|lao dốc|tiêu cực|rủi ro|cảnh báo|vi phạm|đình chỉ|hủy niêm yết|thua lỗ|nợ xấu|cắt margin|bốc hơi|giải chấp'

def _cau(ps):
    out = []
    for p in ps:
        out += [c.strip() for c in re.split(r'(?<=[.!?…])\s+(?=[A-ZĐÀ-Ỹ"“])', p) if 40 < len(c.strip()) < 400]
    return out

def rut(s, n):
    s = ' '.join(str(s).split())
    return s if len(s) <= n else s[:n].rsplit(' ', 1)[0].rstrip(',;:') + '…'

MO_DAU_THUA = re.compile(r'^(Theo (đó|báo cáo|công bố|số liệu|thống kê)[^,]{0,40},|Cụ thể,?|Trong (đó|khi đó),?|Bên cạnh đó,?|Ngoài ra,?|Đáng chú ý,?|Tuy nhiên,?|Như vậy,?|Được biết,?|Ghi nhận,?|Nghĩa là,?|Tức là,?|Vì vậy,?|Do đó,?|Hiện tại,?|Hiện nay,?|Nhìn chung,?|Có thể thấy,?|Thực tế,?)\s*', re.I)

TEN_DAI_MA = re.compile(r'((?:Tổng )?(?:Công ty|CTCP|Ngân hàng|Tập đoàn|Tổng công ty)[^(,.;]{3,90}?)\s*\((?:Mã|mã)(?: CK| chứng khoán)?:?\s*([A-Z0-9]{3})\)')
NOI = re.compile(r' (?=(?:với|khi|nhờ|trong khi|do|bởi|sau khi|trước khi|nhưng|song|trong đó) )')

def gon_cau(c, toi_da):
    """Rut gon 1 cau thanh 1 y: ten cong ty dai -> ma, bo mo dau thua, lay tung ve cau (cat o dau phay / tu noi), khong cat giua chu."""
    c = TEN_DAI_MA.sub(lambda m: m.group(2), c.strip())
    c = MO_DAU_THUA.sub('', c)
    c = re.sub(r'\s*\((?:Mã|mã|HOSE|HNX|UPCoM)[^)]{0,25}\)', '', c)
    c = re.sub(r'\s*\(([^()]{0,45})\)', lambda m: '' if not re.search(r'\d', m.group(1)) or re.search(r'mã', m.group(1), re.I) else m.group(0), c)   # bo ngoac phu (ten viet tat, ma CK)
    c = re.sub(r'\s+', ' ', c).strip(' .')
    if len(c) > toi_da:
        ve = re.split(r'(?<=[,;]) (?![^()]*\))', c)     # cac ve cau (giu dau , ; o cuoi moi ve)
        out = ve[0]
        for v in ve[1:]:
            if len(out) + 1 + len(v.rstrip(',;')) > toi_da: break
            out += ' ' + v
        out = out.rstrip(',; ')
        if out != c.rstrip(' .'):   # co cat: bo ve cuoi neu no la ve noi bi cut do (con khi..., nhung...)
            out2 = re.sub(r'[,;]\s*(còn|nhưng|song|trong khi|khi|và|tuy|dù|mà|để|vì|nếu|do)\b[^,;]*$', '', out)
            if len(out2) >= 0.45 * len(out): out = out2
        if len(out) > toi_da:   # ve dau van qua dai -> cat o tu noi
            cat = [m.start() for m in NOI.finditer(out) if toi_da * 0.4 < m.start() <= toi_da]
            out = out[:cat[-1]] if cat else out[:toi_da].rsplit(' ', 1)[0]
        c = out
    c = c.strip(' ,;:–-')
    return (c[0].upper() + c[1:] if c else c) + '.'

def tom_tat_quy_tac(b, kieu):
    gon = kieu == 'Ngắn gọn'
    sau = kieu == 'Phân tích chuyên sâu'
    toi_da = 115 if gon else 175 if sau else 145
    SO_Y = 7 if sau else 3
    cau = (_cau([b['sapo']]) if b['sapo'] else []) + _cau(b['doan'][:25])   # sapo la tom tat cua chinh bao -> luon xet
    tieu = b['tieude'].lower()
    YEU = re.compile(r'^(Điều này|Con số này|Mức này|Chỉ số này|Nghĩa là|Tức là|Trong phân tích|Họ |Nó |Đây là|Đó là|Theo ông|Theo bà|Ông |Bà |Chia sẻ|Phát biểu|Trả lời|Anh |Chị )', re.I)
    CUT_XAU = re.compile(r'\b(về|của|với|và|trong|cho|từ|đến|các|những|là|khi|nhưng|do|bởi|theo|tại|ở|so)\.$', re.I)
    sach = lambda c: re.sub(r'\s+', ' ', MO_DAU_THUA.sub('', TEN_DAI_MA.sub(lambda m: m.group(2), c.strip()))).strip(' .')
    # ---- muc lien quan toi tieu de: cum 2 tu (bigram) + tu khoa + so/ma trong tieu de ----
    DUNG = set('và của với cho các những là có được trong khi đã sẽ đang này đó một hai ba tại từ đến về theo như thì mà nên ra vào lên xuống mới tuần sau trước năm tháng ngày hôm nay cũng còn rất nhiều hơn bị bởi do gì nào ai sao'.split())
    am = lambda t: [w for w in re.findall(r'[\w\-.,%]+', t.lower()) if w.strip('.,')]
    tt_am = [w.strip('.,') for w in am(b['tieude'])]
    tt_doi = {tt_am[k] + ' ' + tt_am[k + 1] for k in range(len(tt_am) - 1) if not (tt_am[k] in DUNG and tt_am[k + 1] in DUNG)}
    tt_tu = {w for w in tt_am if w not in DUNG and len(w) > 1}
    tt_so = set(re.findall(r'\d[\d.,]*', b['tieude'])) | set(re.findall(r'\b[A-Z]{3}\b', b['tieude'])) | ({'vn-index'} if 'vn-index' in b['tieude'].lower() else set())
    def lien_quan(c):
        a_ = [w.strip('.,') for w in am(c)]
        doi = {a_[k] + ' ' + a_[k + 1] for k in range(len(a_) - 1)}
        return 3 * len(tt_doi & doi) + len(tt_tu & set(a_)) + 3 * sum(1 for x in tt_so if x.lower() in c.lower())
    # ---- muc "trung tam": cau chua nhieu tu khoa lap lai trong ca bai = noi dung chinh cua bai ----
    from collections import Counter
    dem = Counter(w for c in cau for w in set(re.findall(r'\w+', c.lower())) if w not in DUNG and len(w) > 1 and not w.isdigit())
    def trung_tam(c):
        ws = [w for w in set(re.findall(r'\w+', c.lower())) if w in dem]
        return sum(min(dem[w], 6) for w in ws) / max(8, len(ws))
    tt_max = max([trung_tam(c) for c in cau] or [1]) or 1
    DAN = re.compile(r'^(So sánh|Đồ họa|Biểu đồ|Bảng|Ảnh|Nguồn|Video|Xem|Mời|Dưới đây|Sau đây|Cùng xem)\b', re.I)
    KET = re.compile(r'điều duy nhất|kết luận|nhìn chung|khác biệt lớn nhất|tin tốt|tin xấu|nguyên nhân|hệ quả|dự báo|kỳ vọng|rủi ro lớn|cho thấy|nhờ|do đó|vì vậy', re.I)
    vi_tri = {}   # cau i nam o doan nao (de moi doan lay toi da 1 y, rai deu ca bai)
    k = 0
    for j, p in enumerate(([b['sapo']] if b['sapo'] else []) + b['doan'][:25]):
        for _ in _cau([p]): vi_tri[k] = j; k += 1
    so_doan = max(vi_tri.values() or [1]) + 1
    def la_dan(c):   # cau dan / chu thich bieu do / sapo bi cat '...' -> khong phai y chinh
        return bool(DAN.search(c.strip())) or c.rstrip().endswith((':', '...', '…'))
    def diem(i, c):
        lq = lien_quan(c)
        d = 1 if i < 3 else 0
        d += min(5, lq // 2)                                   # tra loi dung dieu tieu de hoi/noi
        d += round(4 * trung_tam(c) / tt_max)                  # noi dung chinh cua ca bai
        so_y = len(re.findall(r'\d[\d.,]*\s*(?:%|tỷ|triệu|nghìn|điểm|USD|đồng|lần|cp|cổ phiếu)', c))   # so lieu that (khong tinh nam/ngay/thang)
        d += min(3, so_y)
        d += 2 if KET.search(c) else 0                         # cau ket luan / nguyen nhan / khac biet
        d += 1 if vi_tri.get(i, 0) >= so_doan - 3 else 0       # doan cuoi thuong la ket luan
        d += 1 if re.search(r'\b[A-Z]{3}\b', c) else 0
        d += 1 if len(sach(c)) <= toi_da else 0
        d += 1 if len(c) > 80 else 0
        d -= 3 if YEU.search(c) or YEU.search(sach(c)) else 0
        d -= 6 if la_dan(c) else 0
        return d
    tu = lambda c: set(w for w in re.findall(r'\w+', c.lower()) if len(w) > 1)
    giong = lambda a, b_: len(tu(a) & tu(b_)) / max(1, min(len(tu(a)), len(tu(b_)))) > 0.42
    chon, y = [], []
    for i in sorted(range(len(cau)), key=lambda i: -diem(i, cau[i])):
        if len(chon) >= SO_Y: break
        g = gon_cau(cau[i], toi_da); bi_cat = len(sach(cau[i])) > toi_da
        if len(g) < 35 or YEU.search(g) or CUT_XAU.search(g): continue
        if la_dan(cau[i]): continue                                   # cau dan, chu thich bieu do
        if len(tt_tu) >= 3 and lien_quan(cau[i]) == 0 and trung_tam(cau[i]) < 0.75 * tt_max: continue   # tin khac lan trong trang (khong dinh chu de)
        if any(vi_tri.get(i) == vi_tri.get(j_) for j_ in chon): continue   # moi doan 1 y -> rai deu ca bai
        if bi_cat and (len(g) < 0.5 * len(sach(cau[i])) and not re.search(r'\d', g)): continue   # manh vun, khong so lieu
        if any(giong(g, x) for x in y) or (giong(g, tieu) and not re.search(r'\d', g)): continue   # trung tieu de ma khong them so lieu -> bo
        chon.append(i); y.append(g)
    if len(chon) < 2:   # luot 2: noi long – lay ca sapo, cau co so lieu, dong bang
        for i in sorted(range(len(cau)), key=lambda i: -diem(i, cau[i])):
            if len(chon) >= SO_Y: break
            if i in chon: continue
            g = gon_cau(cau[i], toi_da)
            if len(g) < 25 or any(giong(g, x) for x in y): continue
            chon.append(i); y.append(g)
    if len(chon) < 2:   # van it: lay cac dong bang / doan ngan co so lieu
        for d_ in b['doan']:
            if len(y) >= SO_Y: break
            if re.search(r'\d', d_) and 20 < len(d_) < 220 and not any(giong(d_, x) for x in y): cau.append(d_); chon.append(len(cau) - 1); y.append(gon_cau(d_, toi_da))
    y = [gon_cau(cau[i], toi_da) for i in sorted(chon)]
    ma = sorted(set(m for m in re.findall(r'\b([A-Z]{3})\b', ' '.join([b['tieude']] + b['doan'][:15]))
                    if m not in {'USD', 'VND', 'GDP', 'CPI', 'HNX', 'ETF', 'IPO', 'CEO', 'FDI', 'NHNN', 'HSX', 'OMO', 'ESG', 'AGM', 'EPS'}))[:6]
    txt = (b['tieude'] + ' ' + ' '.join(y)).lower()
    t, x = len(re.findall(TOT, txt)), len(re.findall(XAU, txt))
    tacdong = 'Tích cực' if t > x + 1 else 'Tiêu cực' if x > t + 1 else 'Trung tính'
    if False:   # bo cau nhan dinh chung chung (chi giu khi co Claude viet rieng)
        nhan = {'Tích cực': 'Tin mang sắc thái tích cực, có thể hỗ trợ tâm lý nhóm cổ phiếu liên quan.',
                'Tiêu cực': 'Tin mang sắc thái tiêu cực, cần thận trọng với nhóm cổ phiếu liên quan.',
                'Trung tính': 'Tác động ngắn hạn chưa rõ ràng, nên theo dõi thêm diễn biến giá và thanh khoản.'}[tacdong]
    else: nhan = ''
    kq = {'mo_dau': rut(b['tieude'], 120), 'tieude_anh': rut(b['tieude'], 110), 'y': y, 'tacdong': tacdong, 'nhandinh': nhan, 'ma': ma}
    if sau and len(y) > 3:
        # chia y theo nhom: so lieu / diem dang chu y / trien vong – rui ro (theo thu tu trong bai)
        SO = re.compile(r'\d[\d.,]*\s*(?:%|tỷ|triệu|nghìn|điểm|USD|đồng|lần)')
        TL = re.compile(r'dự kiến|kỳ vọng|có thể|nếu|sẽ|kế hoạch|mục tiêu|rủi ro|nguy cơ|lo ngại|cảnh báo|triển vọng|thời gian tới|năm tới', re.I)
        nhom = {'📊 Số liệu chính': [], '💡 Điểm đáng chú ý': [], '🔭 Kết luận & điểm cần theo dõi': []}
        for x in y:
            k_ = '🔭 Kết luận & điểm cần theo dõi' if TL.search(x) else '📊 Số liệu chính' if SO.search(x) else '💡 Điểm đáng chú ý'
            nhom[k_].append(x)
        kq['muc'] = [{'ten': k_, 'y': v} for k_, v in nhom.items() if v]
        # viet thanh bai van lien mach (khong gach dau dong): moi nhom 1 doan, noi cau bang tu chuyen y
        THUONG = re.compile(r'^(Các|Những|Nhiều|Mức|Trong|Theo|Đây|Đó|Điều|Việc|Con số|Tổng|Giá|Lợi nhuận|Doanh thu|Cổ phiếu|Thị trường|Nhóm|Năm|Tháng|Quý|Sau|Trước|Khi|Nếu|Chỉ|Tin|Kết quả|Một|Bị|Số|Vụ|Người|Ông|Bà|Doanh nghiệp|Ngân hàng|Công ty|Chính phủ|Dù|Tuy|Với|Ngoài|Lãi|Nợ|Dự|Kế|Hiện|Cũng|Đồng thời|Đặc biệt|Nhà đầu tư|Dòng tiền|Khối ngoại|Thanh khoản|Chỉ số|Lực|Phiên|Tập đoàn|Ban|Hội đồng|Cơ quan|Tòa|Mỗi|Toàn bộ|Phần lớn)\b')
        def noi(ds, tu):
            out = []
            for k_, c in enumerate(ds):
                c = c.rstrip('.') + '.'
                if k_ and k_ - 1 < len(tu) and tu[k_ - 1]:
                    c = tu[k_ - 1] + (c[0].lower() + c[1:] if THUONG.match(c) else c)
                out.append(c)
            return ' '.join(out)
        van = []
        if b.get('sapo') and not b['sapo'].rstrip().endswith(('...', '…')) and len(b['sapo']) > 60:
            van.append(gon_cau(b['sapo'], 260))
        trung = lambda x: any(giong(x, v_) for v_ in van)   # bo cau lap lai y doan mo dau (sapo)
        th = [x for x in nhom['📊 Số liệu chính'] if not trung(x)]; dc = [x for x in nhom['💡 Điểm đáng chú ý'] if not trung(x)]
        kl = [x for x in nhom['🔭 Kết luận & điểm cần theo dõi'] if not trung(x)]
        if th: van.append(noi(th, ['Đáng chú ý, ', 'Ngoài ra, ', 'Cùng với đó, ']))
        if dc: van.append(noi(dc, ['Bên cạnh đó, ', 'Một điểm khác là ', 'Thêm vào đó, ']))
        if kl: van.append(noi(kl, ['Về phía trước, ', 'Cũng cần lưu ý, ']) if len(kl) > 1 else 'Nhìn về phía trước, ' + (kl[0][0].lower() + kl[0][1:] if THUONG.match(kl[0]) else kl[0]))
        kq['van'] = [v_ for v_ in van if v_]
        uu = sorted(y, key=lambda x: (not SO.search(x), y.index(x)))   # anh/video: 3 y co so lieu truoc
        kq['y_anh'] = [gon_cau(x, 115) for x in uu[:3]]
    return kq

VAN_PHONG = """VĂN PHONG (bắt buộc):
- DỄ HIỂU: người mới đầu tư đọc 1 lần là hiểu; thuật ngữ khó thì giải thích ngắn trong ngoặc; câu ngắn, mỗi câu 1 ý.
- CÔ ĐỌNG – XÚC TÍCH: bỏ mọi câu rào đón, sáo rỗng, lặp ý ("đáng chú ý là", "không thể phủ nhận", "trong bối cảnh hiện nay", "cùng tìm hiểu").
- CHAU CHUỐT – LIỀN MẠCH: câu sau nối ý câu trước, có từ chuyển ý tự nhiên; đọc thành tiếng trôi chảy.
- CÓ GIÁ TRỊ: luôn trả lời "chuyện này ảnh hưởng gì tới tiền của nhà đầu tư?"; có con số so sánh cụ thể và 1 điều rút ra (takeaway) rõ ràng.
- CÓ Ý RIÊNG: bài phải có ít nhất 1 GÓC NHÌN RIÊNG của người viết mà tài liệu gốc không nói thẳng – ví dụ hệ quả bậc hai
  (tin này kéo theo chuyện gì tiếp), so sánh với lần tương tự trước đây, điều thị trường đang bỏ qua, hoặc nhà đầu tư nhỏ nên nhìn chuyện này thế nào.
  Nói tự nhiên ("theo mình…", "điều mình để ý là…"), lập luận có căn cứ từ số liệu trong bài, không phán bừa.
- KHÔNG LẶP Ý: mỗi đoạn/cảnh 1 ý riêng biệt, không nhắc lại điều đã nói, không lặp lại tiêu đề.
- KHÔNG CHÉP: diễn đạt hoàn toàn bằng lời mới, không giữ cấu trúc câu của bài gốc (Facebook ưu tiên nội dung nguyên bản).
- DỄ VIRAL: câu mở là hook mạnh (con số gây bất ngờ / mâu thuẫn / câu hỏi đánh trúng nỗi lo); có 1 câu "đắt" đáng chia sẻ; kết bằng câu hỏi khơi bình luận.
  Không giật tít sai sự thật, không phóng đại, không hô hào mua bán."""

TRA_CUU = {'bat': False}
KIEM_SO = {'fn': None}   # ham kiem so lieu bai viet vs tai lieu goc (app gan vao) – dung cho buoc tu soat cua Chuyen sau
TIM_MANG = {'bat': True}   # bai khong co anh -> tu tim anh lien quan tren mang
PHONG_CACH = {'txt': '', 'ap': None}   # ap = cac muc ap dung phong cach (None = tat ca)   # quan diem / phong cach rieng cua chu trang (tab Cai dat)

# ================= VIẾT BÀI ĐĂNG MẠNG XÃ HỘI (bước cuối, sau khi Gemini phân tích) =================
NOI_DANG = {
    'Facebook cá nhân': 'Trang cá nhân Facebook: giọng gần gũi như chia sẻ với bạn bè – nhà đầu tư, có chính kiến; 2 dòng đầu (≈125 ký tự hiện trước nút "Xem thêm") phải đủ hấp dẫn để người ta bấm xem tiếp.',
    'Nhóm Facebook / cộng đồng': 'Nhóm Facebook chứng khoán: giọng chia sẻ góc nhìn, mời thảo luận, không quảng cáo lộ liễu; kết bằng câu hỏi khiến thành viên muốn bình luận.',
    'Zalo cá nhân (nhật ký)': 'Nhật ký Zalo: ngắn gọn hơn, câu ngắn, đọc nhanh trên điện thoại; Zalo KHÔNG hiện hashtag đẹp nên chỉ dùng tối đa 2 hashtag.',
    'Nhóm Zalo khách hàng': 'Nhóm Zalo khách hàng (nhà đầu tư đang được tư vấn): giọng chuyên viên tư vấn tận tâm, rõ ràng, có hàm ý hành động (theo dõi vùng giá, quản trị rủi ro), không hô hào mua bán; KHÔNG dùng hashtag; cuối bài có 1 dòng lưu ý ngắn: thông tin tham khảo, không phải khuyến nghị đầu tư.',
}
DO_DAI_MXH = {'Ngắn (120–180 từ)': (120, 180), 'Vừa (200–300 từ)': (200, 300), 'Dài (350–450 từ)': (350, 450)}
_BOLD = {**{chr(ord('A') + i): chr(0x1D5D4 + i) for i in range(26)}, **{chr(ord('a') + i): chr(0x1D5EE + i) for i in range(26)},
         **{chr(ord('0') + i): chr(0x1D7EC + i) for i in range(10)}}

def chu_dam(s):
    """Chu in dam kieu Unicode (Facebook/Zalo khong co in dam that). Giu dau tieng Viet bang dau ghep."""
    import unicodedata
    s = unicodedata.normalize('NFD', s).replace('đ', 'đ').replace('Đ', 'Đ')
    return unicodedata.normalize('NFC', ''.join(_BOLD.get(c, c) for c in s))

def lam_dep_bai(t, dam_tieu_de=False):
    t = t.replace('\r', '')
    t = re.sub(r'\*\*(.+?)\*\*', r'\1', t); t = re.sub(r'(?m)^[ \t]*#{1,6}[ \t]+', '', t); t = re.sub(r'(?m)^[ \t]*[\*\-][ \t]+', '▪️ ', t)
    t = re.sub(r'[ \t]+\n', '\n', t); t = re.sub(r'\n{3,}', '\n\n', t).strip()
    if dam_tieu_de and t:   # IN HOA tieu de (chu dam Unicode lam vo dau tieng Viet -> o vuong) – hien dung tren moi may / FB / Zalo
        dau, _, sau = t.partition('\n'); t = dau.upper() + ('\n' + sau if sau else '')
    return t

# Moi noi dang 1 KHUON KHAC HAN (bo cuc, do dai, giong, hashtag) – khong dung chung 1 khuon
KHUON_MXH = {
'Facebook cá nhân': dict(he_so=1.0, tag='3–5 hashtag (mã cổ phiếu, ngành, #chungkhoan)', khung="""KIỂU BÀI: chia sẻ cá nhân có chính kiến, kể như đang nói chuyện với bạn bè nhà đầu tư.
BỐ CỤC:
1. Dòng 1: câu mở GÂY TÒ MÒ (nghịch lý / con số bất ngờ / câu hỏi), chứa từ khóa chính. KHÔNG phải tiêu đề kiểu báo.
2. Dòng 2: 1 câu nối khiến người đọc muốn bấm "Xem thêm".
3. Kể ngắn câu chuyện: chuyện gì xảy ra + bối cảnh (2–3 câu, văn xuôi, KHÔNG gạch đầu dòng).
4. "Điều mình thấy đáng chú ý:" rồi 3 ý ngắn có số liệu, mỗi ý 1 dòng.
5. Góc nhìn riêng (xưng "mình"): ai hưởng lợi, ai rủi ro, mình sẽ làm gì / theo dõi gì – có chính kiến rõ.
6. Câu kết mời bình luận (hỏi ý kiến người đọc)."""),
'Nhóm Facebook / cộng đồng': dict(he_so=1.1, tag='2–3 hashtag', khung="""KIỂU BÀI: bài MỞ THẢO LUẬN trong nhóm chứng khoán – khách quan, nêu 2 phía, không tự quảng bá.
BỐ CỤC:
1. Dòng 1: "[Thảo luận]" + tiêu đề nêu vấn đề có từ khóa (mã/ngành).
2. Tóm tắt sự kiện trong 2–3 câu, trung lập, có số liệu chính.
3. "👍 Góc lạc quan:" 2 ý (mỗi ý 1 dòng).
4. "👎 Góc thận trọng:" 2 ý (mỗi ý 1 dòng).
5. "Quan điểm cá nhân:" 1–2 câu nghiêng về phía nào và vì sao.
6. Kết bằng 1–2 câu hỏi cụ thể cho thành viên (ví dụ: anh chị đang nắm mã nào? chờ vùng giá nào?)."""),
'Zalo cá nhân (nhật ký)': dict(he_so=0.55, tag='', khung="""KIỂU BÀI: nhật ký Zalo – RẤT NGẮN, đọc hết trong 20 giây trên điện thoại, KHÔNG hashtag (Zalo không dùng hashtag).
BỐ CỤC:
1. 1 dòng tiêu đề ngắn có từ khóa (≤ 10 từ).
2. 1–2 câu: chuyện gì + con số đáng nhớ nhất.
3. 2–3 dòng gạch ý cực ngắn (mỗi dòng ≤ 15 từ).
4. 1 câu nhận định riêng ngắn gọn, kiểu "Theo mình: …".
KHÔNG có câu hỏi kêu gọi bình luận dài dòng, KHÔNG đoạn văn dài."""),
'Nhóm Zalo khách hàng': dict(he_so=0.8, tag='', khung="""KIỂU BÀI: BẢN TIN TƯ VẤN gửi khách hàng – chuyên nghiệp, gọn, dễ hành động, KHÔNG hashtag, KHÔNG hô hào mua bán.
BỐ CỤC (giữ đúng các nhãn in hoa này):
1. "📌 CẬP NHẬT: " + chủ đề/mã cổ phiếu + " – ngày {ngay}"
2. "TIN CHÍNH:" 1–2 câu tóm sự kiện có số liệu.
3. "TÁC ĐỘNG:" 2–3 dòng đánh số 1. 2. 3. – tác động tới ngành / cổ phiếu cụ thể (nêu mã).
4. "GÓC NHÌN & HÀNH ĐỘNG:" 1–2 câu: nên theo dõi gì, điều kiện/vùng cần chờ, lưu ý quản trị rủi ro (không khuyên mua/bán cụ thể).
5. Dòng chào ngắn kiểu: "Anh/chị cần trao đổi thêm, nhắn em nhé." """),
}

PHONG_MXH = ['Theo Cài đặt (phong cách của mình)', 'Chuyên gia – chặt chẽ số liệu', 'Gần gũi – kể chuyện', 'Nói thẳng – chính kiến rõ',
             'Điềm đạm – khách quan', 'Hài hước nhẹ – dí dỏm', 'Truyền cảm hứng – tích cực', 'Viral – câu mở cực hút (không giật tít sai)',
             'Cảnh báo rủi ro – thận trọng', 'Giải thích cho người mới']
_PHONG_MXH_TA = {
    'Chuyên gia – chặt chẽ số liệu': 'giọng chuyên gia phân tích: mỗi nhận định đi kèm số liệu, so sánh cùng kỳ/định giá, câu gọn, không cảm thán.',
    'Gần gũi – kể chuyện': 'kể như câu chuyện với bạn bè: mở bằng tình huống đời thường, xưng "mình", câu ngắn, dễ đồng cảm.',
    'Nói thẳng – chính kiến rõ': 'nói thẳng, chính kiến rõ ràng (đồng ý / không đồng ý với số đông và vì sao), không vòng vo.',
    'Điềm đạm – khách quan': 'điềm đạm, khách quan, nêu cả hai phía, không dùng từ cảm xúc mạnh.',
    'Hài hước nhẹ – dí dỏm': 'dí dỏm nhẹ nhàng (1–2 câu ví von vui), nhưng số liệu và nhận định vẫn nghiêm túc.',
    'Truyền cảm hứng – tích cực': 'tích cực, truyền cảm hứng về kỷ luật và tầm nhìn dài hạn, không hô hào mua.',
    'Viral – câu mở cực hút (không giật tít sai)': 'tối ưu lan truyền: câu mở cực hút (nghịch lý / con số sốc / câu hỏi), nhịp nhanh, nhiều xuống dòng, kết bằng câu hỏi gây tranh luận – tuyệt đối không bịa, không giật tít sai.',
    'Cảnh báo rủi ro – thận trọng': 'thận trọng: nhấn mạnh rủi ro, kịch bản xấu, điều kiện cần theo dõi và quản trị vốn.',
    'Giải thích cho người mới': 'viết cho người mới đầu tư: giải thích mọi thuật ngữ bằng ví dụ đời thường, không dùng biệt ngữ.',
}

KIEU_Y_RIENG = ['Mình đang làm gì: "Mình đang cầm / chốt bớt / chưa vào vì…"', 'Mốc mình canh: "Mình canh vùng…, thủng … thì…"',
                'Ngược số đông: "Ai cũng nói…, nhưng mình thấy…"', 'Kinh nghiệm: "Lần trước gặp kiểu này năm…, kết quả…"',
                'Điều người khác bỏ qua: "Chỗ đáng lo thật ra là…"', 'Lời khuyên: "Ai đang kẹt… thì nên…", "Người mới đừng…"']

def chen_y_rieng_tay(chu, y):
    """Khong co AI: chen doan 'Theo minh: …' truoc cac dong nguon / luu y / hashtag o cuoi bai."""
    y = y.strip().rstrip('.') + '.'
    if not re.match(r'(?i)(theo mình|mình|tôi|em)\b', y): y = 'Theo mình: ' + y[0].lower() + y[1:]
    doan = chu.strip().split('\n\n'); i = len(doan)
    while i > 1 and re.match(r'^\s*(🔗|⚠|#|Thông tin tham khảo|Nguồn)', doan[i - 1]): i -= 1
    return '\n\n'.join(doan[:i] + ['💬 ' + y] + doan[i:])

def long_y_rieng(chu, y, key, log=print):
    """Gemini long Y RIENG cua chu trang vao bai: giu nguyen y, so lieu, bo cuc; chi viet cho muot. Loi AI -> chen tay."""
    if not (key or '').strip(): return chen_y_rieng_tay(chu, y), False
    p = f"""Bài đăng dưới đây cần thêm Ý RIÊNG của chủ trang. Ý riêng (chủ trang tự gõ, có thể còn thô):
«{y}»

YÊU CẦU:
- Lồng ý riêng này vào bài thành 1 đoạn "góc nhìn của mình" (xưng "mình"), đặt ở chỗ hợp lý nhất (thường trước phần kết / câu hỏi / lưu ý / hashtag).
- GIỮ ĐÚNG Ý, đúng mọi con số, mốc giá, mã cổ phiếu trong ý riêng – chỉ sửa câu chữ cho mượt, KHÔNG thêm nhận định mới, KHÔNG đổi quan điểm.
- Nếu bài đã có đoạn "góc nhìn / theo mình" do AI đoán → THAY bằng ý riêng này (bỏ phần đoán trái ý).
- Giữ nguyên phần còn lại của bài: bố cục, xuống dòng, tiêu đề, số liệu, nguồn, hashtag. Không markdown.

BÀI:
{chu}

Trả về JSON: {{"baiviet": "toàn bộ bài sau khi lồng ý riêng"}}"""
    try:
        kq = goi_claude(p, key, 2500, schema={'type': 'OBJECT', 'properties': {'baiviet': {'type': 'STRING'}}, 'required': ['baiviet']}, nhe=True)
        bv = (kq or {}).get('baiviet', '') if isinstance(kq, dict) else ''
        so = lambda t: set(re.findall(r'\d+(?:[.,]\d+)?', t))
        if bv.strip() and so(y) <= so(bv): return lam_dep_bai(bv), True
        log('  Gemini lồng chưa giữ đủ số liệu của mày → chèn nguyên văn')
    except Exception as e: log(f'  Gemini lỗi ({str(e)[:80]}) → chèn nguyên văn ý riêng')
    return chen_y_rieng_tay(chu, y), False

def viet_bai_mxh(b, chu, noi, do_dai, key, log=print, bieu_tuong='Vừa phải', hashtag=True, luu_y=True, them_yc='', phong=''):
    """Buoc cuoi: bien ban phan tich thanh bai dang MXH – moi noi dang 1 khuon rieng."""
    k = KHUON_MXH.get(noi, KHUON_MXH['Facebook cá nhân'])
    tu, den = DO_DAI_MXH.get(do_dai, (200, 300)); tu, den = max(60, int(tu * k['he_so'])), max(90, int(den * k['he_so']))
    nguon = ''
    if b:
        nguon = f"Tiêu đề gốc: {b.get('tieude', '')}\nNguồn: {b.get('nguon', '')}\nTóm tắt gốc: {rut(b.get('sapo', ''), 400)}\nTrích đoạn gốc:\n" + rut('\n'.join(b.get('doan') or []), 3500)
    bt = {'Không dùng': 'KHÔNG dùng emoji/biểu tượng (trừ biểu tượng đã có sẵn trong nhãn bố cục).', 'Ít': 'Dùng rất ít biểu tượng (tối đa 3).',
          'Vừa phải': 'Biểu tượng vừa phải (4–7) làm điểm nhấn đầu dòng, không chèn giữa câu.'}.get(bieu_tuong, '')
    tag = f'Dòng cuối: {k["tag"]}, viết liền không dấu.' if hashtag and k['tag'] else 'TUYỆT ĐỐI KHÔNG dùng hashtag.'
    prompt = f"""Bạn là biên tập viên nội dung tài chính – chứng khoán viết cho mạng xã hội Việt Nam.
NHIỆM VỤ: Viết lại BẢN PHÂN TÍCH bên dưới thành bài đăng cho: {noi}.
{k['khung'].replace('{ngay}', dt.datetime.now().strftime('%d/%m'))}

ĐỘ DÀI BẮT BUỘC: {tu}–{den} từ (không tính hashtag). Viết dài hơn {den} từ là SAI – cắt bớt ý phụ.
{'Cuối bài thêm 1 dòng: "Thông tin tham khảo, không phải khuyến nghị đầu tư."' if luu_y else ''}
{tag}

QUY TẮC CHUNG:
- {bt}
- Mỗi phần cách nhau 1 dòng trống. KHÔNG markdown (không **, không #tiêu đề).
- Giữ ĐÚNG số liệu, tên, mã cổ phiếu; không bịa. Câu ngắn, dễ hiểu, giải thích nhanh thuật ngữ khó.
- Phải có ý/nhận định riêng, không chép lại câu của bản phân tích.
{(VAN_PHONG + chr(10) + '- PHONG CÁCH BÀI NÀY (bắt buộc theo): ' + _PHONG_MXH_TA[phong]) if phong in _PHONG_MXH_TA else van_phong('Bài đăng FB / Zalo')}
{('YÊU CẦU THÊM CỦA CHỦ TRANG: ' + them_yc) if them_yc else ''}
{('Ý RIÊNG CỦA CHỦ TRANG (BẮT BUỘC làm phần góc nhìn riêng – giữ đúng ý, đúng số, chỉ viết cho mượt, không thêm nhận định trái ý): ' + b['y_rieng']) if b and b.get('y_rieng') else ''}

BẢN PHÂN TÍCH:
{rut(chu, 6000)}

{nguon}

Trả về JSON: {{"baiviet": "toàn bộ bài đăng, xuống dòng bằng \\n"}}"""
    SCH = {'type': 'OBJECT', 'properties': {'baiviet': {'type': 'STRING'}}, 'required': ['baiviet']}
    t0 = time.time()
    kq = goi_claude(prompt, key, 2500, schema=SCH)
    bv = (kq or {}).get('baiviet', '') if isinstance(kq, dict) else ''
    if not bv.strip(): raise RuntimeError('AI trả về bài trống – bấm viết lại')
    so = len(re.sub(r'#\S+', '', bv).split())
    if so > den * 1.3:   # dai qua -> nho rut gon 1 lan
        log(f'  bài {so} từ, dài hơn {den} từ → nhờ rút gọn…')
        try:
            k2 = goi_claude(f'Rút gọn bài đăng sau còn {tu}–{den} từ, GIỮ NGUYÊN bố cục, nhãn, xuống dòng, số liệu và hashtag; bỏ ý phụ.\n\n{bv}\n\nTrả về JSON: {{"baiviet": "..."}}', key, 1500, schema=SCH)
            if isinstance(k2, dict) and k2.get('baiviet', '').strip(): bv = k2['baiviet']
        except Exception as e: log(f'  rút gọn lỗi ({str(e)[:60]}) – giữ bản dài')
    if not (hashtag and k['tag']): bv = re.sub(r'(?m)^\s*(#\S+\s*)+$', '', bv).strip()   # Zalo: bo hashtag neu AI van chen
    _so_tu = len(re.sub(r'#\S+', '', bv).split())
    log(f"📝 {_AI_CUOI.get('model', 'AI')} viết bài đăng {noi}: {_so_tu} từ, {round(time.time() - t0)} giây")
    return bv

MUC_PHONG_CACH = ['Ngắn gọn', 'Phân tích nhanh', 'Phân tích chuyên sâu', 'Bài đăng FB / Zalo', 'Tự viết → Video']
MAU_PHONG_CACH = {
    'Giọng văn': ['nói thẳng, rõ quan điểm', 'điềm đạm, khách quan', 'gần gũi như nói chuyện với bạn bè', 'chuyên gia, chặt chẽ số liệu',
                  'hài hước nhẹ, dí dỏm vừa phải', 'truyền cảm hứng, tích cực'],
    'Trường phái đầu tư': ['đầu tư giá trị (định giá P/E, P/B, biên an toàn)', 'đầu tư tăng trưởng (doanh thu, lợi nhuận tăng)',
                           'phân tích kỹ thuật (xu hướng, vùng hỗ trợ/kháng cự, thanh khoản)', 'vĩ mô từ trên xuống (lãi suất, tỷ giá, dòng tiền)',
                           'lướt sóng ngắn hạn, quan tâm dòng tiền', 'nắm giữ dài hạn, tích sản'],
    'Thói quen khi viết': ['luôn nêu cả rủi ro, không hô hào', 'hay so sánh với giai đoạn lịch sử tương tự', 'nêu vùng giá / mốc cần theo dõi',
                           'liên hệ mã cổ phiếu Việt Nam cụ thể', 'dùng ví dụ đời thường dễ hiểu', 'kết bằng câu hỏi gợi mở',
                           'giải thích thuật ngữ cho người mới', 'nhấn mạnh quản trị vốn, kỷ luật cắt lỗ'],
    'Xưng hô': ['xưng "mình"', 'xưng "tôi"', 'xưng "em", gọi người đọc là "anh chị"', 'không xưng hô'],
}

def van_phong(muc=None):
    ap = PHONG_CACH.get('ap')
    if muc and ap is not None and muc not in ap: return VAN_PHONG   # muc nay khong ap phong cach rieng
    pc = (PHONG_CACH.get('txt') or '').strip()
    return VAN_PHONG + (f'\n- PHONG CÁCH RIÊNG CỦA CHỦ TRANG (viết đúng giọng này): {pc}' if pc else '')   # Gemini tra cuu them tren Google truoc khi viet phan tich chuyen sau (bat o tab Cai dat)

def gemini_tra_cuu(cau_hoi, key, log=print):
    """Gemini + Google Search (grounding): lay boi canh moi nhat (gia, so lieu nganh, phan ung thi truong). Tra ve (van_ban, nguon[]).
    Dung ban Flash (khong dung Lite – Lite tra cuu kem); model loi / het luot -> thu model ke tiep va BAO RO ly do."""
    ds_m = [x for x in _gemini_models(key) if 'lite' not in x][:2] or _gemini_models(key)[:2]
    for m in ds_m:
        try:
            t0 = time.time(); _AI_CUOI.update(dang=f'{m} (tra cứu Google)', bd=t0)
            log(f'  🔎 Gửi {m} + Google Search…')
            gc = {'temperature': 0.2, 'maxOutputTokens': 1500, 'thinkingConfig': _nghi_it(m)}
            goi = lambda: requests.post(f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent', headers={'x-goog-api-key': key}, timeout=(10, 60),
                                        json={'contents': [{'parts': [{'text': cau_hoi}]}], 'tools': [{'google_search': {}}], 'generationConfig': gc})
            r = _goi_co_nhip(goi, m, log)
            if r.status_code == 400 and 'thinking' in r.text.lower():
                gc.pop('thinkingConfig', None); r = _goi_co_nhip(goi, m, log)
            if r.status_code in (404, 429, 500, 503):
                log(f'  ✗ {m} tra cứu: ' + {404: 'model không còn', 429: 'HẾT LƯỢT tra cứu Google (khóa miễn phí giới hạn lượt/ngày)',
                                            500: 'Google lỗi', 503: 'Google quá tải'}[r.status_code] + ' → thử model khác'); continue
            if r.status_code >= 300: raise RuntimeError(r.text[:150])
            c = (r.json().get('candidates') or [{}])[0]
            txt = ''.join(p.get('text', '') for p in c.get('content', {}).get('parts', []))
            nguon = [(x.get('web') or {}).get('title', '') for x in (c.get('groundingMetadata') or {}).get('groundingChunks', [])]
            _AI_CUOI.update(dang='', tra_cuu=f'{m} · {time.time() - t0:.0f}s · {len([n for n in nguon if n])} nguồn')
            log(f'  ✓ {m} tra cứu xong sau {time.time() - t0:.0f}s – {len([n for n in nguon if n])} nguồn web' + ('' if txt.strip() else ' (không có nội dung)'))
            return txt.strip(), [n for n in nguon if n][:6]
        except Exception as e: log(f'  ✗ tra cứu {m} lỗi: {str(e)[:80]}')
    _AI_CUOI['dang'] = ''
    log('  ⚠ Không tra cứu được Google lần này – bài vẫn viết, chỉ dựa trên tài liệu gốc.')
    return '', []

def _lay_doan(tt):
    """Gemini doi khi tra ve ten khoa khac / 1 chuoi -> chuan hoa thanh danh sach doan van."""
    for k in ('doan', 'bai', 'noi_dung', 'paragraphs', 'van', 'body'):
        v = tt.get(k)
        if isinstance(v, str) and v.strip(): v = [x for x in re.split(r'\n\s*\n', v) if x.strip()]
        if isinstance(v, list) and v: return [str(d).strip() for d in v if str(d).strip()]
    return []

def tom_tat_sau_ai(b, key, log=print):
    """PHAN TICH CHUYEN SAU: (1) tuy chon Gemini tra cuu boi canh moi tren Google, (2) viet bai van lien mach theo khung chuyen gia."""
    noi_dung = rut(b['sapo'] + '\n' + '\n'.join(b['doan']), 12000)
    them = ''
    co_tc = TRA_CUU.get('bat') and not key.strip().startswith('sk-ant')
    if co_tc:
        log('🔬 Chuyên sâu – bước 1/3: Gemini tra cứu thêm bối cảnh trên Google…')
        txt, nguon = gemini_tra_cuu(f"""Tra cứu NGẮN GỌN (tối đa 180 từ, tiếng Việt, gạch ý) bối cảnh mới nhất liên quan tin sau để viết phân tích chứng khoán:
"{b['tieude']}". Cần: diễn biến giá cổ phiếu/chỉ số liên quan gần đây, số liệu ngành/vĩ mô liên quan, phản ứng thị trường, sự kiện sắp tới.
Chỉ nêu thông tin có nguồn, ghi rõ thời điểm; không suy đoán.""", key, log)
        if txt:
            them = f'\n\nTHÔNG TIN TRA CỨU THÊM (Google, dùng để bổ sung bối cảnh – chỉ dùng điều khớp với bài):\n{rut(txt, 2500)}'
            log('✓ Đã tra cứu thêm' + (': ' + ', '.join(nguon[:3]) if nguon else ''))
    dai = len(b['sapo']) + sum(len(x) for x in b['doan'])
    if dai > 6000: do_dai, so_tu = '7-9', '550-750'        # bao cao phan tich / tai lieu dai -> bai day du
    elif dai > 2500: do_dai, so_tu = '6-7', '400-550'
    else: do_dai, so_tu = '5-6', '300-420'
    prompt = f"""Bạn là chuyên viên phân tích chứng khoán Việt Nam nhiều năm kinh nghiệm, viết bài Facebook cá nhân PHÂN TÍCH CHUYÊN SÂU cho nhà đầu tư cá nhân.
TÀI LIỆU: {b['tieude']}  (nguồn: {b['nguon']})
{noi_dung}{them}

CÁCH PHÂN TÍCH (làm trong đầu, chỉ viết ra kết quả):
1. Tin này THỰC SỰ nói gì? Điều gì mới / bất ngờ so với kỳ vọng thị trường?
2. Con số then chốt: đặt trong so sánh (cùng kỳ, quý trước, kế hoạch, trung bình ngành) để người đọc thấy lớn hay nhỏ.
3. Vì sao xảy ra (nguyên nhân gốc), và chuỗi tác động: doanh nghiệp/ngành → dòng tiền → cổ phiếu/nhóm ngành ở Việt Nam
   (ngân hàng, chứng khoán, BĐS, thép, dầu khí, xuất khẩu…, nêu mã tiêu biểu nếu liên quan rõ ràng).
4. Hai mặt: điểm tích cực và rủi ro/điểm cần nghi ngờ. Nêu 2 kịch bản ngắn nếu hợp lý.
5. Mốc/chỉ báo cần theo dõi tiếp (ngày họp, số liệu sắp công bố, ngưỡng giá/chỉ số).

CÁCH VIẾT:
{van_phong('Phân tích chuyên sâu')}
- Đoạn 1 = hook + điểm quan trọng nhất. Các đoạn giữa, MỖI ĐOẠN 1 KHÍA CẠNH: kết quả/con số có so sánh → động lực tăng trưởng (vì sao) → chất lượng/rủi ro (nợ xấu, dòng tiền, đòn bẩy…)
  → định giá / kỳ vọng thị trường (nếu tài liệu có) → tác động tới ngành, cổ phiếu VN → góc nhìn riêng. Đoạn cuối: điều rút ra + mốc cần theo dõi + câu hỏi khơi bình luận.
- {do_dai} đoạn văn LIỀN MẠCH, mỗi đoạn 2-4 câu, KHÔNG gạch đầu dòng, KHÔNG tiêu đề mục; tổng {so_tu} từ.
- Dùng ĐÚNG số liệu trong tài liệu; không bịa số; điều chưa chắc thì nói "cần theo dõi thêm". Không khuyến nghị mua/bán cụ thể, không hứa lợi nhuận.
Trả về ĐÚNG JSON (khóa "doan" BẮT BUỘC là danh sách các đoạn văn):
{{"tieude_anh": "tiêu đề ngắn cho ảnh, tối đa 14 từ", "mo_dau": "1 câu mở đầu gây chú ý, có 1 emoji",
"doan": ["đoạn 1", "đoạn 2", "đoạn 3", "đoạn 4", "đoạn 5"], "cau_dat": "1 câu đắt nhất, đáng chia sẻ (tối đa 20 từ)",
"y": ["3 ý ngắn quan trọng nhất để in lên ảnh, mỗi ý tối đa 18 từ, có số liệu"], "tacdong": "Tích cực|Tiêu cực|Trung tính", "ma": ["mã cổ phiếu liên quan nếu có"]}}"""
    SCHEMA = {'type': 'OBJECT', 'properties': {
        'tieude_anh': {'type': 'STRING'}, 'mo_dau': {'type': 'STRING'},
        'doan': {'type': 'ARRAY', 'items': {'type': 'STRING'}}, 'cau_dat': {'type': 'STRING'},
        'y': {'type': 'ARRAY', 'items': {'type': 'STRING'}}, 'tacdong': {'type': 'STRING'}, 'ma': {'type': 'ARRAY', 'items': {'type': 'STRING'}}},
        'required': ['tieude_anh', 'mo_dau', 'doan', 'y']}
    buoc = 3 if co_tc else 2; bd = 2 if co_tc else 1
    log(f'🔬 Chuyên sâu – bước {bd}/{buoc}: viết bài {so_tu} từ ({do_dai} đoạn) bằng model MẠNH NHẤT khóa dùng được (Pro nếu có, không thì Flash mới nhất), suy nghĩ kỹ…')
    tt = goi_claude(prompt, key, 5000, schema=SCHEMA, manh=True)
    doan = _lay_doan(tt)
    if len(doan) < 4:   # Gemini tra sai khuon / qua ngan -> hoi lai 1 lan, nhac ro
        log('  Gemini trả thiếu đoạn văn – yêu cầu viết lại…')
        tt = goi_claude(prompt + f'\n\nLƯU Ý: lần trước thiếu khóa "doan". Bắt buộc trả "doan" là danh sách {do_dai} đoạn văn.', key, 5000, schema=SCHEMA, manh=True)
        doan = _lay_doan(tt)
    # ---- TU SOAT SO LIEU (nhu bien tap vien truong): so nao khong co trong tai lieu goc / tra cuu -> nho AI sua 1 lan ----
    fn = KIEM_SO.get('fn')
    if fn and len(doan) >= 4:
        goc_ss = '\n'.join([b.get('tieude', ''), b.get('sapo', ''), *b.get('doan', []), them])
        def so_sai(ds_doan): return list(dict.fromkeys(t for _, _, t, k in fn('\n'.join(ds_doan + list(tt.get('y') or [])), goc_ss) if not k))
        sai = so_sai(doan)
        log(f'🔬 Chuyên sâu – bước {buoc}/{buoc}: tự soát số liệu → ' + (f'{len(sai)} số KHÔNG có trong tài liệu: {", ".join(sai[:8])}' + (' → nhờ AI sửa (bản nhanh)' if len(sai) >= 3 else ' → ít, để tô đỏ cho mình tự kiểm') if sai else 'mọi số đều khớp tài liệu ✓'))
        if len(sai) >= 3:
            try:
                tt2 = goi_claude(prompt + '\n\nBẢN NHÁP CỦA BẠN:\n' + json.dumps({'doan': doan, 'y': tt.get('y') or []}, ensure_ascii=False)
                                 + f'\n\nBIÊN TẬP VIÊN TRƯỞNG SOÁT: các số sau KHÔNG có trong tài liệu / tra cứu: {", ".join(sai[:15])}. '
                                   'Sửa lại bản nháp: số nào là phép tính đơn giản từ số trong tài liệu thì giữ và nói rõ "ước tính"; số không có căn cứ thì BỎ hoặc thay bằng số đúng trong tài liệu. '
                                   'Giữ nguyên lập luận, độ dài, văn phong. Trả JSON cùng khuôn.', key, 5000, schema=SCHEMA)   # sua nhanh: Flash suy nghi it
                d2 = _lay_doan(tt2)
                if len(d2) >= 4:
                    s2 = so_sai(d2)
                    if len(s2) < len(sai): tt, doan = tt2, d2; log(f'  ✓ Đã sửa: còn {len(s2)} số chưa khớp' + (f' ({", ".join(s2[:5])}) – tô đỏ ở tab Bài viết để mình kiểm' if s2 else ''))
                    else: log('  Bản sửa không tốt hơn → giữ bản đầu, số lệch sẽ tô đỏ ở tab Bài viết')
            except Exception as e: log(f'  tự soát lỗi ({rut(str(e), 80)}) → giữ bản đầu')
    if doan: tt['van'] = doan
    if tt.get('cau_dat') and not tt.get('nhandinh'): tt['nhandinh'] = str(tt['cau_dat']).strip()   # cau dat -> dong 💬 cuoi bai
    return tt

def tom_tat_claude(b, kieu, key):
    yeu_cau = ('3 ý chính, mỗi ý tối đa 25 từ' if kieu == 'Ngắn gọn' else
               '3 ý chính (tối đa 25 từ/ý) và 1-2 câu nhận định tác động tới thị trường/cổ phiếu liên quan')
    noi_dung = rut(b['sapo'] + '\n' + '\n'.join(b['doan']), 6000)
    prompt = f"""Bạn viết bài đăng Facebook cá nhân về chứng khoán bằng tiếng Việt, viết bằng lời của mình (không chép nguyên câu của bài báo).
{van_phong(kieu)}
Bài báo / tài liệu: {b['tieude']}\nNguồn: {b['nguon']}\n{noi_dung}

Yêu cầu: {yeu_cau}. Ý chính = điều QUAN TRỌNG NHẤT bài báo muốn nói (kết luận, con số then chốt, nguyên nhân, hệ quả),
mỗi ý đọc riêng vẫn hiểu, có số liệu cụ thể nếu bài có, KHÔNG nhắc lại tiêu đề, KHÔNG viết câu dẫn kiểu "bài viết so sánh…".
Không khuyến nghị mua/bán cụ thể. Trả về đúng JSON:
{{"tieude_anh": "tiêu đề ngắn cho ảnh, tối đa 14 từ", "y": ["ý 1","ý 2","ý 3"], "tacdong": "Tích cực|Tiêu cực|Trung tính",
"nhandinh": "câu nhận định (để trống nếu kiểu Ngắn gọn)", "ma": ["mã cổ phiếu liên quan nếu có"], "mo_dau": "1 câu mở đầu gây chú ý, có 1 emoji"}}"""
    return goi_claude(prompt, key, 900, nhe=True)   # Ngan gon / Phan tich nhanh: ban Gemini nhe cho nhanh

_GEM_MODEL = {}
_AI_CUOI = {}
KHOA_HIEN = {'key': ''}   # khoa AI dang dung (cap nhat tu luong giao dien) – de doc PDF kho bang Gemini   # lan goi AI gan nhat: model, so giay (de bao cho nguoi dung biet AI that su da viet)
_GEM_TG = {}         # khoa -> luc lay danh sach model
UU_TIEN_PRO = {'bat': False}   # True = Chuyen sau thu Gemini Pro truoc (cham, khoa mien phi it luot); False = Flash moi nhat (nhanh hon nhieu)
_BO_QUA_MODEL = {}   # model -> luc bi tu choi (Pro khong mien phi / het luot ngay) -> khong thu lai trong 6 gio, do ton 1 luot goi

def _gemini_models(key):
    """Lay danh sach model Gemini dung duoc (uu tien Flash moi nhat – mien phi)."""
    if key in _GEM_MODEL and time.time() - _GEM_TG.get(key, 0) < 12 * 3600: return _GEM_MODEL[key]   # 12 gio hoi Google lai 1 lan -> co model moi la tu dung
    ds = []
    try:
        r = requests.get('https://generativelanguage.googleapis.com/v1beta/models', params={'pageSize': 200}, headers={'x-goog-api-key': key}, timeout=(10, 20))
        r.raise_for_status()
        for m in r.json().get('models', []):
            ten = m.get('name', '').split('/')[-1]
            if 'generateContent' not in m.get('supportedGenerationMethods', []): continue
            if not re.search(r'gemini', ten) or re.search(r'image|tts|audio|live|embed|vision|thinking-exp|learnlm|robotics|computer|customtools|nano', ten): continue
            ds.append(ten)
    except Exception: pass
    def ban(t):
        so = [float(x) for x in re.findall(r'gemini-(\d+(?:\.\d+)?)', t)] or [0]
        return so[0]
    def hang(t):   # flash truoc pro (pro mien phi rat it luot); phien ban cao truoc; ban on dinh truoc preview
        return (0 if 'flash' in t and 'lite' not in t else 1 if 'lite' in t else 2, 'preview' in t or 'exp' in t, -ban(t))
    if not ds:   # mang chap chon -> khong nho, lan sau hoi lai (dong 2.5 da ngung 16/10/2026 -> dung ten 'latest')
        return ['gemini-flash-latest', 'gemini-flash-lite-latest']
    ds = sorted(set(ds), key=hang)
    cu = (_GEM_MODEL.get(key) or [''])[0]; _GEM_TG[key] = time.time()
    _GEM_MODEL[key] = [x for x in ds if 'pro' not in x][:4] or ds[:4]
    _GEM_MODEL[key + '|nhe'] = list(dict.fromkeys([t for t in ds if 'lite' in t][:2] + ds[:3]))   # ban nhe (flash-lite) truoc: tra loi nhanh, nhieu luot hon
    # ban MANH (Phan tich chuyen sau): Pro moi nhat (neu khoa duoc dung) -> Flash moi nhat. Pro het luot / khong mien phi -> tu xuong Flash.
    pro = sorted([t for t in ds if '-pro' in t], key=lambda t: (-ban(t), 'preview' in t or 'exp' in t))[:2]   # Pro moi nhat truoc (ke ca preview)
    _GEM_MODEL[key + '|manh'] = list(dict.fromkeys(pro + [x for x in ds if 'flash' in x and 'lite' not in x][:3]))
    if cu and cu != _GEM_MODEL[key][0]: print(f'Gemini có model mới: {_GEM_MODEL[key][0]} (thay {cu})')
    return _GEM_MODEL[key]

def _gemini_models_nhe(key):
    _gemini_models(key)
    return _GEM_MODEL.get(key + '|nhe') or ['gemini-flash-lite-latest', 'gemini-flash-latest']

def _gemini_models_manh(key):
    _gemini_models(key)
    ds = [m for m in (_GEM_MODEL.get(key + '|manh') or ['gemini-pro-latest', 'gemini-flash-latest']) if time.time() - _BO_QUA_MODEL.get(m, 0) > 6 * 3600]
    if not UU_TIEN_PRO.get('bat'): ds = [m for m in ds if '-pro' not in m]   # mac dinh bo Pro: cho 60-150s/lan, hay het luot
    return ds or ['gemini-flash-latest']

def _nghi_it(m, sau=False):
    """Muc 'suy nghi' cua Gemini. Bai thuong: suy nghi it cho nhanh. Chuyen sau: suy nghi KY (lap luan, doi chieu so lieu tot hon)."""
    if sau:
        if re.search(r'gemini-2\.', m): return {'thinkingBudget': 6144 if '-pro' in m else 2048}
        return {'thinkingLevel': 'high' if '-pro' in m else 'medium'}
    if 'lite' in m: return {'thinkingBudget': 0} if '2.' in m else {'thinkingLevel': 'minimal'}
    if re.search(r'gemini-2\.', m): return {'thinkingBudget': 512}
    return {'thinkingLevel': 'low'}

def _goi_co_nhip(fn, m, log):
    """Chay 1 lenh goi Gemini, moi 15 giay bao 'van dang viet' de biet tool khong treo."""
    xong = threading.Event(); bd = time.time()
    def nhip():
        while not xong.wait(15): log(f'  … {m} vẫn đang viết ({time.time() - bd:.0f}s)')
    if log: threading.Thread(target=nhip, daemon=True).start()
    try: return fn()
    finally: xong.set()

def goi_gemini(prompt, key, max_tokens=1200, schema=None, nhe=False, log=None, manh=False):
    loi = []; bat_dau = time.time(); log = log or _AI_CUOI.get('log')
    ds_m = _gemini_models_manh(key) if manh else _gemini_models_nhe(key) if nhe else ([x for x in _gemini_models(key) if 'lite' not in x] or _gemini_models(key))   # ban thuong: KHONG dung flash-lite
    TONG = 260 if manh else 120 if nhe else 180
    for m in ds_m:
        con = TONG - (time.time() - bat_dau)
        if con < 25: loi.append(f'quá {TONG} giây'); break      # khong de tool cho mai
        try:
            gc = {'maxOutputTokens': max(2048, max_tokens * 2), 'temperature': 0.5, 'responseMimeType': 'application/json',
                  'thinkingConfig': _nghi_it(m, manh)}
            if manh: gc['temperature'] = 0.4; gc['maxOutputTokens'] = max(gc['maxOutputTokens'], 12000)   # suy nghi ton token -> chua du cho
            if schema: gc['responseSchema'] = schema          # ep Gemini tra dung khuon (co du cac doan van)
            han = min((150 if '-pro' in m else 120) if manh else 75 if nhe else 90, con)   # treo qua han -> chuyen model khac ngay, khong cho lau
            goi = lambda: requests.post(f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent', headers={'x-goog-api-key': key}, timeout=(10, han),
                                        json={'contents': [{'parts': [{'text': prompt}]}], 'generationConfig': gc})
            _AI_CUOI.update(dang=m, bd=time.time(), nhe=nhe)       # giao dien doc de hien "🤖 <model> dang viet … giay"
            if log: log(f'  🤖 Gửi Gemini {m}' + (' (bản nhẹ – nhanh)' if 'lite' in m else ' (suy nghĩ kỹ – chuyên sâu, 30–120 giây)' if manh else '') + '…')
            r = _goi_co_nhip(goi, m, log)
            if r.status_code == 400 and 'thinking' in r.text.lower():   # model khong nhan kieu gioi han suy nghi nay -> bo
                gc.pop('thinkingConfig', None); r = _goi_co_nhip(goi, m, log)
            if r.status_code == 400 and schema:   # model khong ho tro schema -> goi lai khong schema
                gc.pop('responseSchema', None); r = _goi_co_nhip(goi, m, log)
            if manh and '-pro' in m and (r.status_code in (403, 429) or (r.status_code == 400 and 'free' in r.text.lower())):
                _BO_QUA_MODEL[m] = time.time()
                if log: log(f'  {m} (Pro) không dùng được với khóa miễn phí / hết lượt → dùng Flash mạnh nhất')
                loi.append(f'{m}: Pro không có lượt'); continue
            if r.status_code == 429:   # het luot / qua nhanh: cho theo goi y cua Google (<=40s) roi thu lai 1 lan
                cho = re.search(r'"retryDelay":\s*"(\d+)', r.text); cho = int(cho.group(1)) if cho else 20
                if cho <= 20 and time.time() - bat_dau + cho < 120 and not re.search(r'PerDay', r.text):
                    if log: log(f'  {m} báo quá nhanh – chờ {cho}s rồi thử lại')
                    time.sleep(cho + 1); r = _goi_co_nhip(goi, m, log)
            if r.status_code == 503 and time.time() - bat_dau < TONG - 60:
                if log: log(f'  {m} đang quá tải – thử lại sau 4s')
                time.sleep(4); r = _goi_co_nhip(goi, m, log)
            if r.status_code in (400, 401, 403) and re.search(r'API_KEY_INVALID|API key not valid|PERMISSION_DENIED|expired', r.text):
                raise RuntimeError('KHÓA GEMINI SAI / HẾT HẠN / BỊ KHÓA – vào aistudio.google.com/apikey tạo khóa mới rồi dán vào ⚙ Cài đặt. (' + r.text[:150] + ')')
            if r.status_code in (401, 403): raise RuntimeError(f'khóa Gemini bị từ chối ({r.status_code}): ' + r.text[:200])
            if r.status_code == 429:
                ngay = re.search(r'PerDay|per day|daily', r.text, re.I)
                loi.append(f'{m}: HẾT LƯỢT {"TRONG NGÀY" if ngay else "(quá nhiều lần/phút)"}'); continue
            if r.status_code in (404, 500, 503): loi.append(f'{m}: {r.status_code}' + (' (model không còn)' if r.status_code == 404 else ' (Google đang quá tải)')); continue
            r.raise_for_status()
            t = ''.join(p.get('text', '') for c in r.json().get('candidates', []) for p in c.get('content', {}).get('parts', []))
            kq = json.loads(t[t.find('{'): t.rfind('}') + 1])
            k_ = key + '|manh' if manh else key + '|nhe' if nhe else key
            if k_ in _GEM_MODEL: _GEM_MODEL[k_] = [m] + [x for x in _GEM_MODEL[k_] if x != m]   # nho model chay duoc (rieng ban nhe / ban manh)
            _AI_CUOI.update(model=m, giay=round(time.time() - bat_dau), token=(r.json().get('usageMetadata') or {}).get('candidatesTokenCount'), dang='', so_lan=_AI_CUOI.get('so_lan', 0) + 1)
            if log: log(f'  ✓ {m} trả lời sau {_AI_CUOI["giay"]} giây' + (f' ({_AI_CUOI["token"]} token)' if _AI_CUOI.get('token') else ''))
            return kq
        except RuntimeError: _AI_CUOI['dang'] = ''; raise
        except Exception as e: loi.append(f'{m}: ' + ('Gemini trả lời quá chậm (hết giờ chờ)' if 'timed out' in str(e).lower() else str(e)[:80]))
    _AI_CUOI['dang'] = ''
    goi_y = ''
    if loi and all('HẾT LƯỢT' in x for x in loi):
        goi_y = ' → Khóa Gemini miễn phí đã HẾT LƯỢT' + (' hôm nay (reset khoảng 14h–15h giờ VN)' if any('NGÀY' in x for x in loi) else ' tạm thời, chờ 1–2 phút rồi bấm ⚡ Viết lại') + '. Có thể tạo thêm khóa ở tài khoản Google khác.'
    elif loi and all('503' in x or '500' in x for x in loi): goi_y = ' → Google đang quá tải, chờ vài phút rồi bấm ⚡ Viết lại.'
    _AI_CUOI['loi'] = 'Gemini lỗi – ' + ' | '.join(loi) + goi_y
    raise RuntimeError(_AI_CUOI['loi'])

def goi_claude(prompt, key, max_tokens=1200, model='claude-haiku-5-5', schema=None, nhe=False, manh=False):
    """Goi AI tra ve JSON. Khoa Claude bat dau 'sk-ant'; con lai (AIza... kieu cu, AQ.... kieu moi cua Google) = Gemini.
    nhe=True: viec ngan (Ngan gon / Phan tich nhanh) -> dung ban Gemini nhe, nhanh."""
    key = (key or '').strip()
    if not key.startswith('sk-ant'): return goi_gemini(prompt, key, max_tokens, schema, nhe, manh=manh)
    r = requests.post('https://api.anthropic.com/v1/messages', timeout=90,
                      headers={'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'},
                      json={'model': model, 'max_tokens': max_tokens, 'messages': [{'role': 'user', 'content': prompt}]})
    r.raise_for_status()
    t = ''.join(c.get('text', '') for c in r.json().get('content', []))
    return json.loads(t[t.find('{'): t.rfind('}') + 1])

def viet_bai(b, kieu, key='', log=None):
    tt = None; log = log or print; loi_ai = ''
    _AI_CUOI['log'] = log   # de goi_gemini bao 'van dang viet …s' moi 15 giay
    if key:
        ai = 'Claude' if key.strip().startswith('sk-ant') else 'Gemini'
        log(f'🤖 Đang nhờ {ai} viết ({kieu}) – thường 10–40 giây…')
        try:
            tt = tom_tat_sau_ai(b, key, log) if kieu == 'Phân tích chuyên sâu' else tom_tat_claude(b, kieu, key)
            if not tt or not (tt.get('y') or tt.get('muc') or tt.get('van')): raise RuntimeError('AI trả về rỗng')
            noi = ' '.join(tt.get('van') or []) or ' '.join(tt.get('y') or [])
            ct = f" bằng {_AI_CUOI.get('model', '?')} trong {_AI_CUOI.get('giay', '?')} giây" if ai == 'Gemini' else ''
            log(f'🤖 {ai} đã viết bài ({kieu}){ct} – {len(noi.split())} chữ' + (f", {len(tt['van'])} đoạn văn" if tt.get('van') else ''))
            tt['ai'] = f"{ai} {_AI_CUOI.get('model', '')}".strip()
            tt['kieu_viet'] = kieu + ('' if kieu != 'Phân tích chuyên sâu' or tt.get('van') else ' – Gemini trả thiếu đoạn văn')
        except Exception as e: tt = None; loi_ai = rut(str(e), 300); log(f'✗ {ai} lỗi → dùng tóm tắt tự động: {loi_ai}')
    else: loi_ai = 'chưa có khóa AI trong ⚙ Cài đặt'; log('⚠ Chưa có khóa AI → tool tự tóm (không có Gemini)')
    if tt is None:
        tt = tom_tat_quy_tac(b, kieu); tt['ai_loi'] = loi_ai
    md = tt.get('mo_dau') or b['tieude']
    L = [md if re.match(r'^[^\w\s"“(]', md) else '📌 ' + md, '']
    if tt.get('van'):   # phan tich chuyen sau: bai van lien mach
        for d in tt['van']: L += [d, '']
        L = L[:-1]
        tt['y_du'] = list(tt['van'])
        if tt.get('y_anh'): tt['y'] = tt['y_anh']        # anh chi in 3 y chinh
    elif tt.get('muc'):   # (kieu cu) tung muc co tieu de
        for m in tt['muc']:
            if not m.get('y'): continue
            L += [m.get('ten', ''), *[f"▸ {y}" for y in m['y']], '']
        L = L[:-1]
        tt['y_du'] = [y for m in tt['muc'] for y in (m.get('y') or [])]   # du y -> video doc het
        if tt.get('y_anh'): tt['y'] = tt['y_anh']        # anh chi in 3 y chinh
    else:
        L += [f"▸ {y}" for y in tt['y']]
    if tt.get('nhandinh'): L += ['', f"💬 Góc nhìn: {tt['nhandinh']}"]
    L += ['', f"🔗 Nguồn: {b['nguon']}" + ('' if b.get('la_file') else f" – {b['url']}") + (f"\n📷 Ảnh: {b['anh_nguon']}" if b.get('anh_nguon') else ''), '', f"⚠️ {MIEN_TRU}", '',
          ' '.join(['#chungkhoan', '#VNIndex'] + ['#' + m for m in tt.get('ma', [])[:4]])]
    return '\n'.join(L), tt

def y_tu_chu(chu):
    """Doc lai noi dung bai (co the da sua tay) -> (tieu de, cac y, nhan dinh). Video doc DUNG nhu nay."""
    tieu, ys, nd = '', [], ''
    for d in (chu or '').split('\n'):
        t = d.strip()
        if not t: continue
        if re.match(r'^(🔗|⚠|#)', t) or re.match(r'^Nguồn\s*:', t, re.I): continue          # nguon, mien tru, hashtag
        bo = re.sub(r'^[^\w"“(]+', '', t).strip()                                           # bo emoji / dau dong
        if not bo: continue
        if t.startswith('💬'): nd = re.sub(r'^(Góc nhìn|Tác động tới thị trường|Nhận định)\s*:\s*', '', bo, flags=re.I); continue
        if not tieu: tieu = bo; continue
        dau_dong = re.match(r'^\s*([▸•▪►\-–+*✓✔]|\d+[.)])\s*', t)
        tieu_de_muc = not dau_dong and len(bo) < 45 and not re.search(r'[.!?…:;,]$', bo)   # "📊 Số liệu chính"
        if tieu_de_muc: continue
        ys.append(re.sub(r'^\s*([▸•▪►\-–+*✓✔]|\d+[.)])\s*', '', t).strip())
    return tieu, ys, nd

# ======================= 3. VE ANH 4:5 =======================
NAVY, CARD, GOLD, WHITE, MUTED = (11, 24, 49), (28, 48, 86), (226, 176, 52), (245, 247, 250), (170, 182, 202)
MAU_TD = {'Tích cực': (46, 204, 113), 'Tiêu cực': (255, 92, 77), 'Trung tính': (240, 200, 80)}
FONTS = {'r': ['fonts/Inter-Regular.otf', 'C:/Windows/Fonts/segoeui.ttf', 'C:/Windows/Fonts/arial.ttf', '/usr/share/fonts/opentype/inter/Inter-Regular.otf'],
         'b': ['fonts/Inter-Bold.otf', 'C:/Windows/Fonts/segoeuib.ttf', 'C:/Windows/Fonts/arialbd.ttf', '/usr/share/fonts/opentype/inter/Inter-Bold.otf'],
         'x': ['fonts/Inter-ExtraBold.otf', 'C:/Windows/Fonts/seguibl.ttf', 'C:/Windows/Fonts/arialbd.ttf', '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf']}
_F = {}
def font(w, s):
    if (w, s) not in _F:
        for p in FONTS[w]:
            p2 = p if os.path.isabs(p) or ':' in p else os.path.join(HERE, p)
            if os.path.exists(p2): _F[(w, s)] = ImageFont.truetype(p2, s); break
        else: _F[(w, s)] = ImageFont.load_default()
    return _F[(w, s)]

def bo(d, text, f, w):
    out, cur = [], ''
    for t in str(text).split():
        n = (cur + ' ' + t).strip()
        if d.textlength(n, font=f) <= w: cur = n
        else: out.append(cur); cur = t
    return out + ([cur] if cur else [])

KIEU_NEN = ['Ảnh bài báo (phía trên)', 'Ảnh bài báo (phủ kín)', 'Ảnh của tao (thư mục, ngẫu nhiên)', 'Ảnh của tao (chọn 1 ảnh)', 'Nền vẽ sẵn (nến, đường giá, sóng, ánh sáng)', 'Pexels – ảnh/clip thật theo chủ đề (miễn phí)']
BANG_MAU = {   # nen tren, nen duoi, the, chu nhan
    'Xanh navy': ((11, 24, 49), (21, 38, 71), (28, 48, 86), (226, 176, 52)),
    'Đen sang': ((12, 12, 14), (30, 30, 34), (40, 40, 46), (212, 175, 55)),
    'Xanh lá': ((6, 40, 30), (12, 70, 52), (20, 84, 64), (250, 204, 21)),
    'Đỏ đô': ((60, 8, 16), (96, 16, 28), (110, 26, 38), (255, 214, 102)),
    'Tím than': ((26, 16, 56), (48, 30, 92), (58, 40, 110), (110, 231, 183)),
}

def _phu(a, W, Hh):   # cat anh phu kin khung W x Hh
    r = max(W / a.width, Hh / a.height); a = a.resize((int(a.width * r) + 1, int(a.height * r) + 1), Image.LANCZOS)
    x, y = (a.width - W) // 2, (a.height - Hh) // 2
    return a.crop((x, y, x + W, y + Hh))

def anh_bai_bao(b):
    """Tai anh dai dien cua bai bao 1 lan, luu file de ve lai khong phai tai nua."""
    if b.get('anh_file') and os.path.exists(b['anh_file']): return b['anh_file']
    if not b.get('anh'): return ''
    if os.path.isfile(b['anh']): return b['anh']          # anh lay tu file Word/PDF
    try:
        os.makedirs(ANH_DIR, exist_ok=True); p = os.path.join(ANH_DIR, 'nen_%d.jpg' % abs(hash(b['anh'])))
        Image.open(io.BytesIO(requests.get(b['anh'], headers={'User-Agent': UA}, timeout=15).content)).convert('RGB').save(p, quality=92)
        b['anh_file'] = p; return p
    except Exception: return ''

def nen_ve(W, Hh, mau, seed=None, kieu=None):
    from nen_dep import nen_tu_ve
    n1, n2, _, nh = BANG_MAU.get(mau, BANG_MAU['Xanh navy'])
    return nen_tu_ve(W, Hh, n1, n2, nh, kieu, seed)

def chon_nen(b, kieu, thu_muc='', anh_chon=''):
    """Tra ve (duong dan anh nen, kieu bo cuc 'tren'|'kin'|'')."""
    if kieu.startswith('Ảnh bài báo'):
        p = anh_bai_bao(b); return (p, 'tren' if 'phía trên' in kieu else 'kin') if p else ('', '')
    if kieu.startswith('Pexels'):
        import pexels
        try: p = pexels.anh_theo_tin(b)
        except Exception: p = ''
        return (p, 'kin') if p else ('', '')
    if kieu == 'Ảnh của tao (chọn 1 ảnh)' and anh_chon and os.path.exists(anh_chon): return anh_chon, 'kin'
    if kieu.startswith('Ảnh của tao') and thu_muc and os.path.isdir(thu_muc):
        ds = [os.path.join(thu_muc, f) for f in os.listdir(thu_muc) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
        if ds: return random.choice(ds), 'kin'
    return '', ''

BO_CUC = ['Thẻ tin (tiêu đề + 3 ý)', 'Chữ to giữa ảnh']

def anh_chu_to(b, tt, ten_trang, out, kieu_nen, mau, thu_muc, anh_chon, do_toi):
    """Kieu trang mau: anh phu kin, 1 cau chu trang to dam o giua, vien toi cho de doc."""
    W, Hh = 1080, 1350
    NEN1, NEN2, THE, NHAN = BANG_MAU.get(mau, BANG_MAU['Xanh navy'])
    nen, _ = chon_nen(b, kieu_nen if not kieu_nen.startswith('Nền') else '', thu_muc, anh_chon)
    if not nen and kieu_nen.startswith('Ảnh bài báo'): nen = anh_bai_bao(b)
    if nen:
        from cat_anh import cat
        im = cat(Image.open(nen).convert('RGB'), W, Hh, 0.22)
        im = Image.blend(im, Image.new('RGB', (W, Hh), (0, 0, 0)), max(0.15, min(0.8, do_toi / 100 - 0.3)))
    else:
        im = nen_ve(W, Hh, mau)
    cau = tt.get('mo_dau') or tt['tieude_anh']
    cau = re.sub(r'[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]', '', cau).strip()   # bo emoji (font khong ve duoc)
    d = ImageDraw.Draw(im)
    for co in (76, 68, 60, 54):
        f = font('x', co); ls = bo(d, cau, f, W - 140)
        if len(ls) <= 5: break
    ls = ls[:6]; lh = int(f.size * 1.25); y0 = (Hh - lh * len(ls)) // 2 - 20
    bong = Image.new('L', (W, Hh), 0); db = ImageDraw.Draw(bong)
    for j, ln in enumerate(ls): db.text((W // 2 + 4, y0 + j * lh + 6), ln, font=f, anchor='ma', fill=200)
    im.paste((0, 0, 0), (0, 0), bong.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(im)
    for j, ln in enumerate(ls):
        d.text((W // 2, y0 + j * lh), ln, font=f, anchor='ma', fill=WHITE, stroke_width=2, stroke_fill=(20, 20, 20))
    c = MAU_TD.get(tt.get('tacdong'), MAU_TD['Trung tính'])
    if ten_trang: d.text((W // 2, y0 - 70), ten_trang.upper(), font=font('b', 32), anchor='mm', fill=NHAN, stroke_width=2, stroke_fill=(0, 0, 0))
    d.rectangle([W // 2 - 60, y0 + lh * len(ls) + 30, W // 2 + 60, y0 + lh * len(ls) + 36], fill=c)
    pass
    im.save(out); return out

def bo_deu(d, text, f, w):
    """Xuong dong deu: khong de 1-2 chu le loi o dong cuoi (thu thu hep be ngang ma so dong khong doi)."""
    ls = bo(d, text, f, w)
    if len(ls) < 2: return ls
    lo, hi, tot = int(w * 0.8), w, ls
    while lo <= hi:
        m = (lo + hi) // 2; t = bo(d, text, f, m)
        if len(t) <= len(ls) and max(d.textlength(x, font=f) for x in t) <= m: tot, hi = t, m - 1
        else: lo = m + 1
    return tot

def _nen_mo(a, W, Hh, NEN1, do_toi):
    """Anh bai bao lam nen ca khung: mo nhieu + toi dan xuong duoi (khong con mang mau tron)."""
    m = _phu(a, W, Hh).filter(ImageFilter.GaussianBlur(28))
    toi = Image.new('RGB', (W, Hh), NEN1); g = Image.new('L', (1, Hh))
    for y in range(Hh): g.putpixel((0, y), int(255 * min(0.93, do_toi / 100 * 0.85 + 0.22 * (y / Hh))))
    m.paste(toi, (0, 0), g.resize((W, Hh))); return m

def tao_anh(b, tt, ten_trang, out, kieu_nen=KIEU_NEN[0], mau='Xanh navy', thu_muc='', anh_chon='', do_toi=70, bo_cuc=BO_CUC[0]):
    """do_toi: % phu toi len anh nen (cang cao chu cang de doc)."""
    if bo_cuc == 'Chữ to giữa ảnh': return anh_chu_to(b, tt, ten_trang, out, kieu_nen, mau, thu_muc, anh_chon, do_toi)
    W, Hh = 1080, 1350
    NEN1, NEN2, THE, NHAN = BANG_MAU.get(mau, BANG_MAU['Xanh navy'])
    nen, bocuc = chon_nen(b, kieu_nen, thu_muc, anh_chon); top = 0; im = None
    if nen:
        try:
            a = Image.open(nen).convert('RGB')
            if bocuc == 'tren': im = _nen_mo(a, W, Hh, NEN1, do_toi)
            else:   # phu kin: anh ro, toi dan xuong duoi cho chu de doc
                from cat_anh import cat
                im = cat(a, W, Hh, 0.2); g = Image.new('L', (1, Hh))
                for yy in range(Hh): g.putpixel((0, yy), int(255 * min(0.9, 0.25 + (do_toi / 100) * 0.75 * (yy / Hh) ** 0.8)))
                im.paste(Image.new('RGB', (W, Hh), (8, 10, 16)), (0, 0), g.resize((W, Hh))); top = 520
            if bocuc == 'tren':   # anh net phia tren, mo dan vao nen mo cung anh
                from cat_anh import cat
                cao = 720; net = cat(a, W, cao, 0.42); g = Image.new('L', (1, cao))
                for y in range(cao): g.putpixel((0, y), int(255 * (1 - max(0, (y - 430) / (cao - 430)) ** 1.6)))
                im.paste(net, (0, 0), g.resize((W, cao))); top = 600
        except Exception: im = None; top = 0
    if im is None: im = Image.blend(nen_ve(W, Hh, mau), Image.new('RGB', (W, Hh), NEN1), 0.45)
    d = ImageDraw.Draw(im)
    y = max(top, 90)
    ft = font('x', 58 if top else 66)
    for ln in bo_deu(d, tt['tieude_anh'], ft, W - 120)[:4]:
        d.text((60, y), ln, font=ft, fill=WHITE, stroke_width=2, stroke_fill=(0, 0, 0)); y += int(ft.size * 1.2)
    y += 26
    # ---- cac y chinh: tu chon co chu lon nhat ma van vua khung, roi can giua theo chieu doc ----
    day = Hh - (110 if ten_trang else 60)
    nd = ''   # khong ve loi nhan dinh len anh
    for co in (40, 38, 36, 34, 32, 30):
        fy, fn = font('r', co), font('b', co - 2); lh = int(co * 1.38)
        khoi = [bo_deu(d, t, fy, W - 180) for t in tt['y']]
        cao = sum(len(k) * lh + 22 for k in khoi) + ((len(bo_deu(d, nd, fn, W - 190)) * int((co - 2) * 1.38) + 44 + 20) if nd else 0)
        if y + cao <= day: break
    y = y + max(0, (day - y - cao) // 2)   # can giua phan con trong
    for k in khoi:
        d.ellipse([66, y + lh // 2 - 8, 82, y + lh // 2 + 8], fill=NHAN)
        for ln in k: d.text((110, y), ln, font=fy, fill=WHITE, stroke_width=1, stroke_fill=(0, 0, 0)); y += lh
        y += 22
    if nd:
        ls = bo_deu(d, nd, fn, W - 190); lh2 = int((co - 2) * 1.38)
        d.rounded_rectangle([60, y, W - 60, y + 44 + lh2 * len(ls)], 20, fill=THE)
        d.rectangle([60, y, 68, y + 44 + lh2 * len(ls)], fill=NHAN)
        for j, ln in enumerate(ls): d.text((95, y + 22 + lh2 * j), ln, font=fn, fill=NHAN)
    if ten_trang: d.text((W // 2, Hh - 60), ten_trang, font=font('b', 28), fill=MUTED, anchor='mm')   # chi hien ten trang neu co dat
    im.save(out); return out

def ten_anh_moi():
    os.makedirs(ANH_DIR, exist_ok=True)
    return os.path.join(ANH_DIR, time.strftime('%Y%m%d_%H%M%S_') + str(random.randint(100, 999)) + '.png')

_THO = {}                 # url -> bai da doc san (chua qua Gemini) – doc ngay khi dan link
_THO_KHOA = threading.Lock()

def doc_tho(url, log=None):
    """Buoc 1 (KHONG dung Gemini): tai + boc noi dung bai, tim anh mang neu bai khong co anh. Luu vao _THO."""
    import copy
    with _THO_KHOA:
        if url in _THO: return copy.deepcopy(_THO[url])
    log = log or (lambda *a: None)
    b = lay_bai(url, log)
    if not b['tieude'] or (not b['doan'] and not b['sapo']): raise RuntimeError('không đọc được nội dung bài')
    if not b.get('anh') and TIM_MANG.get('bat'):   # bai / PDF khong co anh -> tim anh lien quan tren mang cho anh bai dang
        try:
            import anh_mang
            web = anh_mang.tim_anh_mang(b, log, toi_da=4)
            if web: b['anh'] = web[0]['url']; b['anh_nguon'] = web[0].get('nguon_anh', ''); b['anh_ds'] = list(b.get('anh_ds') or []) + web
        except Exception as e: log(f'  tìm ảnh mạng lỗi: {str(e)[:80]}')
    with _THO_KHOA:
        _THO[url] = copy.deepcopy(b)
        while len(_THO) > 60: _THO.pop(next(iter(_THO)))
    return b

def tao_bai_tu_link(url, kieu, key, ten_trang, nen=None, log=None):
    """nen = dict(kieu_nen, mau, thu_muc, anh_chon, do_toi) - lay tu cai dat."""
    log = log or print; t0 = time.time(); san = url in _THO
    b = doc_tho(url, log); t1 = time.time()
    chu, tt = viet_bai(b, kieu, key, log); b.pop('chu_video', None)   # viet lai phan tich -> bo ban MXH cu
    t2 = time.time()
    anh = tao_anh(b, tt, ten_trang, ten_anh_moi(), **(nen or {}))
    log(f'⏱ Đọc bài {"(đã đọc sẵn) " if san else ""}{t1 - t0:.0f}s · AI viết {t2 - t1:.0f}s · vẽ ảnh {time.time() - t2:.0f}s · tổng {time.time() - t0:.0f}s')
    return {'url': url, 'tieude': b['tieude'], 'chu': chu, 'anh': anh, 'b': b, 'tt_bai': tt}

# ---- Kho bai da phan tich (luu xuong o cung): mo lai tool / dan lai link cu -> hien ngay, khong goi Gemini ----
KHO_BAI = os.path.join(ANH_DIR, 'da_phan_tich.json')
_KHO_KHOA = threading.Lock()

def kho_doc():
    try:
        kho = json.load(open(KHO_BAI, encoding='utf-8'))
        return {k: v for k, v in kho.items() if v.get('anh') and os.path.exists(v['anh'])}   # anh da bi xoa -> bo
    except Exception: return {}

def kho_luu(kho, url, kieu, bai):
    with _KHO_KHOA:
        kho[f'{url}|{kieu}'] = bai
        while len(kho) > 300: kho.pop(next(iter(kho)))
        try:
            os.makedirs(ANH_DIR, exist_ok=True); tam = KHO_BAI + '.tmp'
            json.dump(kho, open(tam, 'w', encoding='utf-8'), ensure_ascii=False, default=str); os.replace(tam, KHO_BAI)
        except Exception: pass

# ======================= 4. LAY TIN TU BAN TIN =======================
NHOM_KEY = {'tin': '', 'tindn': 'Doanh nghiệp', 'docnhieu': 'Đọc nhiều', 'vimo_tin': 'Vĩ mô', 'nhandinh': 'Nhận định', 'dct': 'Địa chính trị'}

def doc_ban_tin(nguon):
    j = requests.get(nguon, timeout=40, headers={'Cache-Control': 'no-cache'}).json() if nguon.startswith('http') else json.load(open(nguon, encoding='utf-8'))
    return json.loads(j['bt-data-v2'])['data'] if 'bt-data-v2' in j else j

def tat_ca_tin(data):
    """Gom moi tin (co tieude + url) trong ban tin, gan nhom. Tra ve list dict: nhom, tieude, nguon, ngay, url, tomtat."""
    out, thay = [], set()
    def di(x, nhom):
        if isinstance(x, dict):
            if x.get('tieude') and str(x.get('url', '')).startswith('http'):
                if x['url'] not in thay:
                    thay.add(x['url'])
                    out.append({'nhom': x.get('mang') or nhom or 'Khác', 'tieude': H.unescape(str(x['tieude'])).strip(), 'nguon': x.get('nguon', ''),
                                'ngay': str(x.get('ngay') or x.get('gio') or ''), 'url': x['url'], 'tomtat': x.get('tomtat', '') or x.get('tin_tomtat', ''),
                                'ma': x.get('ma', '')})
                return
            for k, v in x.items(): di(v, nhom)
        elif isinstance(x, list):
            for v in x: di(v, nhom)
    for k, nh in NHOM_KEY.items():
        if k in data: di(data[k], nh)
    return out

def lay_tin_ban_tin(nguon, mang):
    """nguon = link .../_state/localStorage.json tren GitHub Pages, hoac duong dan file tren may."""
    j = requests.get(nguon, timeout=30).json() if nguon.startswith('http') else json.load(open(nguon, encoding='utf-8'))
    data = (json.loads(j['bt-data-v2'])['data'] if 'bt-data-v2' in j else j)
    tin = data.get('tin') or []
    return [x for x in tin if x.get('url') and (not mang or x.get('mang') in mang)]

# ======================= 5. DANG LEN TUONG CA NHAN =======================
_KHOA_TRINH_DUYET = threading.Lock()
# ---- dang Facebook: xem fb_dang.py (tim nut nhieu cach, cho tai len, xac nhan da dang, chup man hinh khi loi) ----
def dang_nhap_facebook(log):
    import fb_dang; return fb_dang.dang_nhap(log)

def dang_tuong(chu, anh, log, hien=True, thu=False):
    import fb_dang; return fb_dang.dang_tuong(chu, anh, log, hien, thu)

def chu_reels(chu, toi_da=400):
    """Mo ta Reels ngan: dong dau + hashtag (Reels chi hien vai dong)."""
    dong = [d for d in chu.split('\n') if d.strip()]
    tag = next((d for d in reversed(dong) if d.startswith('#')), '')
    than = ' '.join(d for d in dong[:2] if not d.startswith('#'))
    return rut(than, toi_da - len(tag) - 2) + ('\n' + tag if tag else '')

def dang_reels(chu, video, log, hien=True, thu=False):
    import fb_dang; return fb_dang.dang_reels(chu, video, log, hien, thu)


def _khong_dau(t):
    import unicodedata
    t = unicodedata.normalize('NFD', str(t).lower().replace('đ', 'd'))
    return ''.join(c for c in t if unicodedata.category(c) != 'Mn')
