"""Genera docs/demo.png sin abrir ventanas: python3 docs/demo.py"""
import sys, os, time, cairo
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import tiza
W, H = 1600, 900
s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(s)
g = cairo.LinearGradient(0, 0, W, H); g.add_color_stop_rgb(0, .93, .94, .97); g.add_color_stop_rgb(1, .86, .88, .93)
cr.set_source(g); cr.paint()
def caja(x, y, w, h, c): cr.rectangle(x, y, w, h); cr.set_source_rgb(*c); cr.fill()
caja(0, 0, W, 64, (.15, .16, .22)); caja(0, 64, 260, H, (.97, .97, .99))
for i in range(7): caja(30, 110 + i * 60, 180, 30, (.85, .86, .9))
caja(320, 120, 560, 300, (1, 1, 1)); caja(940, 120, 600, 300, (1, 1, 1)); caja(320, 470, 1220, 360, (1, 1, 1))
for i in range(6): caja(360, 520 + i * 48, 900 - i * 90, 18, (.88, .89, .93))
caja(1380, 82, 140, 34, (.95, .3, .4))
t0 = time.time() - 5
figs = [dict(tipo='foco', p=[600, 270, 175], texto='Mira este panel', color='oro'),
        dict(tipo='paso', p=[1, 50, 245], texto='Abre el menú', color='turquesa'),
        dict(tipo='subraya', p=[360, 610, 1020], texto='La línea importante', color='oro'),
        dict(tipo='flecha', p=[760, 800, 1030, 625], texto=None, color='coral'),
        dict(tipo='circulo', p=[1450, 99, 85], texto='Guardar', color='coral')]
figs.sort(key=lambda f: f['tipo'] != 'foco')
for f in figs:
    f.update(t=t0, dura=60); tiza.dibujar(cr, cairo, f, time.time(), W, H)
s.write_to_png(os.path.join(os.path.dirname(__file__), 'demo.png'))
