# `Paint`

**Clase Lua:** `Paint` · **Nombre de ejemplo:** `Paint1`

Nodo de pintura vectorial sobre una imagen: pinta trazos guardados en el
propio nodo (`Paint` es una entrada `Image`, no un grupo de parámetros) y
devuelve la imagen con la pintura compuesta. Es un nodo **serial**: recibe la
imagen por `Input` y su resultado se toma de la salida `Output`.

- Canales: `Output` (imagen).
- Entradas: `Input` (imagen a pintar), `EffectMask` (máscara), `Paint`
  (trazo/pintura, se conecta desde un nodo de pintura o queda vacío).
- Sin máscara propia (`MaskWidth`/`MaskHeight`): las pinta por `EffectMask`.

**Ficha verificada** con el volcado completo de `Inputs` de Resolve 21 (2026-12-08).

## Lo que hay que saber antes de escribir el nodo

1. `Paint` no es un generador: sin `Input` conectado no hay lienzo que pintar.
2. Los trazos no viajan en `Inputs`; `Paint` es una entrada de imagen aparte.
   Un `.comp` escrito a mano puede dejar `Paint` vacío y el nodo solo copia.
3. `NoObjectSelected` es un estado de la UI de pintura, no un parámetro útil
   al generar.
4. `UseGPU = 1` por defecto; no lleva `Width`/`Height` ni
   `UseFrameFormatSettings` porque hereda el formato de la imagen de entrada.
5. `MultiplyByMask` y `Blend` se comportan como en el resto de los efectos
   seriales: `Blend = 1` aplica el 100 % de la pintura.

## Ejemplo mínimo

```lua
Paint1 = Paint {
    Inputs = {
        Blend = Input { Value = 1, },
        Input = Input { SourceOp = "Fondo", Source = "Output", },
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
}
```

## Uso en NodeSign

NodeSign todavía no emite `Paint`: los diseños de Figma/Penpot/FigCraft no
traen pinceladas vectoriales. Si se agrega, el nodo iría después del raster
o del texto y antes del `Merge` final.

## Errores comunes

- Conectar `Paint` en lugar de `Input`: el nodo queda sin imagen de fondo.
- Esperar que los trazos salgan en `Inputs`: no están ahí, viven en el objeto
  de pintura del nodo.
- Usarlo como generador con `EffectMask` y nada más: la salida es negra.

## Referencias

- `README.md` de `docs/fusion-nodes/` (coordenadas, resolución).
- `wiring-rules.md` (patrón serie `Input`).

## Tabla completa de parámetros (`Inputs`)

## Tabla completa de parámetros (`Inputs`)

| `INPS_ID` | Etiqueta UI | Tipo | Default | Valor actual | Puerto principal |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `ApplyMaskInverted` | Apply Mask Inverted | `Number` | `nil` | `0` | No |
| `Blank1` |  | `Number` | `nil` | `0` | No |
| `Blank2` |  | `Number` | `nil` | `0` | No |
| `Blank6` |  | `Number` | `nil` | `0` | No |
| `Blend` | Blend | `Number` | `nil` | `1` | No |
| `Comments` | Comments | `Text` | `nil` | `` | No |
| `CommentsNest` | Comments | `Number` | `nil` | `1` | No |
| `EffectMask` | Effect Mask | `Mask` | `nil` | `nil` | No |
| `EffectMask_LayerSelect` | Effect Mask Layer | `FuID` | `nil` | `:Auto` | No |
| `EndRenderScript` | End Render Script | `Text` | `nil` | `` | No |
| `EndRenderScripts` | End Render Scripts | `Number` | `nil` | `0` | No |
| `FitMask` | Fit Mask | `FuID` | `nil` | `Crop` | No |
| `FrameRenderScript` | Frame Render Script | `Text` | `nil` | `` | No |
| `FrameRenderScriptNest` | Frame Render Script | `Number` | `nil` | `1` | No |
| `HideInputs` | Hide Incoming Connections | `Number` | `nil` | `0` | No |
| `Input` | Input | `Image` | `nil` | `nil` | No |
| `Input_LayerSelect` | Input Layer | `FuID` | `nil` | `:Auto` | No |
| `LayerSpacer` |  | `Number` | `nil` | `0` | No |
| `LayersNest` | Layers | `Number` | `nil` | `1` | No |
| `MaskChannel` | Channel | `Number` | `nil` | `3` | No |
| `MaskClipBlack` | Clip Black | `Number` | `nil` | `1` | No |
| `MaskClipWhite` | Clip White | `Number` | `nil` | `1` | No |
| `MaskHigh` | High | `Number` | `nil` | `1` | No |
| `MaskLow` | Low | `Number` | `nil` | `0` | No |
| `MultiplyByMask` | Multiply by Mask | `Number` | `nil` | `0` | No |
| `NoObjectSelected` | <No Object selected> | `Number` | `nil` | `0` | No |
| `Paint` | Paint | `Image` | `nil` | `nil` | No |
| `ProcessAlpha` | Process Alpha | `Number` | `nil` | `1` | No |
| `ProcessBlue` | Process Blue | `Number` | `nil` | `1` | No |
| `ProcessGreen` | Process Green | `Number` | `nil` | `1` | No |
| `ProcessLayers` | Process Layers | `FuID` | `nil` | `:Default` | No |
| `ProcessLayersCustom` |  | `ScriptVal` | `nil` | `table` | No |
| `ProcessRed` | Process Red | `Number` | `nil` | `1` | No |
| `ProcessWhenBlendIs00` | Process when Blend is 0.0 | `Number` | `nil` | `0` | No |
| `SettingsNest` | Settings | `Number` | `nil` | `1` | No |
| `StartRenderScript` | Start Render Script | `Text` | `nil` | `` | No |
| `StartRenderScripts` | Start Render Scripts | `Number` | `nil` | `0` | No |
| `UseGPU` | Use GPU | `Number` | `nil` | `1` | No |

---
