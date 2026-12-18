# -*- coding: utf-8 -*-
"""⭐ CHẤM TIN ĐÁNG ĐỌC / ĐÁNG VIẾT bằng Gemini (dùng chung khóa AI của tool, tự đổi khóa khi hết lượt).
Mỗi lượt gửi 1 lô ~25 tin (tiêu đề + tóm tắt + nguồn + ngày) kèm bối cảnh thị trường hôm nay, Gemini trả về cho TỪNG tin:
  doc   0–10  đáng ĐỌC  : tin có ảnh hưởng thật tới thị trường / danh mục nhà đầu tư cá nhân, mới, có số liệu, nguồn tin cậy
  viet  0–10  đáng VIẾT : có góc khai thác thành bài FB / Zalo cho trang (người đọc quan tâm, có số để vẽ ảnh, chưa bị viết rồi)
  tacdong, ma, ly_do, goc_viet (góc khai thác gợi ý), tieu_de (tiêu đề bài gợi ý), muc (Ngắn gọn / Phân tích nhanh / Chuyên sâu), trung (tin trùng sự kiện)
Kết quả nhớ trong tom_tat_tin_cham_ai.json (theo link, giữ 4 ngày) -> mở lại tool không phải chấm lại, không tốn thêm lượt."""
import os, re, time, datetime as dt
import tt_core as D

HERE = os.path.dirname(os.path.abspath(__file__))
CHAM_FILE = os.path.join(HERE, 'tom_tat_tin_cham_ai.json')
LO = 25            # so tin moi lan goi Gemini (vua 1 lan tra loi, khong bi cat)
GIU_NGAY = 4       # ket qua cham cu hon 4 ngay thi bo
MUC = ['Ngắn gọn', 'Phân tích nhanh', 'Phân tích chuyên sâu']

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


def nap():
    """Đọc kết quả đã chấm, bỏ bản cũ hơn GIU_NGAY ngày."""
    d = D.doc_json(CHAM_FILE, {})
    moc = time.time() - GIU_NGAY * 86400
    return {u: v for u, v in (d.items() if isinstance(d, dict) else []) if isinstance(v, dict) and v.get('luc', 0) >= moc}


def luu(d):
    if len(d) > 2500: d = dict(sorted(d.items(), key=lambda kv: kv[1].get('luc', 0))[-2500:])
    try: D.ghi_json(CHAM_FILE, d)
    except Exception: pass


def _dong_tin(i, x, da_dung):
    tt = re.sub(r'\s+', ' ', str(x.get('tomtat') or '')).strip()
    phan = [f"#{i}", f"[{x.get('nhom', '')}]", str(x.get('ngay', ''))[:16], f"({D.rut(x.get('nguon', ''), 30)})", x.get('tieude', '')]
    if x.get('ma'): phan.append(f"· mã {x['ma']}")
    if x['url'] in da_dung: phan.append('· (TRANG ĐÃ VIẾT BÀI VỀ TIN NÀY)')
    s = ' '.join(p for p in phan if p)
    return s + (f"\n   Tóm tắt: {D.rut(tt, 260)}" if tt else '')


def _prompt(lo, boi_canh, ma_hot, ten_trang, da_dung, phong_cach=''):
    ds = '\n'.join(_dong_tin(i, x, da_dung) for i, x in enumerate(lo, 1))
    hom_nay = dt.date.today().strftime('%d/%m/%Y')
    return f"""Bạn là TỔNG BIÊN TẬP mảng chứng khoán của trang "{ten_trang}" (Facebook/Zalo, độc giả là NHÀ ĐẦU TƯ CÁ NHÂN Việt Nam). Hôm nay {hom_nay}.
Nhiệm vụ: CHẤM ĐIỂM từng tin dưới đây để biết tin nào ĐÁNG ĐỌC và tin nào ĐÁNG VIẾT thành bài cho trang.

BỐI CẢNH THỊ TRƯỜNG HÔM NAY:
{boi_canh}
Mã đang nóng (tin + giá + thanh khoản + báo cáo CTCK): {ma_hot or '(chưa có)'}
{('Phong cách / quan tâm của chủ trang: ' + D.rut(phong_cach, 400)) if phong_cach else ''}

THANG ĐIỂM (số nguyên 0–10, chấm KHẮT KHE, mỗi lô chỉ khoảng 15–20% tin đạt ≥ 8):
• doc – ĐÁNG ĐỌC (giá trị thông tin cho nhà đầu tư):
  9–10: tin làm thay đổi bức tranh thị trường / ngành / mã lớn (chính sách tiền tệ, lãi suất, tỷ giá, nâng hạng, thuế, KQKD bất ngờ của mã vốn hóa lớn, sự kiện pháp lý lớn), mới trong ngày, có số liệu.
  6–8 : tin doanh nghiệp / ngành có số liệu cụ thể, ảnh hưởng rõ tới 1 nhóm cổ phiếu; vĩ mô quan trọng.
  3–5 : tin bình thường, ảnh hưởng nhỏ, lặp lại thông tin cũ, nhận định chung chung.
  0–2 : tin PR / quảng cáo, câu view, không liên quan chứng khoán, tin cũ đã hết thời sự, tin rỗng số liệu.
• viet – ĐÁNG VIẾT (đáng làm thành bài cho trang HÔM NAY):
  cộng điểm khi: độc giả cá nhân quan tâm (mã hot, dòng tiền, khối ngoại, cổ tức, margin, KQKD), có số liệu để vẽ ảnh, có góc phân tích riêng / có thể nêu hành động hoặc mốc theo dõi,
  dễ gây tranh luận lành mạnh, gắn với mã nóng ở trên, còn mới.
  trừ điểm khi: trang ĐÃ VIẾT tin này (−4), trùng sự kiện với tin khác điểm cao hơn trong lô (chỉ tin đầy đủ nhất được điểm cao), thông tin quá kỹ thuật khó viết, tin nhạy cảm pháp lý / tin đồn chưa xác thực.
  Tin đáng đọc chưa chắc đáng viết (vd tin quan trọng nhưng ai cũng đã đăng, không có góc mới) và ngược lại.

TRẢ VỀ JSON, đủ MỌI tin (id = số sau dấu #):
- tacdong: Tích cực / Tiêu cực / Trung tính với thị trường hoặc mã liên quan.
- ma: mã cổ phiếu niêm yết liên quan (tối đa 4, chỉ mã có thật, không có thì []).
- ly_do: ≤ 22 từ, vì sao đáng / không đáng đọc – nêu điểm mấu chốt (có số nếu tin có số).
- goc_viet: ≤ 28 từ, GÓC KHAI THÁC cụ thể nếu viết bài (ý chính + điều nhà đầu tư nên để ý). Tin viet ≤ 3 ghi ngắn lý do không nên viết.
- tieu_de: ≤ 14 từ, tiêu đề bài gợi ý, hấp dẫn nhưng KHÔNG giật tít sai sự thật (tin viet ≤ 4 để "").
- muc: mức bài nên viết: Ngắn gọn (tin nhanh) / Phân tích nhanh / Phân tích chuyên sâu (tin lớn, nhiều số).
- trung: nếu tin này cùng sự kiện với 1 tin khác trong lô thì ghi id tin đó, không thì 0.
- chu_de: 2–4 chủ đề nổi bật nhất của cả lô (mỗi ý ≤ 10 từ).
Chỉ dựa vào tiêu đề / tóm tắt được cho, KHÔNG bịa số liệu.

DANH SÁCH TIN:
{ds}"""


def _so(v, lo=0, hi=10):
    try: return max(lo, min(hi, int(round(float(v)))))
    except Exception: return 0


def cham(ds, key, boi_canh='', ma_hot='', ten_trang='', da_dung=None, phong_cach='', log=print, dung=lambda: False, moi_lo=None):
    """Chấm danh sách tin theo lô. Trả {url: kết quả}, chủ đề nóng [..]. moi_lo(kq_lo, chu_de, xong, tong) gọi sau mỗi lô (cập nhật giao diện)."""
    da_dung = da_dung or {}; kq, chu_de = {}, []
    lo_ds = [ds[i:i + LO] for i in range(0, len(ds), LO)]
    for k, lo in enumerate(lo_ds, 1):
        if dung(): break
        log(f'⭐ Chấm tin lô {k}/{len(lo_ds)} ({len(lo)} tin) bằng Gemini…')
        try:
            r = D.goi_gemini(_prompt(lo, boi_canh, ma_hot, ten_trang, da_dung, phong_cach), key, max_tokens=3200, schema=SCHEMA, log=log)
        except Exception as e:
            log(f'✗ Lô {k}: {D.rut(str(e), 300)}')
            if 'HẾT LƯỢT' in str(e) or 'SAI' in str(e): break
            continue
        kq_lo = {}
        for t in r.get('tin') or []:
            i = _so(t.get('id'), 0, 10 ** 6)
            if not 1 <= i <= len(lo): continue
            x = lo[i - 1]; tr = _so(t.get('trung'), 0, 10 ** 6)
            kq_lo[x['url']] = {
                'doc': _so(t.get('doc')), 'viet': _so(t.get('viet')),
                'tacdong': t.get('tacdong') if t.get('tacdong') in ('Tích cực', 'Tiêu cực', 'Trung tính') else 'Trung tính',
                'ma': [str(m).upper().strip() for m in (t.get('ma') or []) if re.fullmatch(r'[A-Za-z][A-Za-z0-9]{2}', str(m).strip())][:4],
                'ly_do': str(t.get('ly_do') or '').strip(), 'goc_viet': str(t.get('goc_viet') or '').strip(),
                'tieu_de': str(t.get('tieu_de') or '').strip(), 'muc': t.get('muc') if t.get('muc') in MUC else '',
                'trung': lo[tr - 1]['url'] if 1 <= tr <= len(lo) and tr != i else '',
                'tieude_goc': x.get('tieude', ''), 'luc': time.time(), 'model': D._AI_CUOI.get('model', '')}
        thieu = len(lo) - len(kq_lo)
        log(f'  ✓ Lô {k}: chấm {len(kq_lo)} tin' + (f' (Gemini bỏ sót {thieu} tin)' if thieu else ''))
        if not chu_de and r.get('chu_de'): chu_de = [str(c).strip() for c in r['chu_de'] if str(c).strip()][:4]   # chu de lay tu lo dau (tin moi / diem cao nhat)
        kq.update(kq_lo)
        if moi_lo: moi_lo(kq_lo, chu_de, k, len(lo_ds))
    return kq, chu_de


def giai_thich():
    return """⭐ CHẤM TIN ĐÁNG ĐỌC / ĐÁNG VIẾT (Gemini)

Bấm 🤖 Gemini chấm tin → tool gửi tiêu đề + tóm tắt từng tin (lô 25 tin/lượt) kèm bối cảnh thị trường hôm nay
(chỉ số, ngành, mã hot) cho Gemini. Gemini đóng vai tổng biên tập, chấm mỗi tin 2 điểm 0–10:

📖 ĐÁNG ĐỌC – giá trị thông tin cho nhà đầu tư cá nhân
   9–10 thay đổi bức tranh thị trường / ngành / mã lớn · 6–8 có số liệu, ảnh hưởng rõ 1 nhóm cổ phiếu
   3–5 tin thường / lặp lại · 0–2 PR, câu view, tin cũ, không liên quan

✍ ĐÁNG VIẾT – đáng làm thành bài cho trang HÔM NAY
   + người đọc quan tâm (mã hot, dòng tiền, khối ngoại, cổ tức, KQKD), có số để vẽ ảnh, có góc riêng
   − trang đã viết tin này rồi, trùng sự kiện với tin khác đầy đủ hơn, tin đồn / nhạy cảm pháp lý

Mỗi tin còn có: tác động, mã liên quan, lý do, GÓC VIẾT gợi ý, tiêu đề gợi ý, mức bài nên viết.
Tin trùng sự kiện ghi "≈ trùng" (tích "Ẩn tin trùng" để chỉ giữ tin đầy đủ nhất).

DÙNG:
  • Bấm vào 1 tin để xem lý do + góc viết · nhấp đúp mở bài gốc · bấm tiêu đề cột để xếp.
  • ☑ Tích N tin đáng viết nhất → tích sẵn, bấm ✨ Phân tích & viết bài như tab Chọn tin.
  • Tích "Viết theo góc AI gợi ý" → khi viết MỖI TIN 1 BÀI, góc viết của từng tin được gửi kèm cho Gemini làm trục bài.
  • 📌 Đưa góc viết vào Ý riêng = chép góc viết của tin đang xem vào ô Ý riêng để sửa theo ý mình.
  • Tab 📰 Chọn tin: cột "Đáng viết" hiện thêm ✍ điểm AI; "Xếp theo đáng viết 🔥" cộng cả điểm AI.
  • Bản tin tự động ưu tiên tin có điểm ✍ cao (nếu đã chấm).

Điểm nhớ 4 ngày theo link → mở lại tool không phải chấm lại. Mỗi lô 25 tin = 1 lượt Gemini
(60 tin ≈ 3 lượt). Chỉ chấm theo tiêu đề + tóm tắt, chưa đọc cả bài → coi là gợi ý để chọn nhanh."""
