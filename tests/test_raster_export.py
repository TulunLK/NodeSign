"""Capas raster y de vidrio: se exportan a `capas/` y llegan al comp."""
import base64
import os
import shutil
import tempfile
import unittest

from d2f.comp import _im, generate_comp
from d2f.model import build_manifest

# PNG 1x1 válido (transparente): ImageMagick lo puede componer.
PNG_1PX = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8"
    "z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


def _node(nid, name, kind, x=100, y=100, w=400, h=300, **kw):
    node = {
        "id": nid, "name": name, "type": kind,
        "absoluteBounds": {"x": x, "y": y, "width": w, "height": h},
        "width": w, "height": h, "opacity": 1, "visible": True,
    }
    node.update(kw)
    return node


FRAME = {
    "id": 7, "name": "Frame raster", "type": "FRAME",
    "width": 1920, "height": 1080, "clip": True,
    "absoluteBounds": {"x": 0, "y": 0, "width": 1920, "height": 1080},
    "fills": [{"type": "solid", "color": "#000000", "visible": True}],
}


class FakeMCP:
    """MCP mínimo: registra los exports y escribe un PNG real."""

    def __init__(self, frame, children):
        self.frame = frame
        self.children = children
        self.nodes = {c["id"]: c for c in children}
        self.exports = []
        self.properties = []

    def call(self, tool, **kw):
        if tool == "open_file":
            return {}
        if tool == "inspect_document":
            return {"images": 1}
        if tool == "get_node":
            if kw["id"] == self.frame["id"]:
                return dict(self.frame, children=self.children)
            return self.nodes[kw["id"]]
        if tool == "set_properties":
            self.properties.append(kw)
            return {}
        if tool == "undo":
            return {}
        if tool == "export":
            self.exports.append(kw)
            if kw.get("format") == "png":
                with open(kw["path"], "wb") as f:
                    f.write(PNG_1PX)
            return {}
        raise AssertionError("llamada inesperada: %s" % tool)


RASTER = _node(11, "gradiente", "RECTANGLE",
               fills=[{"type": "gradient", "visible": True}])
GLASS = _node(12, "vidrio", "ELLIPSE", x=800, y=200, w=300, h=300,
              cornerRadius=20,
              fills=[{"type": "solid", "color": "#FFFFFF",
                      "opacity": 0.3, "visible": True}],
              effects=[{"type": "backgroundBlur", "radius": 8,
                        "visible": True}])


class RasterExportTest(unittest.TestCase):
    def _manifest(self, *children):
        fake = FakeMCP(FRAME, list(children))
        tmp = tempfile.mkdtemp(prefix="d2f-raster-")
        self.addCleanup(shutil.rmtree, tmp, True)
        man, _warn = build_manifest(fake, "/tmp/x.figcraft", FRAME, tmp)
        return fake, man, tmp

    def test_capa_raster_invoca_export_layer(self):
        fake, man, tmp = self._manifest(RASTER)
        lay = man["layers"][0]
        self.assertTrue(lay.get("png"), "el manifest no guardó la referencia PNG")
        self.assertTrue(os.path.isfile(os.path.join(tmp, lay["png"])))
        ids = [kw["ids"] for kw in fake.exports]
        self.assertIn([11], ids)

    def test_capa_vidrio_exporta_png_y_mascara(self):
        fake, man, tmp = self._manifest(GLASS)
        lay = man["layers"][0]
        self.assertIn("glass", lay)
        self.assertTrue(lay["glass"]["mask"].endswith("_mask.png"))
        self.assertTrue(os.path.isfile(os.path.join(tmp, lay["glass"]["mask"])))
        self.assertTrue(os.path.isfile(os.path.join(tmp, lay["png"])))
        paths = [kw["path"] for kw in fake.exports if kw["ids"] == [12]]
        self.assertEqual(len(paths), 2)
        self.assertTrue(any(p.endswith("_mask.png") for p in paths))

    def test_capa_de_texto_no_exporta_png(self):
        texto = _node(13, "titulo", "TEXT",
                      characters="HOLA", fontFamily="Roboto",
                      fontStyle="Regular", fontSize=64,
                      fills=[{"type": "solid", "color": "#FFFFFF",
                              "visible": True}])
        fake, man, _tmp = self._manifest(texto)
        self.assertNotIn("png", man["layers"][0])
        self.assertNotIn([13], [kw["ids"] for kw in fake.exports])

    @unittest.skipUnless(_im(), "ImageMagick no está instalado")
    def test_comp_conserva_la_capa_raster(self):
        _fake, man, tmp = self._manifest(RASTER)
        comp = generate_comp(man, tmp, log=lambda *_a: None)
        with open(comp, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("= Loader", text)
        self.assertIn("gradiente", text)
        exr = os.path.join(tmp, "fusion", "01_gradiente.exr")
        self.assertTrue(os.path.isfile(exr))

    def test_comp_genera_la_cadena_de_vidrio(self):
        _fake, man, tmp = self._manifest(GLASS)
        comp = generate_comp(man, tmp, log=lambda *_a: None)
        with open(comp, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("PipeRouter", text)
        self.assertIn("vidrioBackdrop", text)
        self.assertIn("= EllipseMask", text)


if __name__ == "__main__":
    unittest.main()
