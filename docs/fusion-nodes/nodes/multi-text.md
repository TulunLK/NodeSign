# `MultiText`

**Clase Lua:** `MultiText` · **Nombre de ejemplo:** `MultiText1`

Generador de **texto múltiple**: contiene hasta cuatro ranuras de texto (la base y tres copias `Clone1..3`), cada una con el juego completo de parámetros de `TextPlus` bajo el prefijo `Text1.*`. No recibe imagen.

**Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
(2026-12-08): 304 parámetros.

## Lo que hay que saber antes de escribir el nodo

1. Este nodo **no** usa `StyledText` en la raíz: cada ranura tiene su
   `Text1.StyledText`, `Text1.Font`, `Text1.Style` y `Text1.Size`, más los
   `TextValue1` / `TextName1` de la tabla de contenidos.
2. Las ranuras se manejan con `TextEnabled1` (+ `Clone1..3`), `TextDelete1`,
   `TextReset1` y `TextSelection`; el orden real lo manda `TextOrder`
   (`ScriptVal`, una tabla que no se escribe a mano).
3. `Table` (1), `TableFile` (`Text`), `TableSize` (`Point`) y
   `TableColumnMargin` / `TableRowMargin` (0.025) arman la tabla de textos;
   `ImportCSV` (+ clones) carga datos externos.
4. Los botones de la UI son entradas numéricas de un disparo: `AddPoint`,
   `AddCircle`, `AddTextBox` (+ clones), `ImportCSV`. No se usan en un comp
   generado.
5. `GlobalPosition` (`Point`), `GlobalSize` (1), `GlobalTransformation` y
   `GlobalTransformationAspectRatio` (`Matrix`) mueven todo el grupo; el
   `Matrix` lo crea Resolve y no se escribe como número.
6. Canvas: `Width` 1920 / `Height` 1080 con `UseFrameFormatSettings = 1` en el
   volcado (usar `0` con el frame real al importar suelto).
7. `Background` (1), `Red`/`Green`/`Blue`/`Alpha` (0) son el color de fondo de
   la tabla.

## Ejemplo mínimo

```lua
```lua
MultiText1 = MultiText {
    Inputs = {
        Width = Input { Value = 1920, },
        Height = Input { Value = 1080, },
        UseFrameFormatSettings = Input { Value = 0, },
        TextEnabled1 = Input { Value = 1, },
        ["Text1.StyledText"] = Input { Value = "Text 1", },
        ["Text1.Font"] = Input { Value = "Open Sans", },
        ["Text1.Style"] = Input { Value = "Semibold", },
        ["Text1.Size"] = Input { Value = 0.08, },
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
}
```
```

## Uso en NodeSign

NodeSign emite `TextPlus` (una capa = un nodo) y nunca `MultiText`: para
un lower third con líneas separadas ya genera un nodo por capa de texto, que
es más fácil de animar que las ranuras internas de este nodo.

## Errores comunes

- Escribir `StyledText` en la raíz: la raíz no lo tiene, va en
  `Text1.StyledText`.
- Tocar `TextOrder` a mano: es un `ScriptVal` que Resolve mantiene.
- Confundir `Text1.Size` con el `Layout Size`: el primero es el tamaño de la
  fuente, el segundo escala el layout.

## Referencias

- Volcado de `Inputs` de Resolve 21 incluido más abajo.
- [README de la enciclopedia](../README.md) para coordenadas y resolución.
- [wiring-rules.md](../wiring-rules.md) para conexiones y `EffectMask`.

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `AddCircle` | Circle | `Number` | `nil` | `0` | No |
| `AddCircleClone1` | Circle | `Number` | `nil` | `0` | No |
| `AddCircleClone2` | Circle | `Number` | `nil` | `0` | No |
| `AddCircleClone3` | Circle | `Number` | `nil` | `0` | No |
| `AddPoint` | Point | `Number` | `nil` | `0` | No |
| `AddPointClone1` | Point | `Number` | `nil` | `0` | No |
| `AddPointClone2` | Point | `Number` | `nil` | `0` | No |
| `AddPointClone3` | Point | `Number` | `nil` | `0` | No |
| `AddTextBox` | Text Box | `Number` | `nil` | `0` | No |
| `AddTextBoxClone1` | Text Box | `Number` | `nil` | `0` | No |
| `AddTextBoxClone2` | Text Box | `Number` | `nil` | `0` | No |
| `AddTextBoxClone3` | Text Box | `Number` | `nil` | `0` | No |
| `Alpha` | Alpha | `Number` | `nil` | `0` | No |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `Background` | Background | `Number` | `nil` | `1` | No |
| `BaseLayerName` | Main Layer Name | `FuID` | `nil` | `` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank5` |  | `Number` | `nil` | `0` | No |
| `Blue` | Blue | `Number` | `nil` | `0` | No |
| `CenterBias` | Center Bias | `Number` | `nil` | `0` | No |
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
| `GlobalPosition` | Global Position | `Point` | `nil` | `table` | No |
| `GlobalSize` | Global Size | `Number` | `nil` | `1` | No |
| `GlobalTransformation` | Global Transformation | `Matrix` | `nil` | `Matrix` | No |
| `GlobalTransformationAspectRatio` | Global Transformation Aspect Ratio | `Matrix` | `nil` | `Matrix` | No |
| `Green` | Green | `Number` | `nil` | `0` | No |
| `Height` | Height | `Number` | `nil` | `1080` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `ImageNest` | Image | `Number` | `nil` | `1` | No |
| `ImportCSV` | CSV | `Number` | `nil` | `0` | No |
| `ImportCSVClone1` | CSV | `Number` | `nil` | `0` | No |
| `ImportCSVClone2` | CSV | `Number` | `nil` | `0` | No |
| `ImportCSVClone3` | CSV | `Number` | `nil` | `0` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `Layout` | Layout | `Number` | `nil` | `1` | No |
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
| `Red` | Red | `Number` | `nil` | `0` | No |
| `SampleSpread` | Sample Spread | `Number` | `nil` | `1` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `ShutterAngle` | Shutter Angle | `Number` | `nil` | `180` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `Table` | Table | `Number` | `nil` | `1` | No |
| `TableColumnMargin` | Table Column Margin | `Number` | `nil` | `0.025` | No |
| `TableFile` | Table File | `Text` | `nil` | `` | No |
| `TableIndices` | Table Indices | `ScriptVal` | `nil` | `nil` | No |
| `TableRowMargin` | Table Row Margin | `Number` | `nil` | `0.025` | No |
| `TableSelection` | Table Selection | `Number` | `nil` | `0` | No |
| `TableSize` | Table Size | `Point` | `nil` | `table` | No |
| `Text1.AdaptThicknessToPerspective` | Adapt to Perspective | `Number` | `nil` | `0` | No |
| `Text1.AdvancedControlsNest` | Advanced Controls | `Number` | `nil` | `0` | No |
| `Text1.AlignLayersH` | Horizontal Align Layer | `Number` | `nil` | `0` | No |
| `Text1.AlignLayersNest` | Align Layer | `Number` | `nil` | `0` | No |
| `Text1.AlignLayersV` | Vertical Align Layer | `Number` | `nil` | `0` | No |
| `Text1.AlignType` | Align To | `FuID` | `nil` | `Frame` | No |
| `Text1.Alpha` | Alpha 1 | `Number` | `nil` | `1` | No |
| `Text1.Alpha1` | Alpha 1 | `Number` | `nil` | `1` | No |
| `Text1.Alpha2` | Alpha 2 | `Number` | `nil` | `1` | No |
| `Text1.Alpha3` | Alpha 3 | `Number` | `nil` | `1` | No |
| `Text1.AngleX` | Layout Angle X | `Number` | `nil` | `0` | No |
| `Text1.AngleY` | Layout Angle Y | `Number` | `nil` | `0` | No |
| `Text1.AngleZ` | Layout Angle Z | `Number` | `nil` | `0` | No |
| `Text1.ApplyMode` | Apply Mode | `FuID` | `nil` | `Normal` | No |
| `Text1.Blue` | Blue 1 | `Number` | `nil` | `1` | No |
| `Text1.Blue1` | Blue 1 | `Number` | `nil` | `1` | No |
| `Text1.Blue2` | Blue 2 | `Number` | `nil` | `0` | No |
| `Text1.Blue3` | Blue 3 | `Number` | `nil` | `0` | No |
| `Text1.BurnIn` | Burn In | `Number` | `nil` | `0` | No |
| `Text1.Center` | Layout Center | `Point` | `nil` | `table` | No |
| `Text1.CenterZ` | Layout Center Z | `Number` | `nil` | `0` | No |
| `Text1.CharacterLevelStyling` | Character Level Styling | `StyledText` | `nil` | `` | No |
| `Text1.CharacterLevelStylingBase` | Character Level Styling Base | `StyledText` | `nil` | `` | No |
| `Text1.CharacterSpacing` | Character Spacing | `Number` | `nil` | `1` | No |
| `Text1.CleanIntersections` | Clean Intersections | `Number` | `nil` | `0` | No |
| `Text1.ClearAllKerning` | Clear All | `Number` | `nil` | `0` | No |
| `Text1.ClearAllPlacement` | Clear All | `Number` | `nil` | `0` | No |
| `Text1.ClearAllStyling` | Clear All Character Styling | `Number` | `nil` | `0` | No |
| `Text1.ClearSelectedKerning` | Clear Selected | `Number` | `nil` | `0` | No |
| `Text1.ClearSelectedPlacement` | Clear Selected | `Number` | `nil` | `0` | No |
| `Text1.ClearSelectedStyling` | Clear Selected Character Styling | `Number` | `nil` | `0` | No |
| `Text1.Clip` | Clip to Text Box | `Number` | `nil` | `0` | No |
| `Text1.ClipCharactersBehindCamera` | Clip Characters Behind Camera | `Number` | `nil` | `1` | No |
| `Text1.ColorPalette` | Color Palette | `Number` | `nil` | `0` | No |
| `Text1.Direction` | Direction | `Number` | `nil` | `0` | No |
| `Text1.Enable1` | Enable 1 | `Number` | `nil` | `1` | No |
| `Text1.Enable2` | Enable 2 | `Number` | `nil` | `0` | No |
| `Text1.Enable3` | Enable 3 | `Number` | `nil` | `0` | No |
| `Text1.FillNest` | Fill | `Number` | `nil` | `1` | No |
| `Text1.FitCharacters` | Fit Characters | `Number` | `nil` | `1` | No |
| `Text1.Font` | Font | `Text` | `nil` | `Open Sans` | No |
| `Text1.FontNest` | Font | `Number` | `nil` | `1` | No |
| `Text1.ForceMonospaced` | Force Monospaced | `Number` | `nil` | `0` | No |
| `Text1.Gain` | Gain | `Number` | `nil` | `1` | No |
| `Text1.Green` | Green 1 | `Number` | `nil` | `1` | No |
| `Text1.Green1` | Green 1 | `Number` | `nil` | `1` | No |
| `Text1.Green2` | Green 2 | `Number` | `nil` | `0` | No |
| `Text1.Green3` | Green 3 | `Number` | `nil` | `0` | No |
| `Text1.HAlignment` | H Alignment | `Number` | `nil` | `1` | No |
| `Text1.HorizontalJustificationCenter` | Horizontal Anchor Mode | `Number` | `nil` | `0` | No |
| `Text1.HorizontalJustificationLeft` | Horizontal Anchor Mode | `Number` | `nil` | `0` | No |
| `Text1.HorizontalJustificationRight` | Horizontal Anchor Mode | `Number` | `nil` | `0` | No |
| `Text1.HorizontalLeftCenterRight` | H Anchor | `Number` | `nil` | `0` | No |
| `Text1.HorizontallyJustified` | H Justify | `Number` | `nil` | `0` | No |
| `Text1.IndentDecrease` | Indent | `Number` | `nil` | `0` | No |
| `Text1.IndentIncrease` | Indent | `Number` | `nil` | `0` | No |
| `Text1.IndentStep` | Indentation Step | `Number` | `nil` | `0.1` | No |
| `Text1.IndentUnit` | Indentation | `Number` | `nil` | `0` | No |
| `Text1.JoinStyle` | Join Style | `Number` | `nil` | `1` | No |
| `Text1.Justification` | Justification | `Number` | `nil` | `5` | No |
| `Text1.JustifyAll` | Justify All | `Number` | `nil` | `0` | No |
| `Text1.KerningSeparator` |  | `Number` | `nil` | `0` | No |
| `Text1.LayoutHeaderNest` | Text 1  | `Number` | `nil` | `1` | No |
| `Text1.LayoutHeight` | Layout Height | `Number` | `nil` | `0.5` | No |
| `Text1.LayoutNest` | Layout | `Number` | `nil` | `1` | No |
| `Text1.LayoutRotationNest` | Rotation | `Number` | `nil` | `0` | No |
| `Text1.LayoutSize` | Layout Size | `Number` | `nil` | `1` | No |
| `Text1.LayoutType` | Layout Type | `Number` | `nil` | `0` | No |
| `Text1.LayoutWidth` | Layout Width | `Number` | `nil` | `0.5` | No |
| `Text1.LineDirection` | Line Direction | `Number` | `nil` | `0` | No |
| `Text1.LineSpacing` | Line Spacing | `Number` | `nil` | `1` | No |
| `Text1.LineStyle` | Line Style | `Number` | `nil` | `0` | No |
| `Text1.ManualFontKerning` | Manual Kerning | `StyledText` | `nil` | `` | No |
| `Text1.ManualFontPlacement` | Manual Positioning | `StyledText` | `nil` | `` | No |
| `Text1.MergeNest` | Merge | `Number` | `nil` | `0` | No |
| `Text1.MergeOperator` | Merge Operator | `FuID` | `nil` | `Over` | No |
| `Text1.MiterLimit` | Miter Limit | `Number` | `nil` | `10` | No |
| `Text1.Nest` | Text 1  | `Number` | `nil` | `1` | No |
| `Text1.Opacity1` | Opacity 1 | `Number` | `nil` | `1` | No |
| `Text1.Opacity2` | Opacity 2 | `Number` | `nil` | `1` | No |
| `Text1.Opacity3` | Opacity 3 | `Number` | `nil` | `1` | No |
| `Text1.Orientation` | Orientation | `Number` | `nil` | `0` | No |
| `Text1.OutlineNest` | Outline | `Number` | `nil` | `0` | No |
| `Text1.OutsideOnly` | Outside Only | `Number` | `nil` | `0` | No |
| `Text1.ParagraphNEst` | Paragraph | `Number` | `nil` | `1` | No |
| `Text1.Perspective` | Layout Perspective | `Number` | `nil` | `1` | No |
| `Text1.Pivot` | Layout Pivot | `Point` | `nil` | `table` | No |
| `Text1.PivotZ` | Layout Pivot Z | `Number` | `nil` | `0` | No |
| `Text1.ReadingDirection` | Reading Direction | `Number` | `nil` | `0` | No |
| `Text1.Red` | Red 1 | `Number` | `nil` | `1` | No |
| `Text1.Red1` | Red 1 | `Number` | `nil` | `1` | No |
| `Text1.Red2` | Red 2 | `Number` | `nil` | `1` | No |
| `Text1.Red3` | Red 3 | `Number` | `nil` | `0` | No |
| `Text1.RotationOrder` | Order | `Number` | `nil` | `0` | No |
| `Text1.Scroll` | Scroll | `Number` | `nil` | `0` | No |
| `Text1.ScrollNest` | Scroll | `Number` | `nil` | `0` | No |
| `Text1.ScrollPosition` | Scroll position | `Number` | `nil` | `0.5` | No |
| `Text1.SeparatorOutline` |  | `Number` | `nil` | `0` | No |
| `Text1.SeparatorShadow` |  | `Number` | `nil` | `0` | No |
| `Text1.ShadingNest` | Text 1  | `Number` | `nil` | `1` | No |
| `Text1.ShadowNest` | Shadow | `Number` | `nil` | `0` | No |
| `Text1.ShadowPosition` | Shadow Position | `Point` | `nil` | `table` | No |
| `Text1.Size` | Size | `Number` | `nil` | `0.08` | No |
| `Text1.Softness1` | Softness | `Number` | `nil` | `0` | No |
| `Text1.Softness2` | Softness | `Number` | `nil` | `0` | No |
| `Text1.Softness3` | Softness | `Number` | `nil` | `1` | No |
| `Text1.SoftnessBlend1` | Softness Blend 1 | `Number` | `nil` | `1` | No |
| `Text1.SoftnessBlend2` | Softness Blend 2 | `Number` | `nil` | `1` | No |
| `Text1.SoftnessBlend3` | Softness Blend 3 | `Number` | `nil` | `1` | No |
| `Text1.SoftnessGlow1` | Softness Glow 1 | `Number` | `nil` | `0` | No |
| `Text1.SoftnessGlow2` | Softness Glow 2 | `Number` | `nil` | `0` | No |
| `Text1.SoftnessGlow3` | Softness Glow 3 | `Number` | `nil` | `0` | No |
| `Text1.SoftnessX1` | Softness X 1 | `Number` | `nil` | `0` | No |
| `Text1.SoftnessX2` | Softness X 2 | `Number` | `nil` | `0` | No |
| `Text1.SoftnessX3` | Softness X 3 | `Number` | `nil` | `5` | No |
| `Text1.SoftnessY1` | Softness Y 1 | `Number` | `nil` | `0` | No |
| `Text1.SoftnessY2` | Softness Y 2 | `Number` | `nil` | `0` | No |
| `Text1.SoftnessY3` | Softness Y 3 | `Number` | `nil` | `5` | No |
| `Text1.SplitLigatures` | Style Can Split Ligatures | `Number` | `nil` | `0` | No |
| `Text1.Strikeout` | Strikeout | `Number` | `nil` | `0` | No |
| `Text1.Style` | Style | `Text` | `nil` | `Semibold` | No |
| `Text1.StyledText` | Styled Text | `Text` | `nil` | `Text 1` | No |
| `Text1.StylisticSet` | Stylistic Set | `Number` | `nil` | `0` | No |
| `Text1.SubtractiveAdditive` | Subtractive/Additive | `Number` | `nil` | `1` | No |
| `Text1.Tab1Alignment` | Tab 1 Alignment | `Number` | `nil` | `0` | No |
| `Text1.Tab1Position` | Tab 1 Position | `Number` | `nil` | `0.125` | No |
| `Text1.Tab2Alignment` | Tab 2 Alignment | `Number` | `nil` | `0` | No |
| `Text1.Tab2Position` | Tab 2 Position | `Number` | `nil` | `0.25` | No |
| `Text1.Tab3Alignment` | Tab 3 Alignment | `Number` | `nil` | `0` | No |
| `Text1.Tab3Position` | Tab 3 Position | `Number` | `nil` | `0.375` | No |
| `Text1.Tab4Alignment` | Tab 4 Alignment | `Number` | `nil` | `0` | No |
| `Text1.Tab4Position` | Tab 4 Position | `Number` | `nil` | `0.5` | No |
| `Text1.Tab5Alignment` | Tab 5 Alignment | `Number` | `nil` | `0` | No |
| `Text1.Tab5Position` | Tab 5 Position | `Number` | `nil` | `0.625` | No |
| `Text1.Tab6Alignment` | Tab 6 Alignment | `Number` | `nil` | `0` | No |
| `Text1.Tab6Position` | Tab 6 Position | `Number` | `nil` | `0.75` | No |
| `Text1.Tab7Alignment` | Tab 7 Alignment | `Number` | `nil` | `0` | No |
| `Text1.Tab7Position` | Tab 7 Position | `Number` | `nil` | `0.875` | No |
| `Text1.Tab8Alignment` | Tab 8 Alignment | `Number` | `nil` | `0` | No |
| `Text1.Tab8Position` | Tab 8 Position | `Number` | `nil` | `1` | No |
| `Text1.TextNest` | Text | `Number` | `nil` | `1` | No |
| `Text1.Thickness` | Thickness | `Number` | `nil` | `0.02` | No |
| `Text1.Underline` | Underline | `Number` | `nil` | `0` | No |
| `Text1.UnderlinePosition` | Underline Position | `Number` | `nil` | `0` | No |
| `Text1.UseFontKerning` | Use Font Kerning | `Number` | `nil` | `1` | No |
| `Text1.UseLigatures` | Use Ligatures | `Number` | `nil` | `1` | No |
| `Text1.VAlignment` | V Alignment | `Number` | `nil` | `1` | No |
| `Text1.VerticalJustificationBottom` | Vertical Anchor Mode | `Number` | `nil` | `0` | No |
| `Text1.VerticalJustificationCenter` | Vertical Anchor Mode | `Number` | `nil` | `0` | No |
| `Text1.VerticalJustificationTop` | Vertical Anchor Mode | `Number` | `nil` | `0` | No |
| `Text1.VerticalTopCenterBottom` | V Anchor | `Number` | `nil` | `0` | No |
| `Text1.VerticallyJustified` | V Justify | `Number` | `nil` | `0` | No |
| `Text1.Wrap` | Wrap to Text Box | `Number` | `nil` | `1` | No |
| `TextDelete1` |  | `Number` | `nil` | `0` | No |
| `TextDelete1Clone1` |  | `Number` | `nil` | `0` | No |
| `TextDelete1Clone2` |  | `Number` | `nil` | `0` | No |
| `TextDelete1Clone3` |  | `Number` | `nil` | `0` | No |
| `TextEnabled1` | TextEnabled1 | `Number` | `nil` | `1` | No |
| `TextEnabled1Clone1` | TextEnabled1 | `Number` | `nil` | `1` | No |
| `TextEnabled1Clone2` | TextEnabled1 | `Number` | `nil` | `1` | No |
| `TextEnabled1Clone3` | TextEnabled1 | `Number` | `nil` | `1` | No |
| `TextLocked1` |  | `Number` | `nil` | `0` | No |
| `TextLocked1Clone1` |  | `Number` | `nil` | `0` | No |
| `TextLocked1Clone2` |  | `Number` | `nil` | `0` | No |
| `TextLocked1Clone3` |  | `Number` | `nil` | `0` | No |
| `TextName1` | Text 1 | `Text` | `nil` | `Text 1` | No |
| `TextName1Clone1` | Text 1 | `Text` | `nil` | `Text 1` | No |
| `TextName1Clone2` | Text 1 | `Text` | `nil` | `Text 1` | No |
| `TextName1Clone3` | Text 1 | `Text` | `nil` | `Text 1` | No |
| `TextOrder` | Text Order | `ScriptVal` | `nil` | `table` | No |
| `TextOrderClone1` | Text Order | `ScriptVal` | `nil` | `table` | No |
| `TextOrderClone2` | Text Order | `ScriptVal` | `nil` | `table` | No |
| `TextOrderClone3` | Text Order | `ScriptVal` | `nil` | `table` | No |
| `TextReset1` |  | `Number` | `nil` | `0` | No |
| `TextReset1Clone1` |  | `Number` | `nil` | `0` | No |
| `TextReset1Clone2` |  | `Number` | `nil` | `0` | No |
| `TextReset1Clone3` |  | `Number` | `nil` | `0` | No |
| `TextSelection` | Text Selection | `Number` | `nil` | `1` | No |
| `TextSelectionClone1` | Text Selection | `Number` | `nil` | `1` | No |
| `TextSelectionClone2` | Text Selection | `Number` | `nil` | `1` | No |
| `TextSelectionClone3` | Text Selection | `Number` | `nil` | `1` | No |
| `TextValue1` |  | `Text` | `nil` | `Text 1` | No |
| `TextValue1Clone1` |  | `Text` | `nil` | `Text 1` | No |
| `TextValue1Clone2` |  | `Text` | `nil` | `Text 1` | No |
| `TextValue1Clone3` |  | `Text` | `nil` | `Text 1` | No |
| `UseFrameFormatSettings` | Auto Resolution | `Number` | `nil` | `1` | No |
| `Width` | Width | `Number` | `nil` | `1920` | No |

---
