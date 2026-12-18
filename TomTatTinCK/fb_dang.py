# -*- coding: utf-8 -*-
"""
DANG LEN FACEBOOK (tuong ca nhan + Reels) bang trinh duyet that (Playwright, profile rieng fb_profile).
 - Tim nut theo nhieu cach (tieng Viet + tieng Anh, role, aria-label, chu hien) -> Facebook doi giao dien van chay
 - Cho anh/video tai len xong, cho nut Dang sang len moi bam
 - Kiem tra da dang that (hop soan bai dong lai / Reels chuyen trang)
 - Che do DANG THU: tool dien san chu + anh/video, minh tu bam Dang (de kiem tra lan dau)
 - Loi o buoc nao -> chup man hinh luu lai + bao ro buoc do
"""
import os, re, time, random, threading

HERE = os.path.dirname(os.path.abspath(__file__))
PROFILE = os.path.join(HERE, 'fb_profile')
ANH_LOI = os.path.join(HERE, 'anh_bai_dang')
KHOA = threading.Lock()

R_SOAN = re.compile(r'(Bạn đang nghĩ gì|What.s on your mind|Tạo bài viết|Create post)', re.I)
R_ANH = re.compile(r'^(Ảnh/video|Photo/video|Ảnh/Video|Thêm ảnh/video|Add photos/videos)', re.I)
R_DANG = re.compile(r'^(Đăng|Post)$', re.I)
R_TIEP = re.compile(r'^(Tiếp|Next|Tiếp tục|Continue)$', re.I)
R_DANG_REELS = re.compile(r'^(Đăng|Chia sẻ|Publish|Share|Chia sẻ ngay|Share now)$', re.I)

class LoiDang(Exception): pass

def _mo(p, hien=True):
    os.makedirs(PROFILE, exist_ok=True)
    kw = dict(user_data_dir=PROFILE, headless=not hien, locale='vi-VN', viewport={'width': 1280, 'height': 900},
              args=['--disable-notifications'])
    try: return p.chromium.launch_persistent_context(channel='chrome', **kw)
    except Exception: return p.chromium.launch_persistent_context(**kw)

def _chup(pg, buoc):
    """Chup man hinh khi loi de biet ket o dau."""
    try:
        os.makedirs(ANH_LOI, exist_ok=True)
        f = os.path.join(ANH_LOI, time.strftime('loi_dang_%Y%m%d_%H%M%S.png')); pg.screenshot(path=f, full_page=False)
        return f
    except Exception: return ''

def _loi(pg, buoc, chi_tiet=''):
    f = _chup(pg, buoc)
    raise LoiDang(f'kẹt ở bước "{buoc}"' + (f' ({chi_tiet})' if chi_tiet else '') + (f' – ảnh màn hình: {f}' if f else ''))

def _thay(loc, timeout=0):
    """Locator dau tien dang hien (hoac None)."""
    het = time.time() + timeout / 1000
    while True:
        try:
            n = loc.count()
            for i in range(n - 1, -1, -1) if n < 30 else range(n):
                e = loc.nth(i)
                if e.is_visible(): return e
        except Exception: pass
        if time.time() >= het: return None
        time.sleep(0.4)

def _tim(goc, cach, timeout=8000):
    """Thu lan luot nhieu cach tim 1 nut/o; tra ve cai dau tien dang hien."""
    het = time.time() + timeout / 1000
    while True:
        for f in cach:
            try:
                e = _thay(f(goc))
                if e: return e
            except Exception: pass
        if time.time() >= het: return None
        time.sleep(0.5)

def _dong_popup(pg):
    for _ in range(2):
        try: pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
        except Exception: pass

def _da_dang_nhap(pg):
    if re.search(r'/login|checkpoint|two_step', pg.url): return False
    try: return pg.locator('input[name=email]').count() == 0
    except Exception: return True

def _go_chu(pg, o, chu):
    o.click(); pg.wait_for_timeout(500)
    for i, dong in enumerate(chu.split('\n')):     # Shift+Enter xuong dong (Enter = gui o mot so hop)
        if i: pg.keyboard.press('Shift+Enter')
        if dong: pg.keyboard.insert_text(dong)
        pg.wait_for_timeout(random.randint(30, 90))

def _cho_nut_sang(nut, giay):
    het = time.time() + giay
    while time.time() < het:
        try:
            if nut.is_visible() and nut.get_attribute('aria-disabled') != 'true' and nut.is_enabled(): return True
        except Exception: pass
        time.sleep(1)
    return False

# ---------------------------------------------------------------- DANG NHAP
def dang_nhap(log=print):
    from playwright.sync_api import sync_playwright
    with KHOA, sync_playwright() as p:
        ctx = _mo(p); pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        pg.goto('https://www.facebook.com/')
        log('Đăng nhập Facebook trong cửa sổ vừa mở (tích "Lưu thông tin" nếu có), xong thì ĐÓNG cửa sổ đó.')
        while ctx.pages:
            time.sleep(1)
        try: ctx.close()
        except Exception: pass
    ok = kiem_tra_dang_nhap(log)
    log('✓ Đã lưu đăng nhập Facebook.' if ok else '✗ Chưa đăng nhập được – bấm 🔑 Đăng nhập Facebook lại.')
    return ok

def kiem_tra_dang_nhap(log=print):
    from playwright.sync_api import sync_playwright
    with KHOA, sync_playwright() as p:
        ctx = _mo(p, hien=False)
        try:
            pg = ctx.pages[0] if ctx.pages else ctx.new_page()
            pg.goto('https://www.facebook.com/', wait_until='domcontentloaded', timeout=45000); pg.wait_for_timeout(3000)
            return _da_dang_nhap(pg)
        except Exception as e:
            log(f'Kiểm tra đăng nhập lỗi: {e}'); return False
        finally: ctx.close()

# ---------------------------------------------------------------- DANG TUONG
def dang_tuong(chu, media='', log=print, hien=True, thu=False):
    """Dang 1 bai (chu + anh hoac video) len tuong ca nhan. thu=True: dien san roi de minh tu bam Dang."""
    from playwright.sync_api import sync_playwright
    la_video = bool(media) and media.lower().endswith(('.mp4', '.mov', '.m4v'))
    with KHOA, sync_playwright() as p:
        ctx = _mo(p, hien or thu)
        try:
            pg = ctx.pages[0] if ctx.pages else ctx.new_page()
            log('Mở trang cá nhân Facebook…')
            pg.goto('https://www.facebook.com/me', wait_until='domcontentloaded', timeout=60000); pg.wait_for_timeout(4000)
            if not _da_dang_nhap(pg): raise LoiDang('chưa đăng nhập Facebook – bấm 🔑 Đăng nhập Facebook trước')
            _dong_popup(pg)
            # 1. mo hop soan bai
            cach_soan = [lambda g: g.get_by_role('button', name=R_SOAN), lambda g: g.get_by_text(R_SOAN),
                         lambda g: g.locator('[aria-label*="nghĩ gì"], [aria-label*="on your mind"]')]
            nut = _tim(pg, cach_soan, 10000)
            if not nut:
                pg.goto('https://www.facebook.com/', wait_until='domcontentloaded'); pg.wait_for_timeout(4000); _dong_popup(pg)
                nut = _tim(pg, cach_soan, 10000)
            if not nut: _loi(pg, 'mở hộp soạn bài', 'không thấy ô "Bạn đang nghĩ gì?"')
            nut.click(); pg.wait_for_timeout(2500)
            hop = _tim(pg, [lambda g: g.get_by_role('dialog').filter(has=g.get_by_role('textbox'))], 15000)
            if not hop: _loi(pg, 'mở hộp soạn bài', 'hộp soạn bài không hiện')
            # 2. go chu
            o = _tim(hop, [lambda g: g.get_by_role('textbox'), lambda g: g.locator('[contenteditable=true]')], 8000)
            if not o: _loi(pg, 'gõ nội dung', 'không thấy ô nhập chữ')
            log('Gõ nội dung…'); _go_chu(pg, o, chu)
            # 3. dinh anh / video
            if media and os.path.exists(media):
                log('Đính ' + ('video' if la_video else 'ảnh') + '…')
                xong = False
                nut_anh = _tim(hop, [lambda g: g.get_by_role('button', name=R_ANH), lambda g: g.locator('[aria-label*="Ảnh/video"], [aria-label*="Photo/video"]')], 5000)
                if nut_anh:
                    try:
                        with pg.expect_file_chooser(timeout=8000) as fc: nut_anh.click()
                        fc.value.set_files(media); xong = True
                    except Exception: xong = False
                if not xong:
                    f = hop.locator('input[type=file]')
                    if f.count(): f.first.set_input_files(media); xong = True
                if not xong: _loi(pg, 'đính ảnh/video', 'không thấy nút Ảnh/video')
                # cho xem truoc hien len
                xem = _tim(hop, [lambda g: g.locator('img[src^="blob:"]'), lambda g: g.locator('video'),
                                 lambda g: g.locator('img[src*="scontent"]')], 60000 if la_video else 30000)
                if not xem: log('  (chưa thấy ảnh xem trước – vẫn tiếp tục)')
            # 4. nut Dang
            nut_dang = _tim(hop, [lambda g: g.get_by_role('button', name=R_DANG), lambda g: g.locator('[aria-label="Đăng"], [aria-label="Post"]')], 10000)
            if not nut_dang: _loi(pg, 'tìm nút Đăng')
            log('Chờ ' + ('video' if la_video else 'ảnh') + ' tải lên xong…' if media else 'Chuẩn bị đăng…')
            if not _cho_nut_sang(nut_dang, 300 if la_video else 90): _loi(pg, 'chờ tải lên', 'nút Đăng không sáng lên')
            if thu:
                log('🧪 ĐĂNG THỬ: đã điền sẵn – xem lại trong cửa sổ Facebook rồi TỰ BẤM "Đăng" (chờ tối đa 5 phút).')
                het = time.time() + 300
                while time.time() < het:
                    try:
                        if not hop.is_visible(): log('✓ Mày đã bấm Đăng – bài đã lên.'); return True
                    except Exception: return True
                    time.sleep(1)
                raise LoiDang('đăng thử: quá 5 phút chưa bấm Đăng')
            pg.wait_for_timeout(random.randint(1500, 3500)); nut_dang.click(); log('Đã bấm Đăng, chờ Facebook xác nhận…')
            # 5. xac nhan: hop soan bai dong lai
            het = time.time() + (180 if la_video else 90)
            while time.time() < het:
                try:
                    if not hop.is_visible(): break
                except Exception: break
                time.sleep(1)
            else: _loi(pg, 'xác nhận đã đăng', 'hộp soạn bài vẫn mở sau khi bấm Đăng')
            pg.wait_for_timeout(3000); log('✓ Đã đăng lên tường cá nhân'); return True
        except LoiDang: raise
        except Exception as e:
            f = _chup(pg, 'khác') if 'pg' in dir() else ''
            raise LoiDang(f'lỗi khi đăng: {str(e)[:150]}' + (f' – ảnh màn hình: {f}' if f else ''))
        finally:
            try: ctx.close()
            except Exception: pass

# ---------------------------------------------------------------- DANG REELS
def chu_reels(chu, toi_da=400):
    dong = [d for d in chu.split('\n') if d.strip()]
    tag = next((d for d in reversed(dong) if d.startswith('#')), '')
    than = ' '.join(d for d in dong[:2] if not d.startswith('#'))
    than = than if len(than) <= toi_da - len(tag) - 2 else than[:toi_da - len(tag) - 3].rsplit(' ', 1)[0] + '…'
    return than + ('\n' + tag if tag else '')

def dang_reels(chu, video, log=print, hien=True, thu=False):
    from playwright.sync_api import sync_playwright
    with KHOA, sync_playwright() as p:
        ctx = _mo(p, hien or thu)
        try:
            pg = ctx.pages[0] if ctx.pages else ctx.new_page()
            log('Mở trang tạo Reels…')
            pg.goto('https://www.facebook.com/reels/create', wait_until='domcontentloaded', timeout=60000); pg.wait_for_timeout(5000)
            if not _da_dang_nhap(pg): raise LoiDang('chưa đăng nhập Facebook – bấm 🔑 Đăng nhập Facebook trước')
            _dong_popup(pg)
            f = pg.locator('input[type=file]')
            if not f.count():
                nut = _tim(pg, [lambda g: g.get_by_role('button', name=re.compile(r'Thêm video|Add video|Tải lên|Upload', re.I))], 8000)
                if nut:
                    try:
                        with pg.expect_file_chooser(timeout=8000) as fc: nut.click()
                        fc.value.set_files(video); f = None
                    except Exception: pass
                if f is not None and not pg.locator('input[type=file]').count(): _loi(pg, 'tải video lên Reels', 'không thấy chỗ chọn video')
            if f is not None: pg.locator('input[type=file]').first.set_input_files(video)
            log('Đang tải video lên Reels…')
            # qua cac buoc Tiep cho toi khi co o mo ta
            for buoc in range(4):
                o = _thay(pg.locator('[role=dialog] [role=textbox], form [role=textbox], [contenteditable=true][role=textbox]'), 3000)
                if o: break
                nut = _tim(pg, [lambda g: g.get_by_role('button', name=R_TIEP)], 120000 if buoc == 0 else 20000)
                if not nut: _loi(pg, 'bấm Tiếp', f'bước {buoc + 1}')
                _cho_nut_sang(nut, 180); nut.click(); pg.wait_for_timeout(3000)
            else: _loi(pg, 'tìm ô mô tả Reels')
            log('Gõ mô tả…'); _go_chu(pg, o, chu_reels(chu))
            nut = _tim(pg, [lambda g: g.get_by_role('button', name=R_DANG_REELS)], 15000)
            if not nut: _loi(pg, 'tìm nút Đăng Reels')
            if not _cho_nut_sang(nut, 300): _loi(pg, 'chờ video xử lý', 'nút Đăng không sáng lên')
            if thu:
                log('🧪 ĐĂNG THỬ: đã điền sẵn Reels – xem lại rồi TỰ BẤM "Đăng" (chờ tối đa 5 phút).')
                url0, het = pg.url, time.time() + 300
                while time.time() < het:
                    try:
                        if pg.url != url0 or not nut.is_visible(): log('✓ Reels đã đăng.'); return True
                    except Exception: return True
                    time.sleep(1)
                raise LoiDang('đăng thử: quá 5 phút chưa bấm Đăng')
            url0 = pg.url
            pg.wait_for_timeout(random.randint(1500, 3000)); nut.click(); log('Đã bấm Đăng Reels, chờ xác nhận…')
            het = time.time() + 120
            while time.time() < het:
                try:
                    if pg.url != url0 or not nut.is_visible(): break
                except Exception: break
                time.sleep(1)
            else: _loi(pg, 'xác nhận Reels đã đăng', 'trang không chuyển sau khi bấm Đăng')
            pg.wait_for_timeout(5000); log('✓ Đã đăng Reels'); return True
        except LoiDang: raise
        except Exception as e:
            f = _chup(pg, 'khác') if 'pg' in dir() else ''
            raise LoiDang(f'lỗi khi đăng Reels: {str(e)[:150]}' + (f' – ảnh màn hình: {f}' if f else ''))
        finally:
            try: ctx.close()
            except Exception: pass
