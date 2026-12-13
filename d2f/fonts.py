"""Métricas de fuentes sin dependencias: resuelve familia -> archivo y lee
unitsPerEm, capHeight y avances de los glifos de un texto.

Se usa para predecir el ancho que debería tener un texto en el diseño y
compararlo con lo que renderiza Fusion (ver d2f/calib.py).
"""
import json
import os
import shutil
import struct
import subprocess
import time

_CACHE = {}
AUTO_SOURCE = "opentype-metrics"

# Variantes de ancho: "Roboto Condensed" NO es "Roboto". Nunca se descartan
# al normalizar ni se comparan entre sí, ni en el índice ni en las bases de
# calibración (sus métricas y su tracking son distintas).
WIDTH_WORDS = ("extracondensed", "ultracondensed", "semicondensed",
               "condensed", "narrow", "extraexpanded", "ultraexpanded",
               "semiexpanded", "expanded", "wide")

# Palabras que sí describen el estilo de una cara (y no el ancho).
STYLE_WORDS = ("thin", "extralight", "ultralight", "light", "regular",
               "book", "normal", "medium", "semibold", "demibold", "bold",
               "extrabold", "ultrabold", "black", "heavy", "italic",
               "oblique")


def words(name):
    """Palabras en minúsculas de un nombre: 'Extra Light' → [extra, light]."""
    return "".join(c if c.isalnum() else " " for c in (name or "")
                   ).lower().split()


def width_words(name):
    """Variantes de ancho presentes en el nombre, en orden.

    Detecta también las claves concatenadas del índice (`condensedthin`).
    """
    out = []
    for tok in words(name):
        if tok in WIDTH_WORDS:
            out.append(tok)
            continue
        for w in WIDTH_WORDS:
            if w in tok:
                out.append(w)
                break
    return tuple(out)


def same_width(a, b):
    """True si `a` y `b` declaran el mismo ancho (base ↔ base, Condensed ↔ Condensed)."""
    return width_words(a) == width_words(b)


def has_width_style(name):
    """True si el nombre (p. ej. un estilo) trae una variante de ancho."""
    return bool(width_words(name))


def split_width(family, style=None):
    """Mueve la variante de ancho del estilo a la familia.

    ('Roboto', 'Condensed Thin') → ('Roboto Condensed', 'Thin'), porque
    FigCraft a veces reporta el ancho dentro de `fontStyle`.
    """
    if not style:
        return family, style
    fam_w = set(width_words(family))
    keep, moved = [], []
    for tok in style.split():
        if tok.lower() in WIDTH_WORDS and tok.lower() not in fam_w:
            moved.append(tok)
        else:
            keep.append(tok)
    if not moved:
        return family, style
    return (" ".join([family] + moved)).strip(), " ".join(keep)

# Texto de referencia para la densidad horizontal (el mismo de la calibración).
REF_TEXT = "AMANDA CARTER Agjy"

# Rectas calibradas con las mediciones reales en Resolve 21 (2026-12):
# Roboto Regular (xAvg 0,5669 -> cs 0,967) y Montserrat Black (0,6820 -> 0,9768).
# La segunda recta usa el avance real del texto / nº de caracteres, para las
# fuentes que no declaran xAvgCharWidth.
_TRACK_XAVG = ((0.5669, 0.967), (0.6820, 0.9768))
_TRACK_ADV = ((0.5735, 0.967), (0.6924, 0.9768))
CALIBRATION_SIZES = (10.0, 35.0, 85.0, 175.0, 300.0)
TRACKING_MID = 0.967            # factor empírico de Resolve 21 a tamaño medio
_CURVE_OFFSETS = ((10.0, 0.012), (35.0, 0.007), (85.0, 0.0),
                  (175.0, -0.002), (300.0, -0.004))
_STYLE_WEIGHT = {"thin": 100, "extralight": 200, "ultralight": 200,
                 "light": 300, "regular": 400, "normal": 400, "book": 400,
                 "medium": 500, "semibold": 600, "demibold": 600, "bold": 700,
                 "extrabold": 800, "ultrabold": 800, "black": 900,
                 "heavy": 900}
TRACKING_MIN, TRACKING_MAX = 0.945, 0.995
TRACKING_FALLBACK = 0.967


# El tracking no baja de 0,967 en pesos finos (medido: Roboto Thin 0,968 en
# Resolve 21); sólo sube hacia los pesos Black. La base se ancla en Regular.
TRACKING_FLOOR = 0.967
TRACKING_CEIL = 0.985


def _base_tracking(density, anchors):
    """Base del tracking a 85 px: piso 0,967 y techo 0,985."""
    return min(TRACKING_CEIL, max(TRACKING_FLOOR, _linear(density, anchors)))


def _linear(density, anchors):
    (x1, y1), (x2, y2) = anchors
    if x1 == x2:
        return y1
    y = y1 + (density - x1) * (y2 - y1) / (x2 - x1)
    return min(max(y, TRACKING_MIN), TRACKING_MAX)
_AUTO_CACHE = {}
FONT_DIRS = ("~/.local/share/fonts", "~/.fonts", "/usr/share/fonts",
             "/usr/local/share/fonts")


def resolve_family(family, style=None):
    """Archivo de la fuente instalada para `family` (y estilo opcional).

    Devuelve dict con file, family, style y exact (si fontconfig devolvió la
    familia pedida; si no, entregó un sustituto).
    """
    pattern = "%s" % family
    if style:
        pattern += ":style=%s" % style
    out = subprocess.run(
        ["fc-match", "-f", "%{file}\t%{family}\t%{style}", pattern],
        capture_output=True, text=True)
    if out.returncode != 0 or not out.stdout.strip():
        return None
    path, fam, sty = (out.stdout.split("\t") + ["", ""])[:3]
    first = (fam or "").split(",")[0].strip()
    return {
        "file": path,
        "family": first,
        "style": sty,
        "exact": first.lower() == (family or "").lower(),
    }


SYSTEM_FONTS_JSON = "~/.config/nodesign/system_fonts.json"
LEGACY_SYSTEM_FONTS_JSON = "~/.config/design2fusion/system_fonts.json"
# v2: respeta las variantes de ancho (Roboto Condensed ya no cae en Roboto).
# Un índice sin esta versión se descarta y se vuelve a escanear al arrancar.
INDEX_VERSION = 2
_SYSTEM_INDEX = None
_SCAN_DONE = False


def _style_key(style):
    """Normaliza un estilo: 'Extra Light' -> 'extralight'."""
    return "".join(ch for ch in (style or "").lower() if ch.isalnum())


def _migrate_system_fonts():
    """Copia el índice de fuentes de design2fusion si NodeSign aún no tiene."""
    new = os.path.expanduser(SYSTEM_FONTS_JSON)
    old = os.path.expanduser(LEGACY_SYSTEM_FONTS_JSON)
    if new == old or os.path.exists(new) or not os.path.isfile(old):
        return False
    try:
        os.makedirs(os.path.dirname(new), exist_ok=True)
        shutil.copy2(old, new)
        return True
    except OSError:
        return False


def _fonts_json_path():
    raw = os.environ.get("D2F_SYSTEM_FONTS_JSON")
    if raw:
        return os.path.expanduser(raw)
    _migrate_system_fonts()
    return os.path.expanduser(SYSTEM_FONTS_JSON)


def _split_family_style(name):
    """Separa el sufijo de estilo de una familia legacy.

    'Roboto Light' → ('Roboto', 'Light'); 'Roboto Condensed Thin' →
    ('Roboto Condensed', 'Thin'). Las palabras de ancho (Condensed, Expanded…)
    se quedan en la familia: 'Roboto Condensed' no es 'Roboto'.
    """
    parts = (name or "").split()
    i = len(parts)
    while i > 0 and parts[i - 1].lower() in STYLE_WORDS:
        i -= 1
    if 0 < i < len(parts):
        return " ".join(parts[:i]), " ".join(parts[i:])
    return name, ""


def _index_line(index, families, styles, path):
    """Indexa una línea de fc-list normalizando subfamilias legacy.

    'Roboto,Roboto Light' + 'Light,Regular' registra Roboto/Light por el
    sufijo de la familia y Roboto/Regular por el token sin sufijo.
    'Roboto Condensed,Roboto Condensed Thin' queda bajo la familia
    'Roboto Condensed', nunca bajo 'Roboto'.
    """
    fam_tokens = [f.strip() for f in families.split(",") if f.strip()]
    sty_tokens = [s.strip() for s in styles.split(",") if s.strip()]
    face = {_style_key(s) for s in sty_tokens}
    for fam in fam_tokens:
        base, suffix = _split_family_style(fam)
        entry = index.setdefault(base, {})
        if suffix:
            # la cara legacy describe su propio estilo; el 'Regular' de la
            # línea es el del archivo, no el peso Regular de la familia.
            # Se exige que la cara sea ese estilo (o que el archivo lo diga):
            # 'Roboto Condensed Thin' de un archivo ThinItalic no registra
            # el estilo upright.
            key = _style_key(suffix)
            if key in face or _name_matches(
                    os.path.splitext(os.path.basename(path))[0], base, suffix):
                entry.setdefault(key, path)
            continue
        for sty in sty_tokens:
            entry.setdefault(_style_key(sty), path)
        if not entry:
            entry.setdefault("regular", path)


def scan_system_fonts(force=True):
    """Inventario {familia: {estilo_normalizado: ruta}} de fuentes instaladas.

    Se guarda en ~/.config/nodesign/system_fonts.json (crea la carpeta).
    Con force=False devuelve el índice en memoria o el JSON sin reescanear.
    """
    global _SYSTEM_INDEX, _SCAN_DONE
    if not force and _SYSTEM_INDEX is not None:
        return _SYSTEM_INDEX
    index = {}
    out = subprocess.run(
        ["fc-list", "--format", "%{family}|%{style}|%{file}\n"],
        capture_output=True, text=True)
    rows = []
    for line in (out.stdout or "").splitlines():
        parts = line.split("|")
        if len(parts) >= 3:
            rows.append(parts)
    # primero las familias "puras" (Roboto|Regular) y después las subfamilias
    # legacy (Roboto,Roboto Thin), para que Regular no quede apuntando a Thin
    rows.sort(key=lambda r: len(r[0].split(",")))
    for parts in rows:
        _index_line(index, parts[0], parts[1], parts[2])
    # respaldo: nombres de archivo (Roboto-Light.ttf) cuando fc-list no da estilo
    for root in FONT_DIRS:
        root = os.path.expanduser(root)
        if not os.path.isdir(root):
            continue
        for dirpath, _dirs, files in os.walk(root):
            for name in files:
                if not name.lower().endswith((".ttf", ".otf")):
                    continue
                stem = os.path.splitext(name)[0]
                if "-" not in stem:
                    continue
                fam, sty = stem.split("-", 1)
                if fam and sty:
                    index.setdefault(fam, {}).setdefault(
                        _style_key(sty), os.path.join(dirpath, name))
    path = _fonts_json_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump({"version": INDEX_VERSION,
                       "scanned_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                       "fonts": index}, f, ensure_ascii=False, indent=1)
    except OSError:
        pass
    _SYSTEM_INDEX = index
    _SCAN_DONE = True
    return index


def _load_index():
    """Índice guardado en disco, sólo si es de la versión actual del esquema."""
    path = _fonts_json_path()
    if not os.path.isfile(path):
        return None
    try:
        with open(path) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("version") != INDEX_VERSION:
        return None
    fonts = data.get("fonts")
    return fonts if isinstance(fonts, dict) else None


def ensure_system_scan():
    """Escanea una sola vez por proceso (arranque de app/CLI).

    Si el índice guardado es de otra versión (p. ej. uno viejo que mezclaba
    `Roboto Condensed` dentro de `Roboto`) se descarta y se reescanea.
    """
    global _SYSTEM_INDEX, _SCAN_DONE
    if _SCAN_DONE and _SYSTEM_INDEX is not None:
        return _SYSTEM_INDEX
    index = _load_index()
    if index is not None:
        _SYSTEM_INDEX = index
        _SCAN_DONE = True
        return index
    return scan_system_fonts(force=True)


def _index_lookup(family, style=None):
    """(True, ruta|None) si el índice conoce la familia pedida."""
    global _SYSTEM_INDEX
    index = _SYSTEM_INDEX
    if index is None:
        index = _load_index() or {}
        if index:
            _SYSTEM_INDEX = index
    want = _norm(family)
    for fam, styles in index.items():
        if _norm(fam) != want or not same_width(fam, family):
            continue
        if not style:
            return True, next(iter(styles.values()), None)
        key = _style_key(style)
        if key in styles:
            return True, styles[key]
        # 'Thin Italic': probar sólo el peso si no hay combinado, sin cruzar
        # variantes de ancho (Condensed Thin ≠ Thin)
        for k, v in styles.items():
            if not same_width(k, key) or _italic(k) != _italic(key):
                continue
            if k.startswith(key) or key.startswith(k):
                return True, v
        return True, None
    return False, None


def style_installed(family, style=None):
    """True si el estilo exacto está instalado, según el índice de fuentes.

    Usa el inventario persistente (subfamilias legacy incluidas) y sólo cae
    en fontconfig si la familia no aparece en el índice.
    """
    family, style = split_width(family, style)
    known, path = _index_lookup(family, style)
    if known:
        # el índice puede estar viejo o apuntar a un archivo ya borrado:
        # una fuente sólo cuenta como instalada si el archivo existe.
        return bool(path) and os.path.isfile(path)
    r = resolve_family(family, style)
    if not r or not r.get("file") or not r.get("exact"):
        return False
    if not style:
        return True
    return _style_key(style) == _style_key(r.get("style"))


def _tables(data):
    if data[:4] == b"ttcf":
        raise ValueError("colecciones .ttc no soportadas")
    num = struct.unpack(">H", data[4:6])[0]
    t = {}
    for i in range(num):
        off = 12 + i * 16
        tag = data[off:off + 4].decode("latin-1")
        o, ln = struct.unpack(">II", data[off + 8:off + 16])
        t[tag] = (o, ln)
    return t


def _cmap_subtable(data, t):
    off = t["cmap"][0]
    n = struct.unpack(">H", data[off + 2:off + 4])[0]
    best = None
    for i in range(n):
        pid, eid, so = struct.unpack(">HHI", data[off + 4 + i * 8:off + 12 + i * 8])
        fmt = struct.unpack(">H", data[off + so:off + so + 2])[0]
        score = 0
        if (pid, eid) in ((3, 10), (0, 4), (0, 6)) and fmt == 12:
            score = 3
        elif (pid, eid) in ((3, 1), (0, 3), (0, 4), (0, 0)) and fmt == 4:
            score = 2
        if score and (best is None or score > best[0]):
            best = (score, off + so, fmt)
    return best


def _glyph_fmt4(data, so, cp):
    segx2 = struct.unpack(">H", data[so + 6:so + 8])[0]
    seg = segx2 // 2
    ends = struct.unpack(">%dH" % seg, data[so + 14:so + 14 + segx2])
    starts_off = so + 16 + segx2
    starts = struct.unpack(">%dH" % seg, data[starts_off:starts_off + segx2])
    deltas_off = starts_off + segx2
    deltas = struct.unpack(">%dh" % seg, data[deltas_off:deltas_off + segx2])
    ranges_off = deltas_off + segx2
    ranges = struct.unpack(">%dH" % seg, data[ranges_off:ranges_off + segx2])
    for i in range(seg):
        if starts[i] <= cp <= ends[i]:
            if ranges[i] == 0:
                return (cp + deltas[i]) & 0xFFFF
            g = struct.unpack(">H", data[ranges_off + i * 2 + ranges[i]
                                       + (cp - starts[i]) * 2:][:2])[0]
            return (g + deltas[i]) & 0xFFFF if g else 0
    return 0


def _glyph_fmt12(data, so, cp):
    ngroups = struct.unpack(">I", data[so + 12:so + 16])[0]
    lo, hi = 0, ngroups - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        g = so + 16 + mid * 12
        start, end, gid = struct.unpack(">III", data[g:g + 12])
        if cp < start:
            hi = mid - 1
        elif cp > end:
            lo = mid + 1
        else:
            return gid + (cp - start)
    return 0


def metrics(path):
    """{upem, cap, xh, advances: {char: unidades}, upem_em} de un .ttf/.otf."""
    key = os.path.abspath(path)
    if key in _CACHE:
        return _CACHE[key]
    with open(path, "rb") as f:
        data = f.read()
    t = _tables(data)
    head = t["head"][0]
    upem = struct.unpack(">H", data[head + 18:head + 20])[0] or 1000
    hhea = t["hhea"][0]
    nhm = struct.unpack(">H", data[hhea + 34:hhea + 36])[0]
    hmtx = t["hmtx"][0]
    adv = [struct.unpack(">H", data[hmtx + 4 * i:hmtx + 4 * i + 2])[0]
           for i in range(nhm)]
    cap = xh = None
    if "OS/2" in t:
        os2 = t["OS/2"][0]
        ver = struct.unpack(">H", data[os2:os2 + 2])[0]
        if ver >= 2 and t["OS/2"][1] >= 90:
            xh = struct.unpack(">h", data[os2 + 86:os2 + 88])[0]
            cap = struct.unpack(">h", data[os2 + 88:os2 + 90])[0]
    m = {"upem": upem, "cap": cap, "xh": xh, "adv": adv,
         "cmap": _cmap_subtable(data, t), "data": data, "nhm": nhm}
    _CACHE[key] = m
    return m


def _advance(m, cp):
    if not m.get("cmap"):
        return m["adv"][0] if m["adv"] else 0
    _score, so, fmt = m["cmap"]
    gid = (_glyph_fmt12(m["data"], so, cp) if fmt == 12
           else _glyph_fmt4(m["data"], so, cp))
    return m["adv"][min(gid, m["nhm"] - 1)] if m["adv"] else 0


def advance_em(path, text):
    """Ancho del texto en em (1.0 = un em), sumando avances."""
    m = metrics(path)
    total = sum(_advance(m, ord(ch)) for ch in text)
    return total / float(m["upem"])


def describe(family, style=None, text=""):
    r = resolve_family(family, style)
    if not r:
        return None
    m = metrics(r["file"])
    r.update({"upem": m["upem"], "cap": m["cap"], "xh": m["xh"]})
    if text:
        r["advance_em"] = round(advance_em(r["file"], text), 6)
    return r


# ---------------------------------------------------------------------------
# Métricas OpenType/TrueType leídas del binario (solo stdlib)
# ---------------------------------------------------------------------------

def _sfnt_base(data):
    """Offset del primer sfnt: 0 o, en una colección .ttc, el del primer fuente."""
    if data[:4] == b"ttcf":
        if len(data) < 16:
            raise ValueError("colección .ttc truncada")
        return struct.unpack(">I", data[12:16])[0]
    return 0


def _tables_at(data, base):
    """{tag: (offset_absoluto, largo)} del directorio de tablas."""
    num = struct.unpack(">H", data[base + 4:base + 6])[0]
    out = {}
    for i in range(num):
        off = base + 12 + i * 16
        tag = data[off:off + 4].decode("latin-1")
        o, ln = struct.unpack(">II", data[off + 8:off + 16])
        out[tag] = (o, ln)
    return out


def extract_opentype_metrics(font_path):
    """Escala de Fusion desde las métricas verticales del binario.

    Fusion mide el `Size` de un TextPlus contra el alto del frame y rinde el
    em `(ascender - descender) / unitsPerEm` veces más grande. Devuelve
    {size_scale, units_per_em, ascender, descender, table, ...} o None si el
    archivo no se puede leer o la relación cae fuera de 0.8-1.6.
    """
    try:
        with open(font_path, "rb") as f:
            data = f.read()
        base = _sfnt_base(data)
        t = _tables_at(data, base)
        if "head" not in t:
            return None
        upem = struct.unpack(">H", data[t["head"][0] + 18:t["head"][0] + 20])[0]
        if not upem:
            return None

        asc = desc = 0
        if "hhea" in t:
            o = t["hhea"][0]
            asc, desc = struct.unpack(">hh", data[o + 4:o + 8])

        typo_asc = typo_desc = None
        win_asc = win_desc = None
        fs_selection = None
        if "OS/2" in t:
            o, ln = t["OS/2"]
            if ln >= 64:
                fs_selection = struct.unpack(">H", data[o + 62:o + 64])[0]
            if ln >= 78:
                typo_asc, typo_desc = struct.unpack(">hh", data[o + 68:o + 72])
                win_asc, win_desc = struct.unpack(">HH", data[o + 74:o + 78])

        xavg = None
        if "OS/2" in t and t["OS/2"][1] >= 4:
            xavg = struct.unpack(">h", data[t["OS/2"][0] + 2:t["OS/2"][0] + 4])[0]

        nhm = None
        if "hhea" in t and t["hhea"][1] >= 36:
            nhm = struct.unpack(">H", data[t["hhea"][0] + 34:t["hhea"][0] + 36])[0]

        ref_advance = None
        try:
            ref_advance = round(advance_em(font_path, REF_TEXT), 6)
        except (KeyError, OSError, struct.error, ValueError):
            pass

        candidates = []
        hhea_ratio = typo_ratio = None
        if asc or desc:
            hhea_ratio = (asc - desc) / float(upem)
        if typo_asc is not None and typo_asc > 0 and typo_desc is not None \
                and typo_desc < 0:
            typo_ratio = (typo_asc - typo_desc) / float(upem)

        # Open Sans y otras traen un hhea inflado (asc/desc de caja de
        # seguridad) que no es la caja tipográfica real: Fusion quedaría más
        # chico. Si el binario pide USE_TYPO_METRICS o el hhea se aparta más
        # del 10 % del typo, gana OS/2-typo.
        prefer_typo = False
        if typo_ratio and hhea_ratio:
            use_typo = bool(fs_selection and (fs_selection & 0x80))
            gap = abs(hhea_ratio - typo_ratio) > 0.10 * max(typo_ratio, 1e-6)
            prefer_typo = use_typo or gap

        order = ((("OS/2-typo", typo_ratio), ("hhea", hhea_ratio))
                 if prefer_typo else
                 (("hhea", hhea_ratio), ("OS/2-typo", typo_ratio)))
        for table, ratio in order:
            if ratio:
                candidates.append((table, ratio))
        if win_asc is not None and (win_asc or win_desc):
            candidates.append(("OS/2-win", (win_asc + win_desc) / float(upem)))

        for table, ratio in candidates:
            if 0.8 <= ratio <= 1.6:
                if table == "hhea":
                    a, d = asc, desc
                elif table == "OS/2-typo":
                    a, d = typo_asc, typo_desc
                else:
                    a, d = win_asc, -win_desc
                return {
                    "size_scale": round(ratio, 6),
                    "units_per_em": upem,
                    "ascender": a,
                    "descender": d,
                    "table": table,
                    "xavg_char_width": xavg,
                    "number_of_h_metrics": nhm,
                    "ref_text": REF_TEXT,
                    "ref_advance_em": ref_advance,
                    "typo_ascender": typo_asc,
                    "typo_descender": typo_desc,
                    "win_ascent": win_asc,
                    "win_descent": win_desc,
                    "file": os.path.abspath(font_path),
                }
        return None
    except (OSError, struct.error, ValueError):
        return None


def _pango_advance_em(text, family, style=None):
    """Avance del texto en em según Pango, o None si Pango no está disponible."""
    try:
        import gi
        gi.require_version("Pango", "1.0")
        gi.require_version("PangoCairo", "1.0")
        from gi.repository import Pango, PangoCairo
        import cairo
    except (ImportError, ValueError):
        return None
    try:
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8)
        layout = PangoCairo.create_layout(cairo.Context(surface))
        layout.set_text(text, -1)
        desc = "%s %s 1000" % (family, style or "")
        layout.set_font_description(Pango.FontDescription(desc.strip()))
        width_px, _h = layout.get_pixel_size()
        return width_px * 72.0 / 96.0 / 1000.0
    except (AttributeError, RuntimeError, TypeError):
        return None


def _pango_width_px(text, family, style, px):
    """Ancho lógico de `text` según Pango a `px`, o None sin GI/cairo."""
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
    base = (style or "Regular").split(",")[0].strip().lower()
    fd.set_weight(_STYLE_WEIGHT.get(base, 400))
    if "italic" in (style or "").lower() or "oblique" in (style or "").lower():
        fd.set_style(Pango.Style.ITALIC)
    fd.set_absolute_size(px * Pango.SCALE)
    layout.set_font_description(fd)
    layout.set_text(text, -1)
    return layout.get_pixel_size()[0]


def _pango_tracking_curve(family, style, advance_em, base):
    """Curva de 5 puntos midiendo el rasterizado real de Pango por tamaño."""
    widths = {}
    for px in CALIBRATION_SIZES:
        w = _pango_width_px(REF_TEXT, family, style, px)
        if not w:
            return None
        widths[px] = float(w)
    mid = widths[85.0] / (advance_em * 85.0)
    if not mid:
        return None
    out = []
    for px in CALIBRATION_SIZES:
        r = widths[px] / (advance_em * px)
        t = base * r / mid
        out.append([px, round(min(max(t, TRACKING_FLOOR), 1.1), 4)])
    return out


def _fallback_curve(base):
    return [[px, round(min(max(base + off, TRACKING_FLOOR), 1.1), 4)]
            for px, off in _CURVE_OFFSETS]


def compute_auto_tracking(font_path, family=None, style=None):
    """CharacterSpacing estimado por estilo desde el binario de la fuente.

    Los estilos difieren: Montserrat Black necesita ~0,9768 y Roboto Regular
    ~0,967. La densidad horizontal sale de xAvgCharWidth/upem; si la fuente no
    la declara, del avance real de REF_TEXT en hmtx; y si no hay hmtx (o no se
    puede leer), de Pango. Devuelve None si no hay ninguna medida.
    """
    m = extract_opentype_metrics(font_path)
    if not m:
        return None
    upem = m["units_per_em"]
    adv = m.get("ref_advance_em")
    base = None
    xavg = m.get("xavg_char_width")
    if xavg and upem:
        base = _base_tracking(xavg / float(upem), _TRACK_XAVG)
    elif adv:
        base = _base_tracking(adv / len(REF_TEXT), _TRACK_ADV)
    elif family:
        r = resolve_family(family, style)
        if not (r and r.get("exact")):
            return None
        pango = _pango_advance_em(REF_TEXT, family, style)
        if pango:
            base = _base_tracking(pango / len(REF_TEXT), _TRACK_ADV)
    if base is None:
        return None
    if family and adv:
        r = resolve_family(family, style)
        if r and r.get("exact"):
            curve = _pango_tracking_curve(family, style, adv, base)
            if curve:
                return curve
    return _fallback_curve(base)


def _norm(name):
    return "".join(ch for ch in (name or "").lower() if ch.isalnum())


def _italic(name):
    """True si el nombre/estilo es itálico u oblicuo."""
    key = _style_key(name)
    return "italic" in key or "oblique" in key


def _name_matches(name, family, style=None):
    """True si `name` (archivo o familia legacy) corresponde a familia/estilo.

    Compara la forma canónica «familia + estilo» letra a letra, sin subcadenas:
    `Roboto` + `Thin` da `robotothin` y no coincide con
    `robotocondensedthin` (otra variante de ancho) ni con
    `notosanshebrewthin` (otra familia). Sin estilo se aceptan también los
    sufijos `Regular`/`Normal` (`Roboto-Regular.ttf`).
    """
    if not family:
        return False
    have = _norm(name)
    if not have:
        return False
    if style:
        want = _norm(" ".join([family] + words(style)))
    else:
        base = _norm(family)
        want = None
        if have == base or have in (base + "regular", base + "normal"):
            want = have
    if want is not None and have == want:
        return True
    if _italic(name) != _italic(style):
        return False
    # el ancho es parte de la identidad: 'Roboto' + 'Thin' no corresponde a
    # un archivo Condensed, aunque el resto del nombre sí coincida.
    if set(width_words(name)) != (set(width_words(family))
                                  | set(width_words(style))):
        return False
    # la familia debe estar completa dentro del nombre, sin sobrantes que no
    # sean de estilo (evita NotoSansHebrewThin para «Noto Sans»).
    rest = have[len(_norm(family)):] if have.startswith(_norm(family)) else None
    if rest is None:
        return False
    allowed = set(_norm(w) for w in words(style)) if style else set()
    allowed |= {"regular", "normal", "italic", "oblique"}
    if not rest:
        return not style
    # el resto puede venir concatenado (`condensedthin`): se acepta si cada
    # palabra reconocible está permitida y no queda nada desconocido
    unknown = rest
    for tok in sorted(allowed, key=len, reverse=True):
        if tok and tok in unknown:
            unknown = unknown.replace(tok, "", 1)
    return unknown == ""


def _search_font_dirs(family, style, dirs=None):
    """Busca el archivo por nombre en las carpetas de fuentes del usuario."""
    for root in dirs or FONT_DIRS:
        root = os.path.expanduser(root)
        if not os.path.isdir(root):
            continue
        for dirpath, _dirs, files in os.walk(root):
            for name in sorted(files):
                if not name.lower().endswith((".ttf", ".otf", ".ttc")):
                    continue
                stem = os.path.splitext(name)[0]
                if not _name_matches(stem, family, style):
                    continue
                return os.path.join(dirpath, name)
    return None


def resolve_font_file(family, style=None, dirs=None):
    """Archivo .ttf/.otf/.ttc instalado para familia/estilo, o None.

    Nunca devuelve el archivo de otra variante de ancho ni el sustituto de
    fontconfig para una familia distinta: sin archivo propio, None.
    """
    family, style = split_width(family, style)
    known, path = _index_lookup(family, style)
    if (known and path and os.path.isfile(path)
            and _name_matches(os.path.splitext(os.path.basename(path))[0],
                              family, style)):
        return path
    r = resolve_family(family, style)
    if r and r.get("file") and os.path.isfile(r["file"]) and r.get("exact"):
        stem = os.path.splitext(os.path.basename(r["file"]))[0]
        if _name_matches(stem, family, style):
            return r["file"]
    return _search_font_dirs(family, style, dirs)


def auto_metrics(family, style=None):
    """size_scale deducido del binario, persistido en la base del usuario.

    Se consulta sólo si la familia/estilo no tiene calibración (usuario o
    predefinida). Devuelve el dict de métricas o None.
    """
    if not family or os.environ.get("D2F_NO_AUTO_FONTS"):
        return None
    key = (family.casefold(), (style or "").casefold())
    if key in _AUTO_CACHE:
        return _AUTO_CACHE[key]
    path = resolve_font_file(family, style)
    if not path:
        return None
    if _norm(family) not in _norm(os.path.basename(path)):
        res = resolve_family(family, style) or {}
        if not (res.get("exact") and res.get("file") == path):
            # fontconfig devolvió un sustituto (p. ej. Noto por Open Sans):
            # sus métricas no son las de la fuente pedida
            _AUTO_CACHE[key] = None
            return None
    m = extract_opentype_metrics(path)
    if not m:
        return None
    m["family"], m["style"] = family, style
    tracking = compute_auto_tracking(path, family, style) or [[
        100.0, TRACKING_FALLBACK]]
    try:
        from . import fontdb
        fontdb.save(family, style or fontdb.ANY_STYLE, {
            "size_scale": m["size_scale"],
            "tracking": tracking,
            "tracking_version": 3,
            "source": AUTO_SOURCE,
            "units_per_em": m["units_per_em"],
            "ascender": m["ascender"],
            "descender": m["descender"],
            "table": m["table"],
            "calibrated_at": time.strftime("%Y-%m-%d"),
        })
    except (OSError, ValueError):
        pass
    _AUTO_CACHE[key] = m
    return m


FONTS_DEST = "~/.local/share/fonts"


def install_font_files(paths, dest=None):
    """Copia .ttf/.otf/.ttc a la carpeta de fuentes y refresca la caché.

    Devuelve la lista de destinos copiados. Los archivos que no son fuentes
    se ignoran. `fc-cache -f` se ejecuta a nivel usuario (sin sudo). Los
    archivos quedan con permisos públicos de lectura (0644) para que
    fontconfig y DaVinci Resolve los puedan abrir.
    """
    dest = os.path.expanduser(dest or FONTS_DEST)
    os.makedirs(dest, exist_ok=True)
    copied = []
    for src in paths or []:
        src = os.path.expanduser(str(src))
        if not src.lower().endswith((".ttf", ".otf", ".ttc")):
            continue
        if not os.path.isfile(src):
            continue
        target = os.path.join(dest, os.path.basename(src))
        if os.path.abspath(src) != os.path.abspath(target):
            shutil.copy2(src, target)
        try:
            os.chmod(target, 0o644)
        except OSError:
            pass
        copied.append(target)
    if copied:
        try:
            subprocess.run(["fc-cache", "-f", dest],
                           capture_output=True, text=True)
        except OSError:
            pass
        global _SYSTEM_INDEX, _SCAN_DONE
        _SYSTEM_INDEX = None
        _SCAN_DONE = False
        # reindexar ya: si no, ensure_system_scan() leería el JSON viejo
        try:
            scan_system_fonts(force=True)
        except Exception:
            pass
    return copied


# Copia opcional a /usr/share/fonts (pkexec pide contraseña gráfica).
# `cp` conserva el modo del origen, así que se fuerza lectura pública también
# allá: si no, fuentes con 0600 en ~/.local quedan ilegibles para Resolve.
GLOBAL_FONTS_CMD = ("cp -r \"$1\"/* /usr/share/fonts/ && "
                    "chmod -R a+rX /usr/share/fonts/ && "
                    "fc-cache -fv")


def install_fonts_global(dest=None, runner=None):
    """Copia las fuentes de `dest` a /usr/share/fonts vía pkexec.

    Devuelve la `CompletedProcess` o None si no se pudo lanzar (por ejemplo,
    pkexec ausente o contraseña cancelada).
    """
    dest = os.path.expanduser(dest or FONTS_DEST)
    run = runner or subprocess.run
    try:
        return run(["pkexec", "sh", "-c", GLOBAL_FONTS_CMD, "_", dest],
                   capture_output=True, text=True)
    except Exception:
        return None

FONT_EXTS = (".ttf", ".otf", ".ttc")
_NODESIGN_FONTS = "nodesign"


def _font_signature_ok(path):
    """Descarta archivos vacíos o que no son fuentes (cabecera SFNT/TTC)."""
    try:
        if os.path.getsize(path) < 12:
            return False
        with open(path, "rb") as f:
            head = f.read(4)
    except OSError:
        return False
    return head in (b"\x00\x01\x00\x00", b"OTTO", b"true", b"ttcf")


def find_font_files(root):
    """Busca recursivamente fuentes válidas (.ttf/.otf/.ttc) bajo `root`.

    Ignora archivos de 0 bytes, con cabecera desconocida (corruptos) y los que
    no tienen extensión de fuente. Devuelve rutas absolutas ordenadas.
    """
    root = os.path.expanduser(str(root or ""))
    if not os.path.isdir(root):
        return []
    found = []
    for base, _dirs, files in os.walk(root):
        for name in files:
            if not name.lower().endswith(FONT_EXTS):
                continue
            path = os.path.join(base, name)
            if _font_signature_ok(path):
                found.append(os.path.abspath(path))
    return sorted(found)


SYSTEM_FONTS_CMD = ("mkdir -p /usr/share/fonts/%s && "
                    "cp -r \"$1\"/* /usr/share/fonts/%s/ && "
                    "chmod -R a+rX /usr/share/fonts/%s && "
                    "fc-cache -fv") % ((_NODESIGN_FONTS,) * 3)


def install_fonts_system(src_dir, dest=None, runner=None):
    """Instala una carpeta de fuentes a nivel usuario y sistema.

    Copia a `~/.local/share/fonts/nodesign` (0644) y después lanza **un solo**
    `pkexec` que replica a `/usr/share/fonts/nodesign`, aplica `chmod -R a+rX`
    y corre `fc-cache -fv`. Devuelve `(copiadas, CompletedProcess|None)`.
    """
    dest = os.path.expanduser(dest or FONTS_DEST)
    local = os.path.join(dest, _NODESIGN_FONTS)
    copied = install_font_files(find_font_files(src_dir), local)
    if not copied:
        return [], None
    run = runner or subprocess.run
    try:
        proc = run(["pkexec", "sh", "-c", SYSTEM_FONTS_CMD, "_", local],
                   capture_output=True, text=True)
    except Exception:
        proc = None
    return copied, proc
