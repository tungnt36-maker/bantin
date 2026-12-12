"""Ve icon Ban tin chung khoan: to bao + bieu do nen tang + huy hieu tia set."""
import math, sys, cairocffi as cairo

def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    c.close_path()

def hexc(h, a=1.0):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)

def draw(size, scale=1.0, out='icon.png'):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(s)
    c.scale(size / 1024, size / 1024)

    # nen: gradient xanh ngoc -> xanh dem, them quang sang goc tren trai
    g = cairo.LinearGradient(0, 0, 1024, 1024)
    g.add_color_stop_rgba(0, *hexc('#14a3b8'))
    g.add_color_stop_rgba(0.55, *hexc('#0e7490'))
    g.add_color_stop_rgba(1, *hexc('#0a2540'))
    c.rectangle(0, 0, 1024, 1024); c.set_source(g); c.fill()
    rg = cairo.RadialGradient(220, 160, 0, 220, 160, 620)
    rg.add_color_stop_rgba(0, 1, 1, 1, 0.22); rg.add_color_stop_rgba(1, 1, 1, 1, 0)
    c.rectangle(0, 0, 1024, 1024); c.set_source(rg); c.fill()
    # vong song nhe phia duoi
    c.set_line_width(3)
    for i in range(5):
        c.set_source_rgba(1, 1, 1, 0.05)
        c.arc(512, 1400, 620 + i * 70, 0, 2 * math.pi); c.stroke()

    # thu nho noi dung quanh tam (cho icon maskable)
    c.translate(512, 512); c.scale(scale, scale); c.translate(-512, -512)

    X, Y, W, H, R = 176, 220, 652, 612, 64
    # bong do cua to bao
    for i in range(18):
        a = 0.022
        rrect(c, X - i * 1.2, Y + 22 - i * 0.4, W + i * 2.4, H + i * 2.0, R + i)
        c.set_source_rgba(0, 0.05, 0.12, a); c.fill()
    # to bao
    rrect(c, X, Y, W, H, R)
    pg = cairo.LinearGradient(0, Y, 0, Y + H)
    pg.add_color_stop_rgba(0, *hexc('#ffffff')); pg.add_color_stop_rgba(1, *hexc('#eef3f4'))
    c.set_source(pg); c.fill()

    # tieu de bao + dong chu
    navy = hexc('#0b3550')
    rrect(c, X + 52, Y + 62, 250, 40, 20); c.set_source_rgba(*navy); c.fill()
    for i, w in enumerate((330, 260)):
        rrect(c, X + 52, Y + 128 + i * 38, w, 18, 9); c.set_source_rgba(*hexc('#b9c7cd')); c.fill()

    # khung bieu do
    bx, by, bw, bh = X + 52, Y + 232, W - 104, H - 290
    c.set_line_width(4); c.set_source_rgba(*hexc('#dde6e9'))
    for i in range(1, 4):
        yy = by + bh * i / 4
        c.move_to(bx, yy); c.line_to(bx + bw, yy); c.stroke()

    # nen (candlestick) xu huong tang
    green, red = hexc('#16a34a'), hexc('#e2483d')
    candles = [  # (than duoi, than tren, rau duoi, rau tren, tang?)
        (0.30, 0.48, 0.22, 0.55, True), (0.34, 0.46, 0.28, 0.52, False),
        (0.40, 0.62, 0.34, 0.68, True), (0.50, 0.60, 0.44, 0.66, False),
        (0.55, 0.80, 0.50, 0.86, True),
    ]
    n = len(candles); step = bw / n; cw = step * 0.46
    pts = []
    for i, (lo, hi, wl, wh, up) in enumerate(candles):
        cx = bx + step * (i + 0.5)
        col = green if up else red
        yv = lambda v: by + bh - v * bh
        c.set_source_rgba(*col); c.set_line_width(8); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(cx, yv(wl)); c.line_to(cx, yv(wh)); c.stroke()
        rrect(c, cx - cw / 2, yv(hi), cw, yv(lo) - yv(hi), 8); c.fill()
        pts.append((cx, yv(hi if up else lo) - 26))

    # duong xu huong + mui ten di len
    c.set_line_width(14); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_source_rgba(*hexc('#f59e0b'))
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    ex, ey = pts[-1][0] + 34, pts[-1][1] - 30
    c.line_to(ex, ey); c.stroke()
    ang = math.atan2(ey - pts[-1][1], ex - pts[-1][0])
    L = 46
    c.move_to(ex + math.cos(ang) * 16, ey + math.sin(ang) * 16)
    c.line_to(ex + math.cos(ang + 2.5) * L, ey + math.sin(ang + 2.5) * L)
    c.line_to(ex + math.cos(ang - 2.5) * L, ey + math.sin(ang - 2.5) * L)
    c.close_path(); c.fill()

    # huy hieu tia set (tin nhanh) o goc tren phai
    cx, cy, r = X + W - 22, Y + 30, 122
    for i in range(10):
        c.arc(cx, cy + 10, r + 4 + i * 1.6, 0, 2 * math.pi); c.set_source_rgba(0, 0.05, 0.12, 0.03); c.fill()
    c.arc(cx, cy, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 1); c.fill()
    bg = cairo.LinearGradient(cx, cy - r, cx, cy + r)
    bg.add_color_stop_rgba(0, *hexc('#fbbf24')); bg.add_color_stop_rgba(1, *hexc('#f97316'))
    c.arc(cx, cy, r - 14, 0, 2 * math.pi); c.set_source(bg); c.fill()
    k = 1.0
    bolt = [(14, -70), (-40, 8), (-4, 8), (-16, 70), (40, -12), (4, -12)]
    c.move_to(cx + bolt[0][0] * k, cy + bolt[0][1] * k)
    for px, py in bolt[1:]:
        c.line_to(cx + px * k, cy + py * k)
    c.close_path(); c.set_source_rgba(1, 1, 1, 1); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.fill_preserve(); c.set_line_width(6); c.stroke()

    s.write_to_png(out)

if __name__ == '__main__':
    d = sys.argv[1]
    draw(512, 1.0, d + '/icon-512.png')
    draw(192, 1.0, d + '/icon-192.png')
    draw(180, 1.0, d + '/apple-touch-icon.png')
    draw(512, 0.74, d + '/icon-maskable-512.png')
    draw(64, 1.0, d + '/favicon-64.png')
