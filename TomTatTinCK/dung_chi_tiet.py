# -*- coding: utf-8 -*-
"""Cua so DUNG CHI TIET – kieu ProShow Gold + CapCut:
- Danh sach canh co ANH THU NHO, chon canh -> bang THUOC TINH CANH ben phai (nhu Slide Options cua ProShow):
  anh/clip, bo cuc, chuyen dong (zoom/lia), chuyen canh rieng, thoi luong, chu tren man hinh, LOI DOC / LONG TIENG (giong AI, file ghi am, im lang),
  cat clip (bat dau tu giay may) + XEM TRUOC khung hinh canh do.
- Thao tac: chen dau / chen cuoi / chen truoc / chen sau, nhan ban, xoa, keo len xuong (moi canh), lay anh tu dong de sua.
- Nhac nen: file, am luong so voi giong, bat dau tu giay may."""
import os, threading, subprocess, hashlib, tempfile
import tkinter as tk
from tkinter import ttk, filedialog, simpledialog, messagebox

LA_CLIP = ('.mp4', '.mov', '.m4v', '.webm', '.avi', '.mkv')
LOAI_FILE = [('Ảnh hoặc clip', '*.jpg *.jpeg *.png *.webp *.mp4 *.mov *.m4v'), ('Tất cả', '*.*')]
CHUYEN_CANH = [('Theo cài đặt chung', ''), ('Mờ dần', 'mo'), ('Trượt ngang', 'truot'), ('Trượt lên', 'truot_doc'), ('Phóng to', 'phong'), ('Cắt thẳng (không hiệu ứng)', 'cat')]
CHUYEN_DONG = [('Tự động (zoom nhẹ)', 'tu_dong'), ('Zoom vào', 'zoom_vao'), ('Zoom ra', 'zoom_ra'), ('Lia sang trái', 'lia_trai'),
               ('Lia sang phải', 'lia_phai'), ('Lia lên', 'lia_len'), ('Lia xuống', 'lia_xuong'), ('Đứng yên', 'dung_yen')]
BO_CUC = [('Thẻ ảnh giữa + nền mờ', 'the'), ('Phủ kín màn hình', 'phu')]
LONG_TIENG = ['Giọng AI đọc lời bên dưới', 'File ghi âm của mình', 'Im lặng (không đọc)']
TEN = lambda ds, k: next((t for t, v in ds if v == (k or ds[0][1])), ds[0][0])
MA = lambda ds, t: dict(ds).get(t, ds[0][1])
THU_NHO = os.path.join(tempfile.gettempdir(), 'dct_thu_nho'); os.makedirs(THU_NHO, exist_ok=True)


def la_clip(p): return bool(p) and p.lower().endswith(LA_CLIP)


def anh_dai_dien(p):
    """Anh dung de ve thu nho / xem truoc: anh -> chinh no; clip -> trich 1 khung hinh."""
    if not p or not os.path.exists(p): return ''
    if not la_clip(p): return p
    out = os.path.join(THU_NHO, hashlib.md5(p.encode()).hexdigest()[:12] + '.jpg')
    if not os.path.exists(out):
        try:
            import ffmpeg_tim
            subprocess.run([ffmpeg_tim.ffmpeg(), '-y', '-loglevel', 'error', '-ss', '0.5', '-i', p, '-frames:v', '1', '-vf', 'scale=480:-1', out],
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), timeout=30)
        except Exception: return ''
    return out if os.path.exists(out) else ''


class CatAm(tk.Toplevel):
    """Cat doan ghi am: song am + 2 moc KEO duoc (bat dau / ket thuc), nghe thu doan da chon."""
    def __init__(self, master, p, bd=0.0, kt=None, xong=None):
        super().__init__(master); self.title('✂ Cắt đoạn ghi âm – ' + os.path.basename(p)); self.resizable(False, False)
        self.p, self.xong = p, xong
        try:
            import ffmpeg_tim; self.dai = float(ffmpeg_tim.do_dai(p) or 0)
        except Exception: self.dai = 0
        if self.dai <= 0: self.dai = 60.0
        self.W, self.H = 760, 140
        self.cv = tk.Canvas(self, width=self.W, height=self.H, bg='#101820', highlightthickness=0); self.cv.pack(padx=8, pady=8)
        self.bd = tk.DoubleVar(value=max(0.0, min(bd or 0.0, self.dai))); self.kt = tk.DoubleVar(value=min(self.dai, kt or self.dai))
        f = ttk.Frame(self); f.pack(fill='x', padx=8)
        ttk.Label(f, text='Bắt đầu (giây):').pack(side='left')
        ttk.Spinbox(f, from_=0, to=self.dai, increment=0.1, textvariable=self.bd, width=7, command=self.ve).pack(side='left', padx=4)
        ttk.Label(f, text='Kết thúc (giây):').pack(side='left', padx=(12, 0))
        ttk.Spinbox(f, from_=0, to=self.dai, increment=0.1, textvariable=self.kt, width=7, command=self.ve).pack(side='left', padx=4)
        self.l = ttk.Label(f, text=''); self.l.pack(side='left', padx=10)
        fb = ttk.Frame(self); fb.pack(fill='x', padx=8, pady=6)
        ttk.Button(fb, text='▶ Nghe đoạn đã chọn', command=self.nghe).pack(side='left')
        ttk.Button(fb, text='⏹ Dừng', command=self.dung_nghe).pack(side='left', padx=4)
        ttk.Button(fb, text='Lấy cả file', command=lambda: (self.bd.set(0), self.kt.set(round(self.dai, 1)), self.ve())).pack(side='left', padx=4)
        ttk.Button(fb, text='✔ Xong', command=self.ok).pack(side='right'); ttk.Button(fb, text='Hủy', command=self.destroy).pack(side='right', padx=4)
        ttk.Label(self, text='Kéo vạch XANH (bắt đầu) / ĐỎ (kết thúc) trên sóng âm, hoặc gõ số giây.', foreground='#666').pack(padx=8, pady=(0, 8))
        self.mau = self._song()
        self.cv.bind('<Button-1>', self.bam); self.cv.bind('<B1-Motion>', self.keo)
        self.protocol('WM_DELETE_WINDOW', lambda: (self.dung_nghe(), self.destroy()))
        self.ve(); self.transient(master); self.grab_set()

    def _song(self):
        """Doc am thanh -> do cao song am cho tung cot pixel."""
        try:
            import ffmpeg_tim, array
            r = subprocess.run([ffmpeg_tim.ffmpeg(), '-loglevel', 'error', '-i', self.p, '-ac', '1', '-ar', '4000', '-f', 's16le', '-'],
                               capture_output=True, timeout=60, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            a = array.array('h'); a.frombytes(r.stdout[:len(r.stdout) // 2 * 2])
            n = max(1, len(a) // self.W)
            cot = [max((abs(x) for x in a[i * n:(i + 1) * n]), default=0) for i in range(self.W)]
            m = max(cot) or 1
            return [c / m for c in cot]
        except Exception: return [0.3] * self.W

    def _x(self, t): return int(t / self.dai * self.W)
    def _t(self, x): return round(max(0.0, min(self.dai, x / self.W * self.dai)), 1)

    def ve(self):
        try: bd, kt = float(self.bd.get()), float(self.kt.get())
        except Exception: return
        if kt <= bd: kt = min(self.dai, bd + 0.5); self.kt.set(kt)
        cv = self.cv; cv.delete('all'); g = self.H / 2
        x0, x1 = self._x(bd), self._x(kt)
        cv.create_rectangle(x0, 0, x1, self.H, fill='#1f3b2b', outline='')
        for x, h in enumerate(self.mau):
            cv.create_line(x, g - h * g * 0.9, x, g + h * g * 0.9, fill='#7fd1a0' if x0 <= x <= x1 else '#4a5560')
        cv.create_line(x0, 0, x0, self.H, fill='#2e9bff', width=3); cv.create_line(x1, 0, x1, self.H, fill='#ff4d4d', width=3)
        for s in range(0, int(self.dai) + 1, max(1, int(self.dai // 10) or 1)):
            cv.create_text(self._x(s) + 2, self.H - 8, text=f'{s}s', fill='#889', anchor='w', font=('Segoe UI', 7))
        self.l.configure(text=f'Đoạn chọn: {bd:.1f}s → {kt:.1f}s  (dài {kt - bd:.1f}s / cả file {self.dai:.1f}s)')

    def bam(self, e):
        bd, kt = float(self.bd.get()), float(self.kt.get())
        self._keo = 'bd' if abs(e.x - self._x(bd)) <= abs(e.x - self._x(kt)) else 'kt'; self.keo(e)

    def keo(self, e):
        t = self._t(e.x)
        if getattr(self, '_keo', 'bd') == 'bd': self.bd.set(min(t, float(self.kt.get()) - 0.2))
        else: self.kt.set(max(t, float(self.bd.get()) + 0.2))
        self.ve()

    def nghe(self):
        """Cat doan ra file wav tam roi phat (Windows)."""
        self.dung_nghe()
        try:
            import ffmpeg_tim
            out = os.path.join(THU_NHO, 'nghe_thu.wav')
            subprocess.run([ffmpeg_tim.ffmpeg(), '-y', '-loglevel', 'error', '-ss', f'{float(self.bd.get()):.2f}', '-to', f'{float(self.kt.get()):.2f}',
                            '-i', self.p, '-ac', '2', '-ar', '44100', out], timeout=60, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            import winsound; winsound.PlaySound(out, winsound.SND_FILENAME | winsound.SND_ASYNC)
        except ImportError: messagebox.showinfo('Nghe thử', 'Chỉ nghe thử được trên Windows.', parent=self)
        except Exception as e: messagebox.showwarning('Nghe thử', str(e)[:200], parent=self)

    def dung_nghe(self):
        try:
            import winsound; winsound.PlaySound(None, 0)
        except Exception: pass

    def ok(self):
        self.dung_nghe()
        bd, kt = float(self.bd.get()), float(self.kt.get())
        if self.xong: self.xong(round(bd, 2), round(kt, 2) if kt < self.dai - 0.05 else None)
        self.destroy()


class DungChiTiet(tk.Toplevel):
    def __init__(self, master, kb, ch, khi_dung, tieu_de='Dựng chi tiết video', goi_y_tu_dong='tự động', lay_tu_dong=None):
        """kb: [{'chu','doc'}] canh co loi doc. khi_dung(kb, ke_tay, am_nhac, nhac_bd, nhac).
        lay_tu_dong(kb) -> [{'p'}|{'clip'}|None]: (tuy chon) xem truoc anh tool se tu chon de sua/xoa."""
        super().__init__(master)
        self.title(tieu_de + '  (kiểu ProShow / CapCut)'); self.geometry('1420x780'); self.minsize(1100, 600)
        self.ch, self.khi_dung, self.tu_dong, self.lay_tu_dong = ch, khi_dung, goi_y_tu_dong, lay_tu_dong
        self.canh = [dict(c, anh=None, doc=c.get('doc') or c.get('chu') or '') for c in kb]
        self.nhac = ch.get('nhac_rieng_dct') or ch.get('thu_muc_nhac', '')
        self._anh_tk = {}; self._dang_nap = False
        P = dict(padx=4, pady=3)
        st = ttk.Style(self); st.configure('DCT.Treeview', rowheight=58)

        # ===== thanh cong cu =====
        tb = ttk.Frame(self); tb.pack(fill='x', **P)
        nut = [('⏮ Chèn đầu', lambda: self.chen('dau')), ('⬆ Chèn trước', lambda: self.chen('truoc')), ('⬇ Chèn sau', lambda: self.chen('sau')),
               ('⏭ Chèn cuối', lambda: self.chen('cuoi')), ('⧉ Nhân bản', self.nhan_ban), ('✕ Xóa cảnh', self.xoa),
               ('▲ Lên', lambda: self.doi(-1)), ('▼ Xuống', lambda: self.doi(1)), ('🔍 Xem ảnh tự động', self.xem_tu_dong),
               ('🎲 Chuyển cảnh ngẫu nhiên', self.ngau_nhien)]
        for t, f in nut: ttk.Button(tb, text=t, command=f).pack(side='left', padx=2)

        than = ttk.PanedWindow(self, orient='horizontal'); than.pack(fill='both', expand=True, **P)
        # ===== danh sach canh (co anh thu nho) =====
        fr = ttk.Frame(than); than.add(fr, weight=3)
        self.tv = ttk.Treeview(fr, columns=('so', 'giay', 'chu', 'hieu'), show='tree headings', selectmode='browse', style='DCT.Treeview')
        self.tv.heading('#0', text='Ảnh'); self.tv.column('#0', width=110, stretch=False)
        for c, w, t in (('so', 60, '#'), ('giay', 90, 'Thời lượng'), ('chu', 520, 'Lời đọc / chữ'), ('hieu', 230, 'Chuyển cảnh · chuyển động')):
            self.tv.heading(c, text=t); self.tv.column(c, width=w, anchor='w' if c in ('chu', 'hieu') else 'center', stretch=c == 'chu')
        sb = ttk.Scrollbar(fr, orient='vertical', command=self.tv.yview); self.tv.configure(yscrollcommand=sb.set)
        self.tv.pack(side='left', fill='both', expand=True); sb.pack(side='left', fill='y')
        self.tv.bind('<<TreeviewSelect>>', lambda e: self.nap_thuoc_tinh())

        # ===== bang thuoc tinh canh =====
        pr = ttk.LabelFrame(than, text='Thuộc tính cảnh đang chọn'); than.add(pr, weight=2)
        self.l_xem = tk.Label(pr, text='(chọn 1 cảnh)', bg='#222', fg='#ddd', width=27, height=15); self.l_xem.grid(row=0, column=0, rowspan=9, sticky='n', padx=6, pady=4)
        g = ttk.Frame(pr); g.grid(row=0, column=1, sticky='nwe', padx=4)
        pr.columnconfigure(1, weight=1)
        r = 0
        def nhan(t):
            nonlocal r; ttk.Label(g, text=t).grid(row=r, column=0, sticky='w', pady=2)
        nhan('Ảnh / clip:')
        fa = ttk.Frame(g); fa.grid(row=r, column=1, sticky='w')
        ttk.Button(fa, text='Chọn…', command=self.chon_anh).pack(side='left'); ttk.Button(fa, text='Tự động', command=self.bo_anh).pack(side='left', padx=2)
        self.l_anh = ttk.Label(g, text='', foreground='#555', wraplength=330); r += 1; self.l_anh.grid(row=r, column=0, columnspan=2, sticky='w'); r += 1
        nhan('Bố cục:'); self.v_bc = tk.StringVar(); ttk.Combobox(g, textvariable=self.v_bc, values=[t for t, _ in BO_CUC], state='readonly', width=26).grid(row=r, column=1, sticky='w'); r += 1
        nhan('Chuyển động:'); self.v_cd = tk.StringVar(); ttk.Combobox(g, textvariable=self.v_cd, values=[t for t, _ in CHUYEN_DONG], state='readonly', width=26).grid(row=r, column=1, sticky='w'); r += 1
        nhan('Chuyển cảnh vào:'); self.v_cc = tk.StringVar(); ttk.Combobox(g, textvariable=self.v_cc, values=[t for t, _ in CHUYEN_CANH], state='readonly', width=26).grid(row=r, column=1, sticky='w'); r += 1
        nhan('Thời lượng (giây):'); self.v_giay = tk.DoubleVar(); ff = ttk.Frame(g); ff.grid(row=r, column=1, sticky='w')
        ttk.Spinbox(ff, from_=0, to=60, increment=0.5, textvariable=self.v_giay, width=6).pack(side='left'); ttk.Label(ff, text=' 0 = theo độ dài giọng đọc', foreground='#777').pack(side='left'); r += 1
        nhan('Clip bắt đầu từ giây:'); self.v_cbd = tk.DoubleVar(); ttk.Spinbox(g, from_=0, to=600, increment=0.5, textvariable=self.v_cbd, width=6).grid(row=r, column=1, sticky='w'); r += 1
        nhan('Lồng tiếng:'); self.v_lt = tk.StringVar(); fl = ttk.Frame(g); fl.grid(row=r, column=1, sticky='w')
        ttk.Combobox(fl, textvariable=self.v_lt, values=LONG_TIENG, state='readonly', width=26).pack(side='left')
        ttk.Button(fl, text='File ghi âm…', command=self.chon_am).pack(side='left', padx=2)
        ttk.Button(fl, text='✂ Cắt đoạn…', command=self.cat_am).pack(side='left', padx=2); r += 1
        self.l_am = ttk.Label(g, text='', foreground='#555'); self.l_am.grid(row=r, column=1, sticky='w'); r += 1
        ttk.Label(g, text='Lời đọc (giọng AI đọc đúng câu này):').grid(row=r, column=0, columnspan=2, sticky='w'); r += 1
        self.t_doc = tk.Text(g, height=4, width=48, wrap='word', font=('Segoe UI', 10)); self.t_doc.grid(row=r, column=0, columnspan=2, sticky='we'); r += 1
        ttk.Label(g, text='Chữ trên màn hình (để trống = giống lời đọc; gõ "-" = không chữ):').grid(row=r, column=0, columnspan=2, sticky='w'); r += 1
        self.t_chu = tk.Text(g, height=3, width=48, wrap='word', font=('Segoe UI', 10)); self.t_chu.grid(row=r, column=0, columnspan=2, sticky='we'); r += 1
        fb = ttk.Frame(g); fb.grid(row=r, column=0, columnspan=2, sticky='w', pady=4)
        ttk.Button(fb, text='✔ Áp dụng cho cảnh này', command=self.ap_dung).pack(side='left')
        ttk.Button(fb, text='Áp chuyển cảnh/động cho TẤT CẢ', command=self.ap_tat_ca).pack(side='left', padx=4)
        ttk.Button(fb, text='👁 Xem trước', command=self.xem_truoc).pack(side='left')

        # ===== nhac nen =====
        fn = ttk.LabelFrame(self, text='🎵 Nhạc nền'); fn.pack(fill='x', **P)
        ttk.Button(fn, text='Chọn nhạc…', command=self.chon_nhac).pack(side='left', **P)
        ttk.Button(fn, text='Không nhạc', command=lambda: self._dat_nhac('')).pack(side='left', **P)
        self.l_nhac = ttk.Label(fn, text='', width=32); self.l_nhac.pack(side='left', **P)
        ttk.Label(fn, text='Âm lượng so với giọng:').pack(side='left', **P)
        self.v_am = tk.IntVar(value=int(ch.get('am_nhac', 12)))
        ttk.Scale(fn, from_=0, to=100, variable=self.v_am, length=200, command=lambda e: self.l_amn.configure(text=f'{self.v_am.get()}%')).pack(side='left')
        self.l_amn = ttk.Label(fn, text=f'{self.v_am.get()}%', width=5); self.l_amn.pack(side='left')
        ttk.Label(fn, text='Nhạc bắt đầu từ giây:').pack(side='left', **P)
        self.v_bd = tk.DoubleVar(value=0.0); ttk.Spinbox(fn, from_=0, to=600, increment=0.5, textvariable=self.v_bd, width=6).pack(side='left')

        fz = ttk.Frame(self); fz.pack(fill='x', **P)
        self.l_tong = ttk.Label(fz, text=''); self.l_tong.pack(side='left', **P)
        ttk.Button(fz, text='Đóng', command=self.destroy).pack(side='right', **P)
        ttk.Button(fz, text='🎬 DỰNG VIDEO', command=self.dung).pack(side='right', **P)
        ttk.Button(fz, text='✨ Hiệu ứng chung…', command=lambda: HieuUng(self, self.ch, lambda: None)).pack(side='right', **P)
        self._dat_nhac(self.nhac); self.ve(0)
        self.transient(master); self.lift(); self.focus_set()

    # ---------------- hien thi ----------------
    def _thu_nho(self, p, w=96, h=54):
        a = anh_dai_dien(p)
        if not a: return ''
        k = (a, w, h)
        if k not in self._anh_tk:
            try:
                from PIL import Image, ImageTk
                im = Image.open(a).convert('RGB'); im.thumbnail((w, h)); self._anh_tk[k] = ImageTk.PhotoImage(im, master=self)
            except Exception: return ''
        return self._anh_tk[k]

    def ve(self, chon=None):
        self.tv.delete(*self.tv.get_children())
        tong = 0.0
        for i, c in enumerate(self.canh):
            im_lang = c.get('im_lang') and not c.get('am_rieng')
            loai = '🎙' if c.get('am_rieng') else ('🔇' if im_lang else '🎤')
            giay = f"{c['giay']:g} s" if c.get('giay') else ('theo giọng' if not im_lang else '3 s')
            tong += c.get('giay') or (3 if im_lang else max(2.8, len(c.get('doc') or '') / 14))
            chu = (c.get('doc') or '') if not im_lang else ('[không đọc] ' + (c.get('chu') or ''))
            hieu = TEN(CHUYEN_CANH, c.get('chuyen')).split(' (')[0] + ' · ' + TEN(CHUYEN_DONG, c.get('chuyen_dong')).split(' (')[0]
            if c.get('bo_cuc') == 'phu': hieu += ' · phủ kín'
            anh = c.get('anh')
            self.tv.insert('', 'end', iid=str(i), text='' if anh else ('  tự động' if not c.get('them') else '  ⚠ chưa có'),
                           image=self._thu_nho(anh) if anh else '', values=(f'{i + 1} {loai}', giay, chu.replace('\n', ' '), hieu))
        if chon is not None and self.canh: chon = max(0, min(chon, len(self.canh) - 1)); self.tv.selection_set(str(chon)); self.tv.see(str(chon))
        self.l_tong.configure(text=f'{len(self.canh)} cảnh · ~{tong:.0f} giây · 🎤 giọng AI  🎙 file ghi âm  🔇 không đọc · '
                                   f'{sum(1 for c in self.canh if c.get("anh"))} cảnh đã có ảnh/clip')

    def _chon(self):
        s = self.tv.selection()
        return int(s[0]) if s else None

    def nap_thuoc_tinh(self):
        i = self._chon()
        if i is None: return
        c = self.canh[i]; self._dang_nap = True
        self.l_anh.configure(text=(os.path.basename(c['anh']) if c.get('anh') else f'(tự động – {self.tu_dong})'))
        self.v_bc.set(TEN(BO_CUC, c.get('bo_cuc'))); self.v_cd.set(TEN(CHUYEN_DONG, c.get('chuyen_dong'))); self.v_cc.set(TEN(CHUYEN_CANH, c.get('chuyen')))
        self.v_giay.set(c.get('giay') or 0); self.v_cbd.set(c.get('clip_bd') or 0)
        self.v_lt.set(LONG_TIENG[1] if c.get('am_rieng') else LONG_TIENG[2] if c.get('im_lang') else LONG_TIENG[0])
        self._am_tam = c.get('am_rieng') or ''; self._am_bd, self._am_kt = c.get('am_bd'), c.get('am_kt'); self._hien_am()
        self.t_doc.delete('1.0', 'end'); self.t_doc.insert('1.0', c.get('doc') or '')
        chu = c.get('chu_rieng')
        self.t_chu.delete('1.0', 'end'); self.t_chu.insert('1.0', '-' if chu == '' else (chu or ''))
        self._dang_nap = False; self.xem_truoc()

    # ---------------- sua canh ----------------
    def ap_dung(self, ve_lai=True):
        i = self._chon()
        if i is None: return
        c = self.canh[i]
        c['bo_cuc'] = MA(BO_CUC, self.v_bc.get()); c['chuyen_dong'] = MA(CHUYEN_DONG, self.v_cd.get()); c['chuyen'] = MA(CHUYEN_CANH, self.v_cc.get())
        try: g = float(self.v_giay.get())
        except Exception: g = 0
        c['giay'] = g if g > 0 else None
        try: c['clip_bd'] = float(self.v_cbd.get()) or None
        except Exception: c['clip_bd'] = None
        c['doc'] = self.t_doc.get('1.0', 'end').strip()
        chu = self.t_chu.get('1.0', 'end').strip()
        c['chu_rieng'] = '' if chu == '-' else (chu or None)
        lt = self.v_lt.get()
        c['am_rieng'] = self._am_tam if lt == LONG_TIENG[1] and self._am_tam else None
        c['am_bd'], c['am_kt'] = (self._am_bd, self._am_kt) if c['am_rieng'] else (None, None)
        c['im_lang'] = lt == LONG_TIENG[2] or (lt == LONG_TIENG[0] and not c['doc'])
        if lt == LONG_TIENG[1] and not self._am_tam: messagebox.showinfo('Lồng tiếng', 'Bấm "File ghi âm…" để chọn file giọng của mày.', parent=self)
        if ve_lai: self.ve(i)

    def ap_tat_ca(self):
        cc, cd = MA(CHUYEN_CANH, self.v_cc.get()), MA(CHUYEN_DONG, self.v_cd.get())
        for c in self.canh: c['chuyen'], c['chuyen_dong'] = cc, cd
        self.ve(self._chon())

    def ngau_nhien(self):
        import random
        for c in self.canh:
            c['chuyen'] = random.choice(['mo', 'truot', 'truot_doc', 'phong'])
            c['chuyen_dong'] = random.choice(['zoom_vao', 'zoom_ra', 'lia_trai', 'lia_phai', 'tu_dong'])
        self.ve(self._chon())

    def chon_anh(self):
        i = self._chon()
        if i is None: return
        p = filedialog.askopenfilename(parent=self, title='Chọn ảnh / clip cho cảnh này', filetypes=LOAI_FILE)
        if p: self.canh[i]['anh'] = p; self.ve(i); self.nap_thuoc_tinh()

    def bo_anh(self):
        i = self._chon()
        if i is None: return
        self.canh[i]['anh'] = None; self.ve(i); self.nap_thuoc_tinh()

    def _hien_am(self):
        if not self._am_tam: return self.l_am.configure(text='')
        doan = '' if not (self._am_bd or self._am_kt) else f"  ✂ {self._am_bd or 0:g}s → {self._am_kt if self._am_kt else 'hết'}{'s' if self._am_kt else ''}"
        self.l_am.configure(text='🎙 ' + os.path.basename(self._am_tam) + doan)

    def chon_am(self):
        p = filedialog.askopenfilename(parent=self, title='Chọn file ghi âm giọng của mày (lồng tiếng cảnh này)',
                                       filetypes=[('Âm thanh', '*.mp3 *.m4a *.wav *.aac *.ogg *.mp4'), ('Tất cả', '*.*')])
        if p:
            self._am_tam, self._am_bd, self._am_kt = p, None, None; self.v_lt.set(LONG_TIENG[1]); self._hien_am()
            self.cat_am()   # mo luon cua so cat doan

    def cat_am(self):
        if not getattr(self, '_am_tam', ''): return messagebox.showinfo('Cắt đoạn', 'Chọn "File ghi âm…" trước.', parent=self)
        def xong(bd, kt):
            self._am_bd, self._am_kt = (bd or None), kt; self.v_lt.set(LONG_TIENG[1]); self._hien_am(); self.ap_dung()
        CatAm(self, self._am_tam, self._am_bd or 0, self._am_kt, xong)

    def chen(self, vi_tri):
        i = self._chon()
        ds = filedialog.askopenfilenames(parent=self, title='Chọn ảnh / clip để chèn (chọn nhiều được – theo thứ tự)', filetypes=LOAI_FILE)
        if not ds: return
        moi = [{'chu': '', 'doc': '', 'im_lang': True, 'giay': 3.0, 'anh': p, 'them': True} for p in ds]
        if vi_tri == 'dau': k = 0
        elif vi_tri == 'cuoi' or i is None: k = len(self.canh)
        elif vi_tri == 'truoc': k = i
        else: k = i + 1
        self.canh[k:k] = moi; self.ve(k)
        messagebox.showinfo('Đã chèn', f'Đã chèn {len(moi)} cảnh ở vị trí {k + 1}. Mặc định 3 giây, không đọc.\n'
                                     'Chọn cảnh để đổi thời lượng, gõ lời đọc hoặc chọn file ghi âm lồng tiếng.', parent=self)

    def nhan_ban(self):
        i = self._chon()
        if i is None: return
        self.canh.insert(i + 1, dict(self.canh[i], them=True)); self.ve(i + 1)

    def xoa(self):
        i = self._chon()
        if i is None: return
        if not self.canh[i].get('them') and not messagebox.askyesno('Xóa cảnh', 'Xóa cảnh có lời đọc này khỏi video?', parent=self): return
        del self.canh[i]; self.ve(min(i, len(self.canh) - 1))

    def doi(self, buoc):
        i = self._chon()
        if i is None: return
        j = i + buoc
        if not (0 <= j < len(self.canh)): return
        self.canh[i], self.canh[j] = self.canh[j], self.canh[i]; self.ve(j)

    def xem_tu_dong(self):
        """Hoi tool chon anh tu dong NGAY BAY GIO -> dien vao tung canh de mày xoa / thay / doi."""
        if not self.lay_tu_dong: return messagebox.showinfo('Ảnh tự động', 'Mục này xếp ảnh theo thứ tự danh sách ảnh bên phải.', parent=self)
        self.l_tong.configure(text='⏳ Đang chọn ảnh tự động (Gemini xem ảnh)…')
        kb = [{'chu': c.get('doc') or c.get('chu') or '', 'doc': c.get('doc') or ''} for c in self.canh]
        def w():
            try: ke = self.lay_tu_dong(kb)
            except Exception as e: ke = None; err = str(e)
            def xong():
                if not ke: return self.l_tong.configure(text='✗ Không lấy được ảnh tự động')
                for c, k in zip(self.canh, ke):
                    if not c.get('anh') and k: c['anh'] = k.get('clip') or k.get('p')
                self.ve(self._chon() or 0)
            self.after(0, xong)
        threading.Thread(target=w, daemon=True).start()

    # ---------------- xem truoc ----------------
    def xem_truoc(self):
        i = self._chon()
        if i is None or self._dang_nap: return
        c = self.canh[i]
        def w():
            try:
                import video_ngan as V
                from PIL import Image, ImageDraw, ImageTk
                NHAN = (255, 200, 60)
                p = anh_dai_dien(c.get('anh'))
                chu = c.get('chu_rieng') if c.get('chu_rieng') is not None else (c.get('doc') or c.get('chu') or '')
                if p and c.get('bo_cuc') == 'phu': im = V.phu_zoom(V.chuan_bi_phu(p, 70), 0.0, 'dung_yen'); T = None
                elif p:
                    T = V.chuan_bi_the({'p': p, 'vung': None}, 70); im = V.nen_zoom(T['nen'], 0, 0); V.ve_the(im, T, 0, 'dung_yen')
                else: im = Image.new('RGB', (V.W, V.H), (20, 32, 60)); T = None
                if chu: V.ve_chu(im, chu, 99, NHAN, lon=False, vung=(T['y'] + T['ch'] + 50, V.H - 230) if T else None)
                im.thumbnail((200, 356))
                def hien():
                    self._xem_tk = ImageTk.PhotoImage(im, master=self); self.l_xem.configure(image=self._xem_tk, text='', width=200, height=356)
                self.after(0, hien)
            except Exception as e: self.after(0, lambda: self.l_xem.configure(text=f'(không xem trước được)\n{str(e)[:60]}'))
        threading.Thread(target=w, daemon=True).start()

    # ---------------- nhac ----------------
    def chon_nhac(self):
        p = filedialog.askopenfilename(parent=self, title='Chọn nhạc nền', filetypes=[('Nhạc', '*.mp3 *.m4a *.wav *.aac *.ogg'), ('Tất cả', '*.*')])
        if p: self._dat_nhac(p)

    def _dat_nhac(self, p):
        self.nhac = p
        self.l_nhac.configure(text=('🎵 ' + os.path.basename(p)) if p and os.path.isfile(p) else
                              ('📁 ngẫu nhiên trong ' + os.path.basename(p)) if p else '(không nhạc)')

    # ---------------- dung ----------------
    def dung(self):
        if self._chon() is not None: self.ap_dung(ve_lai=False)
        thieu = [i + 1 for i, c in enumerate(self.canh) if c.get('them') and not c.get('anh')]
        if thieu: return messagebox.showwarning('Thiếu ảnh', f'Cảnh {thieu} chưa có ảnh/clip.', parent=self)
        kb, ke = [], []
        for c in self.canh:
            im_lang = bool(c.get('im_lang')) and not c.get('am_rieng')
            doc = '' if im_lang else (c.get('doc') or '')
            chu = c['chu_rieng'] if c.get('chu_rieng') is not None else (doc or c.get('chu') or '')
            x = {'chu': chu, 'doc': doc}
            for k in ('giay', 'chuyen', 'chuyen_dong', 'bo_cuc', 'clip_bd', 'am_rieng', 'am_bd', 'am_kt'):
                if c.get(k): x[k] = c[k]
            if im_lang: x['im_lang'] = True
            kb.append(x); ke.append(c.get('anh'))
        am = int(self.v_am.get())
        try: bd = float(self.v_bd.get())
        except Exception: bd = 0.0
        self.ch['am_nhac'] = am; self.ch['nhac_rieng_dct'] = self.nhac
        self.khi_dung(kb, ke, am, bd, self.nhac)
        self.destroy()


PHU_DE = [('Chữ hiện dần (mặc định)', 'thuong'), ('Karaoke – tô từng chữ theo giọng', 'karaoke'), ('Hộp nền tối sau chữ', 'hop')]
CHUYEN = [('Mờ dần', 'mo'), ('Trượt ngang', 'truot'), ('Trượt lên', 'truot_doc'), ('Phóng to', 'phong'), ('Ngẫu nhiên mỗi cảnh', 'ngau')]


class HieuUng(tk.Toplevel):
    """Cai dat hieu ung video kieu CapCut – dung chung cho tab Dang bai ca nhan va Tu viet."""
    def __init__(self, master, ch, luu):
        super().__init__(master); self.title('✨ Hiệu ứng video (kiểu CapCut)'); self.resizable(False, False)
        self.ch, self.luu = ch, luu
        hu = dict(ch.get('hieu_ung') or {})
        P = dict(padx=8, pady=5)
        f = ttk.Frame(self); f.pack(fill='both', expand=True, **P)
        def hang(r, nhan, w):
            ttk.Label(f, text=nhan).grid(row=r, column=0, sticky='w', **P); w.grid(row=r, column=1, sticky='w', **P)
        self.v_pd = tk.StringVar(value=next((t for t, k in PHU_DE if k == hu.get('phu_de', 'thuong')), PHU_DE[0][0]))
        hang(0, 'Kiểu phụ đề:', ttk.Combobox(f, textvariable=self.v_pd, values=[t for t, _ in PHU_DE], state='readonly', width=34))
        self.v_cc = tk.StringVar(value=next((t for t, k in CHUYEN if k == hu.get('chuyen', 'mo')), CHUYEN[0][0]))
        hang(1, 'Chuyển cảnh:', ttk.Combobox(f, textvariable=self.v_cc, values=[t for t, _ in CHUYEN], state='readonly', width=34))
        self.v_duck = tk.BooleanVar(value=hu.get('giam_nhac', True))
        hang(2, 'Nhạc nền:', ttk.Checkbutton(f, text='Tự GIẢM nhạc khi có giọng đọc, hết giọng nhạc to lại', variable=self.v_duck))
        self.v_toc = tk.DoubleVar(value=float(hu.get('toc_do', 1.0)))
        fs = ttk.Frame(f); self.l_toc = ttk.Label(fs, text=f'{self.v_toc.get():.2f}x', width=6)
        ttk.Scale(fs, from_=0.8, to=1.3, variable=self.v_toc, length=220,
                  command=lambda e: self.l_toc.configure(text=f'{self.v_toc.get():.2f}x')).pack(side='left'); self.l_toc.pack(side='left')
        ttk.Label(fs, text='(giọng Vbee; Reels nên 1.05–1.15)', foreground='#777').pack(side='left')
        hang(3, 'Tốc độ giọng đọc:', fs)
        self.logo = hu.get('logo', '')
        fl = ttk.Frame(f); self.l_logo = ttk.Label(fl, text=os.path.basename(self.logo) or '(không)', width=26)
        ttk.Button(fl, text='Chọn logo…', command=self.chon_logo).pack(side='left'); ttk.Button(fl, text='Bỏ', command=lambda: self._logo('')).pack(side='left', padx=3)
        self.l_logo.pack(side='left', padx=4)
        self.v_goc = tk.StringVar(value='Góc phải' if hu.get('goc_logo', 'phai') == 'phai' else 'Góc trái')
        ttk.Combobox(fl, textvariable=self.v_goc, values=['Góc phải', 'Góc trái'], state='readonly', width=9).pack(side='left')
        hang(4, 'Logo / watermark:', fl)
        ttk.Label(f, text='Áp dụng cho mọi video ở cả 2 tab (Đăng bài cá nhân + Tự viết).', foreground='#555').grid(row=5, column=0, columnspan=2, sticky='w', **P)
        fb = ttk.Frame(self); fb.pack(fill='x', **P)
        ttk.Button(fb, text='Lưu', command=self.luu_lai).pack(side='right', padx=4); ttk.Button(fb, text='Hủy', command=self.destroy).pack(side='right')
        self.transient(master); self.lift(); self.focus_set()

    def chon_logo(self):
        p = filedialog.askopenfilename(parent=self, title='Chọn logo (PNG nền trong suốt là đẹp nhất)', filetypes=[('Ảnh', '*.png *.jpg *.jpeg *.webp')])
        if p: self._logo(p)

    def _logo(self, p): self.logo = p; self.l_logo.configure(text=os.path.basename(p) or '(không)')

    def luu_lai(self):
        self.ch['hieu_ung'] = {'phu_de': dict(PHU_DE)[self.v_pd.get()], 'chuyen': dict(CHUYEN)[self.v_cc.get()], 'giam_nhac': self.v_duck.get(),
                               'toc_do': round(float(self.v_toc.get()), 2), 'logo': self.logo, 'goc_logo': 'phai' if self.v_goc.get() == 'Góc phải' else 'trai'}
        self.luu(); self.destroy()


class ChonAnh(tk.Toplevel):
    """THU VIEN ANH: xem truoc, BAM VAO ANH = chon / bo chon (vien xanh + so thu tu), ⭐ = anh chinh bai dang.
    Hang "ĐÃ CHỌN" o duoi hien ro nhung anh se dung, theo thu tu. xong(chon[], bo[], anh_chinh)."""
    XANH, VANG, XAM = '#1e8e3e', '#f9ab00', '#d0d0d0'

    def __init__(self, master, anh, xong, tieu_de='Chọn ảnh', tim_them=None, chon_mac_dinh=True, xep=None):
        super().__init__(master); self.title(tieu_de); self.geometry('1220x840'); self.minsize(940, 600)
        self.xong, self.tim_them = xong, tim_them
        self.ds = []           # {'p','chu_thich','v': BooleanVar}
        self.thu_tu = []       # duong dan anh da chon, theo thu tu bam
        self.anh_chinh = ''
        self._tk, self._the, self._dang_ve = {}, {}, False
        tb = ttk.Frame(self); tb.pack(fill='x', padx=6, pady=4)
        if tim_them: ttk.Button(tb, text='🌐 Tìm thêm trên mạng', command=self._tim).pack(side='left', padx=2)
        ttk.Button(tb, text='➕ Thêm ảnh của mình…', command=self._them).pack(side='left', padx=2)
        ttk.Button(tb, text='☑ Chọn hết', command=lambda: self._dat_het(True)).pack(side='left', padx=2)
        ttk.Button(tb, text='☐ Bỏ hết', command=lambda: self._dat_het(False)).pack(side='left', padx=2)
        self.l_tt = ttk.Label(tb, text='BẤM VÀO ẢNH để chọn / bỏ chọn (viền xanh + số = đang dùng) · ⭐ = ảnh chính bài đăng', foreground='#1a5fb4')
        self.l_tt.pack(side='left', padx=10)
        # hang DA CHON (duoi cung)
        fz = ttk.Frame(self); fz.pack(side='bottom', fill='x', padx=6, pady=6)
        self.l_dem = ttk.Label(fz, text='', font=('Segoe UI', 10, 'bold')); self.l_dem.pack(side='left')
        ttk.Button(fz, text='Hủy', command=self.destroy).pack(side='right', padx=4)
        tk.Button(fz, text='✔ Dùng các ảnh đã chọn', command=self.ok, bg=self.XANH, fg='white', activebackground='#137333', activeforeground='white',
                  font=('Segoe UI', 10, 'bold'), relief='flat', padx=14, cursor='hand2').pack(side='right', padx=4)
        self.v_xep = tk.StringVar(value=xep or 'ai')
        if xep is not None:   # chi cua so anh VIDEO: chon cach xep thu tu anh vao canh
            fx_ = ttk.Frame(self); fx_.pack(side='bottom', fill='x', padx=8)
            ttk.Label(fx_, text='Thứ tự ảnh trong video:', font=('Segoe UI', 9, 'bold')).pack(side='left')
            ttk.Radiobutton(fx_, text='🤖 AI tự xếp ảnh hợp với từng đoạn phân tích', variable=self.v_xep, value='ai', command=self._cap_nhat).pack(side='left', padx=8)
            ttk.Radiobutton(fx_, text='✋ Đúng thứ tự mình xếp (#1 = cảnh 1, #2 = cảnh 2…)', variable=self.v_xep, value='tay', command=self._cap_nhat).pack(side='left', padx=8)
        fc = ttk.LabelFrame(self, text='✅ ĐÃ CHỌN – bấm ◀ ▶ để đổi thứ tự · bấm ảnh nhỏ để bỏ'); fc.pack(side='bottom', fill='x', padx=6)
        self.hang = tk.Frame(fc, height=78); self.hang.pack(fill='x', padx=4, pady=4)
        than = ttk.PanedWindow(self, orient='horizontal'); than.pack(fill='both', expand=True, padx=6)
        fl = ttk.Frame(than); than.add(fl, weight=3)
        self.cv = tk.Canvas(fl, highlightthickness=0); sb = ttk.Scrollbar(fl, orient='vertical', command=self.cv.yview)
        self.cv.configure(yscrollcommand=sb.set); self.cv.pack(side='left', fill='both', expand=True); sb.pack(side='left', fill='y')
        self.luoi = tk.Frame(self.cv); self.cv.create_window((0, 0), window=self.luoi, anchor='nw')
        self.luoi.bind('<Configure>', lambda e: self.cv.configure(scrollregion=self.cv.bbox('all')))
        cuon = lambda e: self.cv.yview_scroll(int(-e.delta / 120), 'units')
        self.cv.bind('<Enter>', lambda e: self.cv.bind_all('<MouseWheel>', cuon))
        self.cv.bind('<Leave>', lambda e: self.cv.unbind_all('<MouseWheel>'))
        self.bind('<Destroy>', lambda e: self.cv.unbind_all('<MouseWheel>') if e.widget is self else None)
        fx = ttk.LabelFrame(than, text='Xem trước'); than.add(fx, weight=2)
        self.l_to = tk.Label(fx, text='(bấm 1 ảnh)', bg='#222', fg='#ccc'); self.l_to.pack(fill='both', expand=True, padx=4, pady=4)
        self.l_ct = ttk.Label(fx, text='', wraplength=420); self.l_ct.pack(fill='x', padx=4, pady=4)
        for a in anh: self._them_muc(a.get('p'), a.get('chu_thich', ''), chon_mac_dinh)
        self._ve()
        self.transient(master); self.lift(); self.focus_set()

    # ---------- du lieu ----------
    def _them_muc(self, p, ct, chon=True):
        if not p or not os.path.exists(p) or any(x['p'] == p for x in self.ds): return False
        v = tk.BooleanVar(value=False); x = {'p': p, 'chu_thich': ct, 'v': v}
        v.trace_add('write', lambda *a, x=x: self._doi(x))
        self.ds.append(x)
        if chon: v.set(True)
        return True

    def _doi(self, x):
        p = x['p']
        if x['v'].get() and p not in self.thu_tu: self.thu_tu.append(p)
        if not x['v'].get():
            if p in self.thu_tu: self.thu_tu.remove(p)
            if self.anh_chinh == p: self.anh_chinh = ''
        if not self._dang_ve: self._cap_nhat()

    def _dat_het(self, gia_tri):
        self._dang_ve = True
        for x in self.ds: x['v'].set(gia_tri)
        self._dang_ve = False; self._cap_nhat()

    def _thu_nho(self, p, w, h):
        k = (p, w, h)
        if k not in self._tk:
            try:
                from PIL import Image, ImageTk
                im = Image.open(anh_dai_dien(p) or p).convert('RGB'); im.thumbnail((w, h)); self._tk[k] = ImageTk.PhotoImage(im, master=self)
            except Exception: self._tk[k] = None
        return self._tk[k]

    # ---------- ve ----------
    def _ve(self):
        for w in self.luoi.winfo_children(): w.destroy()
        self._the = {}
        cot = 4
        for i, x in enumerate(self.ds):
            o = tk.Frame(self.luoi, highlightthickness=4, highlightbackground=self.XAM, bd=0, padx=3, pady=3)
            o.grid(row=i // cot, column=i % cot, padx=5, pady=5, sticky='n')
            im = self._thu_nho(x['p'], 180, 125)
            b = tk.Label(o, image=im, text='' if im else '(lỗi ảnh)', cursor='hand2', bg='#eee')
            b.pack(); b.bind('<Button-1>', lambda e, x=x: self._bam(x))
            h = tk.Frame(o); h.pack(fill='x')
            nhan = tk.Label(h, text='', font=('Segoe UI', 9, 'bold'), cursor='hand2'); nhan.pack(side='left')
            nhan.bind('<Button-1>', lambda e, x=x: self._bam(x))
            sao = ttk.Button(h, text='☆', width=3, command=lambda x=x: self._chinh(x)); sao.pack(side='right')
            ttk.Label(o, text=(x['chu_thich'] or os.path.basename(x['p']))[:44], foreground='#555', wraplength=180).pack()
            self._the[x['p']] = (o, nhan, sao)
        self._cap_nhat()

    def _cap_nhat(self):
        """To vien + so thu tu cho anh da chon, ve lai hang DA CHON, dem."""
        for x in self.ds:
            t = self._the.get(x['p'])
            if not t: continue
            o, nhan, sao = t
            if x['v'].get():
                so = self.thu_tu.index(x['p']) + 1 if x['p'] in self.thu_tu else 0
                o.configure(highlightbackground=self.VANG if self.anh_chinh == x['p'] else self.XANH, bg='#e6f4ea')
                nhan.configure(text=f'✅ ĐÃ CHỌN #{so}' + (' · ẢNH CHÍNH' if self.anh_chinh == x['p'] else ''), fg=self.XANH, bg='#e6f4ea')
            else:
                o.configure(highlightbackground=self.XAM, bg=self.cget('bg'))
                nhan.configure(text='○ bấm ảnh để chọn', fg='#888', bg=self.cget('bg'))
            sao.configure(text='⭐' if self.anh_chinh == x['p'] else '☆')
        for w in self.hang.winfo_children(): w.destroy()
        ds_chon = list(self.thu_tu)
        if not ds_chon: tk.Label(self.hang, text='(chưa chọn ảnh nào)', fg='#888').pack(side='left', pady=20)
        for n, p in enumerate(ds_chon, 1):
            f = tk.Frame(self.hang, highlightthickness=2, highlightbackground=self.VANG if p == self.anh_chinh else self.XANH); f.pack(side='left', padx=3)
            im = self._thu_nho(p, 90, 60)
            l = tk.Label(f, image=im, text='' if im else '?', cursor='hand2'); l.pack()
            h_ = tk.Frame(f); h_.pack(fill='x')
            tk.Button(h_, text='◀', width=2, relief='flat', command=lambda p=p: self._doi_cho(p, -1), state='normal' if n > 1 else 'disabled').pack(side='left')
            tk.Label(h_, text=('⭐' if p == self.anh_chinh else '') + (f'cảnh {n}' if self.v_xep.get() == 'tay' else f'#{n}'), font=('Segoe UI', 8, 'bold')).pack(side='left', expand=True)
            tk.Button(h_, text='▶', width=2, relief='flat', command=lambda p=p: self._doi_cho(p, 1), state='normal' if n < len(ds_chon) else 'disabled').pack(side='right')
            x = next((y for y in self.ds if y['p'] == p), None)
            if x: l.bind('<Button-1>', lambda e, x=x: x['v'].set(False))
        n = len(self.thu_tu)
        self.l_dem.configure(text=f'{len(self.ds)} ảnh · ĐANG CHỌN {n}' + (' · ⭐ đã có ảnh chính' if self.anh_chinh else ''))

    # ---------- thao tac ----------
    def _doi_cho(self, p, d):
        i = self.thu_tu.index(p); j = i + d
        if 0 <= j < len(self.thu_tu): self.thu_tu[i], self.thu_tu[j] = self.thu_tu[j], self.thu_tu[i]; self._cap_nhat()
    def _bam(self, x):
        x['v'].set(not x['v'].get()); self._xem(x)

    def _xem(self, x):
        im = self._thu_nho(x['p'], 440, 560)
        self.l_to.configure(image=im or '', text='' if im else '(không mở được)')
        self.l_ct.configure(text=('✅ ĐANG CHỌN – ' if x['v'].get() else '○ chưa chọn – ') + (x['chu_thich'] or x['p']))

    def _chinh(self, x):
        if self.anh_chinh == x['p']: self.anh_chinh = ''
        else: self.anh_chinh = x['p']; x['v'].set(True)
        self._cap_nhat(); self._xem(x)

    def _them(self):
        ds = filedialog.askopenfilenames(parent=self, title='Chọn ảnh của mình', filetypes=[('Ảnh', '*.jpg *.jpeg *.png *.webp')])
        n = sum(1 for p in ds if self._them_muc(p, 'ảnh của mình'))
        self._ve(); self.l_tt.configure(text=f'➕ Thêm {n} ảnh của mình (đã chọn sẵn)')

    def _tim(self):
        self.l_tt.configure(text='⏳ Đang tìm ảnh trên mạng (5–20 giây)…')
        def w():
            try: moi = self.tim_them() or []
            except Exception as e: moi = []; self.after(0, lambda: self.l_tt.configure(text=f'✗ {str(e)[:80]}'))
            def xong():
                if not self.winfo_exists(): return
                n = sum(1 for a in moi if self._them_muc(a.get('p'), a.get('chu_thich', ''), False))
                self._ve()
                self.l_tt.configure(text=f'🌐 Thêm {n} ảnh MỚI ở cuối danh sách – bấm vào ảnh để chọn' if n else
                                    '🌐 Không có ảnh mới (trùng ảnh đã có) – bấm Tìm thêm lần nữa, tool sẽ tìm theo ý khác của bài')
                if n: self.after(100, lambda: self.cv.yview_moveto(1.0))
            self.after(0, xong)
        threading.Thread(target=w, daemon=True).start()

    def ok(self):
        chon = list(self.thu_tu)   # dung thu tu da xep (◀ ▶)
        bo = [x['p'] for x in self.ds if x['p'] not in chon]
        if self.xong: self.xong(chon, bo, self.anh_chinh if self.anh_chinh in chon else '')
        self.destroy()
