# `TextPlus`

`TextPlus` es el nodo de texto de Fusion. NodeSign lo emite con el mismo aspecto
que la capa de Figma/Penpot/FigCraft y, opcionalmente, lo enlaza a un sidecar JSON
con Vonk Ultra.

```lua
Titulo = TextPlus {
    CtrlWZoom = false,
    Inputs = {
        GlobalOut = Input { Value = 149, },
        Width = Input { Value = 1920, },
        Height = Input { Value = 1080, },
        UseFrameFormatSettings = Input { Value = 0, },
        StyledText = Input { Value = "AMANDA CARTER", },
        Font = Input { Value = "Roboto Condensed", },
        Style = Input { Value = "Bold", },
        Size = Input { Value = 0.097222, },
        CharacterSpacing = Input { Value = 0.9775, },
        LineSpacing = Input { Value = 0.9, },
        VerticalJustificationNew = Input { Value = 3, },
        HorizontalJustificationNew = Input { Value = 3, },
        Red1 = Input { Value = 1, },
        Green1 = Input { Value = 1, },
        Blue1 = Input { Value = 1, },
        Alpha1 = Input { Value = 1, },
        Center = Input { Value = { 0.5, 0.5 }, },
        EffectMask = Input {
            SourceOp = "TituloMask",
            Source = "Mask",
        },
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
},
```

## Campos

| Campo | Notas |
| --- | --- |
| `StyledText` | Texto plano o con estilos por carácter. Es el campo que se lee/escribe; no existe un input `Text` |
| `Font` | Familia resuelta por fontconfig/Fusion, sin el sufijo de ancho duplicado (`Roboto Condensed`, no `Roboto` + `Condensed`) |
| `Style` | Estilo de la cara (`Thin`, `Black`, `Italic`…). Debe existir la cara en disco |
| `Size` | Fracción del **alto** del frame, corregida por el factor de fuente: `px / (frame_h × factor)` |
| `CharacterSpacing` | Tracking adimensional; en Resolve 21 ronda `0.96–0.99` (1.0 = espaciado nominal) |
| `LineSpacing` | Interlineado como múltiplo del tamaño |
| `Width` / `Height` | Canvas del nodo; con `UseFrameFormatSettings = 0` debe coincidir con el frame |
| `Center` | Posición normalizada; el texto se dibuja alrededor según la justificación |

`Size` **no** se mide contra el ancho: en 1920×1080, `0.1` ≈ 108 px. Confundirlo
hace que el texto salga al 56 % del tamaño del diseño en 16:9.

## Justificación

`VerticalJustificationNew` y `HorizontalJustificationNew` usan la enumeración
histórica:

| Valor | Horizontal | Vertical |
| --- | --- | --- |
| 0 | Izquierda | — |
| 1 | Centro | — |
| 2 | Derecha | — |
| 3 | — | Base / centro |
| 8 | — | Superior |
| 9 | — | Inferior |

NodeSign emite `3` para centrar verticalmente y `0/1/2` según `textAlign` del
diseño.

## Sombreado (`ShadingElements`)

Para rellenos con degradado o estilos ricos se usa `ShadingElements`, una lista de
elementos ordenados. El caso simple es un color plano por las cuatro esquinas:

```lua
ShadingElements = Input {
    Value = {
        [0] = TextOutline {
            ElementShape = Input { Value = "Solid", },
            Color = Input { Value = { 1, 1, 1, 1 }, },
        },
    },
},
```

- `TextOutline` con `ElementShape = "Solid"` rellena con un color.
- `ElementShape = "Outline"` dibuja contorno; se combina con `BorderWidth`.
- Varios elementos en la lista se apilan (relleno, contorno, sombra).

NodeSign hoy emite el color plano (`Red1/Green1/Blue1/Alpha1`); para degradados
hace falta ampliar `textplus_block`.

## Vonk Ultra (`--vonk`)

El texto puede leerse de un JSON plano:

```lua
TextosJSON = Fuse.vJSONFromFile {
    Inputs = { Path = Input { Value = "/ruta/absoluta/frame_textos.json", } },
},
TituloTexto = Fuse.vJSONGet {
    Inputs = {
        JSON = Input { SourceOp = "TextosJSON", Source = "Output", },
        Key = Input { Value = "Titulo", },
    },
},
```

y el `StyledText` se conecta a `TituloTexto.Output`. `jsonutils.get` de Vonk solo
lee claves planas: nada de rutas `a.b`.
