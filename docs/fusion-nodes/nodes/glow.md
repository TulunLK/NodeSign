# `Glow`

**Clase Lua:** `Glow` · **Nombre de ejemplo:** `Glow1`

Nodo de efecto **serial**: recibe la imagen por `Input`, la procesa y entrega el
resultado por `Output`.

* `Glow = 0.8` y `XGlowSize`/`YGlowSize = 10` (píxeles) con `LockXY = 1`.
* `Blend = 0.2` es el valor verificado: el Glow se mezcla, no reemplaza.
* `ApplyMode` es `Number` (0) y `ColorScale = 0`; `Red`/`Green`/`Blue` + `*Scale` y `AlphaScale`.
* `GlowMask` (`Mask`) recorta el resplandor; `Filter = Fast Gaussian`, `Passes = 4`.

**Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
(2026-12-08).

## Lo que hay que saber antes de escribir el nodo

1. `Glow` es la intensidad y `XGlowSize`/`YGlowSize` el radio en píxeles.
2. `Blend` controla cuánto del original queda visible (0.2 = sutil).
3. `High`/`Low` recortan el rango de luminancia que genera el glow.
4. `EffectMask` (`Mask`) enmascara el efecto; `MaskChannel = 3`, `MaskLow`/`MaskHigh`/`MaskClipBlack`/`MaskClipWhite` y `FitMask = Crop` son el contexto habitual.
5. `UseGPU = 1`.

## Ejemplo mínimo

```lua
Glow1 = Glow {
    Inputs = {
        Input = Input { SourceOp = "NodoPrevio", Source = "Output", },
        -- parámetros del efecto
    },
}
```

## Uso en NodeSign

* `d2f/comp.py::glass_block` lo usa como primer paso tras el `PipeRouter` con `Glow = 0.197` y `Blend = 0.2` para el brillo tenue del vidrio.

## Errores comunes

* Esperar `ApplyMode` como `FuID` (acá es `Number`).
* Poner `Blend = 1`: el glow tapa la imagen en vez de sumarse.

## Referencias

* `docs/fusion-nodes/wiring-rules.md` (conexión serial `Input`)
* `docs/fusion-nodes/nodes/blur.md`, `glow.md`, `soft-glow.md`

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `Alpha` | Alpha | `Number` | `nil` | `1` | No |
| `AlphaScale` | Alpha Scale | `Number` | `nil` | `1` | No |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `ApplyMode` | Apply Mode | `Number` | `nil` | `0` | No |
| `Blank1` |  | `Number` | `nil` | `0` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank4` |  | `Number` | `nil` | `0` | No |
| `Blank6` |  | `Number` | `nil` | `0` | No |
| `Blend` | Blend | `Number` | `nil` | `0.2` | No |
| `BlendClone` | Blend | `Number` | `nil` | `0.2` | No |
| `Blue` | Blue | `Number` | `nil` | `1` | No |
| `BlueScale` | Blue Scale | `Number` | `nil` | `1` | No |
| `ClippingMode` | Clipping Mode | `FuID` | `nil` | `Frame` | No |
| `ColorScale` | Color Scale | `Number` | `nil` | `0` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `CorrectEdges` | Correct Edges | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `Filter` | Filter | `FuID` | `nil` | `Fast Gaussian` | No |
| `FitMask` | Fit Mask | `FuID` | `nil` | `Crop` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `Glow` | Glow | `Number` | `nil` | `0.8` | No |
| `GlowMask` | Glow Mask | `Mask` | `nil` | `nil` | No |
| `GlowMask_LayerSelect` | Glow Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `Green` | Green | `Number` | `nil` | `1` | No |
| `GreenScale` | Green Scale | `Number` | `nil` | `1` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `High` | High | `Number` | `nil` | `1` | No |
| `Input` | Input | `Image` | `nil` | `nil` | No |
| `Input_LayerSelect` | Input Layer | `FuID` | `nil` | `:Auto` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `LockXY` | Lock X/Y | `Number` | `nil` | `1` | No |
| `Low` | Low | `Number` | `nil` | `0` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MaterialID` | Material ID | `Number` | `nil` | `0` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `ObjectID` | Object ID | `Number` | `nil` | `0` | No |
| `Passes` | Num Passes | `Number` | `nil` | `4` | No |
| `ProcessAlpha` | Process Alpha | `Number` | `nil` | `1` | No |
| `ProcessBlue` | Process Blue | `Number` | `nil` | `1` | No |
| `ProcessGreen` | Process Green | `Number` | `nil` | `1` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table77bc883196f8` | No |
| `ProcessRed` | Process Red | `Number` | `nil` | `1` | No |
| `ProcessWhenBlendIs00` | Process when Blend is 0.0 | `Number` | `nil` | `0` | No |
| `Red` | Red | `Number` | `nil` | `1` | No |
| `RedScale` | Red Scale | `Number` | `nil` | `1` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `UseMaterial` | Use Material | `Number` | `nil` | `0` | No |
| `UseObject` | Use Object | `Number` | `nil` | `0` | No |
| `XGlowSize` | Glow Size | `Number` | `nil` | `10` | No |
| `YGlowSize` | Y Glow Size | `Number` | `nil` | `10` | No |

---
