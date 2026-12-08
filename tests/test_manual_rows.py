"""Guardado selectivo de filas en "Calibración manual".

Cubre la decisión pura del diálogo: el botón de cada fila persiste sólo su par
(familia, estilo) y "Guardar todo" ignora las filas sin calibrar que el usuario
no editó en la sesión.
"""

import json
import os
import shutil
import tempfile
import unittest

from d2f import calib, fontdb
from d2f.comp import text_tracking


def _row(fam, style, okc=False, dirty=False, px=85.0, size=0.0657, tr=0.967):
    return {"family": fam, "style": style, "px": px, "size": size,
            "tracking": tr, "okc": okc, "dirty": dirty}


class ManualRowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d2f-manual-")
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

    def _save(self, row):
        return calib.save_row_values(row["family"], row["style"], row["px"],
                                     row["size"], row["tracking"], 1080.0)

    def test_boton_individual_guarda_solo_su_par(self):
        """«Calibrar» escribe el par de la fila y deja las demás quietas."""
        propia = _row("Roboto Condensed", "Thin")
        otra = _row("Roboto Condensed", "Light")
        fac = self._save(propia)
        self.assertAlmostEqual(fac, 85.0 / (1080.0 * 0.0657), 4)
        ent = fontdb.lookup("Roboto Condensed", "Thin")
        self.assertEqual(ent.get("source"), "manual")
        self.assertEqual(ent.get("fusion_size"), 0.0657)
        # la otra fila sigue sin calibrar: no se guardó nada suyo
        self.assertEqual(fontdb.lookup("Roboto Condensed", "Light"), {})
        # el estado de la fila pasa a calibrada
        propia["okc"] = True
        self.assertEqual(calib.row_action_label(propia["okc"]), "Recalibrar")
        self.assertEqual(calib.row_action_label(otra["okc"]), "Calibrar")

    def test_guardar_todo_ignora_filas_sin_calibrar_sin_editar(self):
        """Sólo se persisten las calibradas y las editadas (dirty)."""
        calibrada = _row("Roboto", "Thin", okc=True, size=0.0809)
        editada = _row("Roboto Condensed", "Thin", dirty=True)
        intacta = _row("Roboto Condensed", "Light")
        targets = calib.row_targets([calibrada, editada, intacta])
        self.assertEqual(targets, [calibrada, editada])
        for row in targets:
            self._save(row)
        self.assertEqual(fontdb.lookup("Roboto", "Thin").get("source"),
                         "manual")
        self.assertEqual(
            fontdb.lookup("Roboto Condensed", "Thin").get("source"),
            "manual")
        self.assertEqual(fontdb.lookup("Roboto Condensed", "Light"), {})

    def test_guardar_todo_sin_cambios_no_guarda_nada(self):
        rows = [_row("Roboto Condensed", "Thin"),
                _row("Roboto Condensed", "Light")]
        self.assertEqual(calib.row_targets(rows), [])
        self.assertFalse(os.path.exists(os.environ["D2F_FONTS_JSON"]))

    def test_tracking_de_cuatro_decimales_se_conserva(self):
        """0.9777 se guarda y se lee completo, sin redondear a 0.977."""
        self._save(_row("Roboto", "Thin", tr=0.9777, size=0.0809))
        with open(os.environ["D2F_FONTS_JSON"], encoding="utf-8") as f:
            data = json.load(f)
        esperado = [[85.0, 0.9777]]
        self.assertEqual(
            data["fonts"]["Roboto"]["Thin"]["horizontal"]["tracking"],
            esperado)
        self.assertEqual(fontdb.lookup("Roboto", "Thin")["tracking"], esperado)
        self.assertEqual(text_tracking(85, "Roboto", "Thin"), 0.9777)


if __name__ == "__main__":
    unittest.main()
