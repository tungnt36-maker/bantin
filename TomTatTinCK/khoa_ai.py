# -*- coding: utf-8 -*-
"""Nhieu khoa Gemini: dan nhieu khoa vao o Khoa AI, cach nhau bang dau phay / khoang trang.
Khoa nao HET LUOT (429) hoac sai -> tu chuyen sang khoa tiep theo. Cai 1 lan cho moi lenh goi Gemini trong tool."""
import re, time, requests

_goc_post, _goc_get = requests.post, requests.get
_HET = {}        # khoa -> luc het luot (bo qua 15 phut)
_TOT = {}        # chuoi khoa -> khoa chay duoc gan nhat
DANG = {'i': 1, 'n': 1}   # khoa thu may / tong so khoa (giao dien hien 'khoa 2/3')

def chia(key):
    return [k for k in re.split(r'[\s,;|]+', key or '') if k and not k.startswith('sk-ant')]

def _bo_qua(k): return time.time() - _HET.get(k, 0) < 900

def _goi(goc, url, kw):
    h = dict(kw.get('headers') or {}); key = h.get('x-goog-api-key', '')
    ds = chia(key)
    if 'generativelanguage.googleapis.com' not in str(url) or len(ds) <= 1:
        if len(ds) == 1 and ds[0] != key: h['x-goog-api-key'] = ds[0]; kw = dict(kw, headers=h)
        if 'generativelanguage.googleapis.com' in str(url): DANG.update(i=1, n=max(1, len(ds)))
        return goc(url, **kw)
    tot = _TOT.get(key)
    thu = ([tot] if tot in ds else []) + [k for k in ds if k != tot and not _bo_qua(k)] + [k for k in ds if k != tot and _bo_qua(k)]
    r = None
    for k in thu:
        h['x-goog-api-key'] = k; DANG.update(i=ds.index(k) + 1, n=len(ds))
        r = goc(url, **dict(kw, headers=h))
        if r.status_code == 429 or (r.status_code in (400, 401, 403) and re.search(r'API_KEY_INVALID|API key not valid|PERMISSION_DENIED|expired', r.text or '')):
            _HET[k] = time.time(); continue
        _TOT[key] = k; return r
    return r

def _post(url, **kw): return _goi(_goc_post, url, kw)
def _get(url, **kw): return _goi(_goc_get, url, kw)

if getattr(requests.post, '__name__', '') != '_post':
    requests.post, requests.get = _post, _get
