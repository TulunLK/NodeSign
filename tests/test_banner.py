"""Banner de fuentes por frame y recorte de capas fuera del frame."""
import os
import tempfile
import unittest

from d2f.calib import banner_groups, banner_text, font_status, source_label
from d2f.model import build_manifest


def _text(nid, name, x, y, w, h, family="Roboto Condensed",
          style="Thin", characters="AMANDA CARTER", visible=True):
    return {
        "id": nid, "name": name, "type": "TEXT",
        "characters": characters,
        "fontFamily": family, "fontStyle": style, "fontSize": 105,
        "visible": visible,
        "absoluteBounds": {"x": x, "y": y, "width": w, "height": h},
        "fills": [{"type": "solid", "color": "#FFFFFF", "visible": True}],
    }


class FakeMCP:
    """MCP mínimo: sólo los métodos que usa `build_manifest`."""

    def __init__(self, frame, children):
        self.frame = frame
        self.nodes = {c["id"]: c for c in children}
        self.children = children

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
                f.write(b"png")
            return {}
        raise AssertionError("llamada inesperada: %s" % tool)


FRAME = {
    "id": 49, "name": "Fuente 2 - Condensed", "type": "FRAME",
    "width": 1920, "height": 1080, "clip": True,
    "absoluteBounds": {"x": 2259, "y": 382, "width": 1920, "height": 1080},
    "fills": [{"type": "solid", "color": "#000000", "visible": True}],
}


class BuildManifestClipTest(unittest.TestCase):
    def _manifest(self, clip=True, **kw):
        frame = dict(FRAME, clip=clip)
        children = [
            _text(60, "dentro", 2400, 500, 500, 100),
            _text(68, "huérfana", 4328, -370, 685, 100, family="Roboto",
                  style="Thin"),
            _text(70, "oculta", 2500, 700, 400, 100,
                  family="Roboto", style="Thin", visible=False),
        ]
        fake = FakeMCP(frame, children)
        tmp = tempfile.mkdtemp(prefix="d2f-banner-")
        self.addCleanup(lambda: __import__("shutil").rmtree(tmp, True))
        man, _warn = build_manifest(fake, "/tmp/x.figcraft", frame, tmp)
        return man

    def test_capa_fuera_del_frame_recortado_no_entra(self):
        man = self._manifest()
        self.assertEqual([l["name"] for l in man["layers"]], ["dentro"])

    def test_capa_fuera_del_frame_sin_clip_se_conserva(self):
        man = self._manifest(clip=False)
        self.assertIn("huérfana", [l["name"] for l in man["layers"]])

    def test_capa_oculta_no_entra(self):
        man = self._manifest()
        self.assertNotIn("oculta", [l["name"] for l in man["layers"]])

    def test_diagnostico_no_reporta_fuentes_de_la_huerfana(self):
        man = self._manifest()
        fams = {s["family"] for s in font_status(man)}
        self.assertEqual(fams, {"Roboto Condensed"})
        txt = banner_text(banner_groups([man]))
        self.assertNotIn("Roboto Thin", txt)

    def test_z_sin_huecos_y_texto_sin_raster(self):
        man = self._manifest()
        self.assertEqual([l["z"] for l in man["layers"]], [0])
        # el texto se reconstruye como TextPlus: no exporta PNG
        self.assertNotIn("png", man["layers"][0])


class BannerTextTest(unittest.TestCase):
    def _group(self, installed):
        return {
            "name": "Fuente 2 - Condensed",
            "missing": [{"family": "Roboto Condensed", "style": "Thin",
                         "calibrated": False, "installed": installed}],
            "calibrated": [{"family": "Inter", "style": "Regular",
                            "calibrated": True, "installed": True}],
        }

    def test_agrega_sufijo_cuando_no_esta_instalada(self):
        txt = banner_text([self._group(False)])
        self.assertIn("Roboto Condensed Thin (no instalada en el sistema)", txt)
        self.assertIn("✓ Ya calibrados: Inter Regular", txt)

    def test_no_agrega_sufijo_cuando_esta_instalada(self):
        txt = banner_text([self._group(True)])
        self.assertIn("Roboto Condensed Thin", txt)
        self.assertNotIn("no instalada", txt)

    def test_source_label_version_larga(self):
        s = {"family": "Roboto Condensed", "style": "Thin", "installed": False}
        self.assertTrue(source_label(s).endswith("(no instalada en el sistema)"))
        self.assertIn("para verla en Fusion", source_label(s, short=False))


if __name__ == "__main__":
    unittest.main()
