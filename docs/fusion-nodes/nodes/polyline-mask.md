# `PolylineMask`

**Clase Lua:** `PolylineMask` · **Nombre de ejemplo:** `Polygon1` (así lo nombra Resolve)

Máscara de contorno definido por una `Polyline` de vértices (con handles de bézier).
NodeSign la usa para triángulos, polígonos, estrellas y trazados SVG.

## Lo que hay que saber antes de escribir el nodo

1. La geometría va en `Polyline`, un objeto `Polyline` que llega por conexión
   (`SourceOp` de un `BezierSpline`) o inline en `Inputs`. Hay también `Polyline2`
   (segundo contorno / hueco).
2. Los puntos se miden **relativos al `Center`** de la máscara, no en 0..1 del frame.
   NodeSign centra por centroide y usa `Center = { 0.5, 0.5 }`.
3. El contexto de buffer es obligatorio: `MaskWidth`, `MaskHeight`,
   `PixelAspect`, `UseFrameFormatSettings = 1` y `ClippingMode = None`.
4. `Solid = 1` rellena el polígono; `Solid = 0` dibuja el contorno con
   `BorderWidth` (normalizado por el ancho del frame).
5. `PaintMode` decide cómo se combina con lo que ya había (`Merge` por defecto);
   `Invert`, `Level` y `Passes` ajustan el resultado.
6. `WritePosition` / `WriteLength` recortan el trazado (efecto «write on»).
7. **No existe** `PolygonMask`: Fusion rechaza `PolygonMask` con «Unknown tool».
   La clase correcta es `PolylineMask`.

## Ejemplo mínimo

```lua
TrianguloMask = PolylineMask {
    Inputs = {
        Filter = "Fast Gaussian",
        Center = { 0.5, 0.5 },
        MaskWidth = 1920,
        MaskHeight = 1080,
        PixelAspect = { 1, 1 },
        UseFrameFormatSettings = 1,
        ClippingMode = "None",
        Solid = 1,
        Polyline = Input { SourceOp = "TrianguloSpline", Source = "Polyline", },
    },
}
```

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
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
| `FillMethod` | Fill Method | `Number` | `nil` | `0` | No |
| `Filter` | Filter | `FuID` | `nil` | `Fast Gaussian` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `Invert` | Invert | `Number` | `nil` | `0` | No |
| `JoinStyle` | Join Style | `Number` | `nil` | `1` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `Level` | Level | `Number` | `nil` | `1` | No |
| `MaskHeight` | Height | `Number` | `nil` | `1080` | No |
| `MaskSeparator` |  | `Number` | `nil` | `0` | No |
| `MaskWidth` | Width | `Number` | `nil` | `1920` | No |
| `MiterLimit` | Miter Limit | `Number` | `nil` | `10` | No |
| `MotionBlur` | Motion Blur | `Number` | `nil` | `0` | No |
| `OutputSize` | Output Size | `FuID` | `nil` | `Default` | No |
| `PaintMode` | Paint Mode | `FuID` | `nil` | `Merge` | No |
| `Passes` | Num Passes | `Number` | `nil` | `4` | No |
| `PixelAspect` | Pixel Aspect | `Point` | `nil` | `table` | No |
| `Polyline` | Polyline | `Polyline` | `nil` | `table` | No |
| `Polyline2` | Polyline2 | `Polyline` | `nil` | `table` | No |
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
| `Size` | Size | `Number` | `nil` | `1` | No |
| `SoftEdge` | Soft Edge | `Number` | `nil` | `0` | No |
| `Solid` | Solid | `Number` | `nil` | `1` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `UseFrameFormatSettings` | Use Frame Format Settings | `Number` | `nil` | `1` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `WriteLength` | Length | `Number` | `nil` | `1` | No |
| `WritePosition` | Position | `Number` | `nil` | `0` | No |
| `XRotation` | X Rotation | `Number` | `nil` | `0` | No |
| `YRotation` | Y Rotation | `Number` | `nil` | `0` | No |
| `ZRotation` | Z Rotation | `Number` | `nil` | `0` | No |

## Uso en NodeSign

`comp.polygon_shape_block()` emite `PolylineMask` + un `BezierSpline` por contorno,
con `Center = { 0.5, 0.5 }` y los puntos recentrados por centroide. Si hay trazo,
duplica el par como `<capa>StrokeMask` con `Solid = 0` y `BorderWidth`.

## Errores comunes

- Emitir `PolygonMask`: no existe, Fusion responde «Unknown tool».
- Poner puntos en 0..1 del frame en vez de relativos al `Center`.
- Olvidar `Closed = true` en la `BezierSpline` y la forma sale como línea.
- Conectar la spline al puerto equivocado: la salida se llama `Polyline`, no `Output`.

## Referencias

[shapes-and-masks.md](../shapes-and-masks.md) · [multipoly.md](multipoly.md) ·
[bspline-mask.md](bspline-mask.md) · [wiring-rules.md](../wiring-rules.md)
