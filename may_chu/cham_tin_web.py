# -*- coding: utf-8 -*-
"""⭐ TIN ĐÁNG ĐỌC / ĐÁNG VIẾT trên trang bản tin (chạy trên máy chủ GitHub sau mỗi lượt quét).
Gemini đóng vai tổng biên tập, chấm từng tin trong bản tin 2 điểm 0–10:
  📖 doc  = đáng ĐỌC (giá trị thông tin cho nhà đầu tư cá nhân)
  ✍ viet = đáng VIẾT thành bài Facebook / Zalo hôm nay
kèm lý do, góc viết gợi ý, tiêu đề gợi ý -> thêm mục "⭐ Tin đáng đọc / đáng viết" + nút ở đầu trang.

Khóa Gemini: secret GEMINI_API_KEY của repo (Settings -> Secrets and variables -> Actions; nhiều khóa cách nhau dấu phẩy,
khóa hết lượt tự đổi khóa khác). Chưa đặt secret -> dùng khóa có sẵn trong TomTatTinCK/tt_core.py.
Chỉ chấm TIN MỚI (tin đã chấm nhớ trong state/cham_ai.json 3 ngày) -> mỗi lượt quét tốn 0–2 lượt Gemini.
Lỗi gì cũng KHÔNG làm hỏng trang: trả lại trang cũ, chỉ ghi dòng cảnh báo."""
import html as H, json, os, re, time, datetime as dt
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LO = 25             # tin / 1 lan goi Gemini
MOI_LAN = 75        # toi da tin moi duoc cham moi luot quet
GIOI_HAN_GIAY = 240 # tong thoi gian cham toi da moi luot
GIU_NGAY = 3
MUC = ['Ngắn gọn', 'Phân tích nhanh', 'Phân tích chuyên sâu']
NHOM_KEY = [('docnhieu', 'Đọc nhiều'), ('tin', ''), ('tindn', 'Doanh nghiệp'), ('vimo_tin', 'Vĩ mô'), ('dct', 'Địa chính trị')]
API = 'https://generativelanguage.googleapis.com/v1beta/models'

SCHEMA = {'type': 'OBJECT', 'properties': {
    'chu_de': {'type': 'ARRAY', 'items': {'type': 'STRING'}},
    'tin': {'type': 'ARRAY', 'items': {'type': 'OBJECT', 'properties': {
        'id': {'type': 'INTEGER'}, 'doc': {'type': 'INTEGER'}, 'viet': {'type': 'INTEGER'},
        'tacdong': {'type': 'STRING', 'enum': ['Tích cực', 'Tiêu cực', 'Trung tính']},
        'ma': {'type': 'ARRAY', 'items': {'type': 'STRING'}},
        'ly_do': {'type': 'STRING'}, 'goc_viet': {'type': 'STRING'}, 'tieu_de': {'type': 'STRING'},
        'muc': {'type': 'STRING', 'enum': MUC}, 'trung': {'type': 'INTEGER'}},
        'required': ['id', 'doc', 'viet', 'tacdong', 'ly_do', 'goc_viet']}}},
    'required': ['tin']}


def log(s): print('  [cham tin] ' + s, flush=True)


# ---------------- du lieu ban tin ----------------
def lay_tin(data):
    out, thay, thay_td = [], set(), set()
    def them(x, nhom):
        u = str(x.get('url') or '')
        td = H.unescape(str(x.get('tieude') or '')).strip()
        k = re.sub(r'\W+', '', td.lower())[:60]
        if not td or not u.startswith('http') or u in thay or k in thay_td: return
        thay.add(u); thay_td.add(k)
        out.append({'nhom': x.get('mang') or nhom or 'Tin', 'tieude': td, 'url': u, 'nguon': str(x.get('nguon') or ''),
                    'ngay': str(x.get('ngay') or x.get('gio') or ''), 'tomtat': str(x.get('tomtat') or x.get('tin_tomtat') or ''), 'ma': str(x.get('ma') or '')})
    def di(v, nhom):
        if isinstance(v, dict):
            if v.get('tieude') and str(v.get('url', '')).startswith('http'): them(v, nhom); return
            for x in v.values(): di(x, nhom)
        elif isinstance(v, list):
            for x in v: di(x, nhom)
    for k, nh in NHOM_KEY:
        if k in data: di(data[k], nh)
    return out


def boi_canh(data):
    cs = [c for c in data.get('chiso') or [] if c.get('diem') is not None]
    ng = data.get('nganh') or []
    L = []
    if cs: L.append('Chỉ số: ' + '; '.join(f"{c.get('chiso')} {c.get('diem')} ({c.get('pct')}%)" for c in cs[:6]))
    if ng: L.append('Ngành: ' + '; '.join(f"{n.get('nganh')} {n.get('pct')}%" for n in ng[:8]))
    cp = sorted([c for c in data.get('cophieu') or [] if c.get('ma')], key=lambda c: -abs(float(c.get('pct') or 0)))[:8]
    if cp: L.append('Cổ phiếu có tin, biến động mạnh: ' + ', '.join(f"{c['ma']} {c.get('pct')}%" for c in cp))
    return '\n'.join(L) or '(không có)'


# ---------------- Gemini ----------------
def cac_khoa():
    ks = re.split(r'[\s,;|]+', os.environ.get('GEMINI_API_KEY', '') or '')
    ks = [k for k in ks if len(k) > 20]
    if not ks:   # chua dat secret -> khoa co san cua tool
        try:
            s = open(os.path.join(ROOT, 'TomTatTinCK', 'tt_core.py'), encoding='utf-8').read()
            ks = re.findall(r"^KHOA_AI_(?:MAC_DINH|DU_PHONG)\s*=\s*'([^']{20,})'", s, re.M)
        except Exception: ks = []
    return ks


def _ds_model(key):
    try:
        r = requests.get(API, params={'pageSize': 200}, headers={'x-goog-api-key': key}, timeout=20)
        ms = [m['name'].split('/')[-1] for m in r.json().get('models', []) if 'generateContent' in (m.get('supportedGenerationMethods') or [])]
        ms = [m for m in ms if 'flash' in m and not re.search(r'image|tts|audio|live|exp|embed|thinking', m)]
        def hang(m):
            v = re.search(r'gemini-(\d+(?:\.\d+)?)', m); v = float(v.group(1)) if v else 0
            return ('lite' in m, 'preview' in m, -v, len(m))
        ms = sorted(ms, key=hang)
        if ms: return ms[:4]
    except Exception: pass
    return ['gemini-2.5-flash', 'gemini-flash-latest', 'gemini-2.5-flash-lite']


def _nghi(m):
    if 'lite' in m: return {'thinkingBudget': 0} if re.search(r'gemini-2\.', m) else {'thinkingLevel': 'minimal'}
    return {'thinkingBudget': 512} if re.search(r'gemini-2\.', m) else {'thinkingLevel': 'low'}


_HET = set(); _MODEL = {}
def goi_gemini(prompt, khoa, han):
    loi = []
    for key in [k for k in khoa if k not in _HET]:
        ms = _MODEL.get(key) or _ds_model(key); _MODEL[key] = ms
        for m in ms:
            if time.time() > han: raise RuntimeError('hết giờ chấm')
            gc = {'temperature': 0.3, 'maxOutputTokens': 8192, 'responseMimeType': 'application/json', 'responseSchema': SCHEMA, 'thinkingConfig': _nghi(m)}
            r = None
            for _ in range(3):
                try:
                    r = requests.post(f'{API}/{m}:generateContent', headers={'x-goog-api-key': key}, timeout=(10, 120),
                                      json={'contents': [{'parts': [{'text': prompt}]}], 'generationConfig': gc})
                except Exception as e: loi.append(f'{m}: {str(e)[:60]}'); r = None; break
                if r.status_code == 400 and 'thinking' in r.text.lower() and 'thinkingConfig' in gc: gc.pop('thinkingConfig'); continue
                if r.status_code == 400 and 'schema' in r.text.lower() and 'responseSchema' in gc: gc.pop('responseSchema'); continue
                break
            if r is None: continue
            if r.status_code in (400, 401, 403) and re.search(r'API_KEY_INVALID|API key not valid|PERMISSION_DENIED|expired', r.text):
                _HET.add(key); loi.append('khóa sai / bị khóa'); break
            if r.status_code == 429:
                if re.search(r'PerDay|per day', r.text, re.I): loi.append(f'{m}: hết lượt ngày'); continue
                loi.append(f'{m}: quá nhanh'); time.sleep(8); continue
            if r.status_code != 200: loi.append(f'{m}: {r.status_code}'); continue
            try:
                t = ''.join(p.get('text', '') for c in r.json().get('candidates', []) for p in c.get('content', {}).get('parts', []))
                kq = json.loads(t[t.find('{'): t.rfind('}') + 1]); kq['_model'] = m; return kq
            except Exception as e: loi.append(f'{m}: trả lời lỗi {str(e)[:40]}')
    raise RuntimeError('Gemini lỗi – ' + ' | '.join(loi[-6:]))


def _prompt(lo, bc):
    ds = []
    for i, x in enumerate(lo, 1):
        s = f"#{i} [{x['nhom']}] {x['ngay'][:16]} ({x['nguon'][:30]}) {x['tieude']}" + (f" · mã {x['ma']}" if x.get('ma') else '')
        tt = re.sub(r'\s+', ' ', x.get('tomtat') or '').strip()
        ds.append(s + (f"\n   Tóm tắt: {tt[:260]}" if tt else ''))
    return f"""Bạn là TỔNG BIÊN TẬP mảng chứng khoán của 1 trang Facebook/Zalo, độc giả là NHÀ ĐẦU TƯ CÁ NHÂN Việt Nam. Hôm nay {dt.datetime.now():%d/%m/%Y}.
Nhiệm vụ: CHẤM ĐIỂM từng tin dưới đây để biết tin nào ĐÁNG ĐỌC và tin nào ĐÁNG VIẾT thành bài cho trang.

BỐI CẢNH THỊ TRƯỜNG:
{bc}

THANG ĐIỂM (số nguyên 0–10, chấm KHẮT KHE, mỗi lô chỉ khoảng 15–20% tin đạt ≥ 8):
• doc – ĐÁNG ĐỌC (giá trị thông tin cho nhà đầu tư):
  9–10: tin làm thay đổi bức tranh thị trường / ngành / mã lớn (lãi suất, tỷ giá, nâng hạng, thuế, KQKD bất ngờ của mã vốn hóa lớn, sự kiện pháp lý lớn), mới, có số liệu.
  6–8 : tin doanh nghiệp / ngành có số liệu cụ thể, ảnh hưởng rõ tới 1 nhóm cổ phiếu; vĩ mô quan trọng.
  3–5 : tin bình thường, ảnh hưởng nhỏ, lặp lại, nhận định chung chung.
  0–2 : PR / quảng cáo, câu view, không liên quan chứng khoán – kinh tế, tin cũ, rỗng số liệu.
• viet – ĐÁNG VIẾT (đáng làm thành bài cho trang hôm nay):
  cộng điểm: độc giả cá nhân quan tâm (mã nóng, dòng tiền, khối ngoại, cổ tức, margin, KQKD), có số liệu để vẽ ảnh, có góc phân tích riêng / nêu được mốc theo dõi, còn mới.
  trừ điểm: trùng sự kiện với tin khác đầy đủ hơn trong lô (chỉ tin đầy đủ nhất được điểm cao), quá kỹ thuật khó viết, tin đồn / nhạy cảm pháp lý.
  Tin đáng đọc chưa chắc đáng viết (ai cũng đã đăng, không có góc mới) và ngược lại.

TRẢ VỀ JSON, đủ MỌI tin (id = số sau dấu #):
- tacdong: Tích cực / Tiêu cực / Trung tính. ma: mã cổ phiếu niêm yết liên quan (≤ 4, chỉ mã có thật).
- ly_do: ≤ 22 từ, điểm mấu chốt vì sao đáng / không đáng đọc (có số nếu tin có số).
- goc_viet: ≤ 28 từ, GÓC KHAI THÁC cụ thể nếu viết bài (ý chính + điều nhà đầu tư nên để ý).
- tieu_de: ≤ 14 từ, tiêu đề bài gợi ý, không giật tít sai sự thật (viet ≤ 4 để "").
- muc: Ngắn gọn / Phân tích nhanh / Phân tích chuyên sâu. trung: id tin cùng sự kiện trong lô, không có thì 0.
- chu_de: 2–4 chủ đề nổi bật nhất của cả lô (mỗi ý ≤ 10 từ).
Chỉ dựa vào tiêu đề / tóm tắt được cho, KHÔNG bịa số liệu.

DANH SÁCH TIN:
""" + '\n'.join(ds)


def _so(v):
    try: return max(0, min(10, int(round(float(v)))))
    except Exception: return 0


def cham(tin, cache, data):
    """Chấm tin chưa có trong cache. Trả (số tin vừa chấm, chủ đề mới hoặc [])."""
    moi = [x for x in tin if x['url'] not in cache][:MOI_LAN]
    if not moi: log('không có tin mới cần chấm'); return 0, []
    khoa = cac_khoa()
    if not khoa: log('!! không có khóa Gemini (đặt secret GEMINI_API_KEY)'); return 0, []
    bc = boi_canh(data); han = time.time() + GIOI_HAN_GIAY; n, chu_de = 0, []
    for k in range(0, len(moi), LO):
        lo = moi[k:k + LO]
        try: r = goi_gemini(_prompt(lo, bc), khoa, han)
        except Exception as e: log('!! ' + str(e)[:300]); break
        for t in r.get('tin') or []:
            try: i = int(t.get('id'))
            except Exception: continue
            if not 1 <= i <= len(lo): continue
            x = lo[i - 1]
            try: tr = int(t.get('trung') or 0)
            except Exception: tr = 0
            cache[x['url']] = {'doc': _so(t.get('doc')), 'viet': _so(t.get('viet')),
                               'tacdong': t.get('tacdong') if t.get('tacdong') in ('Tích cực', 'Tiêu cực', 'Trung tính') else 'Trung tính',
                               'ma': [str(m).upper().strip() for m in (t.get('ma') or []) if re.fullmatch(r'[A-Za-z][A-Za-z0-9]{2}', str(m).strip())][:4],
                               'ly_do': str(t.get('ly_do') or '').strip(), 'goc_viet': str(t.get('goc_viet') or '').strip(),
                               'tieu_de': str(t.get('tieu_de') or '').strip(), 'muc': t.get('muc') if t.get('muc') in MUC else '',
                               'trung': lo[tr - 1]['url'] if 1 <= tr <= len(lo) and tr != i else '', 'luc': time.time()}
            n += 1
        if not chu_de and r.get('chu_de'): chu_de = [str(c).strip() for c in r['chu_de'] if str(c).strip()][:4]
        log(f"lô {k // LO + 1}: chấm {len(r.get('tin') or [])}/{len(lo)} tin bằng {r.get('_model')}")
    return n, chu_de


# ---------------- HTML ----------------
CSS = """<style>
#cham-tin .ct-cd{margin:6px 0 0;font-size:15px}
#cham-tin h3{font-size:17px;margin:18px 0 6px}
#cham-tin ol{list-style:none;padding:0;margin:0;display:flex;flex-direction:column;gap:12px}
#cham-tin li{display:flex;gap:12px;align-items:flex-start;padding-top:12px;border-top:1px solid var(--color-border-line)}
#cham-tin li:first-child{border-top:0;padding-top:0}
#cham-tin .ct-sc{flex:0 0 auto;display:flex;flex-direction:column;gap:3px;min-width:54px}
#cham-tin .ct-b{display:inline-block;border-radius:999px;padding:2px 8px;font-size:13px;font-weight:600;text-align:center;background:var(--color-bg);border:1px solid var(--color-border-line);white-space:nowrap}
#cham-tin .ct-b.cao{background:var(--color-fg);color:var(--color-bg);border-color:var(--color-fg)}
#cham-tin .ct-t a{font-weight:600;color:var(--color-fg);text-decoration:none}
#cham-tin .ct-t a:hover{text-decoration:underline}
#cham-tin .ct-l{font-size:14.5px;margin-top:4px;line-height:1.45}
#cham-tin .ct-g{font-size:14.5px;margin-top:4px;line-height:1.45;padding:6px 10px;border-radius:8px;background:var(--color-bg)}
#cham-tin .ct-s{display:block;font-size:13px;color:var(--color-fg-muted);margin-top:4px}
#cham-tin .up{color:var(--color-ok)}#cham-tin .dn{color:var(--color-bad)}#cham-tin .tt{color:var(--color-fg-muted)}
</style>"""


def _e(s): return H.escape(str(s or ''), quote=True)


def _dong(x, a, chi_tiet):
    td = {'Tích cực': '<span class="up">▲ Tích cực</span>', 'Tiêu cực': '<span class="dn">▼ Tiêu cực</span>'}.get(a.get('tacdong'), '<span class="tt">■ Trung tính</span>')
    vb = f'<span class="ct-b{" cao" if a["viet"] >= 8 else ""}" title="Đáng viết">✍ {a["viet"]}</span>'
    db = f'<span class="ct-b{" cao" if a["doc"] >= 8 else ""}" title="Đáng đọc">📖 {a["doc"]}</span>'
    sc = (vb + db) if chi_tiet else (db + vb)
    s = [f'<li><div class="ct-sc">{sc}</div><div class="ct-t"><a target="_blank" rel="noopener" href="{_e(x["url"])}">{_e(x["tieude"])}</a>']
    if a.get('ly_do'): s.append(f'<div class="ct-l">{td} · {_e(a["ly_do"])}</div>')
    if chi_tiet and a.get('goc_viet'):
        s.append(f'<div class="ct-g">💡 <b>Góc viết:</b> {_e(a["goc_viet"])}' + (f'<br>✏️ <b>Tiêu đề gợi ý:</b> {_e(a["tieu_de"])}' if a.get('tieu_de') else '') + '</div>')
    phu = [x.get('nguon'), x.get('ngay', '')[:16], ('mã ' + ' '.join(a['ma'])) if a.get('ma') else '', ('nên viết: ' + a['muc']) if chi_tiet and a.get('muc') else '']
    s.append(f'<span class="ct-s">{_e(" · ".join(p for p in phu if p))}</span></div></li>')
    return ''.join(s)


def tao_muc(tin, cache, meta):
    co = [(x, cache[x['url']]) for x in tin if x['url'] in cache]
    urls = {x['url'] for x in tin}
    # tin trung su kien: chi giu tin diem cao hon
    giu = []
    for x, a in co:
        b = cache.get(a.get('trung')) if a.get('trung') in urls else None
        if b and (b['viet'], b['doc']) >= (a['viet'], a['doc']): continue
        giu.append((x, a))
    viet = sorted(giu, key=lambda p: (-p[1]['viet'], -p[1]['doc']))[:10]
    da = {x['url'] for x, _ in viet}
    doc = [p for p in sorted(giu, key=lambda p: (-p[1]['doc'], -p[1]['viet'])) if p[0]['url'] not in da][:8]
    cd = meta.get('chu_de') or []
    note = (f'Gemini chấm {len(co)}/{len(tin)} tin trong bản tin (cập nhật {_e(meta.get("luc", ""))}). Mỗi tin 2 điểm 0–10: '
            '<b>✍ đáng viết</b> thành bài Facebook / Zalo hôm nay, <b>📖 đáng đọc</b> với nhà đầu tư. Chỉ chấm theo tiêu đề + tóm tắt, là gợi ý để chọn nhanh.')
    if not co: note = 'Chưa chấm được tin nào (khóa Gemini hết lượt hoặc chưa đặt secret GEMINI_API_KEY) – lượt quét sau sẽ thử lại.'
    h = [f'<section class="sec" id="cham-tin">{CSS}<h2>⭐ Tin đáng đọc / đáng viết</h2><div class="card"><p class="note">{note}</p>']
    if cd: h.append('<p class="ct-cd">🔥 <b>Chủ đề nóng:</b> ' + ' · '.join(_e(c) for c in cd) + '</p>')
    if viet: h.append('<h3>✍ Đáng viết nhất</h3><ol>' + ''.join(_dong(x, a, True) for x, a in viet) + '</ol>')
    if doc: h.append('<h3>📖 Đáng đọc thêm</h3><ol>' + ''.join(_dong(x, a, False) for x, a in doc) + '</ol>')
    h.append('</div></section>')
    return ''.join(h)


def gan_vao_trang(page, ls, state_dir):
    """Chấm tin + chèn mục vào trang. Lỗi -> trả nguyên trang."""
    try:
        data = json.loads(ls['bt-data-v2'])['data'] if 'bt-data-v2' in ls else ls
        tin = lay_tin(data)
        f = os.path.join(state_dir, 'cham_ai.json')
        try: c = json.load(open(f, encoding='utf-8'))
        except Exception: c = {}
        meta = c.pop('_meta', {}) if isinstance(c, dict) else {}
        moc = time.time() - GIU_NGAY * 86400
        cache = {u: v for u, v in (c.items() if isinstance(c, dict) else []) if isinstance(v, dict) and v.get('luc', 0) >= moc}
        n, cd = cham(tin, cache, data)
        if n: meta['luc'] = time.strftime('%H:%M %d/%m/%Y')
        if cd: meta['chu_de'] = cd
        json.dump(dict(cache, _meta=meta), open(f, 'w', encoding='utf-8'), ensure_ascii=False)
        log(f'{len(tin)} tin trong bản tin, đã chấm {sum(1 for x in tin if x["url"] in cache)} (mới {n})')
        muc = tao_muc(tin, cache, meta)
        nut = '<a class="dct-btn" href="#cham-tin" style="text-decoration: none;">⭐ Đáng đọc / viết</a>'
        moi = page.replace('<span class="jump">', '<span class="jump">' + nut, 1)
        m = re.search(r'<section class="sec" id="nhan-dinh"', moi) or re.search(r'<section class="sec"', moi)
        if not m: log('!! không tìm thấy chỗ chèn mục'); return page
        return moi[:m.start()] + muc + '\n\n  ' + moi[m.start():]
    except Exception as e:
        log('!! lỗi, giữ trang cũ: ' + str(e)[:300]); return page
