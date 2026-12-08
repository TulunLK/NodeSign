# `MatteControl`

**Clase Lua:** `MatteControl` · **Nombre de ejemplo:** `MatteControl1`

Trabaja el matte de una imagen compuesta: lo invierte, lo combina con otro matte,
lo contrae o expande, le aplica blur/gamma, recorta el fringe, limpia spill y
permite garbage matte y solid matte. Es el nodo de "afinar el recorte" después de
un chroma key.

- Clase Lua: `MatteControl`
- Canales: `Output` (imagen)
- Entradas de imagen: `Background`, `Foreground` · Máscara: `EffectMask`
- Mattes adicionales: `Garbage.Matte`, `Solid.Matte` (ambos `Mask`)
- **Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
  (2026-12-08)

## Lo que hay que saber antes de escribir el nodo

1. `Background` y `Foreground` son dos imágenes, igual que en `Merge`; el matte
   que se retoca es el alfa del resultado.
2. Los dos mattes auxiliares están en **grupos**, no en la raíz:
   - `Garbage.Matte` (`Mask`) con `Garbage.MaskChannel`, `Garbage.MaskLow`,
     `Garbage.MaskHigh`, `Garbage.MaskClipBlack`, `Garbage.MaskClipWhite`,
     `Garbage.MaskFit`, `Garbage.MaskInverted`, `Garbage.MaskNest`.
   - `Solid.Matte` (`Mask`) con la misma familia `Solid.Mask*` (el "solid matte"
     rellena el interior de un matte hueco).
   Ambos vienen desactivados (`MaskNest = 0`).
3. `Matte` (`Number`, `1`) escala la opacidad global del matte; `MatteCombine`
   (0) y `CombineOp` (0) eligen cómo se combina con el matte existente, y
   `MultiplyGarbageMatte = 1` hace que el garbage matte multiplique el resultado.
4. `MatteBlur` (0), `MatteContractExpand` (0, negativo contrae / positivo
   expande) y `MatteGamma` (1) son los tres ajustes de forma del matte;
   `LowMatteThreshold` (0) y `High` (1) son el rango de recorte.
5. `InvertMatte` (0) invierte; `PostMultiplyImage` (0) multiplica la imagen por
   el matte nuevo al salir.
6. `Passes = 4` indica las pasadas de la operación de contract/expand.
7. Fringe: `FringeSize` (0), `FringeGamma` (1), `FringeShape` (1) y
   `RestoreFringe` (0) para devolver el borde original después de ajustar.
8. Spill: `SpillSuppression` (0), `SpillColor` (0) y `SpillMethod` (0). Los
   canales de anáglifo (`RedCyan`, `GreenMagenta`, `BlueYellow`) vienen en 0.
9. **Dos detalles que lo diferencian del resto:** `Filter = "Fast Gaussian"`
   (como las máscaras) y `ClippingMode = "Frame"` (no `None`).
10. `UseGPU = 1`; no hay `UseFrameFormatSettings`/`Width`/`Height`.

## Ejemplo mínimo

```lua
Limpieza = MatteControl {
    Inputs = {
        Matte = 1,
        InvertMatte = 0,
        MatteBlur = 0,
        MatteContractExpand = 0,
        MatteGamma = 1,
        Filter = "Fast Gaussian",
        ClippingMode = "Frame",
        MaskChannel = 3,
    },
}
Limpieza.Background = Input { SourceOp = "Fondo", Source = "Output" }
Limpieza.Foreground = Input { SourceOp = "Key", Source = "Output" }
```

## Uso en NodeSign

NodeSign **no** emite `MatteControl`. El vidrio y las formas nativas controlan el
alfa con máscaras (`EffectMask`) y `Merge`; `MatteControl` sería el nodo para
retocar un recorte exportado desde una imagen con transparencia.

## Errores comunes

- Conectar un matte a `Background`/`Foreground` en vez de a
  `Garbage.Matte`/`Solid.Matte` (la clave lleva el prefijo del grupo).
- Esperar que `Solid.Matte` recorte sin activar `Solid.MaskNest = 1`.
- Usar `MatteContractExpand` con valores grandes: se calcula en pasadas
  (`Passes`) y se degrada el borde.

## Referencias

- [merge.md](merge.md) — composición de dos imágenes.
- [channel-boolean.md](channel-boolean.md) — remapeo de canales y mattes.
- [../wiring-rules.md](../wiring-rules.md) — patrones de conexión.

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `Background` | Background | `Image` | `nil` | `nil` | No |
| `Background_LayerSelect` | Background Layer | `FuID` | `nil` | `:Auto` | No |
| `Blank1` |  | `Number` | `nil` | `0` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank4` |  | `Number` | `nil` | `0` | No |
| `Blank6` |  | `Number` | `nil` | `0` | No |
| `Blend` | Blend | `Number` | `nil` | `1` | No |
| `BlueYellow` | Blue/Yellow | `Number` | `nil` | `0` | No |
| `ClippingMode` | Clipping Mode | `FuID` | `nil` | `Frame` | No |
| `CombineOp` | Combine Op | `Number` | `nil` | `0` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `CorrectEdges` | Correct Edges | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `Filter` | Filter | `FuID` | `nil` | `Fast Gaussian` | No |
| `FitMask` | Fit Mask | `FuID` | `nil` | `Crop` | No |
| `Foreground` | Foreground | `Image` | `nil` | `nil` | No |
| `Foreground_LayerSelect` | Foreground Layer | `FuID` | `nil` | `:Auto` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `FringeGamma` | Fringe Gamma | `Number` | `nil` | `1` | No |
| `FringeShape` | Fringe Shape | `Number` | `nil` | `1` | No |
| `FringeSize` | Fringe Size | `Number` | `nil` | `0` | No |
| `Garbage.MaskBlank` |  | `Number` | `nil` | `0` | No |
| `Garbage.MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `Garbage.MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `Garbage.MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `Garbage.MaskFit` | Fit | `FuID` | `nil` | `Crop` | No |
| `Garbage.MaskHigh` | High | `Number` | `nil` | `1` | No |
| `Garbage.MaskInverted` | Invert | `Number` | `nil` | `0` | No |
| `Garbage.MaskLow` | Low | `Number` | `nil` | `0` | No |
| `Garbage.MaskNest` | Garbage Matte | `Number` | `nil` | `0` | No |
| `Garbage.Matte` | Garbage Matte | `Mask` | `nil` | `nil` | No |
| `Garbage.Matte_LayerSelect` | Garbage Matte Layer | `FuID` | `nil` | `:Auto` | No |
| `GreenMagenta` | Green/Magenta | `Number` | `nil` | `0` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `High` | High | `Number` | `nil` | `1` | No |
| `InvertMatte` | Invert Matte | `Number` | `nil` | `0` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `LowMatteThreshold` | Low | `Number` | `nil` | `0` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MaterialID` | Material ID | `Number` | `nil` | `0` | No |
| `Matte` | Matte | `Number` | `nil` | `1` | No |
| `MatteBlur` | Blur | `Number` | `nil` | `0` | No |
| `MatteCombine` | Combine | `Number` | `nil` | `0` | No |
| `MatteContractExpand` | Contract / Expand | `Number` | `nil` | `0` | No |
| `MatteGamma` | Gamma | `Number` | `nil` | `1` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `MultiplyGarbageMatte` | Multiply Garbage Matte | `Number` | `nil` | `1` | No |
| `ObjectID` | Object ID | `Number` | `nil` | `0` | No |
| `Passes` | Num Passes | `Number` | `nil` | `4` | No |
| `PostMultiplyImage` | Post Multiply Image | `Number` | `nil` | `0` | No |
| `ProcessAlpha` | Process Alpha | `Number` | `nil` | `1` | No |
| `ProcessBlue` | Process Blue | `Number` | `nil` | `1` | No |
| `ProcessGreen` | Process Green | `Number` | `nil` | `1` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table` | No |
| `ProcessRed` | Process Red | `Number` | `nil` | `1` | No |
| `ProcessWhenBlendIs00` | Process when Blend is 0.0 | `Number` | `nil` | `0` | No |
| `RedCyan` | Red/Cyan | `Number` | `nil` | `0` | No |
| `RestoreFringe` | Restore Fringe | `Number` | `nil` | `0` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `Solid.MaskBlank` |  | `Number` | `nil` | `0` | No |
| `Solid.MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `Solid.MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `Solid.MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `Solid.MaskFit` | Fit | `FuID` | `nil` | `Crop` | No |
| `Solid.MaskHigh` | High | `Number` | `nil` | `1` | No |
| `Solid.MaskInverted` | Invert | `Number` | `nil` | `0` | No |
| `Solid.MaskLow` | Low | `Number` | `nil` | `0` | No |
| `Solid.MaskNest` | Solid Matte | `Number` | `nil` | `0` | No |
| `Solid.Matte` | Solid Matte | `Mask` | `nil` | `nil` | No |
| `Solid.Matte_LayerSelect` | Solid Matte Layer | `FuID` | `nil` | `:Auto` | No |
| `SpillColor` | Spill Color | `Number` | `nil` | `0` | No |
| `SpillMethod` | Spill Method | `Number` | `nil` | `0` | No |
| `SpillSuppression` | Spill Suppression | `Number` | `nil` | `0` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `UseMaterial` | Use Material | `Number` | `nil` | `0` | No |
| `UseObject` | Use Object | `Number` | `nil` | `0` | No |
