# Formas y máscaras

Todos los ejemplos son fragmentos del bloque `Tools = ordered() { ... }` de un
`.comp`. La indentación es la que usa NodeSign (dos tabulaciones por nodo).

## `Background` sólido

```lua
Rectangulo = Background {
    CtrlWZoom = false,
    Inputs = {
        GlobalOut = Input { Value = 149, },
        Width = Input { Value = 1920, },
        Height = Input { Value = 1080, },
        UseFrameFormatSettings = Input { Value = 0, },
        TopLeftRed = Input { Value = 0.2, },
        TopLeftGreen = Input { Value = 0.4, },
        TopLeftBlue = Input { Value = 1.0, },
        TopLeftAlpha = Input { Value = 1.0, },
        EffectMask = Input {
            SourceOp = "RectanguloMask",
            Source = "Mask",
        },
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
},
```

- `TopLeft*` es el color de la esquina superior izquierda. Sin degradado, el nodo
  es un color plano.
- `TopLeftAlpha` transporta la opacidad del relleno del diseño.
- `EffectMask` recorta el Background con una máscara; la conexión usa
  `Source = "Mask"` (con mayúscula).

## `Background` con degradado

Se declaran las cuatro esquinas. Cualquier par de ellas distinto produce un
degradado bilineal:

```lua
Fondo = Background {
    Inputs = {
        Width = Input { Value = 1920, },
        Height = Input { Value = 1080, },
        UseFrameFormatSettings = Input { Value = 0, },
        TopLeftRed = Input { Value = 0.23, },
        TopLeftGreen = Input { Value = 0.27, },
        TopLeftBlue = Input { Value = 0.35, },
        TopLeftAlpha = Input { Value = 1, },
        TopRightRed = Input { Value = 0.07, },
        TopRightGreen = Input { Value = 0.08, },
        TopRightBlue = Input { Value = 0.12, },
        TopRightAlpha = Input { Value = 1, },
        BottomLeftRed = Input { Value = 0.23, },
        BottomLeftGreen = Input { Value = 0.27, },
        BottomLeftBlue = Input { Value = 0.35, },
        BottomLeftAlpha = Input { Value = 1, },
        BottomRightRed = Input { Value = 0.07, },
        BottomRightGreen = Input { Value = 0.08, },
        BottomRightBlue = Input { Value = 0.12, },
        BottomRightAlpha = Input { Value = 1, },
    },
},
```

NodeSign todavía rasteriza los rellenos degradados de Figma/Penpot.

### Plantilla verificada: `Type = FuID { "Gradient" }`

Con las cuatro esquinas se consigue un degradado bilineal, pero el degradado
real de Figma (`GRADIENT_LINEAR`, `GRADIENT_RADIAL`, `GRADIENT_ANGULAR`) se
reproduce con el modo `Gradient` del nodo: la dirección la fijan `Start`/`End`
(coordenadas 0..1 del frame, Y hacia arriba) y los colores viven en
`Gradient { Colors = { [pos] = { r, g, b, a }, ... } }`, con cualquier número
de paradas (`[0]`, `[0.5]`, `[1]`, …):

```lua
Degradado = Background {
    Inputs = {
        Width = Input { Value = 1920, },
        Height = Input { Value = 1080, },
        UseFrameFormatSettings = Input { Value = 0, },
        Type = Input { Value = FuID { "Gradient" }, },
        GradientType = Input { Value = FuID { "Linear" }, },
        Start = Input { Value = { 0.421875, 0.592593 }, },
        End = Input { Value = { 0.578125, 0.407407 }, },
        Gradient = Input {
            Value = Gradient {
                Colors = {
                    [0] = { 1, 1, 0, 1 },
                    [1] = { 0.5, 0, 1, 1 },
                }
            },
        },
        EffectMask = Input { SourceOp = "DegradadoMask", Source = "Mask", },
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
},
```

- `GradientType` acepta `Linear`, `Radial`, `Angle` (angular) y `Diamond`;
  NodeSign mapea `GRADIENT_LINEAR→Linear`, `GRADIENT_RADIAL→Radial`,
  `GRADIENT_ANGULAR→Angle` y `GRADIENT_DIAMOND→Diamond`. También acepta el
  esquema de FigCraft, que normaliza el relleno a `type = "gradient"` con
  `kind = "linear"|"radial"|"angular"|"diamond"`, `stops` y `from`/`to`.
- `Start`/`End` salen de los handles del diseño (`gradientHandlePositions` o
  `from`/`to`), expresados en 0..1 del bbox de la capa con Y hacia arriba.
  El manifest guarda esos valores locales y `comp.py` los coloca sobre la
  caja de la forma ya emitida (centrada en `Center`): `x = cx + (hx-0.5)·w`,
  `y = cy + (hy-0.5)·h`. Sin handles se usa `(0.5, top) → (0.5, bottom)`
  para lineal y `(0.5, 0.5) → (1, 0.5)` para radial.
- Un relleno `gradient` sin paradas de color no se puede dibujar nativo: se
  descarta y la capa cae a raster como cualquier otro relleno.
- El alfa de cada parada ya incluye la opacidad del relleno.
- Es una forma nativa: no hay `MediaIn`, `Loader` ni PNG intermedio; la
  silueta la sigue poniendo `RectangleMask`/`EllipseMask`/`PolylineMask`.
- En `Background` el `UseFrameFormatSettings = 0` con `Width`/`Height`
  explícitos sigue siendo obligatorio (ver «Contexto de máscara»).

NodeSign emite esta plantilla para formas geométricas con relleno degradado
desde `d2f/model.py` (`gradient_kind`, `gradient_fill`, `gradient_type`,
`gradient_stops`, `gradient_start`, `gradient_end`) y `d2f/comp.py`
(`_gradient_frame_points` / `_gradient_shape` / `_gradient_lines`).

## Contexto de máscara obligatorio

Las cuatro máscaras comparten estos campos; los comps reales de Resolve 21 los
escriben siempre:

```lua
MaskWidth = Input { Value = 1920, },
MaskHeight = Input { Value = 1080, },
PixelAspect = Input { Value = { 1, 1 }, },
UseFrameFormatSettings = Input { Value = 1, },
ClippingMode = Input { Value = FuID { "None" }, },
```

Sin `MaskWidth`/`MaskHeight`, `EllipseMask` asume un buffer cuadrado por defecto
y una capa 311×311 sale como óvalo vertical.

**Regla verificada en Resolve 21** (311×311 en 1920×1080):

- `EllipseMask` mide **ambos diámetros contra el ancho** del frame:
  `Width = width_px / frame_w` y `Height = height_px / frame_w`.
  Un 311×311 emite `0.161979` en los dos ejes y sale círculo.
- `RectangleMask` mide el alto contra el alto: `Height = height_px / frame_h`.
  El mismo cuadrado emite `Width 0.161979` y `Height 0.287963`.

Por eso NodeSign usa bases distintas según la clase de máscara.

## `RectangleMask`

```lua
TarjetaMask = RectangleMask {
    CtrlWZoom = false,
    Inputs = {
        Center = Input { Value = { 0.5, 0.5 } },
        Width = Input { Value = 0.208333 },   -- width_px / frame_w
        Height = Input { Value = 0.277778 },  -- height_px / frame_h
        Angle = Input { Value = -15.0 },
        CornerRadius = Input { Value = 0.08 }, -- radius_px / min(w, h)
        MaskWidth = Input { Value = 1920, },
        MaskHeight = Input { Value = 1080, },
        PixelAspect = Input { Value = { 1, 1 }, },
        UseFrameFormatSettings = Input { Value = 1, },
        ClippingMode = Input { Value = FuID { "None" }, },
    },
    ViewInfo = OperatorInfo { Pos = { -80, 0 } },
},
```

`CornerRadius` va de 0 a 0.5 (0.5 = cápsula). Solo aplica a rectángulos.

## `EllipseMask`

Idéntico a `RectangleMask` menos `CornerRadius`, pero con **otra base de
normalización**: sus dos valores son diámetros medidos contra el ancho del frame.

```lua
CirculoMask = EllipseMask {
    Inputs = {
        Center = Input { Value = { 0.5, 0.5 } },
        Width = Input { Value = 0.161979 },   -- width_px / frame_w
        Height = Input { Value = 0.161979 },  -- height_px / frame_w (¡no frame_h!)
        Angle = Input { Value = 0.0 },
        MaskWidth = Input { Value = 1920, },
        MaskHeight = Input { Value = 1080, },
        PixelAspect = Input { Value = { 1, 1 }, },
        UseFrameFormatSettings = Input { Value = 1, },
        ClippingMode = Input { Value = FuID { "None" }, },
    },
},
```

Para un círculo de `px` de diámetro en un frame `frame_w × frame_h`:
`Width = Height = px / frame_w`. Una elipse no circular usa el mismo ancho como
base: `Width = width_px / frame_w`, `Height = height_px / frame_w`.

## `TriangleMask`

No se usa desde NodeSign (los triángulos van como `PolylineMask` cerrado), pero
la sintaxis de Resolve 21 es:

```lua
TrianguloMask = TriangleMask {
    Inputs = {
        Point1 = Input { Value = { 0.5, 0.75 } },
        Point2 = Input { Value = { 0.25, 0.25 } },
        Point3 = Input { Value = { 0.75, 0.25 } },
        MaskWidth = Input { Value = 1920, },
        MaskHeight = Input { Value = 1080, },
        UseFrameFormatSettings = Input { Value = 1, },
    },
},
```

Los tres puntos son coordenadas normalizadas absolutas del frame.

## `PolylineMask`

Estructura de un comp real de Resolve 21. La máscara se alimenta desde un
`BezierSpline`; el `Polyline` interno queda deshabilitado:

```lua
EstrellaMask = PolylineMask {
    DrawMode = "InsertAndModify",
    DrawMode2 = "InsertAndModify",
    CtrlWZoom = false,
    Inputs = {
        Filter = Input { Value = FuID { "Fast Gaussian" }, },
        MaskWidth = Input { Value = 1920, },
        MaskHeight = Input { Value = 1080, },
        PixelAspect = Input { Value = { 1, 1 }, },
        UseFrameFormatSettings = Input { Value = 1, },
        ClippingMode = Input { Value = FuID { "None" }, },
        Polyline = Input {
            SourceOp = "EstrellaMaskPolyline",
            Source = "Value",
        },
        Polyline2 = Input {
            Value = Polyline {
            },
            Disabled = true,
        },
    },
    ViewInfo = OperatorInfo { Pos = { -80, 0 } },
},
EstrellaMaskPolyline = BezierSpline {
    SplineColor = { Red = 173, Green = 255, Blue = 47 },
    CtrlWZoom = false,
    NameSet = true,
    KeyFrames = {
        [0] = { 0, Flags = { Linear = true, LockedY = true }, Value = Polyline {
            Closed = true,
            Points = {
                { X = 0, Y = 0.16, LX = 0, LY = 0, RX = 0, RY = 0 },
                { X = 0.1, Y = 0.05, LX = 0, LY = 0, RX = 0, RY = 0 },
            }
        } },
    },
},
```

- Los puntos van **relativos al centro de la máscara** (0.5, 0.5), no en 0..1
  absoluto: un punto dibujado en el centro del visor queda en `X = 0`.
- `Closed = true` cierra el contorno; `false` deja una línea abierta.
- Los handles `LX, LY, RX, RY` son offsets relativos al punto. En 0 son vértices
  rectos; distintos de 0 producen curvas.
- `KeyFrames[0]` es el valor en el frame 0; no es una animación por defecto.

## Bordes (`BorderWidth`)

El contorno se hace con una segunda máscara igual a la del relleno pero hueca:

```lua
TarjetaStrokeMask = RectangleMask {
    Inputs = {
        -- mismos Center/Width/Height/Angle/contexto
        Solid = Input { Value = 0, },
        BorderWidth = Input { Value = 0.002083 }, -- stroke_px / frame_w
    },
},
```

`Solid = 0` dibuja solo el borde; con `Solid = 1` (default) rellena. El
`Background` del trazo es un nodo aparte con el color del `stroke` y se conecta a
esa máscara, así relleno y contorno se editan por separado.

## `PaintMode`

`PaintMode` define cómo se combina la máscara con lo que recibe. Valores de
`FuID` vistos en comps reales:

| Valor | Efecto |
| --- | --- |
| `"Merge"` | Reemplaza el canal |
| `"Add"` | Suma |
| `"Subtract"` | Resta (recorta el agujero) |
| `"Multiply"` | Intersección |
| `"Copy"` | Copia el canal alfa |
| `"Ignore"` | Desactiva la máscara |

`BitmapMask` es la clase que suele usar `PaintMode = FuID { "Subtract" }` para
recortar medialunas de brillo en la cadena de vidrio.
