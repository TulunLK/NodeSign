"""Recorrido recursivo de GROUP / contenedores con opacidad y coordenadas."""
import base64
import os
import shutil
import tempfile
import unittest

from d2f import comp as C
from d2f.comp import generate_comp
from d2f.model import build_manifest, collect_units

PNG_1PX = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8"
    "z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


class FakeMCP:
    def __init__(self, frame, children):
        self.frame = frame
        self.children = children
        self.nodes = {}

        def idx(nodes):
            for n in nodes:
                self.nodes[n["id"]] = n
                idx(n.get("children") or [])
        idx(children)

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


FRAME = {
    "id": 1, "name": "Escena 1", "type": "FRAME",
    "width": 1080, "height": 1920, "clip": True,
    "absoluteBounds": {"x": 0, "y": 0, "width": 1080, "height": 1920},
    "fills": [{"type": "solid", "color": "#000000", "visible": True}],
}

CHILDREN = [
    {"id": 10, "name": "Avatar", "type": "GROUP", "opacity": 0.5,
     "visible": True,
     "absoluteBounds": {"x": 100, "y": 200, "width": 400, "height": 400},
     "children": [
         {"id": 11, "name": "Foto", "type": "RECTANGLE",
          "visible": True,
          "absoluteBounds": {"x": 120, "y": 220, "width": 100, "height": 50},
          "fills": [{"type": "solid", "color": "#FF0000", "visible": True}]},
         {"id": 12, "name": "Texto 2", "type": "GROUP", "opacity": 0.5,
          "visible": True,
          "absoluteBounds": {"x": 140, "y": 300, "width": 300, "height": 80},
          "children": [
              {"id": 13, "name": "Etiqueta", "type": "TEXT",
               "characters": "Hola", "fontFamily": "Inter",
               "fontStyle": "Regular", "fontSize": 40, "visible": True,
               "absoluteBounds": {"x": 150, "y": 320,
                                  "width": 200, "height": 60},
               "fills": [{"type": "solid", "color": "#FFFFFF",
                          "visible": True}]},
          ]},
     ]},
    {"id": 20, "name": "Oculto", "type": "GROUP", "visible": False,
     "absoluteBounds": {"x": 0, "y": 0, "width": 1080, "height": 1920},
     "children": [
         {"id": 21, "name": "NoVisible", "type": "TEXT",
          "characters": "NO", "fontFamily": "Inter",
          "fontStyle": "Regular", "fontSize": 40, "visible": True,
          "absoluteBounds": {"x": 10, "y": 10, "width": 100, "height": 40},
          "fills": [{"type": "solid", "color": "#FFFFFF", "visible": True}]},
     ]},
]


class GroupsRecursiveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d2f-groups-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.fake = FakeMCP(FRAME, CHILDREN)
        self.man, _w = build_manifest(self.fake, "/tmp/x.figcraft", FRAME,
                                      self.tmp)

    def test_hijos_de_grupos_anidados_extraidos(self):
        ids = [u["id"] for u in collect_units(self.fake, 1)]
        self.assertEqual(ids, [11, 13])  # Visible False no entra
        names = [l["name"] for l in self.man["layers"]]
        self.assertIn("Avatar / Foto", names)
        self.assertIn("Avatar / Texto 2 / Etiqueta", names)
        self.assertNotIn("NoVisible", " ".join(names))
        tipos = {l["figma_type"] for l in self.man["layers"]}
        self.assertEqual(tipos, {"RECTANGLE", "TEXT"})

    def test_opacidad_acumulada(self):
        by = {l["figma_id"]: l for l in self.man["layers"]}
        self.assertAlmostEqual(by["11"]["opacity"], 0.5)
        self.assertAlmostEqual(by["13"]["opacity"], 0.25)

    def test_coordenadas_reales_en_el_comp(self):
        old = C.CENTER_POSITIONS
        C.CENTER_POSITIONS = False
        try:
            path = generate_comp(self.man, self.tmp, log=lambda *_a: None)
        finally:
            C.CENTER_POSITIONS = old
        with open(path, encoding="utf-8") as f:
            text = f.read()
        by = {l["figma_id"]: l for l in self.man["layers"]}
        foto = by["11"]
        self.assertEqual((foto["center_x"], foto["center_y"]), (170.0, 245.0))
        # Center normalizado de Fusion: x/fw, 1 - y/fh
        cx = round(170.0 / 1080.0, 6)
        cy = round(1 - 245.0 / 1920.0, 6)
        self.assertIn("Center = Input { Value = { %s, %s } }" % (cx, cy),
                      text)
        et = by["13"]
        self.assertEqual((et["center_x"], et["center_y"]), (250.0, 350.0))
        tx = round(250.0 / 1080.0, 6)
        ty = round(1 - 350.0 / 1920.0, 6)
        self.assertIn("Center = Input { Value = {%s, %s} }" % (tx, ty),
                      text)

    def test_coordenadas_relativas_al_padre_sin_absolutebounds(self):
        # sin absoluteBounds: el hijo guarda x/y relativos al grupo padre
        frame2 = {"id": 2, "name": "F", "type": "FRAME",
                  "width": 500, "height": 500,
                  "absoluteBounds": {"x": 10, "y": 20,
                                     "width": 500, "height": 500}}
        kids = [
            {"id": 30, "name": "G", "type": "GROUP", "visible": True,
             "x": 100, "y": 50, "width": 200, "height": 200,
             "children": [
                 {"id": 31, "name": "Hijo", "type": "RECTANGLE",
                  "visible": True, "x": 10, "y": 20,
                  "width": 40, "height": 30,
                  "fills": [{"type": "solid", "color": "#00FF00",
                             "visible": True}]},
             ]},
        ]
        fake = FakeMCP(frame2, kids)
        man, _w = build_manifest(fake, "/tmp/r.figcraft", frame2,
                                 tempfile.mkdtemp(prefix="d2f-rel-"))
        self.addCleanup(shutil.rmtree, man["outdir"], True) if man.get("outdir") else None
        lay = man["layers"][0]
        # coordenadas relativas al origen del frame (el frame no tiene x/y)
        # x = 100(grupo) + 10(hijo) + 20(mitad); y = 50 + 20 + 15
        self.assertEqual(lay["center_x"], 100 + 10 + 20)
        self.assertEqual(lay["center_y"], 50 + 20 + 15)


if __name__ == "__main__":
    unittest.main()
