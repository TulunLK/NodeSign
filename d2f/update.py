"""Comprobación y aplicación de actualizaciones desde GitHub."""
import json
import os
import subprocess
import sys
import urllib.request

REPO = "TulunLK/design2fusion"
GIT_URL = "https://github.com/%s.git" % REPO
API = "https://api.github.com/repos/%s/commits/main" % REPO


def repo_dir():
    """Carpeta del paquete (la raíz del repo en instalación editable)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def is_git_install(directory=None):
    d = directory or repo_dir()
    return os.path.isdir(os.path.join(d, ".git"))


def _http_get(url, timeout=8):
    req = urllib.request.Request(url, headers={"User-Agent": "design2fusion"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


def remote_head(http_get=None):
    """SHA del último commit de main, o None si no hay red/API."""
    try:
        data = json.loads((http_get or _http_get)(API))
        return (data.get("sha") or "") or None
    except Exception:
        return None


def local_head(directory=None):
    d = directory or repo_dir()
    try:
        r = subprocess.run(["git", "-C", d, "rev-parse", "HEAD"],
                           capture_output=True, text=True, timeout=15)
        return (r.stdout.strip() or None) if r.returncode == 0 else None
    except Exception:
        return None


def check_status(http_get=None, directory=None):
    """{'status': git|current|outdated|unknown, 'local': sha, 'remote': sha}."""
    d = directory or repo_dir()
    if not is_git_install(d):
        return {"status": "git", "local": None, "remote": None}
    local = local_head(d)
    remote = remote_head(http_get)
    if not local or not remote:
        return {"status": "unknown", "local": local, "remote": remote}
    return {"status": "current" if local == remote else "outdated",
            "local": local, "remote": remote}


def update_command(directory=None):
    d = directory or repo_dir()
    if is_git_install(d):
        return ["git", "-C", d, "pull", "--ff-only", "origin", "main"]
    return [sys.executable, "-m", "pip", "install", "--upgrade",
            "--force-reinstall", "git+" + GIT_URL]


def run_update(runner=None, directory=None):
    """(ok, salida). `runner` permite inyectar subprocess.run en tests."""
    cmd = update_command(directory)
    try:
        r = (runner or subprocess.run)(cmd, capture_output=True, text=True,
                                       timeout=300)
        msg = ((r.stdout or "") + (r.stderr or "")).strip() or "(sin salida)"
        return r.returncode == 0, msg
    except Exception as e:
        return False, str(e)


def restart():
    os.execv(sys.executable, [sys.executable] + sys.argv)
