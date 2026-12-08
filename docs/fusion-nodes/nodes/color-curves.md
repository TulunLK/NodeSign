# `ColorCurves`

**Clase Lua:** `ColorCurves` · **Nombre de ejemplo:** `ColorCurves1`

Corrección con cuatro curvas spline independientes (roja, verde, azul y alfa) sobre una imagen de entrada. Nodo **serial** (`Input`), sin resolución propia.

- **Canales:** `Output` (imagen).
- **Entrada de imagen:** `Input` + `Input_LayerSelect`.
- **Máscara:** `EffectMask` + `EffectMask_LayerSelect`.
- **Sin resolución propia:** no trae `Width`, `Height` ni `UseFrameFormatSettings`.

**Ficha verificada** con el volcado completo de `Inputs` de Resolve 21 (2026-12-08).

## Lo que hay que saber antes de escribir el nodo

1. **Las curvas son objetos `LookUpTable`, no números.** `Red`, `Green`, `Blue` y `Alpha` llegan como un handle del LUT manager (`LookUpTable (0x…) [App: 'Resolve' …]`). **No se pueden definir escribiendo valores en un `.comp` de texto**: hay que crearlas en la UI de Fusion y guardar el comp, o copiar el bloque que Resolve escribe. Si necesitás una curva generada por código, `ColorCurves` no es el nodo; usá `ColorCorrector` o una macro.
2. **`Mode = 2`** y **`ColorSpace = 0`** describen cómo se interpretan las curvas (modo de edición y espacio de color). `EditRed`/`EditGreen`/`EditBlue`/`EditAlpha` (todos en 1) eligen qué curva está activa en la pestaña.
3. **`PreDividePostMultiply = 0`** aplica la misma convención de alfa que el resto de los nodos de color.
4. **Coincidencia de color (Match)**: `MatchReference` (`Number`, 0) es el interruptor, `ReferenceImage` (`Image`) la imagen de referencia, `SampleReference` (0) toma la muestra, `MatchShow` (0) dibuja el rectángulo, y `MatchCenter` (`Point`), `MatchWidth` (`Number`, 1), `MatchHeight` (`Number`, 1) y `NumberOfSamplesOnMatchCurve` (64) definen la zona y la resolución de la curva generada. `IgnoreTransparent = 1` excluye píxeles transparentes.
5. **`ReferenceNest = 1`** es un estado de UI (agrupación de la sección de referencia), no un parámetro de imagen.
6. **`ClippingMode = "None"`**: recorta al bounding box de la imagen.

## Ejemplo mínimo

```lua
ColorCurves1 = ColorCurves {
    Inputs = {
        Input = Input { SourceOp = "BrightnessContrast1", Source = "Output", },
        Mode = 2,
        ColorSpace = 0,
        PreDividePostMultiply = 0,
        IgnoreTransparent = 1,
        EditRed = 1,
        EditGreen = 1,
        EditBlue = 1,
        EditAlpha = 1,
        -- Red / Green / Blue / Alpha: objetos LookUpTable, no se pueden
        -- escribir como número; se crean desde la UI de Fusion.
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
}
```

## Uso en NodeSign

NodeSign **no** emite `ColorCurves`: el generador no necesita curvas de color y, además, las curvas no son representables como texto en el `.comp` (son handles `LookUpTable`). Queda documentado para cuando se agregue un grado de color opcional por macro de Reactor.

## Errores comunes

- Intentar `Red = { {0, 0}, {1, 1} }` o una tabla de puntos: el tipo es `LookUpTable` y Fusion descarta el nodo o la curva.
- Confundir `MatchReference` (interruptor `Number`) con `ReferenceImage` (entrada `Image`).
- Poner `Contrast`/`Gain` acá: esos viven en `BrightnessContrast` y `ColorCorrector`.

## Referencias

- [`color-corrector.md`](color-corrector.md) — corrección por rangos con números planos.
- [`brightness-contrast.md`](brightness-contrast.md) — niveles simples.
- [`../wiring-rules.md`](../wiring-rules.md) — patrón serie.
- Manual de DaVinci Resolve 21, capítulo de nodos de color.

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `Alpha` | Alpha | `LookUpTable` | `nil` | `LookUpTable` | No |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `Blank1` |  | `Number` | `nil` | `0` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank3` |  | `Number` | `nil` | `0` | No |
| `Blank4` |  | `Number` | `nil` | `0` | No |
| `Blend` | Blend | `Number` | `nil` | `1` | No |
| `Blue` | Blue | `LookUpTable` | `nil` | `LookUpTable` | No |
| `ClippingMode` | Clipping Mode | `FuID` | `nil` | `None` | No |
| `ColorSpace` | Color Space | `Number` | `nil` | `0` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `CorrectEdges` | Correct Edges | `Number` | `nil` | `0` | No |
| `EditAlpha` | Edit Alpha | `Number` | `nil` | `1` | No |
| `EditBlue` | Edit Blue | `Number` | `nil` | `1` | No |
| `EditGreen` | Edit Green | `Number` | `nil` | `1` | No |
| `EditRed` | Edit Red | `Number` | `nil` | `1` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `FitMask` | Fit Mask | `FuID` | `nil` | `Crop` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `Green` | Green | `LookUpTable` | `nil` | `LookUpTable` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `IgnoreTransparent` | Ignore Transparent | `Number` | `nil` | `1` | No |
| `Input` | Input | `Image` | `nil` | `nil` | No |
| `Input_LayerSelect` | Input Layer | `FuID` | `nil` | `:Auto` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MatchCenter` | Match Center | `Point` | `nil` | `table` | No |
| `MatchHeight` | Match Height | `Number` | `nil` | `1` | No |
| `MatchMask` | Match Mask | `Mask` | `nil` | `nil` | No |
| `MatchMask_LayerSelect` | Match Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `MatchReference` | Match | `Number` | `nil` | `0` | No |
| `MatchShow` | Show Match Rectangle | `Number` | `nil` | `0` | No |
| `MatchWidth` | Match Width | `Number` | `nil` | `1` | No |
| `MaterialID` | Material ID | `Number` | `nil` | `0` | No |
| `Mode` | Mode | `Number` | `nil` | `2` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `NumberOfSamplesOnMatchCurve` | Number of Samples | `Number` | `nil` | `64` | No |
| `ObjectID` | Object ID | `Number` | `nil` | `0` | No |
| `PreDividePostMultiply` | Pre-Divide / Post-Multiply | `Number` | `nil` | `0` | No |
| `ProcessAlpha` | Process Alpha | `Number` | `nil` | `1` | No |
| `ProcessBlue` | Process Blue | `Number` | `nil` | `1` | No |
| `ProcessGreen` | Process Green | `Number` | `nil` | `1` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table` | No |
| `ProcessRed` | Process Red | `Number` | `nil` | `1` | No |
| `ProcessWhenBlendIs00` | Process when Blend is 0.0 | `Number` | `nil` | `0` | No |
| `Red` | Red | `LookUpTable` | `nil` | `LookUpTable` | No |
| `ReferenceImage` | Reference image | `Image` | `nil` | `nil` | No |
| `ReferenceImage_LayerSelect` | Reference image Layer | `FuID` | `nil` | `:Auto` | No |
| `ReferenceNest` | Reference | `Number` | `nil` | `0` | No |
| `SampleReference` | Sample | `Number` | `nil` | `0` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `UseMaterial` | Use Material | `Number` | `nil` | `0` | No |
| `UseObject` | Use Object | `Number` | `nil` | `0` | No |
