# Nodos de Fusion — referencia para NodeSign

Documentación de bolsillo del formato `.comp` de DaVinci Resolve / Fusion, escrita
a partir de comps reales generados por Resolve 21 y de las pruebas de NodeSign.
Es la fuente que hay que consultar **antes** de tocar un nodo Lua en
`d2f/comp.py`.

## Índice

| Archivo | Contenido |
| --- | --- |
| [wiring-rules.md](wiring-rules.md) | Los 3 patrones universales de cableado: serie `Input`, `Merge` y `EffectMask` |
| [shapes-and-masks.md](shapes-and-masks.md) | `Background`, `RectangleMask`, `EllipseMask`, `TriangleMask`, `PolylineMask`, bordes y `PaintMode` |
| [compositing-and-effects.md](compositing-and-effects.md) | `Merge`, `Transform`, `Loader`, `DropShadow`, `Blur`, `Glow` y la cadena de Liquid Glass |
| [recipes/liquid-glass.md](recipes/liquid-glass.md) | Receta verificada del vidrio *Liquid Glass*: lente inset + `Displace`, brillo de borde y sombra sobre silueta invertida |
| [nodes/](nodes/) | Una ficha por nodo, cada una con el volcado completo de `Inputs` de Resolve 21. Verificadas: [text-plus.md](nodes/text-plus.md), [background.md](nodes/background.md), [rectangle-mask.md](nodes/rectangle-mask.md), [ellipse-mask.md](nodes/ellipse-mask.md), [polyline-mask.md](nodes/polyline-mask.md), [multipoly.md](nodes/multipoly.md), [bspline-mask.md](nodes/bspline-mask.md), [merge.md](nodes/merge.md), [multi-merge.md](nodes/multi-merge.md), [channel-boolean.md](nodes/channel-boolean.md), [matte-control.md](nodes/matte-control.md), [transform.md](nodes/transform.md), [dropshadow.md](nodes/dropshadow.md), [blur.md](nodes/blur.md), [brightness-contrast.md](nodes/brightness-contrast.md), [color-curves.md](nodes/color-curves.md), [color-corrector.md](nodes/color-corrector.md), [paint.md](nodes/paint.md), [fast-noise.md](nodes/fast-noise.md), [defocus.md](nodes/defocus.md), [directional-blur.md](nodes/directional-blur.md), [glow.md](nodes/glow.md), [sharpen.md](nodes/sharpen.md), [soft-glow.md](nodes/soft-glow.md), [unsharp-mask.md](nodes/unsharp-mask.md), [vari-blur.md](nodes/vari-blur.md), [vector-motion-blur.md](nodes/vector-motion-blur.md), [fuse-xglow.md](nodes/fuse-xglow.md), [day-sky.md](nodes/day-sky.md), [mandel.md](nodes/mandel.md), [multi-text.md](nodes/multi-text.md), [plasma.md](nodes/plasma.md) |

## Sistema de coordenadas

- Origen `(0, 0)` en la **esquina inferior izquierda** del frame; `(1, 1)` en la
  superior derecha. El eje Y de Fusion crece hacia arriba, al revés que Figma,
  Penpot y FigCraft (que miden desde arriba).
- Centro de una capa de diseño `(cx_px, cy_px)` medido desde arriba:
  `Center = { cx_px / frame_w, 1 - cy_px / frame_h }`.
- Rotación: Fusion mide los grados al revés que Figma. Se emite `Angle = -rotation`.
- `CornerRadius` de una máscara es una fracción de su **lado menor**, no píxeles.

## Resolución y aspecto

Fusion hereda el formato del comp salvo que se le diga lo contrario. Al importar un
`.comp` suelto el comp nace sin formato (1:1), así que **todo nodo que dibuje píxeles
debe declarar su resolución**:

```lua
Width = Input { Value = 1920, },
Height = Input { Value = 1080, },
UseFrameFormatSettings = Input { Value = 0, },   -- 0 = respetar Width/Height
```

- `UseFrameFormatSettings = 0` en `Background` y `TextPlus` es obligatorio.
  Con `1` Fusion ignora `Width`/`Height` y usa el formato del comp: al importar,
  ese formato es 1:1 y las máscaras normalizadas salen estiradas.
- Las **máscaras** llevan el contexto explícito inverso: `MaskWidth`,
  `MaskHeight`, `PixelAspect`, `UseFrameFormatSettings = 1` y `ClippingMode = None`.
  Sin `MaskWidth`/`MaskHeight`, `EllipseMask` asume un buffer cuadrado y mide su
  `Height` contra el ancho: un círculo 311×311 en 1920×1080 salía como óvalo.
- **Bases de normalización por clase** (verificado en Resolve 21): `EllipseMask`
  mide sus dos diámetros contra el **ancho** (`height_px / frame_w`), mientras
  `RectangleMask` mide el alto contra el **alto** (`height_px / frame_h`).

### Marcos verticales, cuadrados y a medida

Fusion no tiene «orientación»: un comp es un `Width × Height` y las máscaras
trabajan en coordenadas normalizadas. El problema aparece al importar un
`.comp` suelto: si el nodo no declara formato, Fusion lo inicializa con el
formato del proyecto o con 1:1, y un diseño `1080×1920` sale apaisado o
deformado. Por eso cada frame emite su resolución real:

1. Todo `Background` y `TextPlus` lleva `UseFrameFormatSettings = 0` con
   `Width = frame_w` y `Height = frame_h` (por ejemplo `1080` y `1920`).
2. Las máscaras conservan el contexto del frame: `Width = w/frame_w` y, salvo
   `EllipseMask` (mide los dos diámetros contra el ancho), `Height = h/frame_h`.
   Un cuadrado de 300×300 en `1080×1920` emite `0.277778 × 0.15625`; un círculo
   de 300×300 emite `0.277778 × 0.277778`.
3. `TextPlus.Size = px / (frame_h × factor)`: el mismo píxel da un Size más
   chico en vertical porque el alto es mayor (100 px con Inter Regular ≈
   `0.0445` en `1080×1920` contra ≈ `0.0791` en `1920×1080`).
4. Un documento con frames de distinta orientación genera **un `.comp` por
   frame** en `Diseño Convertido/<Frame>/`, cada uno con su propia resolución.
5. El comp de calibración acepta `frame_w`/`frame_h` y «Calibración manual»
   arranca con el formato del diseño: presets `1920×1080`, `1080×1920`,
   `2160×3840`, `1080×1080` y ancho/alto a medida.

#### Calibración por orientación

Como `Size` se mide contra el alto, `~/.config/nodesign/fonts.json` guarda un
perfil por orientación: `horizontal`, `vertical` o `square`. Una fuente
calibrada en `1920×1080` **no** cuenta como calibrada en `1080×1920` (el banner
muestra `⚠ Sin calibrar` y el frame entra en el kit); el mismo perfil horizontal
sirve para todo formato horizontal, `1280×720` o `3840×2160`. Las entradas
anteriores a este esquema se leen como `horizontal`, que es donde se midieron.

## Normalización

| Magnitud | Fórmula |
| --- | --- |
| Ancho de máscara | `width_px / frame_w` |
| Alto de máscara | `height_px / frame_h` (`EllipseMask`: `height_px / frame_w`) |
| Centro | `(x_px / frame_w, 1 - y_px / frame_h)` |
| Radio de esquina | `radius_px / min(width_px, height_px)` |
| Grosor de borde | `stroke_px / frame_w` |
| Texto (`Size`) | `px / (frame_h × factor de fuente)` |

## Reglas de autoría

1. Un nodo por concepto, con el nombre de la capa original; los auxiliares llevan
   sufijo (`Mask`, `Stroke`, `StrokeMask`, `Backdrop`, `Lens`).
2. Colores en `Background`/`TextPlus` como floats 0–1 (`TopLeftRed`, `Red1`…), no
   como `#RRGGBB`.
3. Los nodos se emiten como texto Lua plano dentro de `Tools = ordered() { ... }`;
   las conexiones usan `SourceOp` + `Source = "Output"` (las máscaras exponen
   `"Mask"`).
4. Todo nodo nuevo debe cubrirse con un test en `tests/test_shapes_native.py` o
   equivalente que revise los valores emitidos.
