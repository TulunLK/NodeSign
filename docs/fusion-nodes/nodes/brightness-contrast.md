# `BrightnessContrast`

**Clase Lua:** `BrightnessContrast` · **Nombre de ejemplo:** `BrightnessContrast1`

Ajuste de niveles y color por canal sobre una sola imagen de entrada. Es un nodo **serial** (`Input`), no un compositor: no tiene `Background`/`Foreground` y no expone resolución propia.

- **Canales:** `Output` (imagen).
- **Entrada de imagen:** `Input` + `Input_LayerSelect`.
- **Máscara:** `EffectMask` + `EffectMask_LayerSelect`.
- **Sin resolución propia:** no trae `Width`, `Height` ni `UseFrameFormatSettings`; hereda el formato de la entrada.

**Ficha verificada** con el volcado completo de `Inputs` de Resolve 21 (2026-12-08).

## Lo que hay que saber antes de escribir el nodo

1. **La corrección es un conjunto de 6 números, no una curva**: `Brightness` (0), `Contrast` (1), `Gain` (1), `Gamma` (1), `Lift` (0) y `Saturation` (1), más `Low` (0) y `High` (1) que recortan el rango de entrada antes de la corrección. Los defaults son neutros: `Gain`/`Gamma`/`High`/`Saturation` en 1 y el resto en 0.
2. **`Red`/`Green`/`Blue`/`Alpha` son multiplicadores por canal**, todos en 1 por defecto y `Alpha` en 0; no son colores. Sirven para tocar un canal solo sin pasar por `ColorCorrector`.
3. **`ClipBlack`/`ClipWhite` valen 0** y son recortes de salida independientes del rango `Low`/`High`. `Direction` (0) cambia el sentido del ajuste; su semántica exacta no está documentada en el volcado, no la inventes.
4. **`PreDividePostMultiply = 0`**: el nodo respeta la convención de alfa premultiplicado de la entrada; activalo solo si la imagen viene de un `Loader` con alfa no premultiplicado.
5. **`ClippingMode = "None"`** (no `Frame`, a diferencia de `Blur`/`MatteControl`): la imagen se recorta por su propio bounding box, no por el del formato.
6. **Sin contexto de máscara**: las máscaras que le conectes necesitan `MaskWidth`/`MaskHeight`/`PixelAspect` (ver [`../README.md`](../README.md)), pero este nodo no los emite.

## Ejemplo mínimo

```lua
BrightnessContrast1 = BrightnessContrast {
    Inputs = {
        Input = Input { SourceOp = "Text1", Source = "Output", },
        Brightness = 0.0,
        Contrast = 0.0,
        Gain = 1.0,
        Gamma = 1.0,
        Lift = 0.0,
        Saturation = 1.0,
        Low = 0.0,
        High = 1.0,
        Red = 1.0,
        Green = 1.0,
        Blue = 1.0,
        Alpha = 0.0,
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
}
```

## Uso en NodeSign

NodeSign **no** emite `BrightnessContrast`. El generador solo produce `Blur`, `Glow`, `Displace` y `SoftGlow` (vidrio) y `DropShadow`; un ajuste de niveles se agrega a mano en Fusion o se inyecta con `--effect` si hay una macro de Reactor instalada.

## Errores comunes

- Confundir `Contrast` con 1: el default es **0**, no 1. Poner `Contrast = 1` duplica el contraste de la imagen.
- Escribir `Red`/`Green`/`Blue` como color `{1, 1, 1}`: son `Number`.
- Esperar que recorte al formato del comp: `ClippingMode = "None"` recorta al bounding box de la imagen; para eso está el `Merge` siguiente.

## Referencias

- [`../wiring-rules.md`](../wiring-rules.md) — patrón serie `Input = Input { … }`.
- [`../compositing-and-effects.md`](../compositing-and-effects.md) — efectos y cadenas de vidrio.
- [`../README.md`](../README.md) — coordenadas, resolución y normalización.
- Manual de DaVinci Resolve 21, capítulo de nodos de color.

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `Alpha` | Alpha | `Number` | `nil` | `0` | No |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `Blank1` |  | `Number` | `nil` | `0` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank3` |  | `Number` | `nil` | `0` | No |
| `Blank4` |  | `Number` | `nil` | `0` | No |
| `Blend` | Blend | `Number` | `nil` | `1` | No |
| `Blue` | Blue | `Number` | `nil` | `1` | No |
| `Brightness` | Brightness | `Number` | `nil` | `0` | No |
| `ClipBlack` | Clip Black | `Number` | `nil` | `0` | No |
| `ClipWhite` | Clip White | `Number` | `nil` | `0` | No |
| `ClippingMode` | Clipping Mode | `FuID` | `nil` | `None` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `Contrast` | Contrast | `Number` | `nil` | `0` | No |
| `CorrectEdges` | Correct Edges | `Number` | `nil` | `0` | No |
| `Direction` | Direction | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `FitMask` | Fit Mask | `FuID` | `nil` | `Crop` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `Gain` | Gain | `Number` | `nil` | `1` | No |
| `Gamma` | Gamma | `Number` | `nil` | `1` | No |
| `Green` | Green | `Number` | `nil` | `1` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `High` | High | `Number` | `nil` | `1` | No |
| `Input` | Input | `Image` | `nil` | `nil` | No |
| `Input_LayerSelect` | Input Layer | `FuID` | `nil` | `:Auto` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `Lift` | Lift | `Number` | `nil` | `0` | No |
| `Low` | Low | `Number` | `nil` | `0` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MaterialID` | Material ID | `Number` | `nil` | `0` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `ObjectID` | Object ID | `Number` | `nil` | `0` | No |
| `PreDividePostMultiply` | Pre-Divide / Post-Multiply | `Number` | `nil` | `0` | No |
| `ProcessAlpha` | Process Alpha | `Number` | `nil` | `1` | No |
| `ProcessBlue` | Process Blue | `Number` | `nil` | `1` | No |
| `ProcessGreen` | Process Green | `Number` | `nil` | `1` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table` | No |
| `ProcessRed` | Process Red | `Number` | `nil` | `1` | No |
| `ProcessWhenBlendIs00` | Process when Blend is 0.0 | `Number` | `nil` | `0` | No |
| `Red` | Red | `Number` | `nil` | `1` | No |
| `Saturation` | Saturation | `Number` | `nil` | `1` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `UseMaterial` | Use Material | `Number` | `nil` | `0` | No |
| `UseObject` | Use Object | `Number` | `nil` | `0` | No |
