"""Formas de Figma/Penpot/FigCraft como nodos nativos de Fusion (sin PNG)."""
import os
import sys
import tempfile
import re
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from d2f import model
from d2f.comp import generate_comp

FW, FH = 1920.0, 1080.0


def layer(name, kind, width, height, cx, cy, color="#0066FF@100%",
          corner=0.0, rotation=0.0, **shape):
    s = {"type": kind, "color": color, "corner_radius": corner,
         "opacity": 1.0}
    s.update(shape)
    return {
        "name": name, "z": 0, "opacity": 1.0,
        "width": width, "height": height,
        "center_x": cx, "center_y": cy, "rotation_deg": rotation,
        "figma_type": kind, "blend_mode": "normal",
        "shape": s,
    }


def manifest(*layers):
    return {
        "source": {"frame_name": "Slide"},
        "frame": {"width": FW, "height": FH},
        "layers": list(layers),
    }


def comp_text(man):
    with tempfile.TemporaryDirectory() as out:
        path = generate_comp(man, out, log=lambda *_a: None)
        with open(path, encoding="utf-8") as f:
            return f.read()


def vertices(kind, width, height, cx, cy, **shape):
    """Contorno calculado por el model (respaldo sin SVG)."""
    box = {"x": cx - width / 2.0, "y": cy - height / 2.0,
           "width": width, "height": height}
    s = {"type": "POLYGON", "sides": shape.pop("sides", model.DEFAULT_POLYGON_SIDES),
         "points": shape.pop("points", model.DEFAULT_POLYGON_SIDES),
         "inner_ratio": shape.pop("inner_ratio", model.DEFAULT_INNER_RATIO)}
    return model._shape_vertices(kind, {"rotation": shape.pop("rotation", 0)},
                                 box, FW, FH, s)


class ShapeDetectionTest(unittest.TestCase):
    """build_manifest: formas nativas, nunca PNG."""

    class FakeMCP:
        def __init__(self, frame, nodes):
            self.frame = frame
            self.nodes = {n["id"]: n for n in nodes}
            self.exports = []

        def call(self, cmd, **kw):
            if cmd == "open_file":
                return {}
            if cmd == "inspect_document":
                return {"images": 0}
            if cmd == "get_node":
                if kw.get("id") == self.frame["id"]:
                    return self.frame
                return self.nodes[kw["id"]]
            if cmd == "export":
                self.exports.append(kw)
                if kw.get("format") == "svg":
                    # sin SVG: el contorno cae al calculado por el modelo
                    raise RuntimeError("sin svg en el mock")
                with open(kw["path"], "wb") as f:
                    f.write(b"\x89PNG\r\n\x1a\n")
                return {}
            return {}

    def build(self, *nodes):
        frame = {"id": 1, "type": "FRAME", "name": "Slide",
                 "width": FW, "height": FH, "clip": False,
                 "absoluteBounds": {"x": 0, "y": 0, "width": FW, "height": FH},
                 "children": list(nodes)}
        mcp = self.FakeMCP(frame, nodes)
        out = tempfile.mkdtemp()
        man, _ = model.build_manifest(mcp, "d.figcraft",
                                      {"id": 1, "name": "Slide",
                                       "width": FW, "height": FH}, out)
        return man, mcp, out

    def node(self, nid, kind, width, height, cx, cy, **extra):
        base = {"id": nid, "type": kind, "name": kind.title(),
                "absoluteBounds": {"x": cx - width / 2.0,
                                   "y": cy - height / 2.0,
                                   "width": width, "height": height},
                "fills": [{"type": "solid", "color": {"r": 0.4, "g": 0.2,
                                                      "b": 0.8}, "opacity": 1}]}
        base.update(extra)
        return base

    def test_alias_de_formas_y_sin_png(self):
        man, mcp, _ = self.build(
            self.node(10, "CIRCLE", 200, 200, 300, 300),
            self.node(11, "ROUNDED_RECTANGLE", 300, 200, 900, 300,
                      cornerRadius=20),
            self.node(12, "TRIANGLE", 200, 180, 300, 800),
            self.node(13, "STAR", 200, 200, 900, 800, pointCount=5,
                      innerRadius=0.382),
        )
        kinds = [l["shape"]["type"] for l in man["layers"]]
        self.assertEqual(kinds, ["ELLIPSE", "RECTANGLE", "POLYGON", "STAR"])
        for l in man["layers"]:
            self.assertNotIn("png", l)
            self.assertNotIn("glass", l)
        self.assertFalse([e for e in mcp.exports
                          if e.get("format") == "png" and e.get("ids") != [1]])

    def test_estrella_calcula_vertices_y_respeta_ratio(self):
        man, _, _ = self.build(self.node(20, "STAR", 200, 200, 960, 540,
                                         pointCount=5, innerRadius=0.382))
        pts = man["layers"][0]["shape"]["vertices"]
        self.assertEqual(len(pts), 10)
        for x, y in pts:
            self.assertGreaterEqual(x, 0.0)
            self.assertLessEqual(x, 1.0)
            self.assertGreaterEqual(y, 0.0)
            self.assertLessEqual(y, 1.0)

    def test_trazo_se_extrae(self):
        man, _, _ = self.build(self.node(
            21, "RECTANGLE", 200, 100, 500, 500, strokeWeight=4,
            strokes=[{"type": "solid", "opacity": 1,
                      "color": {"r": 1, "g": 0, "b": 0}}]))
        stroke = man["layers"][0]["shape"]["stroke"]
        self.assertEqual(stroke["width"], 4.0)
        self.assertEqual(stroke["color"], "#FF0000@100%")


class NativeShapesCompTest(unittest.TestCase):
    """El .comp emite máscaras nativas con coordenadas y colores exactos."""

    def test_rectangulo_vertical(self):
        text = comp_text(manifest(layer("Barra", "RECTANGLE", 200, 600,
                                        400, 300, "#0066FF@100%")))
        self.assertIn("Barra = Background {", text)
        self.assertIn("BarraMask = RectangleMask {", text)
        self.assertIn("Width = Input { Value = %s, }" % round(200 / FW, 6), text)
        self.assertIn("Height = Input { Value = %s, }" % round(600 / FH, 6), text)
        self.assertIn("TopLeftRed = Input { Value = 0.0, }", text)
        self.assertIn("TopLeftGreen = Input { Value = 0.4, }", text)
        self.assertIn("TopLeftBlue = Input { Value = 1.0, }", text)
        self.assertNotIn("Loader", text)

    def test_cuadrado_redondeado(self):
        text = comp_text(manifest(layer("Tarjeta", "RECTANGLE", 300, 300,
                                        960, 540, corner=24.0)))
        self.assertIn("TarjetaMask = RectangleMask {", text)
        # CornerRadius se normaliza por el lado menor
        self.assertIn("CornerRadius = Input { Value = %s" % round(24 / 300, 4),
                      text)

    def test_elipse_y_circulo(self):
        text = comp_text(manifest(layer("Ovalo", "ELLIPSE", 400, 200, 500, 300),
                                  layer("Circulo", "CIRCLE", 200, 200, 900, 300)))
        self.assertIn("OvaloMask = EllipseMask {", text)
        self.assertIn("CirculoMask = EllipseMask {", text)
        self.assertNotIn("CornerRadius", text)

    def test_triangulo_polilinea(self):
        pts = vertices("POLYGON", 200, 180, 300, 800, sides=3)
        lay = layer("Tri", "POLYGON", 200, 180, 300, 800, sides=3)
        lay["shape"]["vertices"] = pts
        text = comp_text(manifest(lay))
        self.assertIn("Tri = Background {", text)
        self.assertIn("TriMask = PolylineMask {", text)
        self.assertIn("TriMaskPolyline = BezierSpline {", text)
        self.assertIn("Closed = true", text)
        self.assertNotIn("Loader", text)

    def test_estrella_de_cinco_puntas(self):
        pts = vertices("STAR", 200, 200, 900, 800, points=5, inner_ratio=0.382)
        lay = layer("Estrella", "STAR", 200, 200, 900, 800, points=5,
                    inner_ratio=0.382)
        lay["shape"]["vertices"] = pts
        text = comp_text(manifest(lay))
        self.assertIn("EstrellaMask = PolylineMask {", text)
        # 10 puntos = 5 puntas alternando radio exterior e interior
        self.assertEqual(text.count("LX = 0, LY = 0"), 10)

    def test_elipse_cuadrada_conserva_la_proporcion(self):
        """311x311: EllipseMask mide ambos diámetros contra el ancho del frame."""
        text = comp_text(manifest(layer("Circulo", "ELLIPSE", 311, 311,
                                        700, 400)))
        self.assertIn("EllipseMask", text)
        self.assertIn("Width = Input { Value = %s, }" % round(311 / FW, 6), text)
        self.assertIn("Height = Input { Value = %s, }" % round(311 / FW, 6), text)
        # espacio de máscara explícito: sin esto Fusion asume buffer cuadrado
        self.assertIn("MaskWidth = Input { Value = 1920, }", text)
        self.assertIn("MaskHeight = Input { Value = 1080, }", text)
        self.assertIn("PixelAspect = Input { Value = { 1, 1 }, }", text)
        self.assertEqual(len(re.findall(
            r"(?<!Mask)Width = Input \{ Value = 1920,", text)), 1)
        self.assertEqual(len(re.findall(
            r"(?<!Mask)Height = Input \{ Value = 1080,", text)), 1)
        # el Background debe usar la resolución explícita del frame
        self.assertIn("UseFrameFormatSettings = Input { Value = 0, }", text)

    def test_backgrounds_llevan_resolucion_del_frame(self):
        """Sin Width/Height explícitos Fusion crea el Background 1:1 y las
        máscaras normalizadas salen estiradas (círculo → óvalo vertical)."""
        lay = layer("Marco", "RECTANGLE", 311, 311, 500, 500, corner=10.0)
        lay["shape"]["stroke"] = {"color": "#FF0000@100%", "width": 4.0}
        text = comp_text(manifest(lay))
        # relleno + trazo = dos Background, ambos con la resolución del frame
        self.assertEqual(text.count("= Background {"), 2)
        self.assertEqual(len(re.findall(
            r"(?<!Mask)Width = Input \{ Value = %d," % FW, text)), 2)
        self.assertEqual(len(re.findall(
            r"(?<!Mask)Height = Input \{ Value = %d," % FH, text)), 2)
        self.assertEqual(
            text.count("UseFrameFormatSettings = Input { Value = 0, }"), 2)
        # la máscara del círculo conserva ambos ejes en píxeles
        self.assertIn("Width = Input { Value = %s, }" % round(311 / FW, 6),
                      text)
        self.assertIn("Height = Input { Value = %s, }" % round(311 / FH, 6),
                      text)

    def test_borde_emite_background_y_mascara_hueca(self):
        lay = layer("Marco", "RECTANGLE", 300, 200, 500, 500, corner=10.0)
        lay["shape"]["stroke"] = {"color": "#FF0000@100%", "width": 4.0}
        text = comp_text(manifest(lay))
        self.assertIn("MarcoStroke = Background {", text)
        self.assertIn("MarcoStrokeMask = RectangleMask {", text)
        self.assertIn("Solid = Input { Value = 0, }", text)
        self.assertIn("BorderWidth = Input { Value = %s, }"
                      % round(4 / FW, 6), text)
        self.assertIn("TopLeftRed = Input { Value = 1.0, }", text)

    def test_rotacion_invertida_para_fusion(self):
        text = comp_text(manifest(layer("Girada", "RECTANGLE", 100, 100,
                                        500, 500, rotation=30.0)))
        self.assertIn("Angle = Input { Value = -30.0, }", text)


if __name__ == "__main__":
    unittest.main()
