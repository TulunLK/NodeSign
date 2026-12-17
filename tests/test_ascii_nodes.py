"""Comp de Escena 1: identificadores ASCII y saltos de línea escapados."""
import base64
import os
import re
import shutil
import tempfile
import unittest

from d2f.comp import generate_comp, lua_q, node_name
from d2f.model import build_manifest

PNG_1PX = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8"
    "z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")

IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
NODE = re.compile(r"^\t\t([A-Za-z_][A-Za-z0-9_]*) = ", re.M)


class FakeMCP:
    def __init__(self, frame, children):
        self.frame = frame
        self.children = children
        self.nodes = {c["id"]: c for c in children}
        for c in children:
            for g in c.get("children") or []:
                self.nodes[g["id"]] = g

    def call(self, tool, **kw):
        if tool in ("open_file", "undo"):
            return {}
        if tool == "inspect_document":
            return {"images": 1}
        if tool == "get_node":
            if kw["id"] == self.frame["id"]:
                return dict(self.frame, children=self.children)
            return self.nodes[kw["id"]]
        if tool == "set_properties":
            return {}
        if tool == "export":
            with open(kw["path"], "wb") as f:
                f.write(PNG_1PX)
            return {}
        raise AssertionError("llamada inesperada: %s" % tool)


def _bounds(x, y, w, h):
    return {"x": x, "y": y, "width": w, "height": h}


def _text(nid, name, x, y, w, h, chars):
    return {
        "id": nid, "name": name, "type": "TEXT",
        "characters": chars,
        "fontFamily": "Inter", "fontStyle": "Regular", "fontSize": 90,
        "visible": True, "absoluteBounds": _bounds(x, y, w, h),
        "fills": [{"type": "solid", "color": "#FFFFFF", "visible": True}],
    }


FRAME = {
    "id": 70, "name": "Escena 1", "type": "FRAME",
    "width": 1080, "height": 1920, "clip": True,
    "absoluteBounds": _bounds(0, 0, 1080, 1920),
    "fills": [{"type": "solid", "color": "#000000", "visible": True}],
}

CHILDREN = [
    {"id": 205, "name": "Lineas Verticales", "type": "GROUP",
     "visible": True, "absoluteBounds": _bounds(0, 0, 1080, 1920),
     "fills": [], "effects": []},
    {"id": 198, "name": "Líneas Horizontales", "type": "GROUP",
     "visible": True, "absoluteBounds": _bounds(0, 1400, 1080, 300),
     "fills": [], "effects": []},
    {"id": 169, "name": "Avatar", "type": "GROUP", "visible": True,
     "absoluteBounds": _bounds(700, 1400, 300, 300),
     "fills": [], "effects": [], "children": [
         {"id": 168, "name": "Círculo Ávatar", "type": "ELLIPSE",
          "visible": True, "absoluteBounds": _bounds(700, 1400, 300, 300),
          "fills": [{"type": "solid", "color": "#FF0000", "visible": True}]},
     ]},
    {"id": 210, "name": "Boton 2", "type": "GROUP", "visible": True,
     "absoluteBounds": _bounds(100, 200, 500, 120),
     "fills": [], "effects": [], "children": [
         {"id": 211, "name": "¿PUBLICAR MÁS SIN MOSTRAR? — Botón",
          "type": "TEXT", "characters": "¿PUBLICAR MÁS SIN MOSTRAR?",
          "fontFamily": "Inter", "fontStyle": "Bold", "fontSize": 60,
          "visible": True, "absoluteBounds": _bounds(120, 220, 450, 70),
          "fills": [{"type": "solid", "color": "#FFFFFF",
                     "visible": True}]},
     ]},
    _text(209, "Sin Rostro", 100, 600, 500, 200, "SÍN \nROSTRO"),
    _text(212, "Línea con tilde", 100, 900, 500, 100, "TU CARÁ?"),
]


class CompAsciiTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d2f-ascii-")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def _comp(self):
        fake = FakeMCP(FRAME, CHILDREN)
        man, _warn = build_manifest(fake, "/tmp/x.figcraft", FRAME, self.tmp)
        path = generate_comp(man, self.tmp, log=lambda *_a: None)
        with open(path, encoding="utf-8") as f:
            return f.read(), man

    def test_nombres_de_nodo_ascii_y_unicos(self):
        self.assertEqual(node_name("¿PUBLICAR MÁS SIN MOSTRAR?"),
                         "PUBLICAR_MAS_SIN_MOSTRAR")
        self.assertEqual(node_name("Línea Ávatar"), "Linea_Avatar")
        self.assertEqual(node_name("2 Boton"), "N_2_Boton")
        text, _man = self._comp()
        names = NODE.findall(text)
        self.assertGreaterEqual(len(names), 4)
        for n in names:
            self.assertRegex(n, IDENT)
        self.assertEqual(len(names), len(set(names)))

    def test_textos_y_grupos_anidados_se_extraen(self):
        _text_comp, man = self._comp()
        textos = [l.get("text", {}).get("content")
                  for l in man["layers"] if l.get("text")]
        self.assertIn("¿PUBLICAR MÁS SIN MOSTRAR?", textos)
        self.assertIn("SÍN \nROSTRO", textos)
        names = [l["name"] for l in man["layers"]]
        # los grupos sin relleno se recorren: sus hijos son capas propias
        self.assertIn("Avatar / Círculo Ávatar", names)
        self.assertIn("Boton 2 / ¿PUBLICAR MÁS SIN MOSTRAR? — Botón", names)
        self.assertNotIn("Lineas Verticales", names)
        self.assertFalse([l for l in man["layers"] if l.get("png")])
        text, _ = self._comp()
        for nodo in ("Avatar_Circulo_Avatar",
                     "Boton_2_PUBLICAR_MAS_SIN_MOSTRAR_Boton", "Sin_Rostro"):
            self.assertIn("\t\t%s = " % nodo, text)

    def test_saltos_de_linea_escapados_y_llaves_balanceadas(self):
        text, _man = self._comp()
        self.assertIn('Value = "SÍN \\nROSTRO"', text)
        self.assertNotIn('Value = "SÍN \nROSTRO"', text)
        for i, line in enumerate(text.splitlines(), 1):
            self.assertEqual(line.count('"') % 2, 0,
                             "comillas impares en línea %d: %s" % (i, line))
        self.assertEqual(text.count("{"), text.count("}"))
        self.assertIn('ActiveTool = "', text)
        self.assertRegex(lua_q("a\nb\t\"c\""), r'^"a\\nb\\t\\"c\\""$')


if __name__ == "__main__":
    unittest.main()
