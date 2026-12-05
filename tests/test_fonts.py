"""Métricas OpenType leídas del binario y su integración en la cadena de
prioridad de tamaños (usuario → predefinido → automático → default)."""
import json
import os
import struct
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from d2f import comp, fontdb, fonts  # noqa: E402

HEAD, HHEA, OS2 = "head", "hhea", "OS/2"


def _sfnt(upem=1000, asc=800, desc=-200, typo=(900, -100), win=(900, 200),
          base=0):
    """Binario SFNT mínimo con head, hhea y OS/2 (sin glyphs)."""
    head = bytearray(54)
    struct.pack_into(">I", head, 12, 0x5F0F3CF5)
    struct.pack_into(">H", head, 18, upem)
    hhea = bytearray(36)
    struct.pack_into(">hh", hhea, 4, asc, desc)
    os2 = bytearray(96)
    struct.pack_into(">H", os2, 0, 4)
    if typo is not None:
        struct.pack_into(">hh", os2, 68, *typo)
    if win is not None:
        struct.pack_into(">HH", os2, 74, *win)
    tables = [(OS2, bytes(os2)), (HEAD, bytes(head)), (HHEA, bytes(hhea))]
    n = len(tables)
    out = bytearray(b"\x00\x01\x00\x00" + struct.pack(">HHHH", n, 0, 0, 0))
    off = base + 12 + 16 * n
    body = bytearray()
    for tag, data in tables:
        out += tag.encode("latin-1") + struct.pack(">III", 0, off, len(data))
        body += data
        off += len(data)
    return bytes(out + body)


def _ttc(upem=1000):
    inner = _sfnt(upem=upem, base=16)
    return b"ttcf" + struct.pack(">III", 0x00010000, 1, 16) + inner


class OpenTypeMetricsTest(unittest.TestCase):
    def _write(self, data, name="f.ttf"):
        d = tempfile.mkdtemp(prefix="d2f-font-")
        self.addCleanup(__import__("shutil").rmtree, d, True)
        path = os.path.join(d, name)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def test_lee_hhea_y_calcula_factor(self):
        m = fonts.extract_opentype_metrics(self._write(_sfnt()))
        self.assertEqual(m["size_scale"], 1.0)  # (800 - (-200)) / 1000
        self.assertEqual(m["units_per_em"], 1000)
        self.assertEqual(m["ascender"], 800)
        self.assertEqual(m["descender"], -200)
        self.assertEqual(m["table"], "hhea")

    def test_factor_mayor_que_uno(self):
        m = fonts.extract_opentype_metrics(
            self._write(_sfnt(upem=1000, asc=968, desc=-251)))
        self.assertAlmostEqual(m["size_scale"], 1.219, places=6)

    def test_hhea_en_cero_cae_en_typo(self):
        m = fonts.extract_opentype_metrics(
            self._write(_sfnt(asc=0, desc=0, typo=(900, -100))))
        self.assertEqual(m["table"], "OS/2-typo")
        self.assertEqual(m["size_scale"], 1.0)

    def test_relacion_fuera_de_rango_devuelve_none(self):
        self.assertIsNone(fonts.extract_opentype_metrics(
            self._write(_sfnt(asc=3000, desc=0, typo=(3000, 0),
                              win=(3000, 0)))))

    def test_archivo_inexistente(self):
        self.assertIsNone(fonts.extract_opentype_metrics("/no/existe.ttf"))

    def test_coleccion_ttc_toma_la_primera(self):
        m = fonts.extract_opentype_metrics(self._write(_ttc(), "c.ttc"))
        self.assertEqual(m["units_per_em"], 1000)
        self.assertEqual(m["size_scale"], 1.0)


class AutoPriorityTest(unittest.TestCase):
    """Nivel automático: sólo si no hay usuario ni predefinido, y se cachea."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d2f-auto-")
        self.addCleanup(__import__("shutil").rmtree, self.tmp, True)
        self.json = os.path.join(self.tmp, "fonts.json")
        self._env = dict(os.environ)
        os.environ["D2F_FONTS_JSON"] = self.json
        os.environ.pop("D2F_NO_AUTO_FONTS", None)
        self.addCleanup(self._restore)
        fonts._AUTO_CACHE.clear()
        fontdb.invalidate()
        self.path = os.path.join(self.tmp, "TestFamily-Regular.ttf")
        with open(self.path, "wb") as f:
            f.write(_sfnt(upem=1000, asc=800, desc=-200))

    def _restore(self):
        os.environ.clear()
        os.environ.update(self._env)
        fontdb.invalidate()
        fonts._AUTO_CACHE.clear()

    def test_calcula_y_persiste_v2(self):
        with mock.patch("d2f.fonts.resolve_font_file", return_value=self.path):
            size = comp._text_size(100, 1920, 1080, "TestFamily", "Regular")
        self.assertEqual(size, round(100 / (1080 * 1.0), 6))
        with open(self.json, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["version"], 2)
        ent = data["fonts"]["TestFamily"]["Regular"]
        self.assertEqual(ent["source"], "opentype-metrics")
        self.assertEqual(ent["units_per_em"], 1000)
        self.assertEqual(ent["ascender"], 800)
        self.assertIn("calibrated_at", ent)

    def test_segunda_vez_sale_de_la_base(self):
        with mock.patch("d2f.fonts.resolve_font_file", return_value=self.path):
            comp._text_size(100, 1920, 1080, "TestFamily", "Regular")
        fonts._AUTO_CACHE.clear()
        fontdb.invalidate()
        with mock.patch("d2f.fonts.resolve_font_file",
                        side_effect=AssertionError("no debe resolver")):
            size = comp._text_size(100, 1920, 1080, "TestFamily", "Regular")
        self.assertEqual(size, round(100 / 1080, 6))

    def test_roboto_predefinido_emite_967(self):
        ent = fontdb.lookup("Roboto", "Regular")
        self.assertEqual(ent["origin"], "predef")
        self.assertEqual(ent["size_scale"], 1.1719)
        self.assertEqual(comp.text_tracking(100, "Roboto", "Regular"), 0.967)
        self.assertEqual(comp.text_tracking(105, "Roboto", "Regular"), 0.967)

    def test_automatico_emite_967(self):
        with mock.patch("d2f.fonts.resolve_font_file", return_value=self.path):
            comp._text_size(100, 1920, 1080, "TestFamily", "Regular")
        self.assertEqual(comp.text_tracking(100, "TestFamily", "Regular"), 0.967)

    def test_migra_tracking_del_automatico(self):
        with open(self.json, "w", encoding="utf-8") as f:
            json.dump({"version": 2, "fonts": {"Vieja": {"Regular": {
                "size_scale": 1.2, "tracking": [[100, 0.98]],
                "source": "opentype-metrics"}}}}, f)
        fontdb.invalidate()
        self.assertEqual(fontdb.lookup("Vieja", "Regular")["tracking"],
                         [[100.0, 0.967]])
        with open(self.json, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["fonts"]["Vieja"]["Regular"]["tracking"],
                         [[100.0, 0.967]])
        # una entrada calibrada no se toca
        with open(self.json, "w", encoding="utf-8") as f:
            json.dump({"version": 2, "fonts": {"Buena": {"Regular": {
                "size_scale": 1.17, "tracking": [[100, 0.9768]],
                "source": "pair-images"}}}}, f)
        fontdb.invalidate()
        self.assertEqual(fontdb.lookup("Buena", "Regular")["tracking"],
                         [[100, 0.9768]])

    def test_predefinido_gana_al_automatico(self):
        # Montserrat Black está medido en la base incluida: 1.16, no 1.219
        with mock.patch("d2f.fonts.resolve_font_file", return_value=self.path):
            size = comp._text_size(105, 1920, 1080, "Montserrat", "Black")
        self.assertEqual(size, round(105 / (1080 * 1.16), 6))

    def test_sin_archivo_cae_en_el_default(self):
        with mock.patch("d2f.fonts.resolve_font_file", return_value=None):
            size = comp._text_size(100, 1920, 1080, "Otra", "Regular")
        self.assertEqual(size, round(100 / (1080 * 1.21), 6))

    def test_deshabilitado_por_env(self):
        os.environ["D2F_NO_AUTO_FONTS"] = "1"
        with mock.patch("d2f.fonts.resolve_font_file", return_value=self.path):
            size = comp._text_size(100, 1920, 1080, "TestFamily", "Regular")
        self.assertEqual(size, round(100 / (1080 * 1.21), 6))

    def test_no_es_fuente_pendiente_y_se_lista_como_auto(self):
        with mock.patch("d2f.fonts.resolve_font_file", return_value=self.path):
            comp._text_size(100, 1920, 1080, "TestFamily", "Regular")
        manifest = {"layers": [{"name": "Titulo", "text": {
            "font_family": "TestFamily", "font_style": "Regular",
            "font_size_px": 100.0, "content": "Hola"}}]}
        from d2f import calib
        self.assertEqual(calib.missing_fonts(manifest), [])
        auto = calib.auto_fonts(manifest)
        self.assertEqual(len(auto), 1)
        self.assertEqual(auto[0]["family"], "TestFamily")


if __name__ == "__main__":
    unittest.main()
