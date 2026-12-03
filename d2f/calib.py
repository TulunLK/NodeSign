"""Comp de calibración tipográfica: mide alto y ancho reales de cada fuente
en Fusion y sugiere el factor de Size y el tracking necesarios.

Flujo:
  1. design2fusion --calibrate-font "Montserrat:Black" "Inter:Regular" -o DIR
     -> DIR/calibracion.comp + DIR/calibracion.json
  2. Abrir el comp en Resolve y renderizar/exportar un frame PNG (1920x1080).
  3. design2fusion --measure-calibration DIR/frame.png
"""
import json
import os
import struct

from . import fonts
from .comp import lua_q, tool_block

SAMPLE = "AMANDA CARTER"
SIZES = (40.0, 105.0)
MAX_FONTS = 3
FW, FH = 1920.0, 1080.0


def parse_spec(spec):
    """'Montserrat:Black' -> ('Montserrat', 'Black')."""
    fam, _, sty = spec.partition(":")
    return fam.strip(), (sty.strip() or None)


def _rows(fonts_spec):
    rows = []
    for i, (fam, sty) in enumerate(fonts_spec):
        top = 0.10 + i * 0.30
        for k, px in enumerate(SIZES):
            rows.append({
                "name": "%s_%d" % (fam.replace(" ", ""), int(px)),
                "family": fam, "style": sty or "Regular", "px": px,
                "y": round(top + k * 0.11, 4),
                # Size crudo de Fusion: px/alto, sin el factor 1,21, para
                # poder deducir el factor real del render.
                "size": round(px / FH, 6),
            })
    return rows


def write_calibration(fonts_spec, outdir):
    """Escribe calibracion.comp (+ .json). Devuelve [(comp, meta)]."""
    os.makedirs(outdir, exist_ok=True)
    chunks = [fonts_spec[i:i + MAX_FONTS]
              for i in range(0, len(fonts_spec), MAX_FONTS)] or [[]]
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
                "CharacterSpacing": 1,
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
        meta = {
            "frame": [int(FW), int(FH)], "sample": SAMPLE,
            "sizes": list(SIZES), "rows": rows,
            "fonts": {},
        }
        for fam, sty in chunk:
            d = fonts.describe(fam, sty, SAMPLE)
            if not d:
                continue
            meta["fonts"][fam] = d
        with open(mpath, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=1)
            f.write("\n")
        out.append((cpath, mpath))
    return out


def _bbox(px, W, H, y_norm, size_px, thr=24):
    cy = (1.0 - y_norm) * H
    half = max(size_px * 0.8, 32.0)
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
    """Mide la tinta de cada fila del comp de calibración.

    Devuelve dict con filas medidas y, por fuente, el factor de alto y el
    tracking sugerido para que el ancho coincida con las avanzadas reales.
    """
    from PIL import Image
    if not meta_path:
        cand = [os.path.splitext(png_path)[0] + ".json"]
        cand += sorted(os.path.join(os.path.dirname(png_path), f)
                       for f in os.listdir(os.path.dirname(png_path) or ".")
                       if f.startswith("calibracion") and f.endswith(".json"))
        meta_path = next((c for c in cand if os.path.isfile(c)), None)
        if not meta_path:
            raise FileNotFoundError("no encontré el .json de calibración junto "
                                    "a %s (usá --calibration-meta)" % png_path)
    with open(meta_path, encoding="utf-8") as f:
        meta = json.load(f)
    with Image.open(png_path) as src:
        im = src.convert("RGBA")
    bg = Image.new("RGBA", im.size, (0, 0, 0, 255))
    g = Image.alpha_composite(bg, im).convert("L")
    W, H = g.size
    px = g.load()
    sx, sy = W / float(meta["frame"][0]), H / float(meta["frame"][1])
    out_rows = []
    for r in meta["rows"]:
        box = _bbox(px, W, H, r["y"], float(r["px"]))
        row = dict(r, measured=box)
        if box:
            row["advance_px"] = round(
                meta["fonts"][r["family"]]["advance_em"] * r["px"], 2)
            row["w_per_px"] = round(box["w"] / r["px"], 4)
            row["ink_over_adv"] = round(box["w"] / row["advance_px"], 4)
            cap = meta["fonts"][r["family"]].get("cap") or 700
            upem = meta["fonts"][r["family"]].get("upem") or 1000
            # alto de la tinta de mayúsculas = cap_ratio * em renderizado
            row["height_ratio"] = round(box["h"] / (r["px"] * sy), 4)
            row["em_scale"] = round(box["h"] / (float(cap) / upem * r["px"]
                                                * sy), 4)
        out_rows.append(row)
    summary = {}
    for fam, info in meta["fonts"].items():
        mine = [r for r in out_rows if r["family"] == fam and r["measured"]]
        if not mine:
            continue
        h = sum(r["em_scale"] for r in mine) / len(mine)
        summary[fam] = {
            "em_scale": round(h, 4),
            "w_per_px": {int(r["px"]): r["w_per_px"] for r in mine},
            "ink_over_adv": {int(r["px"]): r["ink_over_adv"] for r in mine},
            "file": info.get("file")}
    return {"rows": out_rows, "fonts": summary,
            "sample": meta.get("sample"), "size": [W, H]}


def print_report(res):
    print("muestra: %r  (render %dx%d)" % (res["sample"], res["size"][0],
                                          res["size"][1]))
    print("\n% -18s %6s %8s %8s %8s %9s %9s"
          % ("nodo", "px", "ancho", "alto", "W/px", "W/avance", "escala em"))
    for r in res["rows"]:
        m = r["measured"]
        if not m:
            print("%-18s %6.0f   (sin tinta)" % (r["name"], r["px"]))
            continue
        print("%-18s %6.0f %8d %8d %8.4f %9.4f %9.4f"
              % (r["name"], r["px"], m["w"], m["h"], r["w_per_px"],
                 r["ink_over_adv"], r["em_scale"]))
    print("\nresumen por fuente:")
    for fam, s in res["fonts"].items():
        print("  %-18s escala em %.4f  W/px %s  W/avance %s"
              % (fam, s["em_scale"], s["w_per_px"], s["ink_over_adv"]))
    print("\npara fijar el factor de alto global: "
          "export D2F_TEXT_SIZE_SCALE=<valor>\n"
          "o ~/.config/design2fusion/text-size.json: {\"scale\": <valor>}")
