# `ofx.com.blackmagicdesign.resolvefx.DropShadow`

**Clase Lua:** `ofx.com.blackmagicdesign.resolvefx.DropShadow` · **Nombre de ejemplo:** `DropShadow1`

Sombra paralela de ResolveFX. **No es un tool nativo de Fusion**: se instancia
con el id completo del plugin OpenFX, y sus entradas mezclan los parámetros del
OFX (`shadowAngle`, `ShadowDistance`, `shadowBlur`, `shadowColor*`,
`shadowStrength`) con el juego estándar de Fusion (`Blend`, `EffectMask`,
`Process*`, `SettingsNest`, scripts).

- Clase Lua: `ofx.com.blackmagicdesign.resolvefx.DropShadow`
- Canales: `Output` (imagen)
- Entrada de imagen: **`Source`** (OFX, no `Input`) · Máscara: `EffectMask`
- **Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
  (2026-12-08)

## Lo que hay que saber antes de escribir el nodo

1. La entrada de imagen se llama **`Source`**, no `Input`. La conexión se escribe
   `["Source"] = Input { SourceOp = "Nodo", Source = "Output", }`.
2. `shadowAngle` (Drop Angle) está en grados y se mide en espacio de pantalla,
   horario y con **Y hacia abajo** (igual que Figma). Con `dx`, `dy` en píxeles:
   `angle = atan2(dy, dx)` en grados **sin negar** `dy`. Negar `dy` manda la
   sombra arriba a la derecha.
3. `ShadowDistance` (Drop Distance) y `shadowBlur` (Blur) están **normalizados al
   ancho del frame**: `distancia_px / frame_w` y `blur_px / frame_w`. El default
   del dump (`0.05` / `0.55`) corresponde a 96 px / 1056 px en 1920 de ancho.
4. `shadowColorRed/Green/Blue` van 0..1 y `shadowStrength` 0..1 (default `0.5`);
   el alfa del color de la sombra es la fuerza, no hay `shadowColorAlpha`.
5. `blend` (minúscula) arranca en `0`, `blendIn` en `1` y `blendGroup` en `0`: son
   estados internos del OFX. No los uses como control de opacidad; para eso está
   `shadowStrength` y, si hace falta, el `Blend` estándar.
6. `resolvefxVersion` es un `Text` (`"2.1"`), no un número: escribilo entre
   comillas.
7. `UseGPU = 1` es válido; no existe `UseFrameFormatSettings`/`Width`/`Height`
   (el plugin usa el RoD del Source, salvo `AllowResize = 1`).

## Ejemplo mínimo

```lua
TituloShadow = ofx.com.blackmagicdesign.resolvefx.DropShadow {
    Inputs = {
        ["Source"] = Input { SourceOp = "Titulo", Source = "Output", },
        shadowStrength = 0.5,
        shadowAngle = 37.5,
        ShadowDistance = 0.005208,   -- 10 px / 1920
        shadowBlur = 0.010417,       -- 20 px / 1920
        shadowColorRed = 0,
        shadowColorGreen = 0,
        shadowColorBlue = 0,
        blendGroup = 0,
        blendIn = 1,
        blend = 0,
        resolvefxVersion = "2.1",
    },
}
```

## Uso en NodeSign

`d2f/comp.py::shadow_block()` emite este nodo cuando una capa tiene un efecto de
sombra (`dropShadow`/`DROP_SHADOW`) visible. Nombra el nodo `<capa>Shadow`,
parte de `SHADOW_DEFAULTS` y escribe:

- `shadowAngle = atan2(dy, dx)` en grados (sin negar `dy`),
- `ShadowDistance = hypot(dx, dy) / frame_w`,
- `shadowBlur = blur / frame_w`,
- `shadowStrength` = alfa del color, `shadowColorRed/Green/Blue` = color Figma,
- `Source` = `<capa>/Output`.

Si además hay un `--effect`, la cadena del efecto se aplica **después** de la
sombra (la sombra toma el nodo de la capa y el efecto parte de la salida de la
sombra).

## Errores comunes

1. Conectar a `Input` en vez de `Source`: el nodo queda sin imagen.
2. Escribir `DropShadow` como clase: no existe; hace falta el id OFX completo.
3. Poner la distancia o el blur en píxeles: se ven como sombras gigantes
   (0.05 equivale a 96 px en 1920).
4. Negar `dy` al calcular `shadowAngle`: la sombra sale en el cuadrante opuesto.
5. Escribir `resolvefxVersion = 2.1`: es `Text`, va entre comillas.

## Referencias

- [wiring-rules.md](../wiring-rules.md) — conexiones `Input`/`Source` y `EffectMask`.
- [compositing-and-effects.md](../compositing-and-effects.md) — sombras y Merge.
- [merge.md](merge.md) — composición de la capa con su sombra.

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `AllowResize` | Use plugin RoD for output size | `Number` | `nil` | `0` | No |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `Blank1` |  | `Number` | `nil` | `0` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank4` |  | `Number` | `nil` | `0` | No |
| `Blank5` |  | `Number` | `nil` | `0` | No |
| `Blend` | Blend | `Number` | `nil` | `1` | No |
| `CenterBias` | Center Bias | `Number` | `nil` | `0` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `CorrectEdges` | Correct Edges | `Number` | `nil` | `0` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `FitMask` | Fit Mask | `FuID` | `nil` | `Crop` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `IsNoTemporalFramesReqd` | INTERNAL | `Number` | `nil` | `0` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MaterialID` | Material ID | `Number` | `nil` | `0` | No |
| `MotionBlur` | Motion Blur | `Number` | `nil` | `0` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `ObjectID` | Object ID | `Number` | `nil` | `0` | No |
| `ProcessAlpha` | Process Alpha | `Number` | `nil` | `1` | No |
| `ProcessBlue` | Process Blue | `Number` | `nil` | `1` | No |
| `ProcessGreen` | Process Green | `Number` | `nil` | `1` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table` | No |
| `ProcessRed` | Process Red | `Number` | `nil` | `1` | No |
| `ProcessWhenBlendIs00` | Process when Blend is 0.0 | `Number` | `nil` | `0` | No |
| `Quality` | Quality | `Number` | `nil` | `2` | No |
| `SampleSpread` | Sample Spread | `Number` | `nil` | `1` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `ShadowDistance` | Drop Distance | `Number` | `nil` | `0.05` | No |
| `ShutterAngle` | Shutter Angle | `Number` | `nil` | `180` | No |
| `Source` | Source | `Image` | `nil` | `nil` | No |
| `Source_LayerSelect` | Source Layer | `FuID` | `nil` | `:Auto` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `UseMaterial` | Use Material | `Number` | `nil` | `0` | No |
| `UseObject` | Use Object | `Number` | `nil` | `0` | No |
| `blend` | Blend | `Number` | `nil` | `0` | No |
| `blendGroup` | Global Blend | `Number` | `nil` | `0` | No |
| `blendIn` | Blend | `Number` | `nil` | `1` | No |
| `dstProcessingAlphaMode` | Integer tied to OFX::PreMultiplicationEnum | `Number` | `nil` | `2` | No |
| `ignoreContentShape` | Legacy Content Fit | `Number` | `nil` | `0` | No |
| `isLegacyBlur` | INTERNAL | `Number` | `nil` | `0` | No |
| `isLegacyComp` | INTERNAL | `Number` | `nil` | `0` | No |
| `legacyIsProcessRGBOnly` | Ignore the alpha channel in and out | `Number` | `nil` | `0` | No |
| `resolvefxVersion` | resolvefxVersion | `Text` | `nil` | `2.1` | No |
| `shadowAngle` | Drop Angle | `Number` | `nil` | `37.5` | No |
| `shadowBlur` | Blur | `Number` | `nil` | `0.55` | No |
| `shadowColorBlue` | Color Blue | `Number` | `nil` | `0` | No |
| `shadowColorGreen` | Color Green | `Number` | `nil` | `0` | No |
| `shadowColorRed` | Color Red | `Number` | `nil` | `0` | No |
| `shadowStrength` | Shadow Strength | `Number` | `nil` | `0.5` | No |
| `srcProcessingAlphaMode` | Integer tied to OFX::PreMultiplicationEnum | `Number` | `nil` | `2` | No |
