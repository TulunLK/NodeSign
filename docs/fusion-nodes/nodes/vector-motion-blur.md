# `VectorMotionBlur`

**Clase Lua:** `VectorMotionBlur` · **Nombre de ejemplo:** `VectorMotionBlur1`

Nodo de efecto **serial**: recibe la imagen por `Input`, la procesa y entrega el
resultado por `Output`.

* Se conecta la imagen por `Input` y el campo de vectores por `Vectors` (imagen).
* `XVectorChannel = 3` y `YChannel = 4` eligen qué canales llevan el vector.
* `XScale`/`YScale = 1` con `LockScaleXY = 1`; `FlipX`/`FlipY` invierten el sentido.
* `VectorMask` (`Mask`) recorta el efecto; no tiene `ClippingMode`.

**Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
(2026-12-08).

## Lo que hay que saber antes de escribir el nodo

1. `Vectors` es una imagen con los desplazamientos, no un `Point`.
2. Los canales 3 y 4 (alpha y extras) son el default verificado.
3. `XScale`/`YScale` multiplican la longitud del vector.
4. `EffectMask` (`Mask`) enmascara el efecto; `MaskChannel = 3`, `MaskLow`/`MaskHigh`/`MaskClipBlack`/`MaskClipWhite` y `FitMask = Crop` son el contexto habitual.

## Ejemplo mínimo

```lua
VectorMotionBlur1 = VectorMotionBlur {
    Inputs = {
        Input = Input { SourceOp = "NodoPrevio", Source = "Output", },
        -- parámetros del efecto
    },
}
```

## Uso en NodeSign

* NodeSign todavía no lo emite.

## Errores comunes

* Conectar los vectores en `Input`: va en `Vectors`.
* Usar `LockXY` (este nodo usa `LockScaleXY`).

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
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `CorrectEdges` | Correct Edges | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `FitMask` | Fit Mask | `FuID` | `nil` | `Crop` | No |
| `FlipX` | Flip X Channel | `Number` | `nil` | `0` | No |
| `FlipY` | Flip Y Channel | `Number` | `nil` | `0` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `Input` | Input | `Image` | `nil` | `nil` | No |
| `Input_LayerSelect` | Input Layer | `FuID` | `nil` | `:Auto` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `LockScaleXY` | Lock Scale X/Y | `Number` | `nil` | `1` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MaterialID` | Material ID | `Number` | `nil` | `0` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `ObjectID` | Object ID | `Number` | `nil` | `0` | No |
| `ProcessAlpha` | Process Alpha | `Number` | `nil` | `1` | No |
| `ProcessBlue` | Process Blue | `Number` | `nil` | `1` | No |
| `ProcessGreen` | Process Green | `Number` | `nil` | `1` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table77bc8831d0f0` | No |
| `ProcessRed` | Process Red | `Number` | `nil` | `1` | No |
| `ProcessWhenBlendIs00` | Process when Blend is 0.0 | `Number` | `nil` | `0` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `UseMaterial` | Use Material | `Number` | `nil` | `0` | No |
| `UseObject` | Use Object | `Number` | `nil` | `0` | No |
| `VectorMask` | Vector Mask | `Mask` | `nil` | `nil` | No |
| `VectorMask_LayerSelect` | Vector Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `Vectors` | Vectors | `Image` | `nil` | `nil` | No |
| `Vectors_LayerSelect` | Vectors Layer | `FuID` | `nil` | `:Auto` | No |
| `XScale` | Scale | `Number` | `nil` | `1` | No |
| `XVectorChannel` | X Channel | `Number` | `nil` | `3` | No |
| `YChannel` | Y Channel | `Number` | `nil` | `4` | No |
| `YScale` | Y Scale | `Number` | `nil` | `1` | No |

---
