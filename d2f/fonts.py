"""Métricas de fuentes sin dependencias: resuelve familia -> archivo y lee
unitsPerEm, capHeight y avances de los glifos de un texto.

Se usa para predecir el ancho que debería tener un texto en el diseño y
compararlo con lo que renderiza Fusion (ver d2f/calib.py).
"""
import os
import struct
import subprocess

_CACHE = {}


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
