# `EllipseMask`

**Clase Lua:** `EllipseMask` · **Nombre de ejemplo:** `Ellipse1`

Máscara circular o elíptica. NodeSign la usa para círculos, elipses y la lente
redonda del vidrio.

## Lo que hay que saber antes de escribir el nodo

1. **`EllipseMask` mide AMBOS ejes contra el ancho del frame**: `Width = w_px / frame_w`
   y `Height = h_px / frame_w`. Un círculo de 311×311 en 1920×1080 emite
   `0.161979` en los dos ejes. Si `Height` se normalizara contra el alto (`311/1080`)
   el resultado se ve como óvalo vertical, porque Fusion lo multiplica por el ancho.
2. `RectangleMask`, en cambio, mide `Height` contra el alto del frame. Las dos clases
   de máscara **no** comparten base de normalización.
3. `Center` usa origen en la esquina inferior izquierda:
   `Center = { x_px / frame_w, 1 - y_px / frame_h }`.
4. Necesita el contexto de buffer: `MaskWidth`, `MaskHeight`, `PixelAspect = { 1, 1 }`,
   `UseFrameFormatSettings = 1` y `ClippingMode = None`.
5. `Solid = 1` rellena; `Solid = 0` dibuja el contorno con `BorderWidth`
   (normalizado por el ancho del frame). `Angle` rota la elipse.
6. No tiene `CornerRadius`: para esquinas redondeadas va `RectangleMask`.

## Ejemplo mínimo

```lua
CirculoMask = EllipseMask {
    Inputs = {
        Filter = "Fast Gaussian",
        Center = { 0.5, 0.5 },
        Width = 0.161979,          -- 311 / 1920
        Height = 0.161979,         -- 311 / 1920  (¡también contra el ancho!)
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

`comp.shape_block()` detecta `ELLIPSE`/`CIRCLE` y emite `EllipseMask` con
`Height = h_px / frame_w`; `comp.glass_block()` hace lo mismo para la lente redonda.
El fix del óvalo vertical (`d3e0543`) salió de esta regla.

## Errores comunes

- Normalizar `Height` contra el alto del frame: es el bug que produjo el óvalo
  vertical de 553 px en un círculo de 313 px.
- Copiar la fórmula de `RectangleMask` a `EllipseMask`: no comparten base.
- Poner `CornerRadius`: no existe en esta clase.
- Omitir `MaskWidth`/`MaskHeight`: la máscara asume un buffer cuadrado.

## Referencias

[shapes-and-masks.md](../shapes-and-masks.md) · [rectangle-mask.md](rectangle-mask.md) ·
[background.md](background.md) · [wiring-rules.md](../wiring-rules.md)
