"""Comp de calibración tipográfica: mide alto y ancho reales de cada fuente
en Fusion y los compara con la referencia independiente de Pango (los mismos
contornos, sin Fusion de por medio).

Flujo:
  1. design2fusion --calibrate-font "Montserrat:Black" "Inter:Regular" -o DIR
     -> DIR/calibracion.comp + DIR/calibracion.json
  2. Abrir el comp en Resolve y exportar un frame PNG 1920x1080.
  3. design2fusion --measure-calibration DIR/frame.png
     (agregar --write-fonts para guardar los factores en
      ~/.config/design2fusion/fonts.json)
"""
import json
import os

from . import fonts
from .comp import lua_q, tool_block

SAMPLE = "AMANDA CARTER Agjy"
SIZES = (40.0, 105.0)
SPACINGS = (1.0, 1.1)
MAX_FONTS = 2
FW, FH = 1920.0, 1080.0
FONTS_JSON = "~/.config/design2fusion/fonts.json"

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


def _rows(specs):
    rows = []
    for i, (fam, sty) in enumerate(specs):
        top = 0.06 + i * 0.47
        k = 0
        for px in SIZES:
            for cs in SPACINGS:
                rows.append({
                    "name": "%s_%d_%s" % (fam.replace(" ", ""), int(px),
                                          str(cs).replace(".", "")),
                    "family": fam, "style": sty or "Regular", "px": px,
                    "cs": cs, "y": round(top + 0.02 + k * 0.105, 4),
                    "size": round(px / FH, 6),   # crudo, sin factor 1,21
                })
                k += 1
    return rows


def write_calibration(specs, outdir):
    """Escribe calibracion.comp (+ .json). Devuelve [(comp, meta)]."""
    os.makedirs(outdir, exist_ok=True)
    chunks = [specs[i:i + MAX_FONTS]
              for i in range(0, len(specs), MAX_FONTS)] or [[]]
    out = []
    for n, chunk in enumerate(chunks, 1):
        rows = _rows(chunk)
        tools = [tool_block("Fondo", "Background", {
            "TopLeftRed": 0.0, "TopLeftGreen": 0.0, "TopLeftBlue": 0.0,
            "TopLeftAlpha": 1.0}, pos=(-200, 0))]
        for r in rows:
            tools.append(tool_block(r["name"], "TextPlus", {
                "Width": int(FW), "Height": int(FH),
                "UseFrameFormatSettings": 1,
                "StyledText": lua_q(SAMPLE),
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
        stem = "calibracion" if len(chunks) == 1 else "calibracion_%d" % n
        cpath = os.path.join(outdir, stem + ".comp")
        mpath = os.path.join(outdir, stem + ".json")
        with open(cpath, "w", encoding="utf-8") as f:
            f.write(comp)
        meta = {"frame": [int(FW), int(FH)], "sample": SAMPLE,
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


def _bbox(px, W, H, y_norm, size_px, thr=24):
    cy = (1.0 - y_norm) * H
    # banda ajustada: las filas están a 113 px y una banda ancha se comería
    # la tinta de la fila vecina
    half = min(max(size_px * 0.55, 26.0), 46.0)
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
        cand = [os.path.splitext(png_path)[0] + ".json"]
        cand += sorted(os.path.join(d, f) for f in os.listdir(d)
                       if f.startswith("calibracion") and f.endswith(".json"))
        meta_path = next((c for c in cand if os.path.isfile(c)), None)
        if not meta_path:
            raise FileNotFoundError("no encontré el .json de calibración "
                                    "junto a %s (usá --calibration-meta)"
                                    % png_path)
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
        box = _bbox(px, W, H, float(r["y"]), float(r["px"]))
        ref = pango_ink(r["family"], r["style"], meta["sample"], r["px"])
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
        for px in sorted({r["px"] for r in mine}):
            pair = [r for r in mine if r["px"] == px]
            if len(pair) < 2:
                continue
            a, b = sorted(pair, key=lambda r: r["cs"])[:2]
            slope = (b["measured"]["w"] - a["measured"]["w"]) / (
                b["cs"] - a["cs"])
            if not slope:
                continue
            cs[int(px)] = round(
                a["cs"] + (a["pango"][0] - a["measured"]["w"]) / slope, 4)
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
