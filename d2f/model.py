"""De un frame de FigCraft a manifest.json + capas PNG (esquema figma2fusion)."""
import json
import math
import os
import re

from .svgpath import simplify, svg_geometry, to_comp

CONTAINERS = {"FRAME", "GROUP", "COMPONENT", "COMPONENT_SET", "SECTION"}

# Formas con relleno sólido que se emiten como geometría nativa de Fusion
SHAPE_TYPES = ("RECTANGLE", "ROUNDED_RECTANGLE", "ELLIPSE", "CIRCLE",
               "TRIANGLE", "POLYGON", "STAR", "VECTOR", "LINE", "ARROW")

# Alias de los formatos a las dos ramas nativas de Fusion.
SHAPE_KIND = {
    "RECTANGLE": "RECTANGLE",
    "ROUNDED_RECTANGLE": "RECTANGLE",
    "ELLIPSE": "ELLIPSE",
    "CIRCLE": "ELLIPSE",
    "TRIANGLE": "POLYGON",
    "POLYGON": "POLYGON",
    "STAR": "STAR",
    "VECTOR": "VECTOR",
    "LINE": "LINE",
    "ARROW": "ARROW",
}

DEFAULT_INNER_RATIO = 0.382
DEFAULT_POLYGON_SIDES = 5


def slug(name, used):
    base = re.sub(r"[^A-Za-z0-9]+", "_", name or "").strip("_")[:48] or "capa"
    if base not in used:
        used.add(base)
        return base
    i = 2
    while "%s_%d" % (base, i) in used:
        i += 1
    out = "%s_%d" % (base, i)
    used.add(out)
    return out


def subtree_has_text(node):
    if node.get("type") == "TEXT":
        return True
    return any(subtree_has_text(c) for c in node.get("children") or [])


def visible_fills(node):
    return [f for f in (node.get("fills") or [])
            if isinstance(f, dict) and f.get("visible", True)]


def _visible_effects(node):
    """Efectos visibles de la capa, ignorando entradas que no sean dicts."""
    return [e for e in (node.get("effects") or [])
            if isinstance(e, dict) and e.get("visible", True)]


def glass_effect(node):
    for e in _visible_effects(node):
        if e.get("type") in ("backgroundBlur", "glass"):
            return e
    return None


def image_fills(node):
    return [f for f in visible_fills(node) if f.get("type") == "image"]


GRADIENT_TYPES = {
    "GRADIENT_LINEAR": "Linear",
    "GRADIENT_RADIAL": "Radial",
    "GRADIENT_ANGULAR": "Angle",
    "GRADIENT_DIAMOND": "Diamond",
}

# FigCraft normaliza el relleno a {type: "gradient", kind: "linear"}.
GRADIENT_KINDS = {
    "linear": "Linear",
    "radial": "Radial",
    "angular": "Angle",
    "angle": "Angle",
    "diamond": "Diamond",
}


def gradient_kind(fill):
    """Tipo de degradado de un fill, aceptando Figma REST y FigCraft.

    Figma REST trae ``type = "GRADIENT_LINEAR"`` (y variantes). FigCraft
    normaliza todo a ``type = "gradient"`` con ``kind = "linear"``.
    """
    t = fill.get("type")
    if t in GRADIENT_TYPES:
        return GRADIENT_TYPES[t]
    if str(t).lower() != "gradient":
        return None
    kind = fill.get("kind") or fill.get("gradientType")
    if isinstance(kind, str) and kind.lower() in GRADIENT_KINDS:
        return GRADIENT_KINDS[kind.lower()]
    if isinstance(kind, (int, float)):
        return {0: "Linear", 1: "Radial", 2: "Angle",
                3: "Diamond"}.get(int(kind), "Linear")
    return "Linear"


def gradient_fill(node):
    """Primer relleno degradado visible con paradas de color.

    Un fill `gradient` sin `stops` no se puede dibujar nativo: se descarta y
    la capa cae a raster como cualquier otro relleno no representable.
    """
    for f in visible_fills(node):
        if gradient_kind(f) and _gradient_stops(f):
            return f
    return None


def _rgba(color):
    """Color de una parada como [r, g, b, a] normalizado 0..1."""
    if isinstance(color, str):
        hx = color.lstrip("#")
        if len(hx) == 3:
            hx = "".join(x * 2 for x in hx)
        try:
            rgb = [int(hx[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
            return [round(v, 4) for v in rgb] + [1.0]
        except (ValueError, IndexError):
            return [1.0, 1.0, 1.0, 1.0]
    if isinstance(color, dict):
        def ch(k):
            try:
                return round(min(max(float(color.get(k, 0.0)), 0.0), 1.0), 4)
            except (TypeError, ValueError):
                return 0.0
        return [ch("r"), ch("g"), ch("b"), ch("a") if "a" in color else 1.0]
    return [1.0, 1.0, 1.0, 1.0]


def _gradient_stops(fill):
    """Paradas ordenadas [{position, color}] con el alfa por la opacidad."""
    try:
        op = float(fill.get("opacity", 1.0))
    except (TypeError, ValueError):
        op = 1.0
    stops = []
    for st in fill.get("stops") or fill.get("gradientStops") or []:
        if not isinstance(st, dict):
            continue
        col = _rgba(st.get("color"))
        col[3] = round(min(max(col[3] * op, 0.0), 1.0), 4)
        stops.append({"position": round(_num(st.get("position"), 0.0), 4),
                      "color": col})
    stops.sort(key=lambda s: s["position"])
    return stops


def _gradient_points(fill, kind):
    """Handles del degradado respecto de la caja de la capa (0..1, Y arriba).

    Se guardan locales y `comp.py` los coloca sobre la forma ya emitida, así
    el degradado respeta la posición del diseño y el modo de centrado.
    """
    def local(p):
        if isinstance(p, dict):
            hx, hy = p.get("x"), p.get("y")
        else:
            hx, hy = (list(p) + [0.5, 0.5])[:2]
        hx = _num(hx, 0.5) or 0.0
        hy = _num(hy, 0.5) or 0.0
        return [round(hx, 6), round(1.0 - hy, 6)]

    handles = fill.get("gradientHandlePositions") or []
    if len(handles) < 2:
        start, end = fill.get("from"), fill.get("to")
        handles = [start, end] if start and end else []
    if len(handles) >= 2:
        return local(handles[0]), local(handles[1])
    if kind == "Linear":
        return [0.5, 1.0], [0.5, 0.0]
    return [0.5, 0.5], [1.0, 0.5]



def _intersects(a, b):
    """True si dos cajas {x, y, width, height} se solapan."""
    if not a or not b:
        return True
    return not (a["x"] + a["width"] <= b["x"]
                or b["x"] + b["width"] <= a["x"]
                or a["y"] + a["height"] <= b["y"]
                or b["y"] + b["height"] <= a["y"])


def _svg_paths(m, node_id, dest, box, fw, fh):
    """Exporta la capa a SVG y devuelve sus subcaminos en coordenadas del comp."""
    out = m.call("export", ids=[node_id], format="svg",
                 includeBoundingBox=True, path=dest)
    if isinstance(out, str):
        raise RuntimeError("figcraft-cli no pudo exportar el SVG de la capa:\n%s" % out)
    with open(dest, encoding="utf-8") as f:
        geo = svg_geometry(f.read())
    paths = []
    for p in geo["paths"]:
        pts = to_comp(p["points"],
                      (box["x"], box["y"], box["width"], box["height"]), fw, fh)
        pts = simplify(pts, 0.0008)
        if len(pts) >= 3:
            paths.append({"points": [[round(x, 6), round(y, 6)] for x, y in pts],
                          "closed": p["closed"]})
    return paths


GROUP_CONTAINERS = {"FRAME", "GROUP", "COMPONENT", "COMPONENT_SET",
                    "INSTANCE", "SECTION"}


def _num_xy(node):
    try:
        return float(node.get("x")), float(node.get("y"))
    except (TypeError, ValueError):
        return None


def _node_bounds(node, parent_origin=(0.0, 0.0)):
    """Bounds absolutos del nodo: absoluteBounds o x/y relativos al padre."""
    b = node.get("absoluteBounds") or node.get("absoluteBoundingBox")
    if isinstance(b, dict) and all(k in b for k in ("x", "y", "width", "height")):
        return {"x": float(b["x"]), "y": float(b["y"]),
                "width": float(b["width"]), "height": float(b["height"])}
    try:
        w = float(node.get("width") or 0)
        h = float(node.get("height") or 0)
    except (TypeError, ValueError):
        w = h = 0.0
    xy = _num_xy(node)
    ox, oy = parent_origin
    if xy is not None:
        return {"x": ox + xy[0], "y": oy + xy[1], "width": w, "height": h}
    # último recurso: transform [a,b,c,d,tx,ty] relativo al padre
    tr = node.get("transform")
    if isinstance(tr, list) and len(tr) >= 6:
        try:
            return {"x": ox + float(tr[4]), "y": oy + float(tr[5]),
                    "width": w, "height": h}
        except (TypeError, ValueError):
            pass
    return {"x": ox, "y": oy, "width": w, "height": h}


def collect_units(m, frame_id):
    """Capas hoja del frame, recorriendo contenedores anidados.

    Cada entrada es un dict `{id, opacity, group, bounds}` en orden visual
    (de abajo hacia arriba). Los contenedores (`GROUP`, `FRAME` anidado,
    `COMPONENT`, `INSTANCE`, `SECTION` o cualquier nodo con `children` que no
    sea una operación booleana) se recorren recursivamente:
    - si el contenedor tiene `visible == False` se omite toda su rama;
    - se acumula la opacidad del grupo (`parent_op * child_op`);
    - las coordenadas se resuelven con `absoluteBounds` o, si faltan, con la
      posición relativa de cada hijo al origen del padre;
    - si el contenedor aporta relleno/efectos/trazos propios se conserva
      también como capa, antes que sus hijos;
    - cada hoja recuerda el nombre de su grupo para prefijar el nodo en Fusion.
    """
    tree = m.call("get_node", id=frame_id, depth=20)
    units = []
    frame_xy = _num_xy(tree)
    frame_parent = (frame_xy if frame_xy is not None else (0.0, 0.0))

    def is_container(node):
        t = str(node.get("type") or "").upper()
        if t == "BOOLEAN_OPERATION":
            return False
        if t in GROUP_CONTAINERS:
            return True
        return bool(node.get("children"))

    def walk(node, parent_op, group, parent_origin):
        for child in node.get("children") or []:
            if child.get("visible") is False:
                continue
            op = parent_op * float(child.get("opacity", 1) or 1)
            bounds = _node_bounds(child, parent_origin)
            origin = (bounds["x"], bounds["y"])
            name = child.get("name") or ("Nodo %s" % child.get("id"))
            if is_container(child):
                full = child
                if "children" in child and child.get("type") in CONTAINERS:
                    full = m.call("get_node", id=child["id"], depth=20)
                if (visible_fills(child) or child.get("effects")
                        or child.get("strokes")):
                    units.append({"id": child["id"], "opacity": parent_op,
                                  "group": group, "bounds": bounds,
                                  "own_opacity": float(child.get("opacity", 1) or 1)})
                sub = (group + " / " + name) if group else name
                walk(full, op, sub, origin)
            else:
                units.append({"id": child["id"], "opacity": parent_op,
                              "group": group, "bounds": bounds,
                              "own_opacity": float(child.get("opacity", 1) or 1)})

    walk(tree, 1.0, "", frame_parent)
    return units


def _hex(color, default="#FFFFFF"):
    if not color:
        return default
    if isinstance(color, str):
        return color.upper() if color.startswith("#") else "#" + color.upper()
    if isinstance(color, dict):
        def ch(k):
            return max(0, min(255, round(float(color.get(k, 0)) * 255)))
        return "#%02X%02X%02X" % (ch("r"), ch("g"), ch("b"))
    return default


def _color_at(fills):
    """El color del primer fill sólido visible, como #RRGGBB@NN%."""
    for f in fills:
        if not isinstance(f, dict):
            continue
        if f.get("type") == "solid":
            opacity = f.get("opacity", 1)
            return "%s@%d%%" % (_hex(f.get("color")), round(float(opacity) * 100))
    return None


def _num(value, default=None):
    try:
        return float(str(value).replace("px", "").strip())
    except (TypeError, ValueError):
        return default


def _line_height(node):
    lh = node.get("lineHeight")
    size = _num(node.get("fontSize"), 16.0)
    if isinstance(lh, (int, float)):
        return float(lh)
    n = _num(lh)
    if n:
        return n
    return round(size * 1.2, 2)


def _stroke_entry(node):
    """{color, width} del primer trazo sólido visible, o None."""
    for st in node.get("strokes") or []:
        if not isinstance(st, dict):
            continue
        if st.get("visible") is False or st.get("type") != "solid":
            continue
        width = _num(node.get("strokeWeight"), 0.0) or 0.0
        if width <= 0:
            return None
        return {"color": _color_at([st]) or "#FFFFFF@100%", "width": width}
    return None


def _shape_vertices(kind, node, box, fw, fh, shape):
    """Vértices del contorno en coordenadas del comp (0..1, Y hacia arriba).

    Respaldo cuando no se puede leer el SVG de la capa: polígonos regulares y
    estrellas se calculan desde la caja de la capa; los vectores quedan sin
    vértices (su geometría real solo está en el SVG).
    """
    if kind not in ("POLYGON", "STAR"):
        return None
    cx = box["x"] + box["width"] / 2.0
    cy = box["y"] + box["height"] / 2.0
    angles = []
    if kind == "POLYGON":
        n = int(shape.get("sides") or DEFAULT_POLYGON_SIDES)
        angles = [(-90.0 + 360.0 * i / n, 1.0) for i in range(max(n, 3))]
    else:
        n = int(shape.get("points") or DEFAULT_POLYGON_SIDES)
        inner = float(shape.get("inner_ratio") or DEFAULT_INNER_RATIO)
        angles = [(-90.0 + 180.0 * i / n, 1.0 if i % 2 == 0 else inner)
                  for i in range(max(n, 3) * 2)]
    rot = float(node.get("rotation") or 0.0)
    pts = []
    for deg, scale in angles:
        th = math.radians(deg + rot)  # Figma rota en sentido horario
        dx = scale * (box["width"] / 2.0) * math.cos(th)
        dy = scale * (box["height"] / 2.0) * math.sin(th)
        pts.append([round((cx + dx) / fw, 6), round(1.0 - (cy + dy) / fh, 6)])
    return pts


def _shape_entry(node, box, fill, fw, fh):
    """Metadatos editables de una forma para emitirla nativa en Fusion."""
    raw = node.get("type")
    kind = SHAPE_KIND.get(raw, raw)
    out = {
        "type": kind,
        "source_type": raw,
        "color": _color_at([fill]) or "#FFFFFF@100%",
        "opacity": float(fill.get("opacity", 1.0) or 0.0),
        "corner_radius": _num(node.get("cornerRadius"), 0.0) or 0.0,
    }
    if kind == "POLYGON":
        out["sides"] = int(_num(node.get("sides") or node.get("pointCount"),
                                DEFAULT_POLYGON_SIDES)
                           or DEFAULT_POLYGON_SIDES)
    if kind == "STAR":
        out["points"] = int(_num(node.get("pointCount") or node.get("points"),
                                 DEFAULT_POLYGON_SIDES)
                            or DEFAULT_POLYGON_SIDES)
        ratio = _num(node.get("innerRadius") or node.get("innerRatio"),
                     DEFAULT_INNER_RATIO)
        out["inner_ratio"] = min(max(float(ratio or DEFAULT_INNER_RATIO), 0.05),
                                 0.95)
    vertices = _shape_vertices(kind, node, box, fw, fh, out)
    if vertices:
        out["vertices"] = vertices
    gtype = gradient_kind(fill)
    stops = _gradient_stops(fill) if gtype else []
    if gtype and stops:
        out["gradient_type"] = gtype
        out["gradient_stops"] = stops
        start, end = _gradient_points(fill, gtype)
        out["gradient_start"] = start
        out["gradient_end"] = end
        if stops:
            r, g, b, a = stops[0]["color"]
            out["color"] = "#%02X%02X%02X@%d%%" % (
                round(r * 255), round(g * 255), round(b * 255), round(a * 100))
    stroke = _stroke_entry(node)
    if stroke:
        out["stroke"] = stroke
    return out


def export_layer(m, node_id, dest, scale):
    r = m.call("export", ids=[node_id], format="png", scale=scale,
               includeBoundingBox=True, path=dest)
    if isinstance(r, str):
        raise RuntimeError("export de %s falló: %s" % (node_id, r))
    return r


def _set(m, node_id, fills, effects=None, strokes=None):
    props = {"fills": fills}
    props["effects"] = effects or []
    props["strokes"] = strokes or []
    m.call("set_properties", ids=[node_id], props=props)


def _glass_params(node):
    """Parámetros FIGCRAFT del efecto de vidrio, con sus valores por defecto.

    FigCraft 0.20 expone `depth`, `dispersion`, `frost`, `lightAngle`,
    `lightIntensity`, `refraction` y `splay`; las versiones anteriores solo
    traían `radius` (vidrio = backgroundBlur), así que todo es opcional.
    """
    eff = glass_effect(node) or {}
    def _f(key, default):
        try:
            return float(eff.get(key, default))
        except (TypeError, ValueError):
            return float(default)
    radius = eff.get("radius")
    return {
        "refraction": _f("refraction", 0.8),
        "frost": _f("frost", 0.0),
        "dispersion": _f("dispersion", 0.5),
        "depth": _f("depth", 100.0),
        "splay": _f("splay", 0.28),
        "light_angle": _f("lightAngle", -45.0),
        "light_intensity": _f("lightIntensity", 0.8),
        "radius": float(radius) if radius is not None else None,
    }


def export_glass(m, node, dest, mask_dest, scale):
    """Exporta el vidrio sin el fondo horneado, más su silueta opaca.

    FigCraft hornea el backdrop al exportar una capa con backgroundBlur/glass.
    Limpiando fills/efectos/strokes la misma geometría sale como silueta limpia:
    se usa para el Bitmap que enmascara el Blur del comp.
    """
    fills = visible_fills(node)
    color = "#FFFFFF"
    opacity = 0.15
    for f in fills:
        if not isinstance(f, dict):
            continue
        if f.get("type") == "solid":
            color = _hex(f.get("color"))
            opacity = float(f.get("opacity", 1))
            break
    _set(m, node["id"], [{"type": "solid", "color": "#FFFFFF", "opacity": 1, "visible": True}])
    export_layer(m, node["id"], mask_dest, scale)
    m.call("undo")
    _set(m, node["id"], [{"type": "solid", "color": color, "opacity": opacity, "visible": True}])
    export_layer(m, node["id"], dest, scale)
    m.call("undo")
    params = _glass_params(node)
    params.update({"mask": mask_dest, "fill": color, "opacity": opacity,
                   "figma_glass_effect": any(
                       isinstance(e, dict) and e.get("type") == "glass"
                       for e in node.get("effects") or [])})
    return params


def build_manifest(m, src, frame, outdir, scale=1.0):
    fw, fh = float(frame["width"]), float(frame["height"])
    capas = os.path.join(outdir, "capas")
    os.makedirs(capas, exist_ok=True)

    m.call("open_file", path=src)
    frame_node = m.call("get_node", id=frame["id"], depth=0)
    doc = m.call("inspect_document", depth=0)
    doc_images = doc.get("images", 0) if isinstance(doc, dict) else 0
    units = collect_units(m, frame["id"])
    frame_box = frame_node.get("absoluteBounds") or {}
    clips = bool(frame_node.get("clip") or frame_node.get("clipsContent"))

    layers, warnings = [], []
    used = set()
    for rec in units:
        nid = rec["id"]
        node = m.call("get_node", id=nid, depth=0)
        if node.get("visible") is False:
            continue
        b = node.get("absoluteBounds") or rec.get("bounds") or {}
        if not b:
            continue
        if (clips and frame_box and b
                and not _intersects(b, frame_box)):
            # Un hijo que cae fuera del frame no se ve (FigCraft lo recorta):
            # no debe contar como capa ni aportar fuentes al diagnóstico.
            continue
        z = len(layers)
        if image_fills(node) and not doc_images:
            raise RuntimeError(
                "La capa %r usa una imagen pero el documento no tiene ninguna "
                "embebida: FigCraft exportaría un placeholder de rayas grises.\n"
                "Convertí de nuevo incluyendo la carpeta images/ junto al JSON."
                % node.get("name"))
        raw_name = node.get("name") or ("Nodo %s" % nid)
        if rec.get("group"):
            raw_name = "%s / %s" % (rec["group"], raw_name)
        name = slug(raw_name, used)
        png_rel = "capas/%02d_%s.png" % (z + 1, name)
        png_abs = os.path.join(outdir, png_rel)
        entry = {
            "name": raw_name,
            "group": rec.get("group") or None,
            "figma_id": str(node["id"]),
            "figma_type": node.get("type"),
            "z": z,
            "opacity": (float(node.get("opacity", 1) or 1)
                        * float(rec.get("opacity", 1.0))),
            "width": b["width"],
            "height": b["height"],
            "center_x": b["x"] + b["width"] / 2.0,
            "center_y": b["y"] + b["height"] / 2.0,
            "rotation_deg": node.get("rotation", 0) or 0,
            "blend_mode": node.get("blendMode") or "normal",
            "visible": node.get("visible", True) is not False,
        }
        rect = {"x": b["x"], "y": b["y"], "w": b["width"], "h": b["height"]}

        glass = glass_effect(node)
        solid_fill = next((f for f in visible_fills(node)
                           if f.get("type") == "solid"), None)
        shape_fill = solid_fill or gradient_fill(node)
        if node.get("type") == "TEXT":
            pass  # el texto se reconstruye como TextPlus, sin raster
        elif (node.get("type") in SHAPE_TYPES and not glass
                and not image_fills(node) and shape_fill):
            entry["shape"] = _shape_entry(node, b, shape_fill, fw, fh)
            if entry["shape"]["type"] not in ("RECTANGLE", "ELLIPSE"):
                svg_rel = "capas/%02d_%s.svg" % (z + 1, name)
                try:
                    entry["shape"]["paths"] = _svg_paths(
                        m, nid, os.path.join(outdir, svg_rel), b, fw, fh)
                except Exception:
                    # sin SVG queda el contorno calculado (polígono/estrella)
                    entry["shape"].pop("paths", None)
        elif glass:
            # El vidrio necesita dos PNG: el backdrop (con el fondo horneado)
            # y su silueta opaca para la máscara del comp.
            mask_rel = "capas/%02d_%s_mask.png" % (z + 1, name)
            entry["png"] = png_rel
            entry["png_rect"] = rect
            entry["glass"] = export_glass(
                m, node, png_abs, os.path.join(outdir, mask_rel), scale)
            entry["glass"]["mask"] = mask_rel
            entry["glass"]["shape_type"] = node.get("type")
        else:
            # Raster: imágenes, degradados, iconos, grupos complejos, etc.
            entry["png"] = png_rel
            entry["png_rect"] = rect
            export_layer(m, node["id"], png_abs, scale)

        cr = node.get("cornerRadius")
        if cr:
            entry["corner_radius"] = cr

        if node.get("type") == "TEXT":
            fills = visible_fills(node)
            entry["text"] = {
                "content": node.get("characters") or "",
                "font_family": node.get("fontFamily") or "",
                "font_style": node.get("fontStyle") or "Regular",
                "font_size_px": _num(node.get("fontSize"), 16.0),
                "color": _color_at(fills) or "#FFFFFF@100%",
                "align_h": (node.get("textAlign") or "left").lower(),
                "align_v": (node.get("textAlignVertical") or "top").lower(),
                "line_height_px": _line_height(node),
                "letter_spacing": _num(node.get("letterSpacing"), 0.0),
            }

        effects = [e for e in (node.get("effects") or [])
                   if isinstance(e, dict)
                   and e.get("type") not in ("backgroundBlur", "glass")]
        if effects:
            entry["effects"] = effects
        layers.append(entry)

    bg = None
    for f in visible_fills(frame_node):
        if f.get("type") == "solid":
            bg = _hex(f.get("color"), "#FFFFFF")
            break
    manifest = {
        "source": {
            "file_key": os.path.basename(src),
            "frame_id": str(frame["id"]),
            "frame_name": frame["name"],
        },
        "frame": {"width": fw, "height": fh, "background_fill": bg,
                  "x": float(frame_box.get("x") or 0.0),
                  "y": float(frame_box.get("y") or 0.0)},
        "layers": layers,
    }
    with open(os.path.join(outdir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=False)
    export_layer(m, frame["id"], os.path.join(outdir, "referencia.png"), scale)
    return manifest, warnings
