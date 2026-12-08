# `MultiMerge`

**Clase Lua:** `MultiMerge` · **Nombre de ejemplo:** `MultiMerge1`

Composición de varias capas en un solo nodo: `Background` abajo y hasta seis
capas numeradas (`Layer1`…`Layer6`) con sus propios `ApplyMode`, `Operator`,
`Blend`, `Center`, `Size` y `Angle`. Evita cadenas de N−1 [Merge](merge.md).

- Clase Lua: `MultiMerge`
- Canales: `Output` (imagen)
- Entradas de imagen: `Background` + `Layer1.Foreground`… · Máscara: `EffectMask`
- **Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
  (2026-12-08). NodeSign todavía no lo emite: usa un `Merge` por par de capas.

## Lo que hay que saber antes de escribir el nodo

1. Cada capa es un grupo `LayerN.*` con **sus propios** `ApplyMode`, `Operator`,
   `Blend`, `Center`, `Size`, `Angle`, `Gain`, `FlipHoriz`/`FlipVert`,
   `Edges`, `FilterMethod` y `WindowMethod`. No hay `ApplyMode` global.
2. La entrada de imagen de cada capa es `LayerN.Foreground` (etiquetada «Layer
   N»), no un `Input` genérico; el fondo es `Background`.
3. El estado de la capa vive **fuera** del grupo: `LayerEnabled1`,
   `LayerName1` (texto, default `Layer 1`), `LayerDelete1`, `LayerReset1`,
   `LayerSelection` y `LayerOrder` (`ScriptVal`, el orden real de la pila).
   `LayerN.Delete` y `LayerN.Reset` del grupo son los botones de la fila;
   `LayerN.Nest` y `LayersNest` colapsan la pestaña.
4. `LayerOrder` es el que manda el orden de dibujo: reordenar las filas del
   inspector reescribe ese `ScriptVal`, no los números de capa.
5. `EffectMask`, `MaskChannel` (`3`), `MaskLow`/`MaskHigh`, `FitMask = Crop` y
   `ProcessWhenBlendIs00` funcionan igual que en `Merge`.
6. A diferencia de `Merge` y `Transform`, el volcado **no** expone
   `UseFrameFormatSettings`, `Width`, `Height`, `Angle` ni `Center` globales:
   el tamaño del resultado sale del Background y de cada capa.
7. `ProcessRed/Green/Blue/Alpha`, `UseGPU`, `UseMaterial`/`UseObject` y
   `MaterialID`/`ObjectID` aplican al nodo entero, no por capa.

## Ejemplo mínimo

```lua
MultiMerge1 = MultiMerge {
    Inputs = {
        Background = Input { SourceOp = "Fondo", Source = "Output", },
        ["Layer1.Foreground"] = Input { SourceOp = "Panel", Source = "Output", },
        Layer1 = Input { Value = 1, },          -- Enable de la capa 1
        LayerEnabled1 = Input { Value = 1, },
        LayerName1 = Input { Value = "Panel", },
        ["Layer1.ApplyMode"] = Input { Value = FuID { "Normal" }, },
        ["Layer1.Operator"] = Input { Value = FuID { "Over" }, },
        ["Layer1.Blend"] = Input { Value = 1, },
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
},
```

## Uso en NodeSign

No se emite todavía. `glass_block` sigue usando tres `Merge` explícitos porque
la cadena de vidrio necesita un `EffectMask` distinto por Merge. Un `MultiMerge`
sería el reemplazo natural de la pila de capas sueltas cuando se quiera entregar
el diseño ya compuesto.

## Errores comunes

- Escribir `Layer1.Foreground = ...` sin `["..."]`: el punto rompe el nombre y
  Lua lo interpreta como acceso a tabla.
- Suponer que `Layer1` solo es el enable: en el volcado conviven `Layer1`
  (checkbox de la fila) y `LayerEnabled1` (estado real usado por el nodo).
- Ordenar las capas cambiando los números `N` en vez de `LayerOrder`.
- Esperar un `ApplyMode` global para atenuar todo: hay que ir capa por capa.

## Referencias

- [merge.md](merge.md) — composición de dos capas con `EffectMask`.
- [wiring-rules.md](../wiring-rules.md) — patrón de composición.
- [compositing-and-effects.md](../compositing-and-effects.md).

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `Background` | Background | `Image` | `nil` | `nil` | No |
| `Background_LayerSelect` | Background Layer | `FuID` | `nil` | `:Auto` | No |
| `Blank1` |  | `Number` | `nil` | `0` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank4` |  | `Number` | `nil` | `0` | No |
| `Blank5` |  | `Number` | `nil` | `0` | No |
| `Blank6` |  | `Number` | `nil` | `0` | No |
| `Blend` | Blend | `Number` | `nil` | `1` | No |
| `CenterBias` | Center Bias | `Number` | `nil` | `0` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `CorrectEdges` | Correct Edges | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `FitMask` | Fit Mask | `FuID` | `nil` | `Crop` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `Layer1.Angle` | Layer 1 Angle | `Number` | `nil` | `0` | No |
| `Layer1.ApplyBlank1` |  | `Number` | `nil` | `0` | No |
| `Layer1.ApplyBlank2` |  | `Number` | `nil` | `0` | No |
| `Layer1.ApplyMode` | Layer 1 Apply Mode | `FuID` | `nil` | `Normal` | No |
| `Layer1.Blend` | Layer 1 Blend | `Number` | `nil` | `1` | No |
| `Layer1.BurnIn` | Layer 1 Burn In | `Number` | `nil` | `0` | No |
| `Layer1.Center` | Layer 1 Center | `Point` | `nil` | `table` | No |
| `Layer1.ClampCoverage` | Layer 1 Clamp Coverage | `Number` | `nil` | `1` | No |
| `Layer1.Delete` | Layer 1  | `Number` | `nil` | `0` | No |
| `Layer1.Edges` | Layer 1 Edges | `Number` | `nil` | `0` | No |
| `Layer1.FilterMethod` | Layer 1 Filter Method | `Number` | `nil` | `2` | No |
| `Layer1.FlipHoriz` | Layer 1 Flip Horizontal | `Number` | `nil` | `0` | No |
| `Layer1.FlipVert` | Layer 1 Flip Vertical | `Number` | `nil` | `0` | No |
| `Layer1.Foreground` | Layer 1 | `Image` | `nil` | `nil` | No |
| `Layer1.Foreground_LayerSelect` | Layer | `FuID` | `nil` | `:Auto` | No |
| `Layer1.Gain` | Layer 1 Alpha Gain | `Number` | `nil` | `1` | No |
| `Layer1.InvertTransform` | Layer 1 Invert Transform | `Number` | `nil` | `0` | No |
| `Layer1.Nest` | Layer 1  | `Number` | `nil` | `1` | No |
| `Layer1.Operator` | Layer 1 Operator | `FuID` | `nil` | `Over` | No |
| `Layer1.Reset` | Layer 1  | `Number` | `nil` | `0` | No |
| `Layer1.Size` | Layer 1 Size | `Number` | `nil` | `1` | No |
| `Layer1.SubtractiveAdditive` | Layer 1 Subtractive/Additive | `Number` | `nil` | `1` | No |
| `Layer1.WindowMethod` | Layer 1 Window Method | `Number` | `nil` | `0` | No |
| `LayerDelete1` |  | `Number` | `nil` | `0` | No |
| `LayerEnabled1` | LayerEnabled1 | `Number` | `nil` | `1` | No |
| `LayerName1` | Layer 1 | `Text` | `nil` | `Layer 1` | No |
| `LayerOrder` | Layer Order | `ScriptVal` | `nil` | `nil` | No |
| `LayerReset1` |  | `Number` | `nil` | `0` | No |
| `LayerSelection` | Layer Selection | `Number` | `nil` | `0` | No |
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
| `ProcessAlpha` | Process Alpha | `Number` | `nil` | `1` | No |
| `ProcessBlue` | Process Blue | `Number` | `nil` | `1` | No |
| `ProcessGreen` | Process Green | `Number` | `nil` | `1` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table` | No |
| `ProcessRed` | Process Red | `Number` | `nil` | `1` | No |
| `ProcessWhenBlendIs00` | Process when Blend is 0.0 | `Number` | `nil` | `0` | No |
| `Quality` | Quality | `Number` | `nil` | `2` | No |
| `SampleSpread` | Sample Spread | `Number` | `nil` | `1` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `ShutterAngle` | Shutter Angle | `Number` | `nil` | `180` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `UseMaterial` | Use Material | `Number` | `nil` | `0` | No |
| `UseObject` | Use Object | `Number` | `nil` | `0` | No |
