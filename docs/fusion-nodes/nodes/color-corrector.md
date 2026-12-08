# `ColorCorrector`

**Clase Lua:** `ColorCorrector` · **Nombre de ejemplo:** `ColorCorrector1`

El corrector de color completo de Fusion: cuatro rangos tonales (Master, Shadows, Midtones, Highlights) por cuatro canales (RGB, Red, Green, Blue), más ruedas de color, supresión de un color, histogramas y *color ranges*. Nodo **serial** (`Input`), sin resolución propia.

- **Canales:** `Output` (imagen).
- **Entrada de imagen:** `Input` + `Input_LayerSelect`.
- **Máscara:** `EffectMask` + `EffectMask_LayerSelect`.
- **Sin resolución propia:** no trae `Width`, `Height` ni `UseFrameFormatSettings`.

**Ficha verificada** con el volcado completo de `Inputs` de Resolve 21 (2026-12-08).

## Lo que hay que saber antes de escribir el nodo

1. **La corrección principal son 160 entradas regulares**: 4 rangos (`Master`, `Shadows`, `MidTones`, `Highlights`) × 4 canales (`RGB`, `Red`, `Green`, `Blue`) × 10 parámetros. El nombre es concatenación directa, p. ej. `MasterRGBGain`, `ShadowsBlueLift`, `HighlightsRedOutputHigh`.
2. **Cada juego de 10 tiene los mismos defaults neutros**: `Brightness = 0`, `Contrast = 1`, `Gain = 1`, `Gamma = 1`, `High = 1`, `Lift = 0`, `Low = 0`, `Mid = 1`, `OutputHigh = 1`, `OutputLow = 0`. Son números planos: este nodo **sí** se puede emitir desde un `.comp`.
3. **`LockRedGreenBlue = 1`** hace que tocar `RGB` arrastre R/G/B en la UI; el `.comp` guarda los cuatro valores igual, así que el lock no afecta al render.
4. **Ruedas de color y saturación por rango**: `WheelHue1..4` (0), `WheelSaturation1..4` (1), `WheelTintAngle1..4` (0), `WheelTintLength1..4` (0) y `WheelRangeDummy1..4` (0..3, solo etiqueta de UI). En paralelo: `Hue1..4` (0), `Saturation1..4` (1) y `SuppressionAngle1..4` (0).
5. **Límites de color por rango**: `Red1..4`, `Green1..4`, `Blue1..4`, `Cyan1..4`, `Magenta1..4`, `Yellow1..4`, todos en 1. `Gap1..4` (0) son separadores de UI, no parámetros de imagen.
6. **`CorrectionRange` (0) / `RangesRange` (0) / `RangesChannel` (0) / `Channel` (0)** eligen qué rango y canal se ven en la pestaña; no cambian el render, que aplica los 4 rangos.
7. **`ColorRanges` es un objeto `ColorCurves`** (tipo `ColorCurves`), igual que las curvas de `ColorCurves`: no se puede escribir como número. Los cuatro histogramas (`Histogram`, `HistogramCurve`, `HistogramOutput`, `HistogramReference`) son objetos `Histogram` del scope; `HistogramProxyScale = 3`, `HistogramType = 0`, `HistogramIgnoreTransparent = 1`.
8. **Botones/estados de UI** que conviene dejar en 0 al emitir: `ResetAllColorChanges`, `ResetAllHistogramChanges`, `ResetAllLevels`, `ResetAllSuppression`, `PresetSimpleRanges`, `PresetSmoothRanges`, `SmoothOutCorrectionCurve`, `ReleaseMatch`, `SnapshotMatch`, `RenderOutputRange`, `Menu`.
9. **`TintMode = 2`, `Precision = 2`, `ProcessOrder = 1`** son los ajustes de calidad/orden por defecto; `PreDividePostMultiply = 0` y `ClippingMode = "None"` completan el comportamiento estándar de los nodos de color.

## Ejemplo mínimo

```lua
ColorCorrector1 = ColorCorrector {
    Inputs = {
        Input = Input { SourceOp = "Text1", Source = "Output", },
        MasterRGBBrightness = 0.0,
        MasterRGBContrast = 1.0,
        MasterRGBGain = 1.0,
        MasterRGBGamma = 1.0,
        MasterRGBHigh = 1.0,
        MasterRGBLift = 0.0,
        MasterRGBLow = 0.0,
        MasterRGBMid = 1.0,
        MasterRGBOutputHigh = 1.0,
        MasterRGBOutputLow = 0.0,
        Saturation1 = 1.0,
        WheelSaturation1 = 1.0,
        LockRedGreenBlue = 1,
        TintMode = 2,
        Precision = 2,
        ProcessOrder = 1,
        ClippingMode = FuID { "None" },
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
}
```

## Uso en NodeSign

NodeSign **no** emite `ColorCorrector`. Los únicos efectos que genera hoy son `Blur`, `Glow`, `Displace`, `SoftGlow` y `DropShadow` (más macros de Reactor vía `--effect`). Si en algún momento se agrega un grado de color a las capas, `ColorCorrector` es el candidato correcto porque todos sus parámetros son números planos (a diferencia de `ColorCurves` y `ColorRanges`).

## Errores comunes

- Buscar `Contrast` en `RGB` sin prefijo de rango: el nombre completo es `MasterRGBContrast`; `RGBContrast` no existe.
- Confundir `MidTones` (con T mayúscula) con `Midtones`: la clave real es `MidTones…`.
- Escribir `ColorRanges` o `Histogram` como tabla: son objetos de Resolve.
- Cambiar `CorrectionRange`/`RangesRange` esperando ver el efecto en el render: solo mueven la vista de la UI.

## Referencias

- [`color-curves.md`](color-curves.md) — curvas spline (objetos `LookUpTable`).
- [`brightness-contrast.md`](brightness-contrast.md) — niveles simples por canal.
- [`../wiring-rules.md`](../wiring-rules.md) — patrón serie.
- Manual de DaVinci Resolve 21, capítulo de nodos de color.

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `Blank1` |  | `Number` | `nil` | `0` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank3` |  | `Number` | `nil` | `0` | No |
| `Blank4` |  | `Number` | `nil` | `0` | No |
| `Blend` | Blend | `Number` | `nil` | `1` | No |
| `Blue1` | Blue | `Number` | `nil` | `1` | No |
| `Blue2` | Blue | `Number` | `nil` | `1` | No |
| `Blue3` | Blue | `Number` | `nil` | `1` | No |
| `Blue4` | Blue | `Number` | `nil` | `1` | No |
| `Channel` | Channel | `Number` | `nil` | `0` | No |
| `ClippingMode` | Clipping Mode | `FuID` | `nil` | `None` | No |
| `ColorRanges` | Color Ranges | `ColorCurves` | `nil` | `ColorCurves` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `CorrectEdges` | Correct Edges | `Number` | `nil` | `0` | No |
| `CorrectionRange` | Range | `Number` | `nil` | `0` | No |
| `Cyan1` | Cyan | `Number` | `nil` | `1` | No |
| `Cyan2` | Cyan | `Number` | `nil` | `1` | No |
| `Cyan3` | Cyan | `Number` | `nil` | `1` | No |
| `Cyan4` | Cyan | `Number` | `nil` | `1` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `EqualizeBlue` | Match Blue | `Number` | `nil` | `1` | No |
| `EqualizeGreen` | Match Green | `Number` | `nil` | `1` | No |
| `EqualizeLuminance` | Match Luminance | `Number` | `nil` | `0` | No |
| `EqualizeRed` | Match R/G/B | `Number` | `nil` | `1` | No |
| `FitMask` | Fit Mask | `FuID` | `nil` | `Crop` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `Gap1` |  | `Number` | `nil` | `0` | No |
| `Gap2` |  | `Number` | `nil` | `0` | No |
| `Gap3` |  | `Number` | `nil` | `0` | No |
| `Gap4` |  | `Number` | `nil` | `0` | No |
| `Green1` | Green | `Number` | `nil` | `1` | No |
| `Green2` | Green | `Number` | `nil` | `1` | No |
| `Green3` | Green | `Number` | `nil` | `1` | No |
| `Green4` | Green | `Number` | `nil` | `1` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `HighlightsBlueBrightness` | Highlights - Blue - Brightness | `Number` | `nil` | `0` | No |
| `HighlightsBlueContrast` | Highlights - Blue - Contrast | `Number` | `nil` | `1` | No |
| `HighlightsBlueGain` | Highlights - Blue - Gain | `Number` | `nil` | `1` | No |
| `HighlightsBlueGamma` | Highlights - Blue - Gamma | `Number` | `nil` | `1` | No |
| `HighlightsBlueHigh` | Highlights - Blue - High | `Number` | `nil` | `1` | No |
| `HighlightsBlueLift` | Highlights - Blue - Lift | `Number` | `nil` | `0` | No |
| `HighlightsBlueLow` | Highlights - Blue - Low | `Number` | `nil` | `0` | No |
| `HighlightsBlueMid` | Highlights - Blue - Mid | `Number` | `nil` | `1` | No |
| `HighlightsBlueOutputHigh` | Highlights - Blue - Output High | `Number` | `nil` | `1` | No |
| `HighlightsBlueOutputLow` | Highlights - Blue - Output Low | `Number` | `nil` | `0` | No |
| `HighlightsGreenBrightness` | Highlights - Green - Brightness | `Number` | `nil` | `0` | No |
| `HighlightsGreenContrast` | Highlights - Green - Contrast | `Number` | `nil` | `1` | No |
| `HighlightsGreenGain` | Highlights - Green - Gain | `Number` | `nil` | `1` | No |
| `HighlightsGreenGamma` | Highlights - Green - Gamma | `Number` | `nil` | `1` | No |
| `HighlightsGreenHigh` | Highlights - Green - High | `Number` | `nil` | `1` | No |
| `HighlightsGreenLift` | Highlights - Green - Lift | `Number` | `nil` | `0` | No |
| `HighlightsGreenLow` | Highlights - Green - Low | `Number` | `nil` | `0` | No |
| `HighlightsGreenMid` | Highlights - Green - Mid | `Number` | `nil` | `1` | No |
| `HighlightsGreenOutputHigh` | Highlights - Green - Output High | `Number` | `nil` | `1` | No |
| `HighlightsGreenOutputLow` | Highlights - Green - Output Low | `Number` | `nil` | `0` | No |
| `HighlightsRGBBrightness` | Highlights - RGB - Brightness | `Number` | `nil` | `0` | No |
| `HighlightsRGBContrast` | Highlights - RGB - Contrast | `Number` | `nil` | `1` | No |
| `HighlightsRGBGain` | Highlights - RGB - Gain | `Number` | `nil` | `1` | No |
| `HighlightsRGBGamma` | Highlights - RGB - Gamma | `Number` | `nil` | `1` | No |
| `HighlightsRGBHigh` | Highlights - RGB - High | `Number` | `nil` | `1` | No |
| `HighlightsRGBLift` | Highlights - RGB - Lift | `Number` | `nil` | `0` | No |
| `HighlightsRGBLow` | Highlights - RGB - Low | `Number` | `nil` | `0` | No |
| `HighlightsRGBMid` | Highlights - RGB - Mid | `Number` | `nil` | `1` | No |
| `HighlightsRGBOutputHigh` | Highlights - RGB - Output High | `Number` | `nil` | `1` | No |
| `HighlightsRGBOutputLow` | Highlights - RGB - Output Low | `Number` | `nil` | `0` | No |
| `HighlightsRedBrightness` | Highlights - Red - Brightness | `Number` | `nil` | `0` | No |
| `HighlightsRedContrast` | Highlights - Red - Contrast | `Number` | `nil` | `1` | No |
| `HighlightsRedGain` | Highlights - Red - Gain | `Number` | `nil` | `1` | No |
| `HighlightsRedGamma` | Highlights - Red - Gamma | `Number` | `nil` | `1` | No |
| `HighlightsRedHigh` | Highlights - Red - High | `Number` | `nil` | `1` | No |
| `HighlightsRedLift` | Highlights - Red - Lift | `Number` | `nil` | `0` | No |
| `HighlightsRedLow` | Highlights - Red - Low | `Number` | `nil` | `0` | No |
| `HighlightsRedMid` | Highlights - Red - Mid | `Number` | `nil` | `1` | No |
| `HighlightsRedOutputHigh` | Highlights - Red - Output High | `Number` | `nil` | `1` | No |
| `HighlightsRedOutputLow` | Highlights - Red - Output Low | `Number` | `nil` | `0` | No |
| `Histogram` | Histogram | `Histogram` | `nil` | `Histogram` | No |
| `HistogramCurve` | Histogram | `Histogram` | `nil` | `Histogram` | No |
| `HistogramIgnoreTransparent` | Histogram Ignore Transparent | `Number` | `nil` | `1` | No |
| `HistogramOutput` | Histogram | `Histogram` | `nil` | `Histogram` | No |
| `HistogramProxyScale` | Histogram Proxy Scale | `Number` | `nil` | `3` | No |
| `HistogramReference` | Histogram | `Histogram` | `nil` | `Histogram` | No |
| `HistogramType` | Histogram Type | `Number` | `nil` | `0` | No |
| `Hue1` | Master - Hue | `Number` | `nil` | `0` | No |
| `Hue2` | Shadows - Hue | `Number` | `nil` | `0` | No |
| `Hue3` | MidTones - Hue | `Number` | `nil` | `0` | No |
| `Hue4` | Highlights - Hue | `Number` | `nil` | `0` | No |
| `Input` | Input | `Image` | `nil` | `nil` | No |
| `Input_LayerSelect` | Input Layer | `FuID` | `nil` | `:Auto` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `LockRedGreenBlue` | Lock R/G/B | `Number` | `nil` | `1` | No |
| `Magenta1` | Magenta | `Number` | `nil` | `1` | No |
| `Magenta2` | Magenta | `Number` | `nil` | `1` | No |
| `Magenta3` | Magenta | `Number` | `nil` | `1` | No |
| `Magenta4` | Magenta | `Number` | `nil` | `1` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MasterBlueBrightness` | Master - Blue - Brightness | `Number` | `nil` | `0` | No |
| `MasterBlueContrast` | Master - Blue - Contrast | `Number` | `nil` | `1` | No |
| `MasterBlueGain` | Master - Blue - Gain | `Number` | `nil` | `1` | No |
| `MasterBlueGamma` | Master - Blue - Gamma | `Number` | `nil` | `1` | No |
| `MasterBlueHigh` | Master - Blue - High | `Number` | `nil` | `1` | No |
| `MasterBlueLift` | Master - Blue - Lift | `Number` | `nil` | `0` | No |
| `MasterBlueLow` | Master - Blue - Low | `Number` | `nil` | `0` | No |
| `MasterBlueMid` | Master - Blue - Mid | `Number` | `nil` | `1` | No |
| `MasterBlueOutputHigh` | Master - Blue - Output High | `Number` | `nil` | `1` | No |
| `MasterBlueOutputLow` | Master - Blue - Output Low | `Number` | `nil` | `0` | No |
| `MasterGreenBrightness` | Master - Green - Brightness | `Number` | `nil` | `0` | No |
| `MasterGreenContrast` | Master - Green - Contrast | `Number` | `nil` | `1` | No |
| `MasterGreenGain` | Master - Green - Gain | `Number` | `nil` | `1` | No |
| `MasterGreenGamma` | Master - Green - Gamma | `Number` | `nil` | `1` | No |
| `MasterGreenHigh` | Master - Green - High | `Number` | `nil` | `1` | No |
| `MasterGreenLift` | Master - Green - Lift | `Number` | `nil` | `0` | No |
| `MasterGreenLow` | Master - Green - Low | `Number` | `nil` | `0` | No |
| `MasterGreenMid` | Master - Green - Mid | `Number` | `nil` | `1` | No |
| `MasterGreenOutputHigh` | Master - Green - Output High | `Number` | `nil` | `1` | No |
| `MasterGreenOutputLow` | Master - Green - Output Low | `Number` | `nil` | `0` | No |
| `MasterRGBBrightness` | Master - RGB - Brightness | `Number` | `nil` | `0` | No |
| `MasterRGBContrast` | Master - RGB - Contrast | `Number` | `nil` | `1` | No |
| `MasterRGBGain` | Master - RGB - Gain | `Number` | `nil` | `1` | No |
| `MasterRGBGamma` | Master - RGB - Gamma | `Number` | `nil` | `1` | No |
| `MasterRGBHigh` | Master - RGB - High | `Number` | `nil` | `1` | No |
| `MasterRGBLift` | Master - RGB - Lift | `Number` | `nil` | `0` | No |
| `MasterRGBLow` | Master - RGB - Low | `Number` | `nil` | `0` | No |
| `MasterRGBMid` | Master - RGB - Mid | `Number` | `nil` | `1` | No |
| `MasterRGBOutputHigh` | Master - RGB - Output High | `Number` | `nil` | `1` | No |
| `MasterRGBOutputLow` | Master - RGB - Output Low | `Number` | `nil` | `0` | No |
| `MasterRedBrightness` | Master - Red - Brightness | `Number` | `nil` | `0` | No |
| `MasterRedContrast` | Master - Red - Contrast | `Number` | `nil` | `1` | No |
| `MasterRedGain` | Master - Red - Gain | `Number` | `nil` | `1` | No |
| `MasterRedGamma` | Master - Red - Gamma | `Number` | `nil` | `1` | No |
| `MasterRedHigh` | Master - Red - High | `Number` | `nil` | `1` | No |
| `MasterRedLift` | Master - Red - Lift | `Number` | `nil` | `0` | No |
| `MasterRedLow` | Master - Red - Low | `Number` | `nil` | `0` | No |
| `MasterRedMid` | Master - Red - Mid | `Number` | `nil` | `1` | No |
| `MasterRedOutputHigh` | Master - Red - Output High | `Number` | `nil` | `1` | No |
| `MasterRedOutputLow` | Master - Red - Output Low | `Number` | `nil` | `0` | No |
| `MatchCenter` | Match Center | `Point` | `nil` | `table` | No |
| `MatchHeight` | Match Height | `Number` | `nil` | `1` | No |
| `MatchMask` | Match Mask | `Mask` | `nil` | `nil` | No |
| `MatchMask_LayerSelect` | Match Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `MatchNest` | Match Rectangle | `Number` | `nil` | `0` | No |
| `MatchReference` | Match Reference | `Image` | `nil` | `nil` | No |
| `MatchReference_LayerSelect` | Match Reference Layer | `FuID` | `nil` | `:Auto` | No |
| `MatchShow` | Show Match Rectangle | `Number` | `nil` | `0` | No |
| `MatchWidth` | Match Width | `Number` | `nil` | `1` | No |
| `MaterialID` | Material ID | `Number` | `nil` | `0` | No |
| `Menu` | Menu | `Number` | `nil` | `0` | No |
| `MidTonesBlueBrightness` | MidTones - Blue - Brightness | `Number` | `nil` | `0` | No |
| `MidTonesBlueContrast` | MidTones - Blue - Contrast | `Number` | `nil` | `1` | No |
| `MidTonesBlueGain` | MidTones - Blue - Gain | `Number` | `nil` | `1` | No |
| `MidTonesBlueGamma` | MidTones - Blue - Gamma | `Number` | `nil` | `1` | No |
| `MidTonesBlueHigh` | MidTones - Blue - High | `Number` | `nil` | `1` | No |
| `MidTonesBlueLift` | MidTones - Blue - Lift | `Number` | `nil` | `0` | No |
| `MidTonesBlueLow` | MidTones - Blue - Low | `Number` | `nil` | `0` | No |
| `MidTonesBlueMid` | MidTones - Blue - Mid | `Number` | `nil` | `1` | No |
| `MidTonesBlueOutputHigh` | MidTones - Blue - Output High | `Number` | `nil` | `1` | No |
| `MidTonesBlueOutputLow` | MidTones - Blue - Output Low | `Number` | `nil` | `0` | No |
| `MidTonesGreenBrightness` | MidTones - Green - Brightness | `Number` | `nil` | `0` | No |
| `MidTonesGreenContrast` | MidTones - Green - Contrast | `Number` | `nil` | `1` | No |
| `MidTonesGreenGain` | MidTones - Green - Gain | `Number` | `nil` | `1` | No |
| `MidTonesGreenGamma` | MidTones - Green - Gamma | `Number` | `nil` | `1` | No |
| `MidTonesGreenHigh` | MidTones - Green - High | `Number` | `nil` | `1` | No |
| `MidTonesGreenLift` | MidTones - Green - Lift | `Number` | `nil` | `0` | No |
| `MidTonesGreenLow` | MidTones - Green - Low | `Number` | `nil` | `0` | No |
| `MidTonesGreenMid` | MidTones - Green - Mid | `Number` | `nil` | `1` | No |
| `MidTonesGreenOutputHigh` | MidTones - Green - Output High | `Number` | `nil` | `1` | No |
| `MidTonesGreenOutputLow` | MidTones - Green - Output Low | `Number` | `nil` | `0` | No |
| `MidTonesRGBBrightness` | MidTones - RGB - Brightness | `Number` | `nil` | `0` | No |
| `MidTonesRGBContrast` | MidTones - RGB - Contrast | `Number` | `nil` | `1` | No |
| `MidTonesRGBGain` | MidTones - RGB - Gain | `Number` | `nil` | `1` | No |
| `MidTonesRGBGamma` | MidTones - RGB - Gamma | `Number` | `nil` | `1` | No |
| `MidTonesRGBHigh` | MidTones - RGB - High | `Number` | `nil` | `1` | No |
| `MidTonesRGBLift` | MidTones - RGB - Lift | `Number` | `nil` | `0` | No |
| `MidTonesRGBLow` | MidTones - RGB - Low | `Number` | `nil` | `0` | No |
| `MidTonesRGBMid` | MidTones - RGB - Mid | `Number` | `nil` | `1` | No |
| `MidTonesRGBOutputHigh` | MidTones - RGB - Output High | `Number` | `nil` | `1` | No |
| `MidTonesRGBOutputLow` | MidTones - RGB - Output Low | `Number` | `nil` | `0` | No |
| `MidTonesRedBrightness` | MidTones - Red - Brightness | `Number` | `nil` | `0` | No |
| `MidTonesRedContrast` | MidTones - Red - Contrast | `Number` | `nil` | `1` | No |
| `MidTonesRedGain` | MidTones - Red - Gain | `Number` | `nil` | `1` | No |
| `MidTonesRedGamma` | MidTones - Red - Gamma | `Number` | `nil` | `1` | No |
| `MidTonesRedHigh` | MidTones - Red - High | `Number` | `nil` | `1` | No |
| `MidTonesRedLift` | MidTones - Red - Lift | `Number` | `nil` | `0` | No |
| `MidTonesRedLow` | MidTones - Red - Low | `Number` | `nil` | `0` | No |
| `MidTonesRedMid` | MidTones - Red - Mid | `Number` | `nil` | `1` | No |
| `MidTonesRedOutputHigh` | MidTones - Red - Output High | `Number` | `nil` | `1` | No |
| `MidTonesRedOutputLow` | MidTones - Red - Output Low | `Number` | `nil` | `0` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `ObjectID` | Object ID | `Number` | `nil` | `0` | No |
| `PreDividePostMultiply` | Pre-Divide / Post-Multiply | `Number` | `nil` | `0` | No |
| `Precision` | Precision | `Number` | `nil` | `2` | No |
| `PresetSimpleRanges` | Simple | `Number` | `nil` | `0` | No |
| `PresetSmoothRanges` | Smooth | `Number` | `nil` | `0` | No |
| `ProcessAlpha` | Process Alpha | `Number` | `nil` | `1` | No |
| `ProcessBlue` | Process Blue | `Number` | `nil` | `1` | No |
| `ProcessGreen` | Process Green | `Number` | `nil` | `1` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table` | No |
| `ProcessOrder` | Process Order | `Number` | `nil` | `1` | No |
| `ProcessRed` | Process Red | `Number` | `nil` | `1` | No |
| `ProcessWhenBlendIs00` | Process when Blend is 0.0 | `Number` | `nil` | `0` | No |
| `RangesChannel` | Channel | `Number` | `nil` | `0` | No |
| `RangesRange` | Ranges Range | `Number` | `nil` | `0` | No |
| `Red1` | Red | `Number` | `nil` | `1` | No |
| `Red2` | Red | `Number` | `nil` | `1` | No |
| `Red3` | Red | `Number` | `nil` | `1` | No |
| `Red4` | Red | `Number` | `nil` | `1` | No |
| `ReleaseMatch` | Release Match | `Number` | `nil` | `0` | No |
| `RenderOutputRange` | Output the range you see now as final render | `Number` | `nil` | `0` | No |
| `ResetAllColorChanges` | Reset All Color Changes | `Number` | `nil` | `0` | No |
| `ResetAllHistogramChanges` | Reset All Histogram Changes | `Number` | `nil` | `0` | No |
| `ResetAllLevels` | Reset All Levels | `Number` | `nil` | `0` | No |
| `ResetAllSuppression` | Reset All Suppression | `Number` | `nil` | `0` | No |
| `Saturation1` | Master - Saturation | `Number` | `nil` | `1` | No |
| `Saturation2` | Shadows - Saturation | `Number` | `nil` | `1` | No |
| `Saturation3` | MidTones - Saturation | `Number` | `nil` | `1` | No |
| `Saturation4` | Highlights - Saturation | `Number` | `nil` | `1` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `ShadowsBlueBrightness` | Shadows - Blue - Brightness | `Number` | `nil` | `0` | No |
| `ShadowsBlueContrast` | Shadows - Blue - Contrast | `Number` | `nil` | `1` | No |
| `ShadowsBlueGain` | Shadows - Blue - Gain | `Number` | `nil` | `1` | No |
| `ShadowsBlueGamma` | Shadows - Blue - Gamma | `Number` | `nil` | `1` | No |
| `ShadowsBlueHigh` | Shadows - Blue - High | `Number` | `nil` | `1` | No |
| `ShadowsBlueLift` | Shadows - Blue - Lift | `Number` | `nil` | `0` | No |
| `ShadowsBlueLow` | Shadows - Blue - Low | `Number` | `nil` | `0` | No |
| `ShadowsBlueMid` | Shadows - Blue - Mid | `Number` | `nil` | `1` | No |
| `ShadowsBlueOutputHigh` | Shadows - Blue - Output High | `Number` | `nil` | `1` | No |
| `ShadowsBlueOutputLow` | Shadows - Blue - Output Low | `Number` | `nil` | `0` | No |
| `ShadowsGreenBrightness` | Shadows - Green - Brightness | `Number` | `nil` | `0` | No |
| `ShadowsGreenContrast` | Shadows - Green - Contrast | `Number` | `nil` | `1` | No |
| `ShadowsGreenGain` | Shadows - Green - Gain | `Number` | `nil` | `1` | No |
| `ShadowsGreenGamma` | Shadows - Green - Gamma | `Number` | `nil` | `1` | No |
| `ShadowsGreenHigh` | Shadows - Green - High | `Number` | `nil` | `1` | No |
| `ShadowsGreenLift` | Shadows - Green - Lift | `Number` | `nil` | `0` | No |
| `ShadowsGreenLow` | Shadows - Green - Low | `Number` | `nil` | `0` | No |
| `ShadowsGreenMid` | Shadows - Green - Mid | `Number` | `nil` | `1` | No |
| `ShadowsGreenOutputHigh` | Shadows - Green - Output High | `Number` | `nil` | `1` | No |
| `ShadowsGreenOutputLow` | Shadows - Green - Output Low | `Number` | `nil` | `0` | No |
| `ShadowsRGBBrightness` | Shadows - RGB - Brightness | `Number` | `nil` | `0` | No |
| `ShadowsRGBContrast` | Shadows - RGB - Contrast | `Number` | `nil` | `1` | No |
| `ShadowsRGBGain` | Shadows - RGB - Gain | `Number` | `nil` | `1` | No |
| `ShadowsRGBGamma` | Shadows - RGB - Gamma | `Number` | `nil` | `1` | No |
| `ShadowsRGBHigh` | Shadows - RGB - High | `Number` | `nil` | `1` | No |
| `ShadowsRGBLift` | Shadows - RGB - Lift | `Number` | `nil` | `0` | No |
| `ShadowsRGBLow` | Shadows - RGB - Low | `Number` | `nil` | `0` | No |
| `ShadowsRGBMid` | Shadows - RGB - Mid | `Number` | `nil` | `1` | No |
| `ShadowsRGBOutputHigh` | Shadows - RGB - Output High | `Number` | `nil` | `1` | No |
| `ShadowsRGBOutputLow` | Shadows - RGB - Output Low | `Number` | `nil` | `0` | No |
| `ShadowsRedBrightness` | Shadows - Red - Brightness | `Number` | `nil` | `0` | No |
| `ShadowsRedContrast` | Shadows - Red - Contrast | `Number` | `nil` | `1` | No |
| `ShadowsRedGain` | Shadows - Red - Gain | `Number` | `nil` | `1` | No |
| `ShadowsRedGamma` | Shadows - Red - Gamma | `Number` | `nil` | `1` | No |
| `ShadowsRedHigh` | Shadows - Red - High | `Number` | `nil` | `1` | No |
| `ShadowsRedLift` | Shadows - Red - Lift | `Number` | `nil` | `0` | No |
| `ShadowsRedLow` | Shadows - Red - Low | `Number` | `nil` | `0` | No |
| `ShadowsRedMid` | Shadows - Red - Mid | `Number` | `nil` | `1` | No |
| `ShadowsRedOutputHigh` | Shadows - Red - Output High | `Number` | `nil` | `1` | No |
| `ShadowsRedOutputLow` | Shadows - Red - Output Low | `Number` | `nil` | `0` | No |
| `SmoothOutCorrectionCurve` | Smooth Correction | `Number` | `nil` | `0` | No |
| `SnapshotMatch` | Snapshot Match Time | `Number` | `nil` | `0` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `SuppressionAngle1` | Suppression Angle | `Number` | `nil` | `0` | No |
| `SuppressionAngle2` | Suppression Angle | `Number` | `nil` | `0` | No |
| `SuppressionAngle3` | Suppression Angle | `Number` | `nil` | `0` | No |
| `SuppressionAngle4` | Suppression Angle | `Number` | `nil` | `0` | No |
| `SuppressionRangeDummy` | Suppression Range | `Number` | `nil` | `0` | No |
| `TintMode` | Tint Mode | `Number` | `nil` | `2` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `UseMaterial` | Use Material | `Number` | `nil` | `0` | No |
| `UseObject` | Use Object | `Number` | `nil` | `0` | No |
| `WheelHue1` | Hue | `Number` | `nil` | `0` | No |
| `WheelHue2` | Hue | `Number` | `nil` | `0` | No |
| `WheelHue3` | Hue | `Number` | `nil` | `0` | No |
| `WheelHue4` | Hue | `Number` | `nil` | `0` | No |
| `WheelRangeDummy1` | Wheel Range Dummy 1 | `Number` | `nil` | `0` | No |
| `WheelRangeDummy2` | Wheel Range Dummy 2 | `Number` | `nil` | `1` | No |
| `WheelRangeDummy3` | Wheel Range Dummy 3 | `Number` | `nil` | `2` | No |
| `WheelRangeDummy4` | Wheel Range Dummy 4 | `Number` | `nil` | `3` | No |
| `WheelSaturation1` | Saturation | `Number` | `nil` | `1` | No |
| `WheelSaturation2` | Saturation | `Number` | `nil` | `1` | No |
| `WheelSaturation3` | Saturation | `Number` | `nil` | `1` | No |
| `WheelSaturation4` | Saturation | `Number` | `nil` | `1` | No |
| `WheelTintAngle1` | Tint Angle | `Number` | `nil` | `0` | No |
| `WheelTintAngle2` | Tint Angle | `Number` | `nil` | `0` | No |
| `WheelTintAngle3` | Tint Angle | `Number` | `nil` | `0` | No |
| `WheelTintAngle4` | Tint Angle | `Number` | `nil` | `0` | No |
| `WheelTintLength1` | Tint Length | `Number` | `nil` | `0` | No |
| `WheelTintLength2` | Tint Length | `Number` | `nil` | `0` | No |
| `WheelTintLength3` | Tint Length | `Number` | `nil` | `0` | No |
| `WheelTintLength4` | Tint Length | `Number` | `nil` | `0` | No |
| `Yellow1` | Yellow | `Number` | `nil` | `1` | No |
| `Yellow2` | Yellow | `Number` | `nil` | `1` | No |
| `Yellow3` | Yellow | `Number` | `nil` | `1` | No |
| `Yellow4` | Yellow | `Number` | `nil` | `1` | No |
