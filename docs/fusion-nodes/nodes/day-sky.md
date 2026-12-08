# `DaySky`

**Clase Lua:** `DaySky` · **Nombre de ejemplo:** `DaySky1`

Generador **procedural de cielo diurno**: no recibe imagen, produce un cielo físico a partir de fecha, hora y ubicación geográfica. Tiene canvas propio (`Width` 1920 / `Height` 1080).

**Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
(2026-12-08): 106 parámetros.

## Lo que hay que saber antes de escribir el nodo

1. `Width`/`Height` son el canvas del nodo y en el volcado vienen con
   `UseFrameFormatSettings = 1`; al escribir un `.comp` suelto conviene `0`
   con la resolución real del frame para que no lo estire el proyecto.
2. `DateTime` (1) habilita la fecha/hora; `Day` (`FuID "1"`), `Month`
   (`FuID "January"`), `Time` (12 = mediodía), `Latitude` (41.38),
   `Longitude` (2.15) y `Location` definen el cielo. `Day` y `Month` son
   `FuID`, no números.
3. Atmósfera: `Turbidity` (0), `Exposure` (0.72), `BackscatteredLight` (1),
   `CircumsolarRegion` (1) con subgrupo `Circumsolar.Intensity` y
   `Circumsolar.Width`, y `Horizon.Brightness` / `Horizon.Luminance`.
4. Tono: `ToneMapping` (1) y `DoToneMapping` (1) — apagarlos deja el cielo
   sin adaptación tonal y fuera de rango.
5. Se puede enmascarar como cualquier nodo: `EffectMask` (`Mask`),
   `MaskChannel = 3`, `MaskLow`/`MaskHigh`, `MaskClipBlack`/`MaskClipWhite`,
   `FitMask = Crop`, `ApplyMaskInverted`, `MultiplyByMask`.
6. `PixelAspect` es un `Point`, no un número; `ProcessMode = FullFrames`,
   `Quality = 2`, `MotionBlur = 0`, `ShutterAngle = 180`, `SampleSpread = 1`.
7. El bloque `Gamut.*` lo inyecta Resolve (SLog2, Cineon, ISO 800, primarios
   `Point`, `CustomGamma` 2.4, `CustomSlope` 12.92, `CustomLimit` 0.0031308,
   LAD 445, black 95, white 685, mid 0.18, film stock gamma 0.6). No hace falta
   escribirlo: Fusion lo agrega al nodo.

## Ejemplo mínimo

```lua
```lua
DaySky1 = DaySky {
    Inputs = {
        Width = Input { Value = 1920, },
        Height = Input { Value = 1080, },
        UseFrameFormatSettings = Input { Value = 0, },
        DateTime = Input { Value = 1, },
        Day = Input { Value = "1", },
        Month = Input { Value = "January", },
        Time = Input { Value = 12, },
        Latitude = Input { Value = 41.38, },
        Longitude = Input { Value = 2.15, },
        Exposure = Input { Value = 0.72, },
        ToneMapping = Input { Value = 1, },
        DoToneMapping = Input { Value = 1, },
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
}
```
```

## Uso en NodeSign

NodeSign todavía no lo emite: los fondos salen como `Background` sólido o
degradado. Un cielo diurno en un lower third se resuelve mejor exportando una
imagen de Figma (rama raster) que construyendo el `DaySky` a mano.

## Errores comunes

- Declarar `Day` o `Month` como número: son `FuID` y el nodo los ignora.
- Olvidar `DoToneMapping`: el cielo queda con valores fuera de 0..1.
- Poner `UseFrameFormatSettings = 1` en un `.comp` importado suelto: toma el
  formato del proyecto y deforma el canvas si no coincide.

## Referencias

- Volcado de `Inputs` de Resolve 21 incluido más abajo.
- [README de la enciclopedia](../README.md) para coordenadas y resolución.
- [wiring-rules.md](../wiring-rules.md) para conexiones y `EffectMask`.

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `BackscatteredLight` | Backscattered Light | `Number` | `nil` | `1` | No |
| `BaseLayerName` | Main Layer Name | `FuID` | `nil` | `` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank5` |  | `Number` | `nil` | `0` | No |
| `Blank6` |  | `Number` | `nil` | `0` | No |
| `CenterBias` | Center Bias | `Number` | `nil` | `0` | No |
| `Circumsolar.Intensity` | Intensity | `Number` | `nil` | `1` | No |
| `Circumsolar.Width` | Width | `Number` | `nil` | `1` | No |
| `CircumsolarRegion` | Circumsolar Region | `Number` | `nil` | `1` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `DateTime` | Date and Time | `Number` | `nil` | `1` | No |
| `Day` | Day | `FuID` | `nil` | `1` | No |
| `Depth` | Depth | `Number` | `nil` | `0` | No |
| `DoToneMapping` | Do Tone Mapping | `Number` | `nil` | `1` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `Exposure` | Exposure | `Number` | `nil` | `0.72` | No |
| `FitMask` | Fit Mask | `FuID` | `nil` | `Crop` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `Gamut.ARRIVersion` | ARRI Log Version | `FuID` | `nil` | `ARRIV3LogC` | No |
| `Gamut.BMDFilm` | Film Version | `FuID` | `nil` | `BMDFilm46K` | No |
| `Gamut.BMDISO` | ISO | `FuID` | `nil` | `800` | No |
| `Gamut.BlueBlackLevel` | Black | `Number` | `nil` | `95` | No |
| `Gamut.BlueConversionGamma` | Blue Conversion Gamma | `Number` | `nil` | `1` | No |
| `Gamut.BlueFilmStockGamma` | Blue Film Stock Gamma | `Number` | `nil` | `0.6` | No |
| `Gamut.BlueLAD` | Blue LAD | `Number` | `nil` | `445` | No |
| `Gamut.BlueMidValue` | Blue Mid Value | `Number` | `nil` | `0.18` | No |
| `Gamut.BlueSoftClipKnee` | Blue Soft Clip (Knee) | `Number` | `nil` | `0` | No |
| `Gamut.BlueWhiteLevel` | White | `Number` | `nil` | `685` | No |
| `Gamut.ColorSpace` | Color Space | `FuID` | `nil` | `NoChange` | No |
| `Gamut.ColorSpaceNest` | Source Color Space | `Number` | `nil` | `0` | No |
| `Gamut.ColorType` | Color Space Type | `FuID` | `nil` | `Auto` | No |
| `Gamut.ConversionTable` | Conversion Table | `Text` | `nil` | `` | No |
| `Gamut.CustomBlue` | Blue Primary | `Point` | `nil` | `table` | No |
| `Gamut.CustomGamma` | Gamma | `Number` | `nil` | `2.4` | No |
| `Gamut.CustomGreen` | Green Primary | `Point` | `nil` | `table` | No |
| `Gamut.CustomLimit` | Linear Limit | `Number` | `nil` | `0.0031308` | No |
| `Gamut.CustomRed` | Red Primary | `Point` | `nil` | `table` | No |
| `Gamut.CustomSlope` | Linear Slope | `Number` | `nil` | `12.92` | No |
| `Gamut.CustomWhite` | White Point | `Point` | `nil` | `table` | No |
| `Gamut.GammaAction` | Remove Curve | `Number` | `nil` | `0` | No |
| `Gamut.GammaSpace` | Gamma Space | `FuID` | `nil` | `NoChange` | No |
| `Gamut.GammaSpaceNest` | Source Gamma Space | `Number` | `nil` | `0` | No |
| `Gamut.GammaType` | Curve Type | `FuID` | `nil` | `Auto` | No |
| `Gamut.GreenBlackLevel` | Black | `Number` | `nil` | `95` | No |
| `Gamut.GreenConversionGamma` | Green Conversion Gamma | `Number` | `nil` | `1` | No |
| `Gamut.GreenFilmStockGamma` | Green Film Stock Gamma | `Number` | `nil` | `0.6` | No |
| `Gamut.GreenLAD` | Green LAD | `Number` | `nil` | `445` | No |
| `Gamut.GreenMidValue` | Green Mid Value | `Number` | `nil` | `0.18` | No |
| `Gamut.GreenSoftClipKnee` | Green Soft Clip (Knee) | `Number` | `nil` | `0` | No |
| `Gamut.GreenWhiteLevel` | White | `Number` | `nil` | `685` | No |
| `Gamut.ISO` | ISO / ASA / EI | `Number` | `nil` | `800` | No |
| `Gamut.LockRGB` | Lock R/G/B | `Number` | `nil` | `1` | No |
| `Gamut.LogType` | Log Type | `FuID` | `nil` | `Cineon` | No |
| `Gamut.PreDividePostMultiply` | Pre-Divide / Post-Multiply | `Number` | `nil` | `0` | No |
| `Gamut.RedBlackLevel` | Black | `Number` | `nil` | `95` | No |
| `Gamut.RedConversionGamma` | Conversion Gamma | `Number` | `nil` | `1` | No |
| `Gamut.RedFilmStockGamma` | Film Stock Gamma | `Number` | `nil` | `0.6` | No |
| `Gamut.RedLAD` | LAD | `Number` | `nil` | `445` | No |
| `Gamut.RedMidValue` | Mid Value | `Number` | `nil` | `0.18` | No |
| `Gamut.RedSoftClipKnee` | Soft Clip (Knee) | `Number` | `nil` | `0` | No |
| `Gamut.RedWhiteLevel` | White | `Number` | `nil` | `685` | No |
| `Gamut.SLogVersion` | S-Log Version | `FuID` | `nil` | `SLog2` | No |
| `Gamut.TempColorSpace` | Color Space | `FuID` | `nil` | `NoChange` | No |
| `Gamut.TempGammaSpace` | Gamma Space | `FuID` | `nil` | `NoChange` | No |
| `Gamut.TempLogType` | Log Type | `FuID` | `nil` | `Cineon` | No |
| `GlobalIn` | Global In | `Number` | `nil` | `0` | No |
| `GlobalOut` | Global Out | `Number` | `nil` | `149` | No |
| `Height` | Height | `Number` | `nil` | `1080` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `Horizon.Brightness` | Brightness | `Number` | `nil` | `1` | No |
| `Horizon.Luminance` | Luminance Gradient | `Number` | `nil` | `1` | No |
| `HorizonNest` | Horizon | `Number` | `nil` | `1` | No |
| `ImageNest` | Image | `Number` | `nil` | `1` | No |
| `Latitude` | Latitude | `Number` | `nil` | `41.38` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `Location` | Location | `Number` | `nil` | `1` | No |
| `Longitude` | Longitude | `Number` | `nil` | `2.15` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `Month` | Month | `FuID` | `nil` | `January` | No |
| `MotionBlur` | Motion Blur | `Number` | `nil` | `0` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `PixelAspect` | Pixel Aspect | `Point` | `nil` | `table` | No |
| `ProcessMode` | Process Mode | `FuID` | `nil` | `FullFrames` | No |
| `Quality` | Quality | `Number` | `nil` | `2` | No |
| `SampleSpread` | Sample Spread | `Number` | `nil` | `1` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `ShutterAngle` | Shutter Angle | `Number` | `nil` | `180` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `Time` | Time | `Number` | `nil` | `12` | No |
| `ToneMapping` | Tone Mapping | `Number` | `nil` | `1` | No |
| `Turbidity` | Turbidity | `Number` | `nil` | `0` | No |
| `UseFrameFormatSettings` | Auto Resolution | `Number` | `nil` | `1` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `Width` | Width | `Number` | `nil` | `1920` | No |

---
