#!/usr/bin/env python3
"""compa — un compañero animado que vive encima de tu pantalla.

Camina por la parte de abajo, parpadea, mira alrededor, se sienta y se duerme.
Cuando tu IA (o tú) le manda una orden, piensa, habla, escribe o saluda.
Los clics pasan a través: nunca estorba.

  compa.py servidor                 # lo deja vivo en la pantalla
  compa.py decir "¡Listo, ya subí el video!"
  compa.py pensar ["texto"]         # burbuja de pensamiento
  compa.py escribir                 # se pone a teclear en su laptop
  compa.py saludar | dormir | libre
  compa.py ir 0.3                   # camina al 30 % del ancho de la pantalla
  opciones: --dura N  (segundos; 0 = hasta la siguiente orden)

Se personaliza en ~/.config/tiza/compa.json (colores, accesorio, tamaño).
"""
import json, math, os, random, sys, time, warnings
warnings.simplefilter('ignore', DeprecationWarning)

CACHE = os.path.expanduser('~/.cache/tiza')
ORDEN = os.path.join(CACHE, 'compa.json')
CONF = os.path.expanduser('~/.config/tiza/compa.json')
DEFECTO = {
    "nombre": "Compa",
    "cuerpo": "#6b4fd8", "barriga": "#f6ead0", "ojos": "#ffc45a",
    "pico": "#ff9f43", "patas": "#ff9f43",
    "accesorio": "bufanda",          # bufanda | gorro | lentes | ninguno
    "color_accesorio": "#47e6d2",
    "tamano": 1.25, "velocidad": 85,
}
W, H = 560, 430                       # ventana que viaja con el compa


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def mezcla(a, b, k):
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


def cargar_conf():
    c = dict(DEFECTO)
    try:
        c.update(json.load(open(CONF)))
    except Exception:
        pass
    for k in ('cuerpo', 'barriga', 'ojos', 'pico', 'patas', 'color_accesorio'):
        c[k] = rgb(c[k]) if isinstance(c[k], str) else c[k]
    return c


# ───────────────────────── dibujo ─────────────────────────

def elipse(cr, x, y, rx, ry):
    cr.save(); cr.translate(x, y); cr.scale(max(rx, .01), max(ry, .01))
    cr.arc(0, 0, 1, 0, 2 * math.pi); cr.restore()


def dibujar_compa(cr, cairo, c, e, t):
    """Origen en los pies. e = estado de la animación."""
    cu, ba = c['cuerpo'], c['barriga']
    oscuro, claro = mezcla(cu, (0, 0, 0), .35), mezcla(cu, (1, 1, 1), .35)
    bob, sq, sent = e['bob'], e['squash'], e['sentado']
    y0 = -e['salto'] - sent * 10

    # sombra (se encoge cuando salta)
    k = 1 - min(e['salto'] / 40, .5)
    cr.set_source_rgba(0, 0, 0, .28 * k); elipse(cr, 0, 2, 40 * k, 7 * k); cr.fill()

    # patas
    cr.set_source_rgb(*c['patas'])
    for lado, lev in ((-1, e['pie_i']), (1, e['pie_d'])):
        px = lado * 15 + sent * lado * 8
        elipse(cr, px + (e['avance'] if lado < 0 else -e['avance']), -4 - lev - e['salto'], 11, 5.5)
        cr.fill()

    cy = -64 + y0 - bob
    rx, ry = 46 * (1 + sq), 56 * (1 - sq)

    # alas (detrás)
    for lado, ang in ((-1, e['ala_i']), (1, e['ala_d'])):
        cr.save(); cr.translate(lado * (rx - 6), cy + 6)
        cr.rotate(lado * ang)
        cr.set_source_rgb(*oscuro); elipse(cr, lado * 8, 14, 13, 28); cr.fill()
        cr.restore()

    # cuerpo
    g = cairo.RadialGradient(-14, cy - 24, 6, 0, cy, rx * 1.25)
    g.add_color_stop_rgb(0, *claro); g.add_color_stop_rgb(.55, *cu); g.add_color_stop_rgb(1, *oscuro)
    cr.set_source(g); elipse(cr, 0, cy, rx, ry); cr.fill()

    # orejitas (penachos)
    cr.set_source_rgb(*cu)
    for lado in (-1, 1):
        cr.move_to(lado * 18, cy - ry * .82)
        cr.curve_to(lado * 30, cy - ry * 1.05, lado * 38, cy - ry * 1.18, lado * 40, cy - ry * 1.22)
        cr.curve_to(lado * 40, cy - ry * .95, lado * 38, cy - ry * .8, lado * 34, cy - ry * .62)
        cr.close_path(); cr.fill()

    # barriga con plumitas
    cr.set_source_rgb(*ba); elipse(cr, 0, cy + 16, rx * .64, ry * .6); cr.fill()
    cr.set_source_rgba(*mezcla(ba, cu, .35), .8); cr.set_line_width(2); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for fila, n in ((0, 3), (1, 4), (2, 3)):
        for i in range(n):
            x = (i - (n - 1) / 2) * 12; y = cy + 6 + fila * 11
            cr.move_to(x - 4, y); cr.line_to(x, y + 3.5); cr.line_to(x + 4, y); cr.stroke()

    # disco de la cara
    cr.set_source_rgba(*mezcla(cu, (1, 1, 1), .18), 1)
    for lado in (-1, 1):
        elipse(cr, lado * 17, cy - 22, 21, 19); cr.fill()

    # ojos
    mx, my = e['mira']
    for lado in (-1, 1):
        ex, ey = lado * 17, cy - 23
        if e['dormido'] or e['parpado'] > .85:
            cr.set_source_rgb(*mezcla(cu, (0, 0, 0), .55)); cr.set_line_width(3)
            cr.arc(ex, ey - 2, 9, .25 * math.pi, .75 * math.pi); cr.stroke()
            continue
        cr.save(); cr.translate(ex, ey); cr.scale(1, 1 - e['parpado'])
        cr.set_source_rgb(1, 1, 1); cr.arc(0, 0, 15, 0, 2 * math.pi); cr.fill()
        ix, iy = mx * 4.5, my * 4.5
        cr.set_source_rgb(*c['ojos']); cr.arc(ix, iy, 10, 0, 2 * math.pi); cr.fill()
        cr.set_source_rgb(.07, .05, .12); cr.arc(ix, iy, 5.6, 0, 2 * math.pi); cr.fill()
        cr.set_source_rgb(1, 1, 1); cr.arc(ix - 3, iy - 3.5, 2.6, 0, 2 * math.pi); cr.fill()
        cr.restore()

    # pico
    cr.set_source_rgb(*c['pico'])
    abre = e['boca']
    cr.move_to(-7, cy - 11); cr.line_to(7, cy - 11); cr.line_to(0, cy - 1 + abre * 3); cr.close_path(); cr.fill()
    if abre > .1:
        cr.set_source_rgb(*mezcla(c['pico'], (0, 0, 0), .4))
        cr.move_to(-5, cy - 7); cr.line_to(5, cy - 7); cr.line_to(0, cy - 1 + abre * 5); cr.close_path(); cr.fill()

    # cachetes
    cr.set_source_rgba(1, .45, .55, .35)
    for lado in (-1, 1):
        elipse(cr, lado * 30, cy - 6, 7, 4); cr.fill()

    acc, ca = c['accesorio'], c['color_accesorio']
    if acc == 'bufanda':
        cr.set_source_rgb(*ca)
        cr.move_to(-rx * .78, cy + 2); cr.curve_to(-20, cy + 10, 20, cy + 10, rx * .78, cy + 2)
        cr.line_to(rx * .74, cy + 11); cr.curve_to(20, cy + 20, -20, cy + 20, -rx * .74, cy + 11)
        cr.close_path(); cr.fill()
        ond = math.sin(t * 3.2) * 4 + e['viento'] * 8          # la punta ondea
        cr.move_to(rx * .35, cy + 12); cr.curve_to(rx * .5 + ond * .3, cy + 30, rx * .5 + ond, cy + 40, rx * .62 + ond, cy + 46)
        cr.line_to(rx * .62 + ond - 12, cy + 48); cr.curve_to(rx * .3, cy + 34, rx * .22, cy + 24, rx * .18, cy + 13)
        cr.close_path(); cr.fill()
        cr.set_source_rgba(1, 1, 1, .25); cr.set_line_width(2)
        cr.move_to(-rx * .6, cy + 8); cr.curve_to(-15, cy + 14, 15, cy + 14, rx * .6, cy + 8); cr.stroke()
    elif acc == 'gorro':
        cr.set_source_rgb(*ca)
        cr.move_to(-rx * .78, cy - ry * .62)
        cr.curve_to(-rx * .7, cy - ry * 1.35, rx * .7, cy - ry * 1.35, rx * .78, cy - ry * .62); cr.close_path(); cr.fill()
        cr.set_source_rgb(*mezcla(ca, (1, 1, 1), .4))
        cr.rectangle(-rx * .82, cy - ry * .7, rx * 1.64, 9); cr.fill()
        cr.arc(math.sin(t * 2) * 2, cy - ry * 1.18, 8, 0, 2 * math.pi); cr.fill()
    elif acc == 'lentes':
        cr.set_source_rgb(*ca); cr.set_line_width(3.2)
        for lado in (-1, 1):
            cr.arc(lado * 17, cy - 23, 17, 0, 2 * math.pi); cr.stroke()
        cr.move_to(-2, cy - 25); cr.line_to(2, cy - 25); cr.stroke()

    # laptop cuando escribe
    if e['laptop'] > 0:
        a = e['laptop']
        cr.save(); cr.translate(0, -4 - sent * 10)
        cr.set_source_rgba(.13, .14, .22, a); rr(cr, -36, -40, 72, 40, 5); cr.fill()
        g = cairo.LinearGradient(0, -38, 0, -4)
        g.add_color_stop_rgba(0, .28, .9, .82, .95 * a); g.add_color_stop_rgba(1, .15, .4, .6, .95 * a)
        cr.set_source(g); rr(cr, -32, -36, 64, 31, 3); cr.fill()
        cr.set_source_rgba(1, 1, 1, .7 * a); cr.set_line_width(2)
        for i in range(3):                                        # líneas de código que corren
            w = 14 + (math.sin(t * 5 + i * 1.7) + 1) * 12
            cr.move_to(-26, -29 + i * 8); cr.line_to(-26 + w, -29 + i * 8); cr.stroke()
        cr.set_source_rgba(.2, .21, .3, a); rr(cr, -42, -4, 84, 7, 3); cr.fill()
        cr.restore()
        for lado in (-1, 1):                                      # manitas que teclean
            tap = max(0, math.sin(t * 18 + lado * 1.6)) * 4
            cr.set_source_rgba(*oscuro, a); elipse(cr, lado * 20, -6 - sent * 10 - tap, 8, 5); cr.fill()


def rr(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def texto_layout(cr, txt, ancho, tam=17):
    import gi
    gi.require_version('Pango', '1.0'); gi.require_version('PangoCairo', '1.0')
    from gi.repository import Pango, PangoCairo
    lay = PangoCairo.create_layout(cr)
    lay.set_font_description(Pango.FontDescription(f'Inter SemiBold {tam}px'))
    lay.set_width(int(ancho * Pango.SCALE)); lay.set_wrap(Pango.WrapMode.WORD_CHAR)
    lay.set_text(txt, -1)
    return lay, PangoCairo


def burbuja(cr, cairo, tipo, txt, cx, top, t, alfa, ancho_max):
    """Burbuja de diálogo o de pensamiento encima de la cabeza (cx, top)."""
    fondo, borde = (1, .99, .97), (.42, .31, .85)
    if txt:
        lay, PC = texto_layout(cr, txt, min(340, ancho_max - 60))
        tw, th = lay.get_pixel_size()
    else:
        lay, tw, th = None, 54, 14
    bw, bh = tw + 34, th + 26
    bx = min(max(cx - bw * .35, 8), ancho_max - bw - 8)
    by = top - bh - (34 if tipo == 'pensar' else 22)
    sube = (1 - alfa) * 10
    by += sube
    cr.push_group()
    if tipo == 'pensar':
        # nube: bordes de círculos + dos bolitas que llevan a la cabeza
        cr.set_source_rgb(*fondo)
        rr(cr, bx, by, bw, bh, min(22, bh / 2)); cr.fill()
        n = max(3, int(bw / 34))
        for i in range(n):
            x = bx + 14 + i * (bw - 28) / (n - 1)
            elipse(cr, x, by + 3, 17, 12); cr.fill(); elipse(cr, x, by + bh - 3, 17, 12); cr.fill()
        for i, (r, d) in enumerate(((8, 18), (5, 34))):
            elipse(cr, cx + 6 + i * 6, by + bh + d - 4, r, r); cr.fill()
    else:
        cr.set_source_rgb(*fondo)
        rr(cr, bx, by, bw, bh, 16); cr.fill()
        tx = min(max(cx, bx + 22), bx + bw - 22)
        cr.move_to(tx - 9, by + bh - 1); cr.line_to(cx + 2, top - 6); cr.line_to(tx + 9, by + bh - 1); cr.close_path(); cr.fill()
    grp = cr.pop_group()
    cr.save(); cr.translate(0, 4); cr.set_source_rgba(0, 0, 0, .25 * alfa); cr.mask(grp); cr.restore()   # sombra
    cr.set_source(grp); cr.paint_with_alpha(alfa)
    cr.set_source_rgba(*borde, .9 * alfa); cr.set_line_width(2.5)
    rr(cr, bx + .5, by + .5, bw - 1, bh - 1, 16 if tipo != 'pensar' else min(22, bh / 2)); cr.stroke()
    if lay:
        cr.set_source_rgba(.12, .09, .22, alfa); cr.move_to(bx + 17, by + 13); PC.show_layout(cr, lay)
    else:                                                     # puntitos que «piensan»
        for i in range(3):
            k = (math.sin(t * 5 - i * .9) + 1) / 2
            cr.set_source_rgba(*borde, (.35 + .65 * k) * alfa)
            cr.arc(bx + bw / 2 - 16 + i * 16, by + bh / 2 - k * 3, 5, 0, 2 * math.pi); cr.fill()


def zetas(cr, cx, top, t):
    for i in range(3):
        k = ((t * .45 + i / 3) % 1)
        cr.set_source_rgba(.85, .82, 1, (1 - k) * .9)
        cr.select_font_face('Inter', 0, 1); cr.set_font_size(16 + k * 14)
        cr.move_to(cx + 22 + k * 30 + math.sin(k * 6) * 5, top - k * 70); cr.show_text('z')


# ───────────────────────── comportamiento ─────────────────────────

class Compa:
    def __init__(s, SW, conf):
        s.SW, s.c = SW, conf
        now = time.time()
        s.x, s.dir, s.meta = SW * .72, -1, None
        s.modo, s.hasta = 'quieto', now + 2
        s.ph, s.parp_t, s.parpado = 0., now + 2, 0.
        s.mira, s.mira_meta, s.mira_t = [0., 0.], [0., 0.], now
        s.orden, s.orden_t, s.ultima = None, 0, now
        s.alfa_b, s.laptop, s.sent, s.salto_t = 0., 0., 0., -9

    def leer_orden(s):
        try:
            m = os.stat(ORDEN).st_mtime
        except OSError:
            return
        if m == s.orden_t:
            return
        s.orden_t = m
        try:
            o = json.load(open(ORDEN))
        except Exception:
            return
        now = time.time()
        if now - o.get('t', 0) > 30:
            return
        a = o.get('accion', 'libre')
        s.ultima = now
        if a == 'libre':
            s.orden = None; s.modo, s.hasta = 'quieto', now + 1; return
        d = o.get('dura')
        if d is None:
            d = {'decir': 2.5 + len(o.get('texto', '')) / 13, 'pensar': 5, 'escribir': 8,
                 'saludar': 2.6, 'dormir': 0, 'ir': 0}.get(a, 4)
        o['inicio'] = now; o['fin'] = now + d if d else float('inf')
        if a == 'ir':
            s.meta = max(70, min(s.SW - 70, float(o.get('x', .5)) * s.SW))
        if a == 'saludar':
            s.salto_t = now
        s.orden = o

    def tic(s, dt, now):
        s.leer_orden()
        o = s.orden
        if o and now > o['fin']:
            s.orden = o = None; s.modo, s.hasta = 'quieto', now + 2
        accion = o['accion'] if o else None
        camina = False
        if accion == 'ir' or (not o and s.modo == 'caminar'):
            d = s.meta - s.x
            if abs(d) < 3:
                if accion == 'ir':
                    s.orden = None
                s.modo, s.hasta = 'quieto', now + random.uniform(3, 8)
            else:
                s.dir = 1 if d > 0 else -1
                s.x += s.dir * min(abs(d), s.c['velocidad'] * dt * (1.6 if accion == 'ir' else 1))
                camina = True
        elif not o:
            if now - s.ultima > 600:
                s.modo = 'dormir'
            elif now > s.hasta:
                r = random.random()
                if r < .6:
                    s.modo = 'caminar'
                    s.meta = random.uniform(120, s.SW - 120)
                    if abs(s.meta - s.x) < 150:
                        s.meta = min(max(s.x + random.choice((-1, 1)) * 380, 120), s.SW - 120)
                elif r < .8:
                    s.modo, s.hasta = 'sentado', now + random.uniform(6, 14)
                else:
                    s.modo, s.hasta = 'quieto', now + random.uniform(3, 7)
                    s.salto_t = now if random.random() < .3 else s.salto_t   # saltito de alegría
        modo = accion or s.modo

        if camina:
            s.ph += dt * s.c['velocidad'] / 11 * (1.6 if accion == 'ir' else 1)
        # mirada
        if camina:
            s.mira_meta = [1, .1]
        elif modo == 'pensar':
            s.mira_meta = [.5, -.9]
        elif modo == 'escribir':
            s.mira_meta = [.2, .8]
        elif modo in ('decir', 'saludar'):
            s.mira_meta = [-.2 * s.dir, .2]                      # te mira a ti
        elif now > s.mira_t:
            s.mira_meta = [random.uniform(-1, 1), random.uniform(-.6, .5)]
            s.mira_t = now + random.uniform(.8, 2.5)
        k = min(1, dt * 9)
        s.mira = [s.mira[i] + (s.mira_meta[i] - s.mira[i]) * k for i in range(2)]
        # parpadeo
        if now > s.parp_t:
            s.parp_t = now + random.uniform(2.2, 5.5); s.parp_ini = now
        pb = now - getattr(s, 'parp_ini', -9)
        s.parpado = max(0, 1 - abs(pb - .07) / .07) if pb < .14 else 0
        # transiciones suaves
        obj_b = 1 if modo in ('decir', 'pensar') else 0
        s.alfa_b += (obj_b - s.alfa_b) * min(1, dt * 8)
        s.laptop += ((1 if modo == 'escribir' else 0) - s.laptop) * min(1, dt * 7)
        s.sent += ((1 if modo in ('sentado', 'dormir', 'escribir') else 0) - s.sent) * min(1, dt * 6)
        return modo, camina

    def estado(s, modo, camina, now):
        t = now
        sp = math.sin(s.ph)
        hs = now - s.salto_t
        salto = abs(math.sin(hs * 6.5)) * 16 * (1 - hs / 1.2) if hs < 1.2 else 0
        respira = math.sin(t * 2.1) * .018
        e = dict(bob=abs(sp) * 5 if camina else 0, squash=(abs(sp) * .03 if camina else respira) - (salto > 1) * .04,
                 sentado=s.sent, salto=salto, pie_i=max(0, sp) * 9 if camina else 0, pie_d=max(0, -sp) * 9 if camina else 0,
                 avance=sp * 5 if camina else 0, paso=sp, mira=s.mira, parpado=s.parpado,
                 dormido=modo == 'dormir', laptop=s.laptop, viento=1 if camina else 0,
                 boca=(abs(math.sin(t * 14)) if modo == 'decir' and now - s.orden['inicio'] < len(s.orden.get('texto', '')) / 30 else 0),
                 ala_i=.15 + (sp * .2 if camina else math.sin(t * 2) * .04), ala_d=.15 + (-sp * .2 if camina else math.sin(t * 2) * .04))
        if modo == 'saludar':
            e['ala_d'] = -2.3 + math.sin(t * 13) * .45
        if modo == 'dormir':
            e['squash'] = math.sin(t * 1.2) * .03
        return e


# ───────────────────────── servidor y órdenes ─────────────────────────

def servidor():
    import cairo, gi
    gi.require_version('Gtk', '3.0'); gi.require_version('Gdk', '3.0')
    from gi.repository import Gtk, Gdk, GLib
    os.makedirs(CACHE, exist_ok=True)
    conf = cargar_conf()
    disp = Gdk.Display.get_default()
    mon = disp.get_primary_monitor() or disp.get_monitor(0)
    wa = mon.get_workarea()
    win = Gtk.Window(type=Gtk.WindowType.POPUP)
    scr = win.get_screen(); win.set_visual(scr.get_rgba_visual()); win.set_app_paintable(True)
    win.set_keep_above(True); win.set_accept_focus(False)
    win.set_default_size(W, H); win.resize(W, H)
    compa = Compa(wa.width, conf)
    est = {'t': time.time(), 'pos': None, 'conf_t': 0}

    def recargar():
        try:
            m = os.stat(CONF).st_mtime
        except OSError:
            return
        if m != est['conf_t']:
            est['conf_t'] = m; compa.c = cargar_conf()

    def pintar(_w, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE); cr.set_source_rgba(0, 0, 0, 0); cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        lx, modo, e, now, s = est['dibujo']
        cr.save(); cr.translate(lx, H - 8); cr.scale(s * compa.dir, s)
        dibujar_compa(cr, cairo, compa.c, e, now)
        cr.restore()
        top = H - 8 - (130 + 10 * (e['salto'] > 0)) * s
        if modo == 'dormir':
            zetas(cr, lx, top + 20, now)
        if compa.alfa_b > .02:
            o = compa.orden or {}
            txt = o.get('texto', '')
            if modo == 'decir':
                txt = txt[:int((now - o.get('inicio', now)) * 30) + 1]
            burbuja(cr, cairo, 'pensar' if modo == 'pensar' else 'decir', txt, lx, top, now, compa.alfa_b, W)

    def tic():
        now = time.time(); dt = min(.1, now - est['t']); est['t'] = now
        if int(now) % 2 == 0:
            recargar()
        modo, camina = compa.tic(dt, now)
        s = compa.c['tamano']
        wx = int(min(max(compa.x - W / 2, 0), wa.width - W)) + wa.x
        wy = wa.y + wa.height - H
        if est['pos'] != (wx, wy):
            win.move(wx, wy); est['pos'] = (wx, wy)
        est['dibujo'] = (compa.x + wa.x - wx, modo, compa.estado(modo, camina, now), now, s)
        win.queue_draw()
        return True

    win.connect('draw', pintar)
    win.connect('realize', lambda *_: win.input_shape_combine_region(cairo.Region()))
    tic(); win.show_all(); win.input_shape_combine_region(cairo.Region())
    GLib.timeout_add(33, tic)
    Gtk.main()


def mandar(accion, **kw):
    os.makedirs(CACHE, exist_ok=True)
    o = dict(accion=accion, t=time.time(), **kw)
    tmp = ORDEN + '.tmp'
    json.dump(o, open(tmp, 'w'), ensure_ascii=False); os.replace(tmp, ORDEN)


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__); return
    cmd, resto = argv[0], argv[1:]
    kw = {}
    if '--dura' in resto:
        i = resto.index('--dura'); kw['dura'] = float(resto[i + 1]); del resto[i:i + 2]
    if cmd == 'servidor':
        servidor()
    elif cmd in ('decir', 'pensar'):
        mandar(cmd, texto=' '.join(resto), **kw)
    elif cmd == 'ir':
        mandar('ir', x=float(resto[0]), **kw)
    elif cmd in ('escribir', 'saludar', 'dormir', 'libre'):
        mandar(cmd, **kw)
    else:
        print(__doc__); sys.exit(1)


if __name__ == '__main__':
    main(sys.argv[1:])
