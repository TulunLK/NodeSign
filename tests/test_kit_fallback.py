"""Resguardo del kit: nunca un `.comp` sin `TextPlus`.

Si un frame ya tiene todas sus fuentes calibradas, el kit incluye igualmente
todos sus textos (para verificación/recalibración) y lo avisa en el resumen.
"""

import os
import shutil
import tempfile
import unittest

from d2f import calib, fontdb


def _layer(name, fam, style, px=85.0):
    return {"name": name, "center_x": 400.0, "center_y": 300.0,
            "rotation_deg": 0, "z": 0, "opacity": 1,
            "width": 200.0, "height": 40.0, "figma_type": "TEXT",
            "blend_mode": "normal", "png_rect": {},
            "text": {"content": name, "font_family": fam,
                     "font_style": style, "font_size_px": px,
                     "color": "#FFFFFF@100%"}}


def _manifest(name, pairs):
    return {"source": {"frame_name": name, "frame_id": "0:1"},
            "frame": {"width": 1920.0, "height": 1080.0},
            "layers": [_layer("T%d" % i, fam, style)
                       for i, (fam, style) in enumerate(pairs)]}


class KitFallbackTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d2f-kitfb-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self._old = os.environ.get("D2F_FONTS_JSON")
        os.environ["D2F_FONTS_JSON"] = os.path.join(self.tmp, "fonts.json")
        fontdb.invalidate()
        self.addCleanup(self._restore)

    def _restore(self):
        if self._old is None:
            os.environ.pop("D2F_FONTS_JSON", None)
        else:
            os.environ["D2F_FONTS_JSON"] = self._old
        fontdb.invalidate()

    def _calibrate_all(self, pairs):
        for fam, style in pairs:
            fontdb.save(fam, style, {"size_scale": 1.1, "tracking": [[85.0, 0.97]],
                                     "source": "measured-pair",
                                     "calibrated_at": "2026-12-06"})

    def _png(self):
        png = os.path.join(self.tmp, "ref.png")
        with open(png, "wb") as f:
            f.write(b"png")
        return png

    def test_comp_con_todos_los_textos_si_todo_esta_calibrado(self):
        pairs = [("Roboto Condensed", "Thin"), ("Roboto Condensed", "Light")]
        m = _manifest("Kit Demo", pairs)
        self._calibrate_all(pairs)
        with tempfile.TemporaryDirectory() as d:
            comp = calib.write_overlay_kit(m, self._png(), d)
            with open(comp, encoding="utf-8") as f:
                text = f.read()
        self.assertEqual(text.count("= TextPlus"), 2)
        self.assertIn('Style = Input { Value = "Thin" }', text)
        self.assertIn('Style = Input { Value = "Light" }', text)

    def test_only_vacio_tambien_incluye_todos(self):
        m = _manifest("Kit Demo", [("Roboto Condensed", "Thin")])
        with tempfile.TemporaryDirectory() as d:
            comp = calib.write_overlay_kit(m, self._png(), d, only=[])
            with open(comp, encoding="utf-8") as f:
                text = f.read()
        self.assertEqual(text.count("= TextPlus"), 1)
        self.assertIn("Roboto Condensed", text)

    def test_manifest_crudo_de_figma_casa_con_pares_canonicos(self):
        # El manifest trae "Roboto" + "Condensed Thin" (como Figma) y las
        # fuentes pendientes vienen canonicalizadas ("Roboto Condensed" +
        # "Thin"): antes no coincidía ningún par y el kit salía con 0 textos.
        m = _manifest("Fuente 2 - Condensed",
                      [("Roboto", "Condensed Thin"),
                       ("Roboto", "Condensed Light")])
        with tempfile.TemporaryDirectory() as d:
            comp = calib.write_overlay_kit(
                m, self._png(), d, only=[("Roboto Condensed", "Thin")])
            with open(comp, encoding="utf-8") as f:
                text = f.read()
            comp2 = calib.write_overlay_kit(m, self._png(), d)
            with open(comp2, encoding="utf-8") as f:
                text2 = f.read()
        # un pendiente canónico casa con su capa cruda: nunca 0 nodos
        self.assertEqual(text.count("= TextPlus"), 1)
        self.assertNotIn('"Condensed Thin"', text)
        self.assertNotIn('"Condensed Light"', text)
        self.assertIn('Font = Input { Value = "Roboto Condensed" }', text)
        self.assertIn('Style = Input { Value = "Thin" }', text)
        # sin `only`, los dos estilos sin calibrar salen canónicos
        self.assertEqual(text2.count("= TextPlus"), 2)

    def test_aviso_por_frame_sin_fuentes_pendientes(self):
        pairs = [("Roboto Condensed", "Thin")]
        self._calibrate_all(pairs)
        designs = [_manifest("TodoCal", pairs),
                   _manifest("Pendiente", [("Lato", "Condensed Bold")])]
        tmp = os.path.join(self.tmp, "frame")
        os.makedirs(tmp, exist_ok=True)

        def fake_run(*args):
            out = args[args.index("--out") + 1]
            with open(os.path.join(out, "x.png"), "wb") as f:
                f.write(b"png")

        notes = []
        comps = calib.export_kit_frames("/d/f.figcraft", designs, tmp, tmp,
                                       run=fake_run, notes=notes)
        self.assertEqual(len(comps), 2)
        self.assertEqual(len(notes), 1)
        self.assertEqual(
            notes[0],
            "Todas las fuentes de TodoCal ya estaban calibradas; se "
            "incluyeron todas para verificación/recalibración")

    def test_frame_sin_textos_no_avisa(self):
        m = _manifest("SinTexto", [])
        self.assertIsNone(calib.kit_note(m))


if __name__ == "__main__":
    unittest.main()
