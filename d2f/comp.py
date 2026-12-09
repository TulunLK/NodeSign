"""Emite un .comp de Fusion con un nodo por capa, sin conexiones.

Cada capa del diseño se convierte en un nodo independiente con el nombre que
tenía en Figma/Penpot/FigCraft:
  - texto  -> TextPlus (editable en Fusion)
  - gráfico -> Loader apuntando a un EXR a tamaño de frame (ya posicionado)

No se crean Merge, MediaIn ni cables: el usuario conecta lo que necesite.
"""
import json
import math
import os
import re
import shutil
import subprocess

from . import fontdb, fonts

GRID_COLS = 5
GRID_DX = 150
GRID_DY = 110

# Todas las capas se generan con su Center en el centro del frame: el usuario
# ubica a mano en Fusion. Para conservar el layout del diseño, poner False.
CENTER_POSITIONS = True

# Corrección empírica del Size de TextPlus.
#
# Fusion no mide el Size como una fracción limpia del alto del frame: con
# Size = px / alto (Resolve 21, Montserrat, frame 1920x1080) el texto sale
# ~1,21x más grande que en Figma. El factor se midió comparando el ancho de
# "AMANDA CARTER" en el visor contra la imagen de referencia del diseño, usando
# la franja (máscara, escala fiable) como regla. Para recalibrar: generar un
# comp, medir en el visor el ancho del texto y el de la franja y multiplicar
# este factor por la razón observada.
DEFAULT_TEXT_SIZE_SCALE = 1.21
TEXT_SIZE_CALIB = "~/.config/nodesign/text-size.json"
# Tracking (avance entre caracteres) medido en Resolve 21 con Montserrat Black:
# a 40 px el motor de Fusion junta de más (hace falta 1.015) y a 105 px separa
# de más (0.995). Las alturas ya son exactas, así que sólo se corrige el ancho.
TEXT_TRACKING_POINTS = ((40.0, 1.015), (105.0, 0.995))
# Factores por fuente que escribe `--measure-calibration --write-fonts`:
# {"Montserrat": {"size_scale": 1.18, "tracking": [[40, 1.03], [105, 0.99]]}}
FONTS_CALIB = "~/.config/nodesign/fonts.json"
_TEXT_SCALE_CACHE = {}
_FONTS_CACHE = {}


def text_size_scale():
    """Factor de corrección del Size de TextPlus (calibración guardada).

    Orden: variable de entorno D2F_TEXT_SIZE_SCALE → ~/.config/nodesign/
    text-size.json ({"scale": 1.21}) → DEFAULT_TEXT_SIZE_SCALE. Así se recalibra
    una vez por equipo/fuente sin tocar el código.
    """
    env = os.environ.get("D2F_TEXT_SIZE_SCALE")
    if env:
        try:
            return float(env)
        except ValueError:
            pass
    if "scale" not in _TEXT_SCALE_CACHE:
        scale = DEFAULT_TEXT_SIZE_SCALE
        path = os.path.expanduser(TEXT_SIZE_CALIB)
        try:
            with open(path, encoding="utf-8") as f:
                scale = float(json.load(f).get("scale") or scale)
        except (OSError, ValueError, AttributeError):
            pass
        _TEXT_SCALE_CACHE["scale"] = scale
    return _TEXT_SCALE_CACHE["scale"]


def font_calib(family=None, style=None, orientation=None):
    """Factores calibrados de familia/estilo en una orientación.

    `orientation` ("horizontal"/"vertical"/"square") separa las mediciones:
    el Size de Fusion se mide contra el alto, así que un diseño vertical no
    puede reusar la calibración hecha en horizontal.
    """
    return fontdb.lookup(family, style, orientation) if family else {}


def _center_xy(cx, cy):
    return (0.5, 0.5) if CENTER_POSITIONS else (cx, cy)


def lua_q(s):
    return '"' + str(s).replace("\\", "/").replace('"', '\\"') + '"'


def node_name(name, used=None):
    """Nombre válido de tool en Fusion, único dentro del comp."""
    n = re.sub(r"[^A-Za-z0-9_]+", "_", (name or "").strip()).strip("_") or "Nodo"
    if n[0].isdigit():
        n = "N_" + n
    if used is not None:
        base, k = n, 2
        while n in used:
            n = "%s_%d" % (base, k)
            k += 1
        used.add(n)
    return n


def tool_block(name, kind, values=None, conns=None, pos=(0, 0), expr=None,
               view="OperatorInfo"):
    lines = ["\t\t%s = %s {" % (name, kind), "\t\t\tCtrlWZoom = false,", "\t\t\tInputs = {"]
    expr = expr or {}
    for k, v in (values or {}).items():
        if v is None:
            continue
        if k == "Center":
            e = expr.get(k)
            lines.append("\t\t\t\tCenter = Input { Value = { %s, %s }%s }," % (
                v[0], v[1],
                ', Expression = %s' % lua_q(e) if e else ""))
        elif k == "PixelAspect":
            lines.append("\t\t\t\tPixelAspect = Input { Value = { 1, 1 }, },")
        elif k == "ClippingMode":
            lines.append("\t\t\t\tClippingMode = Input { Value = FuID { \"%s\" }, }," % v)
        else:
            lines.append("\t\t\t\t%s = Input { Value = %s }," % (k, v))
    for k, (src, out) in (conns or {}).items():
        lines.append("\t\t\t\t%s = Input { SourceOp = %s, Source = %s },"
                     % (k, lua_q(src), lua_q(out)))
    lines.append("\t\t\t},")
    lines.append("\t\t\tViewInfo = %s { Pos = { %s, %s } }," % (
        view, pos[0], pos[1]))
    lines.append("\t\t},")
    return "\n".join(lines)


def instance_block(name, kind, source, values=None, pos=(0, 0)):
    """Instancia de un nodo existente (`Nombre = Tipo { SourceOp = ... }`).

    Fusion guarda las instancias con la clase original y `SourceOp` apuntando
    al nodo maestro; en `Inputs` solo aparecen los parámetros deinstanciados
    que difieren (p. ej. `SoftEdge`, `BorderWidth` o `Invert`). El resto
    (Center, Width, Height, CornerRadius, Angle) sigue al maestro en vivo.
    Sintaxis verificada en `Liquid_Glass_Simple.comp` (`Instance_Rectangle1`).
    """
    lines = ["\t\t%s = %s {" % (name, kind),
             "\t\t\tSourceOp = %s," % lua_q(source),
             "\t\t\tInputs = {"]
    for k, v in (values or {}).items():
        if v is None:
            continue
        if k == "Center":
            lines.append("\t\t\t\tCenter = Input { Value = { %s, %s } },"
                         % (v[0], v[1]))
        else:
            lines.append("\t\t\t\t%s = Input { Value = %s }," % (k, v))
    lines.append("\t\t\t},")
    lines.append("\t\t\tViewInfo = OperatorInfo { Pos = { %s, %s } }," % pos)
    lines.append("\t\t},")
    return "\n".join(lines)


def _hex_of(color):
    c = color or "#ffffff"
    hx = c[1:c.index("@")] if "@" in c else c.lstrip("#")
    if len(hx) == 3:
        hx = "".join(x * 2 for x in hx)
    try:
        return tuple(int(hx[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    except ValueError:
        return (1.0, 1.0, 1.0)


def _im():
    for exe in ("magick", "convert"):
        if shutil.which(exe):
            return exe
    return None


def full_frame_exr(png, rect, fw, fh, exr):
    """Pega el PNG en un canvas transparente del tamaño del frame y lo pasa a EXR.

    Así el Loader aparece ya en su posición sin necesitar un Transform ni Merge."""
    exe = _im()
    if not exe:
        return False
    tmp = exr + ".png"
    x, y = int(round(rect["x"])), int(round(rect["y"]))
    try:
        r = subprocess.run(
            [exe, "-size", "%dx%d" % (fw, fh), "xc:none", png,
             "-geometry", "+%d+%d" % (x, y), "-composite", tmp],
            capture_output=True, timeout=120)
        if r.returncode != 0 or not os.path.isfile(tmp):
            return False
        r = subprocess.run([exe, tmp, "-depth", "16", exr],
                           capture_output=True, timeout=180)
        return r.returncode == 0 and os.path.isfile(exr)
    finally:
        if os.path.isfile(tmp):
            os.remove(tmp)


def text_tracking(px, family=None, style=None, orientation=None):
    """CharacterSpacing de TextPlus para un font-size en px.

    Si la familia/estilo tiene calibración propia se interpola entre sus
    puntos; si no, se usa la curva general de Montserrat.
    """
    px = float(px or 17)
    cal = font_calib(family, style, orientation)
    pts = cal.get("tracking")
    if not pts and cal.get("source") == "opentype-metrics":
        return fontdb.AUTO_TRACKING
    if pts:
        pts = sorted((float(a), float(b)) for a, b in pts)
        if len(pts) == 1:
            return round(pts[0][1], 4)
    else:
        pts = sorted(TEXT_TRACKING_POINTS)
    if px <= pts[0][0]:
        t = pts[0][1]
    elif px >= pts[-1][0]:
        t = pts[-1][1]
    else:
        for (pa, ta), (pb, tb) in zip(pts, pts[1:]):
            if pa <= px <= pb:
                t = ta + (tb - ta) * (px - pa) / (pb - pa)
                break
    lo, hi = (0.9, 1.15) if pts else (0.95, 1.08)
    return round(min(max(t, lo), hi), 4)


def _text_size(px, fw, fh, family=None, style=None):
    """Size de TextPlus a partir del font-size en px del diseño.

    Fusion lo mide como fracción del alto del frame, con un rendimiento real
    ~1,21x mayor (ver TEXT_SIZE_SCALE). Dividir por el ancho dejaba el texto al
    0,5625; dividir sólo por el alto lo dejaba ~1,21x grande.
    """
    scale = font_calib(family, style,
                       fontdb.get_orientation(fw, fh)).get("size_scale")
    if not scale and family:
        # nivel 3: métricas del binario instalado (se persiste como
        # source "opentype-metrics" para no reparsear en cada corrida)
        from .fonts import auto_metrics
        auto = auto_metrics(family, style)
        if auto:
            scale = auto["size_scale"]
    scale = scale or text_size_scale()
    return round(float(px or 17) / ((fh or 1920.0) * scale), 6)


def textplus_block(lay, fw, fh, name, pos=(0, 0), text_link=None):
    t = lay["text"]
    # Fusion busca la fuente por familia y estilo reales: el manifest trae lo
    # que escribe Figma ("Roboto" + "Condensed Thin") y hay que separar el
    # ancho para que coincida con el nombre instalado.
    fam, fstyle = fonts.split_width(t.get("font_family") or "",
                                    t.get("font_style") or "")
    size = _text_size(t.get("font_size_px"), fw, fh, fam, fstyle)
    r, g, b = _hex_of(t.get("color"))
    cx, cy = lay["center_x"], lay["center_y"]
    cx, cy = (fw / 2.0, fh / 2.0) if CENTER_POSITIONS else (cx, cy)
    if text_link:
        styled = ('StyledText = Input {{\n'
                  '\t\t\t\t\tSourceOp = %s,\n'
                  '\t\t\t\t\tSource = "Output",\n'
                  '\t\t\t\t}},' % lua_q(text_link))
    else:
        styled = "StyledText = Input {{ Value = {txt} }},".format(
            txt=lua_q(t.get("content", "")))
    return (
        "\t\t{name} = TextPlus {{\n\t\t\tCtrlWZoom = false,\n\t\t\tInputs = {{\n"
        "\t\t\t\tWidth = Input {{ Value = {fw_i}, }},\n"
        "\t\t\t\tHeight = Input {{ Value = {fh_i}, }},\n"
        # 0 = respetar Width/Height. Con 1 Fusion usa el formato del
        # proyecto y un diseño vertical (1080x1920) saldría apaisado.
        "\t\t\t\tUseFrameFormatSettings = Input {{ Value = 0, }},\n"
        "\t\t\t\t{styled}\n"
        "\t\t\t\tFont = Input {{ Value = {font} }},\n"
        "\t\t\t\tStyle = Input {{ Value = {style} }},\n"
        "\t\t\t\tSize = Input {{ Value = {size} }},\n"
        "\t\t\t\tCharacterSpacing = Input {{ Value = {track} }},\n"
        "\t\t\t\tRed1 = Input {{ Value = {r} }},\n"
        "\t\t\t\tGreen1 = Input {{ Value = {g} }},\n"
        "\t\t\t\tBlue1 = Input {{ Value = {b} }},\n"
        "\t\t\t\tAlpha1 = Input {{ Value = 1 }},\n"
        "\t\t\t\tVerticalJustificationNew = Input {{ Value = 3 }},\n"
        "\t\t\t\tHorizontalJustificationNew = Input {{ Value = 3 }},\n"
        "\t\t\t\tCenter = Input {{ Value = {{{cx}, {cy}}} }},\n"
        "\t\t\t\tAngle = Input {{ Value = {ang} }},\n"
        "\t\t\t}},\n"
        "\t\t\tViewInfo = OperatorInfo {{ Pos = {{ {px}, {py} }} }},\n"
        "\t\t}},"
    ).format(name=name, fw_i=int(round(fw)), fh_i=int(round(fh)),
             styled=styled,
             font=lua_q(fam),
             style=lua_q(fstyle),
             size=size, track=text_tracking(
                 t.get("font_size_px"), fam, fstyle,
                 fontdb.get_orientation(fw, fh)),
             r=r, g=g, b=b,
             cx=round(cx / fw, 6), cy=round(1.0 - cy / fh, 6),
             ang=lay.get("rotation_deg") or 0,
             px=pos[0], py=pos[1])


def _mask_space(fw, fh, ind="\t\t\t\t"):
    """Contexto de máscara explícito: resolución y aspecto del frame.

    Los comps reales de Resolve lo escriben en cada máscara. Sin estos campos
    `EllipseMask` asume un buffer cuadrado y su Height se mide contra el ancho:
    una capa 311x311 en 1920x1080 salía como óvalo vertical.
    """
    return [
        "%sMaskWidth = Input { Value = %d, }," % (ind, int(round(fw))),
        "%sMaskHeight = Input { Value = %d, }," % (ind, int(round(fh))),
        "%sPixelAspect = Input { Value = { 1, 1 }, }," % ind,
        "%sUseFrameFormatSettings = Input { Value = 1, }," % ind,
        "%sClippingMode = Input { Value = FuID { \"None\" }, }," % ind,
    ]


def _lua_num(v):
    """Número Lua compacto: 0 en vez de 0.000000, 0.5 en vez de 0.500000."""
    s = ("%.6f" % float(v)).rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


def _gradient_frame_points(shape, cx, cy, w, h):
    """Start/End del degradado en coords del frame, centrados en la forma.

    El manifest guarda los handles respecto de la caja de la capa (0..1, Y
    arriba); aquí se colocan sobre la caja `w`×`h` que se emite alrededor de
    (`cx`, `cy`).
    """
    def place(p):
        px, py = (list(p or [0.5, 0.5]) + [0.5, 0.5])[:2]
        return [round(cx + (float(px) - 0.5) * w, 6),
                round(cy + (float(py) - 0.5) * h, 6)]

    start = place(shape.get("gradient_start") or [0.5, 1.0])
    end = place(shape.get("gradient_end") or [0.5, 0.0])
    return start, end


def _gradient_lines(shape):
    """Inputs del Background para un relleno degradado nativo de Fusion."""
    stops = shape.get("gradient_stops") or []
    gt = shape.get("gradient_type") or "Linear"
    sx, sy = shape.get("gradient_start") or [0.5, 1.0]
    ex, ey = shape.get("gradient_end") or [0.5, 0.0]
    lines = [
        "\t\t\t\tType = Input { Value = FuID { \"Gradient\" }, },",
        "\t\t\t\tGradientType = Input { Value = FuID { \"%s\" }, }," % gt,
        "\t\t\t\tStart = Input { Value = { %s, %s }, },"
        % (_lua_num(sx), _lua_num(sy)),
        "\t\t\t\tEnd = Input { Value = { %s, %s }, },"
        % (_lua_num(ex), _lua_num(ey)),
        "\t\t\t\tGradient = Input {",
        "\t\t\t\t\tValue = Gradient {",
        "\t\t\t\t\t\tColors = {",
    ]
    for st in stops:
        c = st.get("color") or [1.0, 1.0, 1.0, 1.0]
        lines.append("\t\t\t\t\t\t\t[%s] = { %s }," % (
            _lua_num(st.get("position") or 0.0),
            ", ".join(_lua_num(ch) for ch in c)))
    lines.extend([
        "\t\t\t\t\t\t},",
        "\t\t\t\t\t},",
        "\t\t\t\t},",
    ])
    return lines


def _gradient_shape(shape, cx, cy, w, h):
    """Copia del shape con el degradado ya ubicado en el frame."""
    if not (shape or {}).get("gradient_stops"):
        return shape
    out = dict(shape)
    out["gradient_start"], out["gradient_end"] = _gradient_frame_points(
        shape, cx, cy, w, h)
    return out


def _bg_block(name, fw, fh, color, opacity, mask_name, pos, shape=None):
    """Background enmascarado; degradado nativo si `shape` trae paradas."""
    r, g, b = _hex_of(color)
    gradient = bool((shape or {}).get("gradient_stops"))
    fill_lines = (_gradient_lines(shape) if gradient else [
        "\t\t\t\tTopLeftRed = Input { Value = %s, }," % r,
        "\t\t\t\tTopLeftGreen = Input { Value = %s, }," % g,
        "\t\t\t\tTopLeftBlue = Input { Value = %s, }," % b,
        "\t\t\t\tTopLeftAlpha = Input { Value = %s, }," % opacity,
    ])
    return [
        "\t\t%s = Background {" % name,
        "\t\t\tCtrlWZoom = false,",
        "\t\t\tInputs = {",
        "\t\t\t\tGlobalOut = Input { Value = 149, },",
        "\t\t\t\tWidth = Input { Value = %d, }," % int(round(fw)),
        "\t\t\t\tHeight = Input { Value = %d, }," % int(round(fh)),
        # 0 = usar Width/Height explícitos. Con 1 Fusion toma el formato
        # del comp y al importar el .comp lo inicializa 1:1: las
        # máscaras normalizadas salen estiradas (círculo → óvalo).
        "\t\t\t\tUseFrameFormatSettings = Input { Value = 0, },",
    ] + fill_lines + [
        "\t\t\t\tEffectMask = Input {",
        "\t\t\t\t\tSourceOp = %s," % lua_q(mask_name),
        "\t\t\t\t\tSource = \"Mask\",",
        "\t\t\t\t},",
        "\t\t\t},",
        "\t\t\tViewInfo = OperatorInfo { Pos = { %s, %s } }," % pos,
        "\t\t},",
    ]


def _stroke_width_norm(lay, fw):
    st = (lay.get("shape") or {}).get("stroke") or {}
    return round(float(st.get("width") or 0.0) / fw, 6)


def shape_block(lay, fw, fh, name, pos=(0, 0)):
    """Genera Background + RectangleMask (o EllipseMask) nativos de Fusion para formas."""
    s = lay["shape"]
    opacity = float(s.get("opacity", 1.0))
    cx, cy = _center_xy(round(lay["center_x"] / fw, 6),
                        round(1.0 - lay["center_y"] / fh, 6))
    w = round(lay["width"] / fw, 6)
    is_ellipse = s.get("type") in ("ELLIPSE", "CIRCLE")
    # EllipseMask mide AMBOS ejes contra el ancho del frame (su Width y
    # Height son diámetros); RectangleMask mide Height contra el alto.
    # Con h/fh una elipse 311x311 en 1920x1080 salía 553 px de alto (óvalo).
    h = round(lay["height"] / (fw if is_ellipse else fh), 6)
    # Fusion mide el ángulo al revés que Figma/Penpot.
    angle = -(lay.get("rotation_deg") or 0.0)
    cr = round(float(s.get("corner_radius") or 0.0) / min(lay["width"], lay["height"]) if min(lay["width"], lay["height"]) > 0 else 0.0, 4)
    cr = min(max(cr, 0.0), 0.5)

    mask_kind = "EllipseMask" if is_ellipse else "RectangleMask"

    def mask_lines(mname, border=None):
        lines = [
            "\t\t%s = %s {" % (mname, mask_kind),
            "\t\t\tCtrlWZoom = false,",
            "\t\t\tInputs = {",
            "\t\t\t\tCenter = Input { Value = { %s, %s } }," % (cx, cy),
            "\t\t\t\tWidth = Input { Value = %s, }," % w,
            "\t\t\t\tHeight = Input { Value = %s, }," % h,
            "\t\t\t\tAngle = Input { Value = %s, }," % angle,
        ]
        lines.extend(_mask_space(fw, fh))
        if not is_ellipse and cr > 0:
            lines.append("\t\t\t\tCornerRadius = Input { Value = %s }," % cr)
        if border:
            # Borde: misma silueta hueca con el grosor del trazo.
            lines.extend([
                "\t\t\t\tSolid = Input { Value = 0, },",
                "\t\t\t\tBorderWidth = Input { Value = %s, }," % border,
            ])
        lines.extend([
            "\t\t\t},",
            "\t\t\tViewInfo = OperatorInfo { Pos = { %s, %s } }," % (
                pos[0] - 80, pos[1]),
            "\t\t},",
        ])
        return lines

    parts = _bg_block(name, fw, fh, s.get("color"), opacity,
                      name + "Mask", pos,
                      shape=_gradient_shape(s, cx, cy, w,
                                            round(lay["height"] / fh, 6)))
    parts.extend(mask_lines(name + "Mask"))

    border = _stroke_width_norm(lay, fw)
    if border > 0:
        st = s["stroke"]
        parts.extend(_bg_block(name + "Stroke", fw, fh, st.get("color"),
                               opacity, name + "StrokeMask",
                               (pos[0], pos[1] + 90)))
        parts.extend(mask_lines(name + "StrokeMask", border=border))
    return "\n".join(parts)


def _glass_geometry(lay, fw, fh):
    """Geometría de la lente de vidrio a partir de la capa."""
    s = lay.get("shape") or {}
    g = lay.get("glass") or {}
    is_ellipse = (s.get("type") or g.get("shape_type")) == "ELLIPSE"
    cx, cy = _center_xy(round(lay["center_x"] / fw, 6),
                        round(1.0 - lay["center_y"] / fh, 6))
    side = min(float(lay["width"]), float(lay["height"])) or 1.0
    return {
        "kind": "EllipseMask" if is_ellipse else "RectangleMask",
        "cx": cx, "cy": cy,
        "w": round(lay["width"] / fw, 6),
        # EllipseMask mide sus dos ejes contra el ancho (ver ficha).
        "h": round(lay["height"] / (fw if is_ellipse else fh), 6),
        "angle": lay.get("rotation_deg") or 0.0,
        "corner": None if is_ellipse else round(
            min(max(float(lay.get("corner_radius") or 0.0) / side, 0.0), 0.5), 4),
        "side": side,
    }


def _lens_vals(geo, fw, fh):
    """Inputs de la máscara de la lente (contexto de buffer incluido)."""
    vals = {
        "Center": (geo["cx"], geo["cy"]),
        "Width": geo["w"], "Height": geo["h"], "Angle": geo["angle"],
        "MaskWidth": int(round(fw)), "MaskHeight": int(round(fh)),
        "PixelAspect": (1, 1), "UseFrameFormatSettings": 1,
        "ClippingMode": "None",
    }
    if geo["corner"]:
        vals["CornerRadius"] = geo["corner"]
    return vals


def glass_block(lay, fw, fh, name, pos=(0, 0), radius_px=0.0, tint=1.0,
                backdrop=None):
    """Vidrio "Liquid Glass" con la arquitectura de la receta real.

    Sigue `docs/fusion-nodes/recipes/liquid-glass.md`: la lente refracta el
    fondo con `Displace` (la máscara inset es el campo de desplazamiento y su
    Center alimenta al Displace), se recorta con la máscara nativa de la forma
    y se añade un brillo de borde especular. No hay Glow: solo un `Blur` si la
    escarcha (`frost`) es mayor que cero.

    `<name>Backdrop` (PipeRouter) es la entrada con lo que queda detrás; con
    `backdrop=(nodo, "Output")` se conecta al árbol acumulado de las capas
    inferiores para que la lente refracte contenido real. El resultado final se
    llama `name`, así los efectos aguas abajo enganchan igual que en el resto
    de capas.
    """
    g = lay.get("glass") or {}
    refr = float(g.get("refraction") if g.get("refraction") is not None else 0.8)
    frost = float(g.get("frost") or 0.0)
    depth = float(g.get("depth") if g.get("depth") is not None else 100.0)
    splay = float(g.get("splay") if g.get("splay") is not None else 0.28)
    light_i = float(g.get("light_intensity")
                    if g.get("light_intensity") is not None else 0.8)
    light_a = float(g.get("light_angle")
                    if g.get("light_angle") is not None else -45.0)
    side_px = min(float(lay["width"]), float(lay["height"])) or 1.0
    # Escarcha 0..1 -> blur en píxeles (0 = vidrio limpio, solo refracción).
    frost_px = round(frost * side_px * 0.5, 2)
    if not frost_px and g.get("radius") is not None:
        frost_px = round(float(g["radius"]), 2)
    elif not frost_px:
        frost_px = round(float(radius_px), 2)

    geo = _glass_geometry(lay, fw, fh)
    lens = name + "Lens"
    inset = "Instance_" + name + "Lens"

    parts = [tool_block(name + "Backdrop", "PipeRouter",
                        conns={"Input": backdrop} if backdrop else None,
                        pos=(pos[0] - 560, pos[1]), view="PipeRouterInfo")]
    src = name + "Backdrop"
    if frost_px > 0:
        parts.append(tool_block(name + "Frost", "Blur", {
            "XBlurSize": frost_px,
        }, conns={"Input": (src, "Output")}, pos=(pos[0] - 480, pos[1])))
        src = name + "Frost"

    # lente maestra + copia inset instanciada (solo SoftEdge/BorderWidth se
    # deinstancian: Center, Width, Height, CornerRadius y Angle la siguen).
    parts.append(tool_block(lens, geo["kind"], _lens_vals(geo, fw, fh),
                            pos=(pos[0] - 420, pos[1] + 90)))
    parts.append(instance_block(inset, geo["kind"], lens, {
        "SoftEdge": 0.0079,
        "BorderWidth": -round(0.04 * geo["side"] / fw, 6),
    }, pos=(pos[0] - 420, pos[1] + 190)))

    # Refracción: el mismo campo que alimenta al Displace es la máscara inset;
    # su Center sigue a la lente maestra por Expression (como en la receta).
    parts.append(tool_block(name + "Displace", "Displace", {
        "Center": (geo["cx"], geo["cy"]),
        "Offset": -round(0.0078 * depth, 4),
        "RefractionStrength": round(0.875 * refr, 4),
        "Spread": round(3.0 * splay, 4),
    }, conns={"Input": (src, "Output"), "Foreground": (inset, "Mask")},
        pos=(pos[0] - 260, pos[1]),
        expr={"Center": "%s.Center" % lens}))

    # Brillo de borde especular: anillo (máscara hueca) movido por el ángulo
    # de luz; la intensidad define su alfa (0.8 -> 0.5, la receta anterior).
    lrad = math.radians(light_a)
    lx = round(0.02 * math.cos(lrad), 4)
    ly = round(0.02 * math.sin(lrad), 4)
    rim_a = round(min(max(0.625 * light_i, 0.0), 1.0), 4)
    ring_vals = _lens_vals(geo, fw, fh)
    ring_vals["Solid"] = 0
    ring_vals["BorderWidth"] = 0.003
    ring_vals["Center"] = (round(geo["cx"] + lx, 4), round(geo["cy"] + ly, 4))
    parts.append(tool_block(name + "RimRing", geo["kind"], ring_vals,
                            pos=(pos[0] - 340, pos[1] - 110)))
    parts.append(tool_block(name + "Rim", "Background", {
        "Width": int(round(fw)), "Height": int(round(fh)),
        "UseFrameFormatSettings": 0,
        "TopLeftRed": 1.0, "TopLeftGreen": 1.0, "TopLeftBlue": 1.0,
        "TopLeftAlpha": rim_a,
    }, conns={"EffectMask": (name + "RimRing", "Mask")},
        pos=(pos[0] - 260, pos[1] - 110)))

    # Composición: fondo + brillo, y la refracción recortada por la lente.
    parts.append(tool_block(name + "GlassA", "Merge", {
        "Blend": 1.0,
    }, conns={"Background": (name + "Backdrop", "Output"),
              "Foreground": (name + "Rim", "Output")},
        pos=(pos[0] - 180, pos[1] - 50)))
    parts.append(tool_block(name, "Merge", {
        "Blend": 1.0,
    }, conns={"Background": (name + "GlassA", "Output"),
              "Foreground": (name + "Displace", "Output"),
              "EffectMask": (lens, "Mask")}, pos=(pos[0], pos[1])))

    return "\n".join(parts)


def glass_shadow_block(lay, fw, fh, name, eff, pos=(0, 0)):
    """Sombra paralela de la receta: silueta invertida + DropShadow + Merge.

    Igual que en `Liquid_Glass_Simple.comp`, la sombra no se aplica a la capa
    sino a un `Background` blanco enmascarado por la lente invertida; el
    `Merge` que la compone lleva esa misma máscara invertida como `EffectMask`.
    """
    geo = _glass_geometry(lay, fw, fh)
    inv = "Instance_" + name + "LensInverted"
    src = name + "ShadowSrc"
    parts = [
        instance_block(inv, geo["kind"], name + "Lens", {
            "Invert": 1,
        }, pos=(pos[0] + 120, pos[1] - 140)),
        tool_block(src, "Background", {
            "Width": int(round(fw)), "Height": int(round(fh)),
            "UseFrameFormatSettings": 0,
            "TopLeftRed": 1.0, "TopLeftGreen": 1.0, "TopLeftBlue": 1.0,
            "ApplyMaskInverted": 1,
        }, conns={"EffectMask": (inv, "Mask")},
            pos=(pos[0] + 210, pos[1] - 140)),
        shadow_block(lay, fw, fh, src, eff, pos=(pos[0] + 300, pos[1] - 140),
                     node=name + "Shadow", source=src),
        tool_block(name + "ShadowMerge", "Merge", {
            "Blend": 1.0,
        }, conns={"Background": (name, "Output"),
                  "Foreground": (name + "Shadow", "Output"),
                  "EffectMask": (inv, "Mask")}, pos=(pos[0] + 390, pos[1])),
    ]
    return "\n".join(parts)


def _polyline_input(points, ind="\t"):
    """Literal Fusion de un Polyline cerrado; handles a cero = segmentos rectos.

    Estructura tomada de un comp real de Resolve 21 (PolylineMask), donde cada
    punto es `{ X, Y, LX, LY, RX, RY }` con los handles como offsets.
    Los puntos van relativos al Center de la máscara (0.5, 0.5), no en 0..1
    absoluto: un punto dibujado en el centro del visor queda en X=0.
    """
    pts = []
    # con CENTER_POSITIONS el contorno se centra en su propio centroide
    ox = oy = 0.5
    if CENTER_POSITIONS and points:
        ox = sum(float(p[0]) for p in points) / len(points)
        oy = sum(float(p[1]) for p in points) / len(points)
    for x, y in points:
        pts.append("%s\t{ X = %s, Y = %s, LX = 0, LY = 0, RX = 0, RY = 0 }"
                   % (ind, round(float(x) - ox, 6), round(float(y) - oy, 6)))
    return ("Polyline {\n"
            "%s\tClosed = true,\n"
            "%s\tPoints = {\n" % (ind, ind)
            + ",\n".join(pts) + "\n"
            "%s\t}\n"
            "%s}" % (ind, ind))


def polygon_shape_block(lay, fw, fh, name, pos=(0, 0)):
    """Background relleno con la silueta real de la capa (PolylineMask)."""
    s = lay["shape"]
    paths = [p for p in s.get("paths") or [] if len(p.get("points") or []) >= 3]
    if not paths and len(s.get("vertices") or []) >= 3:
        # Respaldo calculado (polígono regular / estrella) cuando no hay SVG.
        paths = [{"closed": True, "points": s["vertices"]}]
    if not paths:
        return None
    # Un solo contorno: Fusion necesita una máscara por contorno y el relleno
    # solo admite una; los contornos extra se avisan en generate_comp.
    paths = paths[:1]
    opacity = float(s.get("opacity", 1.0))
    border = _stroke_width_norm(lay, fw)

    def polyline_tools(mname, offset, border=None):
        spline = mname + "Polyline"
        lines = [
            "\t\t%s = PolylineMask {" % mname,
            "\t\t\tDrawMode = \"InsertAndModify\",",
            "\t\t\tDrawMode2 = \"InsertAndModify\",",
            "\t\t\tCtrlWZoom = false,",
            "\t\t\tInputs = {",
            "\t\t\t\tFilter = Input { Value = FuID { \"Fast Gaussian\" }, },",
            "\t\t\t\tMaskWidth = Input { Value = %d, }," % int(round(fw)),
            "\t\t\t\tMaskHeight = Input { Value = %d, }," % int(round(fh)),
            "\t\t\t\tPixelAspect = Input { Value = { 1, 1 }, },",
            "\t\t\t\tUseFrameFormatSettings = Input { Value = 1, },",
            "\t\t\t\tClippingMode = Input { Value = FuID { \"None\" }, },",
        ]
        if border:
            lines.extend([
                "\t\t\t\tSolid = Input { Value = 0, },",
                "\t\t\t\tBorderWidth = Input { Value = %s, }," % border,
            ])
        lines.extend([
            "\t\t\t\tPolyline = Input {",
            "\t\t\t\t\tSourceOp = %s," % lua_q(spline),
            "\t\t\t\t\tSource = \"Value\",",
            "\t\t\t\t},",
            "\t\t\t\tPolyline2 = Input {",
            "\t\t\t\t\tValue = Polyline {",
            "\t\t\t\t\t},",
            "\t\t\t\t\tDisabled = true,",
            "\t\t\t\t},",
            "\t\t\t},",
            "\t\t\tViewInfo = OperatorInfo { Pos = { %s, %s } }," % (
                pos[0] - 80, pos[1] + offset),
            "\t\t},",
            "\t\t%s = BezierSpline {" % spline,
            "\t\t\tSplineColor = { Red = 173, Green = 255, Blue = 47 },",
            "\t\t\tCtrlWZoom = false,",
            "\t\t\tNameSet = true,",
            "\t\t\tKeyFrames = {",
            "\t\t\t\t[0] = { 0, Flags = { Linear = true, LockedY = true }, "
            "Value = " + _polyline_input(paths[0]["points"], ind="\t\t\t\t\t\t") + " },",
            "\t\t\t},",
            "\t\t},",
        ])
        return lines

    cx, cy = _center_xy(round(lay["center_x"] / fw, 6),
                        round(1.0 - lay["center_y"] / fh, 6))
    parts = _bg_block(name, fw, fh, s.get("color"), opacity,
                      name + "Mask", pos,
                      shape=_gradient_shape(s, cx, cy,
                                            round(lay["width"] / fw, 6),
                                            round(lay["height"] / fh, 6)))
    parts.extend(polyline_tools(name + "Mask", 0))
    if border > 0:
        st = s["stroke"]
        parts.extend(_bg_block(name + "Stroke", fw, fh, st.get("color"),
                               opacity, name + "StrokeMask",
                               (pos[0], pos[1] + 120)))
        parts.extend(polyline_tools(name + "StrokeMask", 120, border=border))
    return "\n".join(parts)


# -----------------------------------------------------------------------------
# Presets de macros (Reactor / Resolve)
# -----------------------------------------------------------------------------
MACRO_PRESETS = {
    "scale-in": {"file": "Scale In", "role": "text"},
    "letter-slide": {"file": "Letter Slide Up + Fade Bounce", "role": "text"},
    "neo-glow": {"file": "Neo Glow - Starter Pack", "role": "effect"},
}
TEXT_ANIM_PRESETS = {k: v["file"] for k, v in MACRO_PRESETS.items()
                     if v["role"] == "text"}
EFFECT_PRESETS = {k: v["file"] for k, v in MACRO_PRESETS.items()
                  if v["role"] == "effect"}
# tipo de efecto del diseño -> preset (autodetección con --effect auto)
AUTO_EFFECTS = (("glow", "neo-glow"),)

MACRO_DIRS = (
    "~/.local/share/DaVinciResolve/Fusion/Macros",
    "~/Reactor/Deploy/Macros",
    "~/Reactor/Atoms",
    "/opt/resolve/Fusion/Macros",
)
REACTOR_JSON = "~/.config/Reactor/Reactor.json"

# Vonk Ultra (Kartaverse) trae los nodos de datos vJSONFromFile / vJSONGet.
# Con ellos el texto de un TextPlus puede leer un JSON en vez de quedar
# horneado: se edita el JSON y el comp se actualiza.
VONK_DIRS = (
    "~/Reactor/Deploy/Fuses/Kartaverse/Vonk Ultra",
    "~/.local/share/DaVinciResolve/Fusion/Fuses",
    "/opt/resolve/Fusion/Fuses",
)
VONK_FUSES = ("vJSONFromFile.fuse", "vJSONGet.fuse")

_DISCOVERED = None  # caché de discover_macros()


def vonk_available(dirs=None):
    """True si los fuses de JSON de Vonk Ultra están instalados."""
    found = set()
    for d in dirs or VONK_DIRS:
        root = os.path.expanduser(d)
        if not os.path.isdir(root):
            continue
        for dirpath, _dirs, files in os.walk(root):
            for f in files:
                if f in VONK_FUSES:
                    found.add(f)
            if len(found) == len(VONK_FUSES):
                return True
    return len(found) == len(VONK_FUSES)


def _settings_files(dirs=None):
    """Todas las rutas .setting de las carpetas de macros."""
    for d in dirs or MACRO_DIRS:
        root = os.path.expanduser(d)
        if not os.path.isdir(root):
            continue
        for dirpath, _subs, files in os.walk(root):
            for fn in sorted(files):
                if fn.endswith(".setting"):
                    yield os.path.join(dirpath, fn)


def discover_macros(dirs=None, refresh=False):
    """Macros instaladas (Resolve, Reactor o Kartaverse) fuera del registro.

    Solo las que exponen una entrada de imagen (`MainInput1 = InstanceInput`):
    son las que se pueden encadenar detrás de una capa. Las de texto y las
    utilidades no entran. La clave es un slug del nombre del archivo.
    """
    global _DISCOVERED
    if _DISCOVERED is not None and not refresh and dirs is None:
        return _DISCOVERED
    seen = {v["file"] for v in MACRO_PRESETS.values()}
    out = {}
    for path in _settings_files(dirs):
        stem = os.path.basename(path)[:-len(".setting")]
        if stem in seen:
            continue
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                src = f.read()
        except OSError:
            continue
        if not re.search(r"= (?:Macro|Group)Operator \{", src):
            continue
        if "MainInput1 = InstanceInput" not in src:
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")
        if not slug or slug in out or slug in MACRO_PRESETS:
            continue
        seen.add(stem)
        out[slug] = {"file": stem, "role": "effect", "path": path,
                     "discovered": True}
    if dirs is None:
        _DISCOVERED = out
    return out


def find_macro(preset):
    """Ruta del .setting del preset (registro o descubierta), o None."""
    conf = MACRO_PRESETS.get(preset)
    if not conf:
        d = discover_macros().get(preset)
        return d["path"] if d else None
    fname = conf["file"] + ".setting"
    for path in _settings_files():
        if os.path.basename(path) == fname:
            return path
    return None


def preset_info(preset):
    """{file, role, path, discovered} del preset, o None si no se conoce."""
    conf = MACRO_PRESETS.get(preset)
    if conf:
        return {"file": conf["file"], "role": conf["role"],
                "path": find_macro(preset), "discovered": False}
    d = discover_macros().get(preset)
    return dict(d) if d else None


def reactor_repos():
    """Repos configurados en Reactor: {clave: {name, url}}."""
    path = os.path.expanduser(REACTOR_JSON)
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    out = {}
    for k, v in (data.get("Repos") or {}).items():
        if isinstance(v, dict):
            out[k] = {"name": v.get("Name") or k, "url": v.get("URL") or ""}
    return out


def _span(s, start):
    """(ini, fin) del bloque {...} que abre en/después de start."""
    i = s.index("{", start)
    depth = 0
    for k in range(i, len(s)):
        if s[k] == "{":
            depth += 1
        elif s[k] == "}":
            depth -= 1
            if depth == 0:
                return i, k + 1
    raise ValueError("llave sin cerrar")


def _tool_span(s, kind, name):
    """(ini, fin) del tool `name = kind { ... }` dentro del grupo."""
    m = re.search(r"(?m)^[ \t]*(%s = %s \{)" % (re.escape(name), kind), s)
    if not m:
        return None
    return m.start(1), _span(s, m.start(1))[1]


def _named_span(s, name):
    """(ini, fin) del tool `name = Tipo { ... }` sea del tipo que sea."""
    m = re.search(r"(?m)^[ \t]*(%s = [A-Za-z_]\w* \{)" % re.escape(name), s)
    if not m:
        return None
    return m.start(1), _span(s, m.start(1))[1]


def _lua_value(v):
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, (int, float)):
        return "%s" % v
    return lua_q(str(v))


def _upsert_input(tool, key, expr):
    """Reemplaza `key = Input {...}` o lo agrega a la tabla Inputs del tool.

    Acepta `Inputs = {` y `Inputs = ordered() {` (las macros usan la segunda) y
    crea la tabla si el tool no la tiene (p. ej. un PipeRouter vacío).
    """
    m = re.search(r"(?m)^([ \t]*)%s = (?:Instance)?Input \{" % re.escape(key), tool)
    if m:
        j = _span(tool, m.start())[1]
        tail = j + 1 if tool[j:j + 1] == "," else j
        return (tool[:m.start()]
                + "%s%s = Input { %s }," % (m.group(1), key, expr)
                + tool[tail:])
    im = re.search(r"(?m)^([ \t]*)Inputs = (?:ordered\(\) )?\{", tool)
    if not im:
        # tool sin tabla Inputs: se la creamos justo después del encabezado
        head = re.search(r"(?m)^[ \t]*[A-Za-z_]\w* = [A-Za-z_]\w* \{", tool)
        if not head:
            return tool
        line = tool.find("\n", head.end())
        if line < 0:
            # tool en una sola línea: la tabla va inline
            return (tool[:head.end()]
                    + " Inputs = { %s = Input { %s } }," % (key, expr)
                    + tool[head.end():])
        line += 1
        ind = re.match(r"^[ \t]*", tool).group(0)
        return (tool[:line]
                + ind + "\tInputs = {\n"
                + ind + "\t\t%s = Input { %s },\n" % (key, expr)
                + ind + "\t},\n"
                + tool[line:])
    close = _span(tool, im.start())[1] - 1
    line = tool.rfind("\n", 0, close) + 1
    # el input anterior puede ser el último y no llevar coma: se la agregamos
    prev_end = line - 1
    prev_start = tool.rfind("\n", 0, prev_end) + 1
    if (not tool[prev_start:prev_end].rstrip().endswith(",")
            and prev_start > im.start()):
        tool = tool[:prev_end] + "," + tool[prev_end:]
        line += 1
    indent = im.group(1) + "\t"
    return (tool[:line] + "%s%s = Input { %s },\n" % (indent, key, expr)
            + tool[line:])


def _drop_input(tool, key):
    m = re.search(r"(?m)^[ \t]*%s = Input \{" % re.escape(key), tool)
    if not m:
        return tool
    j = _span(tool, m.start())[1]
    if tool[j:j + 1] == ",":
        j += 1
    return tool[:m.start()] + tool[tool.index("\n", j) + 1:]


def available_presets():
    """Presets del registro + macros descubiertas, con su ruta instalada."""
    out = [{"preset": k, "file": v["file"], "role": v["role"],
            "path": find_macro(k), "discovered": False}
           for k, v in sorted(MACRO_PRESETS.items())]
    for k, v in sorted(discover_macros().items()):
        out.append(dict(v, preset=k))
    return out


def _macro_block(preset, name):
    """(bloque renombrado, tipo) de la macro, o None si no está instalada."""
    path = find_macro(preset)
    if not path:
        return None
    with open(path, encoding="utf-8") as f:
        src = f.read()
    m = re.search(r"(?m)^([ \t]*)([A-Za-z_]\w* = (GroupOperator|MacroOperator) \{)", src)
    if not m:
        return None
    indent = m.group(1)
    group = src[m.start(2):_span(src, m.start(2))[1]]
    # los tools internos viven en el ámbito del grupo: solo cambia su nombre
    group = indent + name + group[group.index(" ="):]
    return group, m.group(3)


def macro_param_index(preset):
    """Índice de controles expuestos: nombre -> {tool, input, default, min, max}.

    Es lo que la macro ofrece en su página "Controls": el "Atom to Markdown"
    hecho a mano sobre los InstanceInput del .setting.
    """
    path = find_macro(preset)
    if not path:
        return {}
    with open(path, encoding="utf-8") as f:
        src = f.read()
    m = re.search(r"(?m)^[ \t]*Inputs = ordered\(\) \{", src)
    if not m:
        return {}
    a, b = _span(src, m.start())
    block = src[a:b]
    out = {}
    for im in re.finditer(r"(?m)^[ \t]*([A-Za-z_]\w*) = InstanceInput \{", block):
        s, e = _span(block, im.start())
        body = block[s:e]
        d = {}
        for key in ("SourceOp", "Source"):
            km = re.search(r'%s = "([^"]*)"' % key, body)
            if km:
                d[key.lower()] = km.group(1)
        for key in ("Default", "MinScale", "MaxScale"):
            km = re.search(r"%s = ([-\d.]+)" % key, body)
            if km:
                d[key.lower()] = float(km.group(1))
        if "sourceop" in d and "source" in d:
            d["tool"], d["input"] = d.pop("sourceop"), d.pop("source")
            out[im.group(1)] = d
    return out


def macro_controls(preset):
    """{control expuesto: (tool interno, input)} de los InstanceInput del macro."""
    return {k: (v["tool"], v["input"])
            for k, v in macro_param_index(preset).items()}


def inject_macro(preset, lay, fw, fh, name, source=None, params=None,
                 text_link=None):
    """Macro de Reactor con los valores de la capa; None si no está instalada.

    `source` conecta la entrada de imagen (MainInput1) al output de ese nodo;
    `params` sobrescribe controles expuestos (p. ej. {"Intensity": 0.4});
    `text_link` conecta el texto del TextPlus al output de otro nodo (Vonk).
    """
    got = _macro_block(preset, name)
    if not got:
        return None
    group, kind = got

    if source is not None:
        # macro de efectos: misma mecánica para MacroOperator y GroupOperator
        ctrls = macro_controls(preset)
        edits = []
        c = ctrls.get("MainInput1")
        if not c:
            return None
        edits.append((c[0], c[1],
                      "SourceOp = %s, Source = \"Output\"" % lua_q(source)))
        for key, val in (params or {}).items():
            c = ctrls.get(key)
            if not c or "." in c[1] or key == "MainInput1":
                continue
            edits.append((c[0], c[1], "Value = " + _lua_value(val)))
        for tool_name, inp, expr in edits:
            ts = _named_span(group, tool_name)
            if not ts:
                continue
            tool = group[ts[0]:ts[1]]
            tool = _upsert_input(tool, inp, expr)
            group = group[:ts[0]] + tool + group[ts[1]:]
        return group + ","

    ts = _tool_span(group, "TextPlus", "Template")
    if not ts:
        return None
    tool = group[ts[0]:ts[1]]

    t = lay["text"]
    size = _text_size(t.get("font_size_px"), fw, fh, t.get("font_family"),
                      t.get("font_style"))
    r, g, b = _hex_of(t.get("color"))
    cx = round(lay["center_x"] / fw, 6)
    cy = round(1.0 - lay["center_y"] / fh, 6)

    tool = _upsert_input(tool, "Width", "Value = %d" % int(round(fw)))
    tool = _upsert_input(tool, "Height", "Value = %d" % int(round(fh)))
    tool = _upsert_input(tool, "UseFrameFormatSettings", "Value = 0")
    tool = _drop_input(tool, "GlobalOut")
    tool = _upsert_input(tool, "Font",
                         "Value = " + lua_q(t.get("font_family") or "Open Sans"))
    tool = _upsert_input(tool, "Style",
                         "Value = " + lua_q(t.get("font_style") or "Bold"))
    tool = _upsert_input(tool, "Size", "Value = %s" % size)
    tool = _upsert_input(tool, "CharacterSpacing",
                         "Value = %s" % text_tracking(
                             t.get("font_size_px"), t.get("font_family"),
                             t.get("font_style"),
                             fontdb.get_orientation(fw, fh)))
    tool = _upsert_input(tool, "Center", "Value = { %s, %s }" % (cx, cy))
    for k, v in (("Red1", r), ("Green1", g), ("Blue1", b), ("Alpha1", 1)):
        tool = _upsert_input(tool, k, "Value = %s" % v)

    if text_link:
        linked = "SourceOp = %s, Source = \"Output\"" % lua_q(text_link)
    else:
        linked = None

    if preset == "letter-slide":
        # StyledText está cableado desde el Follower: el texto va ahí
        fs = _tool_span(group, "StyledTextFollower", "FollowerLetterAnimation")
        if not fs:
            return None
        follower = group[fs[0]:fs[1]]
        follower = _upsert_input(follower, "Text",
                                 linked or "Value = " + lua_q(t.get("content", "")))
        group = group[:fs[0]] + follower + group[fs[1]:]
    else:
        tool = _upsert_input(tool, "StyledText",
                             linked or "Value = " + lua_q(t.get("content", "")))

    return group[:ts[0]] + tool + group[ts[1]:] + ","


def anim_text_block(preset, lay, fw, fh, name, text_link=None):
    """Compatibilidad: macro de texto con los valores de la capa."""
    return inject_macro(preset, lay, fw, fh, name, text_link=text_link)


SHADOW_DEFAULTS = {
    "isLegacyComp": 0,
    "isLegacyBlur": 0,
    "blendGroup": 0,
    "blendIn": 1,
    "blend": 0,
    "ignoreContentShape": 0,
    "legacyIsProcessRGBOnly": 0,
    "IsNoTemporalFramesReqd": 0,
    "srcProcessingAlphaMode": 2,
    "dstProcessingAlphaMode": 2,
    "resolvefxVersion": '"2.1"',
}


def shadow_effect(lay):
    """Primer efecto de sombra visible de la capa, o None."""
    for e in lay.get("effects") or []:
        if not isinstance(e, dict):
            continue
        if "shadow" in str(e.get("type") or "").lower() and e.get("visible", True):
            return e
    return None


def _shadow_rgba(c):
    """Color de la sombra -> (r, g, b, alpha) normalizados."""
    if isinstance(c, dict):
        return (float(c.get("r", 0.0)), float(c.get("g", 0.0)),
                float(c.get("b", 0.0)),
                float(c.get("a", c.get("alpha", 0.5))))
    if isinstance(c, str) and c:
        r, g, b = _hex_of(c)
        a = c[c.index("@") + 1:c.index("%")] if "@" in c and "%" in c else "100"
        try:
            return (r, g, b, float(a) / 100.0)
        except ValueError:
            return (r, g, b, 1.0)
    return (0.0, 0.0, 0.0, 0.5)


def shadow_block(lay, fw, fh, name, eff, pos=(0, 0),
                 node=None, source=None):
    """DropShadow de ResolveFX sobre el nodo de la capa.

    Clase e inputs tomados de un comp real de Resolve 21: la imagen entra por
    `Source`, la distancia y el blur van normalizados respecto del ancho del
    frame y el angulo en grados (0 = derecha, sentido antihorario).
    """
    off = eff.get("offset") or {}
    if isinstance(off, (list, tuple)):
        # FigCraft 0.20 entrega el desplazamiento como [x, y]
        off = {"x": off[0] if off else 0, "y": off[1] if len(off) > 1 else 0}
    if not isinstance(off, dict):
        off = {}
    dx = float(eff.get("offsetX", off.get("x", 0)) or 0)
    dy = float(eff.get("offsetY", off.get("y", 0)) or 0)
    blur = float(eff.get("blur") or eff.get("radius") or 0)
    r, g, b, a = _shadow_rgba(eff.get("color"))
    angle = eff.get("angle")
    if angle is None:
        # Figma crece hacia abajo: se invierte para el angulo de Fusion
        # Fusion mide el ángulo en pantalla (horario, Y hacia abajo), igual que Figma
        angle = math.degrees(math.atan2(dy, dx)) % 360.0
    vals = dict(SHADOW_DEFAULTS)
    vals.update({
        "shadowStrength": round(a, 4),
        "shadowAngle": round(float(angle), 4),
        "ShadowDistance": round(math.hypot(dx, dy) / fw, 6) if fw else 0.0,
        "shadowBlur": round(blur / fw, 6) if fw else 0.0,
        "shadowColorRed": round(r, 4),
        "shadowColorGreen": round(g, 4),
        "shadowColorBlue": round(b, 4),
    })
    return tool_block(node or (name + "Shadow"),
                      "ofx.com.blackmagicdesign.resolvefx.DropShadow", vals,
                      conns={"Source": (source or name, "Output")}, pos=pos)


def _camel(s):
    """'neo-glow' -> 'NeoGlow' (para el nombre del nodo del efecto)."""
    return "".join(p[:1].upper() + p[1:]
                   for p in re.split(r"[^A-Za-z0-9]+", s) if p)


def generate_comp(manifest, outdir, log=print, text_anim="none", effect="none",
                  effect_params=None, link_text=False):
    """Escribe <outdir>/fusion/<frame>.comp con nodos sueltos (sin cables).

    `text_anim` aplica una macro de texto a las capas de texto. `effect` aplica
    una macro de efectos a cada capa (texto, forma o imagen); con "auto" se
    elige según los efectos que trae el diseño (`lay["effects"]`). Con
    `link_text` y Vonk Ultra instalado, cada texto lee un JSON en vez de quedar
    horneado.
    """
    fw = float(manifest["frame"]["width"])
    fh = float(manifest["frame"]["height"])
    fdir = os.path.join(outdir, "fusion")
    os.makedirs(fdir, exist_ok=True)
    safe = re.sub(r"[^\w\-]+", "_", manifest["source"]["frame_name"]) or "comp"
    comp_path = os.path.join(fdir, safe + ".comp")

    use_vonk = bool(link_text)
    if use_vonk and not vonk_available():
        log("  aviso: Vonk Ultra (vJSONFromFile/vJSONGet) no está instalado; "
            "los textos quedan horneados")
        use_vonk = False

    def effect_of(lay):
        if effect in (None, "", "none"):
            return None
        if effect != "auto":
            return effect
        for e in lay.get("effects") or []:
            if not isinstance(e, dict):
                continue
            t = str(e.get("type") or "").lower()
            for needle, preset in AUTO_EFFECTS:
                if needle in t:
                    return preset
        return None

    tools, used, created = [], set(), []
    warned, unknown = set(), set()
    prev_out = None

    json_file, json_ref, json_tool, links = None, None, None, {}
    if use_vonk:
        json_file = os.path.join(fdir, safe + "_textos.json")
        json_ref = os.path.abspath(json_file)
        json_tool = node_name("TextosJSON", used)

    for i, lay in enumerate(manifest["layers"]):
        name = node_name(lay.get("name"), used)
        pos = ((i % GRID_COLS) * GRID_DX, (i // GRID_COLS) * GRID_DY)
        if lay.get("text"):
            link = None
            if use_vonk:
                link = node_name(name + "JSON", used)
                tools.append(tool_block(link, "Fuse.vJSONGet", {
                    "Key": lua_q(name),
                }, conns={"Input": (json_tool, "Output")},
                   pos=(pos[0], pos[1] + 40)))
                links[name] = lay["text"].get("content", "")
            block = None
            if text_anim not in (None, "", "none"):
                block = anim_text_block(text_anim, lay, fw, fh, name,
                                        text_link=link)
                if block is None and "text" not in warned:
                    log("  aviso: preset de texto %r no está instalado en Resolve/"
                        "Reactor; uso TextPlus pelado" % text_anim)
                    warned.add("text")
            tools.append(block or textplus_block(lay, fw, fh, name, pos=pos,
                                                 text_link=link))
            created.append(name)
        elif lay.get("shape"):
            block = (polygon_shape_block(lay, fw, fh, name, pos=pos)
                     if (lay["shape"].get("paths")
                         or lay["shape"].get("vertices"))
                     else shape_block(lay, fw, fh, name, pos=pos))
            if block is None:
                log("  aviso: la forma %r no tiene contorno válido; queda fuera"
                    % lay.get("name"))
                continue
            if len(lay["shape"].get("paths") or []) > 1:
                log("  aviso: la forma %r tiene %d contornos; uso el principal"
                    % (lay.get("name"),
                       len(lay["shape"]["paths"])))
            tools.append(block)
            created.append(name)
        elif lay.get("glass"):
            # sin desenfoque por defecto: el vidrio es refracción, no frost
            radius = float((lay.get("glass") or {}).get("blur") or 0.0)
            tools.append(glass_block(
                lay, fw, fh, name, pos=pos, radius_px=radius,
                backdrop=(prev_out, "Output") if prev_out else None))
            created.append(name)
        else:
            png = os.path.join(outdir, lay["png"])
            exr = os.path.join(fdir, os.path.basename(png)[:-4] + ".exr")
            if not full_frame_exr(png, lay["png_rect"], int(fw), int(fh), exr):
                log("  aviso: no pude preparar %s como EXR; la capa %r queda fuera"
                    % (png, lay.get("name")))
                continue
            tools.append(tool_block(name, "Loader", {
                "Filename": lua_q(os.path.abspath(exr)),
                "FormatID": lua_q("OpenEXRFormat"),
                "MissingFrames": lua_q("Next Frames"),
            }, pos=pos))
            created.append(name)

            if lay.get("glass"):
                radius = float((lay.get("glass") or {}).get("radius") or 8.0)
                # SoftGlowSize normalizado: radio del vidrio / alto del frame
                size = round(min(max(radius / fh, 0.001), 0.25), 4)
                tools.append(tool_block(name + "SoftGlow", "SoftGlow", {
                    "ApplyMode": lua_q("Screen"),
                    "SoftGlowSize": size,
                    "SoftGlowGain": 1.0,
                }, conns={"Input": (name, "Output")},
                   pos=(pos[0], pos[1] + 60)))

        # macro de efectos aguas abajo del nodo principal de la capa
        # sombra paralela: DropShadow de ResolveFX aplicado sobre el nodo de la capa
        out_src = name
        sh = shadow_effect(lay)
        if sh:
            if lay.get("glass"):
                # receta Liquid Glass: silueta invertida + DropShadow + Merge
                tools.append(glass_shadow_block(lay, fw, fh, name, sh,
                                                pos=(pos[0] + 60, pos[1] + 60)))
                out_src = name + "ShadowMerge"
            else:
                tools.append(shadow_block(lay, fw, fh, name, sh,
                                          pos=(pos[0] + 60, pos[1] + 60)))
                out_src = name + "Shadow"

        preset = effect_of(lay)
        if preset:
            macro = inject_macro(preset, lay, fw, fh, name + _camel(preset),
                                 source=out_src, params=effect_params)
            if macro is None:
                if preset not in warned:
                    log("  aviso: preset de efecto %r no está instalado en "
                        "Resolve/Reactor; las capas quedan sin efecto" % preset)
                    warned.add(preset)
            else:
                tools.append(macro)
        elif effect == "auto":
            for e in lay.get("effects") or []:
                if not isinstance(e, dict):
                    continue
                t = str(e.get("type") or "").lower()
                if not any(n in t for n, _p in AUTO_EFFECTS):
                    unknown.add(t)

        # lo último emitido es el "fondo acumulado" que verá la próxima capa
        prev_out = out_src

    if unknown:
        log("  aviso: efectos sin preset para %s; si vienen de Reactor/"
            "Kartaverse, aplicá la macro a mano" % ", ".join(sorted(unknown)))

    if use_vonk and links:
        tools.insert(0, tool_block(json_tool, "Fuse.vJSONFromFile", {
            "Input": lua_q(json_ref),
        }, pos=(-160, 0)))
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(links, f, ensure_ascii=False, indent=1)
            f.write("\n")

    comp = "{\n\tTools = ordered() {\n" + "\n".join(tools) + \
        "\n\t},\n\tActiveTool = " + lua_q(created[0] if created else "") + "\n}\n"
    with open(comp_path, "w") as f:
        f.write(comp)
    return comp_path
