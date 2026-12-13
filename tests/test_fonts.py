"""Métricas OpenType leídas del binario y su integración en la cadena de
prioridad de tamaños (usuario → predefinido → automático → default)."""
import json
import os
import shutil
import struct
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from d2f import comp, fontdb, fonts  # noqa: E402
F = fonts

HEAD, HHEA, OS2 = "head", "hhea", "OS/2"


def _sfnt(upem=1000, asc=800, desc=-200, typo=(900, -100), win=(900, 200),
          base=0, xavg=0, fs_selection=0):
    """Binario SFNT mínimo con head, hhea y OS/2 (sin glyphs)."""
    head = bytearray(54)
    struct.pack_into(">I", head, 12, 0x5F0F3CF5)
    struct.pack_into(">H", head, 18, upem)
    hhea = bytearray(36)
    struct.pack_into(">hh", hhea, 4, asc, desc)
    os2 = bytearray(96)
    struct.pack_into(">H", os2, 0, 4)
    struct.pack_into(">h", os2, 2, xavg)
    struct.pack_into(">H", os2, 62, fs_selection)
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
            self._write(_sfnt(upem=1000, asc=968, desc=-251,
                              typo=(968, -251))))
        self.assertAlmostEqual(m["size_scale"], 1.219, places=6)

    def test_hhea_en_cero_cae_en_typo(self):
        m = fonts.extract_opentype_metrics(
            self._write(_sfnt(asc=0, desc=0, typo=(900, -100))))
        self.assertEqual(m["table"], "OS/2-typo")
        self.assertEqual(m["size_scale"], 1.0)

    def test_hhea_inflado_cae_en_typo(self):
        # caso Open Sans: hhea 1.36 vs typo 1.20
        m = fonts.extract_opentype_metrics(self._write(
            _sfnt(asc=1160, desc=-200, typo=(1000, -200))))
        self.assertEqual(m["table"], "OS/2-typo")
        self.assertAlmostEqual(m["size_scale"], 1.2, places=6)
        self.assertEqual(m["ascender"], 1000)

    def test_flag_use_typo_metrics_prioriza_typo(self):
        m = fonts.extract_opentype_metrics(self._write(
            _sfnt(asc=800, desc=-200, typo=(1000, -100), fs_selection=0x80)))
        self.assertEqual(m["table"], "OS/2-typo")
        self.assertAlmostEqual(m["size_scale"], 1.1, places=6)

    def test_diferencia_menor_al_diez_por_ciento_usa_hhea(self):
        m = fonts.extract_opentype_metrics(self._write(
            _sfnt(asc=800, desc=-200, typo=(850, -200))))
        self.assertEqual(m["table"], "hhea")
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

    def test_calcula_y_persiste_v3(self):
        with mock.patch("d2f.fonts.resolve_font_file", return_value=self.path):
            size = comp._text_size(100, 1920, 1080, "TestFamily", "Regular")
        self.assertEqual(size, round(100 / (1080 * 1.0), 6))
        with open(self.json, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["version"], 3)
        ent = data["fonts"]["TestFamily"]["Regular"]["horizontal"]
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
        self.assertEqual(
            data["fonts"]["Vieja"]["Regular"]["horizontal"]["tracking"],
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



class AutoTrackingTest(unittest.TestCase):
    """CharacterSpacing automático por estilo, desde las métricas del binario."""

    def test_familia_no_instalada_no_usa_sustituto(self):
        noto = "/usr/share/fonts/truetype/noto/NotoSans-Light.ttf"
        with tempfile.TemporaryDirectory() as d:
            os.environ["D2F_FONTS_JSON"] = os.path.join(d, "vacio.json")
            fontdb.invalidate()
            fonts._AUTO_CACHE.clear()
            with mock.patch("d2f.fonts.resolve_font_file", return_value=noto):
                self.assertIsNone(fonts.auto_metrics("Open Sans", "Light"))
                size = comp._text_size(100, 1920, 1080, "Open Sans", "Light")
            self.assertEqual(size, round(100 / (1080 * 1.21), 6))

    def test_entrada_automatica_sin_tracking_toma_el_del_estilo(self):
        """Una entrada vieja sin `tracking` no debe quedar en 0,967 a ciegas."""
        import tempfile, json as _json, os as _os
        d = tempfile.mkdtemp(prefix="d2f-sin-track-")
        self.addCleanup(__import__("shutil").rmtree, d, True)
        path = _os.path.join(d, "fonts.json")
        _json.dump({"version": 2, "fonts": {"Montserrat": {"Black": {
            "size_scale": 1.16, "source": "opentype-metrics"}}}},
            open(path, "w"))
        old = _os.environ.get("D2F_FONTS_JSON")
        _os.environ["D2F_FONTS_JSON"] = path
        self.addCleanup(lambda: _os.environ.__setitem__("D2F_FONTS_JSON", old)
                        if old is not None else _os.environ.pop("D2F_FONTS_JSON", None))
        from d2f import fontdb
        fontdb.invalidate()
        ent = fontdb.lookup("Montserrat", "Black")
        self.assertAlmostEqual(dict(ent["tracking"])[85.0], 0.9768, places=3)

    def _write(self, data):
        d = tempfile.mkdtemp(prefix="d2f-trk-")
        self.addCleanup(__import__("shutil").rmtree, d, True)
        path = os.path.join(d, "f.ttf")
        with open(path, "wb") as f:
            f.write(data)
        return path

    def test_extrae_metricas_horizontales(self):
        m = fonts.extract_opentype_metrics(self._write(_sfnt(xavg=682)))
        self.assertEqual(m["xavg_char_width"], 682)
        self.assertEqual(m["number_of_h_metrics"], 0)
        self.assertIsNone(m["ref_advance_em"])  # sin hmtx

    def test_estilos_distintos_dan_tracking_distinto(self):
        regular = fonts.compute_auto_tracking(self._write(_sfnt(xavg=566)))
        black = fonts.compute_auto_tracking(self._write(_sfnt(xavg=682)))
        self.assertEqual([p for p, _ in regular],
                         list(fonts.CALIBRATION_SIZES))
        self.assertEqual([p for p, _ in black],
                         list(fonts.CALIBRATION_SIZES))
        r = dict(regular)[85.0]
        b = dict(black)[85.0]
        self.assertNotEqual(r, b)
        self.assertAlmostEqual(r, 0.967, places=3)
        self.assertAlmostEqual(b, 0.9768, places=3)
        for v in [t for _, t in regular + black]:
            self.assertGreaterEqual(v, fonts.TRACKING_MIN)
            self.assertLessEqual(v, fonts.TRACKING_MAX)

    def test_xavg_ausente_sin_hmtx_devuelve_none(self):
        self.assertIsNone(
            fonts.compute_auto_tracking(self._write(_sfnt(xavg=0))))

    @unittest.skipUnless(fonts.resolve_font_file("Roboto", "Regular"),
                         "Roboto no instalada")
    def test_anclajes_medidos(self):
        roboto = fonts.compute_auto_tracking(
            fonts.resolve_font_file("Roboto", "Regular"))
        self.assertAlmostEqual(dict(roboto)[85.0], 0.967, places=4)
        black_path = fonts.resolve_font_file("Montserrat", "Black")
        if black_path:
            self.assertAlmostEqual(
                dict(fonts.compute_auto_tracking(black_path))[85.0],
                0.9768, places=3)

    @unittest.skipUnless(fonts.resolve_font_file("Inter", "Bold"),
                         "Inter no instalada")
    def test_inter_bold_mas_cerrado_que_regular(self):
        reg = dict(fonts.compute_auto_tracking(
            fonts.resolve_font_file("Inter", "Regular")))[85.0]
        bold = dict(fonts.compute_auto_tracking(
            fonts.resolve_font_file("Inter", "Bold")))[85.0]
        self.assertGreater(bold, reg)

    def test_pesos_finos_no_bajan_del_piso(self):
        for estilo in ("Thin", "Light"):
            c = dict(fonts.compute_auto_tracking(
                fonts.resolve_font_file("Roboto", estilo), "Roboto", estilo))
            self.assertAlmostEqual(c[85.0], 0.967, places=4)
            self.assertGreaterEqual(min(v for _p, v in c.items()), 0.967)

    def test_thin_predefinido_emite_968(self):
        from d2f import fontdb
        ent = fontdb.lookup("Roboto", "Thin")
        self.assertEqual(ent["origin"], "predef")
        self.assertAlmostEqual(ent["size_scale"], 1.1719, places=4)
        self.assertAlmostEqual(comp.text_tracking(85, "Roboto", "Thin"),
                               0.968, places=4)

    def test_migracion_recalcula_por_estilo(self):
        d = tempfile.mkdtemp(prefix="d2f-mig-")
        self.addCleanup(__import__("shutil").rmtree, d, True)
        path = os.path.join(d, "fonts.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"version": 2, "fonts": {
                "Montserrat": {"Black": {
                    "size_scale": 1.16, "tracking": [[100.0, 0.967]],
                    "source": "opentype-metrics"}},
                "InexistenteXYZ": {"Regular": {
                    "size_scale": 1.2, "tracking": [[100.0, 0.967]],
                    "source": "opentype-metrics"}},
            }}, f)
        old = os.environ.get("D2F_FONTS_JSON")
        os.environ["D2F_FONTS_JSON"] = path
        fontdb.invalidate()
        try:
            mt = fontdb.lookup("Montserrat", "Black")["tracking"]
            self.assertEqual(len(mt), 5)
            self.assertAlmostEqual(dict(mt)[85.0], 0.9768, places=3)
            self.assertEqual(
                fontdb.lookup("InexistenteXYZ", "Regular")["tracking"],
                [[100.0, 0.967]])
        finally:
            if old is None:
                os.environ.pop("D2F_FONTS_JSON", None)
            else:
                os.environ["D2F_FONTS_JSON"] = old
            fontdb.invalidate()


class SystemScanTest(unittest.TestCase):
    """Índice persistente de fuentes: subfamilias legacy (Roboto Thin/Light)."""

    LINES = (
        "Roboto,Roboto Thin|Thin,Regular|{d}/Roboto-Thin.ttf\n"
        "Roboto,Roboto Light|Light,Regular|{d}/Roboto-Light.ttf\n"
        "Roboto|Regular|{d}/Roboto-Regular.ttf\n"
    )

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="d2f-sys-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.json = os.path.join(self.dir, "cfg", "system_fonts.json")
        self.env = mock.patch.dict(os.environ,
                                   {"D2F_SYSTEM_FONTS_JSON": self.json})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.dirs = mock.patch.object(F, "FONT_DIRS", (self.dir,))
        self.dirs.start()
        self.addCleanup(self.dirs.stop)
        F._SYSTEM_INDEX = None
        F._SCAN_DONE = False
        self.addCleanup(setattr, F, "_SYSTEM_INDEX", None)
        for name in ("Roboto-Thin.ttf", "Roboto-Light.ttf",
                     "Roboto-Regular.ttf"):
            open(os.path.join(self.dir, name), "w").close()

    def _run(self):
        fake = mock.Mock()
        fake.returncode = 0
        fake.stdout = self.LINES.format(d=self.dir)
        with mock.patch.object(F.subprocess, "run", return_value=fake):
            return F.scan_system_fonts()

    def test_indexa_subfamilias_legacy(self):
        idx = self._run()
        self.assertIn("Roboto", idx)
        self.assertEqual(idx["Roboto"]["thin"],
                         os.path.join(self.dir, "Roboto-Thin.ttf"))
        self.assertEqual(idx["Roboto"]["light"],
                         os.path.join(self.dir, "Roboto-Light.ttf"))
        self.assertEqual(idx["Roboto"]["regular"],
                         os.path.join(self.dir, "Roboto-Regular.ttf"))
        self.assertNotIn("extralight", idx["Roboto"])

    def test_persiste_y_crea_carpeta(self):
        self._run()
        self.assertTrue(os.path.isfile(self.json))
        with open(self.json) as f:
            data = json.load(f)
        self.assertIn("scanned_at", data)
        self.assertIn("Roboto", data["fonts"])

    def test_estilo_instalado_contra_indice(self):
        self._run()
        self.assertTrue(F.style_installed("Roboto", "Thin"))
        self.assertTrue(F.style_installed("Roboto", "Light"))
        self.assertTrue(F.style_installed("Roboto", "Regular"))
        self.assertFalse(F.style_installed("Roboto", "ExtraLight"))
        self.assertFalse(F.style_installed("NoExiste", "Regular"))

    def test_escanea_una_sola_vez(self):
        fake = mock.Mock(returncode=0, stdout=self.LINES.format(d=self.dir))
        with mock.patch.object(F.subprocess, "run", return_value=fake) as run:
            F.ensure_system_scan()
            F.ensure_system_scan()
        self.assertEqual(run.call_count, 1)


class InstallFontsTest(unittest.TestCase):
    """Copia de fuentes a una carpeta destino y flag de fuentes faltantes."""

    def test_copia_ttf_y_ignora_no_fuentes(self):
        src = tempfile.mkdtemp(prefix="d2f-fsrc-")
        dst = tempfile.mkdtemp(prefix="d2f-fdst-")
        self.addCleanup(shutil.rmtree, src, True)
        self.addCleanup(shutil.rmtree, dst, True)
        ttf = os.path.join(src, "Roboto-ExtraLight.ttf")
        txt = os.path.join(src, "notas.txt")
        for p in (ttf, txt):
            with open(p, "wb") as f:
                f.write(b"\0\0\1\0")
        with mock.patch.object(F.subprocess, "run") as run, \
                mock.patch.object(F, "scan_system_fonts") as scan:
            copied = F.install_font_files([ttf, txt], dest=dst)
        self.assertEqual(len(copied), 1)
        self.assertTrue(os.path.isfile(os.path.join(dst, "Roboto-ExtraLight.ttf")))
        self.assertFalse(os.path.exists(os.path.join(dst, "notas.txt")))
        self.assertEqual(run.call_count, 1)  # fc-cache
        scan.assert_called_once()            # reindexar tras instalar

    def test_carpeta_destino_se_crea(self):
        src = tempfile.mkdtemp(prefix="d2f-fsrc2-")
        self.addCleanup(shutil.rmtree, src, True)
        ttf = os.path.join(src, "X.otf")
        with open(ttf, "wb") as f:
            f.write(b"OTTO")
        dst = os.path.join(src, "nueva", "fonts")
        with mock.patch.object(F.subprocess, "run"), \
                mock.patch.object(F, "scan_system_fonts"):
            copied = F.install_font_files([ttf], dest=dst)
        self.assertTrue(os.path.isdir(dst))
        self.assertEqual(len(copied), 1)

    def test_copias_quedan_legibles_para_todos(self):
        """Una fuente 0600 en origen no puede quedar ilegible tras instalar."""
        src = tempfile.mkdtemp(prefix="d2f-fperm-")
        dst = tempfile.mkdtemp(prefix="d2f-fperm-dst-")
        self.addCleanup(shutil.rmtree, src, True)
        self.addCleanup(shutil.rmtree, dst, True)
        ttf = os.path.join(src, "Privada.ttf")
        with open(ttf, "wb") as f:
            f.write(b"\0\0\1\0")
        os.chmod(ttf, 0o600)
        with mock.patch.object(F.subprocess, "run"), \
                mock.patch.object(F, "scan_system_fonts"):
            copied = F.install_font_files([ttf], dest=dst)
        modo = os.stat(copied[0]).st_mode & 0o777
        self.assertEqual(modo, 0o644)
        self.assertEqual(modo & 0o444, 0o444)

        # "sin efecto" repetir la instalación tampoco deja el archivo cerrado
        with mock.patch.object(F.subprocess, "run"), \
                mock.patch.object(F, "scan_system_fonts"):
            copied = F.install_font_files([copied[0]], dest=dst)
        self.assertEqual(os.stat(copied[0]).st_mode & 0o777, 0o644)

    def test_comando_global_fuerza_permisos_antes_de_fc_cache(self):
        calls = []

        def run(args, **kw):
            calls.append((args, kw))
            return mock.Mock(returncode=0)

        F.install_fonts_global(dest="/tmp/fuentes", runner=run)
        self.assertEqual(len(calls), 1)
        args = calls[0][0]
        self.assertEqual(args[:3], ["pkexec", "sh", "-c"])
        self.assertEqual(args[3], F.GLOBAL_FONTS_CMD)
        self.assertEqual(args[4:], ["_", "/tmp/fuentes"])
        cmd = args[3]
        self.assertIn("chmod -R a+rX /usr/share/fonts/", cmd)
        self.assertIn("fc-cache -fv", cmd)
        self.assertLess(cmd.index("chmod -R a+rX"), cmd.index("fc-cache -fv"))
        self.assertIn("/usr/share/fonts/", cmd)

    def test_flag_fuentes_faltantes(self):
        from d2f.calib import has_missing_system_fonts
        self.assertFalse(has_missing_system_fonts([]))
        self.assertFalse(has_missing_system_fonts(
            [{"installed": True}, {"installed": True}]))
        self.assertTrue(has_missing_system_fonts(
            [{"installed": True}, {"installed": False}]))
        self.assertTrue(has_missing_system_fonts([{"family": "X"}]) is False)


class WidthVariantTest(unittest.TestCase):
    """Las variantes de ancho (Condensed, Expanded…) son familias aparte."""

    FILES = ("Roboto-Regular.ttf", "Roboto-Thin.ttf",
             "Roboto_Condensed-Regular.ttf", "Roboto_Condensed-Thin.ttf",
             "Roboto_Condensed-ThinItalic.ttf")

    LINES = (
        "Roboto|Regular|{d}/Roboto-Regular.ttf\n"
        "Roboto,Roboto Thin|Thin,Regular|{d}/Roboto-Thin.ttf\n"
        "Roboto Condensed|Regular|{d}/Roboto_Condensed-Regular.ttf\n"
        "Roboto Condensed,Roboto Condensed Thin|Thin,Regular|"
        "{d}/Roboto_Condensed-Thin.ttf\n"
        "Roboto Condensed,Roboto Condensed Thin|Thin Italic,Italic|"
        "{d}/Roboto_Condensed-ThinItalic.ttf\n"
    )

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="d2f-width-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.env = mock.patch.dict(os.environ, {
            "D2F_SYSTEM_FONTS_JSON": os.path.join(self.dir, "system_fonts.json"),
            "D2F_FONTS_JSON": os.path.join(self.dir, "fonts.json"),
            "D2F_NO_AUTO_FONTS": "1"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.dirs = mock.patch.object(F, "FONT_DIRS", (self.dir,))
        self.dirs.start()
        self.addCleanup(self.dirs.stop)
        F._SYSTEM_INDEX = None
        F._SCAN_DONE = False
        self.addCleanup(setattr, F, "_SYSTEM_INDEX", None)
        fontdb.invalidate()
        self.addCleanup(fontdb.invalidate)
        for name in self.FILES:
            open(os.path.join(self.dir, name), "w").close()

    def _index(self):
        fake = mock.Mock(returncode=0, stdout=self.LINES.format(d=self.dir))
        with mock.patch.object(F.subprocess, "run", return_value=fake):
            return F.scan_system_fonts()

    def test_split_family_style_conserva_el_ancho(self):
        self.assertEqual(F._split_family_style("Roboto Condensed Thin"),
                         ("Roboto Condensed", "Thin"))
        self.assertEqual(F._split_family_style("Roboto Condensed"),
                         ("Roboto Condensed", ""))
        self.assertEqual(F._split_family_style("Roboto Light"),
                         ("Roboto", "Light"))

    def test_split_width_mueve_el_ancho_a_la_familia(self):
        self.assertEqual(F.split_width("Roboto", "Condensed Thin"),
                         ("Roboto Condensed", "Thin"))
        self.assertEqual(F.split_width("Roboto Condensed", "Thin"),
                         ("Roboto Condensed", "Thin"))
        self.assertEqual(F.split_width("Roboto", "Thin"), ("Roboto", "Thin"))

    def test_indice_no_mezcla_condensed_con_la_base(self):
        idx = self._index()
        self.assertEqual(idx["Roboto Condensed"]["thin"],
                         os.path.join(self.dir, "Roboto_Condensed-Thin.ttf"))
        self.assertFalse([k for k in idx["Roboto"] if "condensed" in k])
        self.assertTrue(F.style_installed("Roboto", "Thin"))
        self.assertTrue(F.style_installed("Roboto Condensed", "Thin"))
        # el estilo con el ancho dentro del estilo también resuelve
        self.assertTrue(F.style_installed("Roboto", "Condensed Thin"))
        self.assertFalse(F.style_installed("Roboto", "Expanded Thin"))

    def test_archivo_de_otra_variante_no_corresponde(self):
        self.assertTrue(F._name_matches("Roboto-Thin", "Roboto", "Thin"))
        self.assertFalse(F._name_matches("Roboto_Condensed-Thin",
                                         "Roboto", "Thin"))
        self.assertFalse(F._name_matches("Roboto-Thin",
                                         "Roboto", "Condensed Thin"))
        self.assertFalse(F._name_matches("Roboto-ThinItalic",
                                         "Roboto", "Thin"))
        self.assertTrue(F._name_matches("Roboto_Condensed-Thin",
                                        "Roboto Condensed", "Thin"))

    def test_calibracion_de_la_base_no_hereda_a_condensed(self):
        with open(os.path.join(self.dir, "fonts.json"), "w") as f:
            json.dump({"version": 2, "fonts": {"Roboto": {"Thin": {
                "size_scale": 1.1719, "tracking": [[85.0, 0.968]],
                "source": "manual"}}}}, f)
        fontdb.invalidate()
        self.assertTrue(fontdb.lookup("Roboto", "Thin"))
        self.assertEqual(fontdb.lookup("Roboto", "Condensed Thin"), {})
        self.assertEqual(fontdb.lookup("Roboto Condensed", "Thin"), {})

    def _manifest(self):
        def layer(name, fam, sty, visible=True):
            return {"name": name, "visible": visible,
                    "text": {"font_family": fam, "font_style": sty,
                             "font_size_px": 85.0}}
        return {"frame": {"name": "Fuente 2 - Condensed"}, "layers": [
            layer("Base", "Roboto", "Thin"),
            layer("Cond fam", "Roboto Condensed", "Thin"),
            layer("Cond estilo", "Roboto", "Condensed Thin"),
            layer("Oculta", "Roboto", "Thin", visible=False),
        ]}

    def test_font_status_sin_alias_calibrado(self):
        from d2f import calib
        with open(os.path.join(self.dir, "fonts.json"), "w") as f:
            json.dump({"version": 2, "fonts": {"Roboto": {"Thin": {
                "size_scale": 1.1719, "tracking": [[85.0, 0.968]],
                "source": "manual"}}}}, f)
        fontdb.invalidate()
        st = calib.font_status(self._manifest())
        pares = {(s["family"], s["style"]) for s in st}
        self.assertEqual(pares, {("Roboto", "Thin"),
                                 ("Roboto Condensed", "Thin")})
        cal = [(s["family"], s["style"]) for s in st if s["calibrated"]]
        self.assertEqual(cal, [("Roboto", "Thin")])
        faltan = [(s["family"], s["style"]) for s in st
                  if not s["calibrated"]]
        self.assertEqual(faltan, [("Roboto Condensed", "Thin")])

    def test_banner_por_frame_sin_alias(self):
        from d2f import calib
        with open(os.path.join(self.dir, "fonts.json"), "w") as f:
            json.dump({"version": 2, "fonts": {"Roboto": {"Thin": {
                "size_scale": 1.1719, "tracking": [[85.0, 0.968]],
                "source": "manual"}}}}, f)
        fontdb.invalidate()
        g = calib.banner_groups([self._manifest()])[0]
        self.assertEqual([(x["family"], x["style"]) for x in g["calibrated"]],
                         [("Roboto", "Thin")])
        self.assertEqual({(x["family"], x["style"]) for x in g["missing"]},
                         {("Roboto Condensed", "Thin")})


class WidthInstalledTest(unittest.TestCase):
    """Sólo Roboto estándar instalado: las variantes Condensed NO cuentan."""

    LINES = (
        "Roboto|Regular|{d}/Roboto-Regular.ttf\n"
        "Roboto,Roboto Thin|Thin,Regular|{d}/Roboto-Thin.ttf\n"
        "Roboto|Bold|{d}/Roboto-Bold.ttf\n"
    )

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="d2f-inst-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.env = mock.patch.dict(os.environ, {
            "D2F_SYSTEM_FONTS_JSON": os.path.join(self.dir, "system_fonts.json"),
            "D2F_FONTS_JSON": os.path.join(self.dir, "fonts.json"),
            "D2F_NO_AUTO_FONTS": "1"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.dirs = mock.patch.object(F, "FONT_DIRS", (self.dir,))
        self.dirs.start()
        self.addCleanup(self.dirs.stop)
        F._SYSTEM_INDEX = None
        F._SCAN_DONE = False
        self.addCleanup(setattr, F, "_SYSTEM_INDEX", None)
        self.addCleanup(setattr, F, "_SCAN_DONE", False)
        # el respaldo fontconfig se simula vacío: en este equipo Roboto
        # Condensed sí existe y taparía el escenario "sólo la base".
        fc = mock.patch.object(F, "resolve_family", return_value={})
        fc.start()
        self.addCleanup(fc.stop)
        fontdb.invalidate()
        self.addCleanup(fontdb.invalidate)
        for name in ("Roboto-Regular.ttf", "Roboto-Thin.ttf",
                     "Roboto-Bold.ttf"):
            open(os.path.join(self.dir, name), "w").close()

    def _scan(self):
        fake = mock.Mock(returncode=0, stdout=self.LINES.format(d=self.dir))
        with mock.patch.object(F.subprocess, "run", return_value=fake):
            return F.scan_system_fonts()

    def test_condensed_no_instalada_si_solo_esta_la_base(self):
        self._scan()
        self.assertTrue(F.style_installed("Roboto", "Regular"))
        self.assertTrue(F.style_installed("Roboto", "Thin"))
        for sty in ("Thin", "Regular", "Light", "Bold"):
            self.assertFalse(F.style_installed("Roboto Condensed", sty),
                             "Roboto Condensed %s no está instalada" % sty)
        # la variante con el ancho dentro del estilo tampoco
        self.assertFalse(F.style_installed("Roboto", "Condensed Thin"))
        self.assertFalse(F.style_installed("Roboto", "Expanded Thin"))

    def test_diagnostico_marca_condensed_sin_instalar(self):
        from d2f import calib
        self._scan()
        with open(os.path.join(self.dir, "fonts.json"), "w") as f:
            json.dump({"version": 2, "fonts": {"Roboto": {"Thin": {
                "size_scale": 1.1719, "tracking": [[85.0, 0.968]],
                "source": "manual"}}}}, f)
        fontdb.invalidate()
        man = {"frame": {"name": "Fuente 2 - Condensed"}, "layers": [
            {"name": "Cond", "text": {"font_family": "Roboto Condensed",
                                      "font_style": "Thin",
                                      "font_size_px": 85.0}},
            {"name": "Oculta", "visible": False,
             "text": {"font_family": "Roboto", "font_style": "Thin",
                      "font_size_px": 85.0}},
        ]}
        st = calib.font_status(man)
        self.assertEqual(len(st), 1)
        self.assertEqual((st[0]["family"], st[0]["style"]),
                         ("Roboto Condensed", "Thin"))
        self.assertFalse(st[0]["calibrated"])
        self.assertFalse(st[0]["installed"])
        bs = calib.banner_state(st)
        self.assertTrue(bs["visible"])
        self.assertEqual([(x["family"], x["style"])
                          for x in bs["missing_system"]],
                         [("Roboto Condensed", "Thin")])
        self.assertTrue(calib.has_missing_system_fonts(st))

    def test_indice_viejo_se_rescanea(self):
        path = os.path.join(self.dir, "system_fonts.json")
        with open(path, "w") as f:
            json.dump({"fonts": {"Roboto": {
                "thin": os.path.join(self.dir, "Roboto-Thin.ttf"),
                "condensedthin": "/no/existe.ttf"}}}, f)
        fake = mock.Mock(returncode=0, stdout=self.LINES.format(d=self.dir))
        with mock.patch.object(F.subprocess, "run", return_value=fake):
            idx = F.ensure_system_scan()
        self.assertFalse([k for k in idx["Roboto"] if "condensed" in k])
        self.assertNotIn("Roboto Condensed", idx)
        with open(path) as f:
            data = json.load(f)
        self.assertEqual(data["version"], F.INDEX_VERSION)
        self.assertNotIn("condensedthin", data["fonts"]["Roboto"])

    def test_entrada_del_indice_sin_archivo_no_cuenta(self):
        path = os.path.join(self.dir, "system_fonts.json")
        with open(path, "w") as f:
            json.dump({"version": F.INDEX_VERSION, "fonts": {
                "Roboto Condensed": {"thin": "/no/existe/RobotoCond-Thin.ttf"}}},
                f)
        F._SYSTEM_INDEX = None
        F._SCAN_DONE = True
        self.assertFalse(F.style_installed("Roboto Condensed", "Thin"))


class FontFilesScanTest(unittest.TestCase):
    """Búsqueda recursiva de fuentes válidas dentro de una carpeta."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="d2f-fscan-")
        self.addCleanup(shutil.rmtree, self.root, True)

    def _write(self, rel, data):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def test_busca_recursivo_y_filtra_invalidos(self):
        ttf = self._write("a/Fuente-Regular.ttf", b"\x00\x01\x00\x00" + b"\0" * 8)
        otf = self._write("a/b/Fuente-Bold.otf", b"OTTO" + b"\0" * 8)
        ttc = self._write("c/Coleccion.ttc", b"ttcf" + b"\0" * 8)
        self._write("a/notas.txt", b"\x00\x01\x00\x00")
        self._write("a/Vacia.ttf", b"")
        self._write("a/Corrupta.ttf", b"basura")
        self._write("a/Corta.otf", b"OTTO")
        found = F.find_font_files(self.root)
        self.assertEqual(found, sorted([ttf, otf, ttc]))

    def test_carpeta_inexistente_devuelve_vacio(self):
        self.assertEqual(F.find_font_files(os.path.join(self.root, "no")), [])

    def test_instala_en_dos_niveles_con_un_solo_pkexec(self):
        self._write("x/Fuente-Regular.ttf", b"\x00\x01\x00\x00" + b"\0" * 8)
        self._write("x/y/Fuente-Bold.otf", b"OTTO" + b"\0" * 8)
        dst = tempfile.mkdtemp(prefix="d2f-fsys-")
        self.addCleanup(shutil.rmtree, dst, True)
        calls = []

        def runner(args, **kw):
            calls.append((args, kw))
            return mock.Mock(returncode=0)

        with mock.patch.object(F.subprocess, "run") as run, \
                mock.patch.object(F, "scan_system_fonts") as scan:
            copied, proc = F.install_fonts_system(self.root, dest=dst,
                                                  runner=runner)
        self.assertEqual(len(copied), 2)
        local = os.path.join(dst, "nodesign")
        self.assertEqual(sorted(os.listdir(local)),
                         ["Fuente-Bold.otf", "Fuente-Regular.ttf"])
        for name in os.listdir(local):
            mode = os.stat(os.path.join(local, name)).st_mode & 0o777
            self.assertEqual(mode, 0o644)
        self.assertEqual(len(calls), 1)
        args, kw = calls[0]
        self.assertEqual(args[:3], ["pkexec", "sh", "-c"])
        self.assertIn("chmod -R a+rX /usr/share/fonts/nodesign", args[3])
        self.assertIn("fc-cache -fv", args[3])
        self.assertEqual(args[4], "_")
        self.assertEqual(args[5], local)
        self.assertTrue(kw.get("capture_output"))
        run.assert_called()          # fc-cache local
        scan.assert_called()         # reindexado
        self.assertIsNotNone(proc)

    def test_sin_fuentes_no_lanza_pkexec(self):
        self._write("vacia/leeme.txt", b"hola")
        dst = tempfile.mkdtemp(prefix="d2f-fsys2-")
        self.addCleanup(shutil.rmtree, dst, True)
        calls = []
        with mock.patch.object(F.subprocess, "run"), \
                mock.patch.object(F, "scan_system_fonts"):
            copied, proc = F.install_fonts_system(
                self.root, dest=dst,
                runner=lambda *a, **k: calls.append(a))
        self.assertEqual(copied, [])
        self.assertIsNone(proc)
        self.assertEqual(calls, [])
