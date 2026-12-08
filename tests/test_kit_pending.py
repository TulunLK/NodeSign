"""Banner y kit de calibración sólo para los frames que requieren acción.

Un documento con `Fuente 1` calibrada, `Fuente 2` sin textos y `Fuente 3` con
fuentes sin calibrar no debe llenar el banner con frames vacíos ni crear
carpetas de kit para frames que no tienen nada pendiente.
"""

import os
import shutil
import tempfile
import unittest

from d2f import calib, fontdb


def _man(w, h, name, fid, *pairs):
    layers = []
    for i, (fam, sty) in enumerate(pairs):
        layers.append({
            "name": "Texto %d" % (i + 1), "visible": True,
            "text": {"font_family": fam, "font_style": sty,
                     "font_size_px": 85, "content": "AMANDA"},
        })
    return {"frame": {"width": w, "height": h, "name": name},
            "source": {"frame_id": fid, "frame_name": name},
            "layers": layers}


class PendingFramesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d2f-pending-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self._old = os.environ.get("D2F_FONTS_JSON")
        os.environ["D2F_FONTS_JSON"] = os.path.join(self.tmp, "fonts.json")
        self.addCleanup(self._restore)
        fontdb.invalidate()
        # Frame 1: Inter calibrada en horizontal
        calib.save_manual("Inter", "Regular", 1.17, 0.98, px=85,
                          fusion_size=0.08, frame_height=1080,
                          orientation="horizontal")
        self.h = _man(1920, 1080, "Fuente 1", "11", ("Inter", "Regular"))
        # Frame 2: sólo formas, sin capas de texto
        self.formas = _man(1920, 1080, "Fuente 2", "22")
        self.formas["layers"] = [{
            "name": "Rectangulo", "visible": True, "width": 300,
            "height": 300, "center_x": 500, "center_y": 500,
            "shape": {"type": "RECTANGLE", "color": "#D9D9D9@100%"},
        }]
        # Frame 3: fuente sin calibrar, en vertical
        self.v = _man(1080, 1920, "Fuente 3", "33", ("Lato", "Regular"))

    def _restore(self):
        if self._old is None:
            os.environ.pop("D2F_FONTS_JSON", None)
        else:
            os.environ["D2F_FONTS_JSON"] = self._old
        fontdb.invalidate()

    def _run(self, *_args):
        args = list(_args)
        sub = args[args.index("--out") + 1]
        with open(os.path.join(sub, "frame.png"), "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n")

    def _write(self, man, png, folder):
        name = (man.get("source") or {}).get("frame_name") or "frame"
        dest = os.path.join(folder, "Kit Calibracion",
                            calib.safe_frame_name(name))
        os.makedirs(dest, exist_ok=True)
        comp = os.path.join(dest, "calibracion_%s.comp" %
                            calib.safe_frame_name(name))
        with open(comp, "w", encoding="utf-8") as f:
            f.write("comp")
        return comp

    def test_banner_solo_frames_con_pendientes(self):
        groups = calib.banner_groups([self.h, self.formas, self.v])
        shown = calib.action_groups(groups)
        self.assertEqual([g["name"] for g in shown], ["Fuente 3"])
        text = calib.banner_text(shown)
        self.assertIn("Frame: Fuente 3", text)
        self.assertIn("(1080×1920 — vertical)", text)
        self.assertNotIn("Fuente 1", text)
        self.assertNotIn("Fuente 2", text)

    def test_frame_sin_textos_no_requiere_accion(self):
        self.assertFalse(calib.frame_needs_calibration(self.formas))
        self.assertFalse(calib.frame_needs_calibration(self.h))
        self.assertTrue(calib.frame_needs_calibration(self.v))

    def test_kit_solo_exporta_el_frame_pendiente(self):
        folder = os.path.join(self.tmp, "salida")
        os.makedirs(folder, exist_ok=True)
        tmp = os.path.join(self.tmp, "t")
        os.makedirs(tmp, exist_ok=True)
        comps = calib.export_kit_frames(
            "diseño.figcraft", [self.h, self.formas, self.v],
            folder, tmp, run=self._run, write=self._write)
        self.assertEqual(len(comps), 1)
        self.assertEqual(os.path.basename(os.path.dirname(comps[0])),
                         "Fuente 3")
        kit = os.path.join(folder, "Kit Calibracion")
        self.assertTrue(os.path.isdir(os.path.join(kit, "Fuente 3")))
        self.assertFalse(os.path.exists(os.path.join(kit, "Fuente 1")))
        self.assertFalse(os.path.exists(os.path.join(kit, "Fuente 2")))

    def test_sin_pendientes_no_crea_carpetas(self):
        calib.save_manual("Lato", "Regular", 1.2, 0.97, px=85,
                          fusion_size=0.05, frame_height=1920,
                          orientation="vertical")
        folder = os.path.join(self.tmp, "salida2")
        os.makedirs(folder, exist_ok=True)
        tmp = os.path.join(self.tmp, "t2")
        os.makedirs(tmp, exist_ok=True)
        comps = calib.export_kit_frames(
            "diseño.figcraft", [self.h, self.formas, self.v],
            folder, tmp, run=self._run, write=self._write)
        self.assertEqual(comps, [])
        self.assertFalse(os.path.exists(
            os.path.join(folder, "Kit Calibracion")))


if __name__ == "__main__":
    unittest.main()
