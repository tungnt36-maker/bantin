# -*- coding: utf-8 -*-
"""Tim ffmpeg: PATH -> thu muc ffmpeg\\bin canh tool -> goi imageio-ffmpeg (tu cai bang pip neu thieu)."""
import os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
_FF = None

def ffmpeg(log=print):
    global _FF
    if _FF and os.path.exists(_FF): return _FF
    for p in (shutil.which('ffmpeg'), os.path.join(HERE, 'ffmpeg', 'bin', 'ffmpeg.exe'), os.path.join(HERE, 'ffmpeg.exe'), r'C:\ffmpeg\bin\ffmpeg.exe'):
        if p and os.path.exists(p): _FF = p; return p
    try:
        import imageio_ffmpeg
    except ImportError:
        log('Chưa có ffmpeg → đang tự cài (pip install imageio-ffmpeg, khoảng 30MB, chỉ 1 lần)…')
        r = subprocess.run([sys.executable, '-m', 'pip', 'install', 'imageio-ffmpeg'], capture_output=True, text=True,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if r.returncode: raise RuntimeError('không cài được ffmpeg: ' + (r.stderr or r.stdout)[-200:])
        import importlib; importlib.invalidate_caches(); import imageio_ffmpeg
    _FF = imageio_ffmpeg.get_ffmpeg_exe(); log('✓ Đã có ffmpeg'); return _FF

def do_dai(p):
    """Do dai file am thanh/video (giay), chi can ffmpeg (khong can ffprobe)."""
    try:
        r = subprocess.run([ffmpeg(), '-hide_banner', '-i', p], capture_output=True, text=True, errors='ignore',
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        m = re.search(r'Duration:\s*(\d+):(\d+):([\d.]+)', r.stderr)
        return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
    except Exception: return 0.0
