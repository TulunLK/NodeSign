# `VariBlur`

**Clase Lua:** `VariBlur` · **Nombre de ejemplo:** `VariBlur1`

Nodo de efecto **serial**: recibe la imagen por `Input`, la procesa y entrega el
resultado por `Output`.

* `XBlurSize`/`YBlurSize = 1` con `LockXY = 1`, `Method = 1`, `Quality = 4`.
* Admite una **imagen de desenfoque** (`BlurImage`) y `BlurChannel = 0`, `BlurLimit = 0.5`.
* `DepthOfField`, `FocalPoint` y `ZScale = 200` habilitan el desenfoque por profundidad.
* No tiene `ClippingMode` en el volcado; sí `UseGPU = 1`.

**Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
(2026-12-08).

## Lo que hay que saber antes de escribir el nodo

1. `BlurImage` modula el desenfoque píxel a píxel (mapa de nitidez).
2. `BlurLimit` acota la modulación que aporta esa imagen.
3. `ZScale`/`FocalPoint` son la distancia focal para el modo profundidad de campo.
4. `EffectMask` (`Mask`) enmascara el efecto; `MaskChannel = 3`, `MaskLow`/`MaskHigh`/`MaskClipBlack`/`MaskClipWhite` y `FitMask = Crop` son el contexto habitual.

## Ejemplo mínimo

```lua
VariBlur1 = VariBlur {
    Inputs = {
        Input = Input { SourceOp = "NodoPrevio", Source = "Output", },
        -- parámetros del efecto
    },
}
```

## Uso en NodeSign

* NodeSign todavía no lo emite.

## Errores comunes

* Esperar `ClippingMode`: no existe acá.
* Conectar la imagen de modulación en `Input` en vez de `BlurImage`.

## Referencias

* `docs/fusion-nodes/wiring-rules.md` (conexión serial `Input`)
* `docs/fusion-nodes/nodes/blur.md`, `glow.md`, `soft-glow.md`

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `Blank1` |  | `Number` | `nil` | `0` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank4` |  | `Number` | `nil` | `0` | No |
| `Blank6` |  | `Number` | `nil` | `0` | No |
| `Blend` | Blend | `Number` | `nil` | `1` | No |
| `BlurChannel` | Blur Channel | `Number` | `nil` | `0` | No |
| `BlurImage` | Blur Image | `Image` | `nil` | `nil` | No |
| `BlurImage_LayerSelect` | Blur Image Layer | `FuID` | `nil` | `:Auto` | No |
| `BlurLimit` | Blur Limit | `Number` | `nil` | `0.5` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `CorrectEdges` | Correct Edges | `Number` | `nil` | `0` | No |
| `DepthOfField` | Depth Of Field | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `FitMask` | Fit Mask | `FuID` | `nil` | `Crop` | No |
| `FocalPoint` | Focal Point | `Number` | `nil` | `0` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `Input` | Input | `Image` | `nil` | `nil` | No |
| `Input_LayerSelect` | Input Layer | `FuID` | `nil` | `:Auto` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `LockXY` | Lock X/Y | `Number` | `nil` | `1` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MaterialID` | Material ID | `Number` | `nil` | `0` | No |
| `Method` | Method | `Number` | `nil` | `1` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `ObjectID` | Object ID | `Number` | `nil` | `0` | No |
| `ProcessAlpha` | Process Alpha | `Number` | `nil` | `1` | No |
| `ProcessBlue` | Process Blue | `Number` | `nil` | `1` | No |
| `ProcessGreen` | Process Green | `Number` | `nil` | `1` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table77bca715d930` | No |
| `ProcessRed` | Process Red | `Number` | `nil` | `1` | No |
| `ProcessWhenBlendIs00` | Process when Blend is 0.0 | `Number` | `nil` | `0` | No |
| `Quality` | Quality | `Number` | `nil` | `4` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `UseMaterial` | Use Material | `Number` | `nil` | `0` | No |
| `UseObject` | Use Object | `Number` | `nil` | `0` | No |
| `XBlurSize` | Blur Size | `Number` | `nil` | `1` | No |
| `YBlurSize` | Y Blur Size | `Number` | `nil` | `1` | No |
| `ZScale` | Z Scale | `Number` | `nil` | `200` | No |

---
