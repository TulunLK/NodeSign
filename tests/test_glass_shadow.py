"""Vidrio con sombra paralela de FigCraft 0.20: offset en lista.

FigCraft 0.20 entrega `dropShadow.offset` como `[x, y]` (antes era un dict).
`shadow_block` hacía `off.get("x")` y la conversión moría con
`AttributeError: 'list' object has no attribute 'get'`.
"""
import base64
import os
import shutil
import tempfile
import unittest
from unittest import mock

from d2f import calib
from d2f import cli as CL
from d2f.comp import generate_comp
from d2f.model import build_manifest

PNG_1PX = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8"
    "z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")

FRAME = {
    "id": 70, "name": "Fuente 2", "type": "FRAME",
    "width": 1080, "height": 1920, "clip": True,
    "absoluteBounds": {"x": 0, "y": 0, "width": 1080, "height": 1920},
    "fills": [{"type": "solid", "color": "#101010", "visible": True}],
}

ELLIPSE = {
    "id": 71, "name": "Ellipse", "type": "ELLIPSE",
    "absoluteBounds": {"x": 300, "y": 600, "width": 405, "height": 405},
    "width": 405, "height": 405, "opacity": 1, "visible": True,
    "fills": [{"type": "solid", "color": "#FFFFFF", "opacity": 0.0}],
    "strokes": None,
    "effects": [
        {"type": "glass", "visible": True, "depth": 100.0, "dispersion": 0.5,
         "frost": 0.0, "lightAngle": -45.0, "lightIntensity": 0.8,
         "refraction": 0.8, "splay": 0.28},
        {"type": "dropShadow", "visible": True, "offset": [4.0, 4.0],
         "radius": 4.0, "spread": 25.0, "showBehind": False,
         "blend": "normal",
         "color": {"r": 0.0, "g": 0.0, "b": 0.0, "a": 1.0}},
    ],
}


FONDO = {
    "id": 72, "name": "Fondo", "type": "RECTANGLE",
    "absoluteBounds": {"x": 0, "y": 0, "width": 1080, "height": 1920},
    "width": 1080, "height": 1920, "opacity": 1, "visible": True,
    "fills": [{"type": "solid", "color": "#203040", "visible": True}],
    "strokes": None, "effects": [],
}

class FakeMCP:
    """MCP mínimo con la forma real de FigCraft 0.20."""

    def __init__(self, frame, children):
        self.frame = frame
        self.children = children
        self.nodes = {c["id"]: c for c in children}
        self.exports = []

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False

    def call(self, tool, **kw):
        if tool in ("open_file", "undo"):
            return {}
        if tool == "inspect_document":
            return {"images": 1}
        if tool == "get_node":
            if kw["id"] == self.frame["id"]:
                return dict(self.frame, children=self.children)
            return self.nodes[kw["id"]]
        if tool == "set_properties":
            return {}
        if tool == "export":
            self.exports.append(kw)
            if kw.get("format") == "png":
                with open(kw["path"], "wb") as f:
                    f.write(PNG_1PX)
            return {}
        raise AssertionError("llamada inesperada: %s" % tool)


class GlassShadowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d2f-glass-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.fake = FakeMCP(FRAME, [ELLIPSE])

    def _manifest(self):
        man, _warn = build_manifest(self.fake, "/tmp/x.figcraft", FRAME,
                                    self.tmp)
        return man

    def test_manifest_guarda_vidrio_y_sombra(self):
        lay = self._manifest()["layers"][0]
        self.assertIn("glass", lay)
        self.assertTrue(lay["glass"]["mask"].endswith("_mask.png"))
        self.assertTrue(os.path.isfile(os.path.join(self.tmp,
                                                    lay["glass"]["mask"])))
        self.assertIn([4.0, 4.0],
                      [e.get("offset") for e in lay["effects"]
                       if isinstance(e, dict)])

    def test_comp_emite_vidrio_y_sombra(self):
        man = self._manifest()
        comp = generate_comp(man, self.tmp, log=lambda *_a: None)
        with open(comp, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("= PipeRouter", text)
        self.assertIn("EllipseLens = EllipseMask", text)
        # lente inset de la receta (SoftEdge + borde negativo)
        self.assertIn("Instance_EllipseLens = EllipseMask", text)
        self.assertIn('SourceOp = "EllipseLens",', text)
        self.assertIn("SoftEdge = Input { Value = 0.0079 },", text)
        self.assertIn("BorderWidth = Input { Value = -0.015", text)
        self.assertIn("= Displace", text)
        # anillo especular instanciado de la lente (se mueve con ella)
        self.assertIn("EllipseRimRing = EllipseMask", text)
        self.assertIn("Solid = Input { Value = 0 },", text)
        # sombra directa sobre la salida de la capa, sin relleno blanco
        self.assertNotIn("ApplyMaskInverted", text)
        self.assertNotIn("ShadowSrc", text)
        self.assertIn("EllipseShadow = ofx.com.blackmagicdesign.resolvefx."
                      "DropShadow", text)
        self.assertIn('Source = Input { SourceOp = "Ellipse", '
                      'Source = "Output" },', text)
        # [4, 4] -> 45 grados y distancia 5.6569 / 1080
        self.assertIn("shadowAngle = Input { Value = 45.0 },", text)
        self.assertIn("ShadowDistance = Input { Value = 0.005238 },", text)

    def test_backdrop_se_conecta_a_la_capa_de_abajo(self):
        fake = FakeMCP(FRAME, [FONDO, ELLIPSE])
        man, _warn = build_manifest(fake, "/tmp/x.figcraft", FRAME, self.tmp)
        comp = generate_comp(man, self.tmp, log=lambda *_a: None)
        with open(comp, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("Fondo = Background", text)
        i = text.index("EllipseBackdrop = PipeRouter")
        block = text[i:i + 300]
        self.assertIn('Input = Input { SourceOp = "Fondo", '
                      'Source = "Output" }', block)

    def test_convert_completo_sin_attributeerror(self):
        frame = {"id": 70, "name": "Fuente 2",
                 "width": 1080.0, "height": 1920.0}
        with mock.patch("d2f.cli.normalize",
                        return_value=("/tmp/x.figcraft", "")), \
                mock.patch("d2f.cli.info", return_value={}), \
                mock.patch("d2f.cli.frames_of", return_value=[frame]), \
                mock.patch("d2f.cli.pick_frame", return_value=frame), \
                mock.patch("d2f.cli.MCP",
                           return_value=FakeMCP(FRAME, [ELLIPSE])):
            res = CL.convert("x.figcraft", out=self.tmp, make_kit=False,
                             log=lambda *_a: None)
        self.assertTrue(res["ok"])
        self.assertEqual(res["glass_layers"], 1)
        self.assertTrue(os.path.isfile(res["comp"]))
        with open(res["comp"], encoding="utf-8") as f:
            self.assertIn("EllipseShadow", f.read())

    def test_resumen_del_diseno_cuenta_el_vidrio(self):
        texto = calib.design_summary_text([self._manifest()])
        self.assertIn("1 vidrio", texto)

    def test_parametros_de_vidrio_llegan_al_comp(self):
        man = self._manifest()
        g = man["layers"][0]["glass"]
        self.assertAlmostEqual(g["refraction"], 0.8)
        self.assertAlmostEqual(g["splay"], 0.28)
        self.assertAlmostEqual(g["depth"], 100.0)
        comp = generate_comp(man, self.tmp, log=lambda *_a: None)
        with open(comp, encoding="utf-8") as f:
            text = f.read()
        # depth 100 y refraction 0.8 = receta histórica
        self.assertIn("Offset = Input { Value = -0.78 },", text)
        # refraction 0.8 -> 0.7, el valor de la receta verificada
        self.assertIn("RefractionStrength = Input { Value = 0.7 },", text)
        self.assertIn("Spread = Input { Value = 0.84 },", text)
        # frost 0 => sin nodo Blur (el vidrio es refracción)
        self.assertNotIn("XBlurSize", text)

    def test_parametros_del_usuario_luz_y_apertura(self):
        nodo = dict(ELLIPSE)
        nodo["effects"] = [dict(ELLIPSE["effects"][0], lightAngle=45.0,
                                lightIntensity=0.6, refraction=0.8, depth=100,
                                dispersion=0.5, frost=0.0, splay=0.26)]
        fake = FakeMCP(FRAME, [nodo])
        man, _w = build_manifest(fake, "/tmp/x.figcraft", FRAME, self.tmp)
        comp = generate_comp(man, self.tmp, log=lambda *_a: None)
        with open(comp, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("Spread = Input { Value = 0.78 },", text)
        self.assertIn("TopLeftAlpha = Input { Value = 0.375 },", text)
        # el anillo es instancia de la lente: hereda Center en vivo
        self.assertIn("EllipseRimRing = EllipseMask", text)
        self.assertIn("SoftEdge = Input { Value = 0.005 },", text)
        self.assertIn("BorderWidth = Input { Value = 0.003 },", text)

    def test_listas_anidadas_en_effects_y_fills_no_revientan(self):
        nodo = dict(ELLIPSE)
        nodo["effects"] = [["basura"], dict(ELLIPSE["effects"][0]),
                           [{"type": "glass"}]]
        nodo["fills"] = [["basura"],
                         {"type": "solid", "color": "#FFFFFF", "opacity": 0.0}]
        fake = FakeMCP(FRAME, [nodo])
        man, _w = build_manifest(fake, "/tmp/x.figcraft", FRAME, self.tmp)
        self.assertIn("glass", man["layers"][0])
        comp = generate_comp(man, self.tmp, log=lambda *_a: None)
        with open(comp, encoding="utf-8") as f:
            self.assertIn("= PipeRouter", f.read())

    def test_convert_selected_entrega_frames_al_resumen(self):
        frame = {"id": 70, "name": "Fuente 2",
                 "width": 1080.0, "height": 1920.0}
        with mock.patch("d2f.cli.normalize",
                        return_value=("/tmp/x.figcraft", "")), \
                mock.patch("d2f.cli.info", return_value={}), \
                mock.patch("d2f.cli.frames_of", return_value=[frame]), \
                mock.patch("d2f.cli.pick_frame", return_value=frame), \
                mock.patch("d2f.cli.MCP",
                           return_value=FakeMCP(FRAME, [ELLIPSE])):
            res = CL.convert_selected("x.figcraft", frames=["Fuente 2"],
                                      out=self.tmp, make_kit=False,
                                      log=lambda *_a: None)
        self.assertTrue(res["ok"])
        # misma lectura que hace desktop_ui._conversion_summary
        nombres = [((fr.get("frame") or {}).get("name")) for fr in res["frames"]]
        self.assertEqual(nombres, ["Fuente 2"])


if __name__ == "__main__":
    unittest.main()
