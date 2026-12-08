# `ChannelBoolean`

**Clase Lua:** `ChannelBoolean` · **Nombre de ejemplo:** `ChannelBooleans1`

Opera canal por canal sobre una imagen: copia, multiplica, suma o mezcla canales
del `Foreground` y del `Background` hacia el resultado, y permite reasignarlos
(por ejemplo, usar el rojo del primer plano como alfa). Es la herramienta de
"reparar un alfa perdido" y de combinar mattes.

- Clase Lua: `ChannelBoolean`
- Canales: `Output` (imagen)
- Entradas de imagen: `Background`, `Foreground` · Máscara: `EffectMask` · Matte: `Matte`
- **Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
  (2026-12-08)

## Lo que hay que saber antes de escribir el nodo

1. **Cada canal del resultado se elige por separado.** `ToRed = 0`,
   `ToGreen = 1`, `ToBlue = 2` y `ToAlpha = 3` es el mapeo por defecto, que deja
   la imagen del Foreground sin cambios; los campos `ToBG*` (Background),
   `ToMaterialID`, `ToObjectID`, `ToUTexture`, `ToVTexture` y todos los
   `ToX*`/`ToY*`/`ToZ*` vienen en `4` (canales del Background y extras).
   **La numeración exacta de los índices no está documentada en el volcado**
   (la hipótesis es 0..3 = Foreground R/G/B/A y 4 = Background Red…); verificá
   en el Inspector antes de confiar en un índice concreto.
2. `Operation` es un `Number` que elige la operación global (0 por defecto, sin
   operación). La tabla de operaciones (copy, add, multiply, subtract…) es un
   menú del Inspector y su numeración **no** está verificada aquí.
3. `Background` y `Foreground` se conectan por nombre, no por un `Input`
   genérico.
4. `Matte` es una entrada `Mask` separada de `EffectMask`: sirve como máscara
   adicional de la operación (`Matte_LayerSelect = :Auto`).
5. `EnableExtraChannels = 0` deja fuera los canales extra (normales, vectores,
   posición…); para tocarlos hay que activarlo.
6. `ClippingMode = None` (a diferencia de `MatteControl`, que trae `Frame`).
7. `ProcessRed/Green/Blue/Alpha = 1` y `MaskChannel = 3` (alfa) son el caso
   normal; `MultiplyByMask = 0` y `ApplyMaskInverted = 0` también.
8. `UseGPU = 1`; el nodo reensambla la imagen completa, así que no tiene
   `UseFrameFormatSettings`/`Width`/`Height` como `Merge` o `Transform`.

## Ejemplo mínimo

```lua
Alfa = ChannelBoolean {
    Inputs = {
        Operation = 0,
        ToRed = 0,
        ToGreen = 1,
        ToBlue = 2,
        ToAlpha = 3,
        EnableExtraChannels = 0,
        ClippingMode = "None",
        MaskChannel = 3,
    },
}
Alfa.Foreground = Input { SourceOp = "Antes", Source = "Output" }
```

## Uso en NodeSign

NodeSign **no** emite `ChannelBoolean` todavía: la conversión usa `Loader`,
`TextPlus`, `Background`, máscaras, `Merge` y efectos. Sería el nodo para
recuperar un alfa que un `Loader` EXR haya perdido, o para pasar un matte a un
canal de color.

## Errores comunes

- Conectar el matte a `Foreground` en vez de `Matte` y esperar que recorte.
- Cambiar `ToAlpha` a un índice del Background cuando la imagen solo tiene
  Foreground: el resultado queda en negro o transparente.
- Confiar en un número de `Operation` sacado de otro comp: el menú es el mismo
  pero el índice depende de la versión.

## Referencias

- [merge.md](merge.md) — composición de dos imágenes.
- [matte-control.md](matte-control.md) — mattes y spill.
- [../wiring-rules.md](../wiring-rules.md) — patrones de conexión.

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `Background` | Background | `Image` | `nil` | `nil` | No |
| `Background_LayerSelect` | Background Layer | `FuID` | `nil` | `:Auto` | No |
| `Blank1` |  | `Number` | `nil` | `0` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank3` |  | `Number` | `nil` | `0` | No |
| `Blank4` |  | `Number` | `nil` | `0` | No |
| `Blend` | Blend | `Number` | `nil` | `1` | No |
| `ClippingMode` | Clipping Mode | `FuID` | `nil` | `None` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `CorrectEdges` | Correct Edges | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EnableExtraChannels` | Enable Extra channels | `Number` | `nil` | `0` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `FitMask` | Fit Mask | `FuID` | `nil` | `Crop` | No |
| `Foreground` | Foreground | `Image` | `nil` | `nil` | No |
| `Foreground_LayerSelect` | Foreground Layer | `FuID` | `nil` | `:Auto` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MaterialID` | Material ID | `Number` | `nil` | `0` | No |
| `Matte` | Matte | `Mask` | `nil` | `nil` | No |
| `Matte_LayerSelect` | Matte Layer | `FuID` | `nil` | `:Auto` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `ObjectID` | Object ID | `Number` | `nil` | `0` | No |
| `Operation` | Operation | `Number` | `nil` | `0` | No |
| `ProcessAlpha` | Process Alpha | `Number` | `nil` | `1` | No |
| `ProcessBlue` | Process Blue | `Number` | `nil` | `1` | No |
| `ProcessGreen` | Process Green | `Number` | `nil` | `1` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table` | No |
| `ProcessRed` | Process Red | `Number` | `nil` | `1` | No |
| `ProcessWhenBlendIs00` | Process when Blend is 0.0 | `Number` | `nil` | `0` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `ToAlpha` | To Alpha | `Number` | `nil` | `3` | No |
| `ToBGAlpha` | To BG Alpha | `Number` | `nil` | `4` | No |
| `ToBGBlue` | To BG Blue | `Number` | `nil` | `4` | No |
| `ToBGGreen` | To BG Green | `Number` | `nil` | `4` | No |
| `ToBGRed` | To BG Red | `Number` | `nil` | `4` | No |
| `ToBlue` | To Blue | `Number` | `nil` | `2` | No |
| `ToGreen` | To Green | `Number` | `nil` | `1` | No |
| `ToMaterialID` | To Material ID | `Number` | `nil` | `4` | No |
| `ToObjectID` | To Object ID | `Number` | `nil` | `4` | No |
| `ToRed` | To Red | `Number` | `nil` | `0` | No |
| `ToUTexture` | To U Texture | `Number` | `nil` | `4` | No |
| `ToVTexture` | To V Texture | `Number` | `nil` | `4` | No |
| `ToXBackVector` | To X BackVector | `Number` | `nil` | `4` | No |
| `ToXDisparity` | To X Disparity | `Number` | `nil` | `4` | No |
| `ToXNormal` | To X Normal | `Number` | `nil` | `4` | No |
| `ToXPosition` | To X Position | `Number` | `nil` | `4` | No |
| `ToXVector` | To X Vector | `Number` | `nil` | `4` | No |
| `ToYBackVector` | To Y BackVector | `Number` | `nil` | `4` | No |
| `ToYDisparity` | To Y Disparity | `Number` | `nil` | `4` | No |
| `ToYNormal` | To Y Normal | `Number` | `nil` | `4` | No |
| `ToYPosition` | To Y Position | `Number` | `nil` | `4` | No |
| `ToYVector` | To Y Vector | `Number` | `nil` | `4` | No |
| `ToZBuffer` | To Z Buffer | `Number` | `nil` | `4` | No |
| `ToZCoverage` | To Z Coverage | `Number` | `nil` | `4` | No |
| `ToZNormal` | To Z Normal | `Number` | `nil` | `4` | No |
| `ToZPosition` | To Z Position | `Number` | `nil` | `4` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `UseMaterial` | Use Material | `Number` | `nil` | `0` | No |
| `UseObject` | Use Object | `Number` | `nil` | `0` | No |
