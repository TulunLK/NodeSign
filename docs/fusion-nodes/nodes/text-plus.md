# `TextPlus` (Text+)

Nodo generador de texto vectorial de Fusion. No tiene entrada de imagen: la
salida `Output` es la imagen con el texto compuesto (alfa incluido) y se puede
enmascarar con `EffectMask`.

- Clase Lua: `TextPlus`
- Canales: `Output` (imagen), `Mask` (solo si se usa como máscara)
- **Ficha verificada** con el volcado completo de `Inputs` de Resolve 21
  (2026-12-08), más el capítulo «Text+» del manual de Resolve y comps reales de
  `~/Reactor/Deploy/Comps` para los valores que NodeSign emite.

## Lo que hay que saber antes de escribir el nodo

1. `ShadingElements` **no es una tabla de sub-nodos**. Es un `Number` que indica
   cuántos elementos de sombreado se muestran en el inspector; los ocho
   elementos son entradas planas con el índice pegado al nombre
   (`Enabled1…Enabled8`, `Thickness1`, `ColorImage1`…). El esqueleto con
   `[1] = TextOutline { ... }` que circularía por ahí **no es sintaxis válida**.
2. El texto va en `StyledText`. No existe ningún input llamado `Text` ni
   `TextText` con ese significado (`TextText = 1` es el selector de pestaña).
3. `Size` es una fracción del **alto** del canvas: `0.08` ≈ 86 px en 1080p.
4. `Type` es un entero, no un `FuID`: `ElementShape1 = 0` es relleno de texto,
   no `"Outline"`.

## Ejemplo mínimo verificado

```lua
Titulo = TextPlus {
    CtrlWZoom = false,
    Inputs = {
        GlobalOut = Input { Value = 149, },
        Width = Input { Value = 1920, },
        Height = Input { Value = 1080, },
        UseFrameFormatSettings = Input { Value = 0, },  -- 0 = usar Width/Height
        Center = Input { Value = { 0.5, 0.5 }, },
        StyledText = Input { Value = "AMANDA CARTER", },
        Font = Input { Value = "Roboto Condensed", },
        Style = Input { Value = "Bold", },
        Size = Input { Value = 0.097222 },              -- px / (frame_h × factor)
        CharacterSpacing = Input { Value = 0.9775 },
        LineSpacing = Input { Value = 0.9 },
        VerticalJustificationNew = Input { Value = 3, },   -- 3 = centro
        HorizontalJustificationNew = Input { Value = 3, }, -- 3 = centro
        Red1 = Input { Value = 1.0, },
        Green1 = Input { Value = 1.0, },
        Blue1 = Input { Value = 1.0, },
        Alpha1 = Input { Value = 1.0, },
    },
    ViewInfo = OperatorInfo { Pos = { 0, 0 } },
},
```

## Entradas principales

| Campo | Tipo / default | Notas |
| --- | --- | --- |
| `StyledText` | Text, `""` | Es el texto. Admite `SourceOp`/`Source = "Value"` (Vonk). |
| `Font` | Text, `"Open Sans"` | Familia instalada, sin el ancho duplicado. |
| `Style` | Text, `"Bold"` | Cara exacta instalada: `Regular`, `Bold`, `Thin`, `Black`… |
| `Size` | Number, `0.08` | Fracción del **alto** del canvas. |
| `CharacterSpacing` | Number, `1` | Tracking. Valores útiles 0.96–0.99. |
| `WordSpacing` | Number, `1` | Separación entre palabras. |
| `LineSpacing` | Number, `1` | Múltiplo del interlineado natural (`0.9` compacta). |
| `VerticalJustificationNew` | Number, `3` | 3 = centrado en la línea base, 8 = superior, 9 = inferior. |
| `HorizontalJustificationNew` | Number, `3` | 0 = izquierda, 1 = centro, 2 = derecha; `3` es el valor que emite NodeSign para texto centrado. |
| `VerticalTopCenterBottom` | Number, `0` | −1 / 0 / 1 para texto `Point`. |
| `HorizontalLeftCenterRight` | Number, `0` | −1 / 0 / 1 para texto `Point`. |
| `Center` | Point, `{0.5, 0.5}` | Normalizado con origen abajo-izquierda. |
| `CenterZ` | Number, `0` | Profundidad del elemento de layout. |
| `Width`, `Height` | Number, `1920` / `1080` | Canvas de composición. |
| `UseFrameFormatSettings` | Number, `1` | `0` = usar `Width`/`Height`; `1` = heredar formato del comp. |
| `Red1`…`Alpha1` | Number, `1` | Color del relleno principal (floats 0–1). |
| `Red`…`Alpha` | Number, `0` | Canales base del nodo; no son el color del texto. |

`Size` **no** se mide contra el ancho: dividir por el ancho hace que el texto
salga al `frame_w/frame_h` de su tamaño real en 16:9.

## Pestaña Text (volcado verificado)

| Campo | Tipo, default | Función |
| --- | --- | --- |
| `Font`, `Style`, `StyledText` | Text | Familia, cara y contenido. |
| `Size` | `0.08` | Tamaño. |
| `CharacterSpacing`, `WordSpacing`, `LineSpacing` | `1` | Tracking, espacio entre palabras, interlineado. |
| `CharacterSpacingClone`, `LineSpacingClone` | `1` | Valores de respaldo que usa Fusion al mezclar formatos. |
| `Red1`, `Green1`, `Blue1`, `Alpha1` (+ `…Clone`) | `1` | Color del relleno. |
| `VerticalJustificationNew` / `VerticalJustification` | `3` / `3` | Justificación vertical (New es la que usa la UI actual). |
| `VerticalJustificationTop/Center/Bottom` | `0` | Variantes heredadas del mismo ajuste. |
| `VerticalTopCenterBottom`, `VerticallyJustified` | `0` | Selectores de alineación de texto `Point` y justificado. |
| `HorizontalJustificationNew` | `3` | Justificación horizontal. |
| `HorizontalJustificationLeft/Center/Right` | `0` | Variantes heredadas. |
| `HorizontalLeftCenterRight`, `HorizontallyJustified` | `0` | Selectores de alineación. |
| `Direction`, `LineDirection`, `ReadingDirection` | `0` | Orientación por defecto, de línea y de lectura. |
| `Underline`, `UnderlinePosition` | `0` | Subrayado y su posición. |
| `Strikeout` | `0` | Tachado. |
| `UseLigatures` | `1` | Ligaduras activas. |
| `SplitLigatures` | `0` | Rompe ligaduras al estilizar. |
| `StylisticSet` | `0` | Set estilístico de la fuente. |
| `ForceMonospaced` | `0` | Fuerza ancho fijo. |
| `UseFontKerning` | `1` | Kerning de la fuente. |
| `AdvancedFontControls` | `0` | Muestra los controles avanzados de tipografía. |
| `FontFeatures` | Text, `""` | Cadena de features OpenType. |
| `ManualFontKerning`, `ManualFontPlacement` | StyledText, `""` | Ajustes manuales por carácter (vacío = automático). |
| `ClearAllKerning`, `ClearAllPlacement`, `ClearSelectedKerning`, `ClearSelectedPlacement` | `0` | Botones de borrado de ajustes manuales. |
| `KerningSeparator` | `0` | Separador de la sección. |
| `Tab` | `0` | Activa tabulaciones. |
| `Tab1Position`…`Tab8Position` | `0.125`…`1` | Posiciones de tab (una cada 1/8). |
| `Tab1Alignment`…`Tab8Alignment` | `0` | Alineación de cada tab. |
| `TabSpacing` | `0` | Espaciado entre tabs. |

## Pestaña Layout (volcado verificado)

| Campo | Tipo, default | Función |
| --- | --- | --- |
| `Layout` | `1` | Activa el layout. |
| `LayoutType` | `0` | Tipo de layout; `0` es `Point`, la UI ofrece además `Frame`, `Circle` y `Path`. |
| `LayoutWidth`, `LayoutHeight` | `0.5` | Marco del layout. |
| `LayoutSize` | `1` | Escala del layout completo. |
| `LayoutRotation` | `1` | Orden de rotaciones del layout. |
| `Perspective` | `1` | Perspectiva en rotaciones 3D. |
| `Center` (+ `CenterZ`) | Point, `{0.5, 0.5}` | Posición del layout. |
| `CenterBias` | `0` | Desplaza el centro de rotación. |
| `CenterOnBaseOfFirstLine` | `0` | Centra sobre la base de la primera línea. |
| `Wrap` | `1` | Ajuste automático de línea. |
| `PositionOnPath` | `0.5` | Solo `Path`: recorrido del texto sobre el trazado. |
| `FitCharacters` | `1` | Solo `Circle`: reparte caracteres en la circunferencia. |
| `Scroll` | `0` | Desplazamiento tipo cartel. |
| `ScrollPosition` | `0.5` | Posición del scroll. |
| `LayerSpacer`, `LayersNest` | `0`, `1` | Separador y agrupación del panel. |

## Pestaña Transform (volcado verificado)

Tres juegos paralelos de parámetros: `Character*`, `Word*` y `Line*`. Cada juego
tiene el mismo esquema; abajo el de caracteres, con `Words`/`Lines` idéntico.

| Campo | Tipo, default | Función |
| --- | --- | --- |
| `TransformTransform` | `1` | Activa la transformación de `Transform`. |
| `TransformPivot`, `TransformRotation`, `TransformShear`, `TransformSize` | `0`, `1`, `0`, `0` | Qué ejes/operaciones expone la pestaña. |
| `CharacterSizeX`, `CharacterSizeY` | `1` | Escala por eje (`WordSize*`, `LineSize*` iguales). |
| `CharacterAngleX/Y/Z` | `0` | Rotación 3D por carácter. |
| `CharacterRotationOrder` | `0` | Orden de las rotaciones. |
| `CharacterShearX`, `CharacterShearY` | `0` | Inclinación. |
| `CharacterOffset` (+ `CharacterOffsetZ`) | Point, `{0, 0}` | Desplazamiento. |
| `CharacterPivot` (+ `CharacterPivotZ`) | Point | Eje de transformación. |
| `Pivot`, `PivotZ` | Point / `0` | Pivote global de la pestaña. |
| `AngleX`, `AngleY`, `AngleZ` | `0` | Rotaciones globales. |
| `RotationOrder` | `0` | Orden global. |

## Pestaña Shading: ocho elementos

`ShadingElements = 1` indica cuántos elementos se muestran. Cada elemento `N`
(1–8) expone las mismas entradas con el sufijo `N`; el volcado documenta el
elemento 1, que viene habilitado, y el resto arranca en `0`.

| Campo (sufijo `1`) | Tipo, default | Función |
| --- | --- | --- |
| `Enabled1` | `1` (`2`–`8`: `0`) | Activa el elemento. |
| `Name1` | `"White Solid Fill"` | Etiqueta. Defaults 2–4: `Red Outline`, `Black Shadow`, `Blue Border`; 5–8: `Element 5`…`Element 8`. |
| `Type1` | `0` | Tipo de elemento de la UI. |
| `ElementShape1` | `0` | Forma del elemento; `0` es el relleno de texto que trae por defecto. |
| `Opacity1` | `1` | Transparencia global del elemento. |
| `Properties1` | `1` | Muestra las propiedades avanzadas. |
| `PriorityBack1` | `8` | Prioridad en el apilado (`8` = atrás). |
| `Position1` | `1` | Posición en el orden de elementos. |
| `Thickness1` | `0.02` | Grosor del contorno. |
| `OutsideOnly1` | `0` | Contorno solo por fuera. |
| `AdaptThicknessToPerspective1` | `0` | Ajusta el grosor a la perspectiva. |
| `JoinStyle1` | `1` | Unión de esquinas (Sharp/Rounded/Beveled). |
| `LineStyle1` | `0` | Línea sólida o patrones. |
| `MiterLimit1` | `10` | Límite del inglete. |
| `Overlap1` | `2` | Modo de mezcla entre caracteres solapados (`2` = Composite). |
| `Level1` | `3` | Nivel del borde: Text/Line/Word/Character. |
| `ExtendHorizontal1`, `ExtendVertical1` | `0` | Extensión del borde. |
| `Round1` | `0` | Redondeo del borde. |
| `Rotation1` | `0` | Rotación del elemento de sombreado. |
| `AngleX1`, `AngleY1`, `AngleZ1` | `0` | Rotación 3D del elemento. |
| `Pivot1` (+ `PivotZ1`) | Point / `0` | Pivote del elemento. |
| `Offset1` (+ `OffsetZ1`) | Point / `0` | Desplazamiento (sombras internas). |
| `Size1` | `0` | Tamaño del elemento. |
| `SizeX1`, `SizeY1` | `1` | Escala por eje. |
| `Shear1`, `ShearX1`, `ShearY1` | `0` | Inclinación. |
| `PivotNest1` | `0` | Agrupación del panel. |
| `OverrideColor1` | `0` | Fuerza un color propio en vez del color del texto. |
| `ColorBrush1` | `0` | Modo pincel para el color. |
| `ColorFile1` | Text, `""` | Archivo de imagen para el color. |
| `ColorImage1` | Image, `nil` | Nodo de imagen usado como color/textura. |
| `ShadingGradient1` | Gradient | Degradado del elemento (objeto `Gradient`, no una tabla inline). |
| `Softness1` | `1` | Suavizado general. |
| `SoftnessX1`, `SoftnessY1` | `0` | Suavizado por eje. |
| `SoftnessBlend1` | `1` | Mezcla del suavizado. |
| `SoftnessGlow1` | `0` | Glow sobre la parte suavizada. |
| `SoftnessOnFillColorToo1` | `0` | Aplica el suavizado también al relleno. |
| `ImageSource1` | `0` | Origen de imagen: Tool / Clip / Brush. |
| `ImageShadingSampling1` | `1` | Muestreo: Pixel / Area / None. |
| `ImageShadingEdges1` | `1` | Tratamiento de bordes de la imagen. |
| `ShadingMapping1` | `1` | Modo de mapeo de la imagen. |
| `ShadingMappingAngle1` | `0` | Ángulo del mapeo. |
| `ShadingMappingAspect1` | `1` | Aspecto del mapeo. |
| `ShadingMappingLevel1` | `4` | Nivel del mapeo (Full/Text/Line/Word/Character). |
| `ShadingMappingSize1` | `1` | Escala del mapeo. |
| `ShadingMappingSpacer1` | `0` | Separador. |
| `CleanIntersections1` | `0` | Limpia intersecciones del contorno. |
| `ElementSeparator1`, `ElementSpacer1` | `0` | Separadores de la UI. |
| `Select`, `SelectElement`, `SelectTransform` | `0` | Selectores del inspector. |
| `SortShadingElements` | `0` | Orden de apilado (0 = manual). |

Contorno limpio por fuera: elemento 2 con `Enabled2 = 1`,
`ElementShape2` de contorno, `Thickness2` proporcional al `Size` del texto y
`OutsideOnly2 = 1`. Sombra interna: `ElementShape` de relleno con `Offset1`
desplazado y `PriorityBack1` bajo.

## Máscara

| Campo | Tipo, default | Notas |
| --- | --- | --- |
| `EffectMask` | Mask, `nil` | Conexión `SourceOp`/`Source = "Mask"`. |
| `EffectMask_LayerSelect` | FuID, `:Auto` | Canal usado por la máscara. |
| `FitMask` | FuID, `Crop` | Ajuste de la máscara al canvas. |
| `MaskChannel` | `3` | Canal procesado. |
| `MaskLow`, `MaskHigh` | `0`, `1` | Rango de la máscara. |
| `MaskClipBlack`, `MaskClipWhite` | `1` | Recorte de extremos. |
| `ApplyMaskInverted` | `0` | Invierte la máscara. |
| `MultiplyByMask` | `0` | Multiplica la salida por la máscara. |

## Canvas, render y scripts

| Campo | Tipo, default | Notas |
| --- | --- | --- |
| `Width`, `Height` | `1920`, `1080` | Resolución del nodo. |
| `PixelAspect` | Point, `{1, 1}` | Aspecto de píxel. |
| `UseFrameFormatSettings` | `1` | `0` para respetar `Width`/`Height` al importar. |
| `Depth` | `0` | Profundidad Z. |
| `ProcessMode` | FuID, `FullFrames` | Modo de procesamiento. |
| `Quality` | `2` | Calidad de render. |
| `AntiAliasing` | `32` | Muestras de antialiasing. |
| `SampleSpread` | `1` | Dispersión de muestras. |
| `MotionBlur` | `0` | Motion blur. |
| `ShutterAngle` | `180` | Obturador del motion blur. |
| `RenderPath` | `1` | Ruta de render. |
| `Background` | `1` | Compone sobre el fondo del comp. |
| `Clip` | `0` | Recorta el texto al canvas. |
| `ClipCharactersBehindCamera` | `1` | Oculta caracteres detrás de cámara. |
| `HideInputs` | `0` | Oculta entradas en el visor. |
| `Internal` | `0` | Nodo interno. |
| `Blank2`, `Blank5` | `0` | Huecos reservados por Fusion. |
| `GlobalIn`, `GlobalOut` | `0`, `149` | Rango temporal. |
| `Start`, `End` | `0`, `1` | Recorte temporal. |
| `StartRenderScript`, `EndRenderScript`, `FrameRenderScript` | Text, `""` | Scripts por frame. |
| `StartRenderScripts`, `EndRenderScripts`, `FrameRenderScriptNest` | `0`, `0`, `1` | Interruptores de los scripts. |
| `Comments`, `CommentsNest` | Text `""`, `1` | Comentarios del nodo. |
| `SettingsNest`, `ImageNest`, `LayersNest` | `1` | Agrupación de paneles. |

## Gamut (inyectado por Resolve)

Resolve agrega automáticamente el bloque `Gamut.*`
(`Gamut.SLogVersion = FuID { "SLog2" }`, `Gamut.ColorSpace = NoChange`,
`Gamut.CustomGamma = 2.4`, `Gamut.ISO = 800`, …). **No se emite desde NodeSign**
y no hace falta replicarlo; Fusion lo completa al crear el nodo.

## Uso en NodeSign

`d2f/comp.py::textplus_block` emite `TextPlus` con `StyledText`, `Font`, `Style`
canónicos, `Size` normalizado por el alto y `CharacterSpacing`; el color sale
del relleno de la capa. El modo Vonk (`--vonk`) conecta `Fuse.vJSONGet` al
`StyledText` para editar textos desde `fusion/<frame>_textos.json` (claves
planas).

## Errores comunes

| Síntoma | Causa |
| --- | --- |
| Texto enorme o diminuto | `Size` dividido por el ancho del frame en vez del alto. |
| Texto invisible | `Alpha1 = 0`, `GlobalOut` antes del frame, o `StyledText` vacío. |
| Fuente sustituida | `Style` con el ancho duplicado (`Condensed Thin` en `Font`). |
| Texto recortado | `Width`/`Height` del canvas menores que el texto. |
| Borde no aparece | Elemento 2–8 apagado (`Enabled2 = 0`) o `ElementShape` de relleno. |
| Nodo vacío al importar | `ShadingElements` escrito como tabla de sub-nodos en vez de número. |

Referencias: [wiring-rules.md](../wiring-rules.md),
[shapes-and-masks.md](../shapes-and-masks.md).
