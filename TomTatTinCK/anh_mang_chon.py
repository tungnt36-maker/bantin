# -*- coding: utf-8 -*-
"""QUET ANH MANG cho bai da viet (giong nut 🌐 Anh tren mang cua FB_DangCaNhan):
  - tai_anh(): tai anh (bao cung su kien / Wikimedia / anh trong bai goc) ve may, bo anh nho / banner / trung nhau
  - ChonAnhMang: cua so xem truoc, BAM VAO ANH de chon lam anh chinh cua bai, 🌐 Tim them (moi lan tim theo 1 y khac),
    ➕ Anh cua minh, chon bo cuc (anh phia tren / phu kin), hoac bo anh (nen ve san)."""
import os, io, hashlib
import tkinter as tk
from tkinter import ttk, filedialog
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
KHO = os.path.join(HERE, 'anh_bai_dang', 'anh_mang')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'


def tai_anh(ds, referer='', log=print, toi_da=12):
    """[{'url','chu_thich'}] -> [{'p','chu_thich'}] (anh da tai ve may). Bo anh < 320x200, qua dai, trung nhau."""
    import requests
    from PIL import Image
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(KHO, exist_ok=True)
    def mot(a):
        url = a.get('url', '')
        if not url: return None
        p = url if os.path.isfile(url) else os.path.join(KHO, hashlib.md5(url.encode()).hexdigest()[:16] + '.jpg')
        try:
            if not os.path.exists(p):
                r = requests.get(url, headers={'User-Agent': UA, 'Referer': referer}, timeout=20); r.raise_for_status()
                Image.open(io.BytesIO(r.content)).convert('RGB').save(p, quality=92)
            im = Image.open(p); w, h = im.size
            if w < 320 or h < 200 or w / h > 4 or h / w > 3: return None
            return {'p': p, 'chu_thich': a.get('chu_thich', ''), 'vt': hashlib.md5(im.convert('L').resize((16, 16)).tobytes()).hexdigest()}
        except Exception as e:
            log(f'  bỏ 1 ảnh không tải được ({str(e)[:50]})'); return None
    with ThreadPoolExecutor(max_workers=6) as ex: kq = list(ex.map(mot, ds[:toi_da * 2]))
    out, dau = [], set()
    for x in kq:
        if x and x['vt'] not in dau and len(out) < toi_da: dau.add(x['vt']); out.append({'p': x['p'], 'chu_thich': x['chu_thich']})
    return out


NGUONG = 5   # AI cham < 5/10 -> an (bam "Hien anh bi an" de xem lai)

def cham_diem(ds, chu_de, key, log=print):
    """Gemini NHIN tung anh + doc chu de bai -> cham 0–10 muc phu hop lam anh minh hoa (nhu bien tap vien anh).
    Tra ve ds da sap xep diem cao truoc, moi anh them 'diem' + 'ly_do'. Khong co khoa / loi -> giu nguyen thu tu."""
    if not ds or not key or key.strip().startswith('sk-ant'): return ds
    import base64, json, re, requests
    from PIL import Image
    try:
        import tt_core as D
        m = D._gemini_models(key)[0]
    except Exception: return ds
    parts = [{'text': f"""Bạn là biên tập viên ảnh của trang tin chứng khoán. Bài đăng nói về: "{chu_de}".
Chấm điểm 0–10 mức PHÙ HỢP của từng ảnh để làm ảnh minh họa cho bài này:
- 9–10: đúng doanh nghiệp / nhân vật / sự kiện / địa điểm trong bài.
- 6–8: minh họa đúng chủ đề (vd bài thuế quan – thương mại: cảng container, cờ 2 nước, nhà máy ngành bị nêu; bài ngân hàng: trụ sở, giao dịch ngân hàng).
- 3–5: chỉ chung chung về kinh tế / chứng khoán.
- 0–2: KHÔNG liên quan hoặc dùng không được: phù hiệu, huy hiệu, lễ phục, chân dung người không có trong bài, ảnh chủ đề khác,
  ảnh toàn chữ / bảng số / ảnh chụp màn hình, banner quảng cáo, logo báo.
Trả về JSON: {{"anh": [{{"i": 1, "diem": 8, "ly_do": "≤ 8 chữ"}}]}} – đủ {len(ds)} ảnh."""}]
    for i, a in enumerate(ds, 1):
        try:
            im = Image.open(a['p']).convert('RGB'); im.thumbnail((448, 448)); buf = io.BytesIO(); im.save(buf, 'JPEG', quality=80)
            parts += [{'text': f"Ảnh {i}: {a.get('chu_thich', '')[:120]}"}, {'inline_data': {'mime_type': 'image/jpeg', 'data': base64.b64encode(buf.getvalue()).decode()}}]
        except Exception: parts.append({'text': f'Ảnh {i}: (không mở được)'})
    try:
        log(f'  🤖 {m} đang xem {len(ds)} ảnh, chấm điểm phù hợp với bài…')
        r = requests.post(f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent', headers={'x-goog-api-key': key}, timeout=(10, 90),
                          json={'contents': [{'parts': parts}], 'generationConfig': {'temperature': 0.1, 'responseMimeType': 'application/json', 'maxOutputTokens': 2048,
                                                                                     'thinkingConfig': D._nghi_it(m)}})
        if r.status_code == 400 and 'thinking' in r.text.lower():
            r = requests.post(f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent', headers={'x-goog-api-key': key}, timeout=(10, 90),
                              json={'contents': [{'parts': parts}], 'generationConfig': {'temperature': 0.1, 'responseMimeType': 'application/json', 'maxOutputTokens': 2048}})
        r.raise_for_status()
        t = ''.join(p.get('text', '') for c in r.json().get('candidates', []) for p in c.get('content', {}).get('parts', []))
        kq = {int(x.get('i', 0)): x for x in (json.loads(t[t.find('{'): t.rfind('}') + 1]).get('anh') or [])}
    except Exception as e:
        log(f'  (AI chấm ảnh lỗi: {str(e)[:70]} – giữ thứ tự cũ)'); return ds
    out = []
    for i, a in enumerate(ds, 1):
        x = kq.get(i) or {}
        try: d = max(0, min(10, int(round(float(x.get('diem', 5))))))
        except Exception: d = 5
        out.append(dict(a, diem=d, ly_do=str(x.get('ly_do', ''))[:60], chu_thich=f"⭐{d}/10 · " + a.get('chu_thich', '') + (f" ({x.get('ly_do')})" if x.get('ly_do') else '')))
    out.sort(key=lambda a: -a['diem'])
    n_an = sum(1 for a in out if a['diem'] < NGUONG)
    log(f'  ✓ AI chấm xong: {len(out) - n_an} ảnh hợp, {n_an} ảnh không liên quan (ẩn)')
    return out


class ChonAnhMang(tk.Toplevel):
    """xong(duong_dan_anh | '' (bo anh), bo_cuc 'tren'|'kin')."""
    XANH, XAM = '#1e8e3e', '#d0d0d0'

    def __init__(self, master, anh, xong, tieu_de='🌐 Ảnh trên mạng cho bài', tim_them=None, dang_dung='', co_bo_cuc=True, bo_cuc='tren'):
        super().__init__(master); self.title(tieu_de); self.geometry('1180x800'); self.minsize(900, 560)
        self.xong, self.tim_them, self.dang_dung = xong, tim_them, dang_dung
        self.ds, self.chon, self._tk, self._the = [], dang_dung if dang_dung and os.path.exists(dang_dung) else '', {}, {}
        self.an = []           # anh AI cham < NGUONG (an di, bam nut de hien)
        tb = ttk.Frame(self); tb.pack(fill='x', padx=8, pady=6)
        if tim_them: self.b_tim = ttk.Button(tb, text='🌐 Tìm thêm trên mạng', command=self._tim); self.b_tim.pack(side='left')
        ttk.Button(tb, text='➕ Ảnh của mình…', command=self._them).pack(side='left', padx=4)
        self.b_an = ttk.Button(tb, text='👁 Hiện ảnh bị ẩn (0)', command=self._hien_an); self.b_an.pack(side='left')
        self.l_tt = ttk.Label(tb, text='BẤM VÀO ẢNH để chọn làm ảnh của bài (viền xanh) → ✔ Dùng ảnh này', foreground='#1a5fb4'); self.l_tt.pack(side='left', padx=10)
        dw = ttk.Frame(self); dw.pack(side='bottom', fill='x', padx=8, pady=8)
        self.v_bc = tk.StringVar(value=bo_cuc)
        if co_bo_cuc:
            ttk.Label(dw, text='Bố cục ảnh:').pack(side='left')
            ttk.Radiobutton(dw, text='Ảnh nét phía trên, chữ bên dưới', value='tren', variable=self.v_bc).pack(side='left', padx=6)
            ttk.Radiobutton(dw, text='Ảnh phủ kín cả khung', value='kin', variable=self.v_bc).pack(side='left', padx=6)
        ttk.Button(dw, text='Hủy', command=self.destroy).pack(side='right', padx=4)
        tk.Button(dw, text='✔ Dùng ảnh này', command=self.ok, bg=self.XANH, fg='white', activebackground='#137333', activeforeground='white',
                  font=('Segoe UI', 10, 'bold'), relief='flat', padx=14, cursor='hand2').pack(side='right', padx=4)
        ttk.Button(dw, text='✖ Không dùng ảnh (nền vẽ sẵn)', command=lambda: self._xong('')).pack(side='right', padx=4)
        than = ttk.PanedWindow(self, orient='horizontal'); than.pack(fill='both', expand=True, padx=8)
        fl = ttk.Frame(than); than.add(fl, weight=3)
        self.cv = tk.Canvas(fl, highlightthickness=0); sb = ttk.Scrollbar(fl, orient='vertical', command=self.cv.yview)
        self.cv.configure(yscrollcommand=sb.set); self.cv.pack(side='left', fill='both', expand=True); sb.pack(side='left', fill='y')
        self.luoi = tk.Frame(self.cv); self.cv.create_window((0, 0), window=self.luoi, anchor='nw')
        self.luoi.bind('<Configure>', lambda e: self.cv.configure(scrollregion=self.cv.bbox('all')))
        cuon = lambda e: self.cv.yview_scroll(int(-e.delta / 120), 'units')
        self.cv.bind('<Enter>', lambda e: self.cv.bind_all('<MouseWheel>', cuon))
        self.cv.bind('<Leave>', lambda e: self.cv.unbind_all('<MouseWheel>'))
        fx = ttk.LabelFrame(than, text='Xem trước'); than.add(fx, weight=2)
        self.l_to = tk.Label(fx, text='(bấm 1 ảnh)', bg='#222', fg='#ccc'); self.l_to.pack(fill='both', expand=True, padx=4, pady=4)
        self.l_ct = ttk.Label(fx, text='', wraplength=400); self.l_ct.pack(fill='x', padx=4, pady=4)
        self.them(anh)
        self.transient(master); self.lift(); self.focus_set()
        if self.chon: self._xem(self.chon)

    def them(self, anh, ca_an=False):
        n = 0
        for a in anh:
            p = a.get('p')
            if not ca_an and a.get('diem') is not None and a['diem'] < NGUONG and p != self.dang_dung:
                if all(x['p'] != p for x in self.an): self.an.append(a)
                continue
            if p and os.path.exists(p) and all(x['p'] != p for x in self.ds):
                ct = a.get('chu_thich', '')
                if p == self.dang_dung: ct = '✅ ĐANG DÙNG · ' + ct
                self.ds.append({'p': p, 'chu_thich': ct}); n += 1
        self.b_an.configure(text=f'👁 Hiện ảnh bị ẩn ({len(self.an)})', state='normal' if self.an else 'disabled')
        self._ve(); return n

    def _hien_an(self):
        ds, self.an = self.an, []
        n = self.them(ds, ca_an=True); self.l_tt.configure(text=f'Hiện thêm {n} ảnh AI chấm ít liên quan (ở cuối)'); self.cv.yview_moveto(1)

    def _thu_nho(self, p, w, h):
        k = (p, w, h)
        if k not in self._tk:
            try:
                from PIL import Image, ImageTk
                im = Image.open(p).convert('RGB'); im.thumbnail((w, h)); self._tk[k] = ImageTk.PhotoImage(im, master=self)
            except Exception: self._tk[k] = None
        return self._tk[k]

    def _ve(self):
        for w in self.luoi.winfo_children(): w.destroy()
        self._the = {}
        for i, x in enumerate(self.ds):
            o = tk.Frame(self.luoi, highlightthickness=4, highlightbackground=self.XAM, bd=0, padx=3, pady=3)
            o.grid(row=i // 4, column=i % 4, padx=5, pady=5, sticky='n')
            im = self._thu_nho(x['p'], 180, 125)
            b = tk.Label(o, image=im, text='' if im else '(lỗi ảnh)', cursor='hand2', bg='#eee'); b.pack()
            b.bind('<Button-1>', lambda e, p=x['p']: self._bam(p)); b.bind('<Double-1>', lambda e, p=x['p']: (self._bam(p), self.ok()))
            ttk.Label(o, text=(x['chu_thich'] or os.path.basename(x['p']))[:60], foreground='#555', wraplength=180).pack()
            self._the[x['p']] = o
        if not self.ds: tk.Label(self.luoi, text='Chưa tìm được ảnh – bấm 🌐 Tìm thêm (mỗi lần tìm theo 1 ý khác của bài) hoặc ➕ Ảnh của mình', fg='#888').grid(padx=20, pady=40)
        self._to_vien()

    def _to_vien(self):
        for p, o in self._the.items(): o.configure(highlightbackground=self.XANH if p == self.chon else self.XAM)

    def _bam(self, p): self.chon = p; self._to_vien(); self._xem(p)

    def _xem(self, p):
        im = self._thu_nho(p, 440, 540); self.l_to.configure(image=im or '', text='' if im else '(không mở được)')
        ct = next((x['chu_thich'] for x in self.ds if x['p'] == p), '')
        self.l_ct.configure(text=('✔ ĐANG CHỌN – ' if p == self.chon else '') + (ct or p))

    def _them(self):
        fs = filedialog.askopenfilenames(parent=self, title='Chọn ảnh của mình', filetypes=[('Ảnh', '*.jpg *.jpeg *.png *.webp'), ('Tất cả', '*.*')])
        if fs: self.them([{'p': f, 'chu_thich': '🖼 ảnh của mình'} for f in fs]); self._bam(fs[0])

    def _tim(self):
        if not self.tim_them: return
        self.b_tim.configure(state='disabled'); self.l_tt.configure(text='🌐 Đang tìm thêm ảnh… (5–20 giây)')
        def w():
            try: moi = self.tim_them()
            except Exception as e: moi = []; err = str(e)[:80]
            else: err = ''
            def xong_ui():
                if not self.winfo_exists(): return
                an0 = len(self.an); n = self.them(moi); self.b_tim.configure(state='normal')
                self.l_tt.configure(text=(f'🌐 Thêm {n} ảnh mới (ở cuối)' if n else '🌐 Lần này không có ảnh hợp – bấm Tìm thêm lần nữa (tìm theo ý khác)')
                                    + (f' · ẩn {len(self.an) - an0} ảnh AI chấm không liên quan' if len(self.an) > an0 else '') + (f' · lỗi: {err}' if err else ''))
                if n: self.cv.yview_moveto(1)
            (getattr(self.master, 'ui', None) or (lambda f: self.after(0, f)))(xong_ui)   # ve giao dien o luong chinh
        threading.Thread(target=w, daemon=True).start()

    def ok(self):
        if not self.chon: return self.l_tt.configure(text='⚠ Chưa chọn ảnh – bấm vào 1 ảnh trước (hoặc ✖ Không dùng ảnh)', foreground='#c5221f')
        self._xong(self.chon)

    def _xong(self, p):
        bc = self.v_bc.get(); self.destroy(); self.xong(p, bc)
