# `Blur`

**Clase Lua:** `Blur` · **Nombre de ejemplo:** `Blur1`

Desenfoque gaussiano (o box) sobre la imagen. Serial por `Input`;
`XBlurSize`/`YBlurSize` en píxeles, con `LockXY` para atarlos. En el vidrio de
NodeSign se usa con `XBlurSize = 0`: el vidrio es refracción, no desenfoque.

- Clase Lua: `Blur`
- Canales: `Output` (imagen)
- Entrada de imagen: `Input` · Máscara: `EffectMask`
- **Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
  (2026-12-08)

## Lo que hay que saber antes de escribir el nodo

1. Es un nodo **serial**: la imagen entra por `Input`, no por `Background`.
   La conexión se escribe `["Input"] = Input { SourceOp = "Nodo", Source = "Output", }`.
2. `XBlurSize` y `YBlurSize` van en **píxeles**, no normalizados. `LockXY = 1`
   (default) hace que Fusion mantenga la proporción; para desenfoque anisotrópico
   ponelo en `0` y ajustá cada eje.
3. `Filter` es un `FuID` con `Fast Gaussian` por defecto; `Passes = 4` controla
   la calidad del desenfoque gaussiano (más pasadas, más suave y más lento).
4. `ClippingMode = Frame` en este nodo (el resto de los filtros de la familia
   trae `None`): el blur respeta el borde del frame.
5. `Red`/`Green`/`Blue`/`Alpha` (0..1) son multiplicadores por canal del efecto,
   no colores. Con `1` el blur aplica a todo.
6. No hay `UseFrameFormatSettings`/`Width`/`Height`: el tamaño de salida sigue al
   `Input`.

## Ejemplo mínimo

```lua
FondoBlur = Blur {
    Inputs = {
        ["Input"] = Input { SourceOp = "Fondo", Source = "Output", },
        XBlurSize = 24,
        YBlurSize = 24,
        LockXY = 1,
        Filter = Input { Value = FuID { "Fast Gaussian" }, },
        Passes = 4,
        Red = 1,
        Green = 1,
        Blue = 1,
        Alpha = 1,
    },
}
```

Sin `LockXY`, la forma corta usa claves entre corchetes:

```lua
FondoBlur = Blur {
    Inputs = {
        ["Input"] = Input { SourceOp = "Fondo", Source = "Output", },
        XBlurSize = 40,
        YBlurSize = 0,
    },
}
```

## Uso en NodeSign

`d2f/comp.py::glass_block()` emite un `Blur` dentro de la cadena de vidrio
(backdrop → `Glow` → `Blur` → `Displace`) con `XBlurSize` en píxeles y **0 por
defecto**, porque el vidrio es refracción: el desenfoque solo aparece si el
diseño trae un `glass.blur` explícito (se pasa como `radius_px` y se emite con
`round(radius_px, 2)`). También se usa en `SoftGlow`/efectos de Reactor vía
macros, donde el `Blur` viene dentro del grupo del macro.

## Errores comunes

1. Conectar a `Background`: `Blur` no tiene esa entrada.
2. Pasar el radio normalizado (0..0.1): el blur queda imperceptible; acá se mide
   en píxeles.
3. Usar `Blur` para "vidrio esmerilado": el vidrio de NodeSign se hace con
   `Displace` + máscara; un `XBlurSize` alto lo deja solo borroso.
4. Poner `Passes = 1` con radios grandes: aparecen bandas.

## Referencias

- [wiring-rules.md](../wiring-rules.md) — patrón serial `Input`.
- [compositing-and-effects.md](../compositing-and-effects.md) — cadena de vidrio.
- [merge.md](merge.md), [transform.md](transform.md).

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `Alpha` | Alpha | `Number` | `nil` | `1` | No |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `Blank1` |  | `Number` | `nil` | `0` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank4` |  | `Number` | `nil` | `0` | No |
| `Blank6` |  | `Number` | `nil` | `0` | No |
| `Blend` | Blend | `Number` | `nil` | `1` | No |
| `BlendClone` | Blend | `Number` | `nil` | `1` | No |
| `Blue` | Blue | `Number` | `nil` | `1` | No |
| `ClippingMode` | Clipping Mode | `FuID` | `nil` | `Frame` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `CorrectEdges` | Correct Edges | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `Filter` | Filter | `FuID` | `nil` | `Fast Gaussian` | No |
| `FitMask` | Fit Mask | `FuID` | `nil` | `Crop` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `Green` | Green | `Number` | `nil` | `1` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `Input` | Input | `Image` | `nil` | `nil` | No |
| `Input_LayerSelect` | Input Layer | `FuID` | `nil` | `:Auto` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `LockXY` | Lock X/Y | `Number` | `nil` | `1` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MaterialID` | Material ID | `Number` | `nil` | `0` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `ObjectID` | Object ID | `Number` | `nil` | `0` | No |
| `Passes` | Num Passes | `Number` | `nil` | `4` | No |
| `ProcessAlpha` | Process Alpha | `Number` | `nil` | `1` | No |
| `ProcessBlue` | Process Blue | `Number` | `nil` | `1` | No |
| `ProcessGreen` | Process Green | `Number` | `nil` | `1` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table` | No |
| `ProcessRed` | Process Red | `Number` | `nil` | `1` | No |
| `ProcessWhenBlendIs00` | Process when Blend is 0.0 | `Number` | `nil` | `0` | No |
| `Red` | Red | `Number` | `nil` | `1` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |
| `UseMaterial` | Use Material | `Number` | `nil` | `0` | No |
| `UseObject` | Use Object | `Number` | `nil` | `0` | No |
| `XBlurSize` | Blur Size | `Number` | `nil` | `1` | No |
| `YBlurSize` | Y Blur Size | `Number` | `nil` | `1` | No |
