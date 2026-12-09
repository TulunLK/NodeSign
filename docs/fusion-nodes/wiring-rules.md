# Reglas de cableado en Lua

Todo nodo del `.comp` se conecta escribiendo una entrada `Input` cuyo `SourceOp`
nombra el nodo origen y `Source` el canal de salida. Con estas tres reglas se
puede combinar cualquier par de nodos sin depender de ejemplos prearmados.

## 1. Serie — `Input`

Encadena un efecto sobre la imagen de otro nodo.

```lua
Desenfoque = Blur {
    Inputs = {
        Input = Input {
            SourceOp = "Texto",
            Source = "Output",
        },
        XBlurSize = Input { Value = 4.0 },
    },
},
```

Se usa con efectos de un solo flujo (`Blur`, `Glow`, `DropShadow`, `Transform`,
`ColorCorrector`, `Displace`, `ErodeDilate`, …). El canal casi siempre es
`Output`. Los nodos generadores (`Background`, `TextPlus`, `Loader`, `Mask`)
no tienen `Input`.

Regla práctica: si el nodo tiene **un** socket de imagen de entrada, se cablea
con `Input`. Si tiene dos (composición) o un socket de máscara, ver abajo.

## 2. Composición por capas — `Merge`

`Merge` apila dos imágenes: `Background` es la capa de abajo y `Foreground` la
de arriba. El resultado sale por `Output`.

```lua
Composicion = Merge {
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
        Blend = Input { Value = 1.0 },   -- 0 = solo Background, 1 = opaco
    },
},
```

Notas:

- `ApplyMode` acepta `Normal`, `Add`, `Screen`, `Multiply`, `Overlay`,
  `Subtract`, `Difference`, etc.
- `Operator` es el nombre interno equivalente en algunas versiones; en Resolve
  21 el `.comp` escribe `ApplyMode`.
- Para apilar N capas se encadenan N−1 `Merge`: cada uno toma el anterior como
  `Background` y la capa nueva como `Foreground`.
- El orden importa: el `Merge` que queda más arriba en la cadena es el último
  y su `Output` es el resultado final.

## 3. Enmascarado — `EffectMask`

Cualquier nodo con imagen se puede recortar conectando una máscara al socket
`EffectMask`. El canal de una máscara es **`Mask`** (no `Output`).

```lua
Fondo = Background {
    Inputs = {
        Width = Input { Value = 1920, },
        Height = Input { Value = 1080, },
        UseFrameFormatSettings = Input { Value = 0, },
        TopLeftRed = Input { Value = 0.223, },
        TopLeftGreen = Input { Value = 0.741, },
        TopLeftBlue = Input { Value = 0.973, },
        TopLeftAlpha = Input { Value = 1.0, },
        EffectMask = Input {
            SourceOp = "Recorte",
            Source = "Mask",
        },
    },
},

Recorte = EllipseMask {
    Inputs = {
        Center = Input { Value = { 0.5, 0.5 }, },
        Width = Input { Value = 0.161979 },
        Height = Input { Value = 0.161979 },
        MaskWidth = Input { Value = 1920, },
        MaskHeight = Input { Value = 1080, },
        PixelAspect = Input { Value = { 1, 1 }, },
        UseFrameFormatSettings = Input { Value = 1, },
        ClippingMode = Input { Value = FuID { "None" }, },
    },
},
```

Cualquier máscara (`RectangleMask`, `EllipseMask`, `TriangleMask`,
`PolylineMask`) o incluso un `TextPlus` puede alimentar `EffectMask`; el canal
siempre es `Mask`. Una máscara también se puede usar como imagen en un `Merge`
si se conecta por `Output` de otro nodo que la convierta (p. ej. `BitmapMask`).

## Instancias — `SourceOp` en la raíz del nodo

Una **instancia** reutiliza otro nodo (una máscara, un texto, cualquier tool) sin
duplicar su geometría: el nodo instanciado sigue en vivo los cambios del maestro.
En Lua se guarda con la **clase original** y `SourceOp` fuera de `Inputs`, y solo
lleva dentro los parámetros *deinstanciados* que difieren:

```lua
InstanciaLente = RectangleMask {
    SourceOp = "Lente",
    Inputs = {
        SoftEdge = Input { Value = 0.0079, },
        BorderWidth = Input { Value = -0.013, },
    },
    ViewInfo = OperatorInfo { Pos = { -165, -412.5 } },
},
```

Reglas verificadas en `Liquid_Glass_Simple.comp`:

- La clase **no cambia** (`Instance_Rectangle1 = RectangleMask { ... }`,
  `Instance_Text1 = TextPlus { ... }`); el prefijo `Instance_` es solo el nombre
  del nodo.
- `Center`, `Width`, `Height`, `CornerRadius`, `Angle` y el resto que no se
  escribe quedan vinculados al maestro: mover o escalar `Lente` mueve todas sus
  instancias.
- Solo se escriben los parámetros que deben diferir (`SoftEdge`, `BorderWidth`,
  `Invert`). Para que un control deje de seguir al maestro hay que incluirlo
  vacío (`Invert = Input { },`) o con su valor propio.
- Para leer una propiedad de la instancia desde otro nodo se usa
  `Expression`, p. ej. `Center = Input { Value = {...}, Expression = "InstanciaLente.Center", }`.

## Combinación de los tres patrones


El patrón típico de NodeSign es: máscara → `EffectMask` de un `Background`
(regla 3), un efecto en serie sobre el texto (regla 1) y un `Merge` final
(regla 2).

```lua
Titulo = TextPlus { ... },
TituloLevante = Transform {
    Inputs = {
        Input = Input { SourceOp = "Titulo", Source = "Output", },
        Center = Input { Value = { 0.0, 0.08 }, },
    },
},
TituloSombra = DropShadow {
    Inputs = {
        Source = Input { SourceOp = "TituloLevante", Source = "Output", },
    },
},
Final = Merge {
    Inputs = {
        Background = Input { SourceOp = "Fondo", Source = "Output", },
        Foreground = Input { SourceOp = "TituloSombra", Source = "Output", },
    },
},
```

## Convenciones obligatorias

1. **Nombres únicos y legibles**: el nombre del nodo es el que queda visible en
   el Flow y el que usan los `SourceOp`. NodeSign los deriva del nombre de la
   capa (`Rectangulo`, `RectanguloMask`, `RectanguloStroke`).
2. **Todo nodo incluye `ViewInfo`** con una posición para que el grafo no quede
   apilado: `ViewInfo = OperatorInfo { Pos = { x, y } },`.
3. **Las máscaras llevan contexto de buffer** (`MaskWidth`, `MaskHeight`,
   `PixelAspect`, `UseFrameFormatSettings = 1`, `ClippingMode`). Ver
   [shapes-and-masks.md](../shapes-and-masks.md).
4. **Los generadores llevan resolución explícita** (`Width`, `Height`,
   `UseFrameFormatSettings = 0` en `Background`/`TextPlus`).
5. **Coordinar los canales por socket, no por nombre de nodo inventado**:
   `Output` para imagen, `Mask` para máscara, `Value` para datos de Vonk.
6. **No conectar un nodo a sí mismo ni crear ciclos**: Fusion los tolera en el
   editor pero el render entra en bucle.
