"""Base de calibración tipográfica por familia, estilo y orientación.

Esquema v3:

    {"version": 3,
     "fonts": {"Inter": {"Regular": {"horizontal": {"size_scale": 1.17,
                                                    "tracking": [[40, 1.0]],
                                                    "source": "pair", ...},
                                     "vertical": {"size_scale": 1.19, ...}}}}}

El `Size` de Fusion se mide contra el alto del frame, así que una calibración
hecha en 1920×1080 no sirve igual en 1080×1920: por eso cada orientación
(`horizontal`, `vertical`, `square`) guarda su propio perfil. Un perfil plano
(sin clave de orientación) se migra a `"horizontal"`, que es donde se midió
todo lo anterior a este esquema.

Las entradas v1 (planas, `{familia: {size_scale, ...}}`) se migran en memoria
al leerlas: si la entrada trae `style` se guarda bajo ese estilo; si no, bajo
`"*"`, que significa «vale para toda la familia».

Prioridad de búsqueda: calibración del usuario (de esa orientación) → base
predefinida medida → valor por defecto del generador.
"""
import json
import os
import shutil

DEFAULT_USER_PATH = "~/.config/nodesign/fonts.json"
LEGACY_USER_PATH = "~/.config/design2fusion/fonts.json"
PREDEF_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "data", "fonts_predefinidos.json")
ANY_STYLE = "*"
# Fuentes con medición real: una estimación automática nunca las pisa.
VERIFIED_SOURCES = ("measured-pair", "pair", "pair-images", "pango",
                    "manual")
ORIENTATIONS = ("horizontal", "vertical", "square")
DEFAULT_ORIENTATION = "horizontal"
# CharacterSpacing por defecto para fuentes resueltas por metricas OpenType.
# Medido con Roboto:Regular en Resolve 21 (2026-12).
AUTO_TRACKING = 0.967

_CACHE = {}


def get_orientation(frame_w, frame_h):
    """Orientación del frame: 'horizontal', 'vertical' o 'square'."""
    try:
        w, h = float(frame_w or 0), float(frame_h or 0)
    except (TypeError, ValueError):
        return DEFAULT_ORIENTATION
    if w > h:
        return "horizontal"
    if h > w:
        return "vertical"
    return "square"


def profiles(entry):
    """Perfiles por orientación de un estilo: {orientación: calibración}.

    Los estilos del esquema v2 (sin clave de orientación) se leen como un
    único perfil `horizontal`: es donde se midieron esas calibraciones.
    """
    if not isinstance(entry, dict):
        return {}
    subs = {k: v for k, v in entry.items()
            if k in ORIENTATIONS and isinstance(v, dict)}
    if subs:
        return subs
    return {DEFAULT_ORIENTATION: entry}


def orientation_of(frame_w, frame_h):
    """Alias corto exportado para no importar dos nombres en las UIs."""
    return get_orientation(frame_w, frame_h)



def migrate_config(new_path=None, old_path=None):
    """Copia la config de la marca vieja si la nueva todavía no existe.

    `design2fusion` guardaba en ~/.config/design2fusion; `NodeSign` usa
    ~/.config/nodesign. Se copia una sola vez para no perder las fuentes
    calibradas. Devuelve True si migró algo.
    """
    new = os.path.expanduser(new_path or DEFAULT_USER_PATH)
    old = os.path.expanduser(old_path or LEGACY_USER_PATH)
    if new == old or os.path.exists(new) or not os.path.isfile(old):
        return False
    try:
        parent = os.path.dirname(new)
        if parent:
            os.makedirs(parent, exist_ok=True)
        shutil.copy2(old, new)
        return True
    except OSError:
        return False


def user_path():
    raw = os.environ.get("D2F_FONTS_JSON")
    if raw:
        return os.path.expanduser(raw)
    migrate_config()
    return os.path.expanduser(DEFAULT_USER_PATH)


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
    changed = _migrate_orientations(data)
    if _fix_auto_tracking(data):
        changed = True
    if changed:
        _persist_auto_tracking(path, data)
    _CACHE[path] = (mtime, data)
    return data


def _migrate_orientations(data):
    """Estilos del esquema v2 -> perfil `horizontal` (no se pierde nada)."""
    changed = False
    if data.get("fonts") and data.get("version") != 3:
        data["version"] = 3
        changed = True
    for styles in (data.get("fonts") or {}).values():
        if not isinstance(styles, dict):
            continue
        for sty, ent in list(styles.items()):
            if not isinstance(ent, dict):
                continue
            if any(k in ORIENTATIONS and isinstance(v, dict)
                   for k, v in ent.items()):
                continue
            styles[sty] = {DEFAULT_ORIENTATION: dict(ent)}
            changed = True
    return changed


def _auto_value(family, style):
    """Curva [[px, cs], ...] desde el binario; un punto si no hay archivo."""
    try:
        from . import fonts
        path = fonts.resolve_font_file(
            family, None if style == ANY_STYLE else style)
        # resolve_font_file puede devolver el sustituto de fontconfig: para
        # una familia que no está instalada no sirve como medida.
        if path and fonts._norm(family) in fonts._norm(os.path.basename(path)):
            value = fonts.compute_auto_tracking(path, family, style)
            if value:
                return value
    except (ImportError, OSError, ValueError):
        pass
    return [[100.0, AUTO_TRACKING]]


def _fix_auto_tracking(data):
    """Recalcula el tracking de las entradas automaticas por (familia, estilo).

    No toca nunca manual/pair/pair-images/measured-* ni la base incluida.
    """
    changed = False
    for fam, styles in (data.get("fonts") or {}).items():
        if not isinstance(styles, dict):
            continue
        for sty, ent in styles.items():
            for prof in profiles(ent).values():
                if prof.get("source") != "opentype-metrics":
                    continue
                if prof.get("tracking_version") == 3 and prof.get("tracking"):
                    continue
                value = _auto_value(fam, sty)
                if isinstance(value, (int, float)):
                    value = [[100.0, round(float(value), 4)]]
                if not value:
                    continue
                prof["tracking"] = value
                prof["tracking_version"] = 3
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
        _migrate_orientations(data)
        return {"version": 3, "fonts": data["fonts"]}
    fonts = {}
    for family, entry in data.items():
        if not isinstance(entry, dict) or "size_scale" not in entry:
            continue
        ent = dict(entry)
        style = ent.pop("style", None) or ANY_STYLE
        fonts.setdefault(family, {})[style] = ent
    out = {"version": 3, "fonts": fonts}
    _migrate_orientations(out)
    return out


def _family(fonts, family):
    """Estilos de `family`, por nombre exacto (sin distinguir mayúsculas).

    'Roboto Condensed' y 'Roboto' son familias distintas: el ancho forma
    parte del nombre, así que no hay coincidencia parcial ni fallback.
    """
    if not family:
        return {}
    low = family.lower()
    for name, styles in fonts.items():
        if name.lower() == low:
            return styles
    return {}


def predef_db():
    return normalize(_read(PREDEF_PATH))


def lookup(family, style=None, orientation=None):
    """Entrada calibrada para familia/estilo en una orientación, o {}.

    `orientation` es "horizontal", "vertical" o "square"; sin ella se usa el
    primer perfil disponible (horizontal primero) para las llamadas que sólo
    quieren saber si la fuente tiene alguna calibración.
    Devuelve una copia con `origin` ("user" o "predef") y `style` efectivo.
    Coincidencia exacta de estilo primero; `"*"` (familia completa) después.
    La variante de ancho viaja a la familia: ('Roboto', 'Condensed Thin') se
    busca como ('Roboto Condensed', 'Thin') y nunca hereda la calibración de
    'Roboto' a secas.
    """
    if not family:
        return {}
    try:
        from . import fonts as _fonts
        family, style = _fonts.split_width(family, style)
    except ImportError:
        pass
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
            prof = profiles(styles[key])
            if orientation:
                ent = dict(prof.get(orientation) or {})
            else:
                ent = dict(next((prof[o] for o in ORIENTATIONS
                                 if o in prof), {}))
            if not ent:
                continue
            ent["origin"] = origin
            ent["style"] = None if key == ANY_STYLE else key
            ent["orientation"] = orientation
            return ent
    return {}


def is_calibrated(family, style=None, orientation=None):
    return bool(lookup(family, style, orientation))


def save(family, style, entry, path=None, orientation=None):
    """Fusiona una calibración en el archivo del usuario (esquema v3)."""
    if not family:
        raise ValueError("falta la familia")
    ori = orientation or DEFAULT_ORIENTATION
    if ori not in ORIENTATIONS:
        raise ValueError("orientación inválida: %r" % (orientation,))
    path = os.path.expanduser(path or user_path())
    data = normalize(_read(path))
    ent = dict(entry)
    ent.pop("origin", None)
    ent.pop("style", None)
    ent.pop("orientation", None)
    styles = data["fonts"].setdefault(family, {})
    prof = profiles(styles.get(style or ANY_STYLE))
    prev = prof.get(ori) or {}
    if (ent.get("source") == "opentype-metrics"
            and prev.get("source") in VERIFIED_SOURCES):
        # la métrica estimada no puede reemplazar una medición real
        return path
    prof[ori] = ent
    styles[style or ANY_STYLE] = dict(prof)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
    _CACHE.pop(path, None)
    return path


def invalidate():
    _CACHE.clear()
