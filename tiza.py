#!/usr/bin/python3
"""tiza.py — capa invisible encima de la pantalla donde una IA (o tú) dibuja para enseñar.
No bloquea clics (todo pasa a través). Tinta de pincel con brillo y animación de dibujo.

  tiza.py servidor                      # abre la capa (queda corriendo)
  tiza.py flecha x0 y0 x1 y1 [texto]    # flecha que apunta a (x1,y1)
  tiza.py circulo x y r [texto]         # círculo a mano alrededor de algo
  tiza.py caja x0 y0 x1 y1 [texto]      # rectángulo a mano
  tiza.py subraya x0 y x1 [texto]       # subrayado
  tiza.py paso n x y [texto]            # insignia numerada (paso 1, 2, 3…)
  tiza.py foco x y r [texto]            # oscurece todo menos un círculo (reflector)
  tiza.py texto x y "mensaje"           # nota escrita
  tiza.py borrar                        # limpia todo
Opciones: --dura N (segundos, por defecto 25) · --color oro|turquesa|coral|blanco
Coordenadas reales de la pantalla."""
import sys, os, json, time, math, random

ESCENA = os.path.expanduser('~/.cache/tiza/escena.json')
COLORES = {   # (inicio, fin) del degradado de la tinta
    'oro': ((1.00, 0.86, 0.45), (1.00, 0.55, 0.25)),
    'turquesa': ((0.45, 0.98, 0.88), (0.25, 0.65, 1.00)),
    'coral': ((1.00, 0.55, 0.50), (0.95, 0.30, 0.55)),
    'blanco': ((1.00, 1.00, 1.00), (0.80, 0.85, 1.00)),
}
FONDO = (0.055, 0.05, 0.13)
ANCHO_TINTA = 9.0
T_DIBUJO = 0.6


def leer():
    try:
        return json.load(open(ESCENA))
    except Exception:
        return []


def guardar(e):
    os.makedirs(os.path.dirname(ESCENA), exist_ok=True)
    tmp = ESCENA + '.tmp'
    json.dump(e, open(tmp, 'w')); os.replace(tmp, ESCENA)


def agregar(fig):
    e = [f for f in leer() if time.time() < f['t'] + f['dura']]
    e.append(fig); guardar(e)


# ------------------------------------------------------------------ geometría
def temblor(seed):
    r = random.Random(seed)
    return lambda a=2.0: r.uniform(-a, a)


def suaviza(pts, n=6):
    """Catmull-Rom: convierte pocos puntos en una curva de pincel suave"""
    if len(pts) < 3:
        return pts
    p = [pts[0]] + pts + [pts[-1]]; out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for s in range(n):
            t = s / n; t2 = t * t; t3 = t2 * t
            out.append(tuple(0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                    + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in (0, 1)))
    out.append(pts[-1]); return out


def corta(pts, k):
    """parte de la polilínea hasta el avance k (0..1)"""
    if k >= 1 or len(pts) < 2:
        return pts
    largo = [0.0]
    for a, b in zip(pts, pts[1:]):
        largo.append(largo[-1] + math.dist(a, b))
    lim = largo[-1] * k; out = [pts[0]]
    for i in range(1, len(pts)):
        if largo[i] <= lim:
            out.append(pts[i])
        else:
            a, b = pts[i - 1], pts[i]; u = (lim - largo[i - 1]) / max(1e-6, largo[i] - largo[i - 1])
            out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)); break
    return out


def puntos(f):
    j = temblor(f['t']); p = f['p']; t = f['tipo']
    if t == 'flecha':
        x0, y0, x1, y1 = p
        cx, cy = (x0 + x1) / 2 + j(40), (y0 + y1) / 2 + j(40)
        return [[((1 - u) ** 2 * x0 + 2 * (1 - u) * u * cx + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cy + u * u * y1)
                 for u in (i / 40 for i in range(41))]]
    if t == 'circulo':
        x, y, r = p; base = [(x + (r + j(5)) * math.cos(a), y + (r * 0.9 + j(5)) * math.sin(a))
                             for a in (-0.5 + 2.2 * math.pi * i / 14 for i in range(15))]
        return [suaviza(base, 8)]
    if t == 'caja':
        x0, y0, x1, y1 = p; e = 10
        lados = [[(x0 - e + j(), y0 + j(3)), (x1 + e + j(), y0 + j(3))], [(x1 + j(3), y0 - e + j()), (x1 + j(3), y1 + e + j())],
                 [(x1 + e + j(), y1 + j(3)), (x0 - e + j(), y1 + j(3))], [(x0 + j(3), y1 + e + j()), (x0 + j(3), y0 - e + j())]]
        return [suaviza([a, ((a[0] + b[0]) / 2 + j(2), (a[1] + b[1]) / 2 + j(2)), b], 10) for a, b in lados]
    if t == 'subraya':
        x0, y, x1 = p
        return [suaviza([(x0 + (x1 - x0) * u, y + j(3)) for u in (0, 0.33, 0.66, 1)], 10)]
    return []


# ------------------------------------------------------------------ dibujo (cairo)
def pincel(cr, cairo, pts, ancho, col, alfa, punta_gruesa=False):
    """trazo de pincel: más fino en las puntas, con brillo y degradado"""
    if len(pts) < 2:
        return
    n = len(pts)
    # brillo (halo) debajo
    cr.move_to(*pts[0])
    for q in pts[1:]:
        cr.line_to(*q)
    for w, a in ((ancho * 4.2, 0.05), (ancho * 2.6, 0.09), (ancho * 1.7, 0.14)):
        cr.set_source_rgba(*col[1], a * alfa); cr.set_line_width(w); cr.stroke_preserve()
    cr.new_path()
    # sombra para que se lea sobre fondos claros
    izq, der = [], []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1
        u = i / (n - 1)
        w = ancho * (0.25 + 0.75 * (math.sin(math.pi * min(u, 0.85 if punta_gruesa else 1) ** 0.9)) ** 0.5)
        if punta_gruesa and u > 0.5:
            w = max(w, ancho * 0.8)
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        izq.append((x + nx, y + ny)); der.append((x - nx, y - ny))
    for dx_, a_ in ((2.5, 0.35),):
        cr.move_to(izq[0][0] + dx_, izq[0][1] + dx_)
        for q in izq[1:] + der[::-1]:
            cr.line_to(q[0] + dx_, q[1] + dx_)
        cr.close_path(); cr.set_source_rgba(*FONDO, a_ * alfa); cr.fill()
    cr.move_to(*izq[0])
    for q in izq[1:] + der[::-1]:
        cr.line_to(*q)
    cr.close_path()
    g = cairo.LinearGradient(pts[0][0], pts[0][1], pts[-1][0], pts[-1][1])
    g.add_color_stop_rgba(0, *col[0], alfa); g.add_color_stop_rgba(1, *col[1], alfa)
    cr.set_source(g); cr.fill()


def chispa(cr, cairo, x, y, col, alfa):
    """la punta del lápiz mientras dibuja"""
    g = cairo.RadialGradient(x, y, 0, x, y, 22)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.95 * alfa); g.add_color_stop_rgba(0.3, *col[0], 0.7 * alfa); g.add_color_stop_rgba(1, *col[1], 0)
    cr.set_source(g); cr.arc(x, y, 22, 0, 2 * math.pi); cr.fill()


def rect_redondo(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2); cr.close_path()


def etiqueta(cr, cairo, txt, x, y, col, alfa, W, H):
    cr.select_font_face('Inter', 0, 1); cr.set_font_size(38)
    ext = cr.text_extents(txt); px, py = 22, 16
    w, h = ext.width + 2 * px, 38 + 2 * py
    x = min(max(x, 20), W - 20 - w); y = min(max(y - h, 20), H - 20 - h)
    # sombra suave
    for s, a in ((14, 0.10), (8, 0.14)):
        rect_redondo(cr, x - s / 2, y - s / 2 + 6, w + s, h + s, 18 + s / 2); cr.set_source_rgba(0, 0, 0, a * alfa); cr.fill()
    rect_redondo(cr, x, y, w, h, 16)
    cr.set_source_rgba(*FONDO, 0.90 * alfa); cr.fill_preserve()
    g = cairo.LinearGradient(x, y, x + w, y + h)
    g.add_color_stop_rgba(0, *col[0], alfa); g.add_color_stop_rgba(1, *col[1], alfa)
    cr.set_source(g); cr.set_line_width(2.5); cr.stroke()
    # acento: barrita de color a la izquierda
    rect_redondo(cr, x + 8, y + 14, 5, h - 28, 2.5); cr.set_source(g); cr.fill()
    cr.move_to(x + px + 4, y + py + 30); cr.set_source_rgba(0.99, 0.97, 0.93, alfa); cr.show_text(txt)


def dibujar(cr, cairo, f, ahora, W, H):
    edad = ahora - f['t']; k = min(1.0, edad / T_DIBUJO); k = 1 - (1 - k) ** 3   # arranca rápido, frena suave
    alfa = 1.0 - max(0.0, (edad - (f['dura'] - 0.8)) / 0.8)
    if alfa <= 0:
        return
    col = COLORES.get(f.get('color', 'oro'), COLORES['oro']); t = f['tipo']; p = f['p']
    if t == 'foco':
        x, y, r = p; r2 = r * (1.6 - 0.6 * k)
        g = cairo.RadialGradient(x, y, r2 * 0.92, x, y, r2 * 1.25)
        g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0.02, 0.02, 0.06, 0.62 * alfa * k)
        cr.set_source(g); cr.paint()
        pincel(cr, cairo, [(x + r2 * math.cos(a), y + r2 * math.sin(a)) for a in (2 * math.pi * i / 90 for i in range(91))], 3, col, alfa * 0.8)
    elif t == 'paso':
        n, x, y = p; r = 30 * (0.6 + 0.4 * k)
        g = cairo.RadialGradient(x, y, 0, x, y, r * 2.4)
        g.add_color_stop_rgba(0, *col[1], 0.35 * alfa); g.add_color_stop_rgba(1, *col[1], 0)
        cr.set_source(g); cr.arc(x, y, r * 2.4, 0, 2 * math.pi); cr.fill()
        g = cairo.LinearGradient(x - r, y - r, x + r, y + r)
        g.add_color_stop_rgba(0, *col[0], alfa); g.add_color_stop_rgba(1, *col[1], alfa)
        cr.arc(x, y, r, 0, 2 * math.pi); cr.set_source(g); cr.fill()
        cr.select_font_face('Inter', 0, 1); cr.set_font_size(34); s = str(int(n)); e = cr.text_extents(s)
        cr.move_to(x - e.width / 2 - e.x_bearing, y + e.height / 2); cr.set_source_rgba(*FONDO, alfa); cr.show_text(s)
    else:
        for trazo in puntos(f):
            parte = corta(trazo, k)
            pincel(cr, cairo, parte, ANCHO_TINTA, col, alfa, punta_gruesa=(t == 'flecha'))
            if k < 1 and len(parte) > 1:
                chispa(cr, cairo, *parte[-1], col, alfa)
            if t == 'flecha' and k >= 1:
                (xa, ya), (xb, yb) = trazo[-6], trazo[-1]; ang = math.atan2(yb - ya, xb - xa)
                for s in (1, -1):
                    pincel(cr, cairo, [(xb - 40 * math.cos(ang + s * 0.5) * (1 - u), yb - 40 * math.sin(ang + s * 0.5) * (1 - u))
                                       for u in (i / 8 for i in range(9))], ANCHO_TINTA, col, alfa)
    txt = f.get('texto')
    if txt and k > 0.5:
        a2 = alfa * min(1, (k - 0.5) / 0.4)
        x, y = posicion_etiqueta(f)
        etiqueta(cr, cairo, txt, x, y + 10 * (1 - a2), col, a2, W, H)


def posicion_etiqueta(f):
    p = f['p']; t = f['tipo']
    if t == 'flecha':
        return (p[0] - 30, p[1] - 14)
    if t in ('circulo', 'foco'):
        return (p[0] + p[2] * 0.75, p[1] - p[2] * 0.8)
    if t == 'caja':
        return (p[0], p[1] - 18)
    if t == 'subraya':
        return (p[0], p[1] - 20)
    if t == 'paso':
        return (p[1] + 50, p[2] + 36)
    return (p[0], p[1])


def servidor():
    import gi
    gi.require_version('Gtk', '3.0'); gi.require_version('Gdk', '3.0')
    from gi.repository import Gtk, Gdk, GLib
    import cairo
    w = Gtk.Window(type=Gtk.WindowType.POPUP)
    scr = w.get_screen(); w.set_visual(scr.get_rgba_visual()); w.set_app_paintable(True)
    import warnings; warnings.simplefilter("ignore", DeprecationWarning)
    W, H = scr.get_width(), scr.get_height()
    w.move(0, 0); w.resize(W, H)
    w.set_keep_above(True); w.set_accept_focus(False)
    estado = {'e': [], 'mt': 0, 'vacio': True}

    def pintar(_, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE); cr.set_source_rgba(0, 0, 0, 0); cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER); ahora = time.time()
        for f in sorted(estado['e'], key=lambda f: f['tipo'] != 'foco'):   # el reflector va debajo de todo
            if f['tipo'] == 'texto':
                f = dict(f, tipo='nota')
            dibujar(cr, cairo, f, ahora, W, H)

    def tic():
        try:
            mt = os.path.getmtime(ESCENA)
            if mt != estado['mt']:
                estado['mt'] = mt; estado['e'] = leer()
        except OSError:
            estado['e'] = []
        estado['e'] = [f for f in estado['e'] if time.time() < f['t'] + f['dura']]
        if estado['e'] or not estado['vacio']:   # sin dibujos, no gasta CPU
            w.queue_draw()
        estado['vacio'] = not estado['e']
        return True

    w.connect('draw', pintar)
    w.connect('realize', lambda *_: w.input_shape_combine_region(cairo.Region()))   # los clics pasan a través
    w.show_all(); w.input_shape_combine_region(cairo.Region())
    GLib.timeout_add(16, tic)
    Gtk.main()


if __name__ == '__main__':
    a = sys.argv[1:]
    dura, color = 25.0, 'oro'
    for op in ('--dura', '--color'):
        if op in a:
            i = a.index(op); v = a[i + 1]; del a[i:i + 2]
            if op == '--dura':
                dura = float(v)
            else:
                color = v
    if not a:
        print(__doc__); sys.exit(0)
    c = a[0]
    if c == 'servidor':
        servidor()
    elif c == 'borrar':
        guardar([])
    else:
        n = {'flecha': 4, 'circulo': 3, 'caja': 4, 'texto': 2, 'subraya': 3, 'paso': 3, 'foco': 3}[c]
        p = [float(x) for x in a[1:1 + n]]
        texto = ' '.join(a[1 + n:]) or None
        agregar({'tipo': c, 'p': p, 'texto': texto, 't': time.time(), 'dura': dura, 'color': color})
