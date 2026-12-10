# Receta verificada: Liquid Glass

Cadena real de DaVinci Resolve / Fusion 21 para un vidrio que **refracta** el
contenido que tiene detrás, recortado por una máscara de forma, con sombra
paralela construida sobre una silueta invertida. Fuente:
`~/Escritorio/Liquid_Glass_Simple.comp` (Resolve 21.2, 1920×1080). Es la
arquitectura que emite `d2f/comp.py::glass_block` para las capas con efecto
*Vidrio* de FigCraft.

## Topología (comp de referencia)

| # | Nodo | Clase | Entradas → puerto | Parámetros clave |
| --- | --- | --- | --- | --- |
| 1 | `Background1` | `Background` | — | 1920×1080, `UseFrameFormatSettings = 1`, blanco |
| 2 | `Rectangle1` | `RectangleMask` | — | `Invert = 1`, `Center {0.499,0.498}`, `Width 0.33`, `Height 0.15`, `CornerRadius 1`, contexto `MaskWidth`/`MaskHeight`/`PixelAspect`/`UFF = 1`/`ClippingMode None` |
| 3 | `Text1` | `TextPlus` | `EffectMask ← Rectangle1.Mask` | texto de muestra, justificación centrada |
| 4 | `Merge1` | `Merge` | `Background ← Background1.Output`, `Foreground ← Text1.Output` | composición base |
| 5 | `Instance_Text1` | `TextPlus` (instancia) | `EffectMask ← Instance_Rectangle1.Mask` | hereda el resto de `Text1` |
| 6 | `Instance_Rectangle1` | `RectangleMask` (instancia) | — | `SoftEdge 0.0079`, `BorderWidth -0.013` (inset), hereda `Invert = 1` |
| 7 | `Displace1` | `Displace` | `Input ← Instance_Text1.Output`, `Foreground ← Instance_Rectangle1.Mask` | `Center {0.499,0.498}` con `Expression = "Instance_Rectangle1.Center"`, `RefractionStrength 0.7`, `Spread 1` |
| 8 | `Merge2` | `Merge` | `Background ← Merge1.Output`, `Foreground ← Displace1.Output` | — |
| 9 | `Background2` | `Background` | `EffectMask ← Instance_Instance_Rectangle1.Mask` | `ApplyMaskInverted = 1` |
| 10 | `DropShadow1` | OFX `...resolvefx.DropShadow` | `Source ← Background2.Output` | `shadowStrength 0.5`, `shadowAngle 37.5`, `ShadowDistance 0.05`, `shadowBlur 0.55` |
| 11 | `Instance_Instance_Rectangle1` | `RectangleMask` (instancia) | — | `Invert = 1`, hereda `SoftEdge`/`BorderWidth` |
| 12 | `Merge3` | `Merge` | `Background ← Merge2.Output`, `Foreground ← DropShadow1.Output`, `EffectMask ← Instance_Instance_Rectangle1.Mask` | — |
| 13 | `Background2_1` + `DropShadow1_1` + `Instance_Instance_Instance_Rectangle1` | — | igual que 9–11 | segunda pasada idéntica |
| 14 | `Merge4` | `Merge` | `Background ← Merge3.Output`, `Foreground ← DropShadow1_1.Output`, `EffectMask ← ...Rectangle1.Mask` | — |
| 15 | `MediaOut1` | `Saver` | `Input ← Merge4.Output` | — |

## Cómo leerla

1. **El contenido se recorta con la lente.** `Rectangle1` va invertida: el texto
   solo se ve *fuera* de la forma (`Text1.EffectMask`).
2. **La refracción usa la máscara como campo de desplazamiento.** `Displace1`
   recibe el contenido por `Input` y la máscara inset por `Foreground`; su
   `Center` va ligado por `Expression` al `Center` de la máscara. El inset
   (`SoftEdge` + `BorderWidth` negativo) define el borde suave de la lente.
3. **Composición.** `Merge1` (fondo + contenido) y `Merge2` (resultado +
   refracción) dejan la lente sobre el fondo.
4. **La sombra se aplica a la salida ya recortada.** En la receta original se crea un `Background` blanco con
   `ApplyMaskInverted = 1` y la máscara invertida como `EffectMask`, se le pasa
   `DropShadow` y se compone con un `Merge` que vuelve a usar la máscara
   invertida como `EffectMask`, de modo que la sombra queda fuera de la lente.
5. **No hay `Glow` ni `Blur` en la receta.** El vidrio es refracción pura; el
   desenfoque solo aparece si hay escarcha (`frost > 0`).

## Adaptación en NodeSign

`d2f/comp.py::glass_block` reproduce esta arquitectura sobre la capa de FigCraft:

| Receta | NodeSign | Nota |
| --- | --- | --- |
| `Text1` / `Instance_Text1` (contenido) | `<capa>Backdrop` (`PipeRouter`) | la entrada es lo que queda detrás del vidrio |
| `Rectangle1` / instancias | `<capa>Lens` (`Rectángulo`/`EllipseMask` maestra) e `Instance_<capa>Lens` (`SoftEdge`/`BorderWidth` deinstanciados) | las secundarias son instancias reales, así siguen a la lente al moverla |
| `SoftEdge 0.0079` / `BorderWidth -0.013` | `SoftEdge = 0.0079`, `BorderWidth = -0.04 · lado_menor / frame_w` | el inset se escala al tamaño de la lente |
| `Displace1` | `<capa>Displace` | `Center` con `Expression = "<capa>Lens.Center"`, `Input ← <capa>Backdrop`, `Foreground ← Instance_<capa>Lens.Mask` |
| `RefractionStrength 0.7` | `0.875 · refraction` | FigCraft 0.8 → 0.7 |
| `Spread 1` | `3 · splay` | 0.28 → 0.84 |
| — (default) | `Offset = -0.0078 · depth` | control de profundidad de FigCraft |
| escarcha (`frost`) | `<capa>Frost` (`Blur`, `XBlurSize = frost · lado_menor / 2`) | solo se emite si `frost > 0` |
| brillo de borde | `Instance_<capa>RimRing` (instancia de la lente con `Solid = 0`, `BorderWidth = 0.003`, `SoftEdge = 0.005`) + `<capa>Rim` (blanco, `TopLeftAlpha = 0.625 · lightIntensity`) | al ser instancia se mueve/escala con la lente; el `Merge` del brillo va con `EffectMask ← Lens.Mask` |
| `Merge1`/`Merge2` | `<capa>GlassA` + nodo `<capa>` (`Merge` con `EffectMask ← Lens.Mask`) | el resultado conserva el nombre de la capa |
| sombra (9–12) | `<capa>Shadow` (`DropShadow` directo sobre la salida de `<capa>`) | sin `Background` blanco intermedio: el DropShadow de Resolve ya compone la lente con su sombra y sigue sus transformaciones |

`dispersion` se lee pero no se emite: `Displace` no tiene un control equivalente
en esta receta.

### Instancias de la lente

La copia inset y el anillo del brillo **no son máscaras nuevas**:
son instancias (`SourceOp`) de `<capa>Lens`, así que si movés o escalás la
lente maestra en el Flow, todas siguen en vivo:

```lua
EllipseLens = EllipseMask { Inputs = { Center = ..., Width = ..., ... } },
Instance_EllipseLens = EllipseMask {
    SourceOp = "EllipseLens",
    Inputs = {
        SoftEdge = Input { Value = 0.0079, },
        BorderWidth = Input { Value = -0.015, },
    },
},
Instance_EllipseRimRing = EllipseMask {
    SourceOp = "EllipseLens",
    Inputs = {
        Solid = Input { Value = 0, },
        BorderWidth = Input { Value = 0.003, },
        SoftEdge = Input { Value = 0.005, },
    },
},
```

Y el `Displace` toma el centro de la maestra por expresión:
`Center = Input { Value = {...}, Expression = "EllipseLens.Center", }`.

## Errores comunes

- **`Invert` sin `Solid = 1`**: la máscara invertida sigue siendo rellena; el
  hueco depende de `Invert`, no de `Solid`.
- **`BorderWidth` positivo**: engorda la lente en vez de encogerla; el inset
  necesita valores negativos.
- **Conectar la máscara a `Input` del `Displace`**: el campo va por `Foreground`;
  `Input` es la imagen a refractar.
- **Sombra con `Background` blanco intermedio**: en Resolve 21 deja un disco
  blanco visible. NodeSign aplica el `DropShadow` directamente sobre la salida
  recortada de la lente (el nodo ya compone imagen + sombra).
- **Anillo del brillo como máscara suelta**: si no es instancia de la lente,
  se queda en su sitio al mover el vidrio. Usá `Instance_<capa>RimRing`.
- **Olvidar el contexto de máscara** (`MaskWidth`, `MaskHeight`, `PixelAspect`,
  `UseFrameFormatSettings = 1`, `ClippingMode`): `EllipseMask` asume un buffer
  cuadrado y el círculo sale como óvalo.

## Referencias

- [nodes/dropshadow.md](../nodes/dropshadow.md) — `Source`, ángulo, distancia y blur.
- [nodes/blur.md](../nodes/blur.md) — `XBlurSize` en píxeles.
- [nodes/ellipse-mask.md](../nodes/ellipse-mask.md) y [nodes/rectangle-mask.md](../nodes/rectangle-mask.md) — geometría y contexto de máscara.
- [wiring-rules.md](../wiring-rules.md) — los tres patrones de conexión.
