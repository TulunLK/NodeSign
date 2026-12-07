<p align="center">
  <img src="docs/images/logo-banner.svg" width="620" alt="NodeSign — Any design to Fusion nodes">
</p>

<p align="center">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white">
  <img alt="GTK4" src="https://img.shields.io/badge/UI-GTK4-4A86CF?logo=gnome&logoColor=white">
  <img alt="DaVinci Resolve 18+" src="https://img.shields.io/badge/DaVinci%20Resolve-18%2B-233A5E">
  <img alt="MIT" src="https://img.shields.io/badge/License-MIT-green">
</p>

<p align="center">
  De <b>Figma</b>, <b>Penpot</b> y <b>FigCraft</b> a <b>nodos de Fusion</b> editables.<br>
  Un nodo por elemento, con su nombre, su tipografía y su color: el <code>.comp</code> se arma solo, vos lo animás.
</p>

> **Estado:** `v0.2.0` · probado con FigCraft 0.19 y DaVinci Resolve 21 · 177 tests.

---

## Vista previa

| App de escritorio | Calibración manual |
| --- | --- |
| [![Ventana principal de NodeSign](docs/images/app-main.png)](docs/images/app-main.png) | [![Diálogo de Calibración manual](docs/images/app-calibration-modal.png)](docs/images/app-calibration-modal.png) |

<p align="center">
  <em>Izquierda: la ventana principal con el diagnóstico de fuentes por frame y
  el Kit de Calibración en un clic. Derecha: «Calibración manual» con el Size de
  Fusion, el tracking y el factor calculado en vivo.</em>
</p>

> El hueco para el antes/después está reservado en `docs/images/hero-before-after.png`.

---

## Qué convierte exactamente

- **Text+ editables y calibrados** — el texto no se rasteriza: sale como `TextPlus`
  con contenido, familia, estilo, `Size` y `CharacterSpacing` medidos para que
  coincida con el diseño, color y posición.
- **Formas vectoriales nativas** — rectángulos (incluidos los redondeados) y
  elipses/círculos como `Background` + `RectangleMask`/`EllipseMask`;
  triángulos, polígonos, estrellas, líneas y flechas como `PolylineMask` +
  `BezierSpline`, reconstruido desde el SVG de la capa o, si no hay SVG, desde
  los vértices calculados (la estrella usa `inner_ratio` del archivo o `0.382`).
  Cada forma conserva posición, tamaño, rotación, color y opacidad, y si tiene
  trazo se agrega un segundo `Background` con la misma máscara en modo borde
  (`Solid = 0` + `BorderWidth`) para editar relleno y contorno por separado.
- **Sombras reales** — `drop shadow` del diseño → nodo `DropShadow` de ResolveFX
  (`shadowAngle`, `ShadowDistance`, `shadowBlur`, `shadowStrength`).
- **Vidrio “Liquid Glass”** — el *background blur* de Figma se reconstruye como
  refracción: `PipeRouter` → `Glow` → `Blur` → `Displace` + lente con máscara y
  brillos de borde.
- **Macros de Reactor** — animación de texto (`--text-anim scale-in|letter-slide`)
  y efectos por capa (`--effect`) inyectados desde las macros que ya tenés
  instaladas, con sus controles expuestos y sobrescribibles.
- **Vonk Ultra** — los textos pueden leer su contenido de un JSON plano editable en
  vez de quedar horneados (`--vonk`).

Nada se cablea: los nodos salen **sueltos y posicionados**. Las conexiones (Merge,
máscaras, animación) las decidís vos en Fusion.

---

## Uso rápido — app de escritorio GTK4

```bash
nodesign --desktop
```

1. **Cargá el diseño** — arrastrá un `.figcraft`, `.penpot`, `.fig` o `.json` (o
   pegá la ruta). La app lo analiza en segundo plano y muestra, por frame, qué
   fuentes están calibradas y cuáles no.
2. **Diagnóstico y Kit de Calibración** — el banner agrupa el aviso **por frame**:
   si falta alguna fuente, ofrece **Calibrar ahora…**, **Exportar kit de
   calibración…** (un clic: PNG de referencia + `.comp` con los `TextPlus` sueltos
   para comparar en Resolve) e **Instalar fuente…** cuando el `.ttf` no está en el
   sistema. El diálogo **Calibración manual** trae una fila por combinación
   (familia, estilo, px) con su `Size` y su `CharacterSpacing` actuales, y una
   cabecera fija que no se mueve al hacer scroll.
3. **Convertir** — todo queda en `Diseño Convertido/<Frame>/` (capas, `fusion/`,
   `manifest.json`, kit de `.setting`). Con varios frames y el campo **Frame**
   vacío, procesa **todos**, cada uno en su subcarpeta.

Extras de la ventana: **Opciones avanzadas** (frame, escala, animación, efecto,
Vonk) queda plegado para no estorbar, y arriba a la derecha viven la versión y el
botón **Actualizar**, que **sólo aparece cuando hay commits nuevos** en GitHub.

---

## Instalación

```bash
git clone https://github.com/TulunLK/NodeSign.git
cd NodeSign
python3 -m venv .venv && . .venv/bin/activate   # opcional
pip install -e .                                 # deja los comandos `nodesign`, `design2fusion` y `d2f`
```

Sin venv, en Ubuntu/Debian con PEP 668:

```bash
pip install --user --break-system-packages -e .
```

La instalación editable hace que el botón **Actualizar** funcione con `git pull`:
trae los cambios del repo y ofrece reiniciar la app.

### Requisitos

| Pieza | Para qué | ¿Obligatorio? |
| --- | --- | --- |
| Python 3.10+ | correr la app y la CLI | sí |
| [`figcraft-cli`](https://github.com/storytold/figcraft) | leer `.figcraft`, `.penpot`, `.fig` y JSON REST | sí (salvo URLs de Figma); probado con 0.19, que exige `--automation-*-root` al lanzar `mcp` — el cliente los pasa y reintenta sin ellos en versiones viejas |
| ImageMagick (`convert` o `magick`) | convertir las capas PNG a EXR — el `Loader` de Fusion sólo lee EXR | sí |
| GTK4 + libadwaita | app de escritorio (`--desktop`) | para la UI |
| [`figma2fusion`](https://github.com/TulunLK/figma2fusion) | resolver URLs / file keys de Figma | sólo para Figma por URL |
| DaVinci Resolve 18+ | abrir el `.comp` y el kit | para la salida |

Opcionales que mejoran la calibración y los efectos: **Pango** (medición de
referencia), **Reactor** (macros de texto y efectos), **Kartaverse/Vonk Ultra**
(textos enlazados a JSON).

---

## Línea de comandos en 30 segundos

```bash
nodesign slide.figcraft                    # todos los frames
nodesign slide.figcraft --frame "Hero"     # sólo ese frame
nodesign lowerthird.penpot --scale 2 -o ./salida
nodesign "https://www.figma.com/design/KEY/Nombre?node-id=3-1"
nodesign slide.figcraft --text-anim letter-slide --effect neo-glow
nodesign slide.figcraft --vonk             # textos desde un JSON editable
```

> `design2fusion` y `d2f` siguen funcionando como alias del mismo ejecutable, así
> que los scripts viejos no se rompen.

La tabla completa de flags está al final, en
[Referencia CLI](#referencia-cli-completa).

---

## Salidas en disco

```
<salida>/
├─ Diseño Convertido/
│  └─ <Frame>/            # un subdirectorio por frame
│     ├─ capas/           # PNG/EXR/SVG por capa
│     ├─ fusion/          # <Frame>.comp y el sidecar de textos (Vonk)
│     ├─ kit/             # 6 .setting listos para arrastrar
│     ├─ manifest.json
│     └─ referencia.png
└─ Kit Calibracion/
   └─ <Frame>/
      ├─ <Frame>.png                     # referencia del frame, tal cual el diseño
      └─ calibracion_<Frame>.comp        # Loader + TextPlus sueltos, sin cables
```

El comp del kit abre en Resolve con `ActiveTool = "Referencia"`: comparás la imagen
contra los `TextPlus` (uno por capa de texto sin calibrar) y ajustás hasta que
coincidan. No trae `Merge` ni conexiones a propósito.

---

## Detalles técnicos

### Texto, tamaños y tracking

- `Size` de un `TextPlus` en Fusion es una fracción del **alto** del frame:
  `Size = px / (alto × factor)`. El factor sale de la base de calibración; si no hay
  medición, se estima desde las métricas OpenType y, en último caso, 1,21.
- El **ancho** se compensa con `CharacterSpacing` en una **curva de 5 puntos**
  (10 / 35 / 85 / 175 / 300 px) por familia y estilo, porque FigCraft hace
  *pixel-hinting* en cuerpos chicos y Fusion renderiza vectorial continuo. Los
  pesos finos tienen piso 0,967; los Black llegan a ~0,977.
- Posiciones: por defecto los nodos editables salen con `Center = 0.5, 0.5` (pivote
  centrado) y los ubicás en Fusion. Las capas raster llevan la posición horneada.
  Para conservar el layout exacto del diseño: `CENTER_POSITIONS = False` en
  `d2f/comp.py`.

### Vidrio (“Liquid Glass”)

- `<capa>Backdrop` (`PipeRouter`) es el punto de conexión: ahí entra lo que queda
  detrás del vidrio.
- `Glow` tenue → `Blur` → `Displace` con la máscara de la lente como `Foreground`
  (`Offset -0.78`, `RefractionStrength -1.5`, `Spread 0.85`): **refracción**, no
  desenfoque.
- Lente: `RectangleMask` (con `CornerRadius`) o `EllipseMask`, reducida con
  `ErodeDilate` (`XAmount -0.03`). Dos `BitmapMask` en `Subtract` alimentan
  `Background` blancos (`TopLeftAlpha` 0.5 y 1.0) para los brillos de borde.
- `Merge` final con `EffectMask`; el nodo conserva el nombre de la capa. Sin
  desenfoque por defecto (`XBlurSize = 0`): si querés *frost*, subilo a mano.

### Macros de Reactor

No se redistribuyen macros: se leen del equipo y se inyectan como
`GroupOperator`/`MacroOperator` con los valores de la capa ya puestos (texto,
fuente, tamaño, posición, color) y la entrada de imagen cableada al nodo interno.

```bash
nodesign --check-macros                     # registro + descubiertas + repos
nodesign --list-macro-params neo-glow       # controles, defaults y rango
nodesign --doc-macro all --doc-out ./macros # fichas Markdown
```

Cualquier macro instalada con entrada de imagen (`MainInput1`) se **descubre sola**
y se usa por slug (`--effect star-glow`, `--effect simpleoutline`…). Eso incluye
Kartaverse: se agrega el repo desde Reactor y aparece sin tocar nada. Las macros de
texto entran por `--text-anim` si están en el registro (`scale-in`,
`letter-slide`). Si falta la macro, la capa sale plana con un aviso: el comp
siempre abre.

### Vonk Ultra (`--vonk`)

Genera `fusion/<frame>_textos.json` con `{ "<nodo>": "<texto>" }` y cablea
`vJSONFromFile → vJSONGet → StyledText` con ruta **absoluta**. Editás el JSON,
recargás el comp y los textos cambian sin reexportar. El JSON es **plano** porque
`jsonutils.get` de Vonk no resuelve rutas anidadas (`a.b`).

### Qué viene del diseño y qué agrega el generador

Figma, Penpot y FigCraft aportan geometría y estilo; no transmiten animación.
`--text-anim`, `--effect`, el vidrio y `--vonk` son cadenas que NodeSign
construye del lado Fusion. El resultado es un comp **estático y editable**: la
animación y el ritmo se hacen en Resolve.

---

## Calibración de fuentes

La app y la CLI comparan cada par (familia, estilo) del diseño contra dos bases:
la tuya (`~/.config/nodesign/fonts.json`, esquema v2 por familia → estilo,
con `source` y datos de la medición) y la incluida en el paquete
(`d2f/data/fonts_predefinidos.json`, sólo lo medido en Resolve: Inter Regular 1,17,
Montserrat Black 1,16, Roboto Regular y Thin). Prioridad:
**usuario → base medida → métricas OpenType automáticas → 1,21**.

> Al abrir NodeSign por primera vez, si existe `~/.config/design2fusion/fonts.json`
> (o el índice `system_fonts.json`) y todavía no hay copia en `~/.config/nodesign/`,
> se migra automáticamente: no se pierde ninguna fuente calibrada.

Una entrada `opentype-metrics` es una **estimación** (≈4–5 % arriba del valor real):
sirve para no arrancar del genérico, no para reemplazar una medición. La CLI la
informa como `auto: Familia Estilo (métricas OpenType)` sin bloquear la conversión,
y `D2F_NO_AUTO_FONTS=1` la desactiva.

### Variantes de ancho

`Condensed`, `SemiCondensed`, `ExtraCondensed` y `Expanded` forman parte de la
familia: **`Roboto Condensed` no es `Roboto`**. La app nunca hace coincidencia
parcial entre ambas, ni en `fonts.json`, ni en el índice de fuentes del sistema,
ni al resolver el archivo `.ttf`: calibrar `Roboto Thin` no marca como calibrado
`Roboto Condensed Thin` y el comp no hereda su `Size`/`CharacterSpacing`. Si
FigCraft reporta el ancho dentro del estilo (`Roboto` + `Condensed Thin`), se
normaliza a `Roboto Condensed` + `Thin` para buscar la calibración correcta.
El índice `system_fonts.json` lleva `version` (hoy 2): si el archivo es de una
versión anterior —por ejemplo uno que mezclaba `Roboto Condensed` dentro de
`Roboto`— se descarta y se reescanea al arrancar. Una fuente sólo cuenta como
instalada si su archivo existe; si no, el banner ofrece «Instalar fuente…».

### Tres caminos para dejarla exacta

```bash
# 1) ajuste a ojo (más factor = texto más chico)
nodesign --set-font "Open Sans:Bold" --size-scale 1.19 --font-tracking 0.99

# 2) comp de prueba con 5 tamaños, render en Resolve y medición automática
nodesign --calibrate-font "Open Sans:Light" -o ./calibracion
nodesign --measure-calibration ./calibracion/render.png --write-fonts

# 3) par diseño ↔ Fusion (con PNGs corrige también el CharacterSpacing)
nodesign --calibrate-pair mi-diseno.figcraft \
    --fusion-comp mi_texto.comp \
    --figcraft-png referencia.png --fusion-png render.png
```

Criterios del ajuste manual: si en Fusion se ve **más chico**, bajá el factor
~0,03; **más grande**, subilo; **más angosto**, subí `CharacterSpacing` ~0,005;
**más ancho**, bajalo.

### Índice de fuentes del sistema

Al arrancar (app, CLI o UI web) se escanea el sistema una vez por proceso y se
guarda `~/.config/nodesign/system_fonts.json` (familia → estilo → ruta, con
`scanned_at`). Resuelve las **subfamilias legacy**: `fc-match "Roboto:style=Thin"`
devuelve `Roboto-Regular`, pero el índice sabe que existe `Roboto-Thin.ttf`. El
escaneo prioriza familias puras sobre legacy para que `regular` no apunte a `Thin`,
y `resolve_font_file()` consulta el índice antes de `fc-match`. Con el botón
**Instalar fuente…** la app copia los `.ttf/.otf/.ttc` a `~/.local/share/fonts`,
corre `fc-cache` e invalida el índice (opcionalmente instala en `/usr/share/fonts`
con `pkexec`). Los archivos quedan siempre en 0644 y, al copiar al sistema, se
ejecuta `chmod -R a+rX /usr/share/fonts/` antes de `fc-cache -fv`, así Resolve los
puede leer aunque el origen fuera privado.

---

## Referencia CLI completa

<details>
<summary><b>Flags de conversión</b></summary>

| Flag | Qué hace |
| --- | --- |
| `--frame NOMBRE\|ID` | procesa sólo ese frame (vacío = todos) |
| `--page NOMBRE` | elige la página |
| `-o, --out DIR` | carpeta base de salida (por defecto `~/Documentos/MotionGraphic/NodeSign/<frame>`) |
| `--scale N` | escala de las capas PNG (1 por defecto; `2` para 2x) |
| `--no-comp` | no genera el `.comp` |
| `--no-kit` | no genera el kit de `.setting` |
| `--text-anim PRESET` | animación de textos: `none`, `scale-in` o `letter-slide` |
| `--effect PRESET` | efecto por capa: `none`, `auto` o el slug de una macro instalada |
| `--effect-param CLAVE=VALOR` | sobrescribe un control de la macro (repetible) |
| `--vonk` | textos enlazados a un JSON editable (Vonk Ultra) |
| `--json` | imprime el resultado como JSON |
| `--desktop` | abre la app GTK4 |
| `--version` | versión |

Un `.zip` de Prism se detecta solo (`--prism`: procesa las exportaciones del plugin
“Figma to DaVinci Exporter”).

</details>

<details>
<summary><b>Flags de macros</b></summary>

| Flag | Qué hace |
| --- | --- |
| `--check-macros` | lista presets registrados, macros descubiertas y repos de Reactor |
| `--list-macro-params PRESET` | índice de controles expuestos (nombre → tool.input, default, rango) |
| `--doc-macro PRESET` | escribe la ficha Markdown de la macro (`all` = todas) |
| `--doc-out DIR` | carpeta para `--doc-macro` (por defecto `<salida>/macros`) |

</details>

<details>
<summary><b>Flags de calibración</b></summary>

| Flag | Qué hace |
| --- | --- |
| `--calibrate-pair DISENO` | calibra una fuente con el diseño y un `.comp` de Fusion donde se ve igual |
| `--fusion-comp COMP` | `.comp` de referencia (con `--calibrate-pair`) |
| `--figcraft-png PNG` | PNG del diseño, para corregir el `Size` por altura |
| `--fusion-png PNG` | PNG del render de Fusion, para deducir el `CharacterSpacing` |
| `--fusion-tool NODO` | `TextPlus` concreto si el comp tiene varios |
| `--layer CAPA` | capa de texto del diseño a calibrar |
| `--frame-height PX` | alto del comp de Fusion (por defecto, el del diseño) |
| `--calibrate-font FAMILIA[:ESTILO] …` | comp de prueba tipográfico (5 filas 10–300 px; una fuente por comp) |
| `--measure-calibration PNG` | mide el render del comp de prueba |
| `--calibration-meta JSON` | JSON de medidas si no está junto al PNG |
| `--write-fonts` | guarda el resultado en `fonts.json` |
| `--set-font FAMILIA[:ESTILO]` | guarda a mano el factor de una fuente |
| `--size-scale X` | factor de tamaño para `--set-font` |
| `--font-tracking X` | `CharacterSpacing` para `--set-font` |

</details>

<details>
<summary><b>Calibración por par: qué mide cada PNG</b></summary>

Con `--fusion-comp` solo se guarda `size_scale = px / (alto × Size)`. Si agregás
los dos PNG (misma escala), se mide la **tinta** de ambos:

- el **alto** corrige el `Size` que se cargó a mano (si el comp quedó 10 % grande,
  el factor sale de esa diferencia);
- el **ancho** restante da el `CharacterSpacing` (FigCraft compone unas décimas por
  ciento más angosto que FreeType al mismo em).

Ejemplo medido en Montserrat Black a 105 px: referencia 978×78, render de Fusion
1097×86 → `Size` 0,0843 y `cs` 0,9768, guardado con `source: "pair-images"`.

</details>

<details>
<summary><b>Esquema de <code>fonts.json</code></b></summary>

```json
{
 "version": 2,
 "fonts": {
  "Inter": {
   "Regular": {"size_scale": 1.17, "tracking": [[40, 1.0], [105, 1.0]],
               "source": "pair", "calibrated_at": "2026-12-04"}
  },
  "Montserrat": {
   "Black": {"size_scale": 1.16, "tracking": [[85, 0.9768]],
             "source": "measured-pair"}
  }
 }
}
```

- Clave `"*"`: vale para toda la familia (entradas viejas sin estilo; se migran al
  leer y se reescriben en v2 al guardar).
- Procedencias: `pair`, `pair-images`, `pango`, `manual`, `measured-pair`,
  `measured-images`, `opentype-metrics`.
- Se puede mover con `D2F_FONTS_JSON`.
- Calibrar un estilo **no** marca los demás: la clave es (familia, estilo).

</details>

<details>
<summary><b>Comportamiento multi-frame</b></summary>

- Campo **Frame** vacío → análisis, calibración, kit y conversión de **todos** los
  frames. Con un nombre, sólo ése.
- Banner: un bloque por frame (`**Frame: Nombre**`) con «⚠ Sin calibrar» (y «no
  instalada en el sistema» cuando falta el archivo) y «✓ Ya calibrados»; crece de
  forma natural (con `wrap` por palabra) sin aplastar la zona de arrastre.
- «Calibración manual» agrupa las filas bajo un encabezado `Frame: <nombre>` y el
  filtro **Mostrar solo sin calibrar** oculta las ya verificadas.
- Cada frame exporta su propio PNG y comp de kit, y su propia carpeta de conversión.

</details>

<details>
<summary><b>Arquitectura interna</b></summary>

```
.figcraft ─┐
.penpot  ──┤ figcraft-cli convert ─┐
.fig     ──┤                      ├─ MCP (FigCraft) ─ export por capa ─ manifest.json
.json    ──┘                      │                                      │
URL Figma ─ figma2fusion ─────────┘                                      ├─ comp.py ─ .comp (nodos sueltos)
                                                                         └─ settings.py ─ kit
```

El cliente MCP habla con `figcraft-cli mcp` por stdio y usa `export` con
`includeBoundingBox: true`, así cada PNG mide exactamente lo que mide el nodo (sin
el padding de las sombras). Después `comp.py` compone cada capa sobre un lienzo
transparente del tamaño del frame y la convierte a EXR: de ahí que el nodo quede
posicionado sin cables.

| Módulo | Rol |
| --- | --- |
| `d2f/cli.py` | pipeline, flags y mensajes |
| `d2f/convert.py` | normaliza la entrada a `.figcraft` |
| `d2f/mcp.py` | cliente de `figcraft-cli mcp` (con fallback de `--automation-*root`) |
| `d2f/model.py` | manifest: capas, texto, formas, vidrio, sombras |
| `d2f/comp.py` | escribe el `.comp`: Text+, `Loader`, máscaras, vidrio, macros |
| `d2f/settings.py` | kit de `.setting` |
| `d2f/svgpath.py` | parser SVG → puntos de `PolylineMask` |
| `d2f/fonts.py` | métricas OpenType, tracking, índice del sistema |
| `d2f/fontdb.py` | base `fonts.json` v2 y procedencia |
| `d2f/calib.py` | calibración por par/imágenes, kit, medición Pango |
| `d2f/desktop_ui.py` | app GTK4 |
| `d2f/ui.py` | UI web local (`serve()`) |
| `d2f/update.py` | comprobación de versiones contra GitHub |
| `d2f/docs.py` | fichas Markdown de macros |

</details>

<details>
<summary><b>Límites conocidos</b></summary>

- **Borde del vidrio** (stroke con gradiente): no se exporta como capa; el nodo
  trae el tinte y la silueta queda en `capas/_mask.png`.
- **Text+ asume texto centrado**: si el diseño alinea a la izquierda en una caja
  más ancha, ajustá la justificación en Fusion.
- **Un frame con fill de imagen** no entra como capa (es el fondo): usá
  `referencia.png` como plate.
- **Figma por URL sale a 1x** (`--scale` se ignora en esa ruta).
- **Macros**: los efectos salen de cualquier macro con entrada de imagen; las de
  texto sólo si están en el registro. `--effect auto` reconoce `glow`; los tipos sin
  preset se avisan. Kartaverse se ve sólo si está instalado en el equipo.
- **`--vonk`**: requiere Vonk Ultra y un JSON plano (sin rutas anidadas).
- **Formas con varios contornos**: hoy se emite sólo el principal; los demás se
  avisan.
- **Krokodove no se emite**: sus tools construyen las entradas en runtime, no
  exponen `EffectMask` ni aceptan las conexiones del `.comp`; hay que insertarlos a
  mano.
- **Depende de FigCraft en runtime** para leer archivos locales.
- **Fondo con `backgroundBlur`**: FigCraft lo hornea; el script detecta, limpia y
  genera `_mask.png` + tinte por separado.
- **EXR a frame completo**: ~16 MB por capa a 1080p.

</details>

---

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Licencia

MIT — ver [LICENSE](LICENSE).
