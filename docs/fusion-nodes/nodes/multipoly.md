# `MultiPoly`

**Clase Lua:** `MultiPoly` · **Nombre de ejemplo:** `MultiPoly1`

Contenedor de **varias** `PolylineMask` independientes en un solo nodo. Cada polígono
se controla con el prefijo `PolyMask1.*`, `PolyMask2.*`, … y se puede activar,
borrar, reordenar o combinar con los demás.

## Lo que hay que saber antes de escribir el nodo

1. Un solo `MultiPoly` reemplaza a N `PolylineMask` + N `Merge`. Es la forma limpia
   de hacer un agujero en una forma (polígono + polígono en `Subtract`) sin sumar nodos.
2. Por cada polígono `i` hay tres grupos de inputs: los de estado
   (`PolyMaskEnabled1`, `PolyMaskDelete1`, `PolyMaskReset1`, `PolyMaskName1`), los de
   geometría (`PolyMask1.Center`, `PolyMask1.Polyline`, `PolyMask1.Polyline2`,
   `PolyMask1.Size`, `PolyMask1.Angle` no existe aquí pero sí `XRotation`/`YRotation`/
   `ZRotation` a nivel global) y los de pintado (`PolyMask1.PaintMode`, `Solid`,
   `BorderWidth`, `Level`, `Invert`, `FillMethod`, `SoftEdge`, `Passes`).
3. `PolyOrder` (un `ScriptVal`) y `PolySelection` dicen el orden y qué polígono está
   seleccionado en la UI. NodeSign no los necesita si emite uno solo.
4. El contexto de buffer (`MaskWidth`, `MaskHeight`, `PixelAspect`,
   `UseFrameFormatSettings = 1`, `ClippingMode = None`) es común a todo el nodo.
5. Cada polígono puede tener su propio `PaintMode`, así que un mismo nodo puede
   sumar y restar contornos a la vez.
6. `PolyMask1.Angle` no aparece en el volcado: la rotación es de la máscara completa
   (`XRotation`/`YRotation`/`ZRotation`) o se hornea en los puntos.

## Ejemplo mínimo

```lua
DosPoligonos = MultiPoly {
    Inputs = {
        MaskWidth = 1920,
        MaskHeight = 1080,
        PixelAspect = { 1, 1 },
        UseFrameFormatSettings = 1,
        ClippingMode = "None",
        PolyMaskEnabled1 = 1,
        PolyMask1.Center = { 0.5, 0.5 },
        PolyMask1.Solid = 1,
        PolyMask1.PaintMode = "Merge",
        PolyMask1.Polyline = Input { SourceOp = "Spline1", Source = "Polyline", },
        PolyMaskEnabled2 = 1,
        PolyMask2.Center = { 0.5, 0.5 },
        PolyMask2.Solid = 1,
        PolyMask2.PaintMode = "Subtract",
        PolyMask2.Polyline = Input { SourceOp = "Spline2", Source = "Polyline", },
    },
}
```

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `AddBSpline` | Add BSpline | `Number` | `nil` | `0` | No |
| `AddPolygon` | Add Polygon | `Number` | `nil` | `0` | No |
| `Blank6` |  | `Number` | `nil` | `0` | No |
| `CenterBias` | Center Bias | `Number` | `nil` | `0` | No |
| `ClippingMode` | Clipping Mode | `FuID` | `nil` | `None` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `Depth` | Depth | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `MaskHeight` | Height | `Number` | `nil` | `1080` | No |
| `MaskWidth` | Width | `Number` | `nil` | `1920` | No |
| `MotionBlur` | Motion Blur | `Number` | `nil` | `0` | No |
| `OutputSize` | Output Size | `FuID` | `nil` | `Default` | No |
| `PixelAspect` | Pixel Aspect | `Point` | `nil` | `table` | No |
| `PolyMask1.Angle` | Polygon 1 Angle | `Number` | `nil` | `0` | No |
| `PolyMask1.BorderWidth` | Polygon 1 Border Width | `Number` | `nil` | `0` | No |
| `PolyMask1.CapStyle` | Polygon 1 Cap Style | `Number` | `nil` | `1` | No |
| `PolyMask1.Center` | Polygon 1 Center | `Point` | `nil` | `table` | No |
| `PolyMask1.Delete` | Polygon 1  | `Number` | `nil` | `0` | No |
| `PolyMask1.FillMethod` | Polygon 1 Fill Method | `Number` | `nil` | `0` | No |
| `PolyMask1.Filter` | Polygon 1 Filter | `FuID` | `nil` | `Fast Gaussian` | No |
| `PolyMask1.Invert` | Polygon 1 Invert | `Number` | `nil` | `0` | No |
| `PolyMask1.JoinStyle` | Polygon 1 Join Style | `Number` | `nil` | `1` | No |
| `PolyMask1.Level` | Polygon 1 Level | `Number` | `nil` | `1` | No |
| `PolyMask1.MiterLimit` | Polygon 1 Miter Limit | `Number` | `nil` | `10` | No |
| `PolyMask1.Nest` | Polygon 1  | `Number` | `nil` | `1` | No |
| `PolyMask1.PaintMode` | Polygon 1 Paint Mode | `FuID` | `nil` | `Merge` | No |
| `PolyMask1.Passes` | Polygon 1 Num Passes | `Number` | `nil` | `4` | No |
| `PolyMask1.Polyline` | Polygon 1 Polyline | `Polyline` | `nil` | `table` | No |
| `PolyMask1.Polyline2` | Polygon 1 Polyline2 | `Polyline` | `nil` | `table` | No |
| `PolyMask1.Reset` | Polygon 1  | `Number` | `nil` | `0` | No |
| `PolyMask1.ShapeRasterizer.CodePath` | Code Path | `Number` | `nil` | `0` | No |
| `PolyMask1.ShapeRasterizer.LogTimings` | Log Timings to Console (causes hard synchs) | `Number` | `nil` | `0` | No |
| `PolyMask1.ShapeRasterizer.Nest` | ShapeRasterizer | `Number` | `nil` | `0` | No |
| `PolyMask1.ShapeRasterizer.NumProfilingRuns` | Num Profiling Runs | `Number` | `nil` | `1` | No |
| `PolyMask1.ShapeRasterizer.ReloadKernelsFromDisk` | Reload kernels from disk | `Number` | `nil` | `0` | No |
| `PolyMask1.ShapeRasterizer.ReuseBuffers` | Reuse GPU buffers between runs | `Number` | `nil` | `0` | No |
| `PolyMask1.ShapeRasterizer.Supersampling` | CPU Supersampling | `Number` | `nil` | `32` | No |
| `PolyMask1.Size` | Polygon 1 Size | `Number` | `nil` | `1` | No |
| `PolyMask1.SoftEdge` | Polygon 1 Soft Edge | `Number` | `nil` | `0` | No |
| `PolyMask1.Solid` | Polygon 1 Solid | `Number` | `nil` | `1` | No |
| `PolyMask1.WriteLength` | Polygon 1 Length | `Number` | `nil` | `1` | No |
| `PolyMask1.WritePosition` | Polygon 1 Position | `Number` | `nil` | `0` | No |
| `PolyMaskDelete1` |  | `Number` | `nil` | `0` | No |
| `PolyMaskEnabled1` | PolyMaskEnabled1 | `Number` | `nil` | `1` | No |
| `PolyMaskName1` | Polygon 1 | `Text` | `nil` | `Polygon 1` | No |
| `PolyMaskReset1` |  | `Number` | `nil` | `0` | No |
| `PolyOrder` | Polygon Order | `ScriptVal` | `nil` | `table` | No |
| `PolySelection` | Polygon Selection | `Number` | `nil` | `1` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table` | No |
| `ProcessMode` | Process Mode | `FuID` | `nil` | `FullFrames` | No |
| `Quality` | Quality | `Number` | `nil` | `2` | No |
| `SampleSpread` | Sample Spread | `Number` | `nil` | `1` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `ShutterAngle` | Shutter Angle | `Number` | `nil` | `180` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `UseFrameFormatSettings` | Use Frame Format Settings | `Number` | `nil` | `1` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |

## Uso en NodeSign

Todavía no se emite: NodeSign usa un `PolylineMask` por capa y descarta los contornos
booleanos extra (avisa cuando el SVG tiene más de un contorno). `MultiPoly` es la vía
para soportar huecos y formas compuestas sin sumar nodos al comp.

## Errores comunes

- Escribir `PolyMask1.Polyline` sin el prefijo completo: es una clave con punto, va
  entre corchetes en Lua (`["PolyMask1.Polyline"]`) si se arma dinámicamente.
- Olvidar `PolyMaskEnabled1 = 1` y preguntarse por qué el polígono no aparece.
- Mezclar `PolyMaskDelete1`/`PolyMaskReset1` (botones de UI) con datos reales.
- Asumir que hay un input `Angle` global: la rotación es `XRotation`/`YRotation`/`ZRotation`.

## Referencias

[polyline-mask.md](polyline-mask.md) · [bspline-mask.md](bspline-mask.md) ·
[shapes-and-masks.md](../shapes-and-masks.md)
