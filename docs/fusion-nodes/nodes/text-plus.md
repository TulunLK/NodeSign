# `TextPlus` (Text+)

Nodo generador de texto vectorial de Fusion. No tiene entrada de imagen: la
salida `Output` es la imagen con el texto compuesto (alfa incluido) y se puede
enmascarar con `EffectMask`.

- Clase Lua: `TextPlus`
- Canales: `Output` (imagen), `Mask` (solo si se usa como máscara)
- Ficha verificada contra comps reales de Resolve 21 (`~/Reactor/Deploy/Comps`)
  y el capítulo «Text+» del manual de Resolve.

## Ejemplo mínimo verificado

```lua
Titulo = TextPlus {
    CtrlWZoom = false,
    Inputs = {
        GlobalOut = Input { Value = 149, },
        Width = Input { Value = 1920, },
        Height = Input { Value = 1080, },
        UseFrameFormatSettings = Input { Value = 0, },  -- 0 = usar Width/Height
        Center = Input { Value = { 0.5, 0.5 }, },
        StyledText = Input { Value = "AMANDA CARTER", },
        Font = Input { Value = "Roboto Condensed", },
        Style = Input { Value = "Bold", },
        Size = Input { Value = 0.097222 },              -- px / (frame_h × factor)
        CharacterSpacing = Input { Value = 0.9775 },
        LineSpacing = Input { Value = 0.9 },
        VerticalJustificationNew = Input { Value = 3, },   -- 3 = centro
        HorizontalJustificationNew = Input { Value = 3, }, -- 3 = centro
        Red1 = Input { Value = 1.0, },
        Green1 = Input { Value = 1.0, },
        Blue1 = Input { Value = 1.0, },
        Alpha1 = Input { Value = 1.0, },
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
},
```

## Entradas principales

| Campo | Tipo / valores | Notas |
| --- | --- | --- |
| `StyledText` | string o conexión | Es el texto. **No existe** un input llamado `Text`. Admite `SourceOp`/`Source = "Value"` (Vonk). |
| `Font` | string | Familia instalada, sin el estilo duplicado (`"Roboto Condensed"`, no `"Roboto Condensed Condensed Thin"`). |
| `Style` | string | Cara exacta instalada: `Regular`, `Bold`, `Thin`, `Black`, `Italic`… |
| `Size` | float | Fracción del **alto** del canvas. `0.1` ≈ 108 px en 1080p. |
| `CharacterSpacing` | float | Tracking. Valores útiles 0.96–0.99; `1.0` = sin ajuste. |
| `LineSpacing` | float | Múltiplo del interlineado natural (`0.9` compacta). |
| `VerticalJustificationNew` | 3 / 8 / 9 | 3 = centrado en la línea base, 8 = superior, 9 = inferior. |
| `HorizontalJustificationNew` | 0 / 1 / 2 | 0 = izquierda, 1 = centro, 2 = derecha. |
| `VerticalTopCenterBottom` | −1 / 0 / 1 | Alineación vertical de `Point` text. |
| `HorizontalLeftCenterRight` | −1 / 0 / 1 | Alineación horizontal de `Point` text. |
| `Center` | `{x, y}` normalizado | Origen abajo-izquierda: `{x_px/frame_w, 1 − y_px/frame_h}`. |
| `Width`, `Height` | int px | Canvas donde se compone el texto. Con `UseFrameFormatSettings = 0` manda este tamaño. |
| `UseFrameFormatSettings` | 0 / 1 | `0` = usar `Width`/`Height`; `1` = heredar formato del comp (los comps de Reactor usan `1` con 1920×1080). |
| `Red1`, `Green1`, `Blue1`, `Alpha1` | 0–1 | Color del relleno principal. |
| `Softness1` | float | Suavizado del relleno. |
| `LayoutRotation`, `TransformRotation` | int | Orden de aplicación de rotaciones (Layout y Transform). |
| `Background Color` | color | Fondo del bloque de texto; normalmente transparente. |
| `ManualFontKerningPlacement` | tabla | Ajustes manuales de kerning por carácter; vacío por defecto. |

`Size` **no** se mide contra el ancho: dividir por el ancho hace que el texto
salga al `frame_w/frame_h` de su tamaño real en 16:9.

## Pestaña Layout

| Control | Función |
| --- | --- |
| `Type` | `Point` (texto alrededor de un centro), `Frame` (caja con alineación), `Circle` (texto en el borde de un círculo/óvalo), `Path` (texto sobre un trazado). |
| `Center X/Y/Z` | Posición del elemento de layout. |
| `Size` | Escala del layout completo (independiente de `Size` del texto). |
| `Perspective` | Activa/desactiva perspectiva en las rotaciones 3D. |
| `Rotation` | Orden de rotaciones (X/Y/Z) + diales `Angle X/Y/Z`. |
| `Width` / `Height` | Tamaño del marco (Width en Circle y Frame; Height solo en Frame). |
| `Fit Characters` | Solo `Circle`: reparte los caracteres en la circunferencia. |
| `Position on Path` | Solo `Path`: mueve el texto a lo largo del trazado (0..1). |
| `Background Color` | Relleno detrás del texto. |

Con `Type = Path` se habilita «Right-Click Here for Shape Animation» para
conectar o animar el trazado.

## Pestaña Transform

| Control | Función |
| --- | --- |
| `Transform` | Qué se transforma: `Characters`, `Words`, `Lines` (combinables). |
| `Spacing` | Separación entre líneas/palabras/caracteres; < 1 los solapa. |
| `Pivot X/Y/Z` | Offset del eje de transformación (por defecto el centro calculado). |
| `Rotation` | Orden de aplicación de `X`, `Y`, `Z`. |
| `X`, `Y`, `Z` | Ángulos 3D. |
| `Shear X`, `Shear Y` | Inclinación. |
| `Size X`, `Size Y` | Escala por eje. |

## ShadingElements (8 canales)

`Text+` tiene **ocho elementos de sombreado independientes**. El elemento 1 viene
habilitado como relleno del texto; los elementos 2–8 están libres para
contornos, rellenos adicionales (degradados, texturas) y sombras internas. Se
evalúan por orden de `Sort By`.

| # | Uso típico |
| --- | --- |
| 1 | Relleno del texto (`Text Fill`) — activo por defecto |
| 2 | Contorno (`Text Outline`) |
| 3 | Sombra interna / segundo relleno desplazado |
| 4 | Borde exterior (`Border Fill`) |
| 5 | Contorno del borde (`Border Outline`) |
| 6–8 | Capas extra: degradados, texturas, brillos |

### Controles por elemento

- **Enabled**: apaga el elemento sin borrarlo.
- **Sort By**: prioridad 1–8 (1 = arriba) o `Z Depth` según `Z Position`.
- **Name**: etiqueta para identificarlo en el inspector.
- **Appearance**: `Text Fill`, `Text Outline`, `Border Fill`, `Border Outline`.
- **Opacity**: transparencia global del elemento (preferible a bajar `Alpha`).
- **Blending**: `Composite` (se mezcla consigo mismo), `Solid`, `Transparent`.
- **Thickness** (Outline): grosor del contorno.
- **Adapt Thickness to Perspective** (Outline).
- **Outside Only** (Outline): por defecto el contorno va centrado en el borde.
- **Join Style** (Outline): `Sharp`, `Rounded`, `Beveled`.
- **Line Style** (Outline): línea sólida o patrones de guiones/puntos.
- **Level** (Border Fill): `Text`, `Line`, `Word`, `Character`.
- **Extend Horizontal / Extend Vertical / Round** (Border).
- **Softness X / Softness Y**: suavizado del elemento en cada eje.
- **Apply Softness to Fill Color**: aplica el blur al relleno (se nota con texturas).
- **Softness Glow**: glow sobre la parte suavizada.

### Color

- **Type** `Solid`: color plano (`Color = {r, g, b, a}`).
- **Type** `Image`: textura desde un nodo (`Color Image`), un archivo (`Clip`) o
  un pincel (`Brush`); incluye `Image Sampling` (`Pixel`, `Area`, `None`),
  `Image Edges`, `Shading Mapping`, `Mapping Angle/Size/Aspect/Level`.
- **Type** `Gradient`: paradas de color sobre una barra (clic abajo agrega,
  arrastrar mueve, Ctrl+arrastrar copia, arrastrar arriba borra).

### Esqueleto Lua

Los comps locales de Reactor no traen `ShadingElements`, así que el bloque
siguiente es el **esqueleto del nodo** (nombres de elemento y color), no un
volcado verificado. Cuando se pegue un volcado real de Resolve, reemplazarlo y
anotar la fecha:

```lua
TextPlus {
    Inputs = {
        -- ...
        ShadingElements = {
            [1] = TextOutline {
                Inputs = {
                    Enabled = Input { Value = 1, },
                    Color = Input { Value = { 1, 1, 1, 1 }, },
                },
            },
            [2] = TextOutline {
                Inputs = {
                    Enabled = Input { Value = 1, },
                    ElementShape = Input { Value = FuID { "Outline" }, },
                    Thickness = Input { Value = 0.01 },
                    OutsideOnly = Input { Value = 1, },
                    Color = Input { Value = { 0, 0, 0, 1 }, },
                },
            },
        },
    },
},
```

Para un contorno nítido por fuera: elemento 2 con `Text Outline`, `Thickness`
proporcional al `Size` del texto y `Outside Only` activo. Para sombra interna:
un `Text Fill` extra con `Color` oscuro y `Offset`/`Center` desplazado, ordenado
antes del relleno principal.

## Uso en NodeSign

`d2f/comp.py::textplus_block` emite `TextPlus` con `StyledText`, `Font`, `Style`
canónicos, `Size` normalizado por el alto y `CharacterSpacing`; el color sale
del relleno de la capa. El modo Vonk (`--vonk`) conecta `Fuse.vJSONGet` al
`StyledText` para editar textos desde `fusion/<frame>_textos.json` (claves
planas).

## Errores comunes

| Síntoma | Causa |
| --- | --- |
| Texto enorme o diminuto | `Size` dividido por el ancho del frame en vez del alto. |
| Texto invisible | `Alpha1 = 0`, `GlobalOut` antes del frame, o `StyledText` vacío. |
| Fuente sustituida | `Style` con el ancho duplicado (`Condensed Thin` en `Font`). |
| Texto recortado | `Width`/`Height` del canvas menores que el texto. |
| Borde no aparece | `ShadingElements` sin elemento `Text Outline` habilitado. |

Referencias: [wiring-rules.md](../wiring-rules.md),
[shapes-and-masks.md](../shapes-and-masks.md).
