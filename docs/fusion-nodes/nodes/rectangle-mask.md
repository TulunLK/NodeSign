# `RectangleMask`

**Clase Lua:** `RectangleMask` · **Nombre de ejemplo:** `Rectangle1`

Máscara rectangular con esquinas redondeadas. Genera una máscara (`Mask`) que se
conecta a `EffectMask` de otra herramienta. NodeSign la usa para rectángulos,
cuadrados y el panel de vidrio.

## Lo que hay que saber antes de escribir el nodo

1. `Center` es un `Point` normalizado con origen en la esquina **inferior izquierda**:
   `Center = { x_px / frame_w, 1 - y_px / frame_h }`.
2. `Width` se mide contra el ancho del frame y `Height` contra el **alto**:
   `Width = w_px / frame_w`, `Height = h_px / frame_h`. (No es el caso de
   `EllipseMask`, que mide ambos contra el ancho — ver [ellipse-mask.md](ellipse-mask.md).)
3. `CornerRadius` es una fracción del **lado menor** de la máscara, no píxeles.
4. `MaskWidth` / `MaskHeight` + `PixelAspect` + `UseFrameFormatSettings = 1` +
   `ClippingMode = None` describen el buffer de la máscara. Sin ellos la máscara no
   sabe a qué resolución se está midiendo.
5. `Solid = 1` rellena la máscara; `Solid = 0` dibuja solo el contorno con
   `BorderWidth`. Ese es el truco de NodeSign para el borde de una forma: una copia
   de la máscara con `Solid = 0` y `BorderWidth = stroke_px / frame_w`.
6. `Angle` es la rotación de la máscara; Fusion mide al revés que Figma
   (`Angle = -rotation`).

## Ejemplo mínimo

```lua
RellenoMask = RectangleMask {
    Inputs = {
        Filter = "Fast Gaussian",
        Center = { 0.5, 0.5 },
        Width = 0.161979,          -- 311 / 1920
        Height = 0.287963,         -- 311 / 1080
        CornerRadius = 0,
        Angle = 0,
        MaskWidth = 1920,
        MaskHeight = 1080,
        PixelAspect = { 1, 1 },
        UseFrameFormatSettings = 1,
        ClippingMode = "None",
        Solid = 1,
    },
}
```

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `Angle` | Angle | `Number` | `nil` | `0` | No |
| `Blank6` |  | `Number` | `nil` | `0` | No |
| `BorderWidth` | Border Width | `Number` | `nil` | `0` | No |
| `CapStyle` | Cap Style | `Number` | `nil` | `1` | No |
| `Center` | Center | `Point` | `nil` | `table` | No |
| `CenterBias` | Center Bias | `Number` | `nil` | `0` | No |
| `ClippingMode` | Clipping Mode | `FuID` | `nil` | `None` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `CornerRadius` | Corner Radius | `Number` | `nil` | `0` | No |
| `Depth` | Depth | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `Filter` | Filter | `FuID` | `nil` | `Fast Gaussian` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `Height` | Height | `Number` | `nil` | `0.5` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `Invert` | Invert | `Number` | `nil` | `0` | No |
| `JoinStyle` | Join Style | `Number` | `nil` | `2` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `Level` | Level | `Number` | `nil` | `1` | No |
| `MaskHeight` | Height | `Number` | `nil` | `1080` | No |
| `MaskSeparator` |  | `Number` | `nil` | `0` | No |
| `MaskWidth` | Width | `Number` | `nil` | `1920` | No |
| `MotionBlur` | Motion Blur | `Number` | `nil` | `0` | No |
| `OutputSize` | Output Size | `FuID` | `nil` | `Default` | No |
| `PaintMode` | Paint Mode | `FuID` | `nil` | `Merge` | No |
| `Passes` | Num Passes | `Number` | `nil` | `4` | No |
| `PixelAspect` | Pixel Aspect | `Point` | `nil` | `table` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table` | No |
| `ProcessMode` | Process Mode | `FuID` | `nil` | `FullFrames` | No |
| `Quality` | Quality | `Number` | `nil` | `2` | No |
| `SampleSpread` | Sample Spread | `Number` | `nil` | `1` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `ShapeRasterizer.CodePath` | Code Path | `Number` | `nil` | `0` | No |
| `ShapeRasterizer.LogTimings` | Log Timings to Console (causes hard synchs) | `Number` | `nil` | `0` | No |
| `ShapeRasterizer.Nest` | ShapeRasterizer | `Number` | `nil` | `0` | No |
| `ShapeRasterizer.NumProfilingRuns` | Num Profiling Runs | `Number` | `nil` | `1` | No |
| `ShapeRasterizer.ReloadKernelsFromDisk` | Reload kernels from disk | `Number` | `nil` | `0` | No |
| `ShapeRasterizer.ReuseBuffers` | Reuse GPU buffers between runs | `Number` | `nil` | `0` | No |
| `ShapeRasterizer.Supersampling` | CPU Supersampling | `Number` | `nil` | `32` | No |
| `ShowViewControls` | Show View Controls | `Number` | `nil` | `1` | No |
| `ShutterAngle` | Shutter Angle | `Number` | `nil` | `180` | No |
| `SoftEdge` | Soft Edge | `Number` | `nil` | `0` | No |
| `Solid` | Solid | `Number` | `nil` | `1` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `UseFrameFormatSettings` | Use Frame Format Settings | `Number` | `nil` | `1` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `Width` | Width | `Number` | `nil` | `0.5` | No |
| `WriteLength` | Length | `Number` | `nil` | `1` | No |
| `WritePosition` | Position | `Number` | `nil` | `0` | No |

## Uso en NodeSign

`comp.shape_block()` emite un `RectangleMask` por capa rectangular y, si la capa
tiene trazo, un segundo `<capa>StrokeMask` con la misma geometría pero
`Solid = 0` y `BorderWidth = stroke_px / frame_w`. `comp.glass_block()` usa la misma
clase para la lente del vidrio con `CornerRadius` erodado.

## Errores comunes

- Normalizar `Height` contra el ancho: en rectángulos el alto se mide contra el
  **alto** del frame (al revés que `EllipseMask`) y el resultado sale estirado.
- Poner `CornerRadius` en píxeles: es fracción del lado menor.
- Omitir `MaskWidth`/`MaskHeight`: la máscara asume el formato del comp, que al
  importar un `.comp` suelto es 1:1.
- Usar `BorderWidth` en píxeles: también se normaliza por el ancho del frame.

## Referencias

[shapes-and-masks.md](../shapes-and-masks.md) · [ellipse-mask.md](ellipse-mask.md) ·
[background.md](background.md) · [wiring-rules.md](../wiring-rules.md)
