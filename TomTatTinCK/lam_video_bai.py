# -*- coding: utf-8 -*-
"""
🎬 LÀM VIDEO TỪ BÀI VIẾT (tab 📝 Bài viết của Tóm Tắt Tin CK)
  - Chọn GIỌNG đọc (Vbee, gõ để tìm) + 🔊 nghe thử
  - Chọn ẢNH cho video: ảnh bài đã vẽ, ảnh trong bài gốc, ảnh mạng, ảnh của mình; AI tự xếp hoặc đúng thứ tự mình xếp
  - Chọn NHẠC NỀN: 1 bài / thư mục (ngẫu nhiên) / không nhạc + âm lượng so với giọng
  - Chọn CHẾ ĐỘ LƯU (chất lượng): Nháp 540p / Chuẩn 720p / Đẹp 1080p / Cao nhất 1080p 30 hình/giây
  - Nơi lưu: cạnh file chữ trong Bài đã lưu, hoặc hỏi chỗ lưu mỗi lần
  - Nội dung đọc: đúng bài đang xem, hoặc Gemini rút gọn thành kịch bản Reels 30 / 60 giây
Dựng bằng video_ngan.py (cùng bộ dựng với "Đăng bài cá nhân"), chạy ở tiến trình riêng -> tool không bị đơ.
"""
import os, re, time, shutil, threading, subprocess, unicodedata, datetime as dt
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import tt_core as D

NOI_DUNG = ['📖 Đọc đúng bài đang xem', '✨ Gemini rút gọn – Reels ~60 giây', '✨ Gemini rút gọn – Reels ~30 giây']
NOI_LUU = ['📂 Cạnh file bài (Bài đã lưu)', '💾 Hỏi chỗ lưu mỗi lần']
DUOI_NHAC = ('.mp3', '.m4a', '.wav', '.aac', '.ogg')
EMO = re.compile('[\U0001F000-\U0001FFFF☀-➿⬀-⯿️‍⃣←-⇿⌀-⏿]')
CNW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


# ======================= KỊCH BẢN TỪ BÀI =======================
def _sach_dong(s):
    s = EMO.sub('', s)
    s = re.sub(r'(?<!\S)#[\wÀ-ỹ]+', '', s)                       # hashtag giua dong
    s = re.sub(r'^\s*(?:[-•·*–—>]+|\d{1,2}[.)])\s*', '', s)       # gach dau dong / so thu tu
    return re.sub(r'\s{2,}', ' ', s).strip(' -–—•·*')


def _doc_hoa(s, giu):
    """Dong VIET HOA TOAN BO -> chu thuong cho giong doc tu nhien; giu nguyen ma co phieu / viet tat (giu)."""
    chu = [c for c in s if c.isalpha()]
    if len(chu) < 12 or sum(c.isupper() for c in chu) / len(chu) < 0.85: return s
    out = []
    for w in s.split(' '):
        loi = re.sub(r'[^\wÀ-ỹ]', '', w)
        out.append(w if (loi in giu or (loi.isupper() and len(loi) <= 4 and loi.isascii() and any(ch.isdigit() for ch in loi))) else w.lower())
    t = ' '.join(out)
    return t[:1].upper() + t[1:]


def tach_bai(chu):
    """Bai dang FB/Zalo -> cac doan sach (bo hashtag, dong mien tru, emoji, chu in dam Unicode)."""
    t = unicodedata.normalize('NFKC', chu or '')                    # 𝗖𝗵𝘂̛̃ 𝗱𝗮̣̂𝗺 -> chu thuong
    giu = set(re.findall(r'#([A-Z0-9]{3,5})\b', t)) | set(re.findall(r'(?<![\wÀ-ỹ])([A-Z][A-Z0-9]{2,4})(?![\wÀ-ỹ])', ' '.join(
        ln for ln in t.splitlines() if not (ln.strip() and ln.strip() == ln.strip().upper()))))
    doan = []
    for ln in t.splitlines():
        s = ln.strip()
        if not s: continue
        if re.fullmatch(r'(?:#\S+\s*)+', s): continue                                             # dong toan hashtag
        if len(s) < 140 and re.search(r'không phải (?:là )?khuyến nghị|thông tin tham khảo', s, re.I): continue   # mien tru
        s = _sach_dong(s)
        if not re.search(r'\w', s): continue
        doan.append(_doc_hoa(s, giu))
    gop = []                                                          # dong dan ngan ("Điều tôi thấy đáng chú ý:") -> ghep doan sau
    for s in doan:
        if gop and (gop[-1].endswith(':') or len(gop[-1]) < 35) and len(gop[-1]) + len(s) < 260 and len(gop) > 1:
            gop[-1] = gop[-1].rstrip(':') + ': ' + s if gop[-1].endswith(':') else gop[-1] + ' ' + s
        else: gop.append(s)
    return gop


def kich_ban_bai(chu):
    import video_ngan as V
    ds = tach_bai(chu)
    if not ds: return []
    kb = V.kich_ban_tu_chu('\n\n'.join(ds))
    return [c for c in kb if re.search(r'\w', c.get('doc') or c.get('chu') or '')]


def kich_ban_ai(chu, tieu, giay, key, log=print):
    """Gemini rut bai thanh kich ban Reels giay giay (giu dung so lieu)."""
    so_canh = '5-6' if giay <= 30 else '8-10'
    prompt = f"""Viết lại bài sau thành kịch bản video dọc (Reels) khoảng {giay} giây, tiếng Việt, giọng kể tự nhiên, dễ nghe.
Tiêu đề: {tieu}
Bài viết:
{D.rut(chu, 7000)}
Yêu cầu: {so_canh} cảnh. Cảnh 1 là câu mở gây tò mò (dưới 15 từ). Mỗi cảnh giữa 1 ý, GIỮ ĐÚNG mọi con số trong bài (không bịa số mới).
Cảnh cuối: nhận định ngắn hoặc câu hỏi khơi bình luận. KHÔNG mời like/share/theo dõi, không khuyến nghị mua/bán. Không emoji, không hashtag.
Trả về đúng JSON: {{"canh": [{{"chu": "chữ hiện trên màn hình, tối đa 16 từ", "doc": "câu đọc lồng tiếng, tối đa 32 từ"}}]}}"""
    kq = D.goi_claude(prompt, key, 2500)
    kb = [{'chu': _sach_dong(c.get('chu') or c.get('doc') or ''), 'doc': _sach_dong(c.get('doc') or c.get('chu') or '')} for c in (kq or {}).get('canh') or []]
    kb = [c for c in kb if re.search(r'\w', c['doc'])]
    if len(kb) < 3: raise RuntimeError('Gemini trả kịch bản quá ngắn')
    return kb


# ======================= Ô GIỌNG GÕ ĐỂ TÌM =======================
def o_tim_giong(cb, var):
    """Go 'ngoc huyen', 'nam sai gon', 'pro'… -> hien goi y ngay duoi o (khong can dau). Enter / bam de chon."""
    import video_ngan as V
    cb._giong_cu = var.get(); st = {'w': None, 'lb': None, 'ds': []}
    def dong():
        if st['w'] is not None:
            try: st['w'].destroy()
            except Exception: pass
        st['w'] = st['lb'] = None
    def chon(g):
        var.set(g); cb._giong_cu = g; dong(); cb.icursor('end'); cb.event_generate('<<GiongDoi>>')
    def hien(ds):
        if not ds: return dong()
        if st['w'] is None:
            w = tk.Toplevel(cb); w.overrideredirect(True); w.attributes('-topmost', True)
            lb = tk.Listbox(w, font=('Segoe UI', 10), activestyle='dotbox', exportselection=False); lb.pack(fill='both', expand=True)
            lb.bind('<ButtonRelease-1>', lambda e: lb.curselection() and chon(st['ds'][lb.curselection()[0]]))
            lb.bind('<Return>', lambda e: lb.curselection() and chon(st['ds'][lb.curselection()[0]]))
            lb.bind('<Escape>', lambda e: (dong(), cb.focus_set()))
            st['w'], st['lb'] = w, lb
        st['ds'] = ds; lb = st['lb']; lb.delete(0, 'end')
        for g in ds: lb.insert('end', g)
        lb.configure(height=min(10, len(ds)))
        st['w'].geometry(f'{max(cb.winfo_width(), 380)}x{min(10, len(ds)) * 21 + 6}+{cb.winfo_rootx()}+{cb.winfo_rooty() + cb.winfo_height()}')
    def loc(e=None):
        if e is not None and e.keysym in ('Return', 'Escape', 'Tab'): return
        if e is not None and e.keysym == 'Down' and st['lb'] is not None:
            st['lb'].focus_set(); st['lb'].selection_clear(0, 'end'); st['lb'].selection_set(0); st['lb'].activate(0); return
        q = D._khong_dau(var.get()).lower().split()
        if not q or var.get() in V.GIONG: return dong()
        hien([g for g in V.GIONG_HIEN if all(w in D._khong_dau(g).lower() for w in q)])
    def chot(e=None):
        if e is not None and str(getattr(e, 'type', '')) in ('10', 'FocusOut', 'EventType.FocusOut') and st['w'] is not None:
            cb.after(250, lambda: chot() if st['w'] is None or cb.focus_get() not in (st['lb'], cb) else None); return
        g = var.get().strip()
        if g in V.GIONG: cb._giong_cu = g
        elif st['ds'] and e is not None and getattr(e, 'keysym', '') == 'Return': chon(st['ds'][0]); return
        else: var.set(cb._giong_cu)
        dong()
    cb.bind('<KeyRelease>', loc)
    cb.bind('<Return>', chot, add='+')
    cb.bind('<Escape>', lambda e: (var.set(cb._giong_cu), dong()), add='+')
    cb.bind('<FocusOut>', chot, add='+')
    cb.bind('<<ComboboxSelected>>', lambda e: (setattr(cb, '_giong_cu', var.get()), dong()), add='+')


def _giay(p):
    try:
        from ffmpeg_tim import do_dai; s = int(do_dai(p)); return f'{s // 60}:{s % 60:02d}'
    except Exception: return ''


# ======================= KHUNG LÀM VIDEO =======================
class KhungVideo:
    """Gan vao tab Bai viet: KhungVideo(app, cha, khoa=lambda: ..., ten_trang=lambda: ...).grid(...)"""

    def __init__(self, app, cha, khoa, ten_trang, mau_C, ch_file):
        import video_ngan as V
        self.app, self.ch, self.khoa, self.ten_trang, self.C = app, app.ch, khoa, ten_trang, mau_C
        self.r = None; self.ch_file = ch_file
        self.f = tk.Frame(cha, bg='#f2f6ff', highlightbackground='#9db4e0', highlightthickness=1)
        # ---- hang tieu de (luon hien) ----
        h = tk.Frame(self.f, bg='#f2f6ff'); h.pack(fill='x', padx=8, pady=(6, 4))
        self.v_mo = tk.BooleanVar(value=self.ch.get('vd_mo_khung', True))
        self.b_mo = tk.Label(h, text='', bg='#f2f6ff', fg=mau_C['dau'], font=('Segoe UI', 10, 'bold'), cursor='hand2')
        self.b_mo.pack(side='left'); self.b_mo.bind('<Button-1>', lambda e: self._an_hien())
        ttk.Button(h, text='🎬 Tạo video bài này', style='Vang.TButton', command=self.tao).pack(side='right')
        self.b_lo = ttk.Button(h, text='🎬 Video các bài đã tích', command=self.tao_lo); self.b_lo.pack(side='right', padx=6)
        # dong trang thai + nut xem/dang video (LUON hien, ke ca khi thu gon cai dat)
        r4 = self.r4 = tk.Frame(self.f, bg='#f2f6ff'); r4.pack(fill='x', padx=8, pady=(0, 4))
        self.b_xem = ttk.Button(r4, text='▶ Xem video', command=self.xem, state='disabled'); self.b_xem.pack(side='left')
        self.b_tm = ttk.Button(r4, text='📂 Thư mục', command=self.thu_muc, state='disabled'); self.b_tm.pack(side='left', padx=4)
        self.b_luu = ttk.Button(r4, text='💾 Lưu ra…', command=self.luu_ra, state='disabled'); self.b_luu.pack(side='left')
        self.v_kieu_fb = tk.StringVar(value=self.ch.get('vd_kieu_fb', 'Reels'))
        self.b_fb = ttk.Button(r4, text='▶ Đăng video Facebook', style='Xanh.TButton', command=self.dang_fb, state='disabled'); self.b_fb.pack(side='right')
        for t_ in ('Tường', 'Reels'): ttk.Radiobutton(r4, text=t_, value=t_, variable=self.v_kieu_fb, command=self._luu).pack(side='right', padx=2)
        tk.Label(r4, text='Đăng:', bg='#f2f6ff', font=('Segoe UI', 9, 'bold')).pack(side='right', padx=(8, 0))
        self.l_tt = tk.Label(r4, text='', bg='#f2f6ff', fg=mau_C['mo'], font=('Segoe UI', 9), anchor='w', justify='left')
        self.l_tt.pack(side='left', fill='x', expand=True, padx=(8, 0))
        self.l_tt.bind('<Configure>', lambda e: self.l_tt.configure(wraplength=max(120, e.width - 6)))
        # ---- than (an / hien) ----
        self.than = tk.Frame(self.f, bg='#f2f6ff')
        P = dict(padx=(0, 4), pady=2)
        B = dict(bg='#f2f6ff', font=('Segoe UI', 9, 'bold'))
        def hang(): f_ = tk.Frame(self.than, bg='#f2f6ff'); f_.pack(fill='x', padx=8, pady=1); return f_
        r1 = hang()
        tk.Label(r1, text='🎤 Giọng', **B).pack(side='left', **P)
        self.v_giong = tk.StringVar(value=V.giong_mac_dinh(self.ch))
        self.cb_giong = ttk.Combobox(r1, textvariable=self.v_giong, values=V.GIONG_HIEN, width=32); self.cb_giong.pack(side='left', **P)
        o_tim_giong(self.cb_giong, self.v_giong)
        self.cb_giong.bind('<<ComboboxSelected>>', lambda e: self._luu(), add='+'); self.cb_giong.bind('<<GiongDoi>>', lambda e: self._luu(), add='+')
        ttk.Button(r1, text='🔊 Nghe thử', command=self.nghe_thu).pack(side='left', **P)
        ttk.Button(r1, text='✨ Hiệu ứng…', command=self.hieu_ung).pack(side='left', **P)
        ttk.Button(r1, text='⚙ Vbee / tùy chọn…', command=self.cai_dat).pack(side='left', **P)

        r2 = hang()
        tk.Label(r2, text='🎵 Nhạc nền', **B).pack(side='left', **P)
        ttk.Button(r2, text='Chọn…', command=self.menu_nhac).pack(side='left', **P)
        self.l_nhac = tk.Label(r2, text='', bg='#f2f6ff', fg=mau_C['dau2'], font=('Segoe UI', 9), width=20, anchor='w'); self.l_nhac.pack(side='left', **P)
        tk.Label(r2, text='🔉', bg='#f2f6ff').pack(side='left')
        self.v_am = tk.IntVar(value=int(self.ch.get('am_nhac', 12)))
        ttk.Spinbox(r2, from_=0, to=100, increment=2, width=4, textvariable=self.v_am, command=self._luu).pack(side='left')
        tk.Label(r2, text='%   ', bg='#f2f6ff', fg=mau_C['mo'], font=('Segoe UI', 8)).pack(side='left')
        tk.Label(r2, text='🖼 Ảnh', **B).pack(side='left', **P)
        ttk.Button(r2, text='🌐 Ảnh mạng…', style='Xanh.TButton', command=lambda: self.chon_anh(tu_tim=True)).pack(side='left', **P)
        ttk.Button(r2, text='🖼 Chọn ảnh…', command=self.chon_anh).pack(side='left', **P)
        self.l_anh = tk.Label(r2, text='', bg='#f2f6ff', fg=mau_C['dau2'], font=('Segoe UI', 9), anchor='w'); self.l_anh.pack(side='left', fill='x', expand=True, **P)

        r3 = hang()   # gop 'Che do luu' + 'Luu vao' + 'Noi dung doc' vao 1 hang cho gon
        tk.Label(r3, text='💾 Chế độ lưu', **B).pack(side='left', **P)
        self.v_cl = tk.StringVar(value=self.ch.get('vd_chat_luong') if self.ch.get('vd_chat_luong') in V.CHAT_LUONG else V.CL_MAC_DINH)
        cb = ttk.Combobox(r3, textvariable=self.v_cl, values=list(V.CHAT_LUONG), state='readonly', width=30); cb.pack(side='left', **P)
        cb.bind('<<ComboboxSelected>>', lambda e: self._luu())
        tk.Label(r3, text=' Lưu vào', **B).pack(side='left', **P)
        self.v_noi = tk.StringVar(value=self.ch.get('vd_noi_luu') if self.ch.get('vd_noi_luu') in NOI_LUU else NOI_LUU[0])
        cb = ttk.Combobox(r3, textvariable=self.v_noi, values=NOI_LUU, state='readonly', width=24); cb.pack(side='left', **P)
        cb.bind('<<ComboboxSelected>>', lambda e: self._luu())
        tk.Label(r3, text=' 📖 Đọc', **B).pack(side='left', **P)
        self.v_nd = tk.StringVar(value=self.ch.get('vd_noi_dung') if self.ch.get('vd_noi_dung') in NOI_DUNG else NOI_DUNG[0])
        cb = ttk.Combobox(r3, textvariable=self.v_nd, values=NOI_DUNG, state='readonly', width=22); cb.pack(side='left', fill='x', expand=True, **P)
        cb.bind('<<ComboboxSelected>>', lambda e: self._luu())
        tk.Frame(self.than, bg='#f2f6ff', height=4).pack(fill='x')
        self._an_hien(dau=True); self._hien_nhac(); self.nap(None)
        if not os.path.exists(V.VBEE_FILE): self.f.after(4000, self._tu_lay_giong)   # lan dau: tu lay du danh sach giong Vbee cua tai khoan

    def _tu_lay_giong(self):
        import video_ngan as V
        def t():
            try:
                k = self._khoa_giong(); n = V.lay_giong_vbee(k['vbee_app'], k['vbee_token'], lambda s: None)
                V.GIONG_HIEN[:] = V._nap_vbee() + ['Không đọc']
                self.app.ui(lambda: self.cb_giong.configure(values=V.GIONG_HIEN)); self.app.log(f'🎤 Đã tải {n} giọng Vbee cho phần làm video')
            except Exception as e: self.app.log(f'  (chưa tải được danh sách giọng Vbee: {D.rut(str(e), 80)} – dùng danh sách sẵn có)')
        threading.Thread(target=t, daemon=True).start()

    def grid(self, **kw): self.f.grid(**kw); return self

    # ---------- tien ich ----------
    def _an_hien(self, dau=False):
        if not dau: self.v_mo.set(not self.v_mo.get()); self.ch['vd_mo_khung'] = self.v_mo.get()
        if self.v_mo.get(): self.than.pack(fill='x', before=self.r4); self.b_mo.configure(text='▾ 🎬 LÀM VIDEO TỪ BÀI NÀY')
        else: self.than.pack_forget(); self.b_mo.configure(text='▸ 🎬 LÀM VIDEO TỪ BÀI NÀY  (bấm để mở cài đặt)')

    def _luu(self):
        try: am = max(0, min(100, int(self.v_am.get())))
        except Exception: am = 12
        self.ch.update(giong=self.v_giong.get(), am_nhac=am, vd_chat_luong=self.v_cl.get(), vd_noi_dung=self.v_nd.get(),
                       vd_noi_luu=self.v_noi.get(), vd_kieu_fb=self.v_kieu_fb.get())
        try: D.ghi_json(self.ch_file, self.ch)
        except Exception: pass

    def _khoa_giong(self):
        return {'vbee_app': (self.ch.get('vbee_app') or D.VBEE_APP_MAC_DINH).strip(), 'vbee_token': (self.ch.get('vbee_token') or D.VBEE_TOKEN_MAC_DINH).strip(),
                'chi_vbee': self.ch.get('chi_vbee', False), 'fpt': '', 'zalo': '', 'toc_do': (self.ch.get('hieu_ung') or {}).get('toc_do', 1.0)}

    def _tt(self, s, mau=None): self.l_tt.configure(text=s, fg=mau or self.C['mo'])

    def _hien_nhac(self):
        n = self.ch.get('nhac_video', '')
        if n and os.path.isdir(n): t = f'📁 {os.path.basename(n)} (ngẫu nhiên)'
        elif n and os.path.isfile(n): t = '🎵 ' + os.path.basename(n)
        else: t = '(không nhạc)'
        self.l_nhac.configure(text=D.rut(t, 26))

    def _hien_anh(self):
        r = self.r or {}
        ds = [p for p in r.get('vd_anh') or [] if os.path.exists(p)]
        if not ds: t = '🤖 Tự động'
        else: t = f"✅ {len(ds)} ảnh · " + ('✋ đúng thứ tự' if r.get('vd_xep') == 'tay' else '🤖 AI xếp')
        self.l_anh.configure(text=t)

    def nap(self, r):
        """Goi khi chon 1 bai ben trai."""
        self.r = r; self._hien_anh()
        v = (r or {}).get('video', '')
        co = bool(v) and os.path.exists(v)
        for b in (self.b_xem, self.b_tm, self.b_luu, self.b_fb): b.configure(state='normal' if co else 'disabled')
        if r is None: self._tt('Chọn 1 bài bên trái để làm video')
        elif co:
            mb = os.path.getsize(v) / 1048576
            self._tt(f'🎬 Đã có video: {os.path.basename(v)} · {_giay(v)} · {mb:.1f} MB' + (f" · {r.get('video_cl', '')}" if r.get('video_cl') else ''), self.C['xanh'])
        else: self._tt('Chưa có video – chọn giọng, ảnh, nhạc, chế độ lưu rồi bấm 🎬 Tạo video bài này')
        self.dem_tich()

    def dem_tich(self):
        n = len(getattr(self.app, 'tich_kq', ()) or ())
        self.b_lo.configure(text=f'🎬 Video {n} bài đã tích' if n else '🎬 Video các bài đã tích')

    # ---------- giong ----------
    def nghe_thu(self):
        import video_ngan as V
        self._luu(); g = V.GIONG.get(self.v_giong.get(), '')
        if not g: return self._tt('Đang chọn "Không đọc" – chọn 1 giọng trước.', self.C['do'])
        cau = 'Khối ngoại bán ròng mạnh, VN-Index vẫn giữ vững vùng một nghìn sáu trăm điểm.'
        if self.r:
            ds = tach_bai(self.app.t_bai.get('1.0', 'end'))
            if ds: cau = D.rut(ds[0], 160)
        self._tt(f'🔊 Đang tạo giọng thử: {self.v_giong.get()}…')
        def w():
            import tempfile
            tm = tempfile.mkdtemp(prefix='nghe_thu_')
            try:
                out = V.doc_giong([{'doc': cau}], g, tm, self._khoa_giong(), self.app.log)
                out = [p for p in (out or []) if p and os.path.exists(p)]
                if not out: return self.app.ui(lambda: self._tt('✗ Không tạo được giọng thử – xem nhật ký', self.C['do']))
                dich = os.path.join(D.ANH_DIR, 'nghe_thu.mp3'); os.makedirs(D.ANH_DIR, exist_ok=True); shutil.copy2(out[0], dich)
                self.app.ui(lambda: self._tt(f'🔊 Đang phát giọng thử: {self.v_giong.get()}', self.C['xanh']))
                try: os.startfile(dich)
                except Exception: pass
            except Exception as e:
                m = str(e); self.app.log('✗ Giọng thử lỗi: ' + m); self.app.ui(lambda: self._tt('✗ ' + D.rut(m, 120), self.C['do']))
            finally: shutil.rmtree(tm, ignore_errors=True)
        threading.Thread(target=w, daemon=True).start()

    # ---------- nhac ----------
    def menu_nhac(self):
        m = tk.Menu(self.f, tearoff=0)
        n = self.ch.get('nhac_video', '')
        m.add_command(label='Đang dùng: ' + (os.path.basename(n) if n else '(không nhạc)'), state='disabled'); m.add_separator()
        m.add_command(label='🎵 Chọn 1 bài nhạc (mp3, m4a, wav)…', command=self._chon_bai_nhac)
        m.add_command(label='📁 Chọn thư mục nhạc – mỗi video lấy ngẫu nhiên 1 bài…', command=self._chon_tm_nhac)
        if n and os.path.isfile(n): m.add_command(label='▶ Nghe bài đang chọn', command=lambda: os.startfile(n))
        m.add_command(label='✕ Không dùng nhạc nền', command=lambda: self._dat_nhac(''))
        try: m.tk_popup(self.f.winfo_pointerx(), self.f.winfo_pointery())
        finally: m.grab_release()

    def _dat_nhac(self, p):
        self.ch['nhac_video'] = p; self._luu(); self._hien_nhac()
        self.app.log('🎵 Nhạc nền video: ' + (os.path.basename(p) if p else 'không dùng'))

    def _chon_bai_nhac(self):
        p = filedialog.askopenfilename(title='Chọn nhạc nền cho video', filetypes=[('Nhạc', '*.mp3 *.m4a *.wav *.aac *.ogg'), ('Tất cả', '*.*')])
        if p: self._dat_nhac(p)

    def _chon_tm_nhac(self):
        p = filedialog.askdirectory(title='Thư mục nhạc nền – mỗi video lấy ngẫu nhiên 1 bài')
        if not p: return
        n = len([f for f in os.listdir(p) if f.lower().endswith(DUOI_NHAC)])
        if not n: return messagebox.showwarning('Không có nhạc', 'Thư mục này không có file nhạc (.mp3 / .m4a / .wav).')
        self._dat_nhac(p)

    # ---------- anh ----------
    def _b_cua(self, r):
        ve = r.get('ve') or {}
        b = dict(ve.get('b') or {})
        b.setdefault('tieude', ve.get('tieude') or r.get('tieude', '')); b.setdefault('url', r.get('url', ''))
        b.setdefault('nguon', ''); b.setdefault('sapo', ''); b.setdefault('doan', [])
        b['goc'] = ' '.join([r.get('tieude', '')] + list(ve.get('y') or []))
        return b

    def chon_anh(self, tu_tim=False):
        """Cua so chon anh video. tu_tim=True (nut 🌐 Anh mang): mo xong TU QUET anh mang ngay, AI cham diem tung anh."""
        r = self.r
        if r is None: return messagebox.showinfo('Ảnh video', 'Chọn 1 bài ở bên trái trước.')
        if self.app.ban: return messagebox.showinfo('Ảnh video', 'Đang bận, chờ xong việc hiện tại.')
        b = self._b_cua(r)
        import anh_mang
        anh_mang.NGUON_BAN_TIN = self.ch.get('nguon') or D.BAN_TIN_MAC_DINH
        ve = r.get('ve') or {}
        cau = list(dict.fromkeys(x for x in [r.get('tieude', ''), ve.get('tieude', '')] + list(ve.get('y') or []) if x and len(x) > 12)) or [r.get('tieude', '')]
        lan = {'i': r.get('_vd_lan_tim', -1)}
        chu_de = f"{r.get('tieude', '')}. {'; '.join(ve.get('y') or [])}"; key = self.khoa()
        def tim_them():
            """Quet anh mang (bao cung su kien, ban tin, Wikimedia) theo lan luot tung y cua bai -> AI xem + cham diem -> anh hop truoc."""
            import anh_mang_chon as AM
            lan['i'] += 1; r['_vd_lan_tim'] = lan['i']; q = cau[lan['i'] % len(cau)][:150]
            self.app.log(f'🌐 Quét ảnh mạng cho video theo: {D.rut(q, 70)}')
            web = anh_mang.tim_anh_mang({'tieude': q, 'url': b.get('url', ''), 'goc': b['goc']}, self.app.log, toi_da=10)
            ds_ = AM.tai_anh(web, b.get('url', ''), self.app.log) if web else []
            ds_ = AM.cham_diem(ds_, chu_de, key, self.app.log)
            hop = [x for x in ds_ if x.get('diem', AM.NGUONG) >= AM.NGUONG]
            self.app.log(f'🌐 Ảnh mạng: {len(hop)}/{len(ds_)} ảnh AI chấm hợp bài' + (' (ảnh chấm thấp vẫn để cuối danh sách)' if len(hop) < len(ds_) else ''))
            out = [{'p': x['p'], 'chu_thich': '🌐 ' + (f"⭐{x['diem']}/10 · " if 'diem' in x else '') + (x.get('chu_thich') or 'ảnh mạng')}
                   for x in sorted(ds_, key=lambda a: -a.get('diem', 5))]
            kho = r.setdefault('vd_anh_mang', [])                      # nho anh mang da tim -> mo lai khong phai quet lai
            for x in out:
                if x['p'] not in {y['p'] for y in kho}: kho.append(x)
            r['vd_anh_mang'] = kho[-40:]
            return out
        def viec():
            import anh_video
            ds = []
            if r.get('anh') and os.path.exists(r['anh']): ds.append({'p': r['anh'], 'chu_thich': '🖼 ảnh bài đã vẽ (4:5)'})
            if not b.get('anh_ds') and b.get('url', '').startswith('http'):
                try: b['anh_ds'] = (D.lay_bai(b['url']) or {}).get('anh_ds') or []
                except Exception as e: self.app.log(f'  không đọc lại được bài gốc: {D.rut(str(e), 80)}')
            for a in anh_video.tai_anh_bai(b, self.app.log, toi_da=20): ds.append({'p': a['p'], 'chu_thich': '📰 ' + (a.get('chu_thich') or 'ảnh trong bài gốc')})
            cu = [p for p in r.get('vd_anh') or [] if os.path.exists(p)]
            ds += [{'p': p, 'chu_thich': '🎬 đã chọn lần trước'} for p in cu if p not in {x['p'] for x in ds}]
            ds += [x for x in r.get('vd_anh_mang') or [] if os.path.exists(x.get('p', '')) and x['p'] not in {y['p'] for y in ds}]   # anh mang da tim lan truoc
            self.app.log(f'🖼 {len(ds)} ảnh sẵn có cho video (bấm 🌐 Tìm thêm trên mạng nếu thiếu)')
            def mo():
                import dung_chi_tiet
                def xong(chon, bo, chinh):
                    if chinh and chinh in chon: chon = [chinh] + [p for p in chon if p != chinh]
                    r['vd_anh'] = chon; r['vd_xep'] = dlg.v_xep.get(); self.app._luu_kq(); self._hien_anh()
                    self._tt(f'✅ Video sẽ dùng {len(chon)} ảnh – ' + ('đúng thứ tự mình xếp' if r['vd_xep'] == 'tay' else 'AI xếp ảnh hợp từng đoạn') + ' · bấm 🎬 Tạo video', self.C['xanh'])
                dlg = dung_chi_tiet.ChonAnh(self.app, ds, xong, '🎬 Ảnh cho VIDEO – ' + D.rut(r.get('tieude', ''), 60), tim_them=tim_them,
                                            chon_mac_dinh=False, xep=r.get('vd_xep') or 'ai')
                for p in cu:
                    x = next((y for y in dlg.ds if y['p'] == p), None)
                    if x: x['v'].set(True)
                dlg.l_tt.configure(text='BẤM VÀO ẢNH để chọn (viền xanh + số) · ⭐ = ảnh cảnh MỞ ĐẦU video · không chọn ảnh nào = tool tự lấy ảnh')
                if tu_tim: dlg.after(300, dlg._tim)              # nut 🌐 Anh mang: quet ngay, anh moi hien o cuoi (⭐ diem AI)
            self.app.ui(mo)
        self.app.chay_nen(viec, 'Đang mở ảnh cho video…' + (' (sau đó tự quét ảnh mạng)' if tu_tim else ''))

    # ---------- tuy chon ----------
    def hieu_ung(self):
        import dung_chi_tiet
        dung_chi_tiet.HieuUng(self.app, self.ch, self._luu)

    def cai_dat(self):
        import video_ngan as V
        w = tk.Toplevel(self.app); w.title('⚙ Giọng Vbee / tùy chọn video'); w.resizable(False, False); w.transient(self.app)
        f = ttk.Frame(w, padding=14); f.pack(fill='both')
        v_app = tk.StringVar(value=self.ch.get('vbee_app', '')); v_tok = tk.StringVar(value=self.ch.get('vbee_token', ''))
        ttk.Label(f, text='Vbee App ID').grid(row=0, column=0, sticky='w', pady=3); ttk.Entry(f, textvariable=v_app, width=60).grid(row=0, column=1, pady=3)
        ttk.Label(f, text='Vbee Token').grid(row=1, column=0, sticky='w', pady=3); ttk.Entry(f, textvariable=v_tok, width=60, show='•').grid(row=1, column=1, pady=3)
        ttk.Label(f, text='Để trống = dùng App ID / Token có sẵn của tool. Lấy ở studio.vbee.vn/apps → Tích hợp API.', foreground='#666').grid(row=2, column=1, sticky='w')
        v_chi = tk.BooleanVar(value=self.ch.get('chi_vbee', False))
        ttk.Checkbutton(f, text='Chỉ dùng Vbee (Vbee lỗi thì KHÔNG dựng video; bỏ tick = tạm đọc bằng giọng Microsoft)', variable=v_chi).grid(row=3, column=0, columnspan=2, sticky='w', pady=(8, 2))
        v_mang = tk.BooleanVar(value=self.ch.get('vd_tim_mang', True))
        ttk.Checkbutton(f, text='Bài ít ảnh → tự tìm thêm ảnh liên quan trên mạng', variable=v_mang).grid(row=4, column=0, columnspan=2, sticky='w', pady=2)
        v_dau = tk.BooleanVar(value=self.ch.get('vd_anh_bai_dau', True))
        ttk.Checkbutton(f, text='Cảnh mở đầu dùng ẢNH BÀI đã vẽ (ảnh 4:5 có tiêu đề) khi không chọn ảnh tay', variable=v_dau).grid(row=5, column=0, columnspan=2, sticky='w', pady=2)
        l = ttk.Label(f, text=f'Đang có {len(V.GIONG_HIEN) - 1} giọng trong danh sách.', foreground='#1a5fb4'); l.grid(row=7, column=0, columnspan=2, sticky='w', pady=(8, 0))
        def luu():
            self.ch.update(vbee_app=v_app.get().strip(), vbee_token=v_tok.get().strip(), chi_vbee=v_chi.get(), vd_tim_mang=v_mang.get(), vd_anh_bai_dau=v_dau.get()); self._luu()
        def lay():
            luu(); l.configure(text='⏳ Đang lấy danh sách giọng Vbee…')
            def t():
                try:
                    k = self._khoa_giong(); n = V.lay_giong_vbee(k['vbee_app'], k['vbee_token'], self.app.log)
                    V.GIONG_HIEN[:] = V._nap_vbee() + ['Không đọc']
                    def xong():
                        self.cb_giong.configure(values=V.GIONG_HIEN)
                        if w.winfo_exists(): l.configure(text=f'✓ Đã lấy {n} giọng Vbee – gõ tên giọng ở ô 🎤 Giọng để tìm')
                    self.app.ui(xong)
                except Exception as e:
                    m = str(e); self.app.ui(lambda: w.winfo_exists() and l.configure(text='✗ ' + D.rut(m, 120)))
            threading.Thread(target=t, daemon=True).start()
        fb = ttk.Frame(f); fb.grid(row=6, column=0, columnspan=2, sticky='w', pady=(10, 0))
        ttk.Button(fb, text='🎙 Lấy danh sách giọng Vbee', command=lay).pack(side='left')
        ttk.Button(fb, text='💾 Lưu & đóng', style='Vang.TButton', command=lambda: (luu(), w.destroy())).pack(side='left', padx=8)

    # ---------- tao video ----------
    def _duong_ra(self, r, hoi):
        """Duong dan file video cuoi cung."""
        ten = re.sub(r'[\\/:*?"<>|\n]+', ' ', D.rut(r.get('tieude', '') or 'video', 60)).strip() or 'video'
        if hoi:
            return filedialog.asksaveasfilename(title='Lưu video', defaultextension='.mp4', initialfile=ten + '.mp4', filetypes=[('Video MP4', '*.mp4')])
        f = r.get('file') or ''
        if f and os.path.isdir(os.path.dirname(f)):
            d = os.path.dirname(f); m = re.match(r'(\d{4}_\d+)_', os.path.basename(f)); goc = (m.group(1) if m else time.strftime('%H%M')) + '_video'
        else:
            d = os.path.join(self.ch.get('thu_muc') or os.path.join(D.HERE, 'Ban_tin_tong_hop'), dt.date.today().strftime('%Y-%m-%d')); goc = time.strftime('%H%M') + '_video'
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, goc + '.mp4'); i = 2
        while os.path.exists(p): p = os.path.join(d, f'{goc}{i}.mp4'); i += 1
        return p

    def _kw(self, r, chu, out, log):
        """Tham so cho video_ngan.chay_rieng (chay o luong nen)."""
        import video_ngan as V, pexels
        pexels.KHOA = pexels.khoa_hop_le(self.ch.get('pexels_key') or D.KHOA_ANH_MAC_DINH)
        key = self.khoa(); nd = self.ch.get('vd_noi_dung') or NOI_DUNG[0]
        tieu = (r.get('ve') or {}).get('tieude') or r.get('tieude', '')
        kb = []
        if nd != NOI_DUNG[0]:
            giay = 30 if '30' in nd else 60
            try: log(f'✨ Gemini rút bài thành kịch bản Reels ~{giay} giây…'); kb = kich_ban_ai(chu, tieu, giay, key, log); log(f'✓ Kịch bản {len(kb)} cảnh')
            except Exception as e: log(f'✗ Gemini viết kịch bản lỗi ({D.rut(str(e), 100)}) → đọc đúng bài'); kb = []
        if not kb: kb = kich_ban_bai(chu)
        if not kb: raise RuntimeError('bài trống – không có gì để đọc')
        log(f'📖 Video {len(kb)} cảnh · giọng {self.ch.get("giong", "")} · {self.ch.get("vd_chat_luong") or V.CL_MAC_DINH}')
        b = self._b_cua(r)
        chon = [p for p in r.get('vd_anh') or [] if os.path.exists(p)]
        tay = r.get('vd_xep') == 'tay' and chon
        anh_bai = r.get('anh') if (r.get('anh') and os.path.exists(r['anh'])) else ''
        ke_tay = None
        if not chon and anh_bai and self.ch.get('vd_anh_bai_dau', True): ke_tay = [anh_bai] + [None] * (len(kb) - 1)
        if chon and not tay: b['khong_tim_mang'] = True
        return dict(b=b, tt={}, out=out, key=key, kb_san=kb, giong=V.GIONG.get(V.giong_mac_dinh(self.ch), ''), khoa_giong=self._khoa_giong(),
                    thu_muc_nen='', thu_muc_nhac=self.ch.get('nhac_video', ''), am_nhac=int(self.ch.get('am_nhac', 12)), nhac_bd=0.0,
                    mau=(r.get('ve') or {}).get('mau') or self.ch.get('mau', 'Xanh navy'), do_toi=70, ten_trang=self.ten_trang(),
                    kieu_nen='', dung_kho_anh=bool(pexels.KHOA), media_them=[] if tay else chon, ke_tay=ke_tay,
                    thu_tu_tay=chon if tay else None, hieu_ung=self.ch.get('hieu_ung'), tim_anh_mang=self.ch.get('vd_tim_mang', True),
                    chat_luong=self.ch.get('vd_chat_luong') or V.CL_MAC_DINH)

    def _mot(self, r, chu, out, log):
        import video_ngan as V
        t0 = time.time()
        p = V.chay_rieng('video_ngan', self._kw(r, chu, out, log), log)
        if not p or not os.path.exists(p): raise RuntimeError('không thấy file video')
        r['video'] = p; r['video_cl'] = (self.ch.get('vd_chat_luong') or V.CL_MAC_DINH).split('(')[0].strip()
        log(f'✓ Video xong: {p} ({_giay(p)}, {os.path.getsize(p) / 1048576:.1f} MB) – mất {round(time.time() - t0)} giây')
        return p

    def _chuan_bi(self):
        self._luu()
        if self.app.ban: messagebox.showinfo('Video', 'Đang bận, chờ xong việc hiện tại.'); return False
        import video_ngan as V
        if not V.GIONG.get(V.giong_mac_dinh(self.ch), '') and not messagebox.askyesno('Video', 'Đang chọn "Không đọc" – video sẽ không có giọng. Vẫn làm?'): return False
        return True

    def tao(self):
        r = self.r
        if r is None: return messagebox.showinfo('Video', 'Chọn 1 bài ở bên trái trước.')
        if not self._chuan_bi(): return
        chu = self.app.t_bai.get('1.0', 'end').strip()          # doc DUNG noi dung dang hien (ke ca da sua tay)
        if not chu: return messagebox.showinfo('Video', 'Bài trống.')
        out = self._duong_ra(r, self.v_noi.get() == NOI_LUU[1])
        if not out: return
        self._tt('⏳ Đang dựng video (1–3 phút)… xem tiến độ ở thanh dưới', self.C['dau'])
        def viec():
            self._mot(r, chu, out, self.app.log); self.app._luu_kq()
            def xong():
                self.app.nap_luu()
                if self.r is r: self.nap(r)
                self.app.bell()
            self.app.ui(xong)
        def loi(e):
            m = str(e); self.app.ui(lambda: self._tt('✗ Chưa dựng được video: ' + D.rut(m, 110), self.C['do']))
            if 'Vbee' in m: self.app.ui(lambda: messagebox.showwarning('Giọng Vbee lỗi', m + '\n\nKiểm tra mạng / App ID + Token ở ⚙ Giọng Vbee, hoặc bỏ tick "Chỉ dùng Vbee".'))
        self.app.chay_nen(viec, '🎬 Đang dựng video…', loi_cb=loi)

    def tao_lo(self):
        ids = list(getattr(self.app, 'tich_kq', ()) or ())
        rs = [r for r in self.app.kq if r.get('id') in ids]
        if not rs: return messagebox.showinfo('Video', 'Tích ô ☐ ở cột ✓ các bài cần làm video trước.')
        if not self._chuan_bi(): return
        if self.v_noi.get() == NOI_LUU[1]:
            d = filedialog.askdirectory(title=f'Thư mục lưu {len(rs)} video')
            if not d: return
        else: d = ''
        if not messagebox.askyesno('Video', f'Làm video cho {len(rs)} bài đã tích (mỗi bài 1–3 phút)?\nDùng cùng giọng, nhạc, chế độ lưu đang chọn.'): return
        def viec():
            ok = 0
            for i, r in enumerate(rs, 1):
                if self.app.dung_co: self.app.log('■ Đã dừng làm video'); break
                self.app.log(f'🎬 [{i}/{len(rs)}] {D.rut(r.get("tieude", ""), 70)} – {r.get("noi", "")}')
                if d:
                    ten = re.sub(r'[\\/:*?"<>|\n]+', ' ', D.rut(r.get('tieude', '') or 'video', 50)).strip()
                    out = os.path.join(d, f'{i:02d}_{ten}.mp4')
                else: out = self._duong_ra(r, False)
                try: self._mot(r, r.get('chu', ''), out, self.app.log); ok += 1; self.app._luu_kq()
                except Exception as e: self.app.log(f'✗ Bài {i}: {D.rut(str(e), 200)}')
            self.app.log(f'✓ Xong {ok}/{len(rs)} video')
            self.app.ui(lambda: (self.app.nap_luu(), self.nap(self.r), self.app.bell()))
        self.app.chay_nen(viec, f'🎬 Đang dựng {len(rs)} video…')

    # ---------- sau khi co video ----------
    def _v(self):
        v = (self.r or {}).get('video', '')
        return v if v and os.path.exists(v) else ''

    def xem(self):
        if self._v(): os.startfile(self._v())

    def thu_muc(self):
        if self._v(): subprocess.Popen(f'explorer /select,"{os.path.normpath(self._v())}"')

    def luu_ra(self):
        v = self._v()
        if not v: return
        p = filedialog.asksaveasfilename(title='Lưu bản sao video', defaultextension='.mp4', initialfile=os.path.basename(v), filetypes=[('Video MP4', '*.mp4')])
        if p:
            shutil.copy2(v, p); self._tt('✓ Đã lưu bản sao: ' + p, self.C['xanh'])

    def dang_fb(self):
        v, r = self._v(), self.r
        if not v: return
        if self.app.ban: return messagebox.showinfo('Video', 'Đang bận, chờ xong việc hiện tại.')
        chu = self.app.t_bai.get('1.0', 'end').strip(); kieu = self.v_kieu_fb.get(); self._luu()
        thu = bool(getattr(self.app, 'v_thu', None) and self.app.v_thu.get())
        def viec():
            if kieu == 'Reels': D.dang_reels(D.chu_reels(chu), v, self.app.log, True, thu)
            else: D.dang_tuong(chu, v, self.app.log, True, thu)
            r['tt'] = ('Đã đăng ' if not thu else 'Đã soạn ') + ('Reels' if kieu == 'Reels' else 'FB video'); self.app._luu_kq()
            self.app.ui(lambda: self.app.nap_kq(r.get('id')))
        self.app.chay_nen(viec, f'Đang đăng video {kieu} Facebook…')
