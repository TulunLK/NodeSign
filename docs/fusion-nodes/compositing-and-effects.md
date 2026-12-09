# Composición y efectos

Fragmentos verificados en comps reales de Resolve 21 y en los que genera
NodeSign. Todo va dentro del bloque `Tools`.

## `Merge`

```lua
Compuesto = Merge {
    CtrlWZoom = false,
    Inputs = {
        Background = Input {
            SourceOp = "Fondo",
            Source = "Output",
        },
        Foreground = Input {
            SourceOp = "Titulo",
            Source = "Output",
        },
        ApplyMode = Input { Value = FuID { "Normal" }, },
        Blend = Input { Value = 1, },
        PerformDepthMerge = Input { Value = 0, },
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
},
```

- `ApplyMode`: `"Normal"`, `"Screen"`, `"Multiply"`, `"Add"`, `"Subtract"`…
- `Blend` 0–1 mezcla el resultado con el fondo.
- Las capas del diseño se apilan con Merges encadenados; el orden del manifest es
  de abajo hacia arriba.

## `Transform`

```lua
Ajuste = Transform {
    Inputs = {
        Input = Input { SourceOp = "Capa", Source = "Output", },
        Center = Input { Value = { 0.5, 0.5 }, },
        Size = Input { Value = 1, },
        Angle = Input { Value = -15, },
        Pivot = Input { Value = { 0.5, 0.5 }, },
        Edges = Input { Value = 3, },   -- 3 = canvas
    },
},
```

Se usa para posicionar capas rasterizadas full-frame: el `Loader` entrega la
imagen 1920×1080 y el `Transform` la escala/mueve. Las formas nativas no lo
necesitan: su máscara ya va en coordenadas normalizadas.

## `Loader`

```lua
CapaPNG = Loader {
    Clips = {
        Clip {
            ID = "Clip1",
            Filename = "/ruta/absoluta/capa.exr",
            FormatID = "OpenEXRFormat",
            StartFrame = 0,
            Length = 1,
            LengthSetManually = true,
            TrimIn = 0,
            TrimOut = 0,
            MediaID = 0,
        },
    },
    Inputs = {
        GlobalOut = Input { Value = 149, },
        Width = Input { Value = 1920, },
        Height = Input { Value = 1080, },
        UseFrameFormatSettings = Input { Value = 0, },
    },
},
```

- El bloque `Clips = { ... }` es obligatorio: sin él `Import Comp` descarta el
  Loader en silencio.
- Para PNG se usa `FormatID = "PNGFormat"`; NodeSign convierte a EXR 16-bit
  full-frame para conservar alfa y posición.
- `Filename` siempre absoluto.

## `DropShadow` (ResolveFX)

No es un tool nativo de Fusion sino el plugin OpenFX de Resolve. La entrada de
imagen se llama `Source`:

```lua
Sombra = ofx.com.blackmagicdesign.resolvefx.DropShadow {
    Inputs = {
        Source = Input { SourceOp = "Tarjeta", Source = "Output", },
        shadowAngle = Input { Value = 315, },      -- grados, horario, Y abajo
        ShadowDistance = Input { Value = 0.02, },  -- fracción del ancho
        shadowBlur = Input { Value = 0.01, },
        shadowStrength = Input { Value = 0.6, },
        shadowColor = Input { Value = { 0, 0, 0 }, },
    },
},
```

- El ángulo de Fusion se mide en espacio de pantalla (igual que Figma): se calcula
  `atan2(dy, dx)` sin negar `dy`.
- Las distancias se normalizan por el ancho del frame.

## `Blur`

```lua
Desenfoque = Blur {
    Inputs = {
        Input = Input { SourceOp = "Fondo", Source = "Output", },
        XBlurSize = Input { Value = 8, },   -- píxeles
        YBlurSize = Input { Value = 8, },
        Filter = Input { Value = FuID { "Gaussian" }, },
    },
},
```

En el vidrio el blur debe ser 0: el efecto es **refracción**, no desenfoque.

## `Glow`

```lua
Brillo = Glow {
    Inputs = {
        Input = Input { SourceOp = "Capa", Source = "Output", },
        Blend = Input { Value = 0.2, },
        Glow = Input { Value = 0.197, },
    },
},
```

## Vidrio ("Liquid Glass")

Cadena completa del comp de referencia, de izquierda a derecha:

1. `<capa>Backdrop = PipeRouter` — entrada: lo que queda detrás del vidrio.
2. `Glow` tenue (`Blend 0.2`, `Glow 0.197`) y `Blur` (`XBlurSize 0`) sobre el
   backdrop.
3. `<capa>Lens = RectangleMask | EllipseMask` con `MaskWidth`/`MaskHeight`
   explícitos y `CornerRadius` reducida.
4. `ErodeDilate` (`XAmount -0.03`, `Filter 3`) para encoger la lente.
5. `Displace` (`Offset -0.78`, `RefractionStrength -1.5`, `Spread 0.85`) con el
   blur como `Input` y la lente como `Foreground`.
6. Dos pares `BitmapMask` en `PaintMode = Subtract` + `Background` blancos
   (`TopLeftAlpha 0.5` y `1.0`) para las medialunas especulares de los bordes.
7. `Merge` final con `EffectMask` de la lente; conserva el nombre de la capa.

Estructura de la lente:

```lua
Lente = EllipseMask {
    Inputs = {
        Center = Input { Value = { 0.7, 0.49 } },
        Width = Input { Value = 0.17841 },
        Height = Input { Value = 0.17841 },
        MaskWidth = Input { Value = 1920, },
        MaskHeight = Input { Value = 1080, },
        PixelAspect = Input { Value = { 1, 1 }, },
        UseFrameFormatSettings = Input { Value = 1, },
        ClippingMode = Input { Value = FuID { "None" }, },
    },
},
```

Sin `MaskWidth`/`MaskHeight` la lente elíptica se deforma igual que cualquier
`EllipseMask`.

### Mapeo de los parámetros de FigCraft 0.20

El efecto `glass` de FigCraft trae `depth`, `refraction`, `frost`, `splay`,
`lightAngle`, `lightIntensity` y `dispersion`. NodeSign los guarda en el
manifest (`glass`) y los aplica así:

| FigCraft | Nodo / control | Fórmula | Default |
| --- | --- | --- | --- |
| `depth` | `Displace.Offset` | `-0.0078 × depth` | 100 → `-0.78` |
| `refraction` | `Displace.RefractionStrength` | `-1.875 × refraction` | 0.8 → `-1.5` |
| `splay` | `Displace.Spread` | `3.0 × splay` | 0.28 → `0.84` |
| `frost` | `Blur.XBlurSize` (px) | `frost × lado_menor_px / 2` | 0 → `0` |
| `lightAngle` | `BitmapMask.Center` de las medialunas | desplaza ±`0.02` en el eje de la luz | -45° |
| `lightIntensity` | `Background.TopLeftAlpha` de los brillos | `0.625 × I` y `1.25 × I` (tope 1) | 0.8 → `0.5` / `1.0` |

`dispersion` (aberración cromática) no tiene control equivalente en la cadena
de `Displace`; se conserva en el manifest pero no se emite todavía. Un vidrio
legacy (`backgroundBlur` con `radius`) usa ese radio como `XBlurSize`.

## Patrón de conexiones

```lua
Entrada = Input {
    SourceOp = "NodoOrigen",
    Source = "Output",   -- salida de imagen
},
Mascara = Input {
    SourceOp = "NodoMascara",
    Source = "Mask",     -- salida de máscara
},
```

`Source` distingue tipos de salida y es sensible a mayúsculas. Un `SourceOp` que
apunta a un nodo inexistente hace que Resolve descarte el comp al importarlo.
