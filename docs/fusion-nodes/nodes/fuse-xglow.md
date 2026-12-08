# `Fuse.XGlow`

**Clase Lua:** `Fuse.XGlow` · **Nombre de ejemplo:** `XGlow1`

Nodo de efecto **serial**: recibe la imagen por `Input`, la procesa y entrega el
resultado por `Output`.

* Es un **Fuse** (`Fuse.XGlow`), no un tool nativo: si no está instalado, Fusion no lo carga.
* `Iterations = 12`, `Falloff = 1`, `ThresholdLow`/`ThresholdHigh = 0`.
* `GlowMask` es una **imagen** (`Image`), no una máscara; `Mode = 1`, `Gain = 1`.
* `Gradient` es un objeto con UUID y `GradientInterpolationMethod = HLS`.
* No tiene `UseGPU` ni `ClippingMode`.

**Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
(2026-12-08).

## Lo que hay que saber antes de escribir el nodo

1. `Iterations` controla el radio efectivo del resplandor (más iteraciones, más alcance).
2. `Falloff` reparte la intensidad entre iteraciones.
3. `GlowOnly = 0` mezcla con la fuente; 1 devuelve solo el resplandor.
4. `GlowSat`/`SrcSat` permiten separar la saturación del glow y de la fuente.
5. `WrapBlur`, `MotionBlur`, `ShutterAngle`, `SampleSpread` vienen del framework de Fuse.
6. `ScriptEdit`/`ScriptReload` son botones del editor de Fuse, no parámetros artísticos.

## Ejemplo mínimo

```lua
XGlow1 = Fuse.XGlow {
    Inputs = {
        Input = Input { SourceOp = "NodoPrevio", Source = "Output", },
        -- parámetros del efecto
    },
}
```

## Uso en NodeSign

* NodeSign todavía no lo emite.

## Errores comunes

* Asumir que está instalado: verificar en Fusion antes de importar el `.comp`.
* Conectar la máscara del glow como `Mask`: acá `GlowMask` es `Image`.
* Esperar `UseGPU`: los Fuse corren donde el autor los implementó.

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
| `Blank5` |  | `Number` | `nil` | `0` | No |
| `Blend` | Blend | `Number` | `nil` | `1` | No |
| `CenterBias` | Center Bias | `Number` | `nil` | `0` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `CorrectEdges` | Correct Edges | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `Falloff` | Falloff | `Number` | `nil` | `1` | No |
| `FitMask` | Fit Mask | `FuID` | `nil` | `Crop` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `Gain` | Gain | `Number` | `nil` | `1` | No |
| `GlowMask` | Glow Mask | `Image` | `nil` | `nil` | No |
| `GlowMask_LayerSelect` | Glow Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `GlowOnly` | Glow Only | `Number` | `nil` | `0` | No |
| `GlowSat` | Glow Saturation | `Number` | `nil` | `1` | No |
| `Gradient` | Gradient | `Gradient` | `nil` | `Gradient` | No |
| `GradientInterpolationMethod` | Gradient Interpolation Method | `FuID` | `nil` | `HLS` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `Input` | Input | `Image` | `nil` | `nil` | No |
| `Input_LayerSelect` | Input Layer | `FuID` | `nil` | `:Auto` | No |
| `Iterations` | Iterations | `Number` | `nil` | `12` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `LockXY` | Lock X/Y | `Number` | `nil` | `1` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MaterialID` | Material ID | `Number` | `nil` | `0` | No |
| `Mode` | Mode | `Number` | `nil` | `1` | No |
| `MotionBlur` | Motion Blur | `Number` | `nil` | `0` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `ObjectID` | Object ID | `Number` | `nil` | `0` | No |
| `ProcessAlpha` | Process Alpha | `Number` | `nil` | `1` | No |
| `ProcessBlue` | Process Blue | `Number` | `nil` | `1` | No |
| `ProcessGreen` | Process Green | `Number` | `nil` | `1` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table77bc882f8b68` | No |
| `ProcessRed` | Process Red | `Number` | `nil` | `1` | No |
| `ProcessWhenBlendIs00` | Process when Blend is 0.0 | `Number` | `nil` | `0` | No |
| `Quality` | Quality | `Number` | `nil` | `2` | No |
| `SampleSpread` | Sample Spread | `Number` | `nil` | `1` | No |
| `ScriptEdit` | Edit | `Number` | `nil` | `0` | No |
| `ScriptReload` | Reload | `Number` | `nil` | `0` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `ShutterAngle` | Shutter Angle | `Number` | `nil` | `180` | No |
| `SrcSat` | Source Saturation | `Number` | `nil` | `1` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `ThresholdHigh` |  | `Number` | `nil` | `0` | No |
| `ThresholdLow` | Threshold | `Number` | `nil` | `0` | No |
| `UseMaterial` | Use Material | `Number` | `nil` | `0` | No |
| `UseObject` | Use Object | `Number` | `nil` | `0` | No |
| `WrapBlur` | Wrap Blur | `Number` | `nil` | `0` | No |
| `XGlowSize` | Glow Size | `Number` | `nil` | `1` | No |
| `YGlowSize` | Y Glow Size | `Number` | `nil` | `1` | No |
