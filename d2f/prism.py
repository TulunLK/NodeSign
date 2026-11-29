import subprocess
import os

def run_prism(src, out_dir):
    """Llama a ~/.local/bin/prism2fusion."""
    prism_bin = os.path.expanduser("~/.local/bin/prism2fusion")
    if not os.path.exists(prism_bin):
        raise RuntimeError("No se encuentra el script prism2fusion en ~/.local/bin/")
    
    # Construir el comando
    cmd = [prism_bin, src, "-o", out_dir]
    
    # Ejecutar
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"prism2fusion falló:\n{r.stderr}")
    return r.stdout
