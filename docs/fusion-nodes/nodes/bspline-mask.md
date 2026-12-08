# `BSplineMask`

**Clase Lua:** `BSplineMask` · **Nombre de ejemplo:** `BSpline1`

Máscara de contorno suave definido por una `BSplinePolyline` (b-spline). A
diferencia de `PolylineMask`, el contorno se interpola con curvas suaves en vez de
segmentos y handles de bézier.

## Lo que hay que saber antes de escribir el nodo

1. La geometría va en `Polyline` / `Polyline2`, de tipo **`BSplinePolyline`** (no
   `Polyline`). Mezclar los tipos es un error silencioso: la máscara queda vacía.
2. `Center` con origen en la esquina inferior izquierda:
   `Center = { x_px / frame_w, 1 - y_px / frame_h }`.
3. Contexto de buffer obligatorio: `MaskWidth`, `MaskHeight`, `PixelAspect`,
   `UseFrameFormatSettings = 1`, `ClippingMode = None`.
4. `Solid = 1` rellena, `Solid = 0` contorno con `BorderWidth` (normalizado por el
   ancho del frame); `Size` escala el contorno completo.
5. `XRotation`/`YRotation`/`ZRotation` rotan la máscara en 3D (a diferencia de
   `RectangleMask`/`EllipseMask`, que usan `Angle`).
6. `WritePosition`/`WriteLength` permiten el «write on» del contorno.

## Ejemplo mínimo

```lua
BlobMask = BSplineMask {
    Inputs = {
        Filter = "Fast Gaussian",
        Center = { 0.5, 0.5 },
        MaskWidth = 1920,
        MaskHeight = 1080,
        PixelAspect = { 1, 1 },
        UseFrameFormatSettings = 1,
        ClippingMode = "None",
        Solid = 1,
        Size = 1,
        Polyline = Input { SourceOp = "BlobSpline", Source = "Polyline", },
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
| `Polyline` | Polyline | `BSplinePolyline` | `nil` | `BSplinePolyline` | No |
| `Polyline2` | Polyline2 | `BSplinePolyline` | `nil` | `BSplinePolyline` | No |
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

No se emite todavía: los trazados SVG de Figma/Penpot tienen curvas de bézier con
handles, que se mapean directo a `PolylineMask` + `BezierSpline`. `BSplineMask`
serviría para formas orgánicas donde conviene editar con pocos puntos de control.

## Errores comunes

- Conectar una `Polyline` normal o un `BezierSpline` a `Polyline`: el tipo exigido es
  `BSplinePolyline` y el nodo queda vacío sin avisar.
- Buscar un input `Angle`: la rotación va por `XRotation`/`YRotation`/`ZRotation`.
- Poner `Size` en píxeles: es un multiplicador del contorno (1 = tamaño original).

## Referencias

[polyline-mask.md](polyline-mask.md) · [multipoly.md](multipoly.md) ·
[shapes-and-masks.md](../shapes-and-masks.md)
