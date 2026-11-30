# Tiza ✏️

**Una capa invisible encima de tu pantalla donde una IA (o tú) dibuja para enseñarte.**
*An invisible overlay on top of your screen where an AI (or you) draws to teach.*

![demo](docs/demo.png)

Aprender viendo: en vez de leer «haz clic en el tercer botón de la izquierda», alguien te lo **señala en tu propia pantalla**, paso a paso. Tiza dibuja flechas, círculos, subrayados, pasos numerados y un reflector, con tinta de pincel animada. **Los clics pasan a través**: sigues usando tu PC normal mientras ves los dibujos.

## Instalar (Linux, X11)

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0
python3 tiza.py servidor &        # abre la capa
```
Necesita un compositor (Cinnamon, GNOME, KDE, picom…) para la transparencia.

## Usar

```bash
python3 tiza.py flecha 800 900 300 420 "Abre este menú"
python3 tiza.py circulo 2200 230 80 "Guardar"
python3 tiza.py caja 500 350 760 400 "Tus estadísticas"
python3 tiza.py subraya 430 870 1450 "Esta línea"
python3 tiza.py paso 1 70 435 "Primero aquí"
python3 tiza.py foco 640 371 150 "Mira solo esto"
python3 tiza.py texto 1100 1050 "Hola 👋"
python3 tiza.py borrar
```
Opciones: `--dura N` (segundos, por defecto 25) · `--color oro|turquesa|coral|blanco`.
Coordenadas en píxeles reales de la pantalla.

Cualquier programa puede dibujar: Tiza lee `~/.cache/tiza/escena.json`. Así un asistente de IA (por ejemplo Claude Code) puede guiarte mientras habla contigo.

## Hoja de ruta
- [x] Pizarra: flechas, círculos, cajas, subrayados, pasos, reflector
- [ ] Voz: hablas por el micrófono y la IA responde mientras dibuja
- [ ] Cámara: mostrarle a la IA un papel u objeto
- [ ] Windows y macOS

## Licencia
MIT
