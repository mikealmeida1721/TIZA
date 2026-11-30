"""Genera docs/compa.png: cuatro compas con distinta ropa y estado."""
import math, os, sys, cairo
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import compa as C

W, H = 1600, 520
sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(sf)
g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, .09, .08, .2); g.add_color_stop_rgb(1, .03, .03, .08)
cr.set_source(g); cr.paint()
base = dict(bob=0, squash=0, sentado=0, salto=0, pie_i=0, pie_d=0, avance=0, paso=0, mira=[0, 0], parpado=0,
            dormido=False, laptop=0, viento=0, boca=0, ala_i=.15, ala_d=.15)
casos = [
    ({}, dict(boca=.8, ala_d=-2.1, mira=[-.2, .2]), 'decir', '¡Hola! Soy tu compa'),
    (dict(cuerpo='#e0723c', accesorio='gorro', color_accesorio='#47e6d2'), dict(mira=[.5, -.9]), 'pensar', ''),
    (dict(cuerpo='#2f9e7a', accesorio='lentes', color_accesorio='#1d1b2e'), dict(laptop=1, sentado=1, mira=[.2, .8]), None, ''),
    (dict(cuerpo='#3b5bd8', accesorio='ninguno'), dict(dormido=True, sentado=1), 'z', ''),
]
for i, (conf, est, bur, txt) in enumerate(casos):
    c = dict(C.DEFECTO); c.update(conf)
    for k in ('cuerpo', 'barriga', 'ojos', 'pico', 'patas', 'color_accesorio'):
        c[k] = C.rgb(c[k])
    e = dict(base); e.update(est)
    x, s = 200 + i * 400, 1.6
    cr.save(); cr.translate(x, H - 40); cr.scale(s, s); C.dibujar_compa(cr, cairo, c, e, 1.3); cr.restore()
    top = H - 40 - 140 * s
    if bur == 'z':
        C.zetas(cr, x, top + 30, 0.4)
    elif bur:
        C.burbuja(cr, cairo, bur, txt, x, top, 1.0, 1, x + 220)
sf.write_to_png(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'compa.png'))
