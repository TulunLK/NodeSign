"""Base de calibración tipográfica por familia y estilo.

Esquema v2:

    {"version": 2,
     "fonts": {"Inter": {"Regular": {"size_scale": 1.17,
                                     "tracking": [[40, 1.0], [105, 1.0]],
                                     "source": "pair", ...}}}}

Las entradas v1 (planas, `{familia: {size_scale, ...}}`) se migran en memoria
al leerlas: si la entrada trae `style` se guarda bajo ese estilo; si no, bajo
`"*"`, que significa «vale para toda la familia».

Prioridad de búsqueda: calibración del usuario → base predefinida medida →
valor por defecto del generador.
"""
import json
import os

DEFAULT_USER_PATH = "~/.config/design2fusion/fonts.json"
PREDEF_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "data", "fonts_predefinidos.json")
ANY_STYLE = "*"
# CharacterSpacing por defecto para fuentes resueltas por metricas OpenType.
# Medido con Roboto:Regular en Resolve 21 (2026-12).
AUTO_TRACKING = 0.967

_CACHE = {}


def user_path():
    return os.path.expanduser(os.environ.get("D2F_FONTS_JSON")
                              or DEFAULT_USER_PATH)


def _read(path):
    """JSON del archivo con caché por mtime; {} si no existe o está roto."""
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        return {}
    hit = _CACHE.get(path)
    if hit and hit[0] == mtime:
        return hit[1]
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    if _fix_auto_tracking(data):
        _persist_auto_tracking(path, data)
    _CACHE[path] = (mtime, data)
    return data


def _fix_auto_tracking(data):
    """Pone AUTO_TRACKING en las entradas del nivel automatico (no toca las calibradas)."""
    changed = False
    for styles in (data.get("fonts") or {}).values():
        if not isinstance(styles, dict):
            continue
        for ent in styles.values():
            if not isinstance(ent, dict):
                continue
            if ent.get("source") != "opentype-metrics":
                continue
            pts = ent.get("tracking")
            if pts and all(abs(float(p[1]) - AUTO_TRACKING) < 1e-9 for p in pts):
                continue
            ent["tracking"] = ([[p[0], AUTO_TRACKING] for p in pts]
                               if isinstance(pts, list) and pts
                               else [[100.0, AUTO_TRACKING]])
            changed = True
    return changed


def _persist_auto_tracking(path, data):
    """Reescribe el archivo del usuario; la base incluida no se toca."""
    try:
        if os.path.abspath(path) != os.path.abspath(user_path()):
            return
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, ensure_ascii=False)
    except OSError:
        pass


def normalize(data):
    """Devuelve siempre el esquema v2 (migra v1 en memoria)."""
    if not isinstance(data, dict):
        return {"version": 2, "fonts": {}}
    if isinstance(data.get("fonts"), dict):
        return {"version": 2, "fonts": data["fonts"]}
    fonts = {}
    for family, entry in data.items():
        if not isinstance(entry, dict) or "size_scale" not in entry:
            continue
        ent = dict(entry)
        style = ent.pop("style", None) or ANY_STYLE
        fonts.setdefault(family, {})[style] = ent
    return {"version": 2, "fonts": fonts}


def _family(fonts, family):
    if not family:
        return {}
    if family in fonts:
        return fonts[family]
    low = family.lower()
    for name, styles in fonts.items():
        if name.lower() == low:
            return styles
    return {}


def predef_db():
    return normalize(_read(PREDEF_PATH))


def lookup(family, style=None):
    """Entrada calibrada para familia/estilo, o {}.

    Devuelve una copia con `origin` ("user" o "predef") y `style` efectivo.
    Coincidencia exacta de estilo primero; `"*"` (familia completa) después.
    """
    if not family:
        return {}
    for origin, data in (("user", _read(user_path())),
                         ("predef", predef_db())):
        styles = _family(normalize(data)["fonts"], family)
        if not styles:
            continue
        key = None
        if style and style in styles:
            key = style
        elif style:
            low = style.lower()
            for name in styles:
                if name.lower() == low and name != ANY_STYLE:
                    key = name
                    break
            if not key and ANY_STYLE in styles:
                key = ANY_STYLE
        elif ANY_STYLE in styles:
            key = ANY_STYLE
        if key:
            ent = dict(styles[key])
            ent["origin"] = origin
            ent["style"] = None if key == ANY_STYLE else key
            return ent
    return {}


def is_calibrated(family, style=None):
    return bool(lookup(family, style))


def save(family, style, entry, path=None):
    """Fusiona una calibración en el archivo del usuario (esquema v2)."""
    if not family:
        raise ValueError("falta la familia")
    path = os.path.expanduser(path or user_path())
    data = normalize(_read(path))
    ent = dict(entry)
    ent.pop("origin", None)
    ent.pop("style", None)
    data["fonts"].setdefault(family, {})[style or ANY_STYLE] = ent
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
    _CACHE.pop(path, None)
    return path


def invalidate():
    _CACHE.clear()
