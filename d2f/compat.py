"""Compatibilidad con FigCraft: versión, autodiagnóstico y reporte para OpenCode.

FigCraft cambia seguido el formato `.figcraft` y los flags de `figcraft-cli`
(por ejemplo 0.19 exigió los `--automation-*-root` de MCP). Este módulo guarda
la última versión verificada en `~/.config/nodesign/compat_state.json`, corre un
doctor rápido cuando la versión instalada cambia y arma un reporte listo para
pegar en OpenCode si algo se rompe.
"""
import datetime
import json
import os
import re
import subprocess
import zipfile

from . import __version__ as NODESIGN_VERSION
from . import fonts, mcp, model

STATE_PATH = "~/.config/nodesign/compat_state.json"

# Tipos de nodo y efectos que NodeSign sabe interpretar (ver model.py/comp.py).
KNOWN_NODE_TYPES = set(model.SHAPE_TYPES) | {
    "TEXT", "FRAME", "PAGE", "GROUP", "COMPONENT", "INSTANCE",
    "COMPONENT_SET", "SECTION", "BOOLEAN_OPERATION", "CONNECTOR", "SLICE",
}
KNOWN_EFFECTS = {"glass", "backgroundBlur", "dropShadow", "shadow"}


def state_path():
    return os.path.expanduser(STATE_PATH)


def load_state(path=None):
    path = os.path.expanduser(path) if path else state_path()
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(state, path=None):
    path = os.path.expanduser(path) if path else state_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, path)
    return path


def cli_version(cli=None):
    """Devuelve `(version, error)` de `figcraft-cli --version`."""
    try:
        exe = cli or mcp.find_cli()
        r = subprocess.run([exe, "--version"], capture_output=True, text=True,
                           timeout=15)
    except Exception as e:
        return None, str(e)
    out = (r.stdout or "") + " " + (r.stderr or "")
    m = re.search(r"(\d+(?:\.\d+)+)", out)
    if r.returncode != 0 or not m:
        return None, out.strip() or "figcraft-cli --version falló"
    return m.group(1), None


def _walk_doc_nodes(nodes, out):
    if isinstance(nodes, dict):
        nodes = list(nodes.values())
    if not isinstance(nodes, list):
        return
    for n in nodes:
        if not isinstance(n, dict):
            continue
        out.append(n)
        for key in ("children", "layers"):
            ch = n.get(key)
            if isinstance(ch, list):
                _walk_doc_nodes(ch, out)


def figcraft_file_meta(path):
    """Lee metadatos y tipos usados en un `.figcraft` (ZIP con document.json)."""
    info = {"path": path, "version": None, "format": None, "node_types": {},
            "unknown_types": [], "effect_types": [], "unknown_effects": [],
            "warnings": [], "error": None}
    try:
        if zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as z:
                raw = z.read("document.json")
            doc = json.loads(raw.decode("utf-8"))
        else:
            with open(path, encoding="utf-8") as f:
                doc = json.load(f)
        if not isinstance(doc, dict):
            raise ValueError("document.json no es un objeto JSON")
    except Exception as e:
        info["error"] = "%s: %s" % (type(e).__name__, e)
        return info
    info["version"] = doc.get("version")
    info["format"] = doc.get("format")
    if doc.get("format") not in (None, "figcraft"):
        info["warnings"].append("format inesperado: %r" % (doc.get("format"),))
    nodes = []
    _walk_doc_nodes(doc.get("nodes"), nodes)
    known = set(KNOWN_NODE_TYPES)
    if hasattr(model, "SHAPE_KIND"):
        known |= set(model.SHAPE_KIND)
    types, unknown = set(), set()
    effects, ueffects = set(), set()
    known_l = {k.lower() for k in known}
    eff_l = {k.lower() for k in KNOWN_EFFECTS | model_known_effects()}
    for n in nodes:
        t = str(n.get("type") or "").upper()
        if t:
            types.add(t)
            if t.lower() not in known_l:
                unknown.add(t.lower())
        effs = n.get("effects")
        if isinstance(effs, list):
            for e in effs:
                if not isinstance(e, dict):
                    info["warnings"].append(
                        "effects con elemento no-dict en nodo %r" % n.get("id"))
                    continue
                et = str(e.get("type") or "")
                if not et:
                    continue
                effects.add(et)
                if et.lower() not in eff_l:
                    ueffects.add(et)
    info["node_types"] = {t: sum(1 for n in nodes
                           if str(n.get("type") or "").upper() == t)
                          for t in sorted(types)}
    info["unknown_types"] = sorted(unknown)
    info["effect_types"] = sorted(effects)
    info["unknown_effects"] = sorted(ueffects)
    return info


def model_known_effects():
    """Efectos extra que `model.py` ya tolera (p. ej. innerShadow)."""
    return {"layerBlur", "blur", "innerShadow", "noise", "textDecoration"}


def manifest_issues(manifests):
    """Tipos/efectos raros hallados en manifests ya construidos."""
    unknown_types, unknown_effects = set(), set()
    for man in manifests or []:
        for lay in (man or {}).get("layers") or []:
            if not isinstance(lay, dict):
                continue
            t = str(lay.get("figma_type") or "")
            if t and t not in KNOWN_NODE_TYPES and t not in set(
                    getattr(model, "SHAPE_KIND", {})):
                unknown_types.add(t)
            for e in lay.get("effects") or []:
                if not isinstance(e, dict):
                    continue
                et = str(e.get("type") or "")
                if et and et not in KNOWN_EFFECTS and et not in model_known_effects():
                    unknown_effects.add(et)
    return sorted(unknown_types), sorted(unknown_effects)


def _mcp_probe(cli=None):
    """Arranca el server MCP, hace el handshake y comprueba los flags."""
    try:
        exe = cli or mcp.find_cli()
    except Exception as e:
        return False, str(e)
    notes = []
    try:
        r = subprocess.run([exe, "mcp", "--help"], capture_output=True,
                           text=True, timeout=15)
        help_txt = (r.stdout or "") + (r.stderr or "")
        if r.returncode != 0:
            return False, "figcraft-cli mcp --help falló: " + help_txt[:300]
        if "--automation-read-root" not in help_txt:
            notes.append("la ayuda de `mcp` no menciona --automation-read-root")
    except Exception as e:
        return False, str(e)
    try:
        with mcp.MCP(read_roots=("/tmp",), write_roots=("/tmp",)):
            pass
    except Exception as e:
        return False, "handshake MCP falló: %s" % e
    return True, "; ".join(notes) if notes else "ok"


def run_figcraft_doctor(sample_figcraft_path=None, cli=None, save=True):
    """Verifica CLI, MCP, parser y fuentes; devuelve un dict de diagnóstico."""
    ver, ver_err = cli_version(cli=cli)
    prev = load_state()
    state_ver = prev.get("verified_version")
    comps = {}

    cli_ok = bool(ver)
    comps["figcraft-cli"] = {
        "ok": cli_ok, "version": ver,
        "detail": ver_err or ("figcraft-cli %s" % ver),
    }

    mcp_ok, mcp_detail = _mcp_probe(cli=cli) if cli_ok else (False, "sin CLI")
    comps["MCP"] = {"ok": mcp_ok, "detail": mcp_detail}

    parser = {"ok": True, "detail": "sin archivo de muestra"}
    if sample_figcraft_path:
        meta = figcraft_file_meta(sample_figcraft_path)
        issues = []
        if meta.get("error"):
            issues.append(meta["error"])
        if meta.get("unknown_types"):
            issues.append("tipos desconocidos: " + ", ".join(meta["unknown_types"]))
        if meta.get("unknown_effects"):
            issues.append("efectos desconocidos: " + ", ".join(meta["unknown_effects"]))
        if meta.get("warnings"):
            issues.extend(meta["warnings"])
        parser = {
            "ok": not issues, "detail": "; ".join(issues) or
            "documento v%s, %d tipo(s)" % (meta.get("version"),
                                           len(meta.get("node_types") or {})),
            "meta": meta,
        }
    comps["parser"] = parser

    try:
        idx = fonts.scan_system_fonts(force=False)
        fcount = sum(len(v or {}) for v in idx.values())
        comps["fuentes"] = {"ok": True,
                            "detail": "%d familia(s), %d cara(s)" % (len(idx), fcount)}
    except Exception as e:
        comps["fuentes"] = {"ok": False, "detail": str(e)}

    ok = all(c["ok"] for c in comps.values()) and not (ver and state_ver and
                                                       ver != state_ver and not mcp_ok)
    changed = bool(ver and state_ver and ver != state_ver)
    issues = [k for k, c in comps.items() if not c["ok"]]
    res = {
        "ok": ok, "version": ver, "verified_version": state_ver,
        "changed": changed, "components": comps, "issues": issues,
        "sample": sample_figcraft_path,
        "checked_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    if save and ver:
        state = dict(prev)
        if ok:
            state["verified_version"] = ver
            state["verified_at"] = res["checked_at"]
        state["last_seen_version"] = ver
        state["last_result"] = "ok" if ok else "fail"
        try:
            save_state(state)
        except OSError:
            pass
    return res


def check_version_change(cli=None, sample=None):
    """Al arrancar: si la versión de FigCraft cambió, corre el doctor."""
    ver, _err = cli_version(cli=cli)
    if not ver:
        return None
    if ver == load_state().get("verified_version"):
        return None
    return run_figcraft_doctor(sample_figcraft_path=sample, cli=cli)


def format_agent_bug_report(result, error=None, sample_figcraft_path=None,
                            unexpected=None):
    """Reporte Markdown compacto listo para pegar en OpenCode."""
    res = result or {}
    ver = res.get("version") or "desconocida"
    file_path = sample_figcraft_path or res.get("sample") or "(ninguno)"
    lines = [
        "## Reporte de compatibilidad NodeSign / FigCraft",
        "",
        "- NodeSign: v%s" % NODESIGN_VERSION,
        "- figcraft-cli: %s (última verificada: %s)" % (
            ver, res.get("verified_version") or "(ninguna)"),
        "- Archivo afectado: `%s`" % file_path,
    ]
    if error:
        lines.append("- Error detectado: `%s`" % error)
    if unexpected:
        lines.append("- Estructura JSON inesperada: `%s`" % unexpected)
    lines += ["", "### Estado de componentes", ""]
    for name, c in (res.get("components") or {}).items():
        lines.append("- **%s**: %s — %s" % (
            name, "OK" if c.get("ok") else "FALLA", c.get("detail") or ""))
    if res.get("issues"):
        lines += ["", "### Problemas", ""]
        for it in res["issues"]:
            lines.append("- %s" % it)
    meta = ((res.get("components") or {}).get("parser") or {}).get("meta")
    if meta:
        lines += ["", "### Documento `.figcraft`", "",
                  "- version: %s · format: %s" % (meta.get("version"),
                                                  meta.get("format")),
                  "- tipos: %s" % json.dumps(meta.get("node_types") or {},
                                             ensure_ascii=False)[:300]]
        if meta.get("unknown_types"):
            lines.append("- tipos desconocidos: %s" % ", ".join(meta["unknown_types"]))
        if meta.get("unknown_effects"):
            lines.append("- efectos desconocidos: %s" % ", ".join(meta["unknown_effects"]))
    return "\n".join(lines) + "\n"
