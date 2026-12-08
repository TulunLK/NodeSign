"""Cualquier relación de aspecto: 16:9, 9:16, 1:1 y tamaños a medida."""
import json
import re
import os
import tempfile
import unittest

# sin base aislada, el cálculo automático de métricas escribiría en la
# calibración real del usuario
os.environ.setdefault("D2F_FONTS_JSON",
                      os.path.join(tempfile.gettempdir(),
                                   "d2f-aspect-sin-calibracion.json"))

from d2f import model
from d2f.comp import _text_size, generate_comp


class FakeMCP:
    """MCP mínimo para `build_manifest` con un frame de tamaño arbitrario."""

    def __init__(self, frame, children):
        self.frame = frame
        self.children = children
        self.nodes = {c["id"]: c for c in children}

    def call(self, tool, **kw):
        if tool == "open_file":
            return {}
        if tool == "inspect_document":
            return {"images": 1}
        if tool == "get_node":
            if kw["id"] == self.frame["id"]:
                return dict(self.frame, children=self.children)
            return self.nodes[kw["id"]]
        if tool == "export":
            with open(kw["path"], "wb") as f:
                f.write(b"\x89PNG\r\n\x1a\n")
            return {}
        raise AssertionError("llamada inesperada: %s" % tool)


def frame_node(nid, width, height, name="Frame"):
    return {"id": nid, "type": "FRAME", "name": name,
            "width": width, "height": height, "clip": True,
            "absoluteBounds": {"x": 0, "y": 0,
                               "width": width, "height": height},
            "fills": [{"type": "solid", "color": "#000000", "visible": True}]}


def text_node(nid, px, family="Inter", style="Regular", content="HOLA"):
    return {"id": nid, "name": "Texto", "type": "TEXT", "visible": True,
            "characters": content, "fontFamily": family,
            "fontStyle": style, "fontSize": px,
            "absoluteBounds": {"x": 100, "y": 100, "width": 600,
                               "height": px},
            "fills": [{"type": "solid", "color": "#FFFFFF", "visible": True}]}


def shape_node(nid, kind, width, height, name=None):
    return {"id": nid, "type": kind, "name": name or kind.title(),
            "visible": True,
            "absoluteBounds": {"x": 100, "y": 100,
                               "width": width, "height": height},
            "fills": [{"type": "solid",
                       "color": {"r": 0.4, "g": 0.2, "b": 0.8},
                       "opacity": 1}]}


def build(width, height, *children, nid=1):
    frame = frame_node(nid, width, height)
    mcp = FakeMCP(frame, list(children))
    out = tempfile.mkdtemp()
    man, _warnings = model.build_manifest(
        mcp, "d.figcraft",
        {"id": nid, "name": "Frame", "width": width, "height": height},
        out)
    return man, out


def comp_text(man):
    with tempfile.TemporaryDirectory() as out:
        path = generate_comp(man, out, log=lambda *_a: None)
        with open(path, encoding="utf-8") as f:
            return f.read()


def generators(text):
    """Bloques `X = Background {` / `X = TextPlus {` del comp."""
    return re.findall(r"\t\t\w+ = (?:Background|TextPlus) \{\n(.*?)\n\t\t\},",
                      text, re.S)


def has_input(text, key, value):
    """Acepta los dos formatos del generador (`0.5, },` y `0.5 },`)."""
    pat = r"%s\s*=\s*Input\s*\{\s*Value\s*=\s*%s(?![0-9])" % (
        re.escape(key), re.escape(str(value)))
    return re.search(pat, text) is not None


class VerticalTextTest(unittest.TestCase):
    """TextPlus.Size se mide contra el alto real del frame."""

    def test_size_usa_el_alto_del_frame(self):
        man, _ = build(1080, 1920, text_node(10, 100))
        text = comp_text(man)
        vertical = _text_size(100, 1080, 1920, "Inter", "Regular")
        horizontal = _text_size(100, 1920, 1080, "Inter", "Regular")
        self.assertTrue(has_input(text, "Size", vertical))
        self.assertFalse(has_input(text, "Size", horizontal))
        self.assertLess(vertical, horizontal)

    def test_textplus_declara_la_resolucion_vertical(self):
        man, _ = build(1080, 1920, text_node(10, 60))
        text = comp_text(man)
        textplus = text.split("= TextPlus {", 1)[1].split("\n\t\t},", 1)[0]
        self.assertTrue(has_input(textplus, "Width", 1080))
        self.assertTrue(has_input(textplus, "Height", 1920))
        self.assertTrue(has_input(textplus, "UseFrameFormatSettings", 0))


class VerticalShapesTest(unittest.TestCase):
    """Máscaras en 1080x1920 sin hardcode de 1920/1080."""

    def test_cuadrado_de_300_conserva_proporcion(self):
        man, _ = build(1080, 1920, shape_node(10, "RECTANGLE", 300, 300))
        text = comp_text(man)
        mask = text.split("= RectangleMask {", 1)[1].split("\n\t\t},", 1)[0]
        self.assertTrue(has_input(mask, "Width", 0.277778))   # 300/1080
        self.assertTrue(has_input(mask, "Height", 0.15625))   # 300/1920
        bg = text.split("= Background {", 1)[1].split("\n\t\t},", 1)[0]
        self.assertTrue(has_input(bg, "Width", 1080))
        self.assertTrue(has_input(bg, "Height", 1920))
        self.assertTrue(has_input(bg, "UseFrameFormatSettings", 0))

    def test_circulo_mide_ambos_ejes_contra_el_ancho(self):
        man, _ = build(1080, 1920, shape_node(11, "CIRCLE", 300, 300))
        text = comp_text(man)
        mask = text.split("= EllipseMask {", 1)[1].split("\n\t\t},", 1)[0]
        self.assertTrue(has_input(mask, "Width", 0.277778))
        self.assertTrue(has_input(mask, "Height", 0.277778))
        self.assertTrue(has_input(mask, "MaskWidth", 1080))
        self.assertTrue(has_input(mask, "MaskHeight", 1920))

    def test_todos_los_generadores_emiten_uff_cero(self):
        man, _ = build(1080, 1920, text_node(10, 60),
                       shape_node(11, "RECTANGLE", 300, 300, name="Caja"))
        text = comp_text(man)
        blocks = generators(text)
        self.assertEqual(len(blocks), 2)
        for block in blocks:
            self.assertTrue(has_input(block, "UseFrameFormatSettings", 0),
                            block)
            self.assertTrue(has_input(block, "Width", 1080), block)
            self.assertTrue(has_input(block, "Height", 1920), block)


class MultiFrameAspectTest(unittest.TestCase):
    """Cada frame exporta su comp con su propia resolución."""

    def test_un_comp_por_orientacion(self):
        horiz, _ = build(1920, 1080,
                         shape_node(10, "RECTANGLE", 300, 300), nid=1)
        vert, _ = build(1080, 1920,
                        shape_node(10, "RECTANGLE", 300, 300), nid=2)
        th, tv = comp_text(horiz), comp_text(vert)
        self.assertTrue(has_input(th, "Width", 1920))
        self.assertTrue(has_input(th, "Height", 1080))
        self.assertTrue(has_input(th, "Width", 0.15625))    # 300/1920
        self.assertTrue(has_input(th, "Height", 0.277778))  # 300/1080
        self.assertTrue(has_input(tv, "Width", 1080))
        self.assertTrue(has_input(tv, "Height", 1920))
        self.assertTrue(has_input(tv, "Width", 0.277778))   # 300/1080
        self.assertTrue(has_input(tv, "Height", 0.15625))   # 300/1920
        self.assertEqual(horiz["frame"]["width"], 1920.0)
        self.assertEqual(horiz["frame"]["height"], 1080.0)
        self.assertEqual(vert["frame"]["width"], 1080.0)
        self.assertEqual(vert["frame"]["height"], 1920.0)


class CalibrationFrameTest(unittest.TestCase):
    """El comp de calibración también respeta el formato real."""

    def test_write_calibration_vertical(self):
        from d2f import calib
        with tempfile.TemporaryDirectory() as out:
            comps = calib.write_calibration(
                [("Inter", "Regular")], out, frame_w=1080, frame_h=1920)
            with open(comps[0][0], encoding="utf-8") as f:
                text = f.read()
            with open(comps[0][1], encoding="utf-8") as f:
                meta = json.load(f)
        self.assertTrue(has_input(text, "Width", 1080))
        self.assertTrue(has_input(text, "Height", 1920))
        self.assertTrue(has_input(text, "UseFrameFormatSettings", 0))
        self.assertEqual(meta["frame"], [1080, 1920])
        # las filas usan el alto real: 10 px / 1920
        self.assertTrue(has_input(text, "Size", 0.005208))


if __name__ == "__main__":
    unittest.main()
