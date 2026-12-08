# `DirectionalBlur`

**Clase Lua:** `DirectionalBlur` · **Nombre de ejemplo:** `DirectionalBlur1`

Nodo de efecto **serial**: recibe la imagen por `Input`, la procesa y entrega el
resultado por `Output`.

* `Angle` en grados y `Length` en píxeles; `Type = 0` (lineal) por defecto.
* `Center` (`Point`) mueve el origen del barrido.
* `Glow = 0` mezcla un halo; `ClippingMode = Frame`.

**Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
(2026-12-08).

## Lo que hay que saber antes de escribir el nodo

1. `Length = 0` no hace nada: hay que subirlo para ver el barrido.
2. `Angle` es el sentido del movimiento, no la dirección de la imagen.
3. `Glow` agrega un resplandor al final del recorrido.
4. `EffectMask` (`Mask`) enmascara el efecto; `MaskChannel = 3`, `MaskLow`/`MaskHigh`/`MaskClipBlack`/`MaskClipWhite` y `FitMask = Crop` son el contexto habitual.
5. `UseGPU = 1`.

## Ejemplo mínimo

```lua
DirectionalBlur1 = DirectionalBlur {
    Inputs = {
        Input = Input { SourceOp = "NodoPrevio", Source = "Output", },
        -- parámetros del efecto
    },
}
```

## Uso en NodeSign

* NodeSign todavía no lo emite.

## Errores comunes

* Poner `Length` en fracción de frame: son píxeles.
* Invertir `Angle` y sorprenderse del sentido del barrido.

## Referencias

* `docs/fusion-nodes/wiring-rules.md` (conexión serial `Input`)
* `docs/fusion-nodes/nodes/blur.md`, `glow.md`, `soft-glow.md`

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `Angle` | Angle | `Number` | `nil` | `0` | No |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `Blank1` |  | `Number` | `nil` | `0` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank4` |  | `Number` | `nil` | `0` | No |
| `Blank6` |  | `Number` | `nil` | `0` | No |
| `Blend` | Blend | `Number` | `nil` | `1` | No |
| `Center` | Center | `Point` | `nil` | `table77bc883117b8` | No |
| `ClippingMode` | Clipping Mode | `FuID` | `nil` | `Frame` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `CorrectEdges` | Correct Edges | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `FitMask` | Fit Mask | `FuID` | `nil` | `Crop` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `Glow` | Glow | `Number` | `nil` | `0` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `Input` | Input | `Image` | `nil` | `nil` | No |
| `Input_LayerSelect` | Input Layer | `FuID` | `nil` | `:Auto` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `Length` | Length | `Number` | `nil` | `0` | No |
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
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table77bc88310740` | No |
| `ProcessRed` | Process Red | `Number` | `nil` | `1` | No |
| `ProcessWhenBlendIs00` | Process when Blend is 0.0 | `Number` | `nil` | `0` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `Type` | Type | `Number` | `nil` | `0` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `UseMaterial` | Use Material | `Number` | `nil` | `0` | No |
| `UseObject` | Use Object | `Number` | `nil` | `0` | No |

---
