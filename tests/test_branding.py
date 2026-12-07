"""Identidad NodeSign: rutas nuevas y migración de la configuración vieja."""
import json
import os
import tempfile
import unittest
from unittest import mock

from d2f import fontdb, fonts, settings


class BrandingPathsTest(unittest.TestCase):
    def test_rutas_por_defecto_usan_nodesign(self):
        self.assertTrue(fontdb.DEFAULT_USER_PATH.endswith(
            os.path.join(".config", "nodesign", "fonts.json")))
        self.assertTrue(fonts.SYSTEM_FONTS_JSON.endswith(
            os.path.join(".config", "nodesign", "system_fonts.json")))
        self.assertTrue(settings.OUT_BASE.endswith(
            os.path.join("MotionGraphic", "NodeSign")))


class FontsJsonMigrationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old = os.path.join(self.tmp.name, "design2fusion", "fonts.json")
        self.new = os.path.join(self.tmp.name, "nodesign", "fonts.json")
        os.makedirs(os.path.dirname(self.old))
        self.data = {"version": 2, "fonts": {"Inter": {"Regular": {
            "size_scale": 1.17, "source": "measured-pair"}}}}
        with open(self.old, "w", encoding="utf-8") as f:
            json.dump(self.data, f)

    def test_migra_si_la_nueva_no_existe(self):
        self.assertTrue(fontdb.migrate_config(self.new, self.old))
        with open(self.new, encoding="utf-8") as f:
            self.assertEqual(json.load(f), self.data)

    def test_no_pisa_la_nueva(self):
        os.makedirs(os.path.dirname(self.new))
        with open(self.new, "w", encoding="utf-8") as f:
            json.dump({"version": 2, "fonts": {"Lato": {}}}, f)
        self.assertFalse(fontdb.migrate_config(self.new, self.old))
        with open(self.new, encoding="utf-8") as f:
            self.assertIn("Lato", json.load(f)["fonts"])

    def test_idempotente(self):
        self.assertTrue(fontdb.migrate_config(self.new, self.old))
        self.assertFalse(fontdb.migrate_config(self.new, self.old))

    def test_user_path_migra_automaticamente(self):
        env = {k: v for k, v in os.environ.items() if k != "D2F_FONTS_JSON"}
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(fontdb, "DEFAULT_USER_PATH", self.new), \
                mock.patch.object(fontdb, "LEGACY_USER_PATH", self.old):
            self.assertEqual(fontdb.user_path(), self.new)
            self.assertTrue(os.path.isfile(self.new))


class SystemFontsMigrationTest(unittest.TestCase):
    def test_migra_indice_de_fuentes(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = os.path.join(tmp, "design2fusion", "system_fonts.json")
            new = os.path.join(tmp, "nodesign", "system_fonts.json")
            os.makedirs(os.path.dirname(old))
            with open(old, "w", encoding="utf-8") as f:
                json.dump({"version": 2, "fonts": {"Roboto": {}}}, f)
            with mock.patch.object(fonts, "SYSTEM_FONTS_JSON", new), \
                    mock.patch.object(fonts, "LEGACY_SYSTEM_FONTS_JSON", old):
                self.assertTrue(fonts._migrate_system_fonts())
                self.assertTrue(os.path.isfile(new))
                self.assertFalse(fonts._migrate_system_fonts())


if __name__ == "__main__":
    unittest.main()
