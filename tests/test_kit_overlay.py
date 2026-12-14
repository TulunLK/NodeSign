"""Kit de calibración: PNG comparativo con los textos pendientes encima."""
import os
import shutil
import tempfile
import unittest

from d2f import calib


def _read(path):
    with open(path, "rb") as f:
        return f.read()


def _layer(name, fam, style, x, y, px, color="#000000@100%"):
    return {
        "name": name, "visible": True, "center_x": x, "center_y": y,
        "text": {"content": name, "font_family": fam, "font_style": style,
                 "font_size_px": px, "color": color},
    }


class OverlayPngTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d2f-overlay-")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def _make_manifest(self):
        return {
            "source": {"frame_name": "Demo", "frame_id": "1"},
            "frame": {"width": 400, "height": 200, "x": 0, "y": 0},
            "layers": [
                _layer("Titulo", "SinCal", "Regular", 200, 100, 40),
                _layer("Omitido", "Otra", "Regular", 200, 160, 20),
            ],
        }

    def test_comparacion_tiene_los_textos_pendientes_encima(self):
        try:
            import cairo
        except Exception:
            self.skipTest("sin pycairo")
        src = os.path.join(self.tmp, "ref.png")
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 400, 200)
        cr = cairo.Context(surf)
        cr.set_source_rgb(1, 1, 1)
        cr.paint()
        surf.write_to_png(src)

        man = self._make_manifest()
        comp = calib.write_overlay_kit(man, src, self.tmp,
                                       only=[("SinCal", "Regular")])
        kit = os.path.dirname(comp)
        cmp_png = os.path.join(kit, "Demo_comparacion.png")
        self.assertTrue(os.path.isfile(cmp_png))
        self.assertTrue(os.path.isfile(os.path.join(kit, "Demo.png")))
        # la referencia original no se tocó; la comparación tiene tinta
        self.assertEqual(_read(src), _read(os.path.join(kit, "Demo.png")))
        out = cairo.ImageSurface.create_from_png(cmp_png)
        data = bytes(out.get_data())
        self.assertTrue(any(b != 0xff for b in data),
                        "la comparación quedó en blanco")
        # el texto omitido (fuente ya calibrada) no se dibuja: comparar con
        # la misma llamada incluyendo ambos pares da una imagen distinta
        comp2 = calib.write_overlay_kit(
            man, src, os.path.join(self.tmp, "todo"),
            only=[("SinCal", "Regular"), ("Otra", "Regular")])
        cmp2 = os.path.join(os.path.dirname(comp2), "Demo_comparacion.png")
        self.assertNotEqual(_read(cmp_png), _read(cmp2))

    def test_png_invalido_no_rompe_el_kit(self):
        src = os.path.join(self.tmp, "mala.png")
        with open(src, "wb") as f:
            f.write(b"no es un png")
        comp = calib.write_overlay_kit(
            self._make_manifest(), src, self.tmp,
            only=[("SinCal", "Regular")])
        self.assertTrue(os.path.isfile(comp))
        self.assertFalse(os.path.isfile(os.path.join(
            os.path.dirname(comp), "Demo_comparacion.png")))


if __name__ == "__main__":
    unittest.main()
