"""Selección de marcos a convertir: estado inicial y filtro de selección."""

import os
import shutil
import tempfile
import unittest

from d2f import calib, fontdb


def _text(i, fam, sty="Regular"):
    return {"name": "Texto %d" % i, "visible": True,
            "text": {"font_family": fam, "font_style": sty,
                     "font_size_px": 85, "content": "AMANDA"}}


def _man(name, *layers, w=1920, h=1080, fid="1"):
    return {"frame": {"width": w, "height": h, "name": name},
            "source": {"frame_id": fid, "frame_name": name},
            "layers": list(layers)}


def _shape(i):
    return {"name": "Forma %d" % i, "visible": True, "width": 300,
            "height": 300, "center_x": 500, "center_y": 500,
            "shape": {"type": "RECTANGLE", "color": "#D9D9D9@100%"}}


class FrameChoicesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d2f-frames-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self._old = os.environ.get("D2F_FONTS_JSON")
        os.environ["D2F_FONTS_JSON"] = os.path.join(self.tmp, "fonts.json")
        self.addCleanup(self._restore)
        fontdb.invalidate()

    def _restore(self):
        if self._old is None:
            os.environ.pop("D2F_FONTS_JSON", None)
        else:
            os.environ["D2F_FONTS_JSON"] = self._old
        fontdb.invalidate()

    def _doc(self):
        return [
            _man("Fuente 1", _text(1, "Inter"), fid="11"),
            _man("Fuente 2", _text(1, "Lato"), fid="22"),
            _man("Fuente 3", _shape(1), fid="33"),
        ]

    def test_estado_inicial_marcados_los_listos(self):
        calib.save_manual("Inter", "Regular", 1.17, 0.98, px=85,
                          frame_height=1080)
        rows = calib.frame_choices(self._doc())
        by = {r["name"]: r for r in rows}
        self.assertTrue(by["Fuente 1"]["ready"])
        self.assertTrue(by["Fuente 1"]["active"])
        self.assertFalse(by["Fuente 2"]["ready"])
        self.assertFalse(by["Fuente 2"]["active"])
        self.assertTrue(by["Fuente 3"]["ready"])
        self.assertTrue(by["Fuente 3"]["active"])
        self.assertEqual(by["Fuente 1"]["summary"], "1 texto(s)")
        self.assertEqual(by["Fuente 3"]["summary"], "1 forma(s)")
        self.assertEqual(by["Fuente 1"]["orientation"], "horizontal")

    def test_un_solo_marco_sin_calibrar_arranca_marcado(self):
        rows = calib.frame_choices([_man("Unico", _text(1, "Lato"),
                                         w=1080, h=1920)])
        self.assertEqual(len(rows), 1)
        self.assertFalse(rows[0]["ready"])
        self.assertTrue(rows[0]["active"])
        self.assertEqual(rows[0]["orientation"], "vertical")

    def test_solo_se_convierten_los_marcos_marcados(self):
        calib.save_manual("Inter", "Regular", 1.17, 0.98, px=85,
                          frame_height=1080)
        rows = calib.frame_choices(self._doc())
        keep, drop = calib.selection_plan(rows, ["Fuente 1", "Fuente 3"])
        self.assertEqual(keep, ["Fuente 1", "Fuente 3"])
        self.assertEqual(drop, ["Fuente 2"])
        # el usuario puede marcar a mano un frame sin calibrar
        keep, drop = calib.selection_plan(rows, ["Fuente 3"])
        self.assertEqual(keep, ["Fuente 3"])
        self.assertEqual(drop, ["Fuente 1", "Fuente 2"])

    def test_calibrar_actualiza_el_estado(self):
        doc = self._doc()
        before = {r["name"]: r for r in calib.frame_choices(doc)}
        self.assertFalse(before["Fuente 2"]["ready"])
        calib.save_manual("Lato", "Regular", 1.17, 0.98, px=85,
                          frame_height=1080)
        after = {r["name"]: r for r in calib.frame_choices(doc)}
        self.assertTrue(after["Fuente 2"]["ready"])


if __name__ == "__main__":
    unittest.main()
