"""Comp de calibración tipográfica: mide alto y ancho reales de cada fuente
en Fusion y los compara con la referencia independiente de Pango (los mismos
contornos, sin Fusion de por medio).

Flujo:
  1. nodesign --calibrate-font "Montserrat:Black" "Inter:Regular" -o DIR
     -> DIR/calibracion.comp + DIR/calibracion.json
  2. Abrir el comp en Resolve y exportar un frame PNG 1920x1080.
  3. nodesign --measure-calibration DIR/frame.png
     (agregar --write-fonts para guardar los factores en
      ~/.config/nodesign/fonts.json)
"""
import json
import os
import re
import shutil

from . import comp, fontdb, fonts
from .comp import (_text_size, lua_q, text_tracking, textplus_block,
                   tool_block)

SAMPLE = "AMANDA CARTER Agjy"
SIZES = tuple(getattr(fonts, "CALIBRATION_SIZES", (40.0, 105.0)))
SPACINGS = (1.0,)
# texto por tamaño: a 175/300 px la muestra completa no entra en 1920
_ROWS_TEXT = {10.0: SAMPLE, 35.0: SAMPLE, 85.0: SAMPLE,
              175.0: "AMANDA CARTER", 300.0: "AGJY"}
_ROWS_Y = {10.0: 0.055, 35.0: 0.13, 85.0: 0.27, 175.0: 0.53, 300.0: 0.86}


def _band_half(px, frame_h=1080.0):
    """Media banda de medición: no debe tocar la fila vecina."""
    ys = sorted(_ROWS_Y.values())
    y = _ROWS_Y[px]
    i = ys.index(y)
    dist = min(abs(y - ys[j]) for j in (i - 1, i + 1) if 0 <= j < len(ys))
    return int(min(px * 0.62, dist * float(frame_h) * 0.45))
MAX_FONTS = 1
FW, FH = 1920.0, 1080.0
FONTS_JSON = "~/.config/nodesign/fonts.json"


def frame_dims(manifest):
    """(ancho, alto) del frame del manifest, con los defaults del generador."""
    frame = (manifest or {}).get("frame") or {}
    fw = float(frame.get("width") or 1920)
    fh = float(frame.get("height") or 1080)
    return fw, fh


def manifest_orientation(manifest):
    """Orientación de calibración que corresponde al frame del manifest."""
    fw, fh = frame_dims(manifest)
    return fontdb.get_orientation(fw, fh)


def _today():
    import datetime
    return datetime.date.today().isoformat()

_WEIGHT = {"thin": 100, "extralight": 200, "ultralight": 200, "light": 300,
           "regular": 400, "normal": 400, "book": 400, "medium": 500,
           "semibold": 600, "demibold": 600, "bold": 700, "extrabold": 800,
           "ultrabold": 800, "black": 900, "heavy": 900}


def parse_spec(spec):
    """'Montserrat:Black' -> ('Montserrat', 'Black')."""
    fam, _, sty = spec.partition(":")
    return fam.strip(), (sty.strip() or None)


def pango_ink(family, style, text, px):
    """(ancho, alto) de la tinta según Pango a `px`, o None si no hay GI."""
    try:
        import cairo
        import gi
        gi.require_version("Pango", "1.0")
        gi.require_version("PangoCairo", "1.0")
        from gi.repository import Pango, PangoCairo
    except Exception:
        return None
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8)
    cr = cairo.Context(surf)
    layout = PangoCairo.create_layout(cr)
    fd = Pango.FontDescription()
    fd.set_family(family)
    w = _WEIGHT.get((style or "regular").split(",")[0].strip().lower(), 400)
    fd.set_weight(w)
    fd.set_absolute_size(px * Pango.SCALE)
    layout.set_font_description(fd)
    layout.set_text(text, -1)
    ink = layout.get_pixel_extents()[0]
    return ink.width, ink.height


def spec_for(family, style=None):
    """Specs de una sola fuente/estilo para el comp de calificación.

    La UI lo usa en lugar de armar la tupla a mano: nunca cae en las fuentes
    de ejemplo.
    """
    return [(family, (style or "Regular").strip())]


_BAD_PATH = re.compile(r'[\\/:*?"<>|]')


def safe_frame_name(name):
    """Nombre de frame apto para carpeta: sólo reemplaza caracteres inválidos."""
    out = _BAD_PATH.sub("_", (name or "").strip()).strip(" .")
    return out or "frame"


def frame_dir_name(name, used=None):
    """Subcarpeta del frame, desambiguando 'Nombre (2)' si `used` choca."""
    base = safe_frame_name(name)
    cand, i = base, 2
    while used is not None and cand.casefold() in used:
        cand = "%s (%d)" % (base, i)
        i += 1
    if used is not None:
        used.add(cand.casefold())
    return cand


def _stem(chunk, n=None):
    """calibracion_<Familia>_<Estilo>[@n], sin espacios ni símbolos raros."""
    fam, sty = chunk[0] if chunk else ("fuente", "Regular")
    base = "calibracion_%s_%s" % (re.sub(r"[^\w]+", "_", fam).strip("_"),
                                  re.sub(r"[^\w]+", "_", sty or "Regular").strip("_"))
    return base if not n else "%s_%d" % (base, n)


def _rows(specs, frame_h=None):
    fh = float(frame_h or FH)
    rows = []
    for fam, sty in specs:
        for px in SIZES:
            for cs in SPACINGS:
                rows.append({
                    "name": "%s_%d_%s" % (fam.replace(" ", ""), int(px),
                                          str(cs).replace(".", "")),
                    "family": fam, "style": sty or "Regular", "px": px,
                    "cs": cs, "y": round(_ROWS_Y[px], 4),
                    "text": _ROWS_TEXT[px], "half": _band_half(px, fh),
                    "size": round(px / fh, 6),   # crudo, sin factor 1,21
                })
    return rows


def write_calibration(specs, outdir, frame_w=None, frame_h=None):
    """Escribe calibracion.comp (+ .json). Devuelve [(comp, meta)].

    `frame_w`/`frame_h` permiten generar el comp de prueba con el formato
    real del diseño (vertical 1080x1920, cuadrado, 4K…); por defecto 16:9.
    """
    fw = float(frame_w or FW)
    fh = float(frame_h or FH)
    os.makedirs(outdir, exist_ok=True)
    chunks = [specs[i:i + MAX_FONTS]
              for i in range(0, len(specs), MAX_FONTS)] or [[]]
    out = []
    for n, chunk in enumerate(chunks, 1):
        rows = _rows(chunk, fh)
        tools = [tool_block("Fondo", "Background", {
            "TopLeftRed": 0.0, "TopLeftGreen": 0.0, "TopLeftBlue": 0.0,
            "TopLeftAlpha": 1.0}, pos=(-200, 0))]
        for r in rows:
            tools.append(tool_block(r["name"], "TextPlus", {
                "Width": int(round(fw)), "Height": int(round(fh)),
                "UseFrameFormatSettings": 0,
                "StyledText": lua_q(r["text"]),
                "Font": lua_q(r["family"]),
                "Style": lua_q(r["style"]),
                "Size": r["size"],
                "CharacterSpacing": r["cs"],
                "Red1": 1, "Green1": 1, "Blue1": 1, "Alpha1": 1,
                "VerticalJustificationNew": 3,
                "HorizontalJustificationNew": 3,
                "Center": (0.5, r["y"]),
            }, pos=(0, 60 * len(tools))))
        comp = ("{\n\tTools = ordered() {\n"
                + "\n".join(tools) + "\n\t},\n\tActiveTool = %s\n}\n"
                % lua_q(rows[0]["name"] if rows else "Fondo"))
        stem = _stem(chunk, n if len(chunks) > 1 else None)
        cpath = os.path.join(outdir, stem + ".comp")
        mpath = os.path.join(outdir, stem + ".json")
        with open(cpath, "w", encoding="utf-8") as f:
            f.write(comp)
        meta = {"frame": [int(round(fw)), int(round(fh))], "sample": SAMPLE,
                "sizes": list(SIZES), "spacings": list(SPACINGS),
                "rows": rows, "fonts": {}}
        for fam, sty in chunk:
            d = fonts.describe(fam, sty, SAMPLE) or {}
            meta["fonts"][fam] = d
        with open(mpath, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=1)
            f.write("\n")
        out.append((cpath, mpath))
    return out


def _bbox(px, W, H, y_norm, size_px, thr=24, half=None):
    cy = (1.0 - y_norm) * H
    if half is None:
        half = min(max(size_px * 0.62, 8.0), 60.0)
    y0, y1 = max(0, int(cy - half)), min(H, int(cy + half) + 1)
    x0, x1, ty0, ty1 = W, -1, H, -1
    for y in range(y0, y1):
        for x in range(W):
            if px[x, y] > thr:
                x0 = min(x0, x)
                x1 = max(x1, x)
                ty0 = min(ty0, y)
                ty1 = max(ty1, y)
    if x1 < 0:
        return None
    return {"x": x0, "y": ty0, "w": x1 - x0 + 1, "h": ty1 - ty0 + 1}


def measure(png_path, meta_path=None):
    """Mide la tinta de cada fila y calcula el factor de alto y el
    CharacterSpacing de cada fuente contra la referencia de Pango."""
    from PIL import Image
    if not meta_path:
        d = os.path.dirname(png_path) or "."
        meta_path = os.path.splitext(png_path)[0] + ".json"
        if not os.path.isfile(meta_path):
            cands = sorted(os.path.join(d, f) for f in os.listdir(d)
                           if f.startswith("calibracion") and f.endswith(".json"))
            # el PNG puede llamarse distinto al comp: si su nombre contiene el
            # del comp de calibración, ése es el .json correcto
            base = os.path.basename(png_path)
            relat = [c for c in cands
                     if os.path.splitext(os.path.basename(c))[0] in base]
            if len(relat) == 1:
                meta_path = relat[0]
            elif len(cands) == 1:
                meta_path = cands[0]
            elif not cands:
                raise FileNotFoundError(
                    "no encontré el .json de calibración junto a %s "
                    "(usá --calibration-meta)" % png_path)
            else:
                raise FileNotFoundError(
                    "hay varios .json de calibración junto a %s; indicá cuál "
                    "con --calibration-meta:\n  %s"
                    % (png_path, "\n  ".join(cands)))
    with open(meta_path, encoding="utf-8") as f:
        meta = json.load(f)
    with Image.open(png_path) as src:
        im = src.convert("RGBA")
    bg = Image.new("RGBA", im.size, (0, 0, 0, 255))
    g = Image.alpha_composite(bg, im).convert("L")
    W, H = g.size
    px = g.load()
    sy = H / float(meta["frame"][1])
    rows = []
    for r in meta["rows"]:
        box = _bbox(px, W, H, float(r["y"]), float(r["px"]),
                    half=r.get("half"))
        ref = pango_ink(r["family"], r["style"],
                        r.get("text") or meta["sample"], r["px"])
        rows.append(dict(r, measured=box, pango=ref))
    out = {"rows": rows, "pango": any(r["pango"] for r in rows),
           "sample": meta["sample"], "size": [W, H], "fonts": {}}
    fams = list(meta["fonts"]) or sorted({r["family"] for r in rows})
    for fam in fams:
        mine = [r for r in rows if r["family"] == fam and r["measured"]
                and r["pango"]]
        if not mine:
            continue
        # altura: el Size crudo px/1080 rinde `h_f`; para lograr la tinta de
        # Pango hace falta un factor
        h_f = sum(r["measured"]["h"] / sy for r in mine) / len(mine)
        ref_h = sum(r["pango"][1] for r in mine) / len(mine)
        factor = h_f / ref_h if ref_h else 1.0
        # ancho: la pendiente en CharacterSpacing sale de las dos filas del
        # mismo tamaño; el cs que iguala a Pango se resuelve por tamaño
        cs = {}
        for r in mine:
            t = pair_tracking((r["pango"][0], r["pango"][1]),
                              (r["measured"]["w"], r["measured"]["h"]),
                              r["cs"])
            cs[int(r["px"])] = t
        out["fonts"][fam] = {"size_scale": round(factor, 4),
                             "tracking": cs,
                             "file": meta["fonts"].get(fam, {}).get("file")}
    return out


def save_fonts(res, path=None):
    """Fusiona los factores en fonts.json y devuelve el archivo escrito."""
    p = os.path.expanduser(path or FONTS_JSON)
    data = {}
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
        except ValueError:
            data = {}
    for fam, v in res["fonts"].items():
        t = v.get("tracking") or {}
        data[fam] = {"size_scale": v["size_scale"],
                     "tracking": sorted(t.items())}
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return p


def print_report(res):
    print("muestra: %r  (render %dx%d)" % (res["sample"], res["size"][0],
                                          res["size"][1]))
    print("\n%-22s %5s %4s %7s %7s %7s %6s"
          % ("nodo", "px", "cs", "ancho", "alto", "pango", "escala"))
    for r in res["rows"]:
        m = r["measured"]
        p = r["pango"]
        if not m:
            print("%-22s %5.0f %4.1f   (sin tinta)" % (r["name"], r["px"],
                                                       r["cs"]))
            continue
        esc = m["h"] / p[1] if p else 0
        print("%-22s %5.0f %4.1f %7d %7d %9s %6.3f"
              % (r["name"], r["px"], r["cs"], m["w"], m["h"],
                 "%dx%d" % p if p else "-", esc))
    if not res.get("pango"):
        print("\n(sin Pango/PangoCairo: no puedo comparar con la referencia)")
        return
    print("\nfactores por fuente:")
    for fam, v in res["fonts"].items():
        print("  %-18s size_scale %.4f  tracking %s"
              % (fam, v["size_scale"], v["tracking"]))
    print("\n--write-fonts guarda esto en %s" % os.path.expanduser(FONTS_JSON))


# ---------------------------------------------------------------------------
# Calibración por par: diseño de FigCraft + comp de Fusion con la misma fuente
# ---------------------------------------------------------------------------

_TEXT_RE = re.compile(r"(?m)^\t*([A-Za-z_]\w*) = TextPlus \{")
_VALUE_RE = r"%s = Input \{ Value = ([^,}]+)"


def _braces(src, start):
    i = src.index("{", start)
    depth = 0
    for k in range(i, len(src)):
        c = src[k]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return src[start:k + 1]
    raise ValueError("llave sin cerrar en el comp")


def _unlua(s):
    """'\"A\\\"B\"' -> 'A"B' (valor de un Input de texto del .comp)."""
    out, esc = [], False
    for ch in s:
        if esc:
            out.append({"n": "\n", "t": "\t"}.get(ch, ch))
            esc = False
        elif ch == "\\":
            esc = True
        else:
            out.append(ch)
    return "".join(out)


def _comp_input(block, key):
    """Valor literal de un Input del bloque, o None si está cableado/ausente."""
    m = re.search(r"(?m)^\t*%s = Input \{ Value = " % re.escape(key), block)
    if not m:
        return None
    rest = block[m.end():]
    if rest.startswith('"'):
        i = 1
        while i < len(rest):
            if rest[i] == "\\":
                i += 2
                continue
            if rest[i] == '"':
                return _unlua(rest[1:i])
            i += 1
        return None
    m2 = re.match(r"[^,}\s]+", rest)
    return m2.group(0) if m2 else None


def read_fusion_texts(comp_path):
    """TextPlus del comp con Font, Style, Size, CharacterSpacing y StyledText."""
    with open(comp_path, encoding="utf-8", errors="replace") as f:
        src = f.read()
    out = []
    for m in _TEXT_RE.finditer(src):
        block = _braces(src, m.start(1))
        try:
            size = float(_comp_input(block, "Size"))
        except (TypeError, ValueError):
            continue
        cs = _comp_input(block, "CharacterSpacing")
        out.append({
            "tool": m.group(1),
            "font": _comp_input(block, "Font"),
            "style": _comp_input(block, "Style"),
            "size": size,
            "spacing": float(cs) if cs not in (None, "") else 1.0,
            "text": _comp_input(block, "StyledText"),
        })
    return out


# Sensibilidad medida en Fusion: el ancho crece ~2,09 por unidad de
# CharacterSpacing (de 1,0 a 1,1 el texto se ensancha ~20,9 %).
TRACKING_SLOPE = 2.09


def ink_bbox(path):
    """(ancho, alto) de la tinta de un PNG, con fondo claro u oscuro."""
    from PIL import Image
    import numpy as np
    a = np.array(Image.open(path).convert("L"))
    if a.size == 0:
        raise ValueError("imagen vacía: %s" % path)
    dark_bg = float(a[0, 0]) < 128
    mask = a > 40 if dark_bg else a < 215
    ys, xs = np.where(mask)
    if len(xs) == 0:
        raise ValueError("la imagen no tiene texto visible: %s" % path)
    return int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)


def pair_tracking(ref_wh, fus_wh, spacing=1.0):
    """CharacterSpacing que iguala el ANCHO al diseño, corrigiendo el alto.

    `ref_wh`/`fus_wh` son (ancho, alto) de tinta de la referencia y del
    render de Fusion. El alto marca cuánto hay que achicar/agrandar el
    comp; el ancho restante es espaciado.
    """
    (w_ref, h_ref), (w_fus, h_fus) = ref_wh, fus_wh
    if min(w_ref, h_ref, w_fus, h_fus) <= 0:
        raise ValueError("medidas de tinta inválidas")
    w_corr = float(w_fus) * float(h_ref) / float(h_fus)
    ratio = float(w_ref) / w_corr
    cs = float(spacing) + (ratio - 1.0) / TRACKING_SLOPE
    return round(min(max(cs, 0.85), 1.15), 4)


def pair_scale(figcraft_px, fusion_size, frame_height=1080.0):
    """Factor para que `Size` de TextPlus rinda el font-size del diseño."""
    if not fusion_size:
        raise ValueError("el comp de Fusion no tiene un Size válido")
    return float(figcraft_px) / (float(frame_height) * float(fusion_size))


def _pick_fusion(texts, family, content, tool=None):
    if tool:
        hits = [t for t in texts if t["tool"] == tool]
        if not hits:
            raise ValueError("el comp no tiene un TextPlus %r" % tool)
        return hits[0]
    hits = [t for t in texts
            if not family or (t["font"] or "").strip().lower()
            == family.strip().lower()]
    if len(hits) > 1 and content:
        same = [t for t in hits if t["text"] == content]
        hits = same or hits
    if not hits:
        fams = sorted({(t["font"] or "?") for t in texts})
        raise ValueError("el comp no tiene un TextPlus con la fuente %r "
                         "(hay: %s)" % (family, ", ".join(fams) or "ninguno"))
    if len(hits) > 1:
        raise ValueError("hay varios TextPlus con %r (%s); elegí uno con "
                         "--fusion-tool" % (family,
                                            ", ".join(t["tool"] for t in hits)))
    return hits[0]


def calibrate_pair(src, fusion_comp, layer=None, family=None, frame_h=None,
                   fusion_tool=None, figcraft_png=None, fusion_png=None,
                   log=print):
    """Lee el font-size del diseño y el Size del comp y guarda el factor."""
    import tempfile
    from .convert import info, normalize, pick_frame
    from .mcp import MCP
    from .model import build_manifest

    tmp = tempfile.mkdtemp(prefix="d2f-pair-")
    path, _name = normalize(src, tmp)
    meta = info(path)
    fr = pick_frame(meta)
    with MCP(read_roots=(os.path.dirname(os.path.abspath(path)), tmp),
             write_roots=(tmp,)) as m:
        manifest, _warnings = build_manifest(m, path, fr, tmp, scale=1.0)
    texts = [l for l in manifest["layers"] if l.get("text")]
    if layer:
        texts = [l for l in texts
                 if (l.get("name") or "").strip().lower()
                 == str(layer).strip().lower()]
        if not texts:
            raise ValueError("el diseño no tiene una capa de texto %r" % layer)
    if family:
        texts = [l for l in texts
                 if (l["text"].get("font_family") or "").strip().lower()
                 == family.strip().lower()]
    if not texts:
        raise ValueError("el diseño no tiene capas de texto que coincidan")
    if len(texts) > 1:
        # preferimos la capa con más texto, que es la que se calibra
        texts.sort(key=lambda l: -len(l["text"].get("content") or ""))
        log("aviso: hay %d capas de texto; uso %r (--layer para elegir otra)"
            % (len(texts), texts[0].get("name")))
    lay = texts[0]
    t = lay["text"]
    fam = family or t.get("font_family") or "?"
    fused = _pick_fusion(read_fusion_texts(fusion_comp), fam,
                         t.get("content"), fusion_tool)
    if fused["style"] and t.get("font_style") and \
            fused["style"].strip().lower() != t["font_style"].strip().lower():
        log("aviso: el diseño usa %r y el comp %r"
            % (t["font_style"], fused["style"]))
    fw = float((manifest.get("frame") or {}).get("width") or 1920.0)
    fh = float(frame_h or manifest["frame"]["height"] or 1080.0)
    px = float(t.get("font_size_px") or 17.0)
    size = float(fused["size"])
    tracking = float(fused["spacing"] or 1.0)
    measured = None
    if figcraft_png or fusion_png:
        if not (figcraft_png and fusion_png):
            raise ValueError("pasá los dos PNG (diseño y render de Fusion)")
        ref_wh = ink_bbox(figcraft_png)
        fus_wh = ink_bbox(fusion_png)
        # el alto de la referencia corrige el Size elegido a ojo
        size = size * ref_wh[1] / float(fus_wh[1])
        tracking = pair_tracking(ref_wh, fus_wh, fused["spacing"] or 1.0)
        measured = {"ref_ink": ref_wh, "fusion_ink": fus_wh,
                    "fusion_size_in_comp": fused["size"]}
        log("medido: referencia %dx%d, Fusion %dx%d -> Size %.6f, cs %.4f"
            % (ref_wh[0], ref_wh[1], fus_wh[0], fus_wh[1], size, tracking))
    scale = pair_scale(px, size, fh)
    res = {
        "family": fam, "style": t.get("font_style") or fused["style"],
        "layer": lay.get("name"), "text": t.get("content"),
        "figcraft_px": px, "fusion_size": round(size, 6),
        "fusion_tool": fused["tool"], "frame_width": fw,
        "frame_height": fh,
        "orientation": fontdb.get_orientation(fw, fh),
        "size_scale": round(scale, 4),
        "spacing": fused["spacing"], "tracking": tracking,
        "measured": measured,
    }
    return res


def save_pair(res, path=None, orientation=None):
    """Guarda/actualiza familia+estilo en fonts.json (sin tocar las demás)."""
    ori = (orientation or res.get("orientation")
           or (fontdb.get_orientation(res.get("frame_width"),
                                      res.get("frame_height"))
               if res.get("frame_width") else fontdb.DEFAULT_ORIENTATION))
    entry = {"size_scale": res["size_scale"],
             "tracking": [[res["figcraft_px"],
                           res.get("tracking") or res.get("spacing") or 1.0]],
             "source": "pair-images" if res.get("measured") else "pair",
             "figcraft_px": res["figcraft_px"],
             "fusion_size": res["fusion_size"],
             "frame_height": res["frame_height"],
             "calibrated_at": _today()}
    return fontdb.save(res["family"], res.get("style"), entry, path=path,
                       orientation=ori)


def print_pair_report(res, saved=None):
    print("fuente    : %s %s" % (res["family"], res.get("style") or ""))
    print("capa      : %s  (%r)" % (res["layer"], (res["text"] or "")[:40]))
    print("FigCraft  : %.3f px" % res["figcraft_px"])
    print("Fusion    : Size %.6f  (nodo %s, frame %d)"
          % (res["fusion_size"], res["fusion_tool"],
             int(res["frame_height"])))
    print("factor    : %.4f  ->  Size = px / (%d x %.4f)"
          % (res["size_scale"], int(res["frame_height"]),
             res["size_scale"]))
    if res.get("tracking"):
        print("tracking  : %.4f  (CharacterSpacing)" % res["tracking"])
    if res.get("measured"):
        m = res["measured"]
        print("medido    : diseño %dx%d, Fusion %dx%d (Size en comp %.6f)"
              % (m["ref_ink"][0], m["ref_ink"][1], m["fusion_ink"][0],
                 m["fusion_ink"][1], m["fusion_size_in_comp"]))
    if saved:
        print("guardado  : %s" % saved)


def save_manual(family, style, size_scale, tracking=1.0, px=100.0,
                fusion_size=None, frame_height=None, path=None,
                orientation=None):
    """Guarda un factor corregido a mano (source "manual")."""
    scale = float(size_scale)
    if not 0.2 <= scale <= 5.0:
        raise ValueError("factor de tamaño fuera de rango (0.2–5.0)")
    entry = {"size_scale": round(scale, 4),
             "tracking": [[float(px or 100), round(float(tracking), 4)]],
             "source": "manual", "calibrated_at": _today()}
    if fusion_size is not None:
        entry["fusion_size"] = round(float(fusion_size), 6)
    if frame_height is not None:
        entry["frame_height"] = float(frame_height)
    if orientation:
        entry["orientation"] = orientation
    return fontdb.save(family, style, entry, path, orientation=orientation)


def save_row_values(family, style, px, fusion_size, tracking, frame_height,
                    frame_width=None, orientation=None):
    """Persiste una fila de Calibración manual con el factor calculado.

    El Size de Fusion se mide contra el alto del frame: factor = px/(alto·Size).
    La calibración queda guardada en la orientación del frame medido
    (`horizontal` si no se conoce el ancho, que es donde se midió todo lo
    anterior a este esquema).
    """
    # sin ancho no hay orientación medible: queda en horizontal, que es
    # donde se midió todo lo anterior a este esquema
    ori = orientation or (fontdb.get_orientation(frame_width, frame_height)
                          if frame_width else fontdb.DEFAULT_ORIENTATION)
    fac = float(px) / (float(frame_height) * float(fusion_size))
    save_manual(family, style, fac, tracking, px=px,
                fusion_size=fusion_size, frame_height=frame_height,
                orientation=ori)
    return fac


def row_action_label(okc):
    """Texto del botón de acción de una fila de Calibración manual."""
    return "Recalibrar" if okc else "Calibrar"


def row_targets(rows):
    """Filas que "Guardar todo" debe persistir.

    Sólo las ya calibradas (por si se ajustaron valores) y las que el usuario
    editó en esta sesión (`dirty`). Una fila sin calibrar con sus valores
    estimados iniciales no se guarda: sería marcar como medida algo que no se
    midió en Fusion.
    """
    return [r for r in rows if r.get("okc") or r.get("dirty")]


def uncalibrated(family, style=None, orientation=None):
    """True si familia/estilo no está calibrada en esa orientación."""
    return not fontdb.is_calibrated(family, style, orientation)


VERIFIED_SOURCES = ("measured-pair", "pair", "pair-images", "pango",
                     "manual")


def source_label(s, short=True):
    """Nombre legible de un par (familia, estilo) con su estado en el sistema.

    Si la fuente no está instalada se agrega el sufijo correspondiente: es lo
    que el banner muestra para que el usuario sepa que debe instalarla antes
    de calibrar.
    """
    base = ("%s %s" % (s.get("family") or "", s.get("style") or "")).strip()
    if not s.get("installed", True):
        base += (" (no instalada en el sistema)" if short else
                 " (no instalada en el sistema — instalá el .ttf "
                 "para verla en Fusion)")
    return base


def banner_text(groups, escape=None):
    """Markup del banner de fuentes, agrupado por frame.

    `groups` es lo que devuelve `banner_groups`; `escape` permite pasar el
    escapador del toolkit (la UI usa `GLib.markup_escape_text`).
    """
    esc = escape or (lambda s: s)
    blocks = []
    for g in groups or []:
        head = "<b>Frame: %s</b>" % esc(g.get("name") or "Frame")
        if g.get("width") and g.get("height"):
            head += " (%d×%d — %s)" % (int(round(g["width"])),
                                       int(round(g["height"])),
                                       g.get("orientation") or "")
        if not g.get("missing"):
            blocks.append(head + " — ✓ Todas las fuentes calibradas.")
            continue
        lines = [head]
        lines.append("  ⚠ Sin calibrar: "
                     + ", ".join(source_label(x, short=True)
                                 for x in g.get("missing") or []))
        if g.get("calibrated"):
            lines.append("  ✓ Ya calibrados: "
                         + ", ".join(source_label(x, short=True)
                                     for x in g["calibrated"]))
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def banner_groups(manifests):
    """Estado de fuentes agrupado por frame (para el banner de la app)."""
    out = []
    for man in manifests or []:
        man = man or {}
        st = font_status(man)
        fw, fh = frame_dims(man)
        name = (man.get("frame") or {}).get("name") or "Frame"
        out.append({
            "name": name,
            "width": fw, "height": fh,
            "orientation": fontdb.get_orientation(fw, fh),
            "missing": [s for s in st if not s["calibrated"]],
            "calibrated": [s for s in st if s["calibrated"]],
        })
    return out


def filter_calibration_groups(groups, only_missing=True):
    """Filtra filas ya calibradas y descarta cabeceras de frame vacías.

    `groups` es [{name, rows}] con rows que traen `calibrated`; devuelve la
    misma forma para el filtro «Mostrar solo sin calibrar» de la UI.
    """
    out = []
    for g in groups:
        rows = list(g.get("rows") or [])
        if only_missing:
            rows = [r for r in rows if not r.get("calibrated")]
        if rows:
            out.append({"name": g.get("name"), "rows": rows})
    return out


def frame_needs_calibration(manifest):
    """True si el frame tiene alguna fuente sin calibrar en su orientación."""
    return any(not s["calibrated"] for s in font_status(manifest or {}))


def frame_needs_action(group):
    """True si el frame del banner tiene algo que resolver.

    Cuenta tanto las fuentes sin calibrar como las calibradas cuya .ttf no
    está instalada (Fusion no podría mostrarlas).
    """
    items = (group.get("missing") or []) + (group.get("calibrated") or [])
    return any((not s.get("calibrated"))
               or not s.get("installed", True) for s in items)


def action_groups(groups):
    """Grupos del banner que requieren acción (el resto se omite)."""
    return [g for g in groups or [] if frame_needs_action(g)]


def _frame_counts(manifest):
    """Conteo de capas visibles por categoría dentro de un frame."""
    counts = {"shape": 0, "text": 0, "image": 0, "glass": 0}
    for lay in (manifest or {}).get("layers") or []:
        if lay.get("visible") is False:
            continue
        if lay.get("text"):
            counts["text"] += 1
        elif lay.get("shape"):
            counts["shape"] += 1
        elif lay.get("glass"):
            counts["glass"] += 1
        elif lay.get("png"):
            counts["image"] += 1
    counts["total"] = sum(counts[k] for k in ("shape", "text", "image",
                                              "glass"))
    return counts


def design_summary(manifests):
    """Totales del documento y desglose por frame.

    Devuelve `{shapes, texts, fonts, images, glass, frames, text}`; `text` es
    la etiqueta compacta que se muestra bajo la ruta del archivo:
    `Diseño analizado (6 forma(s), 36 texto(s), 18 fuente(s)): Fuente 1: …`.
    """
    tot = {"shape": 0, "text": 0, "image": 0, "glass": 0}
    frames, pairs = [], []
    for man in manifests or []:
        man = man or {}
        name = (man.get("frame") or {}).get("name") or "Frame"
        c = _frame_counts(man)
        for k in tot:
            tot[k] += c[k]
        frames.append(dict(c, name=name))
        for lay in man.get("layers") or []:
            if lay.get("visible") is False:
                continue
            t = lay.get("text") or {}
            fam = (t.get("font_family") or "").strip()
            if not fam:
                continue
            fam, style = fonts.split_width(
                fam, (t.get("font_style") or "").strip())
            par = (fam.casefold(), style.casefold())
            if par not in pairs:
                pairs.append(par)
    parts = []
    for fr in frames:
        bits = []
        for key, label in (("shape", "forma(s)"), ("text", "texto(s)"),
                           ("image", "imagen(es)"), ("glass", "vidrio")):
            if fr[key]:
                bits.append("%d %s" % (fr[key], label))
        parts.append("%s: %s" % (fr["name"], ", ".join(bits) or "0 capas"))
    text = "Diseño analizado (%d forma(s), %d texto(s), %d fuente(s))" % (
        tot["shape"], tot["text"], len(pairs))
    if parts:
        text += ": " + " · ".join(parts)
    return {"shapes": tot["shape"], "texts": tot["text"], "fonts": len(pairs),
            "images": tot["image"], "glass": tot["glass"], "frames": frames,
            "text": text}


def design_summary_text(manifests):
    """Atajo de `design_summary(...)["text"]` para la UI y los tests."""
    return design_summary(manifests)["text"]


def conversion_plan(manifests):
    """Separa los frames convertibles de los que tienen fuentes pendientes.

    Un frame sin capas de texto (sólo formas, imágenes o vidrio) siempre está
    listo; uno con textos sólo si todas sus fuentes están calibradas en la
    orientación del frame.
    """
    ready, skipped = [], []
    for man in manifests or []:
        man = man or {}
        name = (man.get("frame") or {}).get("name") or "Frame"
        if frame_needs_calibration(man):
            skipped.append(name)
        else:
            ready.append(name)
    return {"ready": ready, "skipped": skipped}


def banner_state(status):
    """Resumen para el banner: visible si hay alguna fuente sin calibrar.

    No depende de si la fuente está instalada en el sistema: una estimación
    automática (opentype-metrics) también cuenta como "sin calibrar".
    """
    missing = [s for s in (status or []) if not s.get("calibrated")]
    return {
        "visible": bool(missing),
        "all_ok": bool(status) and not missing,
        "missing": missing,
        "missing_system": [s for s in missing if not s.get("installed", True)],
    }


def font_status(manifest):
    """Estado de calibración de cada par (familia, estilo) del diseño.

    Devuelve [{family, style, px, layer, calibrated, source, origin}].
    `calibrated` sólo si la entrada existe y su `source` es una medición
    verificada; una estimación `opentype-metrics` cuenta como sin calibrar.
    """
    seen, out = set(), []
    ori = manifest_orientation(manifest)
    for lay in manifest.get("layers") or []:
        if lay.get("visible") is False:
            # una capa oculta no aporta tipografía visible al frame
            continue
        t = lay.get("text")
        if not t:
            continue
        fam = (t.get("font_family") or "").strip()
        style = (t.get("font_style") or "").strip()
        # 'Roboto' + 'Condensed Thin' y 'Roboto Condensed' + 'Thin' son la
        # misma fuente: se canonicaliza para no reportar dos pares distintos.
        fam, style = fonts.split_width(fam, style)
        key = (fam.casefold(), style.casefold())
        if not fam or key in seen:
            continue
        seen.add(key)
        ent = fontdb.lookup(fam, style, ori)
        src = ent.get("source")
        out.append({
            "family": fam, "style": style or None,
            "px": t.get("font_size_px"), "layer": lay.get("name"),
            "calibrated": bool(ent) and src in VERIFIED_SOURCES,
            "installed": fonts.style_installed(fam, style),
            "source": src, "origin": ent.get("origin"),
            "orientation": ori,
        })
    return out


def has_missing_system_fonts(status):
    """True si alguna fuente del diseño no está instalada en el sistema."""
    return any(not s.get("installed", True) for s in status or [])


def auto_fonts(manifest):
    """Pares familia/estilo resueltos por métricas OpenType (no bloqueantes)."""
    seen, out = set(), []
    ori = manifest_orientation(manifest)
    for lay in manifest.get("layers") or []:
        if lay.get("visible") is False:
            continue
        t = lay.get("text")
        if not t:
            continue
        fam = (t.get("font_family") or "").strip()
        style = (t.get("font_style") or "").strip()
        # 'Roboto' + 'Condensed Thin' y 'Roboto Condensed' + 'Thin' son la
        # misma fuente: se canonicaliza para no reportar dos pares distintos.
        fam, style = fonts.split_width(fam, style)
        key = (fam.casefold(), style.casefold())
        if not fam or key in seen:
            continue
        ent = fontdb.lookup(fam, style, ori)
        if ent.get("source") != fonts.AUTO_SOURCE:
            continue
        seen.add(key)
        out.append({"family": fam, "style": style,
                    "px": t.get("font_size_px"), "layer": lay.get("name"),
                    "size_scale": ent.get("size_scale")})
    return out


def missing_fonts(manifest):
    """Pares familia/estilo del diseño sin factor guardado."""
    seen, out = set(), []
    ori = manifest_orientation(manifest)
    for lay in manifest.get("layers") or []:
        if lay.get("visible") is False:
            continue
        t = lay.get("text")
        if not t:
            continue
        fam = (t.get("font_family") or "").strip()
        style = (t.get("font_style") or "").strip()
        # 'Roboto' + 'Condensed Thin' y 'Roboto Condensed' + 'Thin' son la
        # misma fuente: se canonicaliza para no reportar dos pares distintos.
        fam, style = fonts.split_width(fam, style)
        key = (fam.casefold(), style.casefold())
        if not fam or key in seen or not uncalibrated(fam, style, ori):
            continue
        seen.add(key)
        out.append({"family": fam, "style": style,
                    "px": t.get("font_size_px"), "layer": lay.get("name"),
                    "content": t.get("content")})
    return out


def design_rows(manifest, frame_height=None):
    """Filas únicas (familia, estilo, px) de un manifest, con el Size y el
    tracking que emite hoy el generador. Las usa "Calibración manual" para
    precargar el diálogo con el diseño abierto."""
    frame = manifest.get("frame") or {}
    fw = float(frame.get("width") or 1920)
    fh = float(frame_height or frame.get("height") or 1080)
    seen, out = set(), []
    for lay in manifest.get("layers") or []:
        if lay.get("visible") is False:
            # una capa oculta no aporta tipografía visible al diseño
            continue
        t = lay.get("text") or {}
        fam = (t.get("font_family") or "").strip()
        style = (t.get("font_style") or "Regular").strip() or "Regular"
        fam, style = fonts.split_width(fam, style)
        style = style or "Regular"
        try:
            px = float(t.get("font_size_px") or 0)
        except (TypeError, ValueError):
            continue
        if not fam or px <= 0:
            continue
        key = (fam.casefold(), style.casefold(), round(px, 3))
        if key in seen:
            continue
        seen.add(key)
        out.append({
            "family": fam, "style": style, "px": px,
            "size": _text_size(px, fw, fh, fam, style),
            "tracking": text_tracking(px, fam, style,
                                      fontdb.get_orientation(fw, fh)),
            "frame_width": fw, "frame_height": fh,
            "orientation": fontdb.get_orientation(fw, fh),
            "layer": lay.get("name"),
        })
    return out


def analyze_designs(src, frame=None, page=None, scale=1.0):
    """Lista de manifests (uno por frame) de un diseño, sin comp ni kit."""
    import tempfile
    from .convert import frames_of, info, normalize, pick_frame
    from .mcp import MCP
    from .model import build_manifest

    with tempfile.TemporaryDirectory(prefix="d2f-analyze-") as tmp:
        path, _label = normalize(src, tmp)
        meta = info(path)
        if frame:
            fid = str(frame) if str(frame).isdigit() else None
            frames = [pick_frame(meta, name=None if fid else frame,
                                 frame_id=fid, page=page)]
        else:
            frames = frames_of(meta, page)
        out = []
        with MCP(read_roots=(os.path.dirname(os.path.abspath(path)), tmp),
                 write_roots=(tmp,)) as m:
            for fr in frames:
                manifest, _w = build_manifest(m, path, fr, tmp, scale=scale)
                manifest["frame"]["name"] = fr.get("name")
                out.append(manifest)
        return out


def analyze_design(src, frame=None, page=None, scale=1.0):
    """Manifest de un diseño sin generar comp ni kit.

    Lo usa la app al elegir un archivo para precargar «Calibración manual»
    con las fuentes y tamaños reales del diseño. Exporta las capas a una
    carpeta temporal que se descarta al terminar (sólo interesa el texto).
    """
    import tempfile
    from .convert import info, normalize, pick_frame
    from .mcp import MCP
    from .model import build_manifest

    with tempfile.TemporaryDirectory(prefix="d2f-analyze-") as tmp:
        path, _label = normalize(src, tmp)
        meta = info(path)
        fid = str(frame) if frame and str(frame).isdigit() else None
        fr = pick_frame(meta, name=None if fid else frame, frame_id=fid,
                        page=page)
        with MCP(read_roots=(os.path.dirname(os.path.abspath(path)), tmp),
                 write_roots=(tmp,)) as m:
            manifest, _warnings = build_manifest(m, path, fr, tmp, scale=scale)
        return manifest


def kit_note(manifest, frame_name=None):
    """Aviso para el resumen cuando el frame no tenía fuentes pendientes.

    Devuelve `None` si hay al menos una fuente sin calibrar o si el frame no
    tiene textos (en ese caso no hay nada que incluir en el kit).
    """
    if not any(lay.get("text") for lay in manifest.get("layers") or []):
        return None
    if any(not s["calibrated"] for s in font_status(manifest)):
        return None
    name = (frame_name or (manifest.get("source") or {}).get("frame_name")
            or "frame")
    return ("Todas las fuentes de %s ya estaban calibradas; se incluyeron "
            "todas para verificación/recalibración" % name)


def export_kit_frames(src, designs, folder, tmpdir, run=None,
                       write=None, notes=None):
    """Exporta el PNG de CADA frame y arma su kit correspondiente.

    Cada frame se exporta por separado con ``--node <frame_id>``: si se
    exporta el diseño entero, figcraft-cli escribe un PNG por frame y el
    kit del segundo frame terminaba apuntando al PNG del primero.

    Si se pasa `notes` (lista), recibe un aviso por cada frame cuyas fuentes
    ya estaban todas calibradas y por eso se incluyeron todos sus textos.
    """
    import os
    from pathlib import Path
    if run is None:
        from .convert import run_cli as run
    if write is None:
        write = write_overlay_kit
    comps = []
    # sólo los frames con fuentes sin calibrar: los que no tienen textos o
    # ya están completos no generan carpeta (antes salían vacíos)
    designs = [m for m in (designs or []) if frame_needs_calibration(m)]
    for idx, man in enumerate(designs):
        fid = str(((man.get("source") or {}).get("frame_id")) or "")
        sub = os.path.join(tmpdir, "f%02d" % idx)
        os.makedirs(sub, exist_ok=True)
        args = ["export", src, "--out", sub,
                "--format", "png", "--scale", "1"]
        if fid:
            args += ["--node", fid]
        run(*args)
        pngs = sorted(Path(sub).glob("*.png"))
        if not pngs:
            raise RuntimeError(
                "figcraft-cli no exportó el PNG del frame %r" % (fid or idx))
        # destino único de ESTE frame, escrito en la misma iteración:
        # nada de elegir "el primer PNG" ni copiar al final del bucle
        fname = (man.get("source") or {}).get("frame_name") or "frame"
        frame_dir = frame_dir_name(fname)
        kit_dir = os.path.join(folder, "Kit Calibracion", frame_dir)
        os.makedirs(kit_dir, exist_ok=True)
        dest = os.path.join(kit_dir, "%s.png" % safe_frame_name(fname))
        shutil.copyfile(str(pngs[0]), dest)
        comps.append(write(man, dest, folder))
        if notes is not None:
            note = kit_note(man, fname)
            if note:
                notes.append(note)
    return comps


def _parse_hex_color(color, default=(1.0, 1.0, 1.0)):
    """'#RRGGBB@NN%' -> (r, g, b, alpha) en 0..1."""
    c = color if isinstance(color, str) and color else ""
    if not c:
        return default + (1.0,)
    hx = c[1:c.index("@")] if "@" in c else c.lstrip("#")
    if len(hx) == 3:
        hx = "".join(ch * 2 for ch in hx)
    try:
        r, g, b = (int(hx[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    except (ValueError, IndexError):
        r, g, b = default
    a = 1.0
    if "@" in c and "%" in c:
        try:
            a = float(c[c.index("@") + 1:c.index("%")]) / 100.0
        except ValueError:
            a = 1.0
    return r, g, b, a


def render_overlay_png(manifest, src_png, dest_png, layers):
    """Superpone las capas de texto `layers` sobre `src_png` con Pango/Cairo.

    Cada rótulo va a su tamaño en píxeles (`font_size_px`) y en su posición
    real (centro de la capa relativo al origen del frame), encima de la
    captura del diseño, para comparar tipografía y posición de un vistazo.
    Devuelve la ruta escrita o None si no hay GI/Cairo/Pango o el PNG no se
    puede leer (en ese caso el kit conserva la referencia original intacta).
    """
    try:
        import cairo
        import gi
        gi.require_version("Pango", "1.0")
        gi.require_version("PangoCairo", "1.0")
        from gi.repository import Pango, PangoCairo
    except Exception:
        return None
    try:
        surface = cairo.ImageSurface.create_from_png(src_png)
    except Exception:
        return None
    frame = manifest.get("frame") or {}
    fw = float(frame.get("width") or surface.get_width() or 1.0)
    fh = float(frame.get("height") or surface.get_height() or 1.0)
    ox = float(frame.get("x") or 0.0)
    oy = float(frame.get("y") or 0.0)
    sx = surface.get_width() / fw if fw else 1.0
    sy = surface.get_height() / fh if fh else 1.0
    cr = cairo.Context(surface)
    for lay in layers or []:
        t = lay.get("text") or {}
        content = t.get("content") or ""
        if not content.strip():
            continue
        family, style = fonts.split_width(t.get("font_family") or "",
                                           t.get("font_style") or "Regular")
        px = float(t.get("font_size_px") or 16.0) * sy
        layout = PangoCairo.create_layout(cr)
        fd = Pango.FontDescription()
        fd.set_family(family or t.get("font_family") or "")
        wkey = (style or "regular").split(",")[0].strip().lower()
        fd.set_weight(_WEIGHT.get(wkey, 400))
        fd.set_absolute_size(max(px, 1.0) * Pango.SCALE)
        layout.set_font_description(fd)
        layout.set_text(content, -1)
        tw, th = layout.get_pixel_size()
        cx = (float(lay.get("center_x", 0.0)) - ox) * sx
        cy = (float(lay.get("center_y", 0.0)) - oy) * sy
        r, g, b, a = _parse_hex_color(t.get("color"))
        # opacidad alta pero no total: se distingue el rótulo del original
        cr.set_source_rgba(r, g, b, min(max(a, 0.0), 1.0) * 0.9)
        cr.move_to(cx - tw / 2.0, cy - th / 2.0)
        PangoCairo.show_layout(cr, layout)
    try:
        surface.write_to_png(dest_png)
    except Exception:
        return None
    return dest_png


_STYLE_NAMES = {
    "thin": "Thin", "extralight": "ExtraLight", "light": "Light",
    "regular": "Regular", "medium": "Medium", "semibold": "SemiBold",
    "bold": "Bold", "extrabold": "ExtraBold", "black": "Black",
    "italic": "Italic",
}
_STYLE_ORDER = ["thin", "extralight", "light", "regular", "medium",
                "semibold", "bold", "extrabold", "black"]


def _style_display(key):
    """'extralightitalic' -> 'ExtraLight Italic'."""
    if key == "italic":
        return "Italic"
    italic = key.endswith("italic")
    base = key[:-6] if italic else key
    name = _STYLE_NAMES.get(base, base.capitalize() if base else key)
    return name + (" Italic" if italic else "")


def _style_order(key):
    italic = key.endswith("italic")
    base = key[:-6] if italic else key
    pos = _STYLE_ORDER.index(base) if base in _STYLE_ORDER else 99
    return (pos, 1 if italic else 0, key)


def family_styles(family):
    """Estilos instalados de `family` (system_fonts.json), Thin→Black + Italic."""
    index = fonts.scan_system_fonts(force=False) or {}
    match = None
    for fam in index:
        if (fonts._norm(fam) == fonts._norm(family)
                and fonts.same_width(fam, family)):
            match = fam
            break
    if match is None:
        return []
    return [_style_display(k)
            for k in sorted(index.get(match) or {}, key=_style_order)]


def full_family_pairs(manifest):
    """Pares (familia, estilo) del modo «Familia completa».

    Para cada familia con algún estilo sin calibrar en el frame, elige todos
    sus estilos instalados en el sistema (orden Thin→Black + Itálica) menos
    los que ya tienen calibración verificada en la orientación del frame.
    """
    ori = manifest_orientation(manifest)
    pending = [s for s in font_status(manifest) if not s["calibrated"]]
    fams = []
    for st in pending:
        fam = st["family"]
        if fam not in fams:
            fams.append(fam)
    out = []
    for fam in fams:
        styles = family_styles(fam)
        if not styles:
            styles = [st["style"] for st in pending
                      if st["family"] == fam and st.get("style")]
        for sty in styles:
            if fontdb.is_calibrated(fam, sty, ori):
                continue
            pair = (fam, sty)
            if pair not in out:
                out.append(pair)
    return out


def _family_layout(manifest, pairs):
    """Capas sintéticas (una línea por estilo) para el kit de familia completa."""
    fw, fh = frame_dims(manifest)
    n = max(len(pairs), 1)
    line_h = fh / (n + 1.0)
    px = max(10.0, min(48.0, line_h * 0.55))
    layers = []
    for i, (fam, sty) in enumerate(pairs):
        y = line_h * (i + 1)
        layers.append({
            "name": "%s %s" % (fam, sty),
            "center_x": fw / 2.0, "center_y": y,
            "width": fw, "height": fh, "rotation_deg": 0,
            "text": {
                "content": "%s %s" % (fam, sty),
                "font_family": fam, "font_style": sty,
                "font_size_px": px, "color": "#FFFFFF@100%",
            },
        })
    return layers


def render_family_reference(manifest, layers, dest_png):
    """PNG del frame (frame_w × frame_h) con una línea por estilo (Pango/Cairo)."""
    try:
        import cairo
        import gi
        gi.require_version("Pango", "1.0")
        gi.require_version("PangoCairo", "1.0")
        from gi.repository import Pango, PangoCairo
    except Exception:
        return None
    fw, fh = frame_dims(manifest)
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(round(fw)),
                                 int(round(fh)))
    cr = cairo.Context(surface)
    cr.set_source_rgb(0.06, 0.06, 0.06)
    cr.paint()
    for lay in layers:
        t = lay["text"]
        fam, sty = fonts.split_width(t["font_family"], t["font_style"])
        layout = PangoCairo.create_layout(cr)
        fd = Pango.FontDescription()
        fd.set_family(fam)
        key = (sty or "regular").split(",")[0].strip().lower()
        italic = key.endswith("italic")
        w = _WEIGHT.get(key[:-6] if italic else key, 400)
        fd.set_weight(w)
        if italic:
            fd.set_style(Pango.Style.ITALIC)
        fd.set_absolute_size(float(t["font_size_px"]) * Pango.SCALE)
        layout.set_font_description(fd)
        layout.set_text(t["content"], -1)
        tw, th = layout.get_pixel_size()
        cr.set_source_rgb(1, 1, 1)
        cr.move_to(float(lay["center_x"]) - tw / 2.0,
                   float(lay["center_y"]) - th / 2.0)
        PangoCairo.show_layout(cr, layout)
    try:
        surface.write_to_png(dest_png)
    except Exception:
        return None
    return dest_png


def write_family_kit(manifest, outdir, pairs=None):
    """Kit de «Familia completa»: PNG con todos los estilos + un TextPlus c/u."""
    fw, fh = frame_dims(manifest)
    fname = manifest["source"].get("frame_name") or "frame"
    safe = re.sub(r"[^\w\-]+", "_", fname) or "frame"
    if pairs is None:
        pairs = full_family_pairs(manifest)
    if not pairs:
        pairs = [(s["family"], s["style"]) for s in font_status(manifest)
                 if not s["calibrated"] and s.get("style")]
    frame_dir = frame_dir_name(fname)
    kit_dir = os.path.join(outdir, "Kit Calibracion", frame_dir)
    os.makedirs(kit_dir, exist_ok=True)
    dest_png = os.path.join(kit_dir, "%s.png" % safe_frame_name(fname))
    layers = _family_layout(manifest, pairs)
    render_family_reference(manifest, layers, dest_png)
    tools = [tool_block("Referencia", "Loader", {
        "Filename": lua_q(os.path.abspath(dest_png)),
        "FormatID": lua_q("PNGFormat"),
        "MissingFrames": lua_q("Next Frames"),
    }, pos=(-160, 0))]
    old_center = comp.CENTER_POSITIONS
    comp.CENTER_POSITIONS = False
    try:
        for n, lay in enumerate(layers, 1):
            fam, sty = lay["text"]["font_family"], lay["text"]["font_style"]
            name = re.sub(r"[^\w]+", "_", "Texto%d_%s_%s" % (n, fam, sty))
            tools.append(textplus_block(lay, fw, fh, name.strip("_"),
                                        pos=(240, n * 110)))
    finally:
        comp.CENTER_POSITIONS = old_center
    comp_text = ("{\n\tTools = ordered() {\n"
                 + "\n".join(tools)
                 + "\n\t},\n\tActiveTool = \"Referencia\"\n}\n")
    path = os.path.join(kit_dir, "calibracion_%s.comp" % safe_frame_name(fname))
    with open(path, "w", encoding="utf-8") as f:
        f.write(comp_text)
    return path


def export_family_kit_frames(designs, folder, notes=None):
    """Genera el kit de «Familia completa» para cada frame con pendientes."""
    comps = []
    for man in designs or []:
        if not frame_needs_calibration(man):
            continue
        fname = (man.get("source") or {}).get("frame_name") or "frame"
        comps.append(write_family_kit(man, folder))
        if notes is not None:
            note = kit_note(man, fname)
            if note:
                notes.append(note)
    return comps


def write_overlay_kit(manifest, png_path, outdir, only=None):
    """Comp de calibración: la referencia del diseño debajo y, encima, sólo
    los textos cuyas fuentes/estilos no están calibradas.

    `only` es una lista de (familia, estilo); si no se pasa, se usa
    `font_status(manifest)` para quedarse con los pares sin calibrar.
    Devuelve la ruta del `.comp` escrito.
    """
    fw = float(manifest["frame"]["width"])
    fh = float(manifest["frame"]["height"])
    fname = manifest["source"].get("frame_name") or "frame"
    safe = re.sub(r"[^\w\-]+", "_", fname) or "frame"

    def canon(fam, style):
        """Par (familia, estilo) canónico y casefold.

        El manifest guarda lo que escribe Figma ("Roboto" + "Condensed Thin")
        y el estado de fuentes ya viene canonicalizado ("Roboto Condensed" +
        "Thin"); sin esto ningún par coincidía y el kit salía sin textos.
        """
        f, s = fonts.split_width((fam or "").strip(), (style or "").strip())
        return (f.casefold(), (s or "").casefold())

    text_layers = [lay for lay in manifest.get("layers") or []
                   if lay.get("text") and lay.get("visible") is not False]
    if only is None:
        only = [(s["family"], s["style"]) for s in font_status(manifest)
                if not s["calibrated"]]
    wanted = {canon(f, st) for f, st in only}
    if not wanted:
        # Nunca generar un comp vacío: si todas las fuentes ya están
        # calibradas (o `only` vino vacío) se incluyen todos los textos del
        # frame para verificación/recalibración.
        wanted = {canon(lay["text"].get("font_family"),
                        lay["text"].get("font_style"))
                  for lay in text_layers}

    frame_dir = frame_dir_name(fname)
    kit_dir = os.path.join(outdir, "Kit Calibracion", frame_dir)
    os.makedirs(kit_dir, exist_ok=True)
    dest_png = os.path.join(kit_dir, "%s.png" % safe_frame_name(fname))
    if os.path.abspath(png_path) != os.path.abspath(dest_png):
        shutil.copyfile(png_path, dest_png)
    picked = [lay for lay in text_layers
              if canon(lay["text"].get("font_family"),
                       lay["text"].get("font_style")) in wanted]
    if not picked:
        # resguardo final: si el filtro no dejó nada, todos los textos
        picked = text_layers
    # referencia de comparación: los textos pendientes superpuestos sobre la
    # captura del diseño (la referencia original queda intacta)
    render_overlay_png(manifest, dest_png,
                       os.path.join(kit_dir, "%s_comparacion.png"
                                    % safe_frame_name(fname)), picked)
    tools = [tool_block("Referencia", "Loader", {
        "Filename": lua_q(os.path.abspath(dest_png)),
        "FormatID": lua_q("PNGFormat"),
        "MissingFrames": lua_q("Next Frames"),
    }, pos=(-160, 0))]
    for n, lay in enumerate(picked, 1):
        t = lay["text"]
        fam, style = fonts.split_width(t.get("font_family") or "",
                                       t.get("font_style") or "")
        name = re.sub(r"[^\w]+", "_", "Texto%d_%s" % (n, fam))
        name = name.strip("_") or ("Texto%d" % n)
        tools.append(textplus_block(lay, fw, fh, name, pos=(240, n * 110)))

    comp = ("{\n\tTools = ordered() {\n"
            + "\n".join(tools)
            + "\n\t},\n\tActiveTool = \"%s\"\n}\n" % "Referencia")
    path = os.path.join(kit_dir, "calibracion_%s.comp" % safe_frame_name(fname))
    with open(path, "w", encoding="utf-8") as f:
        f.write(comp)
    return path
