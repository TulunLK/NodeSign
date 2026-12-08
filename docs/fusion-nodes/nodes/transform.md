# `Transform`

**Clase Lua:** `Transform` · **Nombre de ejemplo:** `Transform1`

Mueve, rota, escala, inclina y voltea una imagen ya renderizada. Es el nodo que
"coloca" una capa dentro del canvas cuando la posición no se puede hornear en el
origen (un `Loader` de EXR, un grupo, un `TextPlus` que se quiere animar aparte).

- Clase Lua: `Transform`
- Canales: `Output` (imagen)
- Entrada de imagen: `Input` (una sola) · Máscara: `EffectMask`
- **Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
  (2026-12-08)

## Lo que hay que saber antes de escribir el nodo

1. **`Transform` tiene un solo `Input`**, a diferencia de `Merge` o
   `MatteControl` que tienen `Background` y `Foreground`. La conexión es
   `Input = Input { SourceOp = "X", Source = "Output" }`.
2. `Center` es la **posición** del centro de la imagen en el canvas
   (`(0.5, 0.5)` = centro del frame); `Pivot` es el **eje** de rotación y escala,
   en coordenadas de la imagen. Confundirlos es el error más común: mover
   `Pivot` no mueve la imagen, la hace girar alrededor de otro punto.
3. `Angle` está en grados. `Size` es una escala uniforme; `XSize`/`YSize` escalan
   por eje y `UseSizeAndAspect = 1` mantiene la relación de aspecto, con `Aspect`
   (1) como multiplicador.
4. `Edges = 0` decide qué pasa fuera del canvas (`Duplicate`, `Wrap`, `Mirror`,
   `Black`, `Transparent`…). Para capas que deben desaparecer fuera del frame va
   `Transparent`/`Black` según el caso; el `0` del comp real repite el borde.
5. `FlipHoriz`/`FlipVert` (0), `FlattenTransform` (0) y `InvertTransform` (0)
   invierten el resultado o deshacen la transformación; `CenterBias` (0) y
   `ReferenceSize` (0) ajustan cómo se interpreta el centro.
6. `UseFrameFormatSettings` (Auto Resolution) viene en `0` con `Width`/`Height`
   en `1×1`: el tamaño del resultado lo determina la entrada, no el nodo.
7. Calidad: `FilterMethod = 2`, `WindowMethod = 0`, `Quality = 2`,
   `SampleSpread = 1`. `MotionBlur = 0` con `ShutterAngle = 180`.
8. `TransformNest = 1` agrupa los controles en la pestaña Transform del
   Inspector; no es un parámetro de render.

## Ejemplo mínimo

```lua
Colocar = Transform {
    Inputs = {
        Center = { 0.5, 0.5 },
        Pivot = { 0.5, 0.5 },
        Angle = 0,
        Size = 1,
        XSize = 1,
        YSize = 1,
        UseSizeAndAspect = 1,
        Aspect = 1,
        Edges = 0,
        FilterMethod = 2,
        Quality = 2,
        UseFrameFormatSettings = 0,
        Width = 1,
        Height = 1,
    },
}
Colocar.Input = Input { SourceOp = "Capa", Source = "Output" }
```

## Uso en NodeSign

NodeSign **no** emite `Transform`. Las capas raster salen ya posicionadas en su
EXR de frame completo (ver `full_frame_exr` en `d2f/comp.py`), así que no hace
falta moverlas; las formas y textos usan `Center` propio. Sería el nodo natural
para animar una capa sobre el canvas sin recortarla.

## Errores comunes

- Cambiar `Pivot` esperando mover la imagen (mueve el eje de rotación).
- Conectar dos entradas: solo existe `Input` (+ `EffectMask`).
- Dejar `UseFrameFormatSettings = 1` con `Width`/`Height` en `1`: el resultado se
  resuelve contra el formato del comp, que al importar un `.comp` suelto puede
  ser 1:1 y deformar la capa.
- `Edges = 0` con una imagen que sale del cuadro: el borde se repite y se ve un
  smear; usar un modo de borde transparente.

## Referencias

- [../wiring-rules.md](../wiring-rules.md) — patrón de serie con `Input`.
- [merge.md](merge.md) — composición después de transformar.
- [../compositing-and-effects.md](../compositing-and-effects.md) — cadena del
  vidrio, donde el `Transform` no se usa.

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `Angle` | Angle | `Number` | `nil` | `0` | No |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `Aspect` | Aspect | `Number` | `nil` | `1` | No |
| `Blank1` |  | `Number` | `nil` | `0` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank4` |  | `Number` | `nil` | `0` | No |
| `Blank5` |  | `Number` | `nil` | `0` | No |
| `Blank6` |  | `Number` | `nil` | `0` | No |
| `Blend` | Blend | `Number` | `nil` | `1` | No |
| `Center` | Center | `Point` | `nil` | `table` | No |
| `CenterBias` | Center Bias | `Number` | `nil` | `0` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `CorrectEdges` | Correct Edges | `Number` | `nil` | `0` | No |
| `Edges` | Edges | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `FilterMethod` | Filter Method | `Number` | `nil` | `2` | No |
| `FitMask` | Fit Mask | `FuID` | `nil` | `Crop` | No |
| `FlattenTransform` | Flatten Transform | `Number` | `nil` | `0` | No |
| `FlipHoriz` | Flip Horizontal | `Number` | `nil` | `0` | No |
| `FlipVert` | Flip Vertical | `Number` | `nil` | `0` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `Height` | Height | `Number` | `nil` | `1` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `Input` | Input | `Image` | `nil` | `nil` | No |
| `Input_LayerSelect` | Input Layer | `FuID` | `nil` | `:Auto` | No |
| `InvertTransform` | Invert Transform | `Number` | `nil` | `0` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MaterialID` | Material ID | `Number` | `nil` | `0` | No |
| `MotionBlur` | Motion Blur | `Number` | `nil` | `0` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `ObjectID` | Object ID | `Number` | `nil` | `0` | No |
| `Pivot` | Pivot | `Point` | `nil` | `table` | No |
| `ProcessAlpha` | Process Alpha | `Number` | `nil` | `1` | No |
| `ProcessBlue` | Process Blue | `Number` | `nil` | `1` | No |
| `ProcessGreen` | Process Green | `Number` | `nil` | `1` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table` | No |
| `ProcessRed` | Process Red | `Number` | `nil` | `1` | No |
| `ProcessWhenBlendIs00` | Process when Blend is 0.0 | `Number` | `nil` | `0` | No |
| `Quality` | Quality | `Number` | `nil` | `2` | No |
| `ReferenceSize` | Reference Size | `Number` | `nil` | `0` | No |
| `SampleSpread` | Sample Spread | `Number` | `nil` | `1` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `ShutterAngle` | Shutter Angle | `Number` | `nil` | `180` | No |
| `Size` | Size | `Number` | `nil` | `1` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `TransformNest` | Transform | `Number` | `nil` | `1` | No |
| `UseFrameFormatSettings` | Auto Resolution | `Number` | `nil` | `0` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `UseMaterial` | Use Material | `Number` | `nil` | `0` | No |
| `UseObject` | Use Object | `Number` | `nil` | `0` | No |
| `UseSizeAndAspect` | Use Size and Aspect | `Number` | `nil` | `1` | No |
| `Width` | Width | `Number` | `nil` | `1` | No |
| `WindowMethod` | Window Method | `Number` | `nil` | `0` | No |
| `XSize` | X Size | `Number` | `nil` | `1` | No |
| `YSize` | Y Size | `Number` | `nil` | `1` | No |
