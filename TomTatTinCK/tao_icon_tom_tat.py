# -*- coding: utf-8 -*-
"""Tao icon "Tóm Tắt Tin CK" ngoai Desktop + menu Start (mo tom_tat_tin.py, khong hien cua so den).
Chay: python tao_icon_tom_tat.py"""
import os, sys, subprocess
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
TEN = 'Tóm Tắt Tin CK'
ICO = os.path.join(HERE, 'icon_tom_tat.ico')

def ve_icon(p=ICO):
    S = 256; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([8, 8, S - 8, S - 8], 56, fill=(11, 24, 49))
    # to bao (2 lop)
    d.rounded_rectangle([64, 46, 206, 214], 16, fill=(52, 74, 116))
    d.rounded_rectangle([48, 34, 190, 202], 16, fill=(245, 247, 250))
    d.rounded_rectangle([66, 54, 172, 76], 6, fill=(11, 24, 49))                       # tieu de bao
    for i, w in enumerate([104, 86, 104, 70]):                                          # dong chu
        d.rounded_rectangle([66, 92 + i * 20, 66 + w, 100 + i * 20], 4, fill=(170, 182, 202))
    # cot nen xanh tang
    for i, h in enumerate([26, 40, 58]):
        x = 128 + i * 18; d.rectangle([x, 186 - h, x + 11, 186], fill=(38, 214, 132))
    # tia sang vang (AI)
    cx, cy = 196, 70
    d.polygon([(cx, cy - 44), (cx + 12, cy - 12), (cx + 44, cy), (cx + 12, cy + 12), (cx, cy + 44), (cx - 12, cy + 12), (cx - 44, cy), (cx - 12, cy - 12)],
              fill=(226, 176, 52), outline=(11, 24, 49))
    im.save(p, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    return p

def tao():
    if os.name != 'nt': print('Chi chay tren Windows'); return
    icon = ve_icon()
    chinh = os.path.join(HERE, 'tom_tat_tin.py')
    pyw = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
    if not os.path.exists(pyw): pyw = sys.executable
    q = lambda x: str(x).replace("'", "''")
    ps = f"""
$ws = New-Object -ComObject WScript.Shell
foreach ($noi in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))) {{
  $lk = $ws.CreateShortcut((Join-Path $noi '{q(TEN)}.lnk'))
  $lk.TargetPath = '{q(pyw)}'
  $lk.Arguments = '"{q(chinh)}"'
  $lk.WorkingDirectory = '{q(HERE)}'
  $lk.IconLocation = '{q(icon)},0'
  $lk.Description = '{q(TEN)} - tram bien tap tin chung khoan'
  $lk.Save()
}}"""
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', ps], capture_output=True, text=True,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if r.returncode: raise RuntimeError('Lỗi tạo icon: ' + r.stderr[-300:])
    print(f'Da tao icon "{TEN}" ngoai Desktop va menu Start')

if __name__ == '__main__':
    tao()
