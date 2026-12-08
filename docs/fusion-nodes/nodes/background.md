# `Background`

**Clase Lua:** `Background` · **Nombre de ejemplo:** `Background1`

Generador de imagen sólida, degradada o de patrón. No tiene entrada de imagen; solo
`Output` y la entrada de máscara `EffectMask`. Es el nodo que usa NodeSign para el
relleno de una forma nativa (`shape_block` / `_bg_block`).

## Lo que hay que saber antes de escribir el nodo

1. `Type` es un `FuID`: `Solid` (por defecto), más degradados y patrones. Con
   `Type = Solid` solo importan `TopLeft*` y `BottomRight*`.
2. Los cuatro colores de esquina son independientes (`TopLeft*`, `TopRight*`,
   `BottomLeft*`, `BottomRight*`), cada uno con `Red`/`Green`/`Blue`/`Alpha` de 0 a 1.
3. `UseFrameFormatSettings = 0` + `Width`/`Height` explícitos es obligatorio al
   importar un `.comp` suelto; con `1` Fusion usa el formato del comp, que al
   importar nace 1:1 y estira las máscaras normalizadas.
4. `Gradient` es un objeto (`Gradient`), no un número; `GradientType`
   (`Linear`, `Radial`, …) y `GradientInterpolationMethod` (`RGB`) lo acompañan.
5. El bloque `Gamut.*` lo inyecta Resolve en tiempo de ejecución: NodeSign no lo emite.

## Ejemplo mínimo

```lua
Relleno = Background {
    Inputs = {
        GlobalOut = 149,
        Width = 1920,
        Height = 1080,
        UseFrameFormatSettings = 0,
        Type = "Solid",
        TopLeftRed = 1, TopLeftGreen = 1, TopLeftBlue = 1, TopLeftAlpha = 1,
        BottomRightRed = 1, BottomRightGreen = 1, BottomRightBlue = 1, BottomRightAlpha = 1,
        EffectMask = Input { SourceOp = "RellenoMask", Source = "Mask", },
    },
}
```

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `BackgroundNest` | Background | `Number` | `nil` | `1` | No |
| `BaseLayerName` | Main Layer Name | `FuID` | `nil` | `` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank5` |  | `Number` | `nil` | `0` | No |
| `Blank6` |  | `Number` | `nil` | `0` | No |
| `BottomLeftAlpha` | Bottom Left Alpha | `Number` | `nil` | `1` | No |
| `BottomLeftBlue` | Bottom Left Blue | `Number` | `nil` | `0` | No |
| `BottomLeftGreen` | Bottom Left Green | `Number` | `nil` | `0` | No |
| `BottomLeftRed` | Bottom Left Red | `Number` | `nil` | `0` | No |
| `BottomLeftSep` |  | `Number` | `nil` | `0` | No |
| `BottomRightAlpha` | Bottom Right Alpha | `Number` | `nil` | `1` | No |
| `BottomRightBlue` | Bottom Right Blue | `Number` | `nil` | `0` | No |
| `BottomRightGreen` | Bottom Right Green | `Number` | `nil` | `0` | No |
| `BottomRightRed` | Bottom Right Red | `Number` | `nil` | `0` | No |
| `BottomRightSep` |  | `Number` | `nil` | `0` | No |
| `CenterBias` | Center Bias | `Number` | `nil` | `0` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `Depth` | Depth | `Number` | `nil` | `0` | No |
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
| `GradientInterpolationMethod` | Interpolation Space | `FuID` | `nil` | `RGB` | No |
| `GradientType` | Gradient Type | `FuID` | `nil` | `Linear` | No |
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
| `Offset` | Offset | `Number` | `nil` | `0` | No |
| `PixelAspect` | Pixel Aspect | `Point` | `nil` | `table` | No |
| `ProcessMode` | Process Mode | `FuID` | `nil` | `FullFrames` | No |
| `Quality` | Quality | `Number` | `nil` | `2` | No |
| `Repeat` | Repeat | `FuID` | `nil` | `Once` | No |
| `SampleSpread` | Sample Spread | `Number` | `nil` | `1` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `ShutterAngle` | Shutter Angle | `Number` | `nil` | `180` | No |
| `Start` | Start | `Point` | `nil` | `table` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `SubPixel` | Sub-Pixel | `FuID` | `nil` | `1x1` | No |
| `TopLeftAlpha` | Top Left Alpha | `Number` | `nil` | `1` | No |
| `TopLeftBlue` | Top Left Blue | `Number` | `nil` | `0` | No |
| `TopLeftGreen` | Top Left Green | `Number` | `nil` | `0` | No |
| `TopLeftRed` | Top Left Red | `Number` | `nil` | `0` | No |
| `TopRightAlpha` | Top Right Alpha | `Number` | `nil` | `1` | No |
| `TopRightBlue` | Top Right Blue | `Number` | `nil` | `0` | No |
| `TopRightGreen` | Top Right Green | `Number` | `nil` | `0` | No |
| `TopRightRed` | Top Right Red | `Number` | `nil` | `0` | No |
| `TopRightSep` |  | `Number` | `nil` | `0` | No |
| `Type` | Type | `FuID` | `nil` | `Solid` | No |
| `UseFrameFormatSettings` | Auto Resolution | `Number` | `nil` | `1` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `Width` | Width | `Number` | `nil` | `1920` | No |

## Uso en NodeSign

`comp._bg_block()` y `comp.shape_block()` emiten `Background` con
`Width`/`Height` del frame, `UseFrameFormatSettings = 0`, `TopLeft*` y
`BottomRight*` iguales al color de la capa y `EffectMask` apuntando a la máscara de
la forma. El par de trazo es un segundo `Background` con la máscara hueca.

## Errores comunes

- Dejar `UseFrameFormatSettings = 1` al importar un `.comp`: el nodo toma el
  formato del comp (1:1) y la máscara normalizada sale deformada.
- Escribir `Type` como número: es `FuID`, va como cadena (`"Solid"`).
- Usar `Gradient` como número o tabla plana: es un objeto con UUID.
- Emitir `Gamut.*` a mano: Resolve lo inyecta y NodeSign no lo necesita.

## Referencias

[wiring-rules.md](../wiring-rules.md) · [shapes-and-masks.md](../shapes-and-masks.md) ·
[rectangle-mask.md](rectangle-mask.md) · [ellipse-mask.md](ellipse-mask.md)
