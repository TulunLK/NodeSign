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


if __name__ == "__main__":
    unittest.main()
