"""Geometría SVG -> polilíneas normalizadas (sin dependencias).

Convierte el atributo `d` de un `<path>` (o de un `polygon`/`polyline`) en
subcaminos de puntos. Las curvas se aplanan: para una máscara de Fusion los
segmentos rectos son indistinguibles a resolución de video y evitan depender de
la sintaxis de handles (LeftX/RightX) de las polilíneas nativas.

Coordenadas: las del SVG (y hacia abajo). `to_comp()` las pasa a coordenadas
normalizadas de Fusion (0..1, y hacia arriba) usando la caja de la capa.
"""
import math
import re

TOKEN = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|-?\d*\.?\d+(?:[eE][-+]?\d+)?")

CURVE_STEPS = 24  # segmentos por curva Bézier


def _tokens(d):
    return TOKEN.findall(d or "")


def parse_transform(s):
    """'matrix(a b c d e f)' / translate / scale / rotate / skewX -> matriz 2x3."""
    m = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]
    if not s:
        return m
    for name, args in re.findall(r"([a-zA-Z]+)\s*\(([^)]*)\)", s):
        a = [float(v) for v in re.split(r"[\s,]+", args.strip()) if v]
        if not a:
            continue
        if name == "matrix" and len(a) == 6:
            t = a
        elif name == "translate":
            t = [1, 0, 0, 1, a[0], a[1] if len(a) > 1 else 0.0]
        elif name == "scale":
            sx = a[0]
            sy = a[1] if len(a) > 1 else a[0]
            t = [sx, 0, 0, sy, 0, 0]
        elif name == "rotate":
            ang = math.radians(a[0])
            c, s_ = math.cos(ang), math.sin(ang)
            t = [c, s_, -s_, c, 0, 0]
            if len(a) == 3:  # rotate(a cx cy)
                cx, cy = a[1], a[2]
                t = _mul([1, 0, 0, 1, cx, cy], _mul(t, [1, 0, 0, 1, -cx, -cy]))
        elif name == "skewX":
            t = [1, 0, math.tan(math.radians(a[0])), 1, 0, 0]
        elif name == "skewY":
            t = [1, math.tan(math.radians(a[0])), 0, 1, 0, 0]
        else:
            continue
        m = _mul(m, t)
    return m


def _mul(m, n):
    """m seguida de n (n se aplica después)."""
    a, b, c, d, e, f = m
    a2, b2, c2, d2, e2, f2 = n
    return [a * a2 + c * b2, b * a2 + d * b2,
            a * c2 + c * d2, b * c2 + d * d2,
            a * e2 + c * f2 + e, b * e2 + d * f2 + f]


def apply(m, p):
    x, y = p
    return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])


def _bezier(p0, p1, p2, p3, steps=CURVE_STEPS):
    out = []
    for i in range(1, steps + 1):
        t = i / float(steps)
        u = 1 - t
        out.append((u * u * u * p0[0] + 3 * u * u * t * p1[0]
                    + 3 * u * t * t * p2[0] + t * t * t * p3[0],
                    u * u * u * p0[1] + 3 * u * u * t * p1[1]
                    + 3 * u * t * t * p2[1] + t * t * t * p3[1]))
    return out


def _quad(p0, p1, p2, steps=CURVE_STEPS):
    out = []
    for i in range(1, steps + 1):
        t = i / float(steps)
        u = 1 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


def _arc(p0, rx, ry, phi, large, sweep, p1, steps=CURVE_STEPS):
    """Arco SVG (endpoint) -> puntos, según la implementación de referencia."""
    x1, y1 = p0
    x2, y2 = p1
    if rx == 0 or ry == 0:
        return [p1]
    rx, ry = abs(rx), abs(ry)
    cp, sp = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    dx, dy = (x1 - x2) / 2.0, (y1 - y2) / 2.0
    x1p, y1p = cp * dx + sp * dy, -sp * dx + cp * dy
    lam = (x1p ** 2) / (rx ** 2) + (y1p ** 2) / (ry ** 2)
    if lam > 1:
        s = math.sqrt(lam)
        rx, ry = rx * s, ry * s
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    coef = math.sqrt(max(0.0, num / den)) if den else 0.0
    if large == sweep:
        coef = -coef
    cxp, cyp = coef * rx * y1p / ry, -coef * ry * x1p / rx
    cx = cp * cxp - sp * cyp + (x1 + x2) / 2.0
    cy = sp * cxp + cp * cyp + (y1 + y2) / 2.0
    ang = lambda ux, uy, vx, vy: math.degrees(
        math.atan2(ux * vy - uy * vx, ux * vx + uy * vy))
    th1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dth = ang((x1p - cxp) / rx, (y1p - cyp) / ry,
              (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not sweep and dth > 0:
        dth -= 360
    elif sweep and dth < 0:
        dth += 360
    out = []
    for i in range(1, steps + 1):
        th = math.radians(th1 + dth * i / float(steps))
        out.append((cx + rx * math.cos(th) * cp - ry * math.sin(th) * sp,
                    cy + rx * math.cos(th) * sp + ry * math.sin(th) * cp))
    return out


def parse_path(d):
    """Lista de subcaminos: [{'points': [(x, y)...], 'closed': bool}]."""
    tk = _tokens(d)
    i = 0
    cur, start = (0.0, 0.0), (0.0, 0.0)
    prev_ctrl = None
    paths, pts, closed = [], [], False

    def flush():
        nonlocal pts, closed
        if len(pts) > 1:
            paths.append({"points": pts, "closed": closed})
        pts, closed = [], False

    cmd = None
    while i < len(tk):
        t = tk[i]
        if re.match(r"[A-Za-z]", t):
            cmd = t
            i += 1
        elif cmd is None:
            break
        rel = cmd.islower()
        c = cmd.upper()

        def nums(n):
            nonlocal i
            vals = [float(tk[i + k]) for k in range(n)]
            i += n
            return vals

        if c == "Z":
            if pts:
                closed = True
                flush()
            cur = start
            prev_ctrl = None
            cmd = None
            continue

        if c == "M":
            x, y = nums(2)
            if rel:
                x, y = cur[0] + x, cur[1] + y
            flush()
            cur = start = (x, y)
            pts = [cur]
            prev_ctrl = None
            cmd = "l" if rel else "L"
            continue

        if c == "L":
            x, y = nums(2)
            if rel:
                x, y = cur[0] + x, cur[1] + y
            cur = (x, y)
            pts.append(cur)
            prev_ctrl = None
        elif c == "H":
            x = nums(1)[0]
            x = cur[0] + x if rel else x
            cur = (x, cur[1])
            pts.append(cur)
            prev_ctrl = None
        elif c == "V":
            y = nums(1)[0]
            y = cur[1] + y if rel else y
            cur = (cur[0], y)
            pts.append(cur)
            prev_ctrl = None
        elif c in ("C", "S"):
            if c == "C":
                x1, y1, x2, y2, x, y = nums(6)
            else:
                x2, y2, x, y = nums(4)
                x1, y1 = (2 * cur[0] - prev_ctrl[0], 2 * cur[1] - prev_ctrl[1]) \
                    if prev_ctrl else cur
            if rel:
                x1, y1 = x1 + cur[0], y1 + cur[1]
                x2, y2 = x2 + cur[0], y2 + cur[1]
                x, y = x + cur[0], y + cur[1]
            pts.extend(_bezier(cur, (x1, y1), (x2, y2), (x, y)))
            prev_ctrl = (x2, y2)
            cur = (x, y)
        elif c in ("Q", "T"):
            if c == "Q":
                x1, y1, x, y = nums(4)
            else:
                x, y = nums(2)
                x1, y1 = (2 * cur[0] - prev_ctrl[0], 2 * cur[1] - prev_ctrl[1]) \
                    if prev_ctrl else cur
            if rel:
                x1, y1 = x1 + cur[0], y1 + cur[1]
                x, y = x + cur[0], y + cur[1]
            pts.extend(_quad(cur, (x1, y1), (x, y)))
            prev_ctrl = (x1, y1)
            cur = (x, y)
        elif c == "A":
            rx, ry, phi, large, sweep, x, y = nums(7)
            if rel:
                x, y = x + cur[0], y + cur[1]
            pts.extend(_arc(cur, rx, ry, phi, int(large), int(sweep), (x, y)))
            cur = (x, y)
            prev_ctrl = None
        else:
            i += 1
            continue
    flush()
    return paths


def _num_attr(tag, key):
    m = re.search(r'\b%s\s*=\s*"([^"]*)"' % key, tag)
    return m.group(1) if m else None


def _points_attr(s):
    vals = [float(v) for v in re.split(r"[\s,]+", s.strip()) if v]
    return list(zip(vals[::2], vals[1::2]))


def svg_geometry(text):
    """Subcaminos de un SVG exportado por capa: {'paths': [...], 'viewbox': (w, h)}."""
    vb = re.search(r'viewBox\s*=\s*"([^"]*)"', text)
    if vb:
        nums = [float(v) for v in re.split(r"[\s,]+", vb.group(1).strip()) if v]
        w, h = nums[2], nums[3]
    else:
        w = float(_num_attr(text, "width") or 0)
        h = float(_num_attr(text, "height") or 0)
    paths = []
    for m in re.finditer(r"<(path|polygon|polyline)\b([^>]*)>", text):
        kind, attrs = m.group(1), m.group(2)
        tf = parse_transform(_num_attr(attrs, "transform") or "")
        fill = _num_attr(attrs, "fill") or "#000000"
        fill = fill if fill.startswith("#") else "#000000"
        if kind == "path":
            subs = parse_path(_num_attr(attrs, "d") or "")
        else:
            pts = _points_attr(_num_attr(attrs, "points") or "")
            subs = [{"points": pts, "closed": kind == "polygon"}] if pts else []
        for s in subs:
            s["points"] = [apply(tf, p) for p in s["points"]]
            s["fill"] = fill
            paths.append(s)
    return {"paths": paths, "viewbox": (w, h)}


def to_comp(points, box, fw, fh):
    """Puntos del SVG de la capa -> coordenadas normalizadas de Fusion (y arriba)."""
    x0, y0, w, h = box
    return [((x0 + p[0]) / fw, 1.0 - (y0 + p[1]) / fh) for p in points]


def simplify(points, tol=0.0005):
    """Quita puntos casi colineales (tolerancia en unidades normalizadas)."""
    if len(points) <= 2:
        return list(points)
    out = [points[0]]
    for i in range(1, len(points) - 1):
        a, b, c = out[-1], points[i], points[i + 1]
        ab = (b[0] - a[0], b[1] - a[1])
        bc = (c[0] - b[0], c[1] - b[1])
        cross = abs(ab[0] * bc[1] - ab[1] * bc[0])
        ln = math.hypot(*bc) or 1.0
        if cross / ln > tol:
            out.append(b)
    out.append(points[-1])
    return out
