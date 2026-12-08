# `Merge`

**Clase Lua:** `Merge` · **Nombre de ejemplo:** `Merge1`

Composición de dos imágenes: `Background` abajo, `Foreground` arriba, con
`ApplyMode` (modo de fusión) y `Blend` (opacidad del primer plano). Una pila de
N capas se arma con N−1 `Merge` encadenados, o con un solo
[MultiMerge](multi-merge.md).

- Clase Lua: `Merge`
- Canales: `Output` (imagen)
- Entradas de imagen: `Background`, `Foreground` · Máscara: `EffectMask`
- **Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
  (2026-12-08), contrastado con los comps de `~/Reactor/Deploy/Comps` y con lo
  que emite `d2f/comp.py`.

## Lo que hay que saber antes de escribir el nodo

1. **`ApplyMode` y `Operator` son dos ejes distintos.** `ApplyMode` (`FuID`,
   `Normal`) es el modo de fusión de píxeles (Normal, Add, Screen, Multiply…);
   `Operator` (`FuID`, `Over`) es el operador de composición de alfa (Over, In,
   Held Out, Atop…). Para una foto normal van `Normal` + `Over`.
2. `Background` y `Foreground` **no** son un `Input` genérico: se conectan por
   nombre, `Background = Input { SourceOp = "X", Source = "Output" }`. El nodo no
   tiene entrada `Input` como `Transform` o `Blur`.
3. `Blend` es 0..1 y multiplica la contribución del primer plano; `0.5` deja el
   Foreground a mitad. Con `Blend = 0` y `ProcessWhenBlendIs00 = 0` el nodo
   devuelve el Background sin procesar el Foreground.
4. `Gain` (Alpha Gain, `1`) escala el alfa del resultado; `MultiplyByMask` hace
   que la máscara multiplique el alfa en vez de solo recortar.
5. `ProcessRed/Green/Blue/Alpha` permiten apagar canales del resultado sin tocar
   las entradas.
6. El `EffectMask` se interpreta según `MaskChannel` (`3` = alfa), `MaskLow`/
   `MaskHigh` y `MaskClipBlack`/`MaskClipWhite`; `FitMask = Crop` y
   `ApplyMaskInverted = 0` son el caso normal.
7. `PerformDepthMerge = 0` desactiva el merge por profundidad (`Channels = 1`);
   si se activa, entran en juego `ForegroundZOffset`,
   `BackgroundSubtractiveAdditive` y `SubtractiveAdditive`.
8. `UseFrameFormatSettings` (Auto Resolution) y `Width`/`Height` vienen en `0` y
   `1×1`; los comps reales no los fijan y el tamaño del resultado lo determinan
   las entradas.

## Ejemplo mínimo

```lua
Merge1 = Merge {
    Inputs = {
        Background = Input { SourceOp = "Fondo", Source = "Output", },
        Foreground = Input { SourceOp = "Titulo", Source = "Output", },
        ApplyMode = Input { Value = FuID { "Normal" }, },
        Operator = Input { Value = FuID { "Over" }, },
        Blend = Input { Value = 1, },
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
},
```

## Uso en NodeSign

`d2f/comp.py::glass_block` cablea tres `Merge`: el primero (`Blend = 1.0`) junta
el backdrop con el primer brillo de borde, el segundo (`Blend = 0.5`) suma el
segundo brillo atenuado y el tercero compone la refracción con
`EffectMask = lente/Mask`. El resto de las capas de un diseño se emiten sueltas,
sin cables: el usuario conecta lo que necesite (ver
[wiring-rules.md](../wiring-rules.md)).

## Errores comunes

- Invertir `Background` y `Foreground`: Fusion pinta primero el Background.
- Escribir `ApplyMode = "Normal"` como string; tiene que ser
  `FuID { "Normal" }`.
- Esperar un glow poniendo solo `ApplyMode = "Screen"`: un glow de verdad es un
  `Glow` (o SoftGlow a `Screen`) antes del Merge, no el Merge solo.
- Olvidar `Operator = Over` al copiar plantillas que usan `Atop`/`In` para
  recortes y reutilizarlas como composición normal.

## Referencias

- [wiring-rules.md](../wiring-rules.md) — patrón de composición con Merge.
- [compositing-and-effects.md](../compositing-and-effects.md) — Merge, Transform, Loader, efectos.
- [background.md](background.md) · [text-plus.md](text-plus.md) · [multi-merge.md](multi-merge.md)

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `Angle` | Angle | `Number` | `nil` | `0` | No |
| `ApplyBlank1` |  | `Number` | `nil` | `0` | No |
| `ApplyBlank2` |  | `Number` | `nil` | `0` | No |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `ApplyMode` | Apply Mode | `FuID` | `nil` | `Normal` | No |
| `Background` | Background | `Image` | `nil` | `nil` | No |
| `BackgroundSubtractiveAdditive` | Background Subtractive/Additive | `Number` | `nil` | `1` | No |
| `Background_LayerSelect` | Background Layer | `FuID` | `nil` | `:Auto` | No |
| `Blank1` |  | `Number` | `nil` | `0` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank4` |  | `Number` | `nil` | `0` | No |
| `Blank5` |  | `Number` | `nil` | `0` | No |
| `Blank6` |  | `Number` | `nil` | `0` | No |
| `Blend` | Blend | `Number` | `nil` | `1` | No |
| `BlendClone` | Blend | `Number` | `nil` | `1` | No |
| `BurnIn` | Burn In | `Number` | `nil` | `0` | No |
| `Center` | Center | `Point` | `nil` | `table` | No |
| `CenterBias` | Center Bias | `Number` | `nil` | `0` | No |
| `Channels` | Depth Merge | `Number` | `nil` | `1` | No |
| `ClampCoverage` | Clamp Coverage | `Number` | `nil` | `1` | No |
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
| `Foreground` | Foreground | `Image` | `nil` | `nil` | No |
| `ForegroundZOffset` | Foreground Z Offset | `Number` | `nil` | `0` | No |
| `Foreground_LayerSelect` | Foreground Layer | `FuID` | `nil` | `:Auto` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `Gain` | Alpha Gain | `Number` | `nil` | `1` | No |
| `Height` | Height | `Number` | `nil` | `1` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `InvertTransform` | Invert Transform | `Number` | `nil` | `0` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MaterialID` | Material ID | `Number` | `nil` | `0` | No |
| `Merge` | Merge | `Number` | `nil` | `1` | No |
| `MotionBlur` | Motion Blur | `Number` | `nil` | `0` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `ObjectID` | Object ID | `Number` | `nil` | `0` | No |
| `Operator` | Operator | `FuID` | `nil` | `Over` | No |
| `PerformDepthMerge` | Enable Depth Merge | `Number` | `nil` | `0` | No |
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
| `SubtractiveAdditive` | Subtractive/Additive | `Number` | `nil` | `1` | No |
| `UseFrameFormatSettings` | Auto Resolution | `Number` | `nil` | `0` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `UseMaterial` | Use Material | `Number` | `nil` | `0` | No |
| `UseObject` | Use Object | `Number` | `nil` | `0` | No |
| `Width` | Width | `Number` | `nil` | `1` | No |
| `WindowMethod` | Window Method | `Number` | `nil` | `0` | No |
