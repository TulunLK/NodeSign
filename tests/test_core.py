"""Tests sin FigCraft: solo emisión de .comp, kit y utilidades."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("D2F_FONTS_JSON", os.path.join(
    tempfile.gettempdir(), "d2f-sin-calibracion.json"))
os.environ.setdefault("D2F_NO_AUTO_FONTS", "1")  # sin métricas en tests

from d2f.comp import (_hex_of, generate_comp, lua_q, node_name,  # noqa: E402
                      text_tracking)
from d2f import fontdb  # noqa: E402
from d2f.model import slug  # noqa: E402
import d2f.calib as CAL  # noqa: E402
from d2f.settings import KIT, write_kit  # noqa: E402

HAVE_IM = bool(shutil.which("convert") or shutil.which("magick"))


def balanced(text):
    pairs = {"{": "}", "(": ")", "[": "]"}
    closers = set(pairs.values())
    stack = []
    for ch in text:
        if ch in pairs:
            stack.append(pairs[ch])
        elif ch in closers:
            if not stack or stack.pop() != ch:
                return False
    return not stack


def tiny_png(path):
    exe = shutil.which("magick") or "convert"
    subprocess.run([exe, "-size", "20x10", "xc:red", path], check=True,
                   capture_output=True)


@unittest.skipUnless(HAVE_IM, "necesita ImageMagick para los PNG de prueba")
class CompTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="d2f-test-")
        os.makedirs(os.path.join(self.dir, "capas"))
        tiny_png(os.path.join(self.dir, "capas", "01_panel.png"))
        tiny_png(os.path.join(self.dir, "capas", "01_panel_mask.png"))
        tiny_png(os.path.join(self.dir, "capas", "02_texto.png"))
        self.manifest = {
            "source": {"file_key": "t.figcraft", "frame_id": "3",
                       "frame_name": "Slide 16:9 - 1"},
            "frame": {"width": 1920.0, "height": 1080.0, "background_fill": None},
            "layers": [
                {"name": "Panel", "figma_id": "5", "figma_type": "RECTANGLE",
                 "z": 0, "opacity": 1, "width": 240.0, "height": 64.0,
                 "center_x": 1001.0, "center_y": 227.0, "rotation_deg": 0,
                 "blend_mode": "normal", "png": "capas/01_panel.png",
                 "png_rect": {"x": 881.0, "y": 195.0, "w": 240.0, "h": 64.0},
                 "corner_radius": 32.0,
                 "glass": {"radius": 8.0, "mask": "capas/01_panel_mask.png",
                           "figma_glass_effect": True}},
                {"name": "REPRODUCIR", "figma_id": "6", "figma_type": "TEXT",
                 "z": 1, "opacity": 1, "width": 110.0, "height": 18.0,
                 "center_x": 1001.0, "center_y": 227.0, "rotation_deg": 0,
                 "blend_mode": "normal", "png": "capas/02_texto.png",
                 "png_rect": {"x": 946.0, "y": 218.0, "w": 110.0, "h": 18.0},
                 "text": {"content": "REPRODUCIR", "font_family": "Inter",
                          "font_style": "Bold", "font_size_px": 17.0,
                          "color": "#FFFFFF@100%", "align_h": "center",
                          "align_v": "center", "line_height_px": 20.4,
                          "letter_spacing": 0.34}},
            ],
        }

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_comp_nodos_sueltos(self):
        path = generate_comp(self.manifest, self.dir, log=lambda m: None)
        with open(path) as f:
            text = f.read()
        self.assertTrue(balanced(text), "llaves desbalanceadas en el .comp")
        # la capa de vidrio estrena la cadena "Liquid Glass" completa
        self.assertIn("PanelBackdrop = PipeRouter", text)
        self.assertIn("PanelFrost = Blur", text)
        self.assertIn("PanelLens = RectangleMask", text)
        self.assertIn("Instance_PanelLens = RectangleMask", text)
        self.assertIn("PanelDisplace = Displace", text)
        self.assertIn("PanelRimRing = RectangleMask", text)
        self.assertIn("Panel = Merge", text)
        self.assertIn('Source = "Mask"', text)
        self.assertNotIn("PanelSoftGlow", text)
        self.assertIn("REPRODUCIR = TextPlus", text)
        self.assertIn('ActiveTool = "Panel"', text)
        # el vidrio ya no rasteriza: no debe quedar ningún EXR de esa capa
        self.assertFalse(os.path.isfile(os.path.join(self.dir, "fusion", "01_panel.exr")))

    def test_textplus_en_el_comp(self):
        path = generate_comp(self.manifest, self.dir, log=lambda m: None)
        with open(path) as f:
            text = f.read()
        self.assertIn("REPRODUCIR = TextPlus", text)
        self.assertIn('StyledText = Input { Value = "REPRODUCIR" }', text)
        self.assertIn('Font = Input { Value = "Inter" }', text)
        self.assertIn('Style = Input { Value = "Bold" }', text)
        # el texto se edita en Fusion: no debe haber PNG de texto en el comp
        self.assertNotIn("02_texto.exr", text)
        # centro normalizado de la capa de texto
        self.assertIn("Center = Input { Value = {0.5, 0.5} }", text)
        

    def test_efecto_sobre_loader(self):
        install_macro(self, "Neo Glow - Starter Pack.setting", NEO_MACRO)
        path = generate_comp(self.manifest, self.dir, log=lambda m: None,
                             effect="neo-glow")
        with open(path) as f:
            text = f.read()
        self.assertTrue(balanced(text), "llaves desbalanceadas en el .comp")
        self.assertIn("PanelNeoGlow = MacroOperator {", text)
        self.assertIn('Input = Input { SourceOp = "Panel", Source = "Output" }',
                      text)
        # el nodo principal sigue siendo el activo
        self.assertIn('ActiveTool = "Panel"', text)

    def test_auto_detecta_glow(self):
        install_macro(self, "Neo Glow - Starter Pack.setting", NEO_MACRO)
        manifest = json.loads(json.dumps(self.manifest))
        manifest["layers"][0]["effects"] = [{"type": "glow", "radius": 4}]
        path = generate_comp(manifest, self.dir, log=lambda m: None,
                             effect="auto")
        with open(path) as f:
            text = f.read()
        self.assertTrue(balanced(text))
        self.assertIn("PanelNeoGlow = MacroOperator {", text)
        # la capa de texto no trae efectos en el diseño
        self.assertNotIn("REPRODUCIRNeoGlow", text)

    def test_efecto_ausente_avisa(self):
        d = tempfile.mkdtemp(prefix="d2f-vacio-")
        self.addCleanup(shutil.rmtree, d, True)
        import d2f.comp as C
        old = C.MACRO_DIRS
        C.MACRO_DIRS = (d,)
        self.addCleanup(setattr, C, "MACRO_DIRS", old)
        avisos = []
        path = generate_comp(self.manifest, self.dir, log=avisos.append,
                             effect="neo-glow")
        with open(path) as f:
            text = f.read()
        self.assertTrue(balanced(text))
        self.assertNotIn("PanelNeoGlow", text)
        self.assertTrue(any("no está instalado" in a for a in avisos))


def install_macro(case, filename, text):
    """Instala un .setting falso en un MACRO_DIRS temporal."""
    import d2f.comp as C
    d = tempfile.mkdtemp(prefix="d2f-macro-")
    case.addCleanup(shutil.rmtree, d, True)
    os.makedirs(os.path.join(d, "Macros"))
    with open(os.path.join(d, "Macros", filename), "w") as f:
        f.write(text)
    old = C.MACRO_DIRS
    C.MACRO_DIRS = (d,)
    case.addCleanup(setattr, C, "MACRO_DIRS", old)
    return C


NEO_MACRO = """{
\tTools = ordered() {
\t\tNeoGlow = MacroOperator {
\t\t\tCtrlWZoom = false,
\t\t\tInputs = ordered() {
\t\t\t\tMainInput1 = InstanceInput { SourceOp = "PipeRouter1", Source = "Input", },
\t\t\t\tIntensity = InstanceInput { SourceOp = "NGBC", Source = "Gain", Default = 0.15, },
\t\t\t\tRadius = InstanceInput { SourceOp = "MasterBlur", Source = "Radius", Default = 1, MinScale = 0.1, MaxScale = 3, },
\t\t\t},
\t\t\tOutputs = { MainOutput1 = InstanceOutput { SourceOp = "Final", Source = "Output", } },
\t\t\tTools = ordered() {
\t\t\t\tPipeRouter1 = PipeRouter {
\t\t\t\t\tCtrlWShown = false,
\t\t\t\t\tViewInfo = PipeRouterInfo { Pos = { 0, 0 } },
\t\t\t\t},
\t\t\t\tNGBC = BrightnessContrast {
\t\t\t\t\tInputs = {
\t\t\t\t\t\tGain = Input { Value = 1, },
\t\t\t\t\t},
\t\t\t\t\tViewInfo = OperatorInfo { Pos = { 0, 60 } },
\t\t\t\t},
\t\t\t\tMasterBlur = Blur {
\t\t\t\t\tInputs = {
\t\t\t\t\t\tRadius = Input { Value = 1, },
\t\t\t\t\t},
\t\t\t\t\tViewInfo = OperatorInfo { Pos = { 0, 120 } },
\t\t\t\t},
\t\t\t\tFinal = Merge {
\t\t\t\t\tInputs = {
\t\t\t\t\t\tBackground = Input { SourceOp = "MasterBlur", Source = "Output", },
\t\t\t\t\t},
\t\t\t\t\tViewInfo = OperatorInfo { Pos = { 0, 180 } },
\t\t\t\t},
\t\t\t}
\t\t}
\t},
\tActiveTool = "NeoGlow"
}
"""


class PresetTest(unittest.TestCase):
    """Inyección de macros de Reactor sin depender de que estén instaladas."""

    MACRO = """{
\tTools = ordered() {
\t\tScaleIn = GroupOperator {
\t\t\tInputs = ordered() {
\t\t\t\tStyledText = InstanceInput { SourceOp = "Template", Source = "StyledText", Page = "Controls", },
\t\t\t\tSize = InstanceInput { SourceOp = "Template", Source = "Size", Page = "Controls", Default = 0.08, },
\t\t\t},
\t\t\tOutputs = { MainOutput1 = InstanceOutput { SourceOp = "Template", Source = "Output", } },
\t\t\tTools = ordered() {
\t\t\t\tTemplate = TextPlus {
\t\t\t\t\tInputs = {
\t\t\t\t\t\tGlobalOut = Input { Value = 149, },
\t\t\t\t\t\tWidth = Input { Value = 1920, },
\t\t\t\t\t\tHeight = Input { Value = 1080, },
\t\t\t\t\t\tStyledText = Input { Value = "Scale In", },
\t\t\t\t\t\tFont = Input { Value = "Open Sans", },
\t\t\t\t\t\tStyle = Input { Value = "Bold", },
\t\t\t\t\t\tVerticalJustificationNew = Input { Value = 3, },
\t\t\t\t\t},
\t\t\t\t\tViewInfo = OperatorInfo { Pos = { 0, 16.5 } },
\t\t\t\t},
\t\t\t}
\t\t}
\t},
\tActiveTool = "ScaleIn"
}
"""

    LAYER = {
        "name": "REPRODUCIR", "center_x": 1001.0, "center_y": 227.0,
        "rotation_deg": 0,
        "text": {"content": "REPRODUCIR", "font_family": "Inter",
                 "font_style": "Bold", "font_size_px": 17.0,
                 "color": "#FFFFFF@100%"},
    }

    def _with_macro(self):
        import d2f.comp as C
        d = tempfile.mkdtemp(prefix="d2f-macro-")
        self.addCleanup(shutil.rmtree, d, True)
        os.makedirs(os.path.join(d, "Macros"))
        with open(os.path.join(d, "Macros", "Scale In.setting"), "w") as f:
            f.write(self.MACRO)
        old = C.MACRO_DIRS
        C.MACRO_DIRS = (d,)
        self.addCleanup(setattr, C, "MACRO_DIRS", old)
        return C

    def test_inyecta_groupoperator(self):
        C = self._with_macro()
        block = C.anim_text_block("scale-in", self.LAYER, 1920.0, 1080.0, "Titulo")
        self.assertTrue(balanced(block), "llaves desbalanceadas")
        self.assertTrue(block.lstrip("\t").startswith("Titulo = GroupOperator {"))
        self.assertIn('StyledText = Input { Value = "REPRODUCIR" }', block)
        self.assertIn('Font = Input { Value = "Inter" }', block)
        self.assertIn("Size = Input { Value = 0.013009 }", block)  # 17/(1080*1.21)
        self.assertIn("Center = Input { Value = { 0.521354, 0.789815 } }", block)
        self.assertIn("Blue1 = Input { Value = 1.0 }", block)
        self.assertNotIn("GlobalOut", block)

    def test_preset_ausente_cae_en_textplus(self):
        import d2f.comp as C
        d = tempfile.mkdtemp(prefix="d2f-vacio-")
        self.addCleanup(shutil.rmtree, d, True)
        old = C.MACRO_DIRS
        C.MACRO_DIRS = (d,)
        self.addCleanup(setattr, C, "MACRO_DIRS", old)
        manifest = {
            "source": {"frame_name": "Slide"},
            "frame": {"width": 1920.0, "height": 1080.0},
            "layers": [dict(self.LAYER, z=0, opacity=1, width=110.0,
                            height=18.0, figma_type="TEXT",
                            png="capas/02_texto.png",
                            png_rect={"x": 0, "y": 0, "w": 1, "h": 1},
                            blend_mode="normal")],
        }
        with tempfile.TemporaryDirectory() as out:
            avisos = []
            path = generate_comp(manifest, out, log=avisos.append,
                                 text_anim="scale-in")
            with open(path) as f:
                text = f.read()
        self.assertTrue(balanced(text))
        self.assertIn("REPRODUCIR = TextPlus", text)
        self.assertTrue(any("no está instalado" in a for a in avisos))


class MacroInjectTest(unittest.TestCase):
    """Inyección de una macro de efectos (MacroOperator) de Reactor."""

    LAYER = {"name": "Panel", "center_x": 1001.0, "center_y": 227.0,
             "rotation_deg": 0, "png": "capas/01_panel.png",
             "png_rect": {"x": 0, "y": 0, "w": 1, "h": 1}}

    def test_conecta_y_parametriza(self):
        C = install_macro(self, "Neo Glow - Starter Pack.setting", NEO_MACRO)
        block = C.inject_macro("neo-glow", self.LAYER, 1920.0, 1080.0,
                               "PanelNeoGlow", source="Panel",
                               params={"Intensity": 0.4})
        self.assertIsNotNone(block)
        self.assertTrue(balanced(block), "llaves desbalanceadas")
        self.assertTrue(block.lstrip("\t").startswith(
            "PanelNeoGlow = MacroOperator {"))
        # la entrada de imagen se cablea en el tool interno del InstanceInput
        self.assertIn('Input = Input { SourceOp = "Panel", Source = "Output" }',
                      block)
        self.assertIn("Gain = Input { Value = 0.4 }", block)
        # el mapeo del macro queda intacto
        self.assertIn("Intensity = InstanceInput", block)
        self.assertIn("Radius = Input { Value = 1, }", block)

    def test_macro_controls(self):
        C = install_macro(self, "Neo Glow - Starter Pack.setting", NEO_MACRO)
        self.assertEqual(C.macro_controls("neo-glow"),
                         {"MainInput1": ("PipeRouter1", "Input"),
                          "Intensity": ("NGBC", "Gain"),
                          "Radius": ("MasterBlur", "Radius")})
        idx = C.macro_param_index("neo-glow")
        self.assertEqual(idx["Intensity"]["default"], 0.15)
        self.assertEqual(idx["Radius"]["minscale"], 0.1)
        self.assertEqual(idx["Radius"]["maxscale"], 3.0)


class DiscoveryTest(unittest.TestCase):
    """Macros instaladas fuera del registro (Reactor/Kartaverse) y sus fichas."""

    GLOW = """{
\tTools = ordered() {
\t\tKartoGlow = MacroOperator {
\t\t\tInputs = ordered() {
\t\t\t\tMainInput1 = InstanceInput { SourceOp = "PipeRouter1", Source = "Input", },
\t\t\t\tIntensity = InstanceInput { SourceOp = "NGBC", Source = "Gain", Default = 0.2, },
\t\t\t},
\t\t\tTools = ordered() {
\t\t\t\tPipeRouter1 = PipeRouter { ViewInfo = OperatorInfo { Pos = { 0, 0 } }, },
\t\t\t\tNGBC = BrightnessContrast {
\t\t\t\t\tInputs = { Gain = Input { Value = 0.2, }, },
\t\t\t\t\tViewInfo = OperatorInfo { Pos = { 0, 40 } },
\t\t\t\t},
\t\t\t}
\t\t}
\t},
\tActiveTool = "KartoGlow"
}
"""

    TEXT = """{
\tTools = ordered() {
\t\tKartoText = GroupOperator {
\t\t\tInputs = ordered() {
\t\t\t\tStyledText = InstanceInput { SourceOp = "Template", Source = "StyledText", },
\t\t\t},
\t\t\tTools = ordered() {
\t\t\t\tTemplate = TextPlus { Inputs = { StyledText = Input { Value = "hola", }, }, },
\t\t\t}
\t\t}
\t},
\tActiveTool = "KartoText"
}
"""

    LAYER = {"name": "Panel", "center_x": 960.0, "center_y": 540.0,
             "rotation_deg": 0, "png": "capas/01_panel.png",
             "png_rect": {"x": 0, "y": 0, "w": 1, "h": 1}}

    def _setup(self):
        import d2f.comp as C
        d = tempfile.mkdtemp(prefix="d2f-disc-")
        self.addCleanup(shutil.rmtree, d, True)
        files = {"Karto Glow.setting": self.GLOW,
                 "Karto Text.setting": self.TEXT,
                 "Neo Glow - Starter Pack.setting": self.GLOW}
        for name, body in files.items():
            with open(os.path.join(d, name), "w") as f:
                f.write(body)
        old = C.MACRO_DIRS
        C.MACRO_DIRS = (d,)
        self.addCleanup(setattr, C, "MACRO_DIRS", old)
        self.addCleanup(setattr, C, "_DISCOVERED", None)
        C._DISCOVERED = None
        return C

    def test_descubre_solo_con_entrada_de_imagen(self):
        C = self._setup()
        found = C.discover_macros(refresh=True)
        self.assertEqual(sorted(found), ["karto-glow"])
        self.assertEqual(found["karto-glow"]["role"], "effect")
        self.assertTrue(found["karto-glow"]["discovered"])
        self.assertEqual(found["karto-glow"]["file"], "Karto Glow")

    def test_preset_info_distingue_registro(self):
        C = self._setup()
        self.assertFalse(C.preset_info("neo-glow")["discovered"])
        self.assertTrue(C.preset_info("karto-glow")["discovered"])
        self.assertIsNone(C.preset_info("no-existe"))

    def test_inyecta_descubierta(self):
        C = self._setup()
        self.assertIn("karto-glow",
                      [p["preset"] for p in C.available_presets()])
        block = C.inject_macro("karto-glow", self.LAYER, 1920.0, 1080.0,
                               "PanelKartoGlow", source="Panel",
                               params={"Intensity": 0.55})
        self.assertIsNotNone(block)
        self.assertTrue(balanced(block))
        self.assertTrue(block.lstrip("\t").startswith(
            "PanelKartoGlow = MacroOperator {"))
        self.assertIn('Input = Input { SourceOp = "Panel", Source = "Output" }',
                      block)
        self.assertIn("Gain = Input { Value = 0.55 }", block)

    @unittest.skipUnless(HAVE_IM, "necesita ImageMagick para el EXR")
    def test_comp_con_efecto_descubierto(self):
        C = self._setup()
        manifest = {
            "source": {"frame_name": "Slide"},
            "frame": {"width": 1920.0, "height": 1080.0},
            "layers": [dict(self.LAYER, z=0, opacity=1, width=100.0,
                            height=50.0, figma_type="RECTANGLE",
                            blend_mode="normal")],
        }
        with tempfile.TemporaryDirectory() as out:
            os.makedirs(os.path.join(out, "capas"))
            tiny_png(os.path.join(out, "capas", "01_panel.png"))
            path = generate_comp(manifest, out, log=lambda m: None,
                                 effect="karto-glow",
                                 effect_params={"Intensity": 0.7})
            with open(path) as f:
                text = f.read()
        self.assertTrue(balanced(text))
        self.assertIn("PanelKartoGlow = MacroOperator", text)
        self.assertIn("Gain = Input { Value = 0.7 }", text)

    def test_ficha_markdown(self):
        from d2f.docs import doc_slugs, macro_markdown, write_macro_docs
        C = self._setup()
        md = macro_markdown("karto-glow")
        self.assertIn("# Karto Glow", md)
        self.assertIn("| Intensity | NGBC | Gain | 0.2 |", md)
        self.assertIn("--effect karto-glow --effect-param Intensity=0.2", md)
        self.assertIn("karto-glow", doc_slugs())
        with tempfile.TemporaryDirectory() as out:
            path = write_macro_docs("karto-glow", out)
            self.assertTrue(os.path.isfile(path))
            self.assertTrue(path.endswith("karto-glow.md"))

    def test_effect_choices_de_la_ui(self):
        from d2f.cli import effect_choices
        self._setup()
        choices = dict(effect_choices())
        self.assertEqual(choices["none"], "Sin efecto")
        self.assertEqual(choices["auto"], "Auto (según el diseño)")
        self.assertEqual(choices["karto-glow"], "Karto Glow")
        self.assertEqual(choices["neo-glow"], "Neo Glow - Starter Pack (Reactor)")

    def test_reactor_repos(self):
        import d2f.comp as C
        d = tempfile.mkdtemp(prefix="d2f-reactor-")
        self.addCleanup(shutil.rmtree, d, True)
        path = os.path.join(d, "Reactor.json")
        with open(path, "w") as f:
            json.dump({"Repos": {"_Kartaverse": {
                "Name": "Reactor", "URL": "https://gitlab.com/x/kartaverse"}}}, f)
        old = C.REACTOR_JSON
        C.REACTOR_JSON = path
        self.addCleanup(setattr, C, "REACTOR_JSON", old)
        repos = C.reactor_repos()
        self.assertIn("_Kartaverse", repos)
        self.assertIn("kartaverse", repos["_Kartaverse"]["url"])


def install_vonk(case, present=True):
    """Parchea VONK_DIRS a un tmp con (o sin) los dos fuses de JSON."""
    import d2f.comp as C
    d = tempfile.mkdtemp(prefix="d2f-vonk-")
    case.addCleanup(shutil.rmtree, d, True)
    if present:
        sub = os.path.join(d, "JSON", "IO")
        os.makedirs(sub)
        for f in C.VONK_FUSES:
            with open(os.path.join(sub, f), "w") as fh:
                fh.write("-- falso\n")
    old = C.VONK_DIRS
    C.VONK_DIRS = (d,)
    case.addCleanup(setattr, C, "VONK_DIRS", old)
    return C


class VonkTest(unittest.TestCase):
    """Enlace de textos a un JSON plano con Vonk Ultra."""

    def setUp(self):
        CompTest.setUp(self)

    def tearDown(self):
        CompTest.tearDown(self)

    def test_vonk_available(self):
        self.assertTrue(install_vonk(self).vonk_available())
        import d2f.comp as C
        d = tempfile.mkdtemp(prefix="d2f-sinvonk-")
        self.addCleanup(shutil.rmtree, d, True)
        old = C.VONK_DIRS
        C.VONK_DIRS = (d,)
        self.addCleanup(setattr, C, "VONK_DIRS", old)
        self.assertFalse(C.vonk_available())

    def test_comp_enlazado_al_json(self):
        install_vonk(self)
        path = generate_comp(self.manifest, self.dir, log=lambda m: None,
                             link_text=True)
        with open(path) as f:
            text = f.read()
        self.assertTrue(balanced(text), "llaves desbalanceadas en el .comp")
        self.assertIn("TextosJSON = Fuse.vJSONFromFile {", text)
        self.assertIn("REPRODUCIRJSON = Fuse.vJSONGet {", text)
        self.assertIn('Key = Input { Value = "REPRODUCIR" }', text)
        self.assertIn('StyledText = Input {', text)
        self.assertIn('SourceOp = "REPRODUCIRJSON",', text)
        self.assertIn('SourceOp = "TextosJSON",', text)
        # el texto ya no queda horneado en el nodo
        self.assertNotIn('StyledText = Input { Value = "REPRODUCIR" }', text)
        self.assertIn('ActiveTool = "Panel"', text)
        # ruta absoluta del JSON y sidecar con el contenido
        self.assertIn(os.path.join(self.dir, "fusion"), text)
        side = os.path.join(self.dir, "fusion",
                            "Slide_16_9_-_1_textos.json")
        with open(side, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data, {"REPRODUCIR": "REPRODUCIR"})

    def test_enlaza_dentro_de_la_macro_de_texto(self):
        install_vonk(self)
        install_macro(self, "Scale In.setting", PresetTest.MACRO)
        path = generate_comp(self.manifest, self.dir, log=lambda m: None,
                             text_anim="scale-in", link_text=True)
        with open(path) as f:
            text = f.read()
        self.assertTrue(balanced(text))
        # dentro del GroupOperator el StyledText del Template lee el JSON
        self.assertIn('SourceOp = "REPRODUCIRJSON",', text)
        self.assertIn("= GroupOperator {", text)
        self.assertNotIn('StyledText = Input { Value = "REPRODUCIR" }', text)

    def test_sin_vonk_avisa_y_hornea(self):
        install_vonk(self, present=False)
        avisos = []
        path = generate_comp(self.manifest, self.dir, log=avisos.append,
                             link_text=True)
        with open(path) as f:
            text = f.read()
        self.assertTrue(balanced(text))
        self.assertNotIn("vJSONGet", text)
        self.assertIn('StyledText = Input { Value = "REPRODUCIR" }', text)
        self.assertTrue(any("Vonk Ultra" in a for a in avisos))

    def test_escapa_comillas_y_saltos(self):
        install_vonk(self)
        manifest = json.loads(json.dumps(self.manifest))
        raro = 'Dice "hola"\ny adiós'
        manifest["layers"][1]["text"]["content"] = raro
        path = generate_comp(manifest, self.dir, log=lambda m: None,
                             link_text=True)
        with open(path) as f:
            self.assertTrue(balanced(f.read()))
        side = os.path.join(self.dir, "fusion",
                            "Slide_16_9_-_1_textos.json")
        with open(side, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["REPRODUCIR"], raro)


class SvgShapeTest(unittest.TestCase):
    """Geometría SVG propia -> PolylineMask nativa (sin depender de FigCraft)."""

    SVG = ('<svg width="10" height="10" viewBox="0 0 10 10">'
           '<g><path transform="translate(1 1)" d="M0 0L8 0L8 8L0 8Z" '
           'fill="#FF0000"/></g></svg>')

    def test_parse_path_cuadrado(self):
        from d2f.svgpath import parse_path
        sub = parse_path("M0 0L10 0L10 10L0 10Z")
        self.assertEqual(len(sub), 1)
        self.assertTrue(sub[0]["closed"])
        self.assertEqual(sub[0]["points"][0], (0.0, 0.0))
        self.assertEqual(len(sub[0]["points"]), 4)

    def test_svg_geometry_con_transform(self):
        from d2f.svgpath import svg_geometry
        geo = svg_geometry(self.SVG)
        self.assertEqual(len(geo["paths"]), 1)
        p = geo["paths"][0]
        self.assertEqual(p["fill"], "#FF0000")
        xs = [x for x, _ in p["points"]]
        self.assertAlmostEqual(min(xs), 1.0)
        self.assertAlmostEqual(max(xs), 9.0)

    def test_to_comp_y_invertida(self):
        from d2f.svgpath import to_comp
        pts = to_comp([(0, 0), (10, 10)], (100, 200, 10, 10), 100.0, 400.0)
        self.assertAlmostEqual(pts[0][0], 1.0)   # x = (100+0)/100
        self.assertAlmostEqual(pts[0][1], 0.5)   # y = 1-(200+0)/400
        self.assertAlmostEqual(pts[1][1], 0.475)  # y = 1-210/400

    def test_comp_con_poligono(self):
        manifest = {
            "source": {"frame_name": "Slide"},
            "frame": {"width": 1920.0, "height": 1080.0},
            "layers": [{
                "name": "Star", "z": 0, "opacity": 1.0,
                "width": 100.0, "height": 100.0,
                "center_x": 960.0, "center_y": 540.0, "rotation_deg": 0.0,
                "figma_type": "STAR", "blend_mode": "normal",
                "shape": {"type": "STAR", "color": "#D9D9D9@100%",
                          "corner_radius": 0.0,
                          "paths": [{"closed": True, "points": [
                              [0.4, 0.45], [0.6, 0.45], [0.5, 0.6]]}]},
            }],
        }
        with tempfile.TemporaryDirectory() as out:
            path = generate_comp(manifest, out, log=lambda m: None)
            with open(path) as f:
                text = f.read()
        self.assertTrue(balanced(text))
        self.assertIn("Star = Background {", text)
        self.assertIn("StarMask = PolylineMask {", text)
        self.assertIn("StarMaskPolyline = BezierSpline {", text)
        self.assertIn('Source = "Value"', text)
        self.assertIn("Closed = true", text)
        self.assertIn("LX = 0, LY = 0, RX = 0, RY = 0", text)
        self.assertIn("X = -0.1, Y = -0.05", text)
        # los puntos van relativos al Center de la máscara (0.5, 0.5)
        self.assertIn("X = %s" % round(0.4 - 0.5, 6), text)
        self.assertIn('SourceOp = "StarMask"', text)
        self.assertIn('Source = "Mask"', text)
        self.assertNotIn('source = "Mask"', text)
        self.assertIn('ActiveTool = "Star"', text)
        self.assertNotIn("Loader", text)

    def test_poligono_sin_puntos_avisa(self):
        manifest = {
            "source": {"frame_name": "Slide"},
            "frame": {"width": 1920.0, "height": 1080.0},
            "layers": [{"name": "Rota", "z": 0, "opacity": 1.0,
                        "width": 10.0, "height": 10.0,
                        "center_x": 100.0, "center_y": 100.0,
                        "rotation_deg": 0.0, "figma_type": "POLYGON",
                        "blend_mode": "normal",
                        "shape": {"type": "POLYGON", "color": "#FFFFFF@100%",
                                  "corner_radius": 0.0,
                                  "paths": [{"closed": True,
                                             "points": [[0.1, 0.1]]}]}}],
        }
        with tempfile.TemporaryDirectory() as out:
            avisos = []
            generate_comp(manifest, out, log=avisos.append)
        self.assertTrue(any("no tiene contorno" in a for a in avisos))


class ShadowTest(unittest.TestCase):
    """Sombra paralela de Figma -> DropShadow de ResolveFX."""

    def manifest(self):
        return {
            "source": {"frame_name": "Slide"},
            "frame": {"width": 1920.0, "height": 1080.0},
            "layers": [{
                "name": "Tarjeta", "z": 0, "opacity": 1, "width": 400.0,
                "height": 200.0, "figma_type": "RECTANGLE",
                "center_x": 960.0, "center_y": 540.0, "rotation_deg": 0,
                "shape": {"type": "RECTANGLE", "color": "#3366FF@100%",
                          "corner_radius": 24.0},
                "effects": [{"type": "dropShadow", "visible": True,
                             "offsetX": 18.0, "offsetY": 22.0, "blur": 12.0,
                             "color": {"r": 0, "g": 0, "b": 0, "a": 0.45}}],
            }],
        }

    def test_emite_dropshadow(self):
        with tempfile.TemporaryDirectory() as out:
            path = generate_comp(self.manifest(), out, log=lambda m: None)
            with open(path) as f:
                text = f.read()
        self.assertTrue(balanced(text))
        self.assertIn("TarjetaShadow = ofx.com.blackmagicdesign.resolvefx.DropShadow {", text)
        self.assertIn('SourceOp = "Tarjeta"', text)
        self.assertIn("shadowStrength = Input { Value = 0.45 }", text)
        # 18,22 -> distancia 28.4 px sobre 1920
        self.assertIn("ShadowDistance = Input { Value = 0.014805 }", text)
        self.assertIn("shadowBlur = Input { Value = 0.00625 }", text)
        self.assertIn('ActiveTool = "Tarjeta"', text)


class MCPCompatTest(unittest.TestCase):
    """FigCraft 0.19 exige automation roots; versiones viejas no las aceptan."""

    FAKE = '''#!/usr/bin/env python3
import json, sys
args = sys.argv[1:]
roots = [a for a in args if a.startswith("--automation-")]
import os
requiere = os.environ.get("FAKE_REQUIRE_ROOTS") == "1"
if requiere and not roots:
    sys.stderr.write("error: headless mcp requires both --automation-read-root "
                     "and --automation-write-root\\n")
    sys.exit(2)
if roots and not requiere:
    sys.stderr.write("error: unexpected argument '%s'\\n" % roots[0])
    sys.exit(2)
for line in sys.stdin:
    m = json.loads(line)
    if "id" not in m:
        continue
    if m["method"] == "initialize":
        res = {"protocolVersion": "2025-06-18", "capabilities": {}}
    elif m["method"] == "tools/call":
        res = {"content": [{"type": "text", "text": json.dumps(args)}]}
    else:
        res = {}
    print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": res}), flush=True)
'''

    def _cli(self, require_roots):
        import d2f.mcp as M
        d = tempfile.mkdtemp(prefix="d2f-mcp-")
        self.addCleanup(shutil.rmtree, d, True)
        cli = os.path.join(d, "figcraft-cli")
        with open(cli, "w") as f:
            f.write(self.FAKE)
        os.chmod(cli, 0o755)
        old_env = os.environ.get("FIGCRAFT_CLI")
        old_req = os.environ.get("FAKE_REQUIRE_ROOTS")
        os.environ["FIGCRAFT_CLI"] = cli
        os.environ["FAKE_REQUIRE_ROOTS"] = "1" if require_roots else "0"
        def restaura():
            for k, v in (("FIGCRAFT_CLI", old_env),
                         ("FAKE_REQUIRE_ROOTS", old_req)):
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        self.addCleanup(restaura)
        return M, d

    def test_pasa_los_roots_cuando_la_cli_los_exige(self):
        M, d = self._cli(require_roots=True)
        with M.MCP(read_roots=(d,), write_roots=(d,)) as m:
            args = m.call("ping")
        self.assertIn("--automation-read-root", args)
        self.assertIn("--automation-write-root", args)

    def test_reintenta_sin_roots_en_cli_vieja(self):
        M, d = self._cli(require_roots=False)
        with M.MCP(read_roots=(d,), write_roots=(d,)) as m:
            args = m.call("ping")
        self.assertEqual(args, ["mcp"])


class TextScaleTest(unittest.TestCase):
    """Calibración del Size de TextPlus: entorno y archivo de config."""

    def setUp(self):
        import d2f.comp as C
        self.C = C
        C._TEXT_SCALE_CACHE.clear()
        self.addCleanup(C._TEXT_SCALE_CACHE.clear)

    def test_factor_por_defecto(self):
        self.assertAlmostEqual(self.C.text_size_scale(), 1.21, 6)
        self.assertEqual(self.C._text_size(105, 1920, 1080), 0.080349)

    def test_variable_de_entorno(self):
        with mock.patch.dict(os.environ, {"D2F_TEXT_SIZE_SCALE": "2"}):
            self.assertAlmostEqual(self.C._text_size(100, 1920, 1000), 0.05, 6)

    def test_archivo_de_calibracion(self):
        d = tempfile.mkdtemp(prefix="d2f-cal-")
        self.addCleanup(shutil.rmtree, d, True)
        path = os.path.join(d, "text-size.json")
        with open(path, "w") as f:
            json.dump({"scale": 1.5}, f)
        old = self.C.TEXT_SIZE_CALIB
        self.C.TEXT_SIZE_CALIB = path
        self.addCleanup(setattr, self.C, "TEXT_SIZE_CALIB", old)
        self.assertAlmostEqual(self.C.text_size_scale(), 1.5, 6)



class TrackingTest(unittest.TestCase):
    """Tracking calibrado en Resolve 21 (ancho de avance, no altura)."""

    def test_puntos_medidos(self):
        self.assertEqual(text_tracking(40), 1.015)
        self.assertEqual(text_tracking(105), 0.995)

    def test_interpola(self):
        self.assertAlmostEqual(text_tracking(72.5), 1.005, places=4)

    def test_limites(self):
        self.assertEqual(text_tracking(8), 1.015)
        self.assertEqual(text_tracking(400), 0.995)

    def test_comp_lleva_tracking(self):
        m = CompTest()
        m.setUp()
        with tempfile.TemporaryDirectory() as out:
            path = generate_comp(m.manifest, out, log=lambda *_: None)
            with open(path) as f:
                text = f.read()
        m.tearDown()
        self.assertIn("CharacterSpacing = Input { Value = 1.015 }", text)  # 17 px

class PairTest(unittest.TestCase):
    """Calibración por par: diseño FigCraft + .comp de Fusion."""

    COMP = """{
\tTools = ordered() {
\t\tMiTexto = TextPlus {
\t\t\tInputs = {
\t\t\t\tFont = Input { Value = "Inter", },
\t\t\t\tStyle = Input { Value = "Regular", },
\t\t\t\tStyledText = Input { Value = "FIG\\"CRAFT", },
\t\t\t\tSize = Input { Value = 0.079139 },
\t\t\t\tCharacterSpacing = Input { Value = 1.05 },
\t\t\t},
\t\t},
\t\tCableado = TextPlus {
\t\t\tInputs = {
\t\t\t\tStyledText = Input { SourceOp = "TextoJSON", Source = "Output", },
\t\t\t\tSize = Input { Value = 0.05 },
\t\t\t},
\t\t},
\t},
\tActiveTool = "MiTexto"
}
"""

    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="d2f-pair-")
        self.addCleanup(shutil.rmtree, self.d, True)
        self.comp = os.path.join(self.d, "fus.comp")
        with open(self.comp, "w") as f:
            f.write(self.COMP)

    def test_lee_textplus(self):
        got = {t["tool"]: t for t in CAL.read_fusion_texts(self.comp)}
        self.assertEqual(set(got), {"MiTexto", "Cableado"})
        m = got["MiTexto"]
        self.assertEqual((m["font"], m["style"]), ("Inter", "Regular"))
        self.assertAlmostEqual(m["size"], 0.079139)
        self.assertAlmostEqual(m["spacing"], 1.05)
        self.assertEqual(m["text"], 'FIG"CRAFT')
        self.assertIsNone(got["Cableado"]["text"])

    def test_factor_del_par(self):
        self.assertAlmostEqual(CAL.pair_scale(105, 0.084, 1080), 1.1574, 4)
        self.assertAlmostEqual(CAL.pair_scale(100, 0.079139, 1080), 1.17, 3)
        with self.assertRaises(ValueError):
            CAL.pair_scale(100, 0, 1080)

    def test_guarda_sin_pisar_otras(self):
        path = os.path.join(self.d, "fonts.json")
        with open(path, "w") as f:
            f.write('{"Montserrat": {"size_scale": 1.16, "tracking": [[40, 1.0]]}}')
        res = {"family": "Inter", "style": "Regular", "figcraft_px": 100.0,
               "fusion_size": 0.079139, "frame_height": 1080.0,
               "size_scale": 1.1702}
        saved = CAL.save_pair(res, path)
        self.assertEqual(saved, path)
        with open(path) as f:
            data = json.load(f)
        self.assertEqual(data["version"], 3)
        self.assertIn("Montserrat", data["fonts"])      # migrada, no pisada
        ent = data["fonts"]["Inter"]["Regular"]["horizontal"]
        self.assertAlmostEqual(ent["size_scale"], 1.1702)
        self.assertEqual(ent["source"], "pair")
        self.assertIn("calibrated_at", ent)
        self.assertNotIn("style", ent)                   # el estilo es la clave

    def _use_fonts(self, data):
        path = os.path.join(self.d, "fonts.json")
        with open(path, "w") as f:
            json.dump(data, f)
        old = os.environ.get("D2F_FONTS_JSON")
        os.environ["D2F_FONTS_JSON"] = path
        self.addCleanup(lambda: os.environ.__setitem__("D2F_FONTS_JSON", old)
                        if old is not None
                        else os.environ.pop("D2F_FONTS_JSON", None))
        fontdb.invalidate()
        return path

    def test_fuentes_faltantes(self):
        self._use_fonts({"Montserrat": {"style": "Black",
                                        "size_scale": 1.16}})
        manifest = {"layers": [
            {"name": "A", "text": {"font_family": "Montserrat",
                                   "font_style": "Black", "font_size_px": 40}},
            {"name": "B", "text": {"font_family": "Lato",
                                   "font_style": "Regular", "font_size_px": 100}},
            {"name": "C", "text": {"font_family": "Lato",
                                   "font_style": "Regular", "font_size_px": 20}},
            {"name": "D", "text": {"font_family": "Inter",
                                   "font_style": "Regular", "font_size_px": 16}},
        ]}
        got = CAL.missing_fonts(manifest)
        # Montserrat Black calibrada, Inter y Roboto vienen en la base medida,
        # Lato no está: aparece una vez y con la primera capa.
        self.assertEqual([g["family"] for g in got], ["Lato"])
        self.assertEqual(got[0]["layer"], "B")

    def test_fuentes_faltantes_por_estilo(self):
        """Dos pesos de la misma familia son dos filas de calibración."""
        self._use_fonts({})
        manifest = {"layers": [
            {"name": "A", "text": {"font_family": "Open Sans",
                                   "font_style": "Bold", "font_size_px": 40}},
            {"name": "B", "text": {"font_family": "Open Sans",
                                   "font_style": "Regular", "font_size_px": 20}},
            {"name": "C", "text": {"font_family": "Open Sans",
                                   "font_style": "Regular", "font_size_px": 20}},
        ]}
        got = CAL.missing_fonts(manifest)
        self.assertEqual([(g["family"], g["style"]) for g in got],
                         [("Open Sans", "Bold"), ("Open Sans", "Regular")])

    def test_manual_guarda_factor(self):
        path = self._use_fonts({})
        saved = CAL.save_manual("Open Sans", "Bold", 1.2234, 0.98,
                                px=40, path=path)
        data = json.load(open(saved))
        ent = data["fonts"]["Open Sans"]["Bold"]["horizontal"]
        self.assertEqual(data["version"], 3)
        self.assertEqual(ent["size_scale"], 1.2234)
        self.assertEqual(ent["tracking"], [[40.0, 0.98]])
        self.assertEqual(ent["source"], "manual")
        fontdb.invalidate()
        self.assertEqual(fontdb.lookup("Open Sans", "bold")["size_scale"],
                         1.2234)
        with self.assertRaises(ValueError):
            CAL.save_manual("Open Sans", "Bold", 9, path=path)


class FontDbTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="d2f-db-")
        self.addCleanup(shutil.rmtree, self.d, True)
        self.path = os.path.join(self.d, "fonts.json")
        self.old = os.environ.get("D2F_FONTS_JSON")
        self.addCleanup(self._restore)

    def _restore(self):
        if self.old is None:
            os.environ.pop("D2F_FONTS_JSON", None)
        else:
            os.environ["D2F_FONTS_JSON"] = self.old

    def _use(self, data):
        with open(self.path, "w") as f:
            json.dump(data, f)
        os.environ["D2F_FONTS_JSON"] = self.path
        fontdb.invalidate()

    def test_migra_v1_en_memoria(self):
        self._use({"Libre": {"size_scale": 1.3, "tracking": [[10, 1.05]],
                             "style": "Bold"}})
        self.assertEqual(fontdb.lookup("Libre", "Bold")["size_scale"], 1.3)
        self.assertEqual(fontdb.lookup("Libre", "Regular"), {})

    def test_v1_sin_estilo_vale_para_la_familia(self):
        self._use({"Libre": {"size_scale": 1.3}})
        self.assertEqual(fontdb.lookup("Libre", "Bold")["size_scale"], 1.3)

    def test_usuario_gana_a_predefinido(self):
        self._use({"fonts": {"Inter": {"Regular": {"size_scale": 1.5}}}})
        ent = fontdb.lookup("Inter", "Regular")
        self.assertEqual(ent["size_scale"], 1.5)
        self.assertEqual(ent["origin"], "user")

    def test_predefinido_solo_mismo_estilo(self):
        self._use({})
        self.assertAlmostEqual(fontdb.lookup("Inter", "Regular")["size_scale"], 1.17)
        self.assertEqual(fontdb.lookup("Inter", "Bold"), {})
        self.assertFalse(fontdb.is_calibrated("Inter", "Bold"))
        self.assertTrue(fontdb.is_calibrated("Inter", "Regular"))

    def test_save_escribe_v3_y_no_borra(self):
        self._use({"fonts": {"Otra": {"Regular": {"size_scale": 1.1}}}})
        fontdb.save("Libre", "Black", {"size_scale": 1.4}, path=self.path)
        with open(self.path) as f:
            data = json.load(f)
        self.assertEqual(data["version"], 3)
        self.assertIn("Otra", data["fonts"])
        self.assertEqual(
            data["fonts"]["Libre"]["Black"]["horizontal"]["size_scale"], 1.4)


class PairImagesTest(unittest.TestCase):
    """Tracking desde los dos PNG (tinta de referencia vs tinta de Fusion)."""

    def _png(self, path, w, h, dark=True):
        from PIL import Image, ImageDraw
        bg = 0 if dark else 255
        fg = 255 if dark else 0
        im = Image.new("L", (w + 100, h + 100), bg)
        ImageDraw.Draw(im).rectangle([50, 50, 50 + w - 1, 50 + h - 1], fill=fg)
        im.save(path)

    def test_ink_bbox_fondos(self):
        import d2f.calib as C
        with tempfile.TemporaryDirectory() as d:
            for dark, w, h in ((True, 120, 40), (False, 90, 30)):
                p = os.path.join(d, "x.png")
                self._png(p, w, h, dark)
                self.assertEqual(C.ink_bbox(p), (w, h))

    def test_pair_tracking_medido(self):
        import d2f.calib as C
        # render real de Montserrat Black: referencia 978x78, Fusion 1097x86
        self.assertAlmostEqual(
            C.pair_tracking((978, 78), (1097, 86), 0.985), 0.9769, places=3)
        # si ya coincide, el spacing no cambia
        self.assertEqual(C.pair_tracking((500, 60), (500, 60), 1.0), 1.0)
        # al revés: Fusion más chico -> hay que agrandar
        self.assertGreater(C.pair_tracking((500, 60), (400, 60), 1.0), 1.0)

    def test_calibrate_pair_con_pngs(self):
        from unittest import mock
        import d2f.calib as C
        with tempfile.TemporaryDirectory() as d:
            ref = os.path.join(d, "ref.png")
            fus = os.path.join(d, "fus.png")
            self._png(ref, 978, 78, dark=False)
            self._png(fus, 1097, 86, dark=True)
            manifest = {
                "frame": {"width": 1920.0, "height": 1080.0},
                "layers": [{
                    "name": "AMANDA", "center_x": 960.0, "center_y": 540.0,
                    "rotation_deg": 0,
                    "text": {"content": "AMANDA CARTER",
                             "font_family": "Montserrat",
                             "font_style": "Black",
                             "font_size_px": 105.0, "color": "#FFF"} }],
            }
            comp = os.path.join(d, "x.comp")
            with open(comp, "w") as f:
                f.write(PresetTest.MACRO.replace(
                    'StyledText = Input { Value = "Scale In", }',
                    'StyledText = Input { Value = "AMANDA CARTER", },'
                    '\n\t\t\t\t\tSize = Input { Value = 0.092929, },'
                    '\n\t\t\t\t\tCharacterSpacing = Input { Value = 0.985, }')
                    .replace("ScaleIn = GroupOperator", "X = TextPlus"))
            # el comp falso es un GroupOperator: lo medimos con un TextPlus real
            with open(comp, "w") as f:
                f.write('{\n\tTools = ordered() {\n\t\tT = TextPlus {\n'
                        '\t\t\tInputs = {\n'
                        '\t\t\t\tFont = Input { Value = "Montserrat" },\n'
                        '\t\t\t\tStyle = Input { Value = "Black" },\n'
                        '\t\t\t\tSize = Input { Value = 0.092929 },\n'
                        '\t\t\t\tCharacterSpacing = Input { Value = 0.985 },\n'
                        '\t\t\t\tStyledText = Input { Value = "AMANDA CARTER" },\n'
                        '\t\t\t},\n\t\t}\n\t}\n}\n')
            import d2f.convert as CV
            import d2f.model as MD
            import d2f.mcp as MC
            with mock.patch.object(CV, "normalize",
                                   lambda src, tmp: (comp, "F")), \
                 mock.patch.object(CV, "info", lambda p: {"pages": []}), \
                 mock.patch.object(CV, "pick_frame",
                                   lambda meta: {"id": "1", "name": "F",
                                                 "width": 1920.0,
                                                 "height": 1080.0}), \
                 mock.patch.object(MD, "build_manifest",
                                   lambda m, p, fr, tmp, scale=1.0:
                                   (manifest, [])), \
                 mock.patch.object(MC, "MCP"):
                res = C.calibrate_pair("x.figcraft", comp,
                                       figcraft_png=ref, fusion_png=fus,
                                       log=lambda *a: None)
            self.assertEqual(res["size_scale"], 1.1535)
            self.assertAlmostEqual(res["tracking"], 0.9769, places=3)
            self.assertEqual(res["measured"]["fusion_size_in_comp"], 0.092929)


class AnalyzeDesignTest(unittest.TestCase):
    """Al elegir un diseño se analiza para precargar Calibración manual."""

    def test_analyze_design_devuelve_manifest_sin_comp(self):
        from unittest import mock
        import d2f.calib as C
        import d2f.convert as CV
        import d2f.model as MD
        import d2f.mcp as MC
        manifest = {
            "frame": {"width": 1920.0, "height": 1080.0},
            "layers": [{"name": "T", "center_x": 10.0, "center_y": 10.0,
                        "rotation_deg": 0,
                        "text": {"content": "HOLA", "font_family": "Roboto",
                                 "font_style": "Black",
                                 "font_size_px": 85.0, "color": "#FFF"}}],
        }
        seen = {}

        class FakeMCP:
            def __init__(self, **kw):
                seen.update(kw)

            def __enter__(self):
                return None

            def __exit__(self, *a):
                return False

        with mock.patch.object(CV, "normalize",
                               lambda src, tmp: (os.path.join(tmp, "d.figcraft"),
                                                 "F")), \
             mock.patch.object(CV, "info", lambda p: {"pages": []}), \
             mock.patch.object(CV, "pick_frame",
                               lambda meta, **kw: {"id": "1", "name": "F",
                                                   "width": 1920.0,
                                                   "height": 1080.0}), \
             mock.patch.object(MD, "build_manifest",
                               lambda m, p, fr, outdir, scale=1.0:
                               (manifest, [])), \
             mock.patch.object(MC, "MCP", FakeMCP):
            res = C.analyze_design("d.figcraft")
        self.assertEqual(res["layers"][0]["text"]["font_family"], "Roboto")
        self.assertIn("read_roots", seen)
        self.assertIn("write_roots", seen)
        self.assertTrue(seen["read_roots"][1].startswith(
            os.path.expanduser("~")) or os.path.isabs(seen["read_roots"][1]))


class CalibCompTest(unittest.TestCase):
    """El comp de prueba debe ser de la fuente de la fila, no del ejemplo."""

    def test_spec_for_usa_la_fila(self):
        from d2f.calib import spec_for
        self.assertEqual(spec_for("Open Sans", "Light"), [("Open Sans", "Light")])
        self.assertEqual(spec_for("Lato", None), [("Lato", "Regular")])

    def test_comp_solo_de_la_fuente_pedida(self):
        from d2f.calib import write_calibration
        with tempfile.TemporaryDirectory() as d:
            pairs = write_calibration(
                [("Open Sans", "Light")], d)
            comp, meta = pairs[0]
            name = os.path.basename(comp)
            text = open(comp).read()
            info = json.load(open(meta))
        self.assertIn("Open_Sans_Light", name)
        self.assertEqual(text.count("= TextPlus"), 5)
        self.assertEqual(text.count("= Background"), 1)
        self.assertEqual(set(re.findall(r'Font = Input \{ Value = "([^"]+)"',
                                        text)), {"Open Sans"})
        self.assertEqual(set(re.findall(r'Style = Input \{ Value = "([^"]+)"',
                                        text)), {"Light"})
        self.assertNotIn("Montserrat", text)
        self.assertNotIn("Inter ", text)
        self.assertEqual(sorted({r["px"] for r in info["rows"]}),
                         [10.0, 35.0, 85.0, 175.0, 300.0])

    def test_comp_en_la_carpeta_elegida(self):
        from d2f.calib import write_calibration
        with tempfile.TemporaryDirectory() as d:
            elegida = os.path.join(d, "mi", "carpeta")
            comp, meta = write_calibration([("Roboto", "Thin")], elegida)[0]
            self.assertEqual(os.path.dirname(comp), elegida)
            self.assertEqual(os.path.dirname(meta), elegida)
            self.assertTrue(os.path.basename(comp).startswith(
                "calibracion_Roboto_Thin"))
            self.assertTrue(os.path.exists(comp))
            self.assertTrue(os.path.exists(meta))


class StyleInstalledTest(unittest.TestCase):
    """fontconfig: el estilo exacto pedido existe o hay fallback."""

    @unittest.skipUnless(shutil.which("fc-match"), "necesita fontconfig")
    def test_estilo_exacto_e_inexistente(self):
        from d2f import fonts
        self.assertTrue(fonts.style_installed("Roboto", "Regular"))
        self.assertFalse(fonts.style_installed("Roboto", "UltraBlack"))

    @unittest.skipUnless(shutil.which("fc-match"), "necesita fontconfig")
    def test_font_status_marca_installed(self):
        import d2f.calib as C
        man = {"frame": {"width": 1920, "height": 1080}, "layers": [
            {"name": "A", "center_x": 10, "center_y": 10,
             "text": {"content": "A", "font_family": "Roboto",
                      "font_style": "Regular", "font_size_px": 40}},
            {"name": "B", "center_x": 10, "center_y": 10,
             "text": {"content": "B", "font_family": "Roboto",
                      "font_style": "UltraBlack", "font_size_px": 40}},
        ]}
        rows = {r["style"]: r for r in C.font_status(man)}
        self.assertTrue(rows["Regular"]["installed"])
        self.assertFalse(rows["UltraBlack"]["installed"])


class UtilTest(unittest.TestCase):
    def test_lua_q_escapa(self):
        self.assertEqual(lua_q('a"b\\c'), '"a\\"b/c"')

    def test_slug_dedupe(self):
        used = set()
        self.assertEqual(slug("Panel Vidrio", used), "Panel_Vidrio")
        self.assertEqual(slug("Panel Vidrio", used), "Panel_Vidrio_2")

    def test_hex_of(self):
        self.assertEqual(_hex_of("#00ff00@50%")[1], 1.0)
        self.assertEqual(_hex_of("#fff")[0], 1.0)

    def test_kit_valido(self):
        with tempfile.TemporaryDirectory() as d:
            paths = write_kit(d)
            self.assertEqual(len(paths), len(KIT))
            for p in paths:
                with open(p) as f:
                    text = f.read()
                self.assertTrue(balanced(text), p)
                self.assertIn("ActiveTool", text)
                self.assertIn("Tools = ordered()", text)


class CalibTest(unittest.TestCase):
    """Comp de calibración tipográfica y medición del render."""

    def test_parse_spec(self):
        from d2f.calib import parse_spec
        self.assertEqual(parse_spec("Montserrat:Black"), ("Montserrat", "Black"))
        self.assertEqual(parse_spec("Inter"), ("Inter", None))

    def test_comp_de_calibracion(self):
        from d2f.calib import write_calibration
        d = tempfile.mkdtemp(prefix="d2f-calib-")
        self.addCleanup(shutil.rmtree, d, True)
        pairs = write_calibration([("Montserrat", "Black"), ("Inter", "Regular")], d)
        self.assertEqual(len(pairs), 2)  # una fuente por comp
        comp, meta_path = pairs[0]
        with open(comp) as f:
            text = f.read()
        self.assertTrue(balanced(text))
        self.assertEqual(text.count("= TextPlus"), 5)
        self.assertIn("CharacterSpacing = Input { Value = 1.0 }", text)
        with open(meta_path) as f:
            meta = json.load(f)
        self.assertEqual(len(meta["rows"]), 5)
        self.assertEqual([r["px"] for r in meta["rows"]],
                         list(__import__("d2f.fonts", fromlist=["x"]).CALIBRATION_SIZES))
        row = meta["rows"][0]
        self.assertAlmostEqual(row["size"], row["px"] / 1080.0, 6)
        self.assertEqual(row["cs"], 1.0)
        self.assertTrue(all("half" in r and "text" in r for r in meta["rows"]))

    def test_medicion_del_render(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest("sin Pillow")
        from d2f.calib import measure, write_calibration
        d = tempfile.mkdtemp(prefix="d2f-medir-")
        self.addCleanup(shutil.rmtree, d, True)
        (_comp, meta_path) = write_calibration([("Montserrat", "Black")], d)[0]
        with open(meta_path) as f:
            meta = json.load(f)
        im = Image.new("RGB", (1920, 1080), (0, 0, 0))
        dr = ImageDraw.Draw(im)
        for r in meta["rows"]:
            cy = (1 - r["y"]) * 1080
            w = 900 + 300 * (r["cs"] - 1.0) + r["px"]
            h = r["px"] * 0.7
            dr.rectangle([300, cy - h / 2, 300 + w, cy + h / 2],
                         fill=(255, 255, 255))
        png = os.path.join(d, "frame.png")
        im.save(png)
        res = measure(png)
        self.assertEqual(len(res["rows"]), 5)
        for r in res["rows"]:
            self.assertIsNotNone(r["measured"])
        if res.get("pango"):
            self.assertIn("Montserrat", res["fonts"])
            self.assertGreater(res["fonts"]["Montserrat"]["size_scale"], 0)

    def test_avances_de_la_fuente(self):
        if not shutil.which("fc-match"):
            self.skipTest("sin fontconfig")
        from d2f import fonts
        d = fonts.describe("Montserrat", "Black", "AMANDA CARTER")
        if not d:
            self.skipTest("Montserrat no instalada")
        self.assertEqual(d["upem"], 1000)
        self.assertEqual(d["cap"], 700)
        self.assertAlmostEqual(d["advance_em"], 9.669, 3)

    def test_factores_por_fuente(self):
        from d2f import comp as C
        d = tempfile.mkdtemp(prefix="d2f-fonts-")
        self.addCleanup(shutil.rmtree, d, True)
        p = os.path.join(d, "fonts.json")
        with open(p, "w") as f:
            json.dump({"Montserrat": {"size_scale": 1.18,
                                      "tracking": [[40, 1.03], [105, 0.99]]}}, f)
        old = os.environ.get("D2F_FONTS_JSON")
        os.environ["D2F_FONTS_JSON"] = p
        C._FONTS_CACHE.clear()
        try:
            self.assertEqual(C._text_size(105, 1920, 1080, "Montserrat"),
                             round(105 / (1080 * 1.18), 6))
            self.assertEqual(C.text_tracking(40, "Montserrat"), 1.03)
            self.assertEqual(C.text_tracking(200, "Montserrat"), 0.99)
            # familia sin entrada usa la curva general
            self.assertEqual(C.text_tracking(40, "Inter"), 1.015)
        finally:
            C._FONTS_CACHE.clear()
            if old is None:
                os.environ.pop("D2F_FONTS_JSON", None)
            else:
                os.environ["D2F_FONTS_JSON"] = old


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TrackingCurveTest(unittest.TestCase):
    """Curva de tracking de 5 puntos (10–300 px) con interpolación por tramos."""

    def setUp(self):
        from d2f import comp as C
        self.C = C
        self.dir = tempfile.mkdtemp(prefix="d2f-curva-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.path = os.path.join(self.dir, "fonts.json")
        with open(self.path, "w") as f:
            json.dump({"version": 2, "fonts": {"Curva": {"Regular": {
                "size_scale": 1.17, "source": "manual",
                "tracking": [[10, 0.99], [35, 0.98], [85, 0.97],
                             [175, 0.965], [300, 0.96]]}}}}, f)
        self.old = os.environ.get("D2F_FONTS_JSON")
        os.environ["D2F_FONTS_JSON"] = self.path
        C._FONTS_CACHE.clear()
        self.addCleanup(self._restore)

    def _restore(self):
        self.C._FONTS_CACHE.clear()
        if self.old is None:
            os.environ.pop("D2F_FONTS_JSON", None)
        else:
            os.environ["D2F_FONTS_JSON"] = self.old

    def test_interpola_tramos_intermedios(self):
        for px, exp in ((18, 0.9868), (60, 0.975), (240, 0.9624)):
            self.assertAlmostEqual(
                self.C.text_tracking(px, "Curva", "Regular"), exp, places=4)

    def test_satura_en_los_extremos(self):
        self.assertEqual(self.C.text_tracking(5, "Curva", "Regular"), 0.99)
        self.assertEqual(self.C.text_tracking(400, "Curva", "Regular"), 0.96)

    def test_prioridad_funcion_simple(self):
        self.assertEqual(self.C.text_tracking(85, "Curva", "Regular"), 0.97)

class CliGuideTest(unittest.TestCase):
    def test_guia_de_calibracion_en_consola(self):
        import contextlib
        import io

        from d2f import cli

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            cli._print_uncalibrated({
                "auto_fonts": [{"family": "Open Sans", "style": "Light"}],
                "uncalibrated_fonts": [],
            })
        out = buf.getvalue()
        self.assertIn("estimadas", out)
        self.assertIn('--calibrate-font "Open Sans:Light"', out)
        self.assertIn("--measure-calibration", out)
        self.assertIn("--write-fonts", out)
        self.assertIn('--set-font "Open Sans:Light"', out)


class DesignRowsTest(unittest.TestCase):
    """Precarga de «Calibración manual» desde el diseño abierto."""

    MANIFEST = {
        "frame": {"width": 1920.0, "height": 1080.0},
        "layers": [
            {"name": "A", "text": {"content": "x", "font_family": "Roboto",
                                   "font_style": "Thin", "font_size_px": 85}},
            {"name": "B", "text": {"content": "y", "font_family": "Roboto",
                                   "font_style": "Thin", "font_size_px": 85}},
            {"name": "C", "text": {"content": "z", "font_family": "Roboto",
                                   "font_style": "Black", "font_size_px": 105}},
            {"name": "D", "text": {"content": "w", "font_family": "Open Sans",
                                   "font_style": "Light", "font_size_px": 40}},
            {"name": "E", "png": "capas/05.png"},
        ],
    }

    def test_agrupa_por_familia_estilo_y_px(self):
        from d2f.calib import design_rows
        rows = design_rows(self.MANIFEST)
        self.assertEqual(len(rows), 3)  # A/B se funden, E no es texto
        self.assertEqual([(r["family"], r["style"], r["px"]) for r in rows],
                         [("Roboto", "Thin", 85.0),
                          ("Roboto", "Black", 105.0),
                          ("Open Sans", "Light", 40.0)])

    def test_emite_size_y_tracking_del_generador(self):
        from d2f.calib import design_rows
        from d2f.comp import _text_size, text_tracking
        rows = {r["style"]: r for r in design_rows(self.MANIFEST)}
        self.assertAlmostEqual(rows["Thin"]["size"],
                               _text_size(85, 1920, 1080, "Roboto", "Thin"), 6)
        self.assertAlmostEqual(rows["Thin"]["tracking"],
                               text_tracking(85, "Roboto", "Thin"), 4)
        self.assertGreater(rows["Thin"]["size"], 0)

    def test_frame_vertical_usa_su_alto(self):
        from d2f.calib import design_rows
        from d2f.comp import _text_size
        m = {"frame": {"width": 1080.0, "height": 1920.0},
             "layers": [{"name": "V", "text": {
                 "font_family": "Montserrat", "font_style": "Black",
                 "font_size_px": 105}}]}
        row = design_rows(m)[0]
        self.assertAlmostEqual(row["size"],
                               _text_size(105, 1080, 1920, "Montserrat",
                                          "Black"), 6)


class FontStatusTest(unittest.TestCase):
    """Diagnóstico de calibración de las fuentes del diseño."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d2f-status-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self._old = os.environ.get("D2F_FONTS_JSON")
        os.environ["D2F_FONTS_JSON"] = os.path.join(self.tmp, "fonts.json")
        fontdb.invalidate()
        self.addCleanup(self._restore)

    def _restore(self):
        if self._old is None:
            os.environ.pop("D2F_FONTS_JSON", None)
        else:
            os.environ["D2F_FONTS_JSON"] = self._old
        fontdb.invalidate()

    def _mixed(self, *specs):
        layers = []
        for k, (fam, st) in enumerate(specs):
            layers.append({"name": "L%d" % k, "text": {
                "content": "x", "font_family": fam, "font_style": st,
                "font_size_px": 85}})
        return {"frame": {"width": 1920.0, "height": 1080.0},
                "layers": layers}

    def test_todas_calibradas(self):
        fontdb.save("FamUno", "Regular",
                    {"size_scale": 1.1, "tracking": [[85, 1.0]],
                     "source": "manual"})
        fontdb.save("FamDos", "Bold",
                    {"size_scale": 1.2, "tracking": [[85, 0.97]],
                     "source": "measured-pair"})
        st = CAL.font_status(self._mixed(("FamUno", "Regular"),
                                         ("FamDos", "Bold")))
        self.assertEqual([x["calibrated"] for x in st], [True, True])
        self.assertEqual(st[0]["source"], "manual")
        self.assertEqual(st[1]["source"], "measured-pair")

    def test_ninguna_calibrada(self):
        st = CAL.font_status(self._mixed(("FamiliaInventada", "Regular"),
                                         ("OtraInventada", "Light")))
        self.assertEqual([x["calibrated"] for x in st], [False, False])
        self.assertTrue(all(x["source"] is None for x in st))

    def test_mezcla_y_automatica_no_cuenta(self):
        fontdb.save("FamUno", "Regular",
                    {"size_scale": 1.1, "tracking": [[85, 1.0]],
                     "source": "manual"})
        fontdb.save("FamAuto", "Regular",
                    {"size_scale": 1.1, "tracking": [[85, 1.0]],
                     "source": "opentype-metrics"})
        st = CAL.font_status(self._mixed(("FamUno", "Regular"),
                                         ("FamAuto", "Regular"),
                                         ("NuncaVista", "Thin")))
        self.assertEqual([x["calibrated"] for x in st], [True, False, False])
        self.assertEqual(st[1]["source"], "opentype-metrics")

    def test_banner_visible_con_fuente_instalada_sin_calibrar(self):
        """El banner no depende de que falte la fuente en el sistema."""
        from d2f.calib import banner_state
        st = [{"family": "Roboto", "style": "Thin", "installed": True,
               "calibrated": False, "source": None},
              {"family": "Inter", "style": "Regular", "installed": True,
               "calibrated": True, "source": "manual"}]
        bs = banner_state(st)
        self.assertTrue(bs["visible"])
        self.assertEqual([m["family"] for m in bs["missing"]], ["Roboto"])
        self.assertEqual(bs["missing_system"], [])
        ok = banner_state([st[1]])
        self.assertFalse(ok["visible"])
        self.assertTrue(ok["all_ok"])

    def test_estilo_canonicalizado_sin_duplicar_ancho(self):
        """'Roboto' + 'Condensed Thin' y 'Roboto Condensed' + 'Thin' son la
        misma fuente: se reporta una vez y con el estilo sin el ancho."""
        fontdb.save("Roboto Condensed", "Thin",
                    {"size_scale": 1.17, "tracking": [[85, 0.967]],
                     "source": "opentype-metrics"})
        manifest = self._mixed(("Roboto", "Condensed Thin"),
                               ("Roboto Condensed", "Thin"),
                               ("Lato", "Condensed Bold"))
        auto = CAL.auto_fonts(manifest)
        self.assertEqual([(a["family"], a["style"]) for a in auto],
                         [("Roboto Condensed", "Thin")])
        got = CAL.missing_fonts(manifest)
        self.assertEqual([(g["family"], g["style"]) for g in got],
                         [("Lato Condensed", "Bold")])

    def test_dedupe_por_familia_y_estilo(self):
        m = self._mixed(("Repetida", "Bold"), ("Repetida", "Bold"))
        self.assertEqual(len(CAL.font_status(m)), 1)


class CssTest(unittest.TestCase):
    """El CSS del banner debe fijar fondo Y color, y parsear en GTK4."""

    def test_css_contraste_explicito(self):
        try:
            from d2f.desktop_ui import CSS
        except Exception as e:  # sin GTK/Adw en el entorno
            self.skipTest("UI no importable: %s" % e)
        for frag in (".font-ok label", ".font-warn label",
                     ".font-ok.dark label", ".font-warn.dark label",
                     ".drop-zone label", ".drop-zone.dark label",
                     ".badge-ok", ".badge-warn"):
            self.assertIn(frag, CSS)

    def test_css_parsea_en_gtk4(self):
        try:
            import gi
            gi.require_version("Gtk", "4.0")
            from gi.repository import Gtk
            from d2f.desktop_ui import CSS
        except Exception as e:
            self.skipTest("GTK4 no disponible: %s" % e)
        provider = Gtk.CssProvider()
        try:
            provider.load_from_string(CSS)
        except AttributeError:
            provider.load_from_data(CSS.encode())


class OverlayKitTest(unittest.TestCase):
    """Kit de calibración: referencia + sólo los textos sin calibrar."""

    def _manifest(self):
        def layer(name, fam, style, px):
            return {"name": name, "center_x": 400.0, "center_y": 300.0,
                    "rotation_deg": 0, "z": 0, "opacity": 1,
                    "width": 200.0, "height": 40.0, "figma_type": "TEXT",
                    "blend_mode": "normal", "png_rect": {},
                    "text": {"content": name, "font_family": fam,
                             "font_style": style, "font_size_px": px,
                             "color": "#FFFFFF@100%"}}
        return {"source": {"frame_name": "Kit Demo", "frame_id": "0:1"},
                "frame": {"width": 1920.0, "height": 1080.0},
                "layers": [layer("UNO", "SinCal", "Regular", 85.0),
                           layer("DOS", "Otra", "Bold", 40.0)]}

    def test_comp_filtra_y_enlaza_referencia(self):
        from d2f.calib import write_overlay_kit
        m = self._manifest()
        with tempfile.TemporaryDirectory() as d:
            png = os.path.join(d, "Kit Demo.png")
            open(png, "wb").close()
            comp = write_overlay_kit(m, png, d, only=[("SinCal", "Regular")])
            kit = os.path.join(d, "Kit Calibracion", "Kit Demo")
            self.assertEqual(os.path.dirname(comp), kit)
            self.assertTrue(comp.endswith("calibracion_Kit Demo.comp"))
            kit_png = os.path.join(kit, "Kit Demo.png")
            self.assertTrue(os.path.isfile(kit_png))
            text = open(comp, encoding="utf-8").read()
        self.assertTrue(balanced(text))
        self.assertIn('Filename = Input { Value = "%s" }'
                      % os.path.abspath(kit_png), text)
        self.assertIn('Font = Input { Value = "SinCal" }', text)
        self.assertNotIn('"Otra"', text)
        self.assertEqual(text.count("= Loader"), 1)
        self.assertEqual(text.count("= TextPlus"), 1)
        self.assertNotIn("= Merge", text)
        self.assertNotIn("SourceOp", text)
        self.assertNotIn("Blend", text)
        self.assertIn('ActiveTool = "Referencia"', text)



    def test_cinco_estilos_de_la_misma_familia(self):
        from d2f.calib import write_overlay_kit

        def layer(style):
            return {"name": "T" + style, "center_x": 400.0, "center_y": 300.0,
                    "rotation_deg": 0, "z": 0, "opacity": 1,
                    "width": 200.0, "height": 40.0, "figma_type": "TEXT",
                    "blend_mode": "normal", "png_rect": {},
                    "text": {"content": "AMANDA " + style,
                             "font_family": "Roboto", "font_style": style,
                             "font_size_px": 85.0,
                             "color": "#FFFFFF@100%"}}

        m = {"source": {"frame_name": "Cinco", "frame_id": "0:1"},
             "frame": {"width": 1920.0, "height": 1080.0},
             "layers": [layer(s) for s in
                        ("Thin", "Regular", "ExtraLight", "Light", "Black")]}
        with tempfile.TemporaryDirectory() as d:
            png = os.path.join(d, "r.png")
            open(png, "wb").close()
            styles = ("Thin", "Regular", "ExtraLight", "Light", "Black")
            comp = write_overlay_kit(m, png, d,
                                     only=[("Roboto", st) for st in styles])
            text = open(comp, encoding="utf-8").read()
        self.assertEqual(text.count("= TextPlus"), 5)
        for style in ("Thin", "Regular", "ExtraLight", "Light", "Black"):
            self.assertIn('Style = Input { Value = "%s" }' % style, text)
        self.assertEqual(text.count('Font = Input { Value = "Roboto" }'), 5)
        self.assertNotIn("= Merge", text)
        self.assertNotIn("SourceOp", text)

class KitFramesTest(unittest.TestCase):
    """El kit exporta el PNG de cada frame, no siempre el del primero."""

    def test_un_png_por_frame_con_node(self):
        from d2f import calib as CAL
        tmp = tempfile.mkdtemp(prefix="d2f-kitfr-")
        self.addCleanup(shutil.rmtree, tmp, True)
        # con textos sin calibrar: sólo esos frames entran al kit
        def texto():
            return [{"name": "T", "visible": True,
                     "width": 100, "height": 40,
                     "center_x": 960, "center_y": 540,
                     "text": {"font_family": "KitTestFont",
                     "font_style": "Regular",
                     "font_size_px": 40, "content": "X"}}]
        designs = [
            {"frame": {"name": "Frame A"}, "layers": texto(),
             "source": {"frame_id": "11", "frame_name": "Frame A"}},
            {"frame": {"name": "Frame B - Condensed"}, "layers": texto(),
             "source": {"frame_id": "22",
                        "frame_name": "Frame B - Condensed"}},
        ]
        calls = []

        def fake_run(*args):
            out = args[args.index("--out") + 1]
            node = args[args.index("--node") + 1]
            calls.append(list(args))
            with open(os.path.join(out, "export.png"), "wb") as f:
                f.write(("frame-%s" % node).encode())

        wrote = []

        def fake_write(man, png, folder):
            wrote.append((man["frame"]["name"], png, folder))
            return os.path.join(folder, man["frame"]["name"] + ".comp")

        kit = os.path.join(tmp, "kit")
        CAL.export_kit_frames("/d/f.figcraft", designs, kit, tmp,
                              run=fake_run, write=fake_write)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0][calls[0].index("--node") + 1], "11")
        self.assertEqual(calls[1][calls[1].index("--node") + 1], "22")
        self.assertEqual(
            wrote[0][1],
            os.path.join(kit, "Kit Calibracion", "Frame A", "Frame A.png"))
        self.assertEqual(
            wrote[1][1],
            os.path.join(kit, "Kit Calibracion",
                         "Frame B - Condensed", "Frame B - Condensed.png"))
        with open(wrote[0][1], "rb") as f:
            self.assertEqual(f.read(), b"frame-11")
        with open(wrote[1][1], "rb") as f:
            self.assertEqual(f.read(), b"frame-22")

    def test_loader_apunta_al_png_del_frame(self):
        from d2f import calib as CAL
        tmp = tempfile.mkdtemp(prefix="d2f-kitfr2-")
        self.addCleanup(shutil.rmtree, tmp, True)
        designs = [
            {"frame": {"name": "Frame A", "width": 1920.0, "height": 1080.0},
             "source": {"frame_id": "11", "frame_name": "Frame A"},
             "layers": [{"name": "T", "visible": True,
                         "width": 100, "height": 40,
                         "center_x": 960, "center_y": 540,
                         "text": {"font_family": "KitTestFont",
                         "font_style": "Regular",
                         "font_size_px": 40, "content": "X"}}]},
            {"frame": {"name": "Frame B - Condensed", "width": 1920.0,
                       "height": 1080.0},
             "source": {"frame_id": "22",
                        "frame_name": "Frame B - Condensed"},
             "layers": [{"name": "T", "visible": True,
                         "width": 100, "height": 40,
                         "center_x": 960, "center_y": 540,
                         "text": {"font_family": "KitTestFont",
                         "font_style": "Regular",
                         "font_size_px": 40, "content": "X"}}]},
        ]

        def fake_run(*args):
            out = args[args.index("--out") + 1]
            node = args[args.index("--node") + 1]
            with open(os.path.join(out, "x.png"), "wb") as f:
                f.write(("frame-%s" % node).encode())

        comps = CAL.export_kit_frames("/d/f.figcraft", designs, tmp, tmp,
                                      run=fake_run)
        self.assertEqual(len(comps), 2)
        for comp, frame in zip(comps, ("Frame A", "Frame B - Condensed")):
            with open(comp, encoding="utf-8") as f:
                text = f.read()
            png = os.path.abspath(os.path.join(
                tmp, "Kit Calibracion", frame, frame + ".png"))
            self.assertIn(png, text)


class ConvertDirTest(unittest.TestCase):
    """Convertir deja todo dentro de la subcarpeta «Diseño Convertido»."""

    def test_convert_crea_subcarpeta(self):
        from unittest import mock
        import d2f.cli as CL
        import d2f.convert as CV
        import d2f.model as MD
        import d2f.mcp as MC

        manifest = {"source": {"frame_name": "F", "frame_id": "1"},
                    "frame": {"width": 1920.0, "height": 1080.0},
                    "layers": []}

        class FakeMCP:
            def __init__(self, **kw):
                pass

            def __enter__(self):
                return None

            def __exit__(self, *a):
                return False

        with tempfile.TemporaryDirectory() as d, \
             mock.patch.object(CL, "normalize",
                               lambda src, tmp: (os.path.join(tmp, "d.figcraft"),
                                                 "F")), \
             mock.patch.object(CL, "info", lambda p: {"pages": []}), \
             mock.patch.object(CL, "pick_frame",
                               lambda meta, **kw: {"id": "1", "name": "F",
                                                   "width": 1920.0,
                                                   "height": 1080.0}), \
             mock.patch.object(CL, "build_manifest",
                               lambda m, p, fr, outdir, scale=1.0:
                               (manifest, [])), \
             mock.patch.object(CL, "MCP", FakeMCP):
            res = CL.convert("x.figcraft", out=d, make_comp=False,
                             make_kit=False, log=lambda *a: None)
            self.assertEqual(
                res["outdir"],
                os.path.join(os.path.abspath(d), "Diseño Convertido", "F"))
            self.assertTrue(os.path.isdir(res["outdir"]))


class KitHandlersTest(unittest.TestCase):
    """La app conecta el botón del kit: los handlers deben existir."""

    def test_mainwindow_tiene_handlers_del_kit(self):
        from d2f.desktop_ui import MainWindow
        self.assertTrue(hasattr(MainWindow, "on_export_kit"))
        self.assertTrue(hasattr(MainWindow, "_kit_ready"))


class FrameDirTest(unittest.TestCase):
    """Nombres de carpeta por frame: saneado y desambiguación."""

    def test_sanea_solo_caracteres_invalidos(self):
        from d2f.calib import safe_frame_name
        self.assertEqual(safe_frame_name("Fuente 1"), "Fuente 1")
        self.assertEqual(safe_frame_name('a/b\\c:d*e?f"g<h>i|j'),
                         "a_b_c_d_e_f_g_h_i_j")
        self.assertEqual(safe_frame_name("   "), "frame")

    def test_desambigua_repetidos(self):
        from d2f.calib import frame_dir_name
        used = set()
        self.assertEqual(frame_dir_name("Lower Third", used), "Lower Third")
        self.assertEqual(frame_dir_name("Lower Third", used), "Lower Third (2)")
        self.assertEqual(frame_dir_name("Lower Third", used), "Lower Third (3)")


class MultiFrameTest(unittest.TestCase):
    """Documento con 2 frames: analizar, convertir y kit sin --frame."""

    def _man(self, name, fam):
        return {"frame": {"name": name, "width": 1920.0, "height": 1080.0},
                "source": {"frame_name": name},
                "layers": [{"name": fam, "center_x": 10.0, "center_y": 10.0,
                            "width": 100.0, "height": 20.0, "z": 0,
                            "opacity": 1, "figma_type": "TEXT",
                            "png": "capas/x.png",
                            "png_rect": {"x": 0, "y": 0, "w": 1, "h": 1},
                            "text": {"content": fam, "font_family": fam,
                                     "font_style": "Regular",
                                     "font_size_px": 40.0,
                                     "color": "#ffffff@100%"}}]}

    def test_analyze_designs_dos_frames(self):
        from unittest import mock
        import d2f.calib as C
        man1 = self._man("Fuente 1", "Lato")
        man2 = self._man("Fuente 2 - Condensed", "Roboto")
        class FakeMCP:
            def __init__(self, **kw): pass
            def __enter__(self): return self
            def __exit__(self, *a): return False
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch("d2f.convert.normalize",
                           return_value=(os.path.join(tmp, "d.figcraft"), "")), \
                mock.patch("d2f.convert.info", return_value={}), \
                mock.patch("d2f.convert.frames_of",
                           return_value=[{"name": "Fuente 1"},
                                         {"name": "Fuente 2 - Condensed"}]), \
                mock.patch("d2f.model.build_manifest",
                           side_effect=[(man1, []), (man2, [])]), \
                mock.patch("d2f.mcp.MCP", FakeMCP):
            out = C.analyze_designs("d.figcraft")
        self.assertEqual([m["frame"]["name"] for m in out],
                         ["Fuente 1", "Fuente 2 - Condensed"])

    def test_convert_sin_frame_procesa_todos(self):
        from unittest import mock
        import d2f.cli as CL
        class FakeMCP:
            def __init__(self, **kw): pass
            def __enter__(self): return self
            def __exit__(self, *a): return False
        man1 = self._man("Fuente 1", "Lato")
        man2 = self._man("Fuente 2 - Condensed", "Roboto")
        with tempfile.TemporaryDirectory() as tmp:
            def build(m, path, fr, outdir, scale=1.0):
                man = man1 if fr["name"] == "Fuente 1" else man2
                return man, []
            with mock.patch.object(CL, "normalize",
                                   return_value=(os.path.join(tmp, "d.figcraft"), "")), \
                    mock.patch.object(CL, "info", return_value={}), \
                    mock.patch.object(
                        CL, "pick_frame",
                        side_effect=lambda meta, name=None, frame_id=None,
                        page=None, **k: {
                            "name": name or "Fuente 1",
                            "id": 1 if (name or "F1") == "Fuente 1" else 2,
                            "width": 1920.0, "height": 1080.0}), \
                    mock.patch.object(CL, "frames_of",
                               return_value=[{"name": "Fuente 1", "id": 1},
                                             {"name": "Fuente 2 - Condensed",
                                              "id": 2}]), \
                    mock.patch.object(CL, "MCP", FakeMCP), \
                    mock.patch.object(CL, "build_manifest", side_effect=build):
                res = CL.convert("d.figcraft", None, None, tmp, 1.0,
                                 make_comp=False, make_kit=False,
                                 log=lambda *_: None)
        self.assertTrue(res["ok"])
        names = [f["frame"]["name"] for f in res["frames"]]
        self.assertEqual(names, ["Fuente 1", "Fuente 2 - Condensed"])
        self.assertEqual(len({f["outdir"] for f in res["frames"]}), 2)

    def test_cli_multi_frame_imprime_los_dos_resumenes(self):
        """main() sin --frame: convert() agrega por frame y _print no revienta."""
        import contextlib
        import io
        import d2f.cli as CL

        class FakeMCP:
            def __init__(self, **kw): pass
            def __enter__(self): return self
            def __exit__(self, *a): return False

        man1 = self._man("Fuente 1", "Lato")
        man2 = self._man("Fuente 2 - Condensed", "Roboto")
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "d.figcraft")
            with open(src, "wb") as f:
                f.write(b"x")

            def build(m, path, fr, outdir, scale=1.0):
                return (man1 if fr["name"] == "Fuente 1" else man2), []

            buf = io.StringIO()
            with mock.patch.object(CL, "normalize",
                                   return_value=(src, "")), \
                    mock.patch.object(CL, "info", return_value={}), \
                    mock.patch.object(
                        CL, "frames_of",
                        return_value=[{"name": "Fuente 1", "id": 1},
                                      {"name": "Fuente 2 - Condensed",
                                       "id": 2}]), \
                    mock.patch.object(
                        CL, "pick_frame",
                        side_effect=lambda meta, name=None, frame_id=None,
                        page=None, **k: {"name": name,
                                         "id": 1 if name == "Fuente 1" else 2,
                                         "width": 1920.0,
                                         "height": 1080.0}), \
                    mock.patch.object(CL, "MCP", FakeMCP), \
                    mock.patch.object(CL, "build_manifest", side_effect=build), \
                    contextlib.redirect_stdout(buf):
                code = CL.main([src, "-o", tmp, "--no-comp", "--no-kit"])

        out = buf.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("frame   : Fuente 1", out)
        self.assertIn("frame   : Fuente 2 - Condensed", out)
        self.assertEqual(out.count("salida  :"), 2)

    def test_kit_un_comp_por_frame(self):
        from d2f.calib import write_overlay_kit
        tmp = tempfile.mkdtemp(prefix="d2f-kit-")
        self.addCleanup(shutil.rmtree, tmp, True)
        ref = os.path.join(tmp, "r.png")
        tiny_png(ref)
        kits = [write_overlay_kit(m, ref, tmp)
                for m in (self._man("Fuente 1", "Lato"),
                          self._man("Fuente 2 - Condensed", "Roboto"))]
        self.assertEqual(len({os.path.dirname(k) for k in kits}), 2)
        for k in kits:
            self.assertTrue(os.path.isfile(k))


class BannerGroupsTest(unittest.TestCase):
    """El banner agrupa por frame: faltantes y calibradas independientes."""

    def _man(self, name, specs):
        return {"frame": {"width": 1920.0, "height": 1080.0, "name": name},
                "layers": [{"name": s[0], "center_x": 1, "center_y": 1,
                            "text": {"content": "x", "font_family": s[0],
                                     "font_style": s[1], "font_size_px": 40}}
                           for s in specs]}

    def test_separa_por_frame(self):
        import d2f.calib as C
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        old = os.environ.get("D2F_FONTS_JSON")
        os.environ["D2F_FONTS_JSON"] = os.path.join(d, "fonts.json")
        from d2f import fontdb
        self.addCleanup(fontdb.invalidate)
        self.addCleanup(lambda: os.environ.__setitem__("D2F_FONTS_JSON", old)
                        if old is not None
                        else os.environ.pop("D2F_FONTS_JSON", None))
        fontdb.save("Calibrada", "Regular", {"size_scale": 1.17,
                                             "tracking": [[85, 1.0]],
                                             "source": "manual"})
        man1 = self._man("Fuente 1", [("Calibrada", "Regular"),
                                      ("FaltaUno", "Bold")])
        man2 = self._man("Fuente 2 - Condensed", [("Calibrada", "Regular")])
        groups = C.banner_groups([man1, man2])
        self.assertEqual([g["name"] for g in groups],
                         ["Fuente 1", "Fuente 2 - Condensed"])
        self.assertEqual([s["family"] for s in groups[0]["missing"]],
                         ["FaltaUno"])
        self.assertEqual([s["family"] for s in groups[0]["calibrated"]],
                         ["Calibrada"])
        self.assertEqual(groups[1]["missing"], [])


class FilterGroupsTest(unittest.TestCase):
    def test_oculta_calibradas_y_cabeceras_vacias(self):
        groups = [
            {"name": "Fuente 1", "rows": [
                {"family": "A", "style": "Regular", "calibrated": True},
                {"family": "B", "style": "Bold", "calibrated": False}]},
            {"name": "Fuente 2 - Condensed", "rows": [
                {"family": "C", "style": "Light", "calibrated": True}]},
        ]
        out = CAL.filter_calibration_groups(groups, only_missing=True)
        self.assertEqual([g["name"] for g in out], ["Fuente 1"])
        self.assertEqual([r["family"] for r in out[0]["rows"]], ["B"])
        full = CAL.filter_calibration_groups(groups, only_missing=False)
        self.assertEqual(len(full), 2)
        self.assertEqual(sum(len(g["rows"]) for g in full), 3)
