# `FastNoise`

**Clase Lua:** `FastNoise` · **Nombre de ejemplo:** `FastNoise1`

Generador de ruido procedural con dos colores, control de detalle y escala.
No tiene entrada de imagen: produce su propio canvas, así que **sí** lleva
`Width`/`Height` y `UseFrameFormatSettings` (como `Background`).

- Canales: `Output` (imagen).
- Entradas: `EffectMask`, `NoiseBrightnessMap` y `NoiseDetailMap` (máscaras
  opcionales que modulan el ruido).
- `Gradient` es un objeto (`Gradient` con UUID) más `GradientType` y
  `GradientInterpolationMethod`: no se escribe como número.

**Ficha verificada** con el volcado completo de `Inputs` de Resolve 21 (2026-12-08).

## Lo que hay que saber antes de escribir el nodo

1. En el volcado `UseFrameFormatSettings` vale `1` (auto resolución); al
   escribir un `.comp` suelto conviene `0` con `Width`/`Height` explícitos,
   igual que `Background`, o Fusion lo inicializa con el formato del proyecto.
2. `Type` elige el patrón de ruido (`0` en el volcado); `Detail = 2`,
   `Contrast = 1`, `Brightness = 0` son los valores neutros de partida.
3. `XScale`/`YScale` escalan el ruido con `LockXY = 1` por defecto; `Offset`
   desplaza la fase y `Seethe`/`SeetheRate` lo animan.
4. `Center`, `Start` y `End` son `Point`; `Start`/`End` definen la extensión
   del ruido en el canvas.
5. `Color1*` y `Color2*` son RGBA por canal; por defecto va de negro
   (`Color1Alpha = 0`) a blanco.
6. `Gamut.*` lo inyecta Resolve (SLog2, primarios, curvas): NodeSign no lo
   emite y no hace falta para que el nodo funcione.
7. `ProcessMode = FullFrames`, `Quality = 2`, `SubPixel = 0`, `Repeat = 0` e
   `Inverted = 0` completan el render; `MotionBlur`/`ShutterAngle`/`SampleSpread`
   solo aplican si se anima.

## Ejemplo mínimo

```lua
FastNoise1 = FastNoise {
    Inputs = {
        Width = Input { Value = 1920, },
        Height = Input { Value = 1080, },
        UseFrameFormatSettings = Input { Value = 0, },
        Type = Input { Value = 0, },
        Detail = Input { Value = 2, },
        Contrast = Input { Value = 1, },
        Brightness = Input { Value = 0, },
        XScale = Input { Value = 2, },
        YScale = Input { Value = 2, },
        Color2Red = Input { Value = 1, },
        Color2Green = Input { Value = 1, },
        Color2Blue = Input { Value = 1, },
        Color2Alpha = Input { Value = 1, },
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
}
```

## Uso en NodeSign

NodeSign todavía no emite `FastNoise`; si se agrega como efecto de capa, va
como generador en lugar del `Loader` (o combinado con `Merge` en `Screen`
para texturas sobre un fondo).

## Errores comunes

- Emitirlo con `UseFrameFormatSettings = 1` en un `.comp` suelto: sale 1:1 y
  el ruido se estira al importar.
- Escribir `Gradient` como número: es un objeto con UUID, se omite y el nodo
  usa su degradado por defecto.
- Esperar animación sin `Seethe`/`SeetheRate` ni keyframes: el ruido es
  estático en el tiempo.

## Referencias

- `nodes/background.md` (generador con `Width`/`Height` y `UseFrameFormatSettings`).
- `nodes/merge.md` (composición del ruido sobre otra capa).
- `compositing-and-effects.md` (efectos y cadena de vidrio).

## Tabla completa de parámetros (`Inputs`)

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `Angle` | Angle | `Number` | `nil` | `0` | No |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `BaseLayerName` | Main Layer Name | `FuID` | `nil` | `` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank5` |  | `Number` | `nil` | `0` | No |
| `Blank6` |  | `Number` | `nil` | `0` | No |
| `Brightness` | Brightness | `Number` | `nil` | `0` | No |
| `Center` | Center | `Point` | `nil` | `table` | No |
| `CenterBias` | Center Bias | `Number` | `nil` | `0` | No |
| `Color1Alpha` | Color 1 Alpha | `Number` | `nil` | `0` | No |
| `Color1Blue` | Color 1 Blue | `Number` | `nil` | `0` | No |
| `Color1Green` | Color 1 Green | `Number` | `nil` | `0` | No |
| `Color1Nest` | Color 1 | `Number` | `nil` | `1` | No |
| `Color1Red` | Color 1 Red | `Number` | `nil` | `0` | No |
| `Color2Alpha` | Color 2 Alpha | `Number` | `nil` | `1` | No |
| `Color2Blue` | Color 2 Blue | `Number` | `nil` | `1` | No |
| `Color2Green` | Color 2 Green | `Number` | `nil` | `1` | No |
| `Color2Nest` | Color 2 | `Number` | `nil` | `1` | No |
| `Color2Red` | Color 2 Red | `Number` | `nil` | `1` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `Contrast` | Contrast | `Number` | `nil` | `1` | No |
| `Depth` | Depth | `Number` | `nil` | `0` | No |
| `Detail` | Detail | `Number` | `nil` | `2` | No |
| `Discontinuous` | Discontinuous | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `End` | End | `Point` | `nil` | `table` | No |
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
| `Gradient` | Gradient | `Gradient` | `nil` | `Gradient` | No |
| `GradientInterpolationMethod` | Interpolation Space | `Number` | `nil` | `0` | No |
| `GradientNest` | Gradient | `Number` | `nil` | `1` | No |
| `GradientType` | Gradient Type | `Number` | `nil` | `0` | No |
| `Height` | Height | `Number` | `nil` | `1080` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `ImageNest` | Image | `Number` | `nil` | `1` | No |
| `Inverted` | Inverted | `Number` | `nil` | `0` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `LockXY` | Lock X/Y | `Number` | `nil` | `1` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MotionBlur` | Motion Blur | `Number` | `nil` | `0` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `NoiseBrightnessMap` | Noise Brightness Map | `Mask` | `nil` | `nil` | No |
| `NoiseBrightnessMap_LayerSelect` | Noise Brightness Map Layer | `FuID` | `nil` | `:Auto` | No |
| `NoiseDetailMap` | Noise Detail Map | `Mask` | `nil` | `nil` | No |
| `NoiseDetailMap_LayerSelect` | Noise Detail Map Layer | `FuID` | `nil` | `:Auto` | No |
| `NoiseNest` | Noise | `Number` | `nil` | `1` | No |
| `Offset` | Offset | `Number` | `nil` | `0` | No |
| `PixelAspect` | Pixel Aspect | `Point` | `nil` | `table` | No |
| `ProcessMode` | Process Mode | `FuID` | `nil` | `FullFrames` | No |
| `Quality` | Quality | `Number` | `nil` | `2` | No |
| `Repeat` | Repeat | `Number` | `nil` | `0` | No |
| `SampleSpread` | Sample Spread | `Number` | `nil` | `1` | No |
| `Seethe` | Seethe | `Number` | `nil` | `0` | No |
| `SeetheRate` | Seethe Rate | `Number` | `nil` | `0` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `ShutterAngle` | Shutter Angle | `Number` | `nil` | `180` | No |
| `Start` | Start | `Point` | `nil` | `table` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `SubPixel` | Sub-Pixel | `Number` | `nil` | `0` | No |
| `Type` | Type | `Number` | `nil` | `0` | No |
| `UseFrameFormatSettings` | Auto Resolution | `Number` | `nil` | `1` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `Width` | Width | `Number` | `nil` | `1920` | No |
| `XScale` | Scale | `Number` | `nil` | `2` | No |
| `YScale` | Y Scale | `Number` | `nil` | `2` | No |
