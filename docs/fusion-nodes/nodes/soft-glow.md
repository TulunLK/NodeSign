# `SoftGlow`

**Clase Lua:** `SoftGlow` · **Nombre de ejemplo:** `SoftGlow1`

Nodo de efecto **serial**: recibe la imagen por `Input`, la procesa y entrega el
resultado por `Output`.

* `Gain = 2` y `Threshold = 0`: el resplandor sale de las zonas sobre el umbral.
* `XGlowSize`/`YGlowSize = 10` (píxeles) con `LockXY = 1`.
* `ColorScale = 0`, `Red`/`Green`/`Blue` + `*Scale`, `AlphaScale`.
* `GlowMask` (`Mask`); `Blend = 1`, `Filter = Fast Gaussian`, `Passes = 4`.

**Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
(2026-12-08).

## Lo que hay que saber antes de escribir el nodo

1. `Threshold` define qué luminancia genera glow; `Gain` la amplifica.
2. A diferencia de `Glow`, no tiene `ApplyMode` y el `Blend` por defecto es 1.
3. `GlowMask` limita el efecto a una zona.
4. `EffectMask` (`Mask`) enmascara el efecto; `MaskChannel = 3`, `MaskLow`/`MaskHigh`/`MaskClipBlack`/`MaskClipWhite` y `FitMask = Crop` son el contexto habitual.
5. `UseGPU = 1`.

## Ejemplo mínimo

```lua
SoftGlow1 = SoftGlow {
    Inputs = {
        Input = Input { SourceOp = "NodoPrevio", Source = "Output", },
        -- parámetros del efecto
    },
}
```

## Uso en NodeSign

* NodeSign todavía no lo emite; el kit de conversión incluye un `.setting` de `SoftGlow` como preset suelto para usarlo a mano.

## Errores comunes

* Confundir `Threshold` con `Low`/`High` de `Glow`.
* Olvidar que `Gain = 2` ya amplifica: subirlo más quema el resplandor.

## Referencias

* `docs/fusion-nodes/wiring-rules.md` (conexión serial `Input`)
* `docs/fusion-nodes/nodes/blur.md`, `glow.md`, `soft-glow.md`

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `Alpha` | Alpha | `Number` | `nil` | `1` | No |
| `AlphaScale` | Alpha Scale | `Number` | `nil` | `1` | No |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `Blank1` |  | `Number` | `nil` | `0` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank4` |  | `Number` | `nil` | `0` | No |
| `Blank6` |  | `Number` | `nil` | `0` | No |
| `Blend` | Blend | `Number` | `nil` | `1` | No |
| `BlendClone` | Blend | `Number` | `nil` | `1` | No |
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
| `Gain` | Gain | `Number` | `nil` | `2` | No |
| `GlowMask` | Glow Mask | `Mask` | `nil` | `nil` | No |
| `GlowMask_LayerSelect` | Glow Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `Green` | Green | `Number` | `nil` | `1` | No |
| `GreenScale` | Green Scale | `Number` | `nil` | `1` | No |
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
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `ObjectID` | Object ID | `Number` | `nil` | `0` | No |
| `Passes` | Num Passes | `Number` | `nil` | `4` | No |
| `ProcessAlpha` | Process Alpha | `Number` | `nil` | `1` | No |
| `ProcessBlue` | Process Blue | `Number` | `nil` | `1` | No |
| `ProcessGreen` | Process Green | `Number` | `nil` | `1` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table77bc882f40a0` | No |
| `ProcessRed` | Process Red | `Number` | `nil` | `1` | No |
| `ProcessWhenBlendIs00` | Process when Blend is 0.0 | `Number` | `nil` | `0` | No |
| `Red` | Red | `Number` | `nil` | `1` | No |
| `RedScale` | Red Scale | `Number` | `nil` | `1` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `Threshold` | Threshold | `Number` | `nil` | `0` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `UseMaterial` | Use Material | `Number` | `nil` | `0` | No |
| `UseObject` | Use Object | `Number` | `nil` | `0` | No |
| `XGlowSize` | Glow Size | `Number` | `nil` | `10` | No |
| `YGlowSize` | Y Glow Size | `Number` | `nil` | `10` | No |

---
