# `Plasma`

**Clase Lua:** `Plasma` · **Nombre de ejemplo:** `Plasma1`

Generador **procedural de plasma**: no recibe imagen; combina hasta cuatro círculos animados con fase por canal para producir un patrón de color. Tiene canvas propio (1920×1080 en el volcado) y `UseGPU = 1`.

**Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
(2026-12-08): 111 parámetros.

## Lo que hay que saber antes de escribir el nodo

1. Los patrones se arman con `Circle1..4`, cada uno con `CircleNCenter`
   (`Point`), `CircleNScale` (1) y `CircleNType` (1 en el primero, 2 en el
   resto).
2. La animación viene de `Phase` (0) y las fases por canal: `RedPhase`
   (0.0625), `GreenPhase` (0.1875), `BluePhase` (0.3125) y `AlphaPhase`
   (0.4375), en vueltas (0..1).
3. `Scale` (1) y `Operation` (0) ajustan el patrón global.
4. Canvas: `Width` 1920, `Height` 1080 y `UseFrameFormatSettings = 1` en el
   volcado; al importar un `.comp` suelto conviene `0` con el frame real.
5. Máscara estándar (`EffectMask`, `MaskChannel = 3`, `MaskLow`/`MaskHigh`,
   `FitMask = Crop`); `PixelAspect` es `Point`.
6. `ProcessMode = FullFrames`, `Quality = 2`, `MotionBlur = 0`,
   `ShutterAngle = 180`, `SampleSpread = 1`, `UseGPU = 1`.
7. El bloque `Gamut.*` lo inyecta Resolve; no se escribe.

## Ejemplo mínimo

```lua
```lua
Plasma1 = Plasma {
    Inputs = {
        Width = Input { Value = 1920, },
        Height = Input { Value = 1080, },
        UseFrameFormatSettings = Input { Value = 0, },
        Circle1 = Input { Value = 1, },
        Circle2 = Input { Value = 1, },
        Phase = Input { Value = 0, },
        Scale = Input { Value = 1, },
        UseGPU = Input { Value = 1, },
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
}
```
```

## Uso en NodeSign

NodeSign todavía no lo emite. Para fondos animados dentro de un lower
third conviene exportar la imagen del diseño o usar `FastNoise` si se busca
textura de ruido.

## Errores comunes

- Escribir `CircleNCenter` como `{0.5, 0.5},` sin `Value`: es un `Point`
  dentro de `Input { Value = { ... } }`.
- Olvidar `UseGPU` cuando el comp es grande: el plasma en CPU es caro.
- Esperar un `Input` de imagen: el plasma no recibe imagen, solo `EffectMask`.

## Referencias

- Volcado de `Inputs` de Resolve 21 incluido más abajo.
- [README de la enciclopedia](../README.md) para coordenadas y resolución.
- [wiring-rules.md](../wiring-rules.md) para conexiones y `EffectMask`.

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `AlphaPhase` | Alpha Phase | `Number` | `nil` | `0.43749998845861` | No |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `BaseLayerName` | Main Layer Name | `FuID` | `nil` | `` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank5` |  | `Number` | `nil` | `0` | No |
| `Blank6` |  | `Number` | `nil` | `0` | No |
| `BluePhase` | Blue Phase | `Number` | `nil` | `0.31249999446654` | No |
| `CenterBias` | Center Bias | `Number` | `nil` | `0` | No |
| `Circle1` | Circle 1 | `Number` | `nil` | `1` | No |
| `Circle1Center` | Center | `Point` | `nil` | `table` | No |
| `Circle1Scale` | Scale | `Number` | `nil` | `1` | No |
| `Circle1Type` | Type | `Number` | `nil` | `1` | No |
| `Circle2` | Circle 2 | `Number` | `nil` | `1` | No |
| `Circle2Center` | Center | `Point` | `nil` | `table` | No |
| `Circle2Scale` | Scale | `Number` | `nil` | `1` | No |
| `Circle2Type` | Type | `Number` | `nil` | `2` | No |
| `Circle3` | Circle 3 | `Number` | `nil` | `1` | No |
| `Circle3Center` | Center | `Point` | `nil` | `table` | No |
| `Circle3Scale` | Scale | `Number` | `nil` | `1` | No |
| `Circle3Type` | Type | `Number` | `nil` | `2` | No |
| `Circle4` | Circle 4 | `Number` | `nil` | `1` | No |
| `Circle4Center` | Center | `Point` | `nil` | `table` | No |
| `Circle4Scale` | Scale | `Number` | `nil` | `1` | No |
| `Circle4Type` | Type | `Number` | `nil` | `2` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `Depth` | Depth | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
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
| `GreenPhase` | Green Phase | `Number` | `nil` | `0.18750000047448` | No |
| `Height` | Height | `Number` | `nil` | `1080` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `ImageNest` | Image | `Number` | `nil` | `1` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MotionBlur` | Motion Blur | `Number` | `nil` | `0` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `Operation` | Operation | `Number` | `nil` | `0` | No |
| `Phase` | Phase | `Number` | `nil` | `0` | No |
| `PixelAspect` | Pixel Aspect | `Point` | `nil` | `table` | No |
| `ProcessMode` | Process Mode | `FuID` | `nil` | `FullFrames` | No |
| `Quality` | Quality | `Number` | `nil` | `2` | No |
| `RedPhase` | Red Phase | `Number` | `nil` | `0.062500001739221` | No |
| `SampleSpread` | Sample Spread | `Number` | `nil` | `1` | No |
| `Scale` | Scale | `Number` | `nil` | `1` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `ShutterAngle` | Shutter Angle | `Number` | `nil` | `180` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `UseFrameFormatSettings` | Auto Resolution | `Number` | `nil` | `1` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `Width` | Width | `Number` | `nil` | `1920` | No |
