"""Resumen «Diseño analizado» por frame y filtro de conversión multi-frame.

El documento de prueba tiene un frame con textos calibrados, uno de puras
formas y uno con una fuente sin calibrar: el resumen debe desglosar los tres y
la conversión debe exportar los dos primeros y omitir el tercero.
"""

import os
import shutil
import tempfile
import unittest
from unittest import mock

from d2f import calib, cli, fontdb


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


class DesignSummaryTest(unittest.TestCase):
    def _doc(self):
        textos1 = [_text(i, "Inter") for i in range(18)]
        formas = [_shape(i) for i in range(6)]
        textos3 = [_text(i, "Lato") for i in range(18)]
        return [_man("Fuente 1", *textos1, fid="11"),
                _man("Fuente 2", *formas, fid="22"),
                _man("Fuente 3", *textos3, fid="33")]

    def test_desglose_por_frame_con_totales(self):
        text = calib.design_summary_text(self._doc())
        self.assertTrue(text.startswith(
            "Diseño analizado (6 forma(s), 36 texto(s), 2 fuente(s)): "),
            text)
        self.assertIn("Fuente 1: 18 texto(s)", text)
        self.assertIn("Fuente 2: 6 forma(s)", text)
        self.assertIn("Fuente 3: 18 texto(s)", text)
        self.assertEqual(text.count(" · "), 2)

    def test_frame_vacio_dice_cero_capas(self):
        text = calib.design_summary_text([_man("Fuente 4")])
        self.assertIn("Fuente 4: 0 capas", text)

    def test_categorias_solo_si_suman(self):
        man = _man("Fuente 5",
                   _text(1, "Inter"),
                   _shape(1),
                   {"name": "Foto", "visible": True, "png": "capas/01.png"},
                   {"name": "Vidrio", "visible": True, "glass": {"radius": 8},
                    "png": "capas/02.png"})
        text = calib.design_summary_text([man])
        self.assertIn("1 forma(s), 1 texto(s), 1 imagen(es), 1 vidrio", text)
        # una capa oculta no cuenta
        man["layers"].append(dict(_text(9, "Lato"), visible=False))
        self.assertNotIn("Lato", calib.design_summary_text([man]))


class ConversionPlanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d2f-plan-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self._old = os.environ.get("D2F_FONTS_JSON")
        os.environ["D2F_FONTS_JSON"] = os.path.join(self.tmp, "fonts.json")
        self.addCleanup(self._restore)
        fontdb.invalidate()
        calib.save_manual("Inter", "Regular", 1.17, 0.98, px=85,
                          fusion_size=0.08, frame_height=1080,
                          orientation="horizontal")
        self.doc = [
            _man("Fuente 1", *[_text(i, "Inter") for i in range(18)], fid="11"),
            _man("Fuente 2", *[_shape(i) for i in range(6)], fid="22"),
            _man("Fuente 3", *[_text(i, "Lato") for i in range(18)], fid="33"),
        ]

    def _restore(self):
        if self._old is None:
            os.environ.pop("D2F_FONTS_JSON", None)
        else:
            os.environ["D2F_FONTS_JSON"] = self._old
        fontdb.invalidate()

    def test_plan_marca_listos_y_omitidos(self):
        plan = calib.conversion_plan(self.doc)
        self.assertEqual(plan["ready"], ["Fuente 1", "Fuente 2"])
        self.assertEqual(plan["skipped"], ["Fuente 3"])

    def test_conversion_exporta_listos_y_reporta_omitidos(self):
        plan = calib.conversion_plan(self.doc)
        calls = []

        def fake_convert(src, frame=None, *a, **kw):
            calls.append(frame)
            return {"ok": True, "frame": {"name": frame, "id": "1",
                                          "width": 1920, "height": 1080},
                    "outdir": os.path.join(self.tmp, "Diseño Convertido",
                                           str(frame)),
                    "layers": 1, "text_layers": 0, "glass_layers": 0,
                    "shape_layers": 0, "manifest": "", "warnings": []}

        with mock.patch.object(cli, "convert", side_effect=fake_convert):
            res = cli.convert_selected("diseño.figcraft",
                                       frames=plan["ready"],
                                       skipped=plan["skipped"],
                                       out=self.tmp)

        self.assertEqual(calls, ["Fuente 1", "Fuente 2"])
        self.assertEqual(len(res["frames"]), 2)
        self.assertEqual(res["skipped_frames"], ["Fuente 3"])
        self.assertEqual(res["shape_layers"], 0)


if __name__ == "__main__":
    unittest.main()
