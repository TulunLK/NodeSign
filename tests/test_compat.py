"""Compatibility/doctor checks against figcraft-cli changes."""
import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
import zipfile
from unittest import mock

from d2f import cli as CL
from d2f import compat
from d2f import fonts


def _make_figcraft(path, doc):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("document.json", json.dumps(doc))


class CompatTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d2f-compat-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.state = os.path.join(self.tmp, "compat_state.json")
        p = mock.patch.object(compat, "STATE_PATH", self.state)
        p.start()
        self.addCleanup(p.stop)

    def _patches(self, version="0.21.0", mcp_ok=True, mcp_detail="ok"):
        return [
            mock.patch.object(compat, "cli_version",
                              return_value=(version, None)),
            mock.patch.object(compat, "_mcp_probe",
                              return_value=(mcp_ok, mcp_detail)),
            mock.patch.object(fonts, "scan_system_fonts",
                              return_value={"Inter": {"regular": "/x.ttf"}}),
        ]

    def test_cambio_de_version_valido_actualiza_estado_sin_alertas(self):
        compat.save_state({"verified_version": "0.20.0"})
        ps = self._patches()
        for p in ps:
            p.start()
            self.addCleanup(p.stop)
        res = compat.check_version_change()
        self.assertTrue(res["ok"])
        self.assertTrue(res["changed"])
        st = compat.load_state()
        self.assertEqual(st["verified_version"], "0.21.0")
        self.assertEqual(st["last_result"], "ok")

    def test_version_nueva_con_mcp_roto_genera_alerta_y_reporte(self):
        compat.save_state({"verified_version": "0.20.0"})
        ps = self._patches(version="0.22.0", mcp_ok=False,
                           mcp_detail="--automation-read-root desapareció")
        for p in ps:
            p.start()
            self.addCleanup(p.stop)
        res = compat.check_version_change()
        self.assertFalse(res["ok"])
        self.assertIn("MCP", res["issues"])
        self.assertEqual(compat.load_state()["verified_version"], "0.20.0")
        rep = compat.format_agent_bug_report(res)
        self.assertIn("NodeSign: v", rep)
        self.assertIn("0.22.0", rep)
        self.assertIn("--automation-read-root desapareció", rep)

    def test_estructura_figcraft_con_tipo_nuevo_genera_alerta(self):
        sample = os.path.join(self.tmp, "nuevo.figcraft")
        _make_figcraft(sample, {
            "format": "figcraft", "version": 1,
            "nodes": [
                {"id": 1, "type": "frame", "children": [2]},
                {"id": 2, "type": "fancyWidget",
                 "effects": [{"type": "quantumGlow"}]},
            ],
        })
        ps = self._patches()
        for p in ps:
            p.start()
            self.addCleanup(p.stop)
        meta = compat.figcraft_file_meta(sample)
        self.assertIn("fancywidget", meta["unknown_types"])
        self.assertIn("quantumGlow", meta["unknown_effects"])
        res = compat.run_figcraft_doctor(sample_figcraft_path=sample)
        self.assertFalse(res["ok"])
        self.assertIn("parser", res["issues"])
        rep = compat.format_agent_bug_report(
            res, error="esquema nuevo", sample_figcraft_path=sample)
        self.assertIn("fancywidget", rep)
        self.assertIn("quantumGlow", rep)
        self.assertIn("esquema nuevo", rep)
        self.assertIn(sample, rep)

    def test_cli_doctor_imprime_componentes_y_sale_cero(self):
        sample = os.path.join(self.tmp, "ok.figcraft")
        _make_figcraft(sample, {
            "format": "figcraft", "version": 1,
            "nodes": [{"id": 1, "type": "frame", "children": [2]},
                      {"id": 2, "type": "rectangle"}],
        })
        ps = self._patches()
        for p in ps:
            p.start()
            self.addCleanup(p.stop)
        with mock.patch.object(fonts, "ensure_system_scan", return_value=None):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = CL.main(["--doctor", sample])
        out = buf.getvalue()
        self.assertEqual(code, 0)
        for name in ("figcraft-cli", "MCP", "parser", "fuentes"):
            self.assertIn(name, out)
        self.assertIn("0.21.0", out)

    def test_cli_doctor_fallido_imprime_reporte(self):
        sample = os.path.join(self.tmp, "malo.figcraft")
        _make_figcraft(sample, {
            "format": "figcraft", "version": 1,
            "nodes": [{"id": 1, "type": "mysteryNode"}],
        })
        ps = self._patches()
        for p in ps:
            p.start()
            self.addCleanup(p.stop)
        with mock.patch.object(fonts, "ensure_system_scan", return_value=None):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = CL.main(["--doctor", sample])
        out = buf.getvalue()
        self.assertEqual(code, 1)
        self.assertIn("Reporte de compatibilidad NodeSign / FigCraft", out)
        self.assertIn("mysterynode", out)


if __name__ == "__main__":
    unittest.main()
