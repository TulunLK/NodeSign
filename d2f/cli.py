"""CLI y pipeline: entrada -> manifest + capas -> .comp + kit."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

# Imports compatibles con pyinstaller (standalone) y módulo normal
try:
    from . import __version__
    from .comp import (TEXT_ANIM_PRESETS,
                       available_presets, generate_comp, macro_controls,
                       macro_param_index, preset_info, reactor_repos)
    from .docs import doc_slugs, write_macro_docs
    from .convert import frames_of, info, normalize, pick_frame
    from .mcp import MCP
    from .model import build_manifest
    from .settings import OUT_BASE, write_kit
except ImportError:
    # Modo standalone (pyinstaller)
    import d2f
    __version__ = d2f.__version__
    from d2f.comp import (TEXT_ANIM_PRESETS,
                          available_presets, generate_comp, macro_controls,
                          macro_param_index, preset_info, reactor_repos)
    from d2f.docs import doc_slugs, write_macro_docs
    from d2f.convert import frames_of, info, normalize, pick_frame
    from d2f.mcp import MCP
    from d2f.model import build_manifest
    from d2f.settings import OUT_BASE, write_kit


def _frame_dir(name):
    try:
        from .calib import safe_frame_name
    except ImportError:
        from d2f.calib import safe_frame_name
    return safe_frame_name(name)


def _safe(name):
    return re.sub(r"[^\w\-]+", "_", name or "").strip("_") or "frame"


FIGMA_URL = re.compile(r"^https?://(www\.)?figma\.(com|site)/")


def looks_like_figma(src):
    """URL de Figma o un file key suelto (22 chars alfanuméricos)."""
    return bool(FIGMA_URL.match(src)) or (
        re.fullmatch(r"[A-Za-z0-9]{20,24}", src) is not None)


def _figma(src, frame, out, scale, make_comp, make_kit, log, text_anim="none",
           effect="none", effect_params=None, link_text=False):
    """Delega en figma2fusion (API REST de Figma) y emite comp/kit propios."""
    exe = shutil.which("figma2fusion") or os.path.expanduser("~/.local/bin/figma2fusion")
    if not os.path.exists(exe):
        raise RuntimeError(
            "Para Figma por URL hace falta figma2fusion "
            "(~/.local/bin/figma2fusion). Alternativa: exportá el JSON de Figma "
            "+ la carpeta images/ y pasá el .json.")
    if float(scale or 1.0) != 1.0:
        log("aviso: en Figma REST las capas se piden a 1x; --scale se ignora")
    with tempfile.TemporaryDirectory(prefix="d2f-figma-") as tmp:
        cmd = [exe, src] + (["--frame", str(frame)] if frame else []) + ["-o", tmp]
        log("delegando en figma2fusion (%s) …" % src)
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("figma2fusion falló:\n" + (r.stderr or r.stdout).strip())
        mpath = os.path.join(tmp, "manifest.json")
        if not os.path.isfile(mpath):
            raise RuntimeError("figma2fusion no generó manifest.json")
        with open(mpath) as f:
            manifest = json.load(f)
        name = manifest["source"].get("frame_name") or "frame"
        outdir = os.path.abspath(os.path.join(
            out or os.path.join(OUT_BASE, _safe(name)), "Diseño Convertido",
            _frame_dir(name)))
        shutil.copytree(tmp, outdir, dirs_exist_ok=True)

    comp = (generate_comp(manifest, outdir, log=log, text_anim=text_anim,
                          effect=effect, effect_params=effect_params,
                          link_text=link_text)
            if make_comp else None)
    kit = write_kit(outdir) if make_kit else []
    fr = manifest["frame"]
    return {
        "ok": True,
        "outdir": outdir,
        "frame": {"name": name, "id": manifest["source"].get("frame_id"),
                  "width": fr["width"], "height": fr["height"]},
        "layers": len(manifest["layers"]),
        "glass_layers": sum(1 for l in manifest["layers"] if l.get("glass")),
        "text_layers": sum(1 for l in manifest["layers"] if l.get("text")),
        "shape_layers": sum(1 for l in manifest["layers"] if l.get("shape")),
        "manifest": os.path.join(outdir, "manifest.json"),
        "referencia": None,
        "comp": comp,
        "kit": kit,
        "warnings": [],
        "src": src,
        "uncalibrated_fonts": _uncalibrated(manifest),
        "auto_fonts": _auto_fonts(manifest),
    }


def convert(src, frame=None, page=None, out=None, scale=1.0,
            make_comp=True, make_kit=True, log=None, text_anim="none",
            effect="none", effect_params=None, link_text=False):
    """Convierte un archivo de diseño en capas + manifest + comp + kit."""
    log = log or (lambda m: None)
    if looks_like_figma(src):
        return _figma(src, frame, out, scale, make_comp, make_kit, log,
                      text_anim=text_anim, effect=effect,
                      effect_params=effect_params, link_text=link_text)
    with tempfile.TemporaryDirectory(prefix="d2f-") as tmp:
        log("normalizando %s" % src)
        path, _label = normalize(src, tmp)
        meta = info(path)
        fid = str(frame) if frame and str(frame).isdigit() else None
        all_frames = frames_of(meta, page)
        if frame is None and len(all_frames) > 1:
            res = [convert(src, f["name"], page, out, scale, make_comp,
                           make_kit, log, text_anim, effect, effect_params,
                           link_text) for f in all_frames]
            return {"ok": True, "frames": res, "frame": res[0]["frame"],
                    "outdir": os.path.dirname(res[0]["outdir"]),
                    "layers": sum(r["layers"] for r in res),
                    "text_layers": sum(r["text_layers"] for r in res),
                    "glass_layers": sum(r["glass_layers"] for r in res),
                    "shape_layers": sum(r.get("shape_layers", 0) for r in res),
                    "src": src, "uncalibrated_fonts": [],
                    "auto_fonts": [], "comp": None, "kit": [], "warnings": []}
        fr = pick_frame(meta, name=None if fid else frame, frame_id=fid, page=page)
        outdir = os.path.abspath(os.path.join(
            out or os.path.join(OUT_BASE, _safe(fr["name"])), "Diseño Convertido",
            _frame_dir(fr["name"])))
        os.makedirs(outdir, exist_ok=True)
        if meta.get("missingFonts"):
            log("aviso: fuentes faltantes: %s" % ", ".join(meta["missingFonts"]))

        with MCP(read_roots=(os.path.dirname(os.path.abspath(path)), outdir),
                 write_roots=(outdir,)) as m:
            manifest, warnings = build_manifest(m, path, fr, outdir, scale=scale)

        comp = (generate_comp(manifest, outdir, log=log, text_anim=text_anim,
                          effect=effect, effect_params=effect_params,
                          link_text=link_text)
            if make_comp else None)
        kit = write_kit(outdir) if make_kit else []
        return {
            "ok": True,
            "outdir": outdir,
            "frame": {"name": fr["name"], "id": fr["id"],
                      "width": fr["width"], "height": fr["height"]},
            "layers": len(manifest["layers"]),
            "glass_layers": sum(1 for l in manifest["layers"] if l.get("glass")),
            "text_layers": sum(1 for l in manifest["layers"] if l.get("text")),
            "shape_layers": sum(1 for l in manifest["layers"] if l.get("shape")),
            "manifest": os.path.join(outdir, "manifest.json"),
            "referencia": os.path.join(outdir, "referencia.png"),
            "comp": comp,
            "kit": kit,
            "warnings": warnings,
            "src": src,
            "uncalibrated_fonts": _uncalibrated(manifest),
            "auto_fonts": _auto_fonts(manifest),
        }


def convert_selected(src, frames=None, skipped=None, out=None, scale=1.0,
                     make_comp=True, make_kit=True, log=None,
                     text_anim="none", effect="none", effect_params=None,
                     link_text=False):
    """Convierte sólo los frames indicados y reporta los omitidos.

    La UI lo usa cuando hay frames con fuentes sin calibrar: se exportan los
    listos y los demás quedan en `skipped_frames` en vez de generar comps con
    tipografías descalibradas.
    """
    log = log or (lambda m: None)
    res = [convert(src, f, None, out, scale, make_comp, make_kit, log,
                   text_anim, effect, effect_params, link_text)
           for f in frames or []]
    return {
        "ok": True, "frames": res,
        "frame": res[0]["frame"] if res else None,
        "outdir": os.path.dirname(res[0]["outdir"]) if res else (out or ""),
        "layers": sum(r.get("layers", 0) for r in res),
        "text_layers": sum(r.get("text_layers", 0) for r in res),
        "glass_layers": sum(r.get("glass_layers", 0) for r in res),
        "shape_layers": sum(r.get("shape_layers", 0) for r in res),
        "skipped_frames": list(skipped or []),
        "src": src, "uncalibrated_fonts": [], "auto_fonts": [],
        "comp": None, "kit": [], "warnings": [],
    }


def _auto_fonts(manifest):
    try:
        from .calib import auto_fonts
        return auto_fonts(manifest)
    except Exception:
        return []


def _uncalibrated(manifest):
    try:
        from .calib import missing_fonts
        return missing_fonts(manifest)
    except Exception:
        return []


def _print_uncalibrated(res):
    auto = res.get("auto_fonts") or []
    if auto:
        print("auto    : %s (métricas OpenType, estimadas)"
              % ", ".join("%s %s" % (f["family"], f.get("style") or "")
                          for f in auto))
        print("          pueden quedar algo chicas o grandes; para dejarlas"
              " exactas:")
        for f in auto:
            spec = "%s:%s" % (f["family"], f.get("style") or "Regular")
            print('            1) nodesign --calibrate-font "%s" -o '
                  './calibracion' % spec)
            print("            2) abrí el .comp en Resolve, exportá un PNG"
                  " 1920x1080 y corré:")
            print("               nodesign --measure-calibration "
                  "./calibracion/render.png --write-fonts")
            print('            3) o ajuste rápido: nodesign --set-font '
                  '"%s" --size-scale <valor> --font-tracking <valor>' % spec)
    fonts = res.get("uncalibrated_fonts") or []
    if not fonts:
        return
    names = ", ".join("%s %s" % (f["family"], f.get("style") or "")
                      for f in fonts)
    print("aviso   : fuentes sin calibrar: %s" % names.strip())
    print("          calibralas una vez (diseño + un .comp de Fusion con la"
          " misma fuente):")
    for f in fonts:
        print('          nodesign --calibrate-pair "%s" --fusion-comp '
              'Fusion.comp --layer "%s"' % (res.get("src") or "DISENO",
                                            f.get("layer") or ""))


def _print(res):
    # Documento con varios frames: convert() devuelve un resumen agregado con
    # "frames" (sin "manifest"), así que se imprime el resumen de cada frame.
    frames = res.get("frames")
    if frames:
        for i, one in enumerate(frames):
            if i:
                print()
            _print(one)
        for w in res.get("warnings") or []:
            print("aviso   : %s" % w)
        return
    print("frame   : %s (%sx%s)" % (res["frame"]["name"],
                                    res["frame"]["width"], res["frame"]["height"]))
    print("salida  : %s" % res["outdir"])
    print("capas   : %d (%d forma(s), %d de vidrio, %d de texto)"
          % (res["layers"], res.get("shape_layers", 0),
             res["glass_layers"], res["text_layers"]))
    print("manifest: %s" % res["manifest"])
    print("comp    : %s" % (res["comp"] or "no generado"))
    print("kit     : %d .setting en %s" % (len(res["kit"]), os.path.join(res["outdir"], "kit")))
    _print_uncalibrated(res)
    for w in res["warnings"]:
        print("aviso   : %s" % w)


def effect_choices():
    """[(slug, etiqueta)] del desplegable de efectos de la UI (con descubiertas)."""
    out = [("none", "Sin efecto"), ("auto", "Auto (según el diseño)")]
    for p in available_presets():
        if p["role"] != "effect" or not p.get("path"):
            continue
        out.append((p["preset"], p["file"] if p.get("discovered")
                    else "%s (Reactor)" % p["file"]))
    return out


def _parse_effect_params(pairs):
    """['Intensity=0.4', 'GlowOnly=true'] -> {'Intensity': 0.4, ...}"""
    out = {}
    for p in pairs or []:
        if "=" not in p:
            raise ValueError("--effect-param espera CLAVE=VALOR, recibí %r" % p)
        k, v = p.split("=", 1)
        k, v = k.strip(), v.strip()
        if v.lower() in ("true", "false"):
            out[k] = v.lower() == "true"
            continue
        try:
            out[k] = float(v) if ("." in v or "e" in v.lower()) else int(v)
        except ValueError:
            out[k] = v
    return out


def _print_macros():
    presets = available_presets()
    reg = [p for p in presets if not p.get("discovered")]
    disc = [p for p in presets if p.get("discovered")]
    print("%-14s %-6s %s" % ("PRESET", "ROL", "RUTA"))
    for p in reg:
        print("%-14s %-6s %s" % (p["preset"], p["role"],
                                 p["path"] or "FALTA (%s.setting)" % p["file"]))
    if disc:
        print("\nMacros instaladas fuera del registro (usables con --effect PRESET):")
        print("%-32s %s" % ("PRESET", "RUTA"))
        for p in disc:
            print("%-32s %s" % (p["preset"], p["path"]))
    repos = reactor_repos()
    print("\nRepos de Reactor: %s" % (", ".join(sorted(repos)) or "(ninguno)"))
    karta = [k for k, v in repos.items()
             if "kartaverse" in (k + v["name"] + v["url"]).lower()]
    if not karta:
        print("  Kartaverse: no configurado. Se agrega desde Reactor (Repo "
              "Manager → Add → Kartaverse); sus macros instaladas aparecen acá "
              "solas, sin tocar el registro.")
    else:
        print("  Kartaverse: %s" % ", ".join(karta))
    if any(not p["path"] for p in reg):
        print("\nInstalá las macros faltantes desde Reactor (Workspace → Reactor)"
              " o copiá el .setting a ~/.local/share/DaVinciResolve/Fusion/Macros/")


def _print_macro_params(preset):
    info = preset_info(preset)
    if not info:
        print("error: preset desconocido o no instalado %r (usa --check-macros "
              "para ver los disponibles)" % preset, file=sys.stderr)
        return 2
    idx = macro_param_index(preset)
    if not idx:
        print("error: %r no expone controles (sin InstanceInput)" % preset,
              file=sys.stderr)
        return 1
    print("%s — %s (%s)" % (preset, info["file"],
                            "descubierta" if info.get("discovered") else "registro"))
    for name, d in sorted(idx.items()):
        extra = ""
        if "default" in d:
            extra += "  default=%s" % d["default"]
        if "minscale" in d and "maxscale" in d:
            extra += "  rango=[%s, %s]" % (d["minscale"], d["maxscale"])
        print("  %-22s -> %s.%s%s" % (name, d["tool"], d["input"], extra))
    return 0


def _write_docs(preset, outdir):
    base = outdir or os.path.join(OUT_BASE, "macros")
    slugs = doc_slugs() if preset == "all" else [preset]
    for s in slugs:
        if preset_info(s) is None:
            print("error: preset desconocido o no instalado %r "
                  "(usa --check-macros)" % s, file=sys.stderr)
            return 2
    for s in slugs:
        print(write_macro_docs(s, base))
    return 0


def main(argv=None):
    # inventario de fuentes una vez por proceso (apps y CLI)
    try:
        from .fonts import ensure_system_scan
    except ImportError:
        from d2f.fonts import ensure_system_scan
    try:
        ensure_system_scan()
    except Exception:
        pass
    ap = argparse.ArgumentParser(
        prog="nodesign",
        description="Convierte diseños de Figma, Penpot y FigCraft en capas, "
                    "un .comp de Fusion y un kit de macros .setting.")
    ap.add_argument("src", nargs="?",
                    help=".figcraft, .penpot, .fig, .json REST (con images/ al lado), "
                         "URL de Figma o file key")
    ap.add_argument("--frame", help="nombre o id del frame (si hay varios)")
    ap.add_argument("--page", help="página del documento")
    ap.add_argument("-o", "--out", help="carpeta de salida")
    ap.add_argument("--scale", type=float, default=1.0,
                    help="escala de los PNG (1 = tamaño del diseño)")
    ap.add_argument("--no-comp", action="store_true", help="no generar el .comp")
    ap.add_argument("--no-kit", action="store_true", help="no generar el kit de .setting")
    ap.add_argument("--text-anim", choices=["none"] + sorted(TEXT_ANIM_PRESETS),
                    default="none",
                    help="animación de los textos del .comp (macros de Reactor)")
    ap.add_argument("--effect", metavar="PRESET", default="none",
                    help="macro de efectos por capa: 'none', 'auto' o el slug de "
                         "una macro instalada (ver --check-macros)")
    ap.add_argument("--effect-param", action="append", metavar="CLAVE=VALOR",
                    default=[], help="sobrescribe un control de la macro (repetible)")
    ap.add_argument("--check-macros", action="store_true",
                    help="lista los presets de Reactor y si están instalados")
    ap.add_argument("--list-macro-params", metavar="PRESET",
                    help="índice de controles expuestos de una macro")
    ap.add_argument("--doc-macro", metavar="PRESET",
                    help="escribe la ficha Markdown de la macro ('all' = todas)")
    ap.add_argument("--doc-out", metavar="DIR",
                    help="carpeta para --doc-macro (por defecto <salida>/macros)")
    ap.add_argument("--vonk", action="store_true",
                    help="enlaza los textos a un JSON editable con Vonk Ultra "
                         "(si no está instalado, los textos quedan horneados)")
    ap.add_argument("--calibrate-font", nargs="+", metavar="FAMILIA[:ESTILO]",
                    help="genera un comp de calibración tipográfica (repetible)")
    ap.add_argument("--measure-calibration", metavar="PNG",
                    help="mide un render del comp de calibración")
    ap.add_argument("--calibration-meta", metavar="JSON",
                    help="json de medidas si no está junto al PNG")
    ap.add_argument("--write-fonts", action="store_true",
                    help="guarda los factores medidos en "
                         "~/.config/nodesign/fonts.json")
    ap.add_argument("--calibrate-pair", metavar="DISENO",
                    help="calibra una fuente con un diseño de FigCraft y un "
                         ".comp de Fusion donde el texto se ve igual")
    ap.add_argument("--fusion-comp", metavar="COMP",
                    help="comp de Fusion del texto de referencia (con --calibrate-pair)")
    ap.add_argument("--figcraft-png", metavar="PNG",
                    help="render de referencia del diseño (con los PNG se "
                         "mide también el tracking)")
    ap.add_argument("--fusion-png", metavar="PNG",
                    help="render del comp de Fusion (mismo tamaño que la "
                         "referencia)")
    ap.add_argument("--fusion-tool", metavar="NODO",
                    help="TextPlus concreto del comp (si hay varios)")
    ap.add_argument("--layer", metavar="CAPA",
                    help="capa de texto del diseño a usar (si hay varias)")
    ap.add_argument("--frame-height", type=float, metavar="PX",
                    help="alto del comp de Fusion (por defecto, el del diseño)")
    ap.add_argument("--set-font", metavar="FAMILIA[:ESTILO]",
                    help="guarda a mano el factor de una fuente (con --size-scale)")
    ap.add_argument("--size-scale", type=float, metavar="X",
                    help="factor de tamaño para --set-font (más factor = más chico)")
    ap.add_argument("--font-tracking", type=float, metavar="X", default=1.0,
                    help="CharacterSpacing para --set-font (1.0 = sin tocar)")
    ap.add_argument("--json", action="store_true", help="resumen en JSON")
    ap.add_argument("--desktop", action="store_true", help="abrir la app de escritorio nativa (GTK4)")
    ap.add_argument("--doctor", action="store_true",
                    help="diagnóstico de compatibilidad con FigCraft")
    ap.add_argument("--version", action="version", version="nodesign " + __version__)
    if argv is not None:
        a = ap.parse_args(argv)
    else:
        a = ap.parse_args()

    if a.desktop:
        try:
            from .desktop_ui import main
        except ImportError:
            from d2f.desktop_ui import main
        return main()
    if a.doctor:
        try:
            from . import compat
        except ImportError:
            from d2f import compat
        res = compat.run_figcraft_doctor(sample_figcraft_path=a.src)
        for name, c in res["components"].items():
            print("%-12s: %s  %s" % (name, "OK" if c["ok"] else "FALLA",
                                       c.get("detail") or ""))
        if res["ok"]:
            print("figcraft    : %s (compatible)" % (res.get("version") or "?"))
            return 0
        print("\n" + compat.format_agent_bug_report(res))
        return 1
    if a.check_macros:
        _print_macros()
        return 0
    if a.list_macro_params:
        return _print_macro_params(a.list_macro_params)
    if a.doc_macro:
        return _write_docs(a.doc_macro, a.doc_out)
    if a.calibrate_font:
        from .calib import parse_spec, write_calibration
        out = a.out or os.path.join(OUT_BASE, "calibracion")
        pairs = write_calibration([parse_spec(x) for x in a.calibrate_font], out)
        for cpath, mpath in pairs:
            print("comp    : %s" % cpath)
            print("medidas : %s" % mpath)
        print("\nAbrí el comp en Resolve, renderizá un frame PNG 1920x1080 y "
              "corré:\n  nodesign --measure-calibration <frame.png>")
        return 0
    if a.set_font:
        from .calib import save_manual
        if not a.size_scale:
            ap.error("--set-font necesita --size-scale")
        fam, _, style = a.set_font.partition(":")
        try:
            path = save_manual(fam.strip(), style.strip(), a.size_scale,
                               a.font_tracking)
        except (RuntimeError, ValueError) as e:
            print("error: %s" % e, file=sys.stderr)
            return 1
        print("fuente : %s %s" % (fam.strip(), style.strip() or "(familia)"))
        print("factor : %.4f" % a.size_scale)
        print("archivo: %s" % path)
        return 0
    if a.calibrate_pair:
        from .calib import calibrate_pair, print_pair_report, save_pair
        if not a.fusion_comp:
            ap.error("--calibrate-pair necesita --fusion-comp")
        try:
            res = calibrate_pair(a.calibrate_pair, a.fusion_comp,
                                 layer=a.layer or a.frame,
                                 frame_h=a.frame_height,
                                 fusion_tool=a.fusion_tool,
                                 figcraft_png=a.figcraft_png,
                                 fusion_png=a.fusion_png)
            saved = save_pair(res)
        except (RuntimeError, ValueError) as e:
            print("error: %s" % e, file=sys.stderr)
            return 1
        if a.json:
            print(json.dumps(res, indent=1, ensure_ascii=False))
        else:
            print_pair_report(res, saved)
        return 0
    if a.measure_calibration:
        from .calib import measure, print_report, save_fonts
        res = measure(a.measure_calibration, a.calibration_meta)
        print_report(res)
        if a.write_fonts and res.get("fonts"):
            print("\narchivo: %s" % save_fonts(res))
        return 0
    if not a.src:
        ap.error("falta el archivo de entrada")

    if a.effect not in ("none", "auto"):
        info = preset_info(a.effect)
        if not info:
            ap.error("--effect: %r no es un preset ni una macro instalada "
                     "(ver --check-macros)" % a.effect)
        if info["role"] != "effect":
            ap.error("--effect: %r es una macro de texto; usá --text-anim %s"
                     % (a.effect, a.effect))
        if not info.get("path"):
            print("aviso: la macro %r no está instalada; se omite el efecto"
                  % a.effect, file=sys.stderr)

    try:
        effect_params = _parse_effect_params(a.effect_param)
    except ValueError as e:
        ap.error(str(e))
    if effect_params and a.effect not in ("none", "auto"):
        disponibles = macro_controls(a.effect)
        desconocidos = set(effect_params) - set(disponibles)
        if desconocidos:
            ap.error("--effect-param: %s no existe en %r (disponibles: %s)"
                     % (", ".join(sorted(desconocidos)), a.effect,
                        ", ".join(sorted(disponibles)) or "ninguno"))

    try:
        res = convert(a.src, a.frame, a.page, a.out, a.scale,
                      not a.no_comp, not a.no_kit,
                      log=lambda m: print(m, file=sys.stderr),
                      text_anim=a.text_anim,
                      effect=a.effect, effect_params=effect_params,
                      link_text=a.vonk)
    except (RuntimeError, ValueError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    if a.json:
        print(json.dumps(res, indent=1, ensure_ascii=False))
    else:
        _print(res)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
