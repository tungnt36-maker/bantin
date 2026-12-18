# -*- coding: utf-8 -*-
"""🔥 TIN ĐÁNG ĐỌC · ĐÁNG VIẾT – mục trên trang bản tin, nút nằm cạnh 📊 Vĩ mô.
Xếp hạng mọi tin trong bản tin bằng 1–3 ngọn lửa, giống cột "Đáng viết" của tool Tóm Tắt Tin CK:
  1) điểm NÓNG tự tính (như tool): tin nhắc mã đang nóng (nhiều báo cùng viết, giá chạy mạnh, khối lượng lớn),
     tin mục Đọc nhiều, tin hôm nay, chủ đề nóng (khối ngoại, lãi suất, tỷ giá, nâng hạng, cổ tức…)
  2) + điểm GEMINI (0–10, nếu có khóa): tin có đáng đọc / đáng viết cho nhà đầu tư hôm nay, kèm 1 dòng tóm tắt.
  🔥🔥🔥 = rất đáng viết · 🔥🔥 = đáng viết · 🔥 = đáng đọc.
Khóa Gemini: secret GEMINI_API_KEY của repo (nhiều khóa cách nhau dấu phẩy). Không có khóa / hết lượt -> vẫn xếp lửa bằng điểm tự tính.
Chỉ gửi Gemini TIN MỚI (đã chấm nhớ 3 ngày trong state/diem_tin.json). Lỗi gì cũng không làm hỏng trang."""
import html as H, json, os, re, time, datetime as dt
import requests

LO = 30; MOI_LAN = 30; GIOI_HAN_GIAY = 240; GIU_NGAY = 3; HIEN = 40
API = 'https://generativelanguage.googleapis.com/v1beta/models'
VN = dt.timezone(dt.timedelta(hours=7))
SCHEMA = {'type': 'OBJECT', 'properties': {'tin': {'type': 'ARRAY', 'items': {'type': 'OBJECT', 'properties': {
    'id': {'type': 'INTEGER'}, 'diem': {'type': 'INTEGER'}, 'tom_tat': {'type': 'STRING'}}, 'required': ['id', 'diem', 'tom_tat']}}}, 'required': ['tin']}
KHONG_PHAI_MA = {'USD', 'GDP', 'CPI', 'FED', 'ETF', 'IPO', 'VND', 'EUR', 'JPY', 'CNY', 'NHNN', 'HOSE', 'HNX', 'TPHCM', 'CEO', 'LNST', 'KQKD', 'BCTC',
                 'SSI', 'TMCP', 'CTCP', 'ADB', 'IMF', 'WTO', 'OPEC', 'EVN', 'AI', 'TP', 'VN', 'Q3', 'Q4', 'PMI', 'FDI', 'ODA', 'ROE', 'ROA', 'EPS', 'PE', 'PB', 'UBCK', 'SBV', 'KRX'}
TU_NONG = re.compile(r'VN-?Index|khối ngoại|lãi suất|tỷ giá|Fed|nâng hạng|margin|cổ tức|kỷ lục|KRX|giải ngân|đầu tư công|thuế quan', re.I)


def log(s): print('  [tin dang viet] ' + s, flush=True)
def so(v):
    try: return float(str(v).replace('%', '').replace('+', '').replace(',', '.').strip())
    except Exception: return 0.0


# ---------------- tin trong ban tin ----------------
def lay_tin(data):
    out, thay, thay_td = [], set(), set()
    def them(td, u, nhom, nguon='', ngay='', tomtat='', ma=''):
        td = H.unescape(str(td or '')).strip(); u = str(u or '')
        k = re.sub(r'\W+', '', td.lower())[:60]
        if not td or not u.startswith('http') or u in thay or k in thay_td: return
        thay.add(u); thay_td.add(k)
        out.append({'nhom': nhom, 'tieude': td, 'url': u, 'nguon': str(nguon or ''), 'ngay': str(ngay or ''), 'tomtat': str(tomtat or ''), 'ma': str(ma or '').upper()})
    def di(v, nhom):
        if isinstance(v, dict):
            if v.get('tieude') and str(v.get('url', '')).startswith('http'):
                them(v['tieude'], v['url'], v.get('mang') or nhom, v.get('nguon'), v.get('ngay') or v.get('gio'), v.get('tomtat'), v.get('ma')); return
            for x in v.values(): di(x, nhom)
        elif isinstance(v, list):
            for x in v: di(x, nhom)
    di(data.get('docnhieu'), 'Đọc nhiều'); di(data.get('tin'), 'Tin')
    for c in data.get('cophieu') or []:
        for p in ('tin', 'tin2'):
            if c.get(p) and c.get(p + '_url'): them(c[p], c[p + '_url'], 'Tin cổ phiếu', c.get(p + '_nguon'), c.get(p + '_ngay'), c.get(p + '_tomtat'), c.get('ma'))
    di(data.get('tindn'), 'Doanh nghiệp'); di(data.get('vimo_tin'), 'Vĩ mô'); di(data.get('nhandinh'), 'Nhận định'); di(data.get('dct'), 'Địa chính trị')
    return out


def _ngay_dm(s):
    m = re.search(r'(\d{1,2})/(\d{1,2})', str(s)) or None
    if m: return int(m.group(1)), int(m.group(2))
    m = re.search(r'\d{4}-(\d{2})-(\d{2})', str(s))
    return (int(m.group(2)), int(m.group(1))) if m else None

def tuoi(ngay):
    """Hôm nay 1 · hôm qua 0,6 · cũ / không rõ 0,3 (giờ Việt Nam)."""
    d = _ngay_dm(ngay); h = dt.datetime.now(VN).date()
    if d == (h.day, h.month): return 1.0
    q = h - dt.timedelta(days=1)
    return 0.6 if d == (q.day, q.month) else 0.3


def diem_nong(tin, data):
    """Điểm 'đáng viết' tự tính – như cột 🔥 của tool Tóm Tắt Tin CK. Trả {url: điểm}, [mã nóng]."""
    cp = [c for c in data.get('cophieu') or [] if c.get('ma')]
    biet = {str(c['ma']).upper() for c in cp} | {x['ma'] for x in tin if re.fullmatch(r'[A-Z][A-Z0-9]{2}', x['ma'])}
    def ma_cua(x):
        ms = {m for m in re.findall(r'\b[A-Z][A-Z0-9]{2}\b', x['tieude'] + ' ' + x.get('tomtat', '')) if m in biet and m not in KHONG_PHAI_MA}
        if x['ma'] in biet and x['ma'] not in KHONG_PHAI_MA: ms.add(x['ma'])
        return ms
    dm, dem = {}, {}
    for x in tin:
        x['_ma'] = ma_cua(x)
        for m in x['_ma']:
            dem[m] = dem.get(m, 0) + 1; dm[m] = dm.get(m, 0) + 2 * tuoi(x['ngay']) + (1 if x['nhom'] == 'Đọc nhiều' else 0)
    for c in cp:
        p = so(c.get('pct'))
        if abs(p) >= 2: dm[str(c['ma']).upper()] = dm.get(str(c['ma']).upper(), 0) + min(4, abs(p) / 1.5)
    for c in sorted(cp, key=lambda c: -so(c.get('kl')))[:5]:
        if so(c.get('kl')) > 0: dm[str(c['ma']).upper()] = dm.get(str(c['ma']).upper(), 0) + 1.5
    hot = [m for m, d in sorted(dm.items(), key=lambda kv: -kv[1]) if d >= 3 and m not in KHONG_PHAI_MA][:10]; hs = set(hot)
    diem = {}
    for x in tin:
        ms = x['_ma']
        s = 2 * len(ms & hs) + len(ms) + min(3, sum(dem.get(m, 0) - 1 for m in ms))
        if x['nhom'] == 'Đọc nhiều': s += 3
        t = tuoi(x['ngay']); s += 2 if t == 1 else 1 if t > 0.5 else 0
        if TU_NONG.search(x['tieude']): s += 1
        diem[x['url']] = s
    return diem, hot


# ---------------- Gemini ----------------
def cac_khoa():
    ks = re.split(r'[\s,;|]+', os.environ.get('GEMINI_API_KEY', '') or '')
    ks = [k for k in ks if len(k) > 20]
    try:   # them khoa trong may_chu/khoa_gemini.txt (moi dong 1 khoa)
        for d in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'khoa_gemini.txt'), encoding='utf-8'):
            d = d.strip()
            if len(d) > 20 and not d.startswith('#') and d not in ks: ks.append(d)
    except Exception: pass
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


_HET = set(); _MODEL = {}; _LOI_THO = []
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
            if r.status_code != 200: _LOI_THO.append(f'{time.strftime("%H:%M %d/%m")} khóa …{key[-4:]} {m} HTTP {r.status_code}: {r.text[:300]}')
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
        tt = re.sub(r'\s+', ' ', x.get('tomtat') or '').strip()
        ds.append(f"#{i} [{x['nhom']}] {x['ngay'][:16]} ({x['nguon'][:30]}) {x['tieude']}" + (f"\n   Tóm tắt báo: {tt[:260]}" if tt else ''))
    return f"""Bạn là tổng biên tập mảng chứng khoán của 1 trang Facebook/Zalo, độc giả là NHÀ ĐẦU TƯ CÁ NHÂN Việt Nam. Hôm nay {dt.datetime.now(VN):%d/%m/%Y}.
Với TỪNG tin dưới đây, trả về:
- diem (số nguyên 0–10): tin này ĐÁNG ĐỌC / ĐÁNG VIẾT thành bài cho nhà đầu tư hôm nay tới mức nào. Chấm KHẮT KHE, chỉ khoảng 15–20% tin đạt ≥ 8.
  9–10: thay đổi bức tranh thị trường / ngành / mã lớn (lãi suất, tỷ giá, nâng hạng, thuế, KQKD bất ngờ mã lớn, dòng tiền khối ngoại mạnh), mới, có số liệu, độc giả rất quan tâm.
  6–8 : tin doanh nghiệp / ngành / vĩ mô có số liệu, ảnh hưởng rõ 1 nhóm cổ phiếu, có góc để viết.
  3–5 : tin thường, ảnh hưởng nhỏ, lặp lại, nhận định chung chung. 0–2: PR, câu view, không liên quan chứng khoán – kinh tế, tin cũ.
  Nhiều tin cùng 1 sự kiện: chỉ tin đầy đủ nhất được điểm cao, các tin còn lại trừ 3 điểm.
- tom_tat: 1 câu ≤ 25 từ tóm ý chính của tin (có số liệu nếu tiêu đề / tóm tắt có), viết cho nhà đầu tư đọc nhanh. KHÔNG bịa số.
Trả JSON đủ mọi tin, id = số sau dấu #.

BỐI CẢNH: {bc}

DANH SÁCH TIN:
""" + '\n'.join(ds)


def cham_gemini(tin, cache, bc):
    moi = [x for x in tin if x['url'] not in cache][:MOI_LAN]
    if not moi: log('không có tin mới cần chấm'); return 0
    khoa = cac_khoa()
    if not khoa: log('chưa có khóa Gemini (secret GEMINI_API_KEY) -> chỉ dùng điểm tự tính'); return 0
    han = time.time() + GIOI_HAN_GIAY; n = 0
    for k in range(0, len(moi), LO):
        lo = moi[k:k + LO]
        try: r = goi_gemini(_prompt(lo, bc), khoa, han)
        except Exception as e: log('!! ' + str(e)[:300]); break
        for t in r.get('tin') or []:
            try: i = int(t.get('id')); d = max(0, min(10, int(round(float(t.get('diem'))))))
            except Exception: continue
            if 1 <= i <= len(lo):
                cache[lo[i - 1]['url']] = {'g': d, 'tt': str(t.get('tom_tat') or '').strip()[:220], 'luc': time.time()}; n += 1
        log(f"lô {k // LO + 1}: Gemini chấm {len(r.get('tin') or [])}/{len(lo)} tin ({r.get('_model')})")
    return n


def lua(tong, co_g):
    """1–3 ngọn lửa. Có điểm Gemini: tổng = điểm nóng + điểm Gemini; không có: như tool (≥7 / ≥4 / ≥2)."""
    if co_g: return 3 if tong >= 15 else 2 if tong >= 11 else 1 if tong >= 7 else 0
    return 3 if tong >= 7 else 2 if tong >= 4 else 1 if tong >= 2 else 0


# ---------------- HTML ----------------
CSS = """<style>
#tin-dang-viet table{width:100%;border-collapse:collapse}
#tin-dang-viet th{text-align:left;font-weight:600;color:var(--color-fg-muted);font-size:13px;padding:6px 8px;border-bottom:1px solid var(--color-border-line)}
#tin-dang-viet td{padding:8px;border-bottom:1px solid var(--color-border-line);vertical-align:top}
#tin-dang-viet tr:last-child td{border-bottom:0}
#tin-dang-viet .tdv-l{white-space:nowrap;width:1%;letter-spacing:-2px;font-size:15px}
#tin-dang-viet .tdv-n,#tin-dang-viet .tdv-g{white-space:nowrap;color:var(--color-fg-muted);font-size:13.5px;width:1%}
#tin-dang-viet a{color:var(--color-fg);font-weight:600;text-decoration:none}#tin-dang-viet a:hover{text-decoration:underline}
#tin-dang-viet .tdv-t{display:block;font-size:14px;color:var(--color-fg-muted);margin-top:3px;font-weight:400}
#tin-dang-viet .tdv-s{display:none;font-size:13px;color:var(--color-fg-muted);margin-top:3px}
@media (max-width:700px){#tin-dang-viet .tdv-n,#tin-dang-viet .tdv-g,#tin-dang-viet th.tdv-h{display:none}#tin-dang-viet .tdv-s{display:block}}
</style>"""


def _e(s): return H.escape(str(s or ''), quote=True)


def tao_muc(tin, diem, cache, hot):
    co_g = any(x['url'] in cache for x in tin)
    hang = []
    for x in tin:
        g = cache.get(x['url'], {}).get('g')
        tong = diem.get(x['url'], 0) + (g if g is not None else (5 if co_g else 0))   # tin Gemini chua cham: coi 5 diem
        hang.append((tong, lua(tong, co_g), x))
    hang = [h for h in sorted(hang, key=lambda h: -h[0]) if h[1] > 0][:HIEN]
    rows = []
    for tong, l, x in hang:
        tt = cache.get(x['url'], {}).get('tt') or ''
        phu = ' · '.join(p for p in (x['nhom'], x['ngay'][:16], x['nguon']) if p)
        rows.append(f'<tr><td class="tdv-l" title="điểm {tong:g}">{"🔥" * l}</td><td class="tdv-g">{_e(x["nhom"])}</td><td class="tdv-n">{_e(x["ngay"][:16])}</td>'
                    f'<td class="tdv-g">{_e(x["nguon"])}</td><td><a target="_blank" rel="noopener" href="{_e(x["url"])}">{_e(x["tieude"])}</a>'
                    + (f'<span class="tdv-t">{_e(tt)}</span>' if tt else '') + f'<span class="tdv-s">{_e(phu)}</span></td></tr>')
    da = sum(1 for x in tin if x['url'] in cache)
    note = (f'Xếp hạng {len(tin)} tin trong bản tin: 🔥🔥🔥 rất đáng viết · 🔥🔥 đáng viết · 🔥 đáng đọc. Điểm = độ nóng tự tính (mã nhiều báo cùng viết, giá / khối lượng mạnh, mục Đọc nhiều, tin hôm nay, chủ đề nóng)'
            + (f' + điểm Gemini chấm ({da} tin, kèm 1 dòng tóm tắt).' if co_g else '. Chưa có điểm Gemini (thiếu khóa hoặc hết lượt) – lượt quét sau sẽ thử lại.'))
    if hot: note += ' Mã nóng: ' + ', '.join(hot) + '.'
    return (f'<section class="sec" id="tin-dang-viet">{CSS}<h2>🔥 Tin đáng đọc · đáng viết</h2><div class="card"><p class="note">{_e(note)}</p>'
            f'<table style="margin-top:var(--cds-gap-md)"><thead><tr><th>Đáng viết</th><th class="tdv-h">Nhóm</th><th class="tdv-h">Ngày</th><th class="tdv-h">Nguồn</th><th>Tiêu đề</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div></section>')


def boi_canh(data):
    cs = [c for c in data.get('chiso') or [] if c.get('diem') is not None]
    return '; '.join(f"{c.get('chiso')} {c.get('diem')} ({c.get('pct')}%)" for c in cs[:5]) or '(không có)'


def gan_vao_trang(page, ls, state_dir):
    """Tính lửa (+ Gemini) và chèn mục + nút cạnh 📊 Vĩ mô. Lỗi -> trả nguyên trang."""
    try:
        data = json.loads(ls['bt-data-v2'])['data'] if 'bt-data-v2' in ls else ls
        tin = lay_tin(data)
        if not tin: return page
        diem, hot = diem_nong(tin, data)
        f = os.path.join(state_dir, 'diem_tin.json')
        try: c = json.load(open(f, encoding='utf-8'))
        except Exception: c = {}
        moc = time.time() - GIU_NGAY * 86400
        cache = {u: v for u, v in (c.items() if isinstance(c, dict) else []) if isinstance(v, dict) and v.get('luc', 0) >= moc}
        tin.sort(key=lambda x: -diem.get(x['url'], 0))          # tin nong gui Gemini truoc
        cham_gemini(tin, cache, boi_canh(data))
        json.dump(cache, open(f, 'w', encoding='utf-8'), ensure_ascii=False)
        try:   # loi Gemini gan nhat -> _state/gemini_loi.txt tren trang (de biet khoa con dung duoc khong)
            open(os.path.join(state_dir, 'gemini_loi.txt'), 'w', encoding='utf-8').write('\n'.join(_LOI_THO[-8:]) or (time.strftime('%H:%M %d/%m') + ' Gemini chạy tốt'))
        except Exception: pass
        try: os.remove(os.path.join(state_dir, 'cham_ai.json'))  # file cua ban thu sang 18/12, khong dung nua
        except Exception: pass
        muc = tao_muc(tin, diem, cache, hot)
        nut = '<a class="dct-btn" href="#tin-dang-viet" style="text-decoration: none;">🔥 Đáng đọc · viết</a>'
        m = re.search(r'<a class="dct-btn" href="#tin-vm"[^>]*>[^<]*</a>', page)
        moi = page[:m.end()] + nut + page[m.end():] if m else page.replace('</span></div>', nut + '</span></div>', 1)
        s = re.search(r'<section class="sec" id="tin-vm">', moi)
        if s:   # chen ngay sau muc Tin vi mo
            e = re.search(r'<section class="sec"', moi[s.end():])
            pos = s.end() + e.start() if e else None
        else: pos = None
        if pos is None:
            e = re.search(r'<section class="sec" id="nhan-dinh"', moi)
            if not e: log('!! không tìm thấy chỗ chèn'); return page
            pos = e.start()
        log(f'{len(tin)} tin, {sum(1 for x in tin if x["url"] in cache)} có điểm Gemini')
        return moi[:pos] + muc + '\n\n  ' + moi[pos:]
    except Exception as e:
        log('!! lỗi, giữ trang cũ: ' + str(e)[:300]); return page
