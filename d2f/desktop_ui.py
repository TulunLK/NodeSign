#!/usr/bin/env python3
"""
Aplicación de escritorio nativa GTK4 para NodeSign.
No usa servidor web ni navegador: es una app GTK real.
"""

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gio, GLib, Gdk, GdkPixbuf

import json
import os
import re
import sys
import threading
import subprocess
import tempfile
import shutil
from pathlib import Path

# Imports compatibles con pyinstaller
try:
    from . import __version__
    from .calib import (VERIFIED_SOURCES, action_groups, analyze_designs, banner_groups, banner_state, banner_text,
                        conversion_plan, design_summary_text,
                        selection_plan, frame_choices,
                        source_label, auto_fonts,
                        calibrate_pair, export_kit_frames, font_status, measure, missing_fonts,
                        design_rows, row_action_label, row_targets, save_fonts,
                        save_manual,
                        save_pair, save_row_values, spec_for, write_calibration,
                        write_overlay_kit)
    from .mcp import MCP
    from .model import export_layer
    from . import fontdb, fonts
    from .cli import convert, convert_selected, effect_choices
    from .comp import available_presets
    from .settings import OUT_BASE
    from .update import check_status, restart, run_update
    from . import compat
except ImportError:
    import d2f
    __version__ = d2f.__version__
    from d2f.calib import (VERIFIED_SOURCES, action_groups, analyze_designs, banner_groups, banner_state, banner_text,
                           conversion_plan, design_summary_text,
                           selection_plan, frame_choices,
                           source_label, auto_fonts,
                           calibrate_pair, export_kit_frames, font_status, measure, missing_fonts,
                           design_rows, row_action_label, row_targets, save_fonts,
                           save_manual,
                           save_pair, save_row_values, spec_for, write_calibration,
                           write_overlay_kit)
    from d2f.mcp import MCP
    from d2f.model import export_layer
    from d2f import fontdb, fonts
    from d2f.cli import convert, convert_selected, effect_choices
    from d2f.comp import available_presets
    from d2f.settings import OUT_BASE
    from d2f.update import check_status, restart, run_update
    from d2f import compat

# -----------------------------------------------------------------------------
# Constantes y utilidades
# -----------------------------------------------------------------------------
APP_ID = "com.tulunlk.nodesign"
SUPPORTED_EXTS = [".figcraft", ".penpot", ".fig", ".json", ".zip"]
SUPPORTED_FILTERS = "*.figcraft,*.penpot,*.fig,*.json,*.zip"


def human_size(path: Path) -> str:
    """Tamaño legible de archivo."""
    try:
        size = path.stat().st_size
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"
    except Exception:
        return "—"


# -----------------------------------------------------------------------------
# Widget: Drop Zone con drag & drop nativo
# -----------------------------------------------------------------------------
class DropZone(Gtk.DropTarget):
    def __init__(self, callback):
        super().__init__()
        self.callback = callback
        self.set_gtypes([Gdk.FileList])
        self.connect("drop", self.on_drop)

    def on_drop(self, target, value, x, y):
        files = value.get_files()
        if files:
            file_path = files[0].get_path()
            if file_path and any(file_path.endswith(ext) for ext in SUPPORTED_EXTS):
                self.callback(file_path)
                return True
        return False


class DropZoneWidget(Gtk.Box):
    def __init__(self, on_file_selected):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.on_file_selected = on_file_selected
        self.set_css_classes(["drop-zone"])
        self.set_valign(Gtk.Align.CENTER)
        self.set_halign(Gtk.Align.CENTER)
        self.set_hexpand(True)

        # Drop target nativo GTK4
        drop_target = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        drop_target.connect("drop", self.on_drop)
        self.add_controller(drop_target)

        # Contenido visual
        icon = Gtk.Image.new_from_icon_name("document-open-symbolic")
        icon.set_pixel_size(48)
        icon.set_css_classes(["drop-icon"])

        title = Gtk.Label(label="Arrastra tu archivo aquí")
        title.add_css_class("drop-title")

        hint = Gtk.Label(label="o haz clic para seleccionar")
        hint.add_css_class("drop-hint")

        formats = Gtk.Label()
        formats.set_markup(
            'Formatos: <tt>.figcraft</tt> <tt>.penpot</tt> <tt>.fig</tt> <tt>.json</tt> (con carpeta <tt>images/</tt>)'
        )
        formats.add_css_class("drop-formats")

        self.append(icon)
        self.append(title)
        self.append(hint)
        self.append(formats)

        # Click para abrir selector
        gesture = Gtk.GestureClick.new()
        gesture.connect("pressed", self.on_click)
        self.add_controller(gesture)

    def on_drop(self, target, value, x, y):
        files = value.get_files()
        if files:
            file_path = files[0].get_path()
            if file_path and any(file_path.endswith(ext) for ext in SUPPORTED_EXTS):
                self.on_file_selected(file_path)
                self.add_css_class("drag-active")
                GLib.timeout_add(300, lambda: self.remove_css_class("drag-active") or False)
                return True
        return False

    def on_click(self, gesture, n_press, x, y):
        dialog = Gtk.FileDialog.new()
        dialog.set_title("Seleccionar archivo de diseño")
        filters = Gtk.FileFilter.new()
        filters.set_name("Archivos de diseño")
        for ext in SUPPORTED_EXTS:
            filters.add_pattern(f"*{ext}")
        dialog.set_filters(Gio.ListStore.new(filters))

        def on_open_done(dialog, result):
            try:
                file = dialog.open_finish(result)
                if file:
                    self.on_file_selected(file.get_path())
            except Exception as e:
                print(f"Error abriendo archivo: {e}")

        dialog.open(None, None, on_open_done)

    def set_drag_active(self, active: bool):
        if active:
            self.add_css_class("drag-active")
        else:
            self.remove_css_class("drag-active")


# -----------------------------------------------------------------------------
# Widget: Output Section (carpeta destino, preview, thumbnails)
# -----------------------------------------------------------------------------
class OutputSection(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self.set_visible(False)
        self.add_css_class("output-section")

    def show_result(self, result: dict):
        self.remove_all()

        # Header card
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        card.add_css_class("out-card")

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        header.add_css_class("out-header")
        header.set_margin_top(16)
        header.set_margin_bottom(16)
        header.set_margin_start(20)
        header.set_margin_end(20)

        badge = Gtk.Label(label="Listo")
        badge.add_css_class("out-badge")

        outdir = result.get("outdir", "")
        path_label = Gtk.Label(label=outdir)
        path_label.add_css_class("out-path")
        path_label.set_ellipsize(3)  # PANGO_ELLIPSIZE_END
        path_label.set_hexpand(True)
        path_label.set_selectable(True)

        open_btn = Gtk.Button(label="Abrir carpeta")
        open_btn.add_css_class("btn-link")
        open_btn.connect("clicked", lambda b: self.open_folder(outdir))

        header.append(badge)
        header.append(path_label)
        header.append(open_btn)
        card.append(header)

        # Body
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        body.set_margin_top(20)
        body.set_margin_bottom(20)
        body.set_margin_start(20)
        body.set_margin_end(20)

        # Preview image
        ref = result.get("referencia")
        if ref and os.path.exists(ref):
            try:
                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(ref, 800, 450, True)
                img = Gtk.Picture.new_for_pixbuf(pixbuf)
                img.set_content_fit(Gtk.ContentFit.CONTAIN)
                frame = Gtk.Frame()
                frame.set_child(img)
                frame.add_css_class("preview-frame")
                body.append(frame)
            except Exception as e:
                print(f"Error cargando preview: {e}")

        # Thumbnails grid
        capas = result.get("capas", [])
        if capas:
            grid = Gtk.FlowBox()
            grid.set_valign(Gtk.Align.START)
            grid.set_max_children_per_line(4)
            grid.set_min_children_per_line(1)
            grid.set_selection_mode(Gtk.SelectionMode.NONE)
            grid.add_css_class("out-grid")

            for capa_path in capas:
                if not os.path.exists(capa_path):
                    continue
                try:
                    pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(capa_path, 180, 101, True)
                    img = Gtk.Picture.new_for_pixbuf(pixbuf)
                    img.set_content_fit(Gtk.ContentFit.COVER)

                    thumb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
                    thumb.add_css_class("thumb")
                    thumb.append(img)

                    name = os.path.basename(capa_path)
                    label = Gtk.Label(label=name)
                    label.add_css_class("thumb-label")
                    label.set_ellipsize(3)
                    label.set_max_width_chars(20)
                    thumb.append(label)

                    grid.append(thumb)
                except Exception as e:
                    print(f"Error cargando thumbnail {capa_path}: {e}")

            body.append(grid)

        # JSON details (collapsible)
        expander = Gtk.Expander()
        expander.set_label("Ver JSON completo")
        json_text = Gtk.TextView()
        json_text.set_editable(False)
        json_text.set_monospace(True)
        json_text.set_wrap_mode(Gtk.WrapMode.NONE)
        json_text.get_buffer().set_text(str(result))
        json_text.add_css_class("out-json")
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_max_content_height(300)
        scrolled.set_propagate_natural_height(True)
        scrolled.set_child(json_text)
        expander.set_child(scrolled)
        body.append(expander)

        card.append(body)
        self.append(card)
        self.set_visible(True)

    def open_folder(self, path):
        try:
            subprocess.Popen(["xdg-open", path], start_new_session=True)
        except Exception as e:
            print(f"Error abriendo carpeta: {e}")

    def show_error(self, message: str):
        self.remove_all()
        err = Gtk.Label(label=message)
        err.add_css_class("error")
        err.set_wrap(True)
        err.set_margin_top(20)
        err.set_margin_bottom(20)
        self.append(err)
        self.set_visible(True)

    def remove_all(self):
        child = self.get_first_child()
        while child:
            next_child = child.get_next_sibling()
            self.remove(child)
            child = next_child


# -----------------------------------------------------------------------------
# Ventana principal
# -----------------------------------------------------------------------------
def _version_box():
    """Etiqueta de versión + botón Actualizar (oculto si no hay novedades)."""
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
    box.add_css_class("version-bar")
    box.set_halign(Gtk.Align.END)
    box.set_valign(Gtk.Align.START)
    label = Gtk.Label(label=f"v{__version__}")
    label.add_css_class("version-label")
    btn = Gtk.Button(label="Actualizar")
    btn.add_css_class("btn-update")
    btn.add_css_class("flat")
    btn.set_tooltip_text("Buscar actualizaciones en GitHub")
    btn.set_visible(False)
    box.append(label)
    box.append(btn)
    return box, label, btn


class MainWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app)
        self.set_title("NodeSign")
        self.set_default_size(1000, 950)
        self.set_icon_name("nodesign")

        # Variables de estado
        self.current_file = None
        self.converting = False
        self._last_manifest = None
        self._last_designs = []
        # última carpeta usada para generar comps de calibración (sesión)
        self._last_calib_dir = None
        # inventario de fuentes del sistema (una vez por arranque)
        try:
            fonts.ensure_system_scan()
        except Exception:
            pass

        # Layout principal
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_content(main_box)

        # Header bar (Adw): solo el título; la versión va en el cuerpo
        header = Adw.HeaderBar()
        header.set_title_widget(Gtk.Label(label="NodeSign"))
        main_box.append(header)
        GLib.timeout_add(700, self._check_updates)
        GLib.timeout_add(900, self._compat_startup_check)

        # Content con scroll, con la versión flotando arriba a la derecha
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)
        scrolled.set_hexpand(True)

        overlay = Gtk.Overlay()
        overlay.set_child(scrolled)
        version_box, self.version_label, self.update_btn = _version_box()
        self.update_btn.connect("clicked", self.on_update_clicked)
        version_box.set_halign(Gtk.Align.END)
        version_box.set_valign(Gtk.Align.START)
        version_box.set_margin_top(10)
        version_box.set_margin_end(20)
        overlay.add_overlay(version_box)
        main_box.append(overlay)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24)
        content.set_margin_top(32)
        content.set_margin_bottom(60)
        content.set_margin_start(20)
        content.set_margin_end(20)
        scrolled.set_child(content)

        # Title area
        title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        title_box.set_halign(Gtk.Align.CENTER)

        title = Gtk.Label(label="NodeSign")
        title.add_css_class("main-title")

        subtitle = Gtk.Label(label="Figma · Penpot · FigCraft → nodos de Fusion (DaVinci Resolve)")
        subtitle.add_css_class("main-subtitle")

        title_box.append(title)
        title_box.append(subtitle)
        content.append(title_box)

        # Drop zone
        self.drop_zone = DropZoneWidget(self.on_file_selected)
        self.drop_zone.set_size_request(-1, 160)
        self.drop_zone.set_vexpand(False)
        content.append(self.drop_zone)

        # Or divider
        divider = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        divider.add_css_class("or-divider")
        divider_label = Gtk.Label(label="O una ruta local")
        divider_label.add_css_class("or-label")
        divider.append(divider_label)
        content.append(divider)

        # Path input
        path_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.path_entry = Gtk.Entry()
        self.path_entry.set_placeholder_text("/home/alan/Descargas/mi-diseño.figcraft")
        self.path_entry.set_hexpand(True)
        self.path_entry.connect("activate", self.on_convert_clicked)
        path_box.append(self.path_entry)
        content.append(path_box)

        self.design_hint = Gtk.Label(label="")
        self.design_hint.add_css_class("dim-label")
        self.design_hint.set_halign(Gtk.Align.START)
        self.design_hint.set_visible(False)
        content.append(self.design_hint)

        # Aviso de estado de calibración de las fuentes del diseño cargado
        self.font_banner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,
                                   spacing=10)
        self.font_banner.set_visible(False)
        self.font_banner_label = Gtk.Label(label="")
        self.font_banner_label.set_wrap(True)
        self.font_banner_label.set_xalign(0.0)
        self.font_banner_label.set_hexpand(True)
        try:
            from gi.repository import Pango
            self.font_banner_label.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        except Exception:
            pass
        self.font_banner_btn = Gtk.Button(label="Calibrar faltantes…")
        self.font_banner_btn.set_visible(False)
        self.font_banner_btn.connect("clicked", self.on_calibrar_faltantes)
        # crece de forma natural: un Box vertical, sin tope de altura
        self.banner_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,
                                  spacing=8)
        self.banner_box.set_hexpand(True)
        self.banner_box.set_valign(Gtk.Align.CENTER)
        self.banner_box.append(self.font_banner_label)
        self.font_banner.append(self.banner_box)
        self.banner_btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,
                                   spacing=8)
        self.banner_btns.set_valign(Gtk.Align.CENTER)
        self.banner_btns.set_vexpand(False)
        self.font_banner_btn.set_valign(Gtk.Align.CENTER)
        self.font_banner_btn.set_vexpand(False)
        self.banner_btns.append(self.font_banner_btn)
        self.kit_btn = Gtk.Button(label="Exportar kit de calibración…")
        self.kit_btn.set_visible(False)
        self.kit_btn.set_tooltip_text(
            "Exporta la referencia del diseño y un comp con tus textos "
            "superpuestos para comparar en Fusion")
        self.kit_btn.connect("clicked", self.on_export_kit)
        self.kit_btn.set_valign(Gtk.Align.CENTER)
        self.kit_btn.set_vexpand(False)
        self.banner_btns.append(self.kit_btn)

        self.install_btn = Gtk.Button(label="Instalar fuente…")
        self.install_btn.set_visible(False)
        self.install_btn.set_tooltip_text(
            "Copia .ttf/.otf a ~/.local/share/fonts y refresca fc-cache")
        self.install_btn.connect("clicked", self.on_install_fonts_dialog)
        self.install_btn.set_valign(Gtk.Align.CENTER)
        self.install_btn.set_vexpand(False)
        self.banner_btns.append(self.install_btn)

        self.restart_btn = Gtk.Button(label="Reiniciar app ahora")
        self.restart_btn.set_visible(False)
        self.restart_btn.connect("clicked", self.on_restart_app)
        self.restart_btn.set_valign(Gtk.Align.CENTER)
        self.restart_btn.set_vexpand(False)
        self.banner_btns.append(self.restart_btn)
        self.font_banner.append(self.banner_btns)
        content.append(self.font_banner)
        self._font_missing = []

        # Selección de marcos a convertir (se llena tras analizar el diseño)
        self.frames_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.frames_box.set_visible(False)
        fhdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        flbl = Gtk.Label(label="Marcos a convertir:")
        flbl.add_css_class("opt-label")
        flbl.set_halign(Gtk.Align.START)
        flbl.set_hexpand(True)
        fhdr.append(flbl)
        self.frames_all_btn = Gtk.Button(label="Todos")
        self.frames_all_btn.add_css_class("flat")
        self.frames_all_btn.connect("clicked",
                                    lambda _b: self._set_all_frames(True))
        self.frames_none_btn = Gtk.Button(label="Ninguno")
        self.frames_none_btn.add_css_class("flat")
        self.frames_none_btn.connect("clicked",
                                     lambda _b: self._set_all_frames(False))
        fhdr.append(self.frames_all_btn)
        fhdr.append(self.frames_none_btn)
        self.frames_box.append(fhdr)
        self.frames_list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,
                                   spacing=4)
        self.frames_box.append(self.frames_list)
        content.append(self.frames_box)
        self._frame_checks = []

        # Banner de compatibilidad con FigCraft (se muestra solo si algo falla)
        self.compat_banner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,
                                     spacing=10)
        self.compat_banner.add_css_class("font-warn")
        self.compat_banner.set_visible(False)
        self.compat_label = Gtk.Label()
        self.compat_label.set_hexpand(True)
        self.compat_label.set_wrap(True)
        self.compat_label.set_xalign(0.0)
        self.compat_banner.append(self.compat_label)
        self.compat_copy_btn = Gtk.Button(
            label="Copiar diagnóstico para OpenCode")
        self.compat_copy_btn.connect("clicked", self.on_copy_compat_report)
        self.compat_copy_btn.set_valign(Gtk.Align.CENTER)
        self.compat_banner.append(self.compat_copy_btn)
        content.append(self.compat_banner)
        self._compat_report = None

        # Options
        # Options container
        options_container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)

        adv_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        opts_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)

        frame_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        frame_label = Gtk.Label(label="Frame (nombre o id, opcional)")
        frame_label.add_css_class("opt-label")
        frame_label.set_halign(Gtk.Align.START)
        self.frame_entry = Gtk.Entry()
        self.frame_entry.set_placeholder_text("Slide 16:9 - 1")
        self.frame_entry.connect("activate", self.on_convert_clicked)
        frame_box.append(frame_label)
        frame_box.append(self.frame_entry)
        opts_box.append(frame_box)

        scale_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        scale_label = Gtk.Label(label="Escala PNG")
        scale_label.add_css_class("opt-label")
        scale_label.set_halign(Gtk.Align.START)
        self.scale_spin = Gtk.SpinButton.new_with_range(0.1, 8.0, 0.5)
        self.scale_spin.set_value(1.0)
        self.scale_spin.connect("activate", self.on_convert_clicked)
        scale_box.append(scale_label)
        scale_box.append(self.scale_spin)
        opts_box.append(scale_box)

        anim_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        anim_label = Gtk.Label(label="Animación de texto")
        anim_label.add_css_class("opt-label")
        anim_label.set_halign(Gtk.Align.START)
        self.anim_ids = ["none", "scale-in", "letter-slide"]
        self.anim_dd = Gtk.DropDown.new_from_strings([
            "Sin animación",
            "Entrada (Reactor: Scale In)",
            "Letra a letra (Reactor: Letter Slide)",
        ])
        anim_box.append(anim_label)
        anim_box.append(self.anim_dd)
        opts_box.append(anim_box)
        adv_box.append(opts_box)

        # Efectos de capa (macros de Reactor)
        opts_box2 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        effect_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        effect_label = Gtk.Label(label="Efecto de capa")
        effect_label.add_css_class("opt-label")
        effect_label.set_halign(Gtk.Align.START)
        choices = effect_choices()
        self.effect_ids = [c[0] for c in choices]
        self.effect_dd = Gtk.DropDown.new_from_strings([c[1] for c in choices])
        effect_box.append(effect_label)
        effect_box.append(self.effect_dd)
        opts_box2.append(effect_box)

        vonk_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        vonk_label = Gtk.Label(label="Textos")
        vonk_label.add_css_class("opt-label")
        vonk_label.set_halign(Gtk.Align.START)
        self.vonk_check = Gtk.CheckButton(label="Enlazar a JSON (Vonk)")
        self.vonk_check.set_tooltip_text(
            "Cada texto lee un JSON editable en fusion/<frame>_textos.json; "
            "requiere Vonk Ultra instalado")
        vonk_box.append(vonk_label)
        vonk_box.append(self.vonk_check)
        opts_box2.append(vonk_box)
        adv_box.append(opts_box2)

        adv = Gtk.Expander(label="Opciones avanzadas")
        adv.set_expanded(False)
        adv.set_child(adv_box)
        options_container.append(adv)
        self.adv_expander = adv

        # Output directory selector
        out_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        out_label = Gtk.Label(label="Carpeta de salida")
        out_label.add_css_class("opt-label")
        out_label.set_halign(Gtk.Align.START)
        
        out_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.out_entry = Gtk.Entry()
        self.out_entry.set_placeholder_text("Por defecto: ~/Documentos/MotionGraphic/NodeSign/<frame>")
        self.out_entry.set_hexpand(True)
        
        self.out_btn = Gtk.Button(label="Examinar…")
        self.out_btn.connect("clicked", self.on_browse_out_clicked)
        
        out_row.append(self.out_entry)
        out_row.append(self.out_btn)
        
        out_box.append(out_label)
        out_box.append(out_row)
        options_container.append(out_box)
        content.append(options_container)

        # Convert button
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        btn_box.set_halign(Gtk.Align.CENTER)
        btn_box.set_margin_bottom(16)
        self.convert_btn = Gtk.Button(label="Convertir")
        self.convert_btn.add_css_class("btn-convert")
        self.convert_btn.connect("clicked", self.on_convert_clicked)
        self.calib_btn = Gtk.Button(label="Calibrar fuente…")
        self.calib_btn.set_tooltip_text(
            "Ajustar a mano el factor de tamaño y el tracking de una fuente")
        self.calib_btn.connect("clicked", lambda _b: self.manual_dialog())
        self.install_font_btn = Gtk.Button(label="Instalar fuente…")
        self.install_font_btn.set_tooltip_text(
            "Elegir una carpeta con .ttf/.otf/.ttc e instalarlas para el "
            "usuario y para todo el sistema (DaVinci Resolve incluido)")
        self.install_font_btn.connect("clicked", self.on_install_fonts_folder)
        btn_box.append(self.convert_btn)
        btn_box.append(self.calib_btn)
        btn_box.append(self.install_font_btn)
        content.append(btn_box)

        # Output section
        # (la calibración vive en el banner + el diálogo "Calibración manual")

        self.output = OutputSection()
        content.append(self.output)

        # Spinner (hidden initially)
        self.spinner = Gtk.Spinner()
        self.spinner.set_visible(False)
        btn_box.append(self.spinner)

        # Claro/oscuro en vivo: el banner, las insignias y la zona de arrastre
        # usan pares de color explícitos por modo.
        self._badges = []
        try:
            self._style_manager = Adw.StyleManager.get_default()
            self._style_manager.connect("notify::dark",
                                        lambda *_: self.apply_theme())
            self.apply_theme()
        except Exception:
            self._style_manager = None

    def apply_theme(self):
        dark = bool(self._style_manager and self._style_manager.get_dark())
        for w in (getattr(self, "drop_zone", None),
                  getattr(self, "font_banner", None)):
            if w is None:
                continue
            if dark:
                w.add_css_class("dark")
            else:
                w.remove_css_class("dark")
        for lbl, okc in getattr(self, "_badges", []):
            for c in ("badge-ok", "badge-warn", "dark", "dim-label"):
                lbl.remove_css_class(c)
            lbl.add_css_class("badge-ok" if okc else "badge-warn")
            if dark:
                lbl.add_css_class("dark")

    def on_file_selected(self, path: str):
        self.current_file = path
        self.path_entry.set_text(path)
        self.analyze_design_async(path)

    # --- análisis del diseño al elegirlo (precarga de Calibración manual) ---
    def analyze_design_async(self, path):
        ext = os.path.splitext(path or "")[1].lower()
        if ext not in (".figcraft", ".penpot", ".fig", ".json", ".zip"):
            return
        self.design_hint.set_text("Analizando el diseño…")
        self.design_hint.set_visible(True)

        def work():
            try:
                manifest = analyze_designs(path)
            except Exception as e:  # no romper la app por un archivo raro
                GLib.idle_add(self._design_ready, path, None,
                              "%s: %s" % (type(e).__name__, e))
                return
            GLib.idle_add(self._design_ready, path, manifest, None)

        threading.Thread(target=work, daemon=True).start()

    def _design_ready(self, path, manifests, error=None):
        if path != self.current_file:
            return False  # el usuario ya eligió otro archivo
        if error:
            self.design_hint.set_text("No se pudo analizar: %s" % error)
            self._show_compat_issue(
                compat.format_agent_bug_report(
                    {"components": {"parser": {"ok": False, "detail": error}},
                     "ok": False, "version": None},
                    error=error, sample_figcraft_path=path),
                "No se pudo analizar el diseño (%s)." % error)
            return False
        manifests = manifests or []
        self._last_designs = manifests
        self._last_manifest = manifests[0] if manifests else None
        self.design_hint.set_text(design_summary_text(manifests))
        self._refresh_frames(manifests)
        self.update_font_banner(manifests)
        try:
            ut, ue = compat.manifest_issues(manifests)
        except Exception:
            ut, ue = [], []
        if ut or ue:
            self._show_compat_issue(
                compat.format_agent_bug_report(
                    {"components": {"parser": {"ok": False,
                                               "detail": "tipos/efectos nuevos"}},
                     "ok": False, "version": None},
                    sample_figcraft_path=path,
                    unexpected={"unknown_types": ut, "unknown_effects": ue}),
                "Tipos o efectos nuevos en el diseño: %s"
                % ", ".join(sorted(set(ut) | set(ue))))
        elif os.path.splitext(path or "")[1].lower() == ".figcraft":
            threading.Thread(target=self._compat_worker,
                             args=(path,), daemon=True).start()
        return False

    # --- compatibilidad con FigCraft ---
    def _compat_startup_check(self):
        self._compat_worker(None)
        return False

    def _compat_worker(self, sample):
        try:
            res = compat.check_version_change(sample=sample)
        except Exception:
            res = None
        if res is not None:
            GLib.idle_add(self._compat_ready, res, sample)

    def _compat_ready(self, res, sample=None):
        if res.get("ok"):
            self.compat_banner.set_visible(False)
            self._compat_report = None
            return False
        self._show_compat_issue(
            compat.format_agent_bug_report(res, sample_figcraft_path=sample),
            "FigCraft %s detectado: hay incompatibilidades con NodeSign."
            % (res.get("version") or "nuevo"))
        return False

    def _show_compat_issue(self, report, text):
        self._compat_report = report
        esc = GLib.markup_escape_text
        self.compat_label.set_markup("<b>%s</b>" % esc(text))
        self.compat_banner.set_visible(True)

    def on_copy_compat_report(self, _btn=None):
        if not self._compat_report:
            return
        try:
            Gdk.Display.get_default().get_clipboard().set(self._compat_report)
            self.compat_copy_btn.set_label("Diagnóstico copiado ✓")
        except Exception:
            pass

    def _frame_markup(self, item):
        esc = GLib.markup_escape_text
        badge = "✓ Listo" if item["ready"] else "⚠ Sin calibrar"
        return "<b>%s</b>  (%d×%d — %s)  ·  %s · %s" % (
            esc(item["name"]), item["dims"][0], item["dims"][1],
            item["ori_text"], esc(item["summary"]), badge)

    def _refresh_frames(self, manifests):
        """Reconstruye la lista «Marcos a convertir» tras analizar el diseño."""
        child = self.frames_list.get_first_child()
        while child is not None:
            self.frames_list.remove(child)
            child = self.frames_list.get_first_child()
        self._frame_checks = []
        rows = frame_choices(manifests or [])
        if not rows:
            self.frames_box.set_visible(False)
            return
        ori_map = {"horizontal": "horizontal", "vertical": "vertical",
                   "square": "cuadrado"}
        for row in rows:
            cb = Gtk.CheckButton()
            cb.set_active(bool(row.get("active")))
            item = {
                "name": row["name"],
                "check": cb,
                "label": Gtk.Label(),
                "ready": bool(row.get("ready")),
                "summary": row.get("summary") or "",
                "dims": (int(round(row.get("width") or 0)),
                         int(round(row.get("height") or 0))),
                "ori_text": ori_map.get(row.get("orientation"),
                                        str(row.get("orientation") or "")),
            }
            lbl = item["label"]
            lbl.set_markup(self._frame_markup(item))
            lbl.set_halign(Gtk.Align.START)
            lbl.set_hexpand(True)
            cb.set_child(lbl)
            self.frames_list.append(cb)
            self._frame_checks.append(item)
        self.frames_box.set_visible(True)

    def _set_all_frames(self, active):
        for item in self._frame_checks:
            item["check"].set_active(bool(active))

    def _sync_frame_checks(self, manifests):
        """Refresca en vivo las insignias y marca los marcos ya calibrados."""
        if not self._frame_checks:
            return
        rows = {r["name"]: r for r in frame_choices(manifests or [])}
        for item in self._frame_checks:
            row = rows.get(item["name"])
            if not row:
                continue
            now = bool(row.get("ready"))
            if now and not item["ready"]:
                item["check"].set_active(True)
            item["ready"] = now
            item["summary"] = row.get("summary") or item["summary"]
            item["label"].set_markup(self._frame_markup(item))

    def update_font_banner(self, manifest):
        """Cartel ✓/⚠ con el estado de las fuentes de uno o varios frames."""
        mans = manifest if isinstance(manifest, (list, tuple)) else [manifest]
        self._sync_frame_checks(mans)
        st, seen = [], set()
        for man in mans:
            for f in font_status(man or {}):
                key = (f["family"].casefold(),
                       (f.get("style") or "").casefold(),
                       f.get("orientation"))
                if key not in seen:
                    seen.add(key)
                    st.append(f)
        bs = banner_state(st)
        self._font_missing = bs["missing"]
        self.font_banner.remove_css_class("font-ok")
        self.font_banner.remove_css_class("font-warn")
        self.install_btn.set_visible(False)
        self.restart_btn.set_visible(False)
        if not st:
            self.font_banner.set_visible(False)
            return
        def name(s, short=False):
            return source_label(s, short=short)
        # una fuente calibrada cuyo .ttf no está instalada también pide acción
        falta_instalar = any(not s.get("installed", True) for s in st)
        missing = [name(s) for s in self._font_missing]
        esc = GLib.markup_escape_text
        # los frames sin textos o con todo calibrado no ensucian el aviso
        shown = action_groups(banner_groups(mans))
        msg = (banner_text(shown, escape=esc) if shown else
               "✓ Todas las fuentes del proyecto están calibradas.")
        if not shown:
            self.font_banner.add_css_class("font-ok")
            self.font_banner_btn.set_visible(False)
            self.kit_btn.set_visible(False)
        else:
            self.font_banner.add_css_class("font-warn")
            self.font_banner_btn.set_label("Calibrar ahora…")
            self.font_banner_btn.set_visible(True)
            self.kit_btn.set_visible(True)
        self.install_btn.set_visible(bool(shown) and falta_instalar)
        self.font_banner_label.set_markup(msg)
        self.font_banner.set_visible(True)

    def on_install_fonts_dialog(self, _btn=None):
        """Elige .ttf/.otf, los copia a ~/.local/share/fonts y refresca."""
        dest = os.path.expanduser("~/.local/share/fonts")
        os.makedirs(dest, exist_ok=True)
        dialog = Gtk.FileDialog()
        dialog.set_title("Seleccionar archivos de fuente (.ttf / .otf) "
                         "para instalar")
        f = Gtk.FileFilter()
        f.set_name("Fuentes")
        for pat in ("*.ttf", "*.otf", "*.ttc"):
            f.add_pattern(pat)
        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(f)
        dialog.set_filters(filters)

        def picked(d, res):
            try:
                files = d.open_multiple_finish(res)
            except GLib.Error:
                return  # cancelar
            paths = [files.get_item(i).get_path()
                     for i in range(files.get_n_items())]
            self._install_busy = True
            self.install_btn.set_sensitive(False)

            def work():
                err = None
                try:
                    copied = fonts.install_font_files(paths)
                    # intento global opcional (pkexec pide contraseña gráfica)
                    fonts.install_fonts_global(dest)
                    if not copied:
                        err = "No se copió ningún archivo de fuente válido."
                except Exception as e:
                    err = str(e)
                GLib.idle_add(self._install_ready, err)

            threading.Thread(target=work, daemon=True).start()

        dialog.open_multiple(self, None, picked)

    def _install_ready(self, err=None):
        self.install_btn.set_sensitive(True)
        if err:
            self.font_banner_label.set_text("⚠ No se pudo instalar: %s" % err)
            return False
        self.font_banner.remove_css_class("font-warn")
        self.font_banner.add_css_class("font-ok")
        self.font_banner_label.set_text(
            "✓ Fuente(s) instalada(s) correctamente. Reiniciá NodeSign "
            "(y DaVinci Resolve si está abierto) para que detecte los cambios.")
        self.restart_btn.set_visible(True)
        self.install_btn.set_visible(False)
        return False

    def on_install_fonts_folder(self, _btn=None):
        """Instala una carpeta de fuentes para el usuario y para el sistema."""
        dialog = Gtk.FileDialog()
        dialog.set_title("Elegir carpeta con fuentes (.ttf / .otf / .ttc)")

        def picked(d, res):
            try:
                folder = d.select_folder_finish(res)
            except GLib.Error:
                return  # cancelar
            path = folder.get_path()
            if path:
                self._start_folder_install(path)

        dialog.select_folder(self, None, picked)

    def _start_folder_install(self, path):
        self.install_font_btn.set_sensitive(False)
        self.spinner.set_visible(True)
        self.spinner.start()

        def work():
            err, count = None, 0
            try:
                copied, _proc = fonts.install_fonts_system(path)
                count = len(copied)
                if not count:
                    err = ("No se encontraron fuentes .ttf/.otf/.ttc válidas "
                           "en la carpeta elegida.")
            except Exception as e:
                err = str(e)
            GLib.idle_add(self._fonts_folder_ready, count, err)

        threading.Thread(target=work, daemon=True).start()

    def _fonts_folder_ready(self, count, err=None):
        self.install_font_btn.set_sensitive(True)
        self.spinner.stop()
        self.spinner.set_visible(False)
        if err:
            self._show_message("Instalar fuente…", err)
            return False
        try:
            fonts.scan_system_fonts(force=True)
        except Exception:
            pass
        if self._last_designs:
            self.update_font_banner(self._last_designs)
        self._show_message(
            "Fuentes instaladas",
            "%d fuente(s) instalada(s) para el usuario "
            "(~/.local/share/fonts/nodesign) y para el sistema "
            "(/usr/share/fonts/nodesign).\n\n"
            "Reiniciá DaVinci Resolve y NodeSign si ya estaban abiertos para "
            "que detecten las fuentes nuevas." % count)
        return False

    def on_restart_app(self, _btn=None):
        os.execv(sys.executable, [sys.executable] + sys.argv)

    def on_calibrar_faltantes(self, _btn=None):
        # toda la calibración pasa por la tabla única; el diálogo ya
        # precarga todas las fuentes del diseño desde _last_manifest
        self.manual_dialog()

    def on_export_kit(self, _btn=None):
        """Exporta la referencia del diseño + un comp con los textos sin
        calibrar superpuestos, para comparar en Fusion."""
        if not self.current_file or not self._last_manifest:
            self.design_hint.set_text("Cargá un diseño primero.")
            self.design_hint.set_visible(True)
            return
        src = str(self.current_file)
        designs = list(self._last_designs) or [self._last_manifest]

        def start(folder):
            if not folder:
                return
            self._last_calib_dir = folder
            self.design_hint.set_text("Exportando el kit de calibración…")
            self.design_hint.set_visible(True)

            def work():
                tmp = None
                try:
                    tmp = tempfile.mkdtemp(prefix="d2f-kit-")
                    notes = []
                    comps = export_kit_frames(src, designs, folder, tmp,
                                              notes=notes)
                    GLib.idle_add(self._kit_ready, comps, folder, None, notes)
                except Exception as exc:  # noqa: BLE001
                    GLib.idle_add(self._kit_ready, None, folder, str(exc))
                finally:
                    if tmp:
                        shutil.rmtree(tmp, ignore_errors=True)

            threading.Thread(target=work, daemon=True).start()

        self.select_folder_with_title(
            "Elegir carpeta para el kit de calibración", start)

    def _kit_ready(self, comps, folder, err, notes=None):
        if err:
            self.design_hint.set_text("No se pudo exportar el kit: %s" % err)
            self.design_hint.set_visible(True)
            return
        if not comps:
            self.design_hint.set_text(
                "No hay frames con fuentes sin calibrar: no se exportó "
                "ninguna carpeta. Revisá el banner o convertí el diseño.")
            self.design_hint.set_visible(True)
            return
        frames = [os.path.basename(os.path.dirname(p)) for p in comps]
        lines = []
        for f, p in zip(frames, comps):
            lines.append("%s  (%s)" % (f, p))
            d = os.path.dirname(p)
            base = os.path.basename(p)
            if base.startswith("calibracion_") and base.endswith(".comp"):
                stem = base[len("calibracion_"):-len(".comp")]
                cmp_png = os.path.join(d, stem + "_comparacion.png")
                if os.path.isfile(cmp_png):
                    lines.append("  comparación: %s" % cmp_png)
        if notes:
            lines += [""] + list(notes)
        self.design_hint.set_text(
            "Kit listo: %d frame(s) — %s\n%s"
            % (len(comps), ", ".join(frames), "\n".join(lines)))
        self.design_hint.set_visible(True)
        if folder and os.path.isdir(folder):
            subprocess.Popen(["xdg-open", folder])
        self.manual_dialog()

    def on_browse_out_clicked(self, _btn):
        dialog = Gtk.FileDialog()
        dialog.set_title("Seleccionar carpeta de salida")
        dialog.select_folder(self, None, self.on_folder_selected)

    def select_calib_folder(self, callback):
        """Pide la carpeta donde guardar el .comp de calibración."""
        self.select_folder_with_title(
            "Elegir carpeta para guardar el .comp de calibración", callback)

    def select_folder_with_title(self, title, callback):
        dialog = Gtk.FileDialog()
        dialog.set_title(title)
        if self._last_calib_dir and os.path.isdir(self._last_calib_dir):
            dialog.set_initial_folder(
                Gio.File.new_for_path(self._last_calib_dir))

        def picked(d, r):
            try:
                folder = d.select_folder_finish(r)
            except Exception:  # cancelado: no hacemos nada
                return
            if folder:
                path = folder.get_path()
                if path:
                    self._last_calib_dir = path
                    callback(path)

        dialog.select_folder(self, None, picked)

    def on_folder_selected(self, dialog, result):
        try:
            folder = dialog.select_folder_finish(result)
            if folder:
                path = folder.get_path()
                if path:
                    self.out_entry.set_text(path)
        except Exception:
            pass

    def on_convert_clicked(self, _widget=None):
        if self.converting:
            return

        # Obtener archivo: drop zone o entry
        file_path = self.current_file or self.path_entry.get_text().strip()
        if not file_path:
            self.show_error("Seleccioná un archivo o poné una ruta")
            return

        frame = self.frame_entry.get_text().strip() or None
        scale = self.scale_spin.get_value()
        anim = self.anim_ids[self.anim_dd.get_selected()]
        effect = self.effect_ids[self.effect_dd.get_selected()]
        vonk = self.vonk_check.get_active()
        out = self.out_entry.get_text().strip() or None

        # Sin frame forzado en Opciones avanzadas: convertir sólo los frames
        # con las fuentes calibradas y omitir los que tienen pendientes.
        run_frames, skipped = None, []
        designs = list(self._last_designs or [])
        checks = list(self._frame_checks or [])
        if not frame and designs and checks:
            checked = [i["name"] for i in checks
                       if i["check"].get_active()]
            if not checked:
                self.show_error("Seleccioná al menos un Marco para convertir")
                return
            run_frames, skipped = selection_plan(
                frame_choices(designs), checked)
        elif not frame and designs:
            plan = conversion_plan(designs)
            if not plan["ready"]:
                self.show_error(
                    "Todas las fuentes del documento están sin calibrar.\n\n"
                    "Calibrá las fuentes pendientes en «Calibrar fuente…» "
                    "antes de convertir.\n\nPendientes:\n  "
                    + "\n  ".join(plan["skipped"]))
                return
            if plan["skipped"]:
                run_frames, skipped = plan["ready"], plan["skipped"]

        self.set_converting(True)
        self.output.set_visible(False)

        # Ejecutar conversión en thread aparte
        thread = threading.Thread(
            target=self.run_conversion,
            args=(file_path, frame, scale, anim, out, effect, vonk),
            kwargs={"frames": run_frames, "skipped": skipped},
            daemon=True
        )
        thread.start()

    def set_converting(self, converting: bool):
        self.converting = converting
        self.convert_btn.set_sensitive(not converting)
        self.convert_btn.set_label("Convirtiendo…" if converting else "Convertir")
        self.spinner.set_visible(converting)
        if converting:
            self.spinner.start()
        else:
            self.spinner.stop()

    def run_conversion(self, src, frame, scale, text_anim="none", out=None,
                       effect="none", link_text=False, frames=None,
                       skipped=None):
        try:
            clean = src.rstrip("\r\n")
            if frames:
                # sólo los frames listos: los omitidos se informan al final
                result = convert_selected(
                    clean, frames=frames, skipped=skipped, out=out,
                    scale=scale, make_comp=True, make_kit=True,
                    log=lambda m: print(m, file=sys.stderr),
                    text_anim=text_anim, effect=effect, link_text=link_text)
            else:
                # Llamar a la función convert directamente (misma que CLI)
                result = convert(
                    clean,
                    frame,
                    None,  # page
                    out,   # out
                    scale,
                    True,  # make_comp
                    True,  # make_kit
                    log=lambda m: print(m, file=sys.stderr),
                    text_anim=text_anim,
                    effect=effect,
                    link_text=link_text,
                )

            result["src"] = clean
            result["frame_name"] = frame

            # Agregar lista de capas
            capas_dir = os.path.join(result["outdir"], "capas")
            if os.path.isdir(capas_dir):
                result["capas"] = sorted(
                    os.path.join(capas_dir, f)
                    for f in os.listdir(capas_dir)
                )
            else:
                result["capas"] = []

            # UI en hilo principal
            GLib.idle_add(self.on_conversion_done, result)

        except Exception as e:
            GLib.idle_add(self.on_conversion_error, str(e))

    def on_conversion_done(self, result):
        self.set_converting(False)
        frames = result.get("frames") or []
        if frames and "manifest" not in result:
            result["manifest"] = frames[0].get("manifest")
        self.output.show_result(result)
        self._conversion_summary(result)
        try:
            if frames:
                mans = []
                for fr in frames:
                    if fr.get("manifest"):
                        with open(fr["manifest"], encoding="utf-8") as f:
                            mans.append(json.load(f))
                if mans:
                    self._last_manifest = mans[0]
                    self.update_font_banner(mans)
                return
            with open(result["manifest"], encoding="utf-8") as f:
                self._last_manifest = json.load(f)
            self.update_font_banner(self._last_manifest)
        except Exception:
            pass

    def _show_message(self, heading, body):
        """Aviso modal simple (Adw.MessageDialog acepta present() sin padre)."""
        dialog = Adw.MessageDialog(heading=heading, body=body)
        dialog.add_response("ok", "OK")
        dialog.set_default_response("ok")
        dialog.set_close_response("ok")
        dialog.present()

    def _conversion_summary(self, result):
        """Resumen de frames exportados y omitidos al terminar de convertir."""
        frames = result.get("frames") or []
        skipped = result.get("skipped_frames") or []
        if len(frames) <= 1 and not skipped:
            return
        lines = []
        if frames:
            lines.append("Exportados en «Diseño Convertido»:")
            for fr in frames:
                name = ((fr.get("frame") or {}).get("name")
                        or (fr.get("frame") or {}).get("id") or "Frame")
                lines.append("  • %s" % name)
        if skipped:
            if lines:
                lines.append("")
            lines.append("Omitidos por fuentes sin calibrar: %s"
                         % ", ".join(skipped))
            lines.append("Calibrá esas fuentes en «Calibrar fuente…» y volvé "
                         "a convertir para incluirlas.")
        self._show_message("Conversión terminada", "\n".join(lines))

    def guide_expander(self):
        """Guía rápida, siempre a mano: no hay que recordar comandos."""
        exp = Gtk.Expander(label="¿Cómo calibrar una fuente nueva? "
                                 "(Guía rápida)")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.set_margin_top(6)
        box.set_margin_start(12)
        pasos = [
            ("Paso 1 · automático por imagen",
             "Pulsá «Generar .comp de prueba», abrilo en Fusion y exportá un "
             "PNG 1920×1080. Volvé y pulsá «Medir PNG…»: guarda el factor."),
            ("Paso 2 · ajuste a ojo con «Manual…»",
             "Si en Fusion salió más chico → bajá el factor (≈0,03; 1,25 → "
             "1,22). Si salió más grande → subilo. Si salió más angosto → "
             "subí CharacterSpacing (≈0,005); si salió más ancho → bajalo."),
            ("Paso 3 · si querés exactitud total",
             "Repetí el par diseño/Fusion con los dos PNG y usá "
             "«Calibrar» (mide alto y ancho juntos)."),
        ]
        for titulo, texto in pasos:
            t = Gtk.Label(label=titulo)
            t.set_halign(Gtk.Align.START)
            t.add_css_class("opt-label")
            d = Gtk.Label(label=texto)
            d.set_wrap(True)
            d.set_halign(Gtk.Align.START)
            d.add_css_class("dim-label")
            box.append(t)
            box.append(d)
        exp.set_child(box)
        return exp

    def font_row(self, it, result):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        extra = " · estimada (OpenType)" if it.get("auto") else ""
        label = Gtk.Label(label="%s %s · %s px · capa %r%s"
                          % (it["family"], it.get("style") or "",
                             ("%g" % it["px"]) if it["px"] else "?",
                             it.get("layer") or "?", extra))
        label.set_halign(Gtk.Align.START)
        box.append(label)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        entry = Gtk.Entry()
        entry.set_placeholder_text("ruta al .comp de Fusion")
        entry.set_hexpand(True)
        pick = Gtk.Button(label="Elegir…")
        go = Gtk.Button(label="Calibrar")
        manual = Gtk.Button(label="Manual…")
        manual.set_tooltip_text("Ajustar el factor a ojo, sin .comp de Fusion")
        status = Gtk.Label(label="")
        status.set_halign(Gtk.Align.START)
        status.add_css_class("dim-label")

        def on_pick(_b):
            dialog = Gtk.FileDialog()
            dialog.set_title("Comp de Fusion con el mismo texto")
            filt = Gtk.FileFilter()
            filt.set_name("Comp de Fusion (*.comp)")
            filt.add_pattern("*.comp")
            dialog.set_default_filter(filt)
            dialog.open(self, None, lambda d, r: self._picked(d, r, entry))

        def on_cal(_b):
            path = entry.get_text().strip()
            if not path:
                status.set_text("Elegí primero el .comp de Fusion")
                return
            go.set_sensitive(False)
            status.set_text("Calibrando…")

            def work():
                try:
                    res = calibrate_pair(result.get("src") or "",
                                         path, layer=it.get("layer"))
                    saved = save_pair(res)
                    GLib.idle_add(done, res, saved, None)
                except Exception as e:  # noqa: BLE001
                    GLib.idle_add(done, None, None, str(e))

            def done(res, saved, err):
                go.set_sensitive(True)
                if err:
                    status.set_text("Error: %s" % err)
                    return
                status.set_text("Calibrado: factor %.4f → %s"
                                % (res["size_scale"], saved))
                GLib.timeout_add(600, self.on_convert_clicked, None)

            threading.Thread(target=work, daemon=True).start()

        def on_manual(_b):
            self.manual_dialog(it, status)

        gen = Gtk.Button(label="Generar .comp de prueba")
        gen.set_tooltip_text("Comp con los 5 tamaños de calibración de esta "
                             "fuente, para renderizar en Fusion")
        meas = Gtk.Button(label="Medir PNG…")
        meas.set_tooltip_text("Elegí el PNG exportado de ese comp en Resolve "
                              "y guarda el factor automáticamente")

        def on_gen(_b):
            def start(folder):
                if not folder:
                    return
                self._last_calib_dir = folder
                gen.set_sensitive(False)
                status.set_text("Generando comp de calibración en %s…" % folder)

                def work():
                    try:
                        pairs = write_calibration(
                            spec_for(it["family"], it.get("style")), folder)
                        GLib.idle_add(done, pairs[0][0], None)
                    except Exception as e:  # noqa: BLE001
                        GLib.idle_add(done, None, str(e))

                def done(path, err):
                    gen.set_sensitive(True)
                    if err:
                        status.set_text("Error: %s" % err)
                        return
                    status.set_text("Comp listo: %s · abrilo en Resolve y "
                                    "exportá un PNG 1920x1080" % path)
                    open_btn.set_visible(True)

                threading.Thread(target=work, daemon=True).start()

            self.select_calib_folder(start)

        def on_open_folder(_b):
            folder = self._last_calib_dir
            if folder and os.path.isdir(folder):
                subprocess.Popen(["xdg-open", folder])

        open_btn = Gtk.Button(label="Abrir carpeta")
        open_btn.set_visible(False)
        open_btn.set_tooltip_text("Abrir la carpeta donde quedó el .comp")

        def on_meas(_b):
            dialog = Gtk.FileDialog()
            dialog.set_title("PNG renderizado desde Resolve")
            filt = Gtk.FileFilter()
            filt.set_name("Imagen PNG (*.png)")
            filt.add_pattern("*.png")
            dialog.set_default_filter(filt)

            def picked(d, r):
                try:
                    path = d.open_finish(r).get_path()
                except Exception:  # noqa: BLE001
                    return
                meas.set_sensitive(False)
                status.set_text("Midiendo %s…" % os.path.basename(path))

                def work():
                    try:
                        res = measure(path)
                        v = (res.get("fonts") or {}).get(it["family"])
                        if not v:
                            raise RuntimeError("el PNG no coincide con la "
                                               "calibración de esta fuente")
                        fontdb.save(it["family"], it.get("style") or "Regular", {
                            "size_scale": v["size_scale"],
                            "tracking": sorted(v["tracking"].items()),
                            "source": "measured-comp",
                            "calibrated_at": __import__("datetime").date.today().isoformat(),
                        })
                        GLib.idle_add(done_m, v, None)
                    except Exception as e:  # noqa: BLE001
                        GLib.idle_add(done_m, None, str(e))

                def done_m(v, err):
                    meas.set_sensitive(True)
                    if err:
                        status.set_text("Error: %s" % err)
                        return
                    status.set_text("Medido: factor %.4f · %d tamaños"
                                    % (v["size_scale"], len(v["tracking"])))
                    GLib.timeout_add(1200, self.on_convert_clicked, None)

                threading.Thread(target=work, daemon=True).start()

            dialog.open(self, None, picked)

        gen.connect("clicked", on_gen)
        meas.connect("clicked", on_meas)
        open_btn.connect("clicked", on_open_folder)

        pick.connect("clicked", on_pick)
        go.connect("clicked", on_cal)
        manual.connect("clicked", on_manual)
        row.append(entry)
        row.append(pick)
        row.append(go)
        row.append(manual)
        box.append(row)
        row2 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        row2.append(gen)
        row2.append(meas)
        row2.append(open_btn)
        box.append(row2)
        box.append(status)
        return box

    def manual_dialog(self, it=None, status=None, only=None):
        """Calibración manual: se ingresa el Size de Fusion y el px del diseño."""
        it = it or {}
        win = Gtk.Window(title="Calibración manual", modal=True,
                         transient_for=self)
        win.set_default_size(680, 560)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        for edge in ("top", "bottom", "start", "end"):
            getattr(box, "set_margin_" + edge)(16)

        hint = Gtk.Label(
            label="Poné el Size exacto que ves en Fusion y los px del texto "
                  "en el diseño. El factor se calcula solo.")
        hint.set_wrap(True)
        hint.set_halign(Gtk.Align.START)
        hint.add_css_class("dim-label")
        box.append(hint)

        ori_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        ori_lab = Gtk.Label(label="Formato del proyecto")
        ori_lab.set_halign(Gtk.Align.START)
        # preset -> (ancho, alto); None = usa los valores de los spin
        presets = [
            ("1920 × 1080 (horizontal)", 1920, 1080),
            ("1080 × 1920 (vertical HD)", 1080, 1920),
            ("2160 × 3840 (vertical 4K)", 2160, 3840),
            ("1080 × 1080 (cuadrado)", 1080, 1080),
            ("Personalizado (ancho × alto de abajo)", None, None),
        ]
        ori = Gtk.DropDown.new_from_strings([p[0] for p in presets])
        ori_row.append(ori_lab)
        ori_row.append(ori)
        only_chk = Gtk.CheckButton(label="Mostrar solo sin calibrar")
        only_chk.set_valign(Gtk.Align.CENTER)
        only_chk.set_margin_start(16)
        ori_row.append(only_chk)
        box.append(ori_row)

        # ancho/alto reales del comp de Fusion: cualquier relación de aspecto
        res_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        res_row.append(Gtk.Label(label="Ancho"))
        fw_sp = Gtk.SpinButton.new_with_range(16, 8192, 1)
        fw_sp.set_digits(0)
        fw_sp.set_value(1920)
        fw_sp.set_tooltip_text("Ancho del frame en Fusion (px)")
        res_row.append(fw_sp)
        res_row.append(Gtk.Label(label="Alto"))
        fh_sp = Gtk.SpinButton.new_with_range(16, 8192, 1)
        fh_sp.set_digits(0)
        fh_sp.set_value(1080)
        fh_sp.set_tooltip_text("Alto del frame en Fusion (px): Size se "
                               "mide contra este valor")
        res_row.append(fh_sp)
        box.append(res_row)

        # cabecera fija fuera del scroll; las columnas se alinean con
        # Gtk.SizeGroup contra los widgets de cada fila
        header_grid = Gtk.Grid(column_spacing=8, row_spacing=0)
        header_grid.set_hexpand(True)
        header_grid.set_margin_start(4)
        # la barra vertical del ScrolledWindow no ocupa columna: se reserva
        # su ancho al final para que la cabecera no se corra a la izquierda
        header_grid.set_margin_end(14)
        col_groups = [Gtk.SizeGroup(mode=Gtk.SizeGroupMode.HORIZONTAL)
                      for _ in range(9)]
        for c, t in enumerate(("Fuente", "Estilo", "px diseño",
                               "Size (Fusion)", "Tracking", "Factor",
                               "Estado", "Acción")):
            lab = Gtk.Label(label=t)
            lab.add_css_class("calib-head")
            # el título arranca sobre el borde izquierdo de su campo
            lab.set_halign(Gtk.Align.START)
            lab.set_xalign(0.0)
            lab.set_margin_start(4)
            header_grid.attach(lab, c, 0, 1, 1)
            col_groups[c].add_widget(lab)
        # columna 8 = botón ×; el espaciador la hace del mismo ancho
        spacer = Gtk.Box()
        header_grid.attach(spacer, 8, 0, 1, 1)
        col_groups[8].add_widget(spacer)
        box.append(header_grid)
        sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        sep.set_margin_top(2)
        box.append(sep)

        grid = Gtk.Grid(column_spacing=8, row_spacing=8)
        grid.set_hexpand(True)
        grid.set_margin_start(4)

        rows = []
        headers = []
        header_items = {}
        cur_header = [None]
        grid_row = [0]

        def add_frame_header(name, fw=None, fh=None):
            title = "Frame: %s" % name
            if fw and fh:
                title += " (%d×%d — %s)" % (int(round(fw)), int(round(fh)),
                                            fontdb.get_orientation(fw, fh))
            lab = Gtk.Label(label=title)
            lab.set_halign(Gtk.Align.START)
            lab.set_xalign(0)
            lab.add_css_class("opt-label")
            grid.attach(lab, 0, grid_row[0], 9, 1)
            grid_row[0] += 1
            headers.append(lab)
            header_items[lab] = []
            cur_header[0] = lab

        def frame_w():
            return float(fw_sp.get_value())

        def frame_h():
            return float(fh_sp.get_value())

        def frame_ori():
            return fontdb.get_orientation(frame_w(), frame_h())

        def item_w(item):
            """Ancho real del frame de esa fila (diseños multi-formato)."""
            return float(item.get("frame_width") or frame_w())

        def item_h(item):
            """Alto real del frame de esa fila (diseños multi-formato)."""
            return float(item.get("frame_height") or frame_h())

        def item_ori(item):
            return (item.get("orientation")
                    or fontdb.get_orientation(item_w(item), item_h(item)))

        def apply_format():
            """El formato elegido pasa a ser el contexto de TODAS las filas."""
            w, h, o = frame_w(), frame_h(), frame_ori()
            for item in rows:
                item["frame_width"], item["frame_height"] = w, h
                item["orientation"] = o
            refresh_states()
            refresh_factors()

        def on_preset(_d=None, _p=None):
            i = ori.get_selected()
            if 0 <= i < len(presets) and presets[i][1]:
                fw_sp.set_value(presets[i][1])
                fh_sp.set_value(presets[i][2])
            apply_format()

        def badge_text(okc, installed):
            if okc:
                return "✓ Calibrada"
            return ("⚠ Sin calibrar" if installed
                    else "⚠ Sin calibrar · no instalada")

        def paint(item):
            """Sincroniza insignia y botón de la fila con su estado."""
            okc = item["okc"]
            b = item["badge"]
            b.set_label(badge_text(okc, item["installed"]))
            for cls in ("badge-ok", "badge-warn"):
                b.remove_css_class(cls)
            b.add_css_class("badge-ok" if okc else "badge-warn")
            a = item["act"]
            a.set_label(row_action_label(okc))
            a.remove_css_class("flat")
            a.remove_css_class("suggested-action")
            a.add_css_class("flat" if okc else "suggested-action")
            a.set_tooltip_text("Recalibrar sólo esta fuente" if okc
                               else "Calibrar sólo esta fuente")

        def refresh_states():
            """Recalcula ✓/⚠ de cada fila según la orientación de su frame."""
            for item in rows:
                fam = item["fam"].get_text().strip()
                style = item["sty"].get_text().strip() or "Regular"
                ent = (fontdb.lookup(fam, style, item_ori(item))
                       if fam else {})
                item["okc"] = bool(ent) and \
                    ent.get("source") in VERIFIED_SOURCES
                item["installed"] = fonts.style_installed(fam, style)
                paint(item)

        def refresh_banner():
            mans = [m for m in (getattr(self, "_last_designs", None) or [])
                    if m]
            if not mans and self._last_manifest:
                mans = [self._last_manifest]
            if mans:
                self.update_font_banner(mans)

        def save_item(item):
            """Guarda sólo esta fila, sin cerrar el diálogo."""
            fam = item["fam"].get_text().strip()
            if not fam:
                st.set_text("Falta la familia")
                return
            style = item["sty"].get_text().strip() or "Regular"
            size = item["size"].get_value()
            if size <= 0:
                st.set_text("%s %s: Size inválido" % (fam, style))
                return
            try:
                fac = save_row_values(fam, style, item["px"].get_value(),
                                      size, item["tr"].get_value(),
                                      item_h(item), item_w(item),
                                      item_ori(item))
            except Exception as e:  # noqa: BLE001
                st.set_text("%s %s: %s" % (fam, style, e))
                return
            item["dirty"] = False
            item["installed"] = fonts.style_installed(fam, style)
            item["okc"] = True
            paint(item)
            st.set_text("Guardado: %s %s · Size %.6g · factor %.4f"
                        % (fam, style, size, fac))
            if status is not None:
                status.set_text("Calibrado a mano: %s %s" % (fam, style))
            refresh_banner()
            if only_chk.get_active():
                apply_filter()

        def refresh_factors():
            for item in rows:
                px = item["px"].get_value()
                size = item["size"].get_value()
                fac = px / (item_h(item) * size) if size > 0 else 0.0
                item["fac"].set_text("%.4f" % fac)

        def add_row(prefill=None):
            prefill = prefill or {}
            fam0 = prefill.get("family") or ""
            style0 = prefill.get("style") or "Regular"
            px0 = float(prefill.get("px") or 100.0)
            row_fw = float(prefill.get("frame_width") or frame_w())
            row_fh = float(prefill.get("frame_height") or frame_h())
            row_ori = (prefill.get("orientation")
                       or fontdb.get_orientation(row_fw, row_fh))
            cur = fontdb.lookup(fam0, style0, row_ori) if fam0 else {}
            pts = cur.get("tracking") or []
            size0 = prefill.get("size")
            tr0 = prefill.get("tracking")
            if size0 is None:
                size0 = cur.get("fusion_size")
            if size0 is None:
                fac0 = float(cur.get("size_scale") or 1.16)
                size0 = px0 / (row_fh * fac0)
            fam = Gtk.Entry()
            fam.set_placeholder_text("p. ej. Open Sans")
            fam.set_text(fam0)
            fam.set_hexpand(True)
            fam.set_width_chars(14)
            sty = Gtk.Entry()
            sty.set_width_chars(9)
            sty.set_text(style0)
            spx = Gtk.SpinButton.new_with_range(1, 2000, 1)
            spx.set_digits(0)
            spx.set_value(px0)
            ssz = Gtk.SpinButton.new_with_range(0.001, 5.0, 0.001)
            ssz.set_digits(6)
            ssz.set_width_chars(10)
            ssz.set_value(float(size0))
            tr = Gtk.SpinButton.new_with_range(0.5, 1.5, 0.0005)
            tr.set_digits(4)
            tr.set_increments(0.0005, 0.005)
            tr.set_value(float(tr0) if tr0 is not None
                         else (float(pts[0][1]) if pts else 1.0))
            fac = Gtk.Label(label="")
            fac.add_css_class("dim-label")
            ent = fontdb.lookup(fam0, style0, row_ori) if fam0 else {}
            okc = ent.get("source") in VERIFIED_SOURCES
            installed = fonts.style_installed(fam0, style0)
            badge = Gtk.Label(label="")
            badge.add_css_class("badge-ok" if okc else "badge-warn")
            if self._style_manager and self._style_manager.get_dark():
                badge.add_css_class("dark")
            if not hasattr(self, "_badges"):
                self._badges = []
            self._badges.append((badge, okc))
            act = Gtk.Button()
            act.set_tooltip_text("Calibrar sólo esta fuente")
            delb = Gtk.Button(label="×")
            delb.set_tooltip_text("Quitar esta fuente")
            row_i = grid_row[0]
            grid_row[0] += 1
            for c, w in enumerate((fam, sty, spx, ssz, tr, fac, badge,
                                   act, delb)):
                grid.attach(w, c, row_i, 1, 1)
                col_groups[c].add_widget(w)
            item = {"grid": grid, "row": row_i, "fam": fam, "sty": sty,
                    "px": spx, "size": ssz, "tr": tr, "fac": fac,
                    "badge": badge, "act": act, "installed": installed,
                    "dirty": False, "okc": okc, "header": cur_header[0],
                    "frame_width": row_fw, "frame_height": row_fh,
                    "orientation": row_ori,
                    "widgets": (fam, sty, spx, ssz, tr, fac, badge, act,
                                delb)}
            paint(item)
            rows.append(item)
            if cur_header[0] is not None:
                header_items[cur_header[0]].append(item)
            spx.connect("value-changed", lambda _s: refresh_factors())
            ssz.connect("value-changed", lambda _s: refresh_factors())
            for w in (spx, ssz, tr):
                w.connect("value-changed",
                          lambda _s, it=item: it.__setitem__("dirty", True))
            act.connect("clicked", lambda _b, it=item: save_item(it))

            def remove(_b):
                if item in rows:
                    rows.remove(item)
                for w in (fam, sty, spx, ssz, tr, fac, badge, act, delb):
                    grid.remove(w)

            delb.connect("clicked", remove)
            refresh_factors()

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_child(grid)
        scroll.set_vexpand(True)
        scroll.set_min_content_height(170)
        box.append(scroll)

        pre = []
        groups = []
        designs = list(self._last_designs) or (
            [self._last_manifest] if self._last_manifest else [])
        multi = len([d for d in designs if d]) > 1
        for man in designs:
            if not man:
                continue
            fw = float((man.get("frame") or {}).get("width") or 0)
            fh = float((man.get("frame") or {}).get("height") or 0)
            if not groups and fw and fh:
                # el diálogo arranca con el formato real del primer frame
                fw_sp.set_value(int(round(fw)))
                fh_sp.set_value(int(round(fh)))
                for i, pre_i in enumerate(presets):
                    if pre_i[1] == int(round(fw)) and pre_i[2] == int(round(fh)):
                        ori.set_selected(i)
                        break
                else:
                    ori.set_selected(len(presets) - 1)
            rows_f = design_rows(man, frame_height=fh or None)
            pre.extend(rows_f)
            groups.append(((man.get("frame") or {}).get("name"), rows_f))
        if only:
            keys = {(f.casefold(), (s or "Regular").casefold())
                    for f, s in only}
            pre = [r for r in pre
                   if (r["family"].casefold(),
                       r["style"].casefold()) in keys]
            have = {(r["family"].casefold(), r["style"].casefold())
                    for r in pre}
            for f, s in only:
                if (f.casefold(), (s or "Regular").casefold()) not in have:
                    pre.append({"family": f, "style": s or "Regular",
                                "px": 100.0, "size": None, "tracking": None})
        if it.get("family"):
            key = (it["family"].casefold(), (it.get("style") or "").casefold())
            if not any((r["family"].casefold(),
                        r["style"].casefold()) == key for r in pre):
                pre.insert(0, {"family": it["family"],
                               "style": it.get("style") or "Regular",
                               "px": float(it.get("px") or 100.0)})
        if multi and groups:
            for name, rows_f in groups:
                if name:
                    row0 = rows_f[0] if rows_f else {}
                    add_frame_header(name, row0.get("frame_width"),
                                     row0.get("frame_height"))
                for prefill in rows_f:
                    add_row(prefill)
        else:
            for prefill in pre:
                add_row(prefill)
            if not pre:
                add_row()
        def apply_filter(*_a):
            only = only_chk.get_active()
            for item in rows:
                show = (not only) or (not item["okc"])
                for w in item["widgets"]:
                    w.set_visible(show)
            for lab in headers:
                lab.set_visible(any(not i["okc"] for i in header_items[lab])
                                if only else True)

        only_chk.set_active(any(not i["okc"] for i in rows))
        only_chk.connect("toggled", apply_filter)
        apply_filter()
        ori.connect("notify::selected", on_preset)
        fw_sp.connect("value-changed", lambda _s: apply_format())
        fh_sp.connect("value-changed", lambda _s: apply_format())

        add_btn = Gtk.Button(label="+ Agregar otra fuente")
        add_btn.set_halign(Gtk.Align.START)
        add_btn.connect("clicked", lambda _b: add_row())
        box.append(add_btn)

        st = Gtk.Label(label="")
        st.set_halign(Gtk.Align.START)
        st.set_wrap(True)
        st.add_css_class("dim-label")
        box.append(st)

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        actions.set_halign(Gtk.Align.END)
        cancel = Gtk.Button(label="Cancelar")
        ok = Gtk.Button(label="Guardar todo")
        ok.add_css_class("suggested-action")
        ok.set_tooltip_text("Guarda las filas ya calibradas y las que "
                            "editaste en esta sesión; no toca las estimadas")
        actions.append(cancel)
        actions.append(ok)
        box.append(actions)
        win.set_child(box)

        def close(_b=None):
            win.destroy()

        def save(_b):
            done, errs = [], []
            targets = row_targets(rows)
            if not targets:
                st.set_text("No hay cambios para guardar: las filas «⚠ Sin "
                            "calibrar» siguen con sus valores estimados. "
                            "Usá «Calibrar» en la fila que mediste en Fusion.")
                return
            for item in targets:
                fam = item["fam"].get_text().strip()
                if not fam:
                    continue
                style = item["sty"].get_text().strip() or "Regular"
                px = item["px"].get_value()
                size = item["size"].get_value()
                if size <= 0:
                    errs.append("%s %s: Size inválido" % (fam, style))
                    continue
                try:
                    fac = save_row_values(fam, style, px, size,
                                          item["tr"].get_value(),
                                          item_h(item), item_w(item),
                                          item_ori(item))
                    item["dirty"] = False
                    item["okc"] = True
                    item["installed"] = fonts.style_installed(fam, style)
                    paint(item)
                    done.append("%s %s · Size %.6g · factor %.3f"
                                % (fam, style, size, fac))
                except Exception as e:  # noqa: BLE001
                    errs.append("%s %s: %s" % (fam, style, e))
            if not done and not errs:
                st.set_text("Completá al menos una familia")
                return
            msg = ("Guardadas: " + "; ".join(done)) if done else ""
            if errs:
                msg += ("  |  Errores: " + "; ".join(errs))
            st.set_text(msg)
            if status is not None and done:
                status.set_text("Calibrado a mano: " + ", ".join(done))
            if done:
                refresh_banner()
            if errs:
                return
            GLib.timeout_add(900, close)
            GLib.timeout_add(1200, self.on_convert_clicked, None)

        cancel.connect("clicked", close)
        ok.connect("clicked", save)
        win.present()

    @staticmethod
    def _picked(dialog, result, entry):
        try:
            f = dialog.open_finish(result)
        except Exception:
            return
        if f:
            entry.set_text(f.get_path() or "")

    def on_conversion_error(self, error_msg):
        self.set_converting(False)
        self.output.show_error(f"Error: {error_msg}")

    def show_error(self, message):
        dialog = Adw.MessageDialog(
            heading="Error",
            body=message,
        )
        dialog.add_response("ok", "OK")
        dialog.set_default_response("ok")
        dialog.set_close_response("ok")
        # Adw.MessageDialog: present() sin argumentos; el padre va en la
        # creación de la ventana, no acá (GTK4 no acepta present(parent)).
        dialog.present()

    def _check_updates(self):
        """Consulta GitHub en segundo plano al arrancar."""
        def work():
            st = check_status()
            GLib.idle_add(self._update_ready, st)
        threading.Thread(target=work, daemon=True).start()
        return False  # one-shot

    def _update_ready(self, st):
        btn = getattr(self, "update_btn", None)
        if btn is None:
            return
        status = (st or {}).get("status")
        if status == "outdated":
            btn.set_label("Actualizar")
            btn.set_sensitive(True)
            btn.add_css_class("suggested-action")
            sha = (st.get("remote") or "")[:7]
            btn.set_tooltip_text("Hay una actualización disponible (%s)" % sha)
            btn.set_visible(True)
        else:
            # al día, sin red o sin git: sólo queda la etiqueta de versión
            btn.set_label("Actualizar")
            btn.remove_css_class("suggested-action")
            btn.set_visible(False)

    def on_update_clicked(self, _btn):
        if getattr(sys, "frozen", False):
            self.show_error("Actualización no disponible en modo ejecutable.")
            return
        self.update_btn.set_sensitive(False)
        self.update_btn.set_label("Actualizando…")

        def work():
            ok, msg = run_update()
            GLib.idle_add(self.on_update_done, ok, msg)

        threading.Thread(target=work, daemon=True).start()

    def on_update_done(self, ok, msg):
        btn = getattr(self, "update_btn", None)
        if btn is not None:
            btn.set_sensitive(True)
            btn.set_label("Actualizar")
        if not ok:
            dialog = Adw.MessageDialog(heading="Error al actualizar", body=msg)
            dialog.add_response("ok", "OK")
            dialog.present()
            return
        dialog = Adw.MessageDialog(
            heading="Actualizado",
            body=(msg + "\n\n¿Reiniciar NodeSign para usar la versión nueva?"),
        )
        dialog.add_response("later", "Después")
        dialog.add_response("restart", "Reiniciar ahora")
        dialog.set_default_response("restart")
        dialog.connect("response", self._on_update_response)
        dialog.present()

    def _on_update_response(self, _dialog, response):
        if response == "restart":
            restart()

# -----------------------------------------------------------------------------
# Application class
# -----------------------------------------------------------------------------
class Design2FusionApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.connect("activate", self.on_activate)

    def on_activate(self, app):
        win = MainWindow(app)
        win.present()


# -----------------------------------------------------------------------------
# CSS
# -----------------------------------------------------------------------------
CSS = """
/* GTK4-compatible CSS - using standard GTK properties */
@define-color accent_color #4a90d9;
@define-color text_color #2e3436;
@define-color background_color #f6f5f4;
@define-color base_color #ffffff;
@define-color border_color #c3b79e;
@define-color dim_text_color #6a6d76;
@define-color selected_bg_color #5a526e;

.font-ok {
    background-color: rgba(22, 163, 74, 0.16);
    border: 1px solid #16a34a;
    border-radius: 10px;
    padding: 10px 12px;
    color: #14532d;
}
.font-ok label { color: #14532d; }
.font-ok.dark {
    background-color: rgba(22, 163, 74, 0.30);
    color: #bbf7d0;
}
.font-ok.dark label { color: #bbf7d0; }
.font-ok button {
    background-color: transparent;
    border: 1px solid #14532d;
    border-radius: 6px;
    padding: 4px 10px;
    color: #14532d;
}
.font-ok.dark button { border-color: #bbf7d0; color: #bbf7d0; }

.font-warn {
    background-color: rgba(217, 119, 6, 0.20);
    border: 1px solid #d97706;
    border-radius: 10px;
    padding: 10px 12px;
    color: #78350f;
}
.font-warn label { color: #78350f; }
.font-warn.dark {
    background-color: rgba(217, 119, 6, 0.32);
    color: #fde68a;
}
.font-warn.dark label { color: #fde68a; }
.font-warn button {
    background-color: transparent;
    border: 1px solid #78350f;
    border-radius: 6px;
    padding: 4px 10px;
    color: #78350f;
}
.font-warn.dark button { border-color: #fde68a; color: #fde68a; }

.calib-head {
  font-weight: 700;
  color: @theme_fg_color;
}

.badge-ok {
    background-color: rgba(22, 163, 74, 0.16);
    color: #14532d;
    border-radius: 6px;
    padding: 1px 8px;
}
.badge-ok.dark { background-color: rgba(22, 163, 74, 0.30); color: #bbf7d0; }
.badge-warn {
    background-color: rgba(217, 119, 6, 0.20);
    color: #78350f;
    border-radius: 6px;
    padding: 1px 8px;
}
.badge-warn.dark { background-color: rgba(217, 119, 6, 0.32); color: #fde68a; }
.drop-zone {
    border: 2px dashed #c3b79e;
    border-radius: 16px;
    background-color: #f6f5f4;
    color: #2e3436;
    padding: 48px 24px;
    min-width: 400px;
    min-height: 200px;
}
.drop-zone label { color: #2e3436; }
.drop-zone.dark {
    background-color: #2a2b2f;
    border-color: #5b5f66;
    color: #f2f2f2;
}
.drop-zone.dark label { color: #f2f2f2; }
.drop-zone:hover {
    border-color: #4a90d9;
    background-color: #f0efe9;
}
.drop-zone.dark:hover { background-color: #34363b; }
.drop-zone.drag-active {
    border-color: #4a90d9;
    background-color: #e8e7e3;
}
.drop-zone.dark.drag-active { background-color: #3d3f45; }
.drop-icon { font-size: 48px; margin-bottom: 12px; }
.drop-title { font-size: 18px; font-weight: 600; margin-bottom: 6px; }
.drop-hint { font-size: 13px; }
.drop-formats { margin-top: 16px; font-size: 12px; }
.drop-zone .drop-hint, .drop-zone .drop-formats { color: #5f646c; }
.drop-zone.dark .drop-hint, .drop-zone.dark .drop-formats { color: #b9bdc4; }
.drop-formats tt {
    background-color: #ffffff;
    color: #2e3436;
    padding: 2px 6px;
    border-radius: 4px;
    margin: 0 2px;
}
.drop-zone.dark .drop-formats tt { background-color: #3a3c42; color: #f2f2f2; }

.or-divider {
    margin: 24px 0;
    color: #6a6d76;
    font-size: 13px;
    padding-left: 20px;
    padding-right: 20px;
}
.or-divider horizontal {
    border-bottom: 1px solid #c3b79e;
}
.or-label { color: #6a6d76; font-size: 13px; }

.version-bar {
    background: rgba(74, 144, 217, 0.12);
    border-bottom: 1px solid #c3b79e;
    padding: 8px 20px;
}
.version-label { font-size: 12px; font-weight: 600; color: #2e3436; }
.btn-update {
    background: transparent; border: 1px solid #c3b79e; color: #6a6d76;
    padding: 6px 12px; border-radius: 6px; font-size: 13px;
}
.btn-update:hover {
    border-color: #4a90d9;
    color: #4a90d9;
}

.entry, .spinbutton {
    border-radius: 8px;
    border: 1px solid #c3b79e;
    background: #ffffff;
}
.entry:focus, .spinbutton:focus {
    border-color: #4a90d9;
}

.opt-label { font-size: 12px; color: #6a6d76; margin-bottom: 6px; }

.btn-convert {
    padding: 14px 36px;
    border-radius: 10px;
    border: none;
    background: #4a90d9;
    color: #ffffff;
    font-weight: 600;
    font-size: 15px;
}
.btn-convert:hover:not(.disabled) {
    background: #357abd;
}
.btn-convert.disabled {
    opacity: 0.5;
}

.output-section { margin-top: 36px; }
.out-card {
    border: 1px solid #c3b79e;
    border-radius: 14px;
    background: linear-gradient(180deg, #f6f5f4 0%, #ffffff 100%);
}
.out-header {
    background: rgba(74, 144, 217, 0.12);
    border-bottom: 1px solid #c3b79e;
    padding: 16px 20px;
}
.out-badge {
    background: #4a90d9;
    color: #ffffff;
    font-size: 11px;
    font-weight: 700;
    padding: 4px 10px;
    border-radius: 999px;
    text-transform: uppercase;
}
.out-path { font-family: monospace; font-size: 13px; color: #2e3436; }
.btn-link {
    background: transparent;
    border: 1px solid #c3b79e;
    color: #6a6d76;
    padding: 8px 14px;
    border-radius: 8px;
    font-size: 13px;
}
.btn-link:hover {
    border-color: #4a90d9;
    color: #4a90d9;
}

.preview-frame { border-radius: 10px; border: 1px solid #c3b79e; }
.thumb { border-radius: 8px; background: #ffffff; }
.thumb-label { padding: 6px 8px; font-size: 11px; color: #ffffff; background: linear-gradient(0deg, rgba(0,0,0,0.55), transparent); }
.out-json {
    background: #ffffff;
    border: 1px solid #c3b79e;
    border-radius: 10px;
    padding: 14px;
    font-size: 12px;
    font-family: monospace;
}
.error {
    color: #cc0000;
    background: rgba(204, 0, 0, 0.1);
    border: 1px solid #cc0000;
    padding: 14px;
    border-radius: 10px;
    margin-top: 16px;
}

.main-title { font-size: 28px; font-weight: 700; }
.main-subtitle { color: #6a6d76; font-size: 14px; }
"""

def load_css():
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS.encode())
    Gtk.StyleContext.add_provider_for_display(
        Gdk.Display.get_default(),
        provider,
        Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )


# -----------------------------------------------------------------------------
# Entry point
# -----------------------------------------------------------------------------
def main():
    load_css()
    app = Design2FusionApp()
    return app.run([sys.argv[0]] if sys.argv else None)


if __name__ == "__main__":
    sys.exit(main())