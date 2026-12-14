"""Kit de calibración: modo «Solo estilos del diseño» vs «Familia completa»."""
import json
import os
import shutil
import tempfile
import unittest

from d2f import calib, fontdb, fonts


def _layer(name, fam, style, x, y, px):
    return {
        "name": name, "visible": True, "center_x": x, "center_y": y,
        "text": {"content": name, "font_family": fam, "font_style": style,
                 "font_size_px": px, "color": "#FFFFFF@100%"},
    }


def _manifest(w=1080, h=1920):
    return {
        "source": {"frame_name": "Vertical", "frame_id": "1"},
        "frame": {"width": w, "height": h, "x": 0, "y": 0},
        "layers": [_layer("Titulo", "Montserrat", "Thin", w / 2, h / 2, 80)],
    }


class FamilyKitTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d2f-famkit-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        old_f = os.environ.get("D2F_FONTS_JSON")
        old_s = os.environ.get("D2F_SYSTEM_FONTS_JSON")
        self.addCleanup(fontdb.invalidate)
        self.addCleanup(self._restore_env, old_f, old_s)
        self.addCleanup(self._restore_fonts)

        self.fonts_json = os.path.join(self.tmp, "fonts.json")
        os.environ["D2F_FONTS_JSON"] = self.fonts_json
        idx = os.path.join(self.tmp, "system_fonts.json")
        with open(idx, "w", encoding="utf-8") as f:
            json.dump({
                "version": fonts.INDEX_VERSION,
                "fonts": {
                    "Montserrat": {
                        "thin": "/x/Montserrat-Thin.ttf",
                        "light": "/x/Montserrat-Light.ttf",
                        "regular": "/x/Montserrat-Regular.ttf",
                        "bold": "/x/Montserrat-Bold.ttf",
                        "black": "/x/Montserrat-Black.ttf",
                    },
                },
            }, f)
        os.environ["D2F_SYSTEM_FONTS_JSON"] = idx
        self._old_sys = (fonts._SYSTEM_INDEX, fonts._SCAN_DONE)
        fonts._SYSTEM_INDEX = None
        fonts._SCAN_DONE = False
        fontdb.invalidate()

    def _restore_env(self, old_f, old_s):
        for key, val in (("D2F_FONTS_JSON", old_f),
                         ("D2F_SYSTEM_FONTS_JSON", old_s)):
            if val is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = val

    def _restore_fonts(self):
        fonts._SYSTEM_INDEX, fonts._SCAN_DONE = self._old_sys

    def test_solo_estilos_del_diseno(self):
        try:
            import cairo  # noqa: F401
            import gi
            gi.require_version("Pango", "1.0")
            gi.require_version("PangoCairo", "1.0")
        except Exception:
            self.skipTest("sin pycairo/pango")
        src = os.path.join(self.tmp, "ref.png")
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 64, 64)
        surf.write_to_png(src)
        man = _manifest(400, 200)
        comp = calib.write_overlay_kit(man, src, self.tmp,
                                       only=[("Montserrat", "Thin")])
        with open(comp, encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text.count("= TextPlus"), 1)
        self.assertIn('Style = Input { Value = "Thin" }', text)
        self.assertNotIn('Value = "Bold"', text)

    def test_familia_completa_expande_todos_los_estilos_instalados(self):
        try:
            import cairo  # noqa: F401
            import gi
            gi.require_version("Pango", "1.0")
            gi.require_version("PangoCairo", "1.0")
        except Exception:
            self.skipTest("sin pycairo/pango")
        man = _manifest(1080, 1920)
        pairs = calib.full_family_pairs(man)
        self.assertEqual([p[1] for p in pairs],
                         ["Thin", "Light", "Regular", "Bold", "Black"])
        self.assertTrue(all(p[0] == "Montserrat" for p in pairs))

        comp = calib.write_family_kit(man, self.tmp)
        kit = os.path.dirname(comp)
        png = os.path.join(kit, "Vertical.png")
        self.assertTrue(os.path.isfile(png))
        out = cairo.ImageSurface.create_from_png(png)
        self.assertEqual((out.get_width(), out.get_height()), (1080, 1920))
        with open(comp, encoding="utf-8") as f:
            text = f.read()
        self.assertIn('ActiveTool = "Referencia"', text)
        self.assertEqual(text.count("= TextPlus"), 5)
        for style in ("Thin", "Light", "Regular", "Bold", "Black"):
            self.assertIn('Style = Input { Value = "%s" }' % style, text)
        self.assertIn('Font = Input { Value = "Montserrat" }', text)
        self.assertIn("Montserrat Thin", text)

    def test_familia_completa_horizontal(self):
        try:
            import cairo  # noqa: F401
            import gi
            gi.require_version("Pango", "1.0")
            gi.require_version("PangoCairo", "1.0")
        except Exception:
            self.skipTest("sin pycairo/pango")
        man = _manifest(1920, 1080)
        comp = calib.write_family_kit(man, self.tmp)
        kit = os.path.dirname(comp)
        out = cairo.ImageSurface.create_from_png(os.path.join(kit, "Vertical.png"))
        self.assertEqual((out.get_width(), out.get_height()), (1920, 1080))

    def test_estilos_calibrados_se_excluyen_de_la_familia_completa(self):
        fontdb.save("Montserrat", "Bold", {
            "size_scale": 1.2, "tracking": [[85.0, 0.97]],
            "source": "measured-pair", "calibrated_at": "2026-12-14",
        }, orientation=fontdb.get_orientation(1080, 1920))
        fontdb.invalidate()
        pairs = calib.full_family_pairs(_manifest(1080, 1920))
        self.assertNotIn("Bold", [p[1] for p in pairs])
        self.assertIn("Thin", [p[1] for p in pairs])

    def test_sin_pendientes_no_exporta(self):
        man = _manifest(1080, 1920)
        man["layers"] = []
        self.assertEqual(calib.export_family_kit_frames([man], self.tmp), [])
        self.assertFalse(os.path.isdir(os.path.join(self.tmp, "Kit Calibracion")))


if __name__ == "__main__":
    unittest.main()
