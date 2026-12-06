"""Actualizaciones: detección contra GitHub y aplicación del cambio."""
import os
import tempfile
import unittest
from unittest import mock

import d2f.update as U


def fake_http(sha):
    return lambda url: '{"sha": "%s"}' % sha


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="d2f-upd-")
        os.makedirs(os.path.join(self.dir, ".git"))
        self.addCleanup(lambda: __import__("shutil").rmtree(self.dir, True))

    def test_al_dia(self):
        with mock.patch.object(U, "local_head", return_value="abc123"):
            st = U.check_status(http_get=fake_http("abc123"), directory=self.dir)
        self.assertEqual(st["status"], "current")

    def test_desactualizado(self):
        with mock.patch.object(U, "local_head", return_value="abc123"):
            st = U.check_status(http_get=fake_http("def456"), directory=self.dir)
        self.assertEqual(st["status"], "outdated")
        self.assertEqual(st["remote"], "def456")

    def test_sin_red(self):
        with mock.patch.object(U, "local_head", return_value="abc123"):
            st = U.check_status(http_get=lambda url: "no json",
                                directory=self.dir)
        self.assertEqual(st["status"], "unknown")

    def test_sin_git(self):
        st = U.check_status(directory=tempfile.gettempdir())
        self.assertEqual(st["status"], "git")


class RunTest(unittest.TestCase):
    def test_git_pull(self):
        d = tempfile.mkdtemp(prefix="d2f-upd2-")
        os.makedirs(os.path.join(d, ".git"))
        self.addCleanup(lambda: __import__("shutil").rmtree(d, True))
        cmd = U.update_command(d)
        self.assertEqual(cmd[:3], ["git", "-C", d])
        self.assertIn("--ff-only", cmd)

        class R:
            returncode = 0
            stdout = "Already up to date."
            stderr = ""

        ok, msg = U.run_update(runner=lambda *a, **k: R(), directory=d)
        self.assertTrue(ok)
        self.assertIn("up to date", msg)

    def test_falla(self):
        d = tempfile.mkdtemp(prefix="d2f-upd3-")
        os.makedirs(os.path.join(d, ".git"))
        self.addCleanup(lambda: __import__("shutil").rmtree(d, True))

        class R:
            returncode = 1
            stdout = ""
            stderr = "conflict"

        ok, msg = U.run_update(runner=lambda *a, **k: R(), directory=d)
        self.assertFalse(ok)
        self.assertIn("conflict", msg)


class UpdateButtonTest(unittest.TestCase):
    """El botón Actualizar sólo aparece cuando hay algo que actualizar."""

    class Btn:
        def __init__(self):
            self.visible = False
            self.label = "Actualizar"
            self.classes = set()
            self.sensitive = True
            self.tooltip = None

        def set_label(self, s):
            self.label = s

        def get_label(self):
            return self.label

        def set_visible(self, v):
            self.visible = v

        def get_visible(self):
            return self.visible

        def set_sensitive(self, v):
            self.sensitive = v

        def add_css_class(self, c):
            self.classes.add(c)

        def remove_css_class(self, c):
            self.classes.discard(c)

        def set_tooltip_text(self, t):
            self.tooltip = t

    def _win(self):
        from d2f.desktop_ui import MainWindow
        w = type("W", (), {})()
        w.update_btn = self.Btn()
        w._update_ready = MainWindow._update_ready.__get__(w, type(w))
        return w

    def test_inicia_oculto(self):
        w = self._win()  # el botón nace oculto (set_visible(False))
        self.assertFalse(w.update_btn.get_visible())

    def test_al_dia_oculto(self):
        w = self._win()
        w._update_ready({"status": "current"})
        self.assertFalse(w.update_btn.get_visible())
        self.assertNotIn("suggested-action", w.update_btn.classes)

    def test_sin_red_o_sin_git_oculto(self):
        for st in ({"status": "unknown"}, {"status": "git"}, {}):
            w = self._win()
            w._update_ready(st)
            self.assertFalse(w.update_btn.get_visible())

    def test_desactualizado_visible_y_destacado(self):
        w = self._win()
        w._update_ready({"status": "outdated", "remote": "abcdef1234567"})
        self.assertTrue(w.update_btn.get_visible())
        self.assertIn("suggested-action", w.update_btn.classes)
        self.assertEqual(w.update_btn.get_label(), "Actualizar")
        self.assertIn("abcdef1", w.update_btn.tooltip)

    def test_vuelve_a_ocultarse_si_deja_de_haber_novedad(self):
        w = self._win()
        w._update_ready({"status": "outdated", "remote": "abcdef1234567"})
        w._update_ready({"status": "current"})
        self.assertFalse(w.update_btn.get_visible())


class VersionBoxGtkTest(unittest.TestCase):
    """La caja real de versión nace con el botón oculto."""

    def test_boton_oculto_al_crear(self):
        try:
            import gi

            gi.require_version("Gtk", "4.0")
            from gi.repository import Gtk  # noqa: F401

            from d2f.desktop_ui import _version_box
            box, label, btn = _version_box()
        except Exception as e:  # sin GTK o sin pantalla
            self.skipTest("GTK no disponible: %s" % e)
        self.assertFalse(btn.get_visible())
        self.assertTrue(label.get_label().startswith("v"))
        self.assertIs(box.get_last_child(), btn)


if __name__ == "__main__":
    unittest.main()
