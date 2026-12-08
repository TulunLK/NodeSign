# `Mandel`

**Clase Lua:** `Mandel` · **Nombre de ejemplo:** `Mandelbrot1`

Generador **procedural de fractal de Mandelbrot**: no recibe imagen, dibuja el fractal con color por iteración. Tiene canvas propio (1920×1080 en el volcado).

**Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
(2026-12-08): 102 parámetros.

## Lo que hay que saber antes de escribir el nodo

1. `EscapeLimit` (16) corta la iteración y `Iterations` (256) es el
   presupuesto: subir `Iterations` agranda el detalle y el tiempo de render.
2. La vista se controla con `Zoom` (1), `XPosition` (-0.5) e `YPosition` (0);
   `Rotation` (0) gira el plano complejo.
3. Color: `GradMethod` (0), `GradientCurve` (0.125) y las fases por canal
   `RedPhase`/`GreenPhase`/`BluePhase` (0) con `*Repetitions` (1); `AlphaPhase`
   y `AlphaRepetitions` hacen lo mismo con el alfa.
4. Canvas: `Width` 1920, `Height` 1080 y `UseFrameFormatSettings = 1` en el
   volcado; al importar un `.comp` suelto conviene `0` con el frame real.
5. Máscara estándar: `EffectMask`, `MaskChannel = 3`, `MaskLow`/`MaskHigh`,
   `MaskClipBlack`/`MaskClipWhite`, `FitMask = Crop`.
6. `PixelAspect` es `Point`; `ProcessMode = FullFrames`, `Quality = 2`,
   `MotionBlur = 0`, `ShutterAngle = 180`, `SampleSpread = 1`.
7. El bloque `Gamut.*` (SLog2/Cineon/ISO 800, primarios `Point`, `CustomGamma`
   2.4) lo inyecta Resolve; no se escribe a mano.

## Ejemplo mínimo

```lua
```lua
Mandelbrot1 = Mandel {
    Inputs = {
        Width = Input { Value = 1920, },
        Height = Input { Value = 1080, },
        UseFrameFormatSettings = Input { Value = 0, },
        Iterations = Input { Value = 256, },
        EscapeLimit = Input { Value = 16, },
        Zoom = Input { Value = 1, },
        XPosition = Input { Value = -0.5, },
        YPosition = Input { Value = 0, },
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
}
```
```

## Uso en NodeSign

NodeSign todavía no lo emite. Para motivos animados en un motion graphic
conviene usar una imagen exportada del diseño antes que un fractal generado.

## Errores comunes

- Confundir `XPosition`/`YPosition` (plano complejo) con `Center` (posición
  del nodo en el comp): este nodo no tiene `Center`.
- Poner `Iterations` muy alto en un comp con `ProcessMode` full frames: el
  render se vuelve lentísimo.
- Nombrar el nodo `Mandel1`: la clase Lua es `Mandel`, pero el ejemplo del
  volcado es `Mandelbrot1`; el nombre del nodo es libre.

## Referencias

- Volcado de `Inputs` de Resolve 21 incluido más abajo.
- [README de la enciclopedia](../README.md) para coordenadas y resolución.
- [wiring-rules.md](../wiring-rules.md) para conexiones y `EffectMask`.

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `AlphaPhase` | Alpha Phase | `Number` | `nil` | `0` | No |
| `AlphaRepetitions` | Alpha Repetitions | `Number` | `nil` | `1` | No |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `BaseLayerName` | Main Layer Name | `FuID` | `nil` | `` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank5` |  | `Number` | `nil` | `0` | No |
| `BluePhase` | Blue Phase | `Number` | `nil` | `0` | No |
| `BlueRepetitions` | Blue Repetitions | `Number` | `nil` | `1` | No |
| `CenterBias` | Center Bias | `Number` | `nil` | `0` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `Depth` | Depth | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `EscapeLimit` | Escape Limit | `Number` | `nil` | `16` | No |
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
| `GradMethod` | Grad Method | `Number` | `nil` | `0` | No |
| `GradientCurve` | Gradient Curve | `Number` | `nil` | `0.125` | No |
| `GreenPhase` | Green Phase | `Number` | `nil` | `0` | No |
| `GreenRepetitions` | Green Repetitions | `Number` | `nil` | `1` | No |
| `Height` | Height | `Number` | `nil` | `1080` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `ImageNest` | Image | `Number` | `nil` | `1` | No |
| `Iterations` | Iterations | `Number` | `nil` | `256` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MotionBlur` | Motion Blur | `Number` | `nil` | `0` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `PixelAspect` | Pixel Aspect | `Point` | `nil` | `table` | No |
| `ProcessMode` | Process Mode | `FuID` | `nil` | `FullFrames` | No |
| `Quality` | Quality | `Number` | `nil` | `2` | No |
| `RedPhase` | Red Phase | `Number` | `nil` | `0` | No |
| `RedRepetitions` | Red Repetitions | `Number` | `nil` | `1` | No |
| `Rotation` | Rotation | `Number` | `nil` | `0` | No |
| `SampleSpread` | Sample Spread | `Number` | `nil` | `1` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `ShutterAngle` | Shutter Angle | `Number` | `nil` | `180` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `UseFrameFormatSettings` | Auto Resolution | `Number` | `nil` | `1` | No |
| `Width` | Width | `Number` | `nil` | `1920` | No |
| `XPosition` | X Position | `Number` | `nil` | `-0.5` | No |
| `YPosition` | Y Position | `Number` | `nil` | `0` | No |
| `Zoom` | Zoom | `Number` | `nil` | `1` | No |

---
