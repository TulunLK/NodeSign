"""Calibración tipográfica separada por orientación del frame.

El `Size` de TextPlus se mide contra el alto del frame: una fuente calibrada
en 1920×1080 no tiene por qué rendir igual en 1080×1920. Cada orientación
(horizontal/vertical/square) guarda su propio perfil y las entradas viejas se
migran a `horizontal` sin perder nada.
"""

import json
import os
import shutil
import tempfile
import unittest

from d2f import calib, comp, fontdb


def _man(w, h, *pairs, name="Frame"):
    layers = []
    for i, (fam, sty, px) in enumerate(pairs):
        layers.append({
            "name": "Texto %d" % (i + 1), "visible": True,
            "text": {"font_family": fam, "font_style": sty,
                     "font_size_px": px, "content": "AMANDA"},
        })
    return {"frame": {"width": w, "height": h, "name": name},
            "layers": layers}


def _legacy(family, style, scale, cs):
    return {"version": 2, "fonts": {family: {style: {
        "size_scale": scale, "tracking": [[85.0, cs]], "source": "manual",
        "calibrated_at": "2026-12-01"}}}}


class FontDbOrientationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d2f-ori-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.path = os.path.join(self.tmp, "fonts.json")
        self._old = os.environ.get("D2F_FONTS_JSON")
        os.environ["D2F_FONTS_JSON"] = self.path
        self.addCleanup(self._restore)
        fontdb.invalidate()

    def _restore(self):
        if self._old is None:
            os.environ.pop("D2F_FONTS_JSON", None)
        else:
            os.environ["D2F_FONTS_JSON"] = self._old
        fontdb.invalidate()

    def _write(self, data):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        fontdb.invalidate()

    def test_clasifica_la_orientacion(self):
        self.assertEqual(fontdb.get_orientation(1920, 1080), "horizontal")
        self.assertEqual(fontdb.get_orientation(3840, 2160), "horizontal")
        self.assertEqual(fontdb.get_orientation(1080, 1920), "vertical")
        self.assertEqual(fontdb.get_orientation(2160, 3840), "vertical")
        self.assertEqual(fontdb.get_orientation(1080, 1080), "square")

    def test_migra_lo_previo_a_horizontal(self):
        """Sin clave de orientación, la calibración vieja es horizontal."""
        self._write(_legacy("Inter", "Regular", 1.17, 0.98))
        ent = fontdb.lookup("Inter", "Regular", "horizontal")
        self.assertEqual(ent["size_scale"], 1.17)
        self.assertEqual(ent["tracking"], [[85.0, 0.98]])
        # y no se inventa un perfil vertical que nunca se midió
        self.assertEqual(fontdb.lookup("Inter", "Regular", "vertical"), {})
        with open(self.path, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["version"], 3)
        self.assertIn("horizontal", data["fonts"]["Inter"]["Regular"])

    def test_horizontal_vale_para_1080p_y_4k(self):
        self._write(_legacy("Inter", "Regular", 1.17, 0.98))
        for fw, fh in ((1920, 1080), (3840, 2160)):
            self.assertEqual(
                comp._text_size(100, fw, fh, "Inter", "Regular"),
                round(100 / (fh * 1.17), 6))
            self.assertEqual(
                comp.text_tracking(85, "Inter", "Regular"), 0.98)


class VerticalStatusTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d2f-ori-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.path = os.path.join(self.tmp, "fonts.json")
        self._old = os.environ.get("D2F_FONTS_JSON")
        os.environ["D2F_FONTS_JSON"] = self.path
        self.addCleanup(self._restore)
        fontdb.invalidate()

    def _restore(self):
        if self._old is None:
            os.environ.pop("D2F_FONTS_JSON", None)
        else:
            os.environ["D2F_FONTS_JSON"] = self._old
        fontdb.invalidate()

    def test_horizontal_no_calibra_el_vertical(self):
        calib.save_manual("Inter", "Regular", 1.17, 0.98, px=85,
                          fusion_size=0.08, frame_height=1080,
                          orientation="horizontal")
        h = calib.font_status(_man(1920, 1080, ("Inter", "Regular", 85)))
        v = calib.font_status(_man(1080, 1920, ("Inter", "Regular", 85)))
        self.assertTrue(h[0]["calibrated"])
        self.assertEqual(h[0]["orientation"], "horizontal")
        self.assertFalse(v[0]["calibrated"])
        self.assertEqual(v[0]["orientation"], "vertical")
        # el banner del frame vertical lo pide calibrar
        groups = calib.banner_groups([
            _man(1920, 1080, ("Inter", "Regular", 85), name="Historia"),
            _man(1080, 1920, ("Inter", "Regular", 85), name="Reel"),
        ])
        self.assertEqual(groups[0]["missing"], [])
        self.assertEqual([s["family"] for s in groups[1]["missing"]],
                         ["Inter"])
        self.assertEqual(groups[1]["orientation"], "vertical")

    def test_coexisten_horizontal_y_vertical(self):
        calib.save_manual("Inter", "Regular", 1.17, 0.98, px=85,
                          fusion_size=0.08, frame_height=1080,
                          orientation="horizontal")
        calib.save_row_values("Inter", "Regular", 85, 0.05, 0.96,
                              1920.0, 1080.0)
        hor = fontdb.lookup("Inter", "Regular", "horizontal")
        ver = fontdb.lookup("Inter", "Regular", "vertical")
        self.assertEqual(hor["size_scale"], 1.17)
        self.assertEqual(ver["size_scale"], round(85 / (1920 * 0.05), 4))
        self.assertEqual(ver["tracking"], [[85.0, 0.96]])
        self.assertTrue(calib.font_status(
            _man(1080, 1920, ("Inter", "Regular", 85)))[0]["calibrated"])


class DesignRowsOrientationTest(unittest.TestCase):
    def setUp(self):
        self._old = os.environ.get("D2F_FONTS_JSON")
        os.environ["D2F_FONTS_JSON"] = os.path.join(
            tempfile.mkdtemp(prefix="d2f-ori-"), "fonts.json")
        self.addCleanup(self._restore)
        fontdb.invalidate()

    def _restore(self):
        if self._old is None:
            os.environ.pop("D2F_FONTS_JSON", None)
        else:
            os.environ["D2F_FONTS_JSON"] = self._old
        fontdb.invalidate()

    def test_filas_llevan_su_orientacion_y_alto(self):
        rows = calib.design_rows(_man(1080, 1920, ("Inter", "Regular", 100)))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["orientation"], "vertical")
        self.assertEqual(rows[0]["frame_height"], 1920)
        # Size contra el alto real del frame vertical
        self.assertEqual(rows[0]["size"],
                         comp._text_size(100, 1080, 1920,
                                         "Inter", "Regular"))
        hor = calib.design_rows(_man(1920, 1080, ("Inter", "Regular", 100)))
        self.assertEqual(hor[0]["orientation"], "horizontal")
        self.assertNotEqual(rows[0]["size"], hor[0]["size"])


if __name__ == "__main__":
    unittest.main()
