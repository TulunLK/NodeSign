"""Documentación Markdown de las macros instaladas ("Atom to Markdown" local).

Genera una ficha por macro con su rol, el archivo .setting del que sale, la
tabla de controles expuestos (con su nodo interno, default y rango) y cómo
usarla desde design2fusion. No redistribuye la macro: el .setting se lee del
equipo donde está instalada.
"""
import os

from .comp import available_presets, macro_param_index, preset_info


def _num(v):
    """0.15 -> '0.15', 1.0 -> '1'."""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def macro_markdown(preset):
    """Ficha Markdown de una macro. Lanza ValueError si no está instalada."""
    info = preset_info(preset)
    if not info:
        raise ValueError("preset desconocido o no instalado: %r" % preset)
    idx = macro_param_index(preset)
    lines = ["# %s" % info["file"], ""]
    lines += ["| Campo | Valor |", "| --- | --- |",
              "| Preset (CLI) | `%s` |" % preset,
              "| Rol | %s |" % ("texto" if info["role"] == "text" else "efecto"),
              "| Origen | %s |" % ("descubierta (Resolve/Reactor/Kartaverse)"
                                   if info.get("discovered") else "registro"),
              "| Archivo | `%s` |" % (info.get("path") or "no instalada"), ""]

    if idx:
        lines += ["## Controles expuestos", "",
                  "| Control | Nodo interno | Input | Default | Rango |",
                  "| --- | --- | --- | --- | --- |"]
        for name in sorted(idx):
            d = idx[name]
            rng = ""
            if "minscale" in d and "maxscale" in d:
                rng = "%s – %s" % (_num(d["minscale"]), _num(d["maxscale"]))
            lines.append("| %s | %s | %s | %s | %s |" % (
                name, d.get("tool", ""), d.get("input", ""),
                _num(d["default"]) if "default" in d else "", rng))
    else:
        lines += ["## Controles expuestos", "",
                  "_(el .setting no declara `InstanceInput`)_"]

    if info["role"] == "text":
        lines += ["", "## Uso", "", "```bash",
                  "design2fusion diseno.figcraft --frame \"Slide\" --text-anim %s"
                  % preset, "```"]
    else:
        example = ""
        for name in sorted(idx):
            if name != "MainInput1" and "." not in idx[name].get("input", "."):
                default = idx[name].get("default")
                example = " --effect-param %s=%s" % (
                    name, _num(default) if default is not None else "1")
                break
        lines += ["", "## Uso", "", "```bash",
                  "design2fusion diseno.figcraft --frame \"Slide\" --effect %s%s"
                  % (preset, example), "",
                  "# todos los controles de la tabla:",
                  "design2fusion --list-macro-params %s" % preset, "```",
                  "", "## Inyección", "",
                  "El nodo de la capa se conecta a la entrada `MainInput1` del "
                  "grupo (en su tool interno, p. ej. `PipeRouter1.Input`) y los "
                  "`--effect-param` escriben en el tool interno del control "
                  "(`NGBC.Gain` para `Intensity`)."]

    return "\n".join(lines) + "\n"


def write_macro_docs(preset, outdir):
    """Escribe `<outdir>/<preset>.md` y devuelve la ruta."""
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, preset + ".md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(macro_markdown(preset))
    return path


def doc_slugs():
    """Slugs de todas las macros instaladas (registro + descubiertas)."""
    return [p["preset"] for p in available_presets() if p.get("path")]
