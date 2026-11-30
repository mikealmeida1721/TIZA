# TIZA ✏️

**Una capa invisible encima de tu pantalla donde una IA (o tú) dibuja para enseñarte.**
*An invisible overlay on top of your screen where an AI (or you) draws to teach.*

![demo](docs/demo.png)

Aprender viendo: en vez de leer «haz clic en el tercer botón de la izquierda», alguien te lo **señala en tu propia pantalla**, paso a paso. TIZA dibuja flechas, círculos, subrayados, pasos numerados y un reflector, con tinta de pincel animada. **Los clics pasan a través**: sigues usando tu PC normal mientras ves los dibujos.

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

Cualquier programa puede dibujar: TIZA lee `~/.cache/tiza/escena.json`. Así un asistente de IA (por ejemplo Claude Code) puede guiarte mientras habla contigo.

## compa 🦉 — un compañero que vive en tu pantalla

![compa](docs/compa.png)

Un búho chiquito que camina por la parte de abajo, parpadea, mira alrededor, se sienta y se duerme. Cuando tu IA trabaja, **lo ves trabajar**: piensa, teclea en su laptop y te habla con burbujas. Los clics también pasan a través.

```bash
./compa.py servidor &
./compa.py decir "¡Listo, ya subí el video!"
./compa.py pensar        # burbuja de pensamiento
./compa.py escribir      # se pone a teclear
./compa.py saludar | dormir | libre
```

**Personalízalo** en `~/.config/tiza/compa.json` (se recarga solo):

```json
{"cuerpo": "#6b4fd8", "ojos": "#ffc45a", "accesorio": "bufanda", "color_accesorio": "#47e6d2", "tamano": 1.25}
```

Accesorios: `bufanda`, `gorro`, `lentes`, `ninguno`.

**Con Claude Code**, añade *hooks* para que reaccione solo: `UserPromptSubmit` → `compa.py pensar --dura 0`, `PreToolUse` → `compa.py escribir --dura 25`, `Stop` → `compa.py decir "¡Listo!"`.

## Hoja de ruta
- [x] Pizarra: flechas, círculos, cajas, subrayados, pasos, reflector
- [ ] Voz: hablas por el micrófono y la IA responde mientras dibuja
- [ ] Cámara: mostrarle a la IA un papel u objeto
- [ ] Windows y macOS

## Licencia
MIT
