# design2fusion

Convierte diseños de **Figma, Penpot y FigCraft** en **nodos de Fusion (DaVinci Resolve)**:
un nodo por elemento, con el nombre que le diste en el diseño, ya posicionado y **sin
conexiones** — las armás vos según la animación.

El texto no se hornea: se convierte en un **Text+ editable** con su contenido, fuente,
tamaño, color y posición. Las formas e imágenes salen como **Loader** con la capa a frame
completo, así al conectarlas aparecen en su lugar sin Transform ni Merge.

Estado: **v0.2.0** — probado con FigCraft 0.18.1 y DaVinci Resolve 21.

## Requisitos

| Pieza | Para qué | Obligatorio |
| --- | --- | --- |
| Python 3.10+ | correr el script | sí |
| [`figcraft-cli`](https://github.com/storytold/figcraft) | leer `.figcraft`, `.penpot`, `.fig` y JSON REST | sí (salvo URLs de Figma); probado con 0.19.0, que exige `--automation-*-root` al lanzar `mcp` — el cliente los pasa (y reintenta sin ellos en versiones viejas) |
| ImageMagick (`convert` o `magick`) | convertir las capas PNG a EXR — el `Loader` de Fusion solo lee EXR | sí |
| [`figma2fusion`](https://github.com/TulunLK/figma2fusion) | resolver URLs / file keys de Figma por la API REST | solo para Figma por URL |
| DaVinci Resolve 18+ | usar el `.comp` y el kit | para la salida |

## Instalación

```bash
git clone https://github.com/TulunLK/design2fusion.git
cd design2fusion
ln -s "$PWD/design2fusion" ~/.local/bin/design2fusion   # o copiá el archivo a ~/.local/bin
```

No tiene dependencias de Python fuera de la biblioteca estándar.

## Uso

### CLI (línea de comandos)

```bash
# un archivo local, el frame principal
design2fusion slide.figcraft

# elegir frame y exportar a 2x
design2fusion lowerthird.penpot --frame "Lower Third" --scale 2

# carpeta de salida concreta
design2fusion figma_file.json -o ./salida

# Figma por URL o file key (delega en figma2fusion)
design2fusion "https://www.figma.com/design/KEY/Nombre?node-id=3-1"

# interfaz web local (arranca servidor + abre navegador)
design2fusion --ui            # http://127.0.0.1:8765
```

### App de escritorio (GTK4 nativa)

```bash
# abrir app de escritorio (GTK4, sin navegador)
design2fusion --desktop

# o usando el launcher
launch_design2fusion.py --desktop
```

La app de escritorio es una interfaz gráfica completa con:
- Zona de arrastrar y soltar archivos
- Selector de frame y escala
- Vista previa del resultado
- Navegador de capas

| Flag | Qué hace |
| --- | --- |
| `--frame NOMBRE\|ID` | elige el frame a exportar (por defecto, el primero) |
| `--page NOMBRE` | elige la página |
| `-o, --out DIR` | carpeta de salida (por defecto `~/Documentos/MotionGraphic/design2fusion/<frame>`) |
| `--scale N` | escala de las capas PNG (1 por defecto; `--scale 2` para 2x) |
| `--prism` | (Automático) Se activa al pasar un `.zip`, usa `prism2fusion` para procesar exportaciones de Figma Prism |
| `--no-comp` | no genera el `.comp` |
| `--no-kit` | no genera el kit de `.setting` |
| `--json` | imprime el resultado como JSON (útil para scripts) |
| `--text-anim PRESET` | animación de los textos del `.comp`: `none`, `scale-in` o `letter-slide` (macros de Reactor instaladas en Resolve) |
| `--effect PRESET` | macro de efectos por capa: `none`, `auto` o el slug de una macro instalada (`--check-macros` lista los slugs; incluye las descubiertas de Reactor/Kartaverse) |
| `--effect-param CLAVE=VALOR` | sobrescribe un control de la macro (repetible; ver `--list-macro-params`) |
| `--check-macros` | lista presets registrados, macros descubiertas y repos de Reactor (incl. Kartaverse) |
| `--list-macro-params PRESET` | índice de controles expuestos de una macro (nombre → tool.input, default, rango) |
| `--doc-macro PRESET` | escribe la ficha Markdown de la macro (`all` = todas las instaladas) |
| `--doc-out DIR` | carpeta para `--doc-macro` (por defecto `<salida>/macros`) |
| `--vonk` | enlaza los textos a un JSON editable con Vonk Ultra en vez de hornearlos |
| `--calibrate-pair DISENO` | calibra una fuente con el diseño de FigCraft y un `.comp` de Fusion donde el texto se ve igual |
| `--fusion-comp COMP` | `.comp` de Fusion de referencia (con `--calibrate-pair`) |
| `--set-font FAMILIA[:ESTILO]` | guarda a mano el factor de una fuente (con `--size-scale`) |
| `--size-scale X` | factor de tamaño para `--set-font` (más factor = texto más chico) |
| `--fusion-tool NODO` | `TextPlus` concreto del comp si hay varios |
| `--layer CAPA` | capa de texto del diseño a calibrar (si hay varias) |
| `--frame-height PX` | alto del comp de Fusion (por defecto, el del diseño) |
| `--calibrate-font FAMILIA[:ESTILO] ...` | genera el comp de calibración tipográfica (5 filas 10–300 px por fuente; una fuente por comp) |
| `--measure-calibration PNG` | mide el render del comp de calibración (alto, ancho por px, escala em) |
| `--calibration-meta JSON` | json de medidas si no está junto al PNG |
| `--desktop` | abre la app GTK4 nativa |
| `--version` | versión |

### Macros de Reactor (texto y efectos)

`design2fusion` no redistribuye las macros: lee los `.setting` que ya tenés
instalados (Reactor o `~/.local/share/DaVinciResolve/Fusion/Macros/`) y los
inyecta en el `.comp` como `GroupOperator`/`MacroOperator` con los valores de la
capa ya puestos (texto, fuente, tamaño, posición, color; la entrada de imagen
cableada al nodo de la capa).

```bash
design2fusion slide.figcraft --text-anim letter-slide --effect neo-glow
design2fusion slide.figcraft --effect neo-glow --effect-param Intensity=0.4 \
    --effect-param Radius=2
design2fusion --check-macros              # qué hay instalado (y dónde)
design2fusion --list-macro-params neo-glow  # controles y defaults
design2fusion --doc-macro all --doc-out ~/mis-macros  # fichas Markdown
```

Cualquier macro instalada que exponga una entrada de imagen (`MainInput1`) se
**descubre sola**: aparece con su slug en `--check-macros` y se puede usar tal
cual (`--effect star-glow`, `--effect simpleoutline`, …). Eso cubre también las
macros de **Kartaverse**: se agrega el repo desde Reactor (Repo Manager → Add)
y, una vez instaladas, no hay que tocar el registro de design2fusion. Las macros
de texto (sin `MainInput1`) siguen entrando por `--text-anim` solo si están en
el registro.

`--doc-macro` genera la ficha Markdown de una macro (rol, archivo, tabla de
controles con nodo interno, default y rango, y ejemplos de uso): el "Atom to
Markdown" local, sin depender de la web.

Si la macro no está instalada, la capa sale con el nodo plano (`TextPlus`,
`Loader`, `Background`) y un aviso: el `.comp` siempre abre en Resolve. La
autodetección (`--effect auto`) mapea los efectos del diseño por tipo
(`glow` → `neo-glow`); los tipos sin preset se avisan para aplicarlos a mano.

### Textos enlazados con Vonk Ultra (`--vonk`)

Con Vonk Ultra instalado (viene con Kartaverse), `--vonk` hace que los textos del
`.comp` **lean un JSON** en vez de quedar horneados:

```bash
design2fusion slide.figcraft --vonk --text-anim scale-in
```

Genera `fusion/<frame>_textos.json` con `{ "<nodo>": "<texto>" }` y cablea:

```
TextosJSON (Fuse.vJSONFromFile) ──► <Nodo>JSON (Fuse.vJSONGet) ──► StyledText
```

La ruta del JSON se escribe **absoluta**, así el comp la sigue encontrando al
importarlo en Resolve. Editás el JSON, recargás el comp y los textos cambian sin
tocar el diseño.

Límites: `jsonutils.get` de Vonk solo lee **claves planas** (sin rutas anidadas
tipo `a.b`), por eso el sidecar es un JSON plano y no el `manifest.json`. Si Vonk
no está instalado, se avisa y los textos salen horneados como siempre.

En la app GTK4 es la casilla **"Enlazar a JSON (Vonk)"** junto a "Efecto de capa".

### Formas vectoriales nativas

Las formas con relleno sólido no salen como PNG: se reconstruyen con geometría de Fusion,
así que el color y el contorno quedan editables y la resolución es infinita.

- **Rectángulo / elipse** → `Background` + `RectangleMask` / `EllipseMask` (con
  `CornerRadius` cuando el diseño lo trae).
- **Polígono, estrella, vector, línea y flecha** → la capa se exporta a SVG con
  `figcraft-cli export --format svg` (el archivo queda en `capas/<nn>_<nombre>.svg`) y el
  contorno se convierte en `PolylineMask` + `BezierSpline` (puntos relativos al `Center`
  de la máscara, segmentos rectos), con el `Background` de relleno enganchado por
  `EffectMask`.

### Sombras paralelas

Las capas con *drop shadow* en el diseño emiten un `DropShadow` de ResolveFX
(`ofx.com.blackmagicdesign.resolvefx.DropShadow`, entrada `Source`) sobre el nodo
de la capa: `offsetX`/`offsetY` se convierten en `shadowAngle` + `ShadowDistance`
(normalizada al ancho), `blur` en `shadowBlur` (normalizado) y el alfa del color en
`shadowStrength`. El nodo de la capa conserva su nombre y el `ActiveTool` no cambia;
un `--effect` se aplica después de la sombra, no sobre el color plano.

### Vidrio ("Liquid Glass")

Las capas con *background blur* de Figma ya no salen como `Loader` + `SoftGlow`: se
reconstruye el vidrio completo, calcado de un comp real de Resolve 21.

- `<capa>Backdrop` (`PipeRouter`) es el punto de conexión: ahí entra lo que queda
  **detrás** del vidrio.
- `Glow` tenue → `Blur` → `Displace` con la máscara de la lente como `Foreground`
  (`Offset -0.78`, `RefractionStrength -1.5`, `Spread 0.85`): **refracción**, no
  desenfoque.
- La lente es `RectangleMask` (con `CornerRadius`) o `EllipseMask` según la forma,
  reducida con `ErodeDilate` (`XAmount -0.03`).
- Dos brillos de borde: pares de `BitmapMask` en `Subtract` con `Center` desplazado
  alimentan `Background` blancos (`TopLeftAlpha` 0.5 y 1.0).
- `Merge` final con `EffectMask` de la lente; el nodo conserva el nombre de la capa.

Sin desenfoque por defecto (`XBlurSize = 0`): si querés frost, subí ese valor en el
`Blur` del grupo. La cadena se validó visualmente en Resolve 21.

### Qué viene del diseño y qué agrega el generador

Figma, Penpot y FigCraft son programas de **diseño estático**: lo único que
aportan al pipeline es geometría y estilo (texto y tipografía, formas, rellenos,
vidrio, imágenes). Ninguno transmite animación, ni design2fusion la lee.

Lo que design2fusion **no** importa, sino que agrega del lado Fusion al escribir el
`.comp`:

- `--text-anim` (Scale In, Letter Slide): envuelve el texto en una macro de Reactor
  para que ya venga con entrada armada. Es una comodidad de Fusion, no un dato del
  diseño.
- `--effect` (Neo Glow, Star Glow…): cadenas de nodos de Fusion con la macro
  instalada en Resolve.
- Vidrio: `Glow`/`Blur`/`Displace`/`ErodeDilate`/`Merge` y los brillos de borde son
  nodos de Fusion construidos a partir del `backgroundBlur` del diseño.
- `--vonk`: sólo hace que el texto lea su contenido de un JSON editable.

En resumen: el resultado es un comp **estático y editable**; la animación, el ritmo
y la entrada/salida de los textos se hacen en Fusion.

### Posiciones en el comp

Por defecto (`CENTER_POSITIONS = True`, en `d2f/comp.py`) los nodos de texto, las
máscaras de forma y la lente del vidrio se emiten con su `Center` en **0,5 / 0,5**:
el elemento aparece en el centro del frame y se ubica a mano en Fusion. Así el
pivote coincide con el centro del elemento y escalar o rotar se comporta como se
espera. Las capas raster (`Loader` full-frame: fotos, gradientes, sombras) no se
recentran porque la posición viaja horneada en la imagen.

Para conservar el layout exacto del diseño, poner `CENTER_POSITIONS = False` en
`d2f/comp.py`.

### Tamaños de texto

Fusion no mide el `Size` de un `TextPlus` como una fracción limpia del alto del
frame: con `Size = px / alto` el texto sale ~1,21× más grande que en Figma (medido en
Resolve 21 con Montserrat comparando el ancho de una línea contra la imagen de
referencia, usando la franja —máscara, escala fiable— como regla). Por eso el
generador aplica `TEXT_SIZE_SCALE = 1.21` en `_text_size()`:
`Size = font_size_px / (alto * 1.21)`. Referencia en 1080p: 105 px → 0.0803,
40 px → 0.0306.

El factor se lee de forma automática y no hace falta tocar el código para
recalibrarlo: `D2F_TEXT_SIZE_SCALE` (variable de entorno) → `~/.config/design2fusion/text-size.json`
(`{"scale": 1.21}`) → `DEFAULT_TEXT_SIZE_SCALE` en `d2f/comp.py`. Para recalibrar con
otra fuente o formato alcanza con medir en el visor el ancho del texto y el de una
máscara conocida (la franja es la regla más fiable) y cambiar el número en el JSON.

### Ancho de línea (tracking)

El ancho entre caracteres no es constante: FigCraft hace *pixel-hinting* en textos
chicos (10–35 px) y Fusion renderiza vectorial continuo, así que la compensación
necesaria cambia con el tamaño. Por eso el tracking es una **curva de 5 puntos** en
`CALIBRATION_SIZES = (10, 35, 85, 175, 300)` px por cada `(familia, estilo)`:

- Si Pango está disponible, `compute_auto_tracking()` mide el ancho lógico de
  `AMANDA CARTER Agjy` a los 5 tamaños y lo compara con el avance de `hmtx`
  escalado; normaliza con el factor empírico de Resolve (~0,967 a 85 px). Así
  captura el grid-fitting real de 10 y 35 px.
- Sin Pango, parte del `tracking_base` (`xAvgCharWidth/upem`) y aplica la curva
  suave de `_CURVE_OFFSETS`: +0,012 a 10 px, +0,007 a 35, 0 a 85, −0,002 a 175 y
  −0,004 a 300 px.
- Si hay medición por par o manual, ésa manda; la automática sólo aplica a
  familias/estilos sin calibrar. La curva histórica `TEXT_TRACKING_POINTS`
  queda como último recurso.

`text_tracking(px, familia, estilo)` acepta un punto suelto (retrocompatible) o
la lista de N puntos ordenada por px, interpola linealmente entre los dos más
cercanos y satura en los extremos (≤10 px usa el punto de 10; ≥300 usa el de
300). Se emite como `CharacterSpacing` en cada `TextPlus` (y en el `Template` de
las macros de Reactor).

### Guía rápida: calibrar una fuente nueva

Cuando el diseño usa una fuente que la base no tiene medida, la app y la CLI lo
avisan (`auto: Familia Estilo (métricas OpenType)`) y ofrecen el camino corto.
En la app la sección **Calibración de fuentes** aparece sola y trae el desplegable
«¿Cómo calibrar una fuente nueva? (Guía rápida)» con los mismos pasos.

```bash
# 1) comp de prueba con 5 tamaños (10/35/85/175/300 px)
design2fusion --calibrate-font "Open Sans:Light" -o ./calibracion

# 2) abrilo en Resolve, exportá un PNG 1920x1080 y medí
design2fusion --measure-calibration ./calibracion/render.png --write-fonts

# 3) o ajuste manual, si preferís a ojo
design2fusion --set-font "Open Sans:Light" --size-scale 1.22 --font-tracking 0.97
```

Criterios del ajuste a ojo (botón **Manual…** en la app):

| Lo que ves en Fusion | Qué cambiar |
| --- | --- |
| más chico que el diseño | **bajar** el factor (`size_scale`) ~0,03 |
| más grande que el diseño | **subir** el factor ~0,03 |
| más angosto | **subir** `CharacterSpacing` ~0,005 |
| más ancho | **bajar** `CharacterSpacing` ~0,005 |

Recordá la dirección: `Size = px / (alto × factor)`, así que un factor más grande
hace el texto más chico.

### Calibración manual

El diálogo «Calibración manual» de la app abre con una fila por cada combinación
única de **(familia, estilo, px)** que haya en el diseño cargado, con el `Size`
que hoy emite el generador y el `CharacterSpacing` vigente ya precargados: sólo
hay que ajustar decimales si en Fusion no coincide. Sin diseño abierto muestra
una fila de ejemplo. La tabla usa un `Gtk.Grid` único para encabezados y filas,
así los títulos quedan siempre sobre su campo.

### Estado de calibración al cargar el diseño

Apenas elegís un archivo (antes de convertir), la app compara cada par
**(familia, estilo)** del diseño contra la base del usuario y la base incluida, y
muestra un banner sobre el formulario:

- **Verde** — todas las fuentes tienen una calibración verificada (`measured-pair`,
  `pair`, `pair-images`, `pango` o `manual`): «Todas las fuentes de este diseño ya
  están calibradas. Listo para convertir.»
- **Ámbar** — falta alguna: lista las que faltan (y las que ya están, si es
  mixto). Las entradas `opentype-metrics` cuentan como **sin calibrar**: son una
  estimación, no una medición.
- El botón del banner abre «Calibración manual» con **sólo esas fuentes
  precargadas** («Calibrar faltantes…» / «Calibrar ahora…»).

Dentro del diálogo, cada fila lleva su insignia **✓ Calibrada** o **⚠ Sin
calibrar**, y al guardar el banner se actualiza solo.

### Varios frames en un mismo diseño

El banner de diagnóstico agrupa el aviso **por frame** (`**Frame: Nombre**`),
con una lista de «⚠ Sin calibrar» (marcando «no instalada en el sistema» cuando
corresponde) y otra de «✓ Ya calibrados»; si un frame está completo, se resume
en una sola línea. El listado vive en un `Gtk.ScrolledWindow` de 180 px de alto
máximo, así un diseño con muchos frames no estira la ventana.

Si el documento tiene más de un frame y el campo **Frame** queda vacío, la app
procesa **todos** los frames: el análisis de fuentes los recorre todos, la
«Calibración manual» agrupa las filas bajo un encabezado `Frame: <nombre>`,
«Exportar kit de calibración…» genera un `calibracion_<Frame>.comp` (con su
`<Frame>.png`) por frame dentro de `Kit Calibracion/<Frame>/` (en la imagen
se tachan en rojo los textos cuyas fuentes ya están calibradas),
y «Convertir» escribe cada frame en `Diseño Convertido/<Frame>/`. Si escribís un
nombre en el campo Frame, se procesa sólo ese.

---
## Calibración por par (diseño ↔ Fusion)

La forma corta de calibrar: hacés el mismo texto en FigCraft y en Fusion con la
misma fuente, y le pasás los dos archivos.

```bash
design2fusion --calibrate-pair mi-diseno.figcraft \
    --fusion-comp /ruta/mi_texto.comp
```

Lee el `font_size_px` de la capa del diseño y el `Size` del `TextPlus` del comp,
y guarda `size_scale = px / (alto_del_frame × Size)` en
`~/.config/design2fusion/fonts.json`.

Si además le pasás **un PNG de cada lado** (el diseño y el render del comp, mismo
tamaño), mide la tinta de los dos y corrige lo que el ojo no ve:

```bash
design2fusion --calibrate-pair mi-diseno.figcraft \
    --fusion-comp /ruta/mi_texto.comp \
    --figcraft-png referencia.png --fusion-png render-fusion.png
```

- El **alto** de la referencia corrige el `Size` elegido a mano (si el comp quedó
  10 % grande, el factor sale de esa diferencia, no del valor cargado).
- El **ancho** restante da el `CharacterSpacing` necesario: FigCraft compone unas
  décimas por ciento más angosto que FreeType al mismo em, y eso no lo arregla el
  tamaño. Medido en Montserrat Black: `Size` 0,0843 y `cs` 0,9768 para 105 px.
  La entrada se guarda con `source: "pair-images"`. Si el comp tiene varios `TextPlus`, filtra
por la familia de la capa (y por el texto); con `--fusion-tool` o `--layer` se
elige a mano.

En la app hay una sección **Calibración de fuentes** que se activa sola cuando el
diseño usa un par familia/estilo que no está en la base (dos pesos de la misma
familia son dos filas): muestra la fuente y los px, pedís el `.comp` de Fusion,
calculás y se guarda; la próxima conversión ya sale calibrada (y regenera el comp
al terminar). La CLI avisa lo mismo después de convertir: lista las fuentes sin
calibrar y sugiere el comando exacto.

Si no querés hacer el comp de Fusion (o el resultado no te cierra), cada fila
tiene **Manual…**: un factor de tamaño y un tracking con los que ajustás a ojo
(sube el factor = sale más chico) y se guarda con `source: "manual"`. El
equivalente por consola:

```bash
design2fusion --set-font "Open Sans:Bold" --size-scale 1.19 --font-tracking 0.99
```

### Base de calibración (`fonts.json`)

El archivo del usuario (`~/.config/design2fusion/fonts.json`, se puede mover con
la variable `D2F_FONTS_JSON`) usa el esquema v2, por **familia → estilo**:

```json
{
 "version": 2,
 "fonts": {
  "Inter": {
   "Regular": {"size_scale": 1.17, "tracking": [[40, 1.0], [105, 1.0]],
               "source": "pair", "calibrated_at": "2026-12-04"}
  }
 }
}
```

- Cada entrada guarda su procedencia (`source`: `pair`, `pair-images`, `pango`,
  `manual`, `measured-pair`, `measured-images` u `opentype-metrics`) y, cuando
  aplica, los datos de la medición (`figcraft_px`, `fusion_size`,
  `frame_height`, `calibrated_at`).
- La clave `"*"` significa «vale para toda la familia»; es lo que usan las
  entradas viejas sin estilo, que se migran en memoria al leerlas (y se
  reescriben en v2 al guardar).
- Prioridad al buscar: **usuario → base medida incluida → métricas OpenType
  automáticas → factor por defecto (1,21)**.

### Índice de fuentes del sistema (`system_fonts.json`)

Al arrancar la app GTK4, la CLI o la UI web se escanea el sistema una sola vez
por proceso (`fc-list` más `~/.local/share/fonts`, `/usr/share/fonts`,
`/usr/local/share/fonts`) y se guarda `~/.config/design2fusion/system_fonts.json`
(familia → estilo → ruta, con `scanned_at`). La carpeta se crea sola y el
archivo se reescribe en cada arranque, así que un `.ttf` instalado a mano
aparece sin reiniciar nada más.

- **Subfamilias legacy**: `fc-match "Roboto:style=Thin"` devuelve
  `Roboto-Regular` (fallback), pero el índice registra `Roboto → thin` desde
  `Roboto,Roboto Thin|Thin,Regular|…/Roboto-Thin.ttf`. El aviso «no instalada
  en el sistema» sólo aparece cuando falta el archivo de verdad (p. ej.
  `Roboto ExtraLight`).
- **Resolución instantánea**: `resolve_font_file()` consulta primero el índice;
  `fc-match` queda como respaldo para familias que no estén en él.
  La base incluida (`d2f/data/fonts_predefinidos.json`) sólo trae lo medido en
  Resolve 21: Inter Regular 1,17, Montserrat Black 1,16, Roboto Regular
  (1,1719, `CharacterSpacing` 0,967) y **Roboto Thin** (1,1719, cs **0,968**),
  con `"source": "measured-pair"`. No se inventan valores.
  Los pesos finos no bajan del piso: `CharacterSpacing` nunca queda por debajo
  de 0,967 (Thin/Light medidos en 0,968; Regular en 0,967) y sólo sube hacia
  los pesos Black (`Montserrat Black` 0,9768).
- **Automático**: para una familia/estilo que no está en ninguna base, el
  generador lee el archivo de la fuente instalada (`.ttf/.otf/.ttc`) y calcula
  `(ascender − descender) / unitsPerEm` desde las tablas `hhea`/`OS/2` con
  `struct`, sin dependencias. El valor queda en la base con
  `"source": "opentype-metrics"` y la CLI lo informa como
  `auto: Familia Estilo (métricas OpenType)`, sin bloquear la conversión.
  Es una **estimación** (~4–5 % por encima del valor medido con renders): sirve
  para no arrancar del 1,21 genérico, no para reemplazar la calibración por par.
  Estas entradas emiten una curva de `CharacterSpacing` con piso 0,967: en
  pesos finos no baja de ahí (Roboto Thin medido 0,968) y sube hacia 0,977 en
  los Black. Si una entrada automática guardada viola el piso, se corrige sola
  al leerla (`tracking_version` 3).
  Si la familia **no está instalada** y fontconfig sólo devuelve un sustituto
  (por ejemplo Noto Sans cuando se pide Open Sans), esas métricas no se usan:
  la fuente queda como «sin calibrar» para que no se guarden números de otra
  tipografía. Si el archivo usa `USE_TYPO_METRICS` o si `hhea` difiere más de
  un 10 % de `OS/2`, se prioriza el juego `typo` (en Open Sans, `hhea` infla la
  caja a ~1,36 frente a ~1,20 de `typo`).
  Las entradas `manual`, `pair`, `pair-images` y las medidas nunca se tocan.
  Se sobrescribe con `--calibrate-pair`, `--calibrate-font` o el ajuste Manual.
  Desactivable con `D2F_NO_AUTO_FONTS=1`.
- El estilo es parte de la clave: calibrar Inter Regular **no** marca Inter Bold
  como calibrada.

### Calibrar otras fuentes (referencia Pango)

El ancho depende de las avanzadas de cada fuente, así que conviene medirla:

```bash
design2fusion --calibrate-font "Montserrat:Black" "Inter:Regular" \
    -o ~/Descargas/calibracion
```

Genera `calibracion_<Familia>_<Estilo>.comp` (una fuente por comp, nombre
descriptivo junto a su `.json`) con **5 filas** por fuente, una por cada
`CALIBRATION_SIZES` (10, 35, 85, 175 y 300 px), todas con `CharacterSpacing` 1,0; la muestra se acorta a 175/300 px para que entre en 1920 (`AMANDA CARTER` y
`AGJY`). El `Size` va crudo (`px / 1080`, sin el factor 1,21) para deducir el factor
real y las bandas de medición se calculan por fila para no solaparse.
En la app GTK4, el botón **«Generar .comp de prueba»** abre primero un diálogo
para elegir la carpeta de destino (recuerda la última usada en la sesión), genera
el comp y el `.json` con la fuente y el estilo de esa fila, y muestra la ruta
completa con un botón **«Abrir carpeta»** (`xdg-open`). La UI web no expone
calibración, así que ese flujo es sólo de escritorio.

En consola, abrí el comp en Resolve, exportá un frame PNG 1920×1080 y corré:

```bash
design2fusion --measure-calibration ~/Descargas/calibracion_0001.png --write-fonts
```

Mide la tinta de cada fila y la compara con **Pango** (los mismos contornos de la
fuente, sin Fusion de por medio), así no hace falta una imagen de referencia del
diseño. De la altura sale el `size_scale`; del ancho, el `CharacterSpacing` de cada
tamaño con la pendiente medida de Fusion (`TRACKING_SLOPE`), lo que deja la curva
completa de 5 puntos. `--write-fonts` la guarda en
`~/.config/design2fusion/fonts.json`:

```json
{ "version": 2, "fonts": { "Montserrat": { "Black": {
  "size_scale": 1.18, "source": "pango",
  "tracking": [[10, 0.99], [35, 0.985], [85, 0.9768], [175, 0.976], [300, 0.976]] } } } }
```

A partir de ahí el generador usa esos valores para esa familia (`_text_size()` y
`text_tracking()` los consultan); el resto sigue con el 1,21 y la curva general. El
parser de fuentes (`d2f/fonts.py`) es propio; la referencia de Pango se usa sólo al
medir y, si no está disponible, se avisa.

## Límites conocidos

- **El borde del vidrio** (stroke con gradiente) no se exporta como capa: el nodo trae el
  tinte del panel y la silueta queda en `capas/_mask.png` para que armes el Blur en Fusion.
- **Text+ asume texto centrado** en su caja. Si el diseño tiene el texto alineado a la
  izquierda en una caja más ancha, ajustá la justificación en Fusion.
- **Un frame con fill de imagen** no entra como capa (es el fondo): usá `referencia.png`
  como plate o conectá tu propio fondo.
- **Figma por URL sale a 1x** (`--scale` se ignora en esa ruta).
- **Macros de Reactor**: los efectos se pueden tomar de cualquier macro instalada con
  entrada de imagen (las descubiertas van por slug); las de texto solo por el registro
  (`--text-anim`). `--effect auto` reconoce los efectos del diseño por tipo (`glow`);
  los tipos sin preset se avisan y quedan para aplicar a mano. Kartaverse no se
  consulta en línea: solo se ven sus macros cuando están instaladas en el equipo.
- **`--vonk`** requiere Vonk Ultra y escribe un JSON **plano**: `jsonutils.get` no
  resuelve rutas anidadas, así que no se enlaza el `manifest.json` directamente.
- **Formas con varios contornos** (un booleano con huecos, por ejemplo): hoy se emite
  solo el contorno principal; los demás se avisan por consola.
- **Krokodove no se emite.** Sus tools (`KD_Bevel`, `KD_Extrude`, `KD_ShapeWriteOn`…)
  construyen sus entradas en runtime: no exponen el `EffectMask` de Fusion ni aceptan
  la conexión `Input`/`Source` que escribe un `.comp`, y los parámetros van por IDs que
  no aparecen en el binario ni en ningún comp del equipo. Probado en Resolve 21: el nodo
  carga sin warnings pero la salida queda negra y el Inspector conserva sus defaults, así
  que el generador no los emite. Para usarlos hay que insertarlos a mano en Fusion.
- Depende de **FigCraft en runtime** para leer los archivos locales.
- FigCraft **hornea el fondo** en las capas que tienen `backgroundBlur`; el script lo
  detecta, limpia los efectos antes de exportar y por eso genera `_mask.png` + el tinte
  por separado.
- Los EXR van a frame completo, así que pesan ~16 MB por capa a 1080p.

## Cómo funciona

```
.figcraft ─┐
.penpot  ──┤ figcraft-cli convert ─┐
.fig     ──┤                      ├─ MCP (FigCraft) ─ export por capa ─ manifest.json
.json    ──┘                      │                                      │
URL Figma ─ figma2fusion ─────────┘                                      ├─ comp.py ─ .comp (nodos sueltos)
                                                                         └─ settings.py ─ kit
```

El cliente MCP habla con `figcraft-cli mcp` por stdio y usa `export` con
`includeBoundingBox: true`, así cada PNG mide exactamente lo que mide el nodo (sin el
padding de las sombras). Después `comp.py` compone cada capa sobre un lienzo transparente
del tamaño del frame y la convierte a EXR: de ahí que el nodo quede posicionado sin
necesidad de cables.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Licencia

MIT — ver [LICENSE](LICENSE).
