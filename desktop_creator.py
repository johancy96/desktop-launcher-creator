#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Johancy Serrano
import configparser
import re
import shutil
import stat
import subprocess
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, font as tkfont, messagebox, ttk


PALETTE = {
    "bg": "#0b0d10",
    "sidebar": "#10141a",
    "surface": "#141920",
    "surface_alt": "#1a2028",
    "surface_hover": "#202732",
    "row_alt": "#171d25",
    "input": "#0f141a",
    "border": "#252d38",
    "border_strong": "#36404d",
    "fg": "#edf1f6",
    "muted": "#8b95a5",
    "accent": "#b8e86a",
    "accent_hover": "#c9f47e",
    "accent_pressed": "#9ccb50",
    "accent_soft": "#232c1a",
    "accent_ink": "#11150a",
    "danger": "#e56a6a",
    "danger_hover": "#f07d7d",
    "danger_pressed": "#c95454",
    "danger_soft": "#2b1919",
    "success": "#6fd08c",
    "scroll": "#2a323d",
}


class ToggleSwitch(tk.Canvas):
    """Interruptor tipo píldora para reemplazar el checkbutton clásico."""

    def __init__(self, parent, variable, bg, accent, off, knob):
        super().__init__(parent, width=44, height=24, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self.variable = variable
        self._accent = accent
        self._off = off
        self._knob = knob
        self.bind("<Button-1>", self._toggle)
        self.variable.trace_add("write", self._on_change)
        self._draw()

    def _on_change(self, *_args):
        self._draw()

    def _toggle(self, _event=None):
        self.variable.set(not self.variable.get())

    def _draw(self):
        self.delete("all")
        on = bool(self.variable.get())
        track = self._accent if on else self._off
        self.create_oval(0, 0, 24, 24, fill=track, outline=track)
        self.create_oval(20, 0, 44, 24, fill=track, outline=track)
        self.create_rectangle(12, 0, 32, 24, fill=track, outline=track)
        center = 32 if on else 12
        self.create_oval(center - 9, 3, center + 9, 21, fill=self._knob, outline="")



class DesktopEntryGenerator:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Generador .desktop")
        self.root.geometry("1040x700")
        self.root.minsize(880, 600)
        self.root.configure(bg=PALETTE["bg"])

        self.apps_dir = Path.home() / ".local/share/applications"
        self.icons_dir = Path.home() / ".local/share/icons"
        self.apps_dir.mkdir(parents=True, exist_ok=True)
        self.icons_dir.mkdir(parents=True, exist_ok=True)

        self.name_var = tk.StringVar()
        self.exec_var = tk.StringVar()
        self.icon_var = tk.StringVar()
        self.categories_var = tk.StringVar(value="Utility;")
        self.terminal_var = tk.BooleanVar(value=False)
        self.search_var = tk.StringVar()
        self.count_var = tk.StringVar()
        self.page_title_var = tk.StringVar()
        self.page_subtitle_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Listo para crear un nuevo acceso.")

        self.editing_path = None
        self.extracted_icon_path = None
        self._nav_items = {}
        self._active_view = "create"

        self.font_family = self._pick_font()
        self.font_body = (self.font_family, 10)
        self.font_body_bold = (self.font_family, 10, "bold")
        self.font_small = (self.font_family, 9)
        self.font_tiny = (self.font_family, 8, "bold")
        self.font_title = (self.font_family, 21, "bold")
        self.font_brand = (self.font_family, 16, "bold")
        self.font_button = (self.font_family, 10, "bold")
        self.font_nav = (self.font_family, 10, "bold")

        self._setup_styles()
        self._build_ui()
        self._set_window_icon()

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        self.show_view("create", refresh=False)

    def _pick_font(self):
        available = set(tkfont.families(self.root))
        for family in (
            "Inter",
            "Geist",
            "SF Pro Display",
            "Segoe UI",
            "Noto Sans",
            "Ubuntu",
            "Cantarell",
            "Liberation Sans",
            "DejaVu Sans",
        ):
            if family in available:
                return family
        return "Sans"

    def _set_window_icon(self):
        candidates = [
            Path(__file__).resolve().parent / "desktop_creator_icon.png",
            self.icons_dir / "hicolor/512x512/apps/desktop-creator.png",
        ]
        for candidate in candidates:
            if not candidate.is_file():
                continue
            try:
                self._window_icon = tk.PhotoImage(file=str(candidate))
                self.root.iconphoto(True, self._window_icon)
                return
            except tk.TclError:
                continue

    def _setup_styles(self):
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure(".", font=self.font_body)
        style.configure("TFrame", background=PALETTE["bg"])
        style.configure("TLabel", background=PALETTE["bg"], foreground=PALETTE["fg"])

        style.configure(
            "Modern.TEntry",
            fieldbackground=PALETTE["input"],
            foreground=PALETTE["fg"],
            insertcolor=PALETTE["accent"],
            bordercolor=PALETTE["border"],
            lightcolor=PALETTE["input"],
            darkcolor=PALETTE["input"],
            padding=(12, 9),
            relief="flat",
            font=self.font_body,
        )
        style.map(
            "Modern.TEntry",
            bordercolor=[("focus", PALETTE["accent"]), ("hover", PALETTE["border_strong"])],
            lightcolor=[("focus", PALETTE["accent"])],
            darkcolor=[("focus", PALETTE["accent"])],
        )

        style.configure(
            "Primary.TButton",
            background=PALETTE["accent"],
            foreground=PALETTE["accent_ink"],
            bordercolor=PALETTE["accent"],
            lightcolor=PALETTE["accent"],
            darkcolor=PALETTE["accent"],
            padding=(18, 9),
            font=self.font_button,
            relief="flat",
        )
        style.map(
            "Primary.TButton",
            background=[("active", PALETTE["accent_hover"]), ("pressed", PALETTE["accent_pressed"])],
            bordercolor=[("active", PALETTE["accent_hover"]), ("pressed", PALETTE["accent_pressed"])],
            foreground=[("disabled", PALETTE["muted"])],
        )

        style.configure(
            "Secondary.TButton",
            background=PALETTE["surface_alt"],
            foreground=PALETTE["fg"],
            bordercolor=PALETTE["border"],
            lightcolor=PALETTE["surface_alt"],
            darkcolor=PALETTE["surface_alt"],
            padding=(16, 9),
            font=self.font_body_bold,
            relief="flat",
        )
        style.map(
            "Secondary.TButton",
            background=[("active", PALETTE["surface_hover"]), ("pressed", PALETTE["surface_alt"])],
            bordercolor=[("active", PALETTE["border_strong"])],
            foreground=[("disabled", PALETTE["muted"])],
        )

        style.configure(
            "Danger.TButton",
            background=PALETTE["surface_alt"],
            foreground=PALETTE["danger"],
            bordercolor=PALETTE["border"],
            lightcolor=PALETTE["surface_alt"],
            darkcolor=PALETTE["surface_alt"],
            padding=(16, 9),
            font=self.font_body_bold,
            relief="flat",
        )
        style.map(
            "Danger.TButton",
            background=[("active", PALETTE["danger_soft"]), ("pressed", PALETTE["danger_soft"])],
            bordercolor=[("active", PALETTE["danger"])],
            foreground=[("disabled", PALETTE["muted"]), ("active", PALETTE["danger_hover"])],
        )

        style.configure(
            "Modern.Treeview",
            background=PALETTE["surface"],
            fieldbackground=PALETTE["surface"],
            foreground=PALETTE["fg"],
            bordercolor=PALETTE["surface"],
            lightcolor=PALETTE["surface"],
            darkcolor=PALETTE["surface"],
            borderwidth=0,
            rowheight=38,
            font=self.font_body,
        )
        style.map(
            "Modern.Treeview",
            background=[("selected", PALETTE["accent_soft"])],
            foreground=[("selected", PALETTE["fg"])],
        )
        style.configure(
            "Modern.Treeview.Heading",
            background=PALETTE["surface"],
            foreground=PALETTE["muted"],
            relief="flat",
            borderwidth=0,
            padding=(10, 9),
            font=self.font_tiny,
        )
        style.map("Modern.Treeview.Heading", background=[("active", PALETTE["surface"])])

        style.configure(
            "Modern.Vertical.TScrollbar",
            background=PALETTE["scroll"],
            troughcolor=PALETTE["surface"],
            bordercolor=PALETTE["surface"],
            arrowcolor=PALETTE["muted"],
            lightcolor=PALETTE["scroll"],
            darkcolor=PALETTE["scroll"],
            width=9,
        )
        style.map(
            "Modern.Vertical.TScrollbar",
            background=[("active", PALETTE["border_strong"]), ("pressed", PALETTE["accent_pressed"])],
        )
        style.layout(
            "Modern.Vertical.TScrollbar",
            [
                (
                    "Vertical.Scrollbar.trough",
                    {
                        "sticky": "ns",
                        "children": [
                            ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"}),
                        ],
                    },
                )
            ],
        )

    def _build_ui(self):
        shell = tk.Frame(self.root, bg=PALETTE["bg"])
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(1, weight=1)
        shell.rowconfigure(0, weight=1)

        self._build_sidebar(shell)
        self._build_main(shell)
        self.refresh_desktop_list(update_status=False)

    def _build_sidebar(self, parent):
        sidebar = tk.Frame(parent, bg=PALETTE["sidebar"], width=228)
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.grid_propagate(False)
        sidebar.columnconfigure(0, weight=1)
        sidebar.rowconfigure(3, weight=1)

        brand = tk.Frame(sidebar, bg=PALETTE["sidebar"])
        brand.grid(row=0, column=0, sticky="ew", padx=22, pady=(26, 34))

        logo = tk.Label(brand, bg=PALETTE["sidebar"], bd=0, highlightthickness=0)
        logo.grid(row=0, column=0, rowspan=2, sticky="w", padx=(0, 12))
        icon_source = Path(__file__).resolve().parent / "desktop_creator_icon.png"
        if not icon_source.is_file():
            icon_source = self.icons_dir / "hicolor/512x512/apps/desktop-creator.png"
        try:
            self._brand_icon = tk.PhotoImage(file=str(icon_source))
            factor = max(1, round(self._brand_icon.width() / 54))
            self._brand_icon = self._brand_icon.subsample(factor)
            logo.configure(image=self._brand_icon)
        except tk.TclError:
            logo.configure(text=".d", fg=PALETTE["accent"], font=(self.font_family, 14, "bold"))

        tk.Label(
            brand,
            text="Generador",
            bg=PALETTE["sidebar"],
            fg=PALETTE["fg"],
            font=self.font_brand,
        ).grid(row=0, column=1, sticky="sw")
        tk.Label(
            brand,
            text=".desktop",
            bg=PALETTE["sidebar"],
            fg=PALETTE["accent"],
            font=(self.font_family, 10, "bold"),
        ).grid(row=1, column=1, sticky="nw")

        tk.Label(
            sidebar,
            text="ESPACIO DE TRABAJO",
            bg=PALETTE["sidebar"],
            fg=PALETTE["muted"],
            font=self.font_tiny,
        ).grid(row=1, column=0, sticky="w", padx=24, pady=(0, 10))

        nav = tk.Frame(sidebar, bg=PALETTE["sidebar"])
        nav.grid(row=2, column=0, sticky="ew", padx=14)
        self._nav_items["create"] = self._make_nav_item(nav, "create", "+", "Crear acceso")
        self._nav_items["manage"] = self._make_nav_item(nav, "manage", "≡", "Administrar")

        footer = tk.Frame(sidebar, bg=PALETTE["sidebar"])
        footer.grid(row=4, column=0, sticky="ew", padx=24, pady=(0, 22))
        tk.Frame(footer, height=1, bg=PALETTE["border"]).pack(fill="x", pady=(0, 14))
        tk.Label(
            footer,
            text="v1.0  ·  Licencia MIT",
            bg=PALETTE["sidebar"],
            fg=PALETTE["muted"],
            font=self.font_small,
        ).pack(anchor="w")
        tk.Label(
            footer,
            text="Linux · Python + Tkinter",
            bg=PALETTE["sidebar"],
            fg=PALETTE["border_strong"],
            font=self.font_small,
        ).pack(anchor="w", pady=(3, 0))

    def _make_nav_item(self, parent, key, icon, label):
        item = tk.Frame(parent, bg=PALETTE["sidebar"], cursor="hand2")
        item.pack(fill="x", pady=2)

        indicator = tk.Frame(item, width=3, bg=PALETTE["sidebar"])
        indicator.pack(side="left", fill="y")

        icon_label = tk.Label(
            item,
            text=icon,
            bg=PALETTE["sidebar"],
            fg=PALETTE["muted"],
            font=(self.font_family, 14, "bold"),
            width=2,
        )
        icon_label.pack(side="left", padx=(14, 6), pady=9)

        text_label = tk.Label(
            item,
            text=label,
            bg=PALETTE["sidebar"],
            fg=PALETTE["muted"],
            font=self.font_nav,
            anchor="w",
        )
        text_label.pack(side="left", fill="x", expand=True, pady=9)

        for widget in (item, indicator, icon_label, text_label):
            widget.bind("<Button-1>", lambda _event, view=key: self.show_view(view))
            widget.bind("<Enter>", lambda _event, view=key: self._nav_hover(view, True))
            widget.bind("<Leave>", lambda _event, view=key: self._nav_hover(view, False))

        return {"frame": item, "indicator": indicator, "icon": icon_label, "label": text_label}

    def _nav_hover(self, key, entering):
        if key == self._active_view:
            return
        item = self._nav_items[key]
        bg = PALETTE["surface_hover"] if entering else PALETTE["sidebar"]
        fg = PALETTE["fg"] if entering else PALETTE["muted"]
        for widget in (item["frame"], item["icon"], item["label"], item["indicator"]):
            widget.configure(bg=bg)
        item["icon"].configure(fg=fg)
        item["label"].configure(fg=fg)

    def _set_nav_active(self, active_key):
        for key, item in self._nav_items.items():
            active = key == active_key
            bg = PALETTE["surface_alt"] if active else PALETTE["sidebar"]
            fg = PALETTE["accent"] if active else PALETTE["muted"]
            for widget in (item["frame"], item["icon"], item["label"], item["indicator"]):
                widget.configure(bg=bg)
            item["indicator"].configure(bg=PALETTE["accent"] if active else bg)
            item["icon"].configure(fg=fg)
            item["label"].configure(fg=fg)

    def _build_main(self, parent):
        main = tk.Frame(parent, bg=PALETTE["bg"])
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)

        header = tk.Frame(main, bg=PALETTE["bg"])
        header.grid(row=0, column=0, sticky="ew", padx=30, pady=(26, 18))
        header.columnconfigure(0, weight=1)
        tk.Label(
            header,
            textvariable=self.page_title_var,
            bg=PALETTE["bg"],
            fg=PALETTE["fg"],
            font=self.font_title,
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            header,
            textvariable=self.page_subtitle_var,
            bg=PALETTE["bg"],
            fg=PALETTE["muted"],
            font=self.font_small,
        ).grid(row=1, column=0, sticky="w", pady=(6, 0))

        content = tk.Frame(main, bg=PALETTE["bg"])
        content.grid(row=1, column=0, sticky="nsew", padx=30)
        content.columnconfigure(0, weight=1)
        content.rowconfigure(0, weight=1)
        self.content = content

        self.create_view = tk.Frame(content, bg=PALETTE["bg"])
        self.manage_view = tk.Frame(content, bg=PALETTE["bg"])
        for view in (self.create_view, self.manage_view):
            view.grid(row=0, column=0, sticky="nsew")
            view.columnconfigure(0, weight=1)
        self.create_view.rowconfigure(0, weight=1)
        self.manage_view.grid_remove()

        self._build_create_view()
        self._build_manage_view()

        status_outer = tk.Frame(main, bg=PALETTE["bg"])
        status_outer.grid(row=2, column=0, sticky="ew", padx=30, pady=(16, 22))
        status_bar = tk.Frame(
            status_outer,
            bg=PALETTE["surface"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
        )
        status_bar.pack(fill="x")
        tk.Label(
            status_bar,
            text="●",
            bg=PALETTE["surface"],
            fg=PALETTE["success"],
            font=(self.font_family, 8),
        ).pack(side="left", padx=(12, 8), pady=8)
        tk.Label(
            status_bar,
            textvariable=self.status_var,
            bg=PALETTE["surface"],
            fg=PALETTE["muted"],
            font=self.font_small,
            anchor="w",
        ).pack(side="left", fill="x", expand=True, padx=(0, 12), pady=8)

    def _build_create_view(self):
        card = tk.Frame(
            self.create_view,
            bg=PALETTE["surface"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
        )
        card.grid(row=0, column=0, sticky="nsew")
        card.columnconfigure(0, weight=1)
        card.rowconfigure(0, weight=1)

        canvas = tk.Canvas(card, bg=PALETTE["surface"], highlightthickness=0, bd=0)
        canvas.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(card, orient="vertical", command=canvas.yview, style="Modern.Vertical.TScrollbar")
        scroll.grid(row=0, column=1, sticky="ns")
        canvas.configure(yscrollcommand=scroll.set)
        self.form_canvas = canvas
        self.form_scroll = scroll

        form = tk.Frame(canvas, bg=PALETTE["surface"])
        self._form_window = canvas.create_window((0, 0), window=form, anchor="nw")
        form.columnconfigure(0, weight=1)

        body = tk.Frame(form, bg=PALETTE["surface"])
        body.grid(row=0, column=0, sticky="nsew", padx=26, pady=(20, 12))
        body.columnconfigure(0, weight=1)

        self._section(body, "Detalles de la aplicación").pack(fill="x", pady=(0, 12))

        exec_group, self._ent_exec, self._btn_exec = self._field(
            body,
            "Ejecutable o AppImage",
            self.exec_var,
            "Examinar",
            self.pick_executable,
            "Ruta del binario o archivo .AppImage que se abrirá.",
        )
        exec_group.pack(fill="x", pady=(0, 14))

        name_group, self._ent_name, _ = self._field(
            body,
            "Nombre visible",
            self.name_var,
            hint="Así aparecerá en el menú de aplicaciones.",
        )
        name_group.pack(fill="x", pady=(0, 18))

        tk.Frame(body, height=1, bg=PALETTE["border"]).pack(fill="x", pady=(0, 16))
        self._section(body, "Apariencia y comportamiento").pack(fill="x", pady=(0, 12))

        icon_group, self._ent_icon, self._btn_icon = self._field(
            body,
            "Ícono",
            self.icon_var,
            "Elegir",
            self.pick_icon,
            "Se extrae automáticamente de los AppImage; también puedes elegirlo a mano.",
        )
        icon_group.pack(fill="x", pady=(0, 14))

        cats_group, self._ent_cats, _ = self._field(
            body,
            "Categorías",
            self.categories_var,
            hint="Separa varias con punto y coma. Ejemplo: Utility;Development;",
        )
        cats_group.pack(fill="x", pady=(0, 16))

        terminal_row = tk.Frame(body, bg=PALETTE["surface"])
        terminal_row.pack(fill="x", pady=(0, 4))
        self.terminal_switch = ToggleSwitch(
            terminal_row,
            self.terminal_var,
            bg=PALETTE["surface"],
            accent=PALETTE["accent"],
            off=PALETTE["surface_hover"],
            knob="#f3f6fa",
        )
        self.terminal_switch.pack(side="left")
        terminal_text = tk.Frame(terminal_row, bg=PALETTE["surface"])
        terminal_text.pack(side="left", padx=(12, 0))
        terminal_title = tk.Label(
            terminal_text,
            text="Ejecutar en una terminal",
            bg=PALETTE["surface"],
            fg=PALETTE["fg"],
            font=self.font_body_bold,
        )
        terminal_title.pack(anchor="w")
        terminal_hint = tk.Label(
            terminal_text,
            text="Útil para scripts o herramientas de línea de comandos.",
            bg=PALETTE["surface"],
            fg=PALETTE["muted"],
            font=self.font_small,
        )
        terminal_hint.pack(anchor="w", pady=(2, 0))
        for widget in (terminal_row, terminal_text, terminal_title, terminal_hint):
            widget.bind("<Button-1>", lambda _event: self.terminal_var.set(not self.terminal_var.get()))

        footer = tk.Frame(card, bg=PALETTE["surface"])
        footer.grid(row=1, column=0, columnspan=2, sticky="ew")
        tk.Frame(footer, height=1, bg=PALETTE["border"]).pack(fill="x")
        actions = tk.Frame(footer, bg=PALETTE["surface"])
        actions.pack(fill="x", padx=26, pady=(14, 16))
        self._btn_clear = ttk.Button(actions, text="Nuevo / Limpiar", style="Secondary.TButton", command=self.clear_form)
        self._btn_clear.pack(side="left")
        self._btn_generate = ttk.Button(
            actions,
            text="Generar .desktop",
            style="Primary.TButton",
            command=self.generate_desktop,
        )
        self._btn_generate.pack(side="right")

        form.bind("<Configure>", self._on_form_configure)
        canvas.bind("<Configure>", self._on_canvas_configure)
        self._bind_form_wheel(body)

    def _section(self, parent, text):
        frame = tk.Frame(parent, bg=PALETTE["surface"])
        tk.Label(
            frame,
            text="●",
            bg=PALETTE["surface"],
            fg=PALETTE["accent"],
            font=(self.font_family, 7),
        ).pack(side="left", padx=(0, 8))
        tk.Label(
            frame,
            text=text.upper(),
            bg=PALETTE["surface"],
            fg=PALETTE["muted"],
            font=self.font_tiny,
        ).pack(side="left")
        tk.Frame(frame, height=1, bg=PALETTE["border"]).pack(side="left", fill="x", expand=True, padx=(12, 0))
        return frame

    def _field(self, parent, label, variable, button_text=None, button_command=None, hint=None):
        group = tk.Frame(parent, bg=PALETTE["surface"])
        tk.Label(
            group,
            text=label,
            bg=PALETTE["surface"],
            fg=PALETTE["fg"],
            font=self.font_body_bold,
        ).pack(anchor="w", pady=(0, 6))

        row = tk.Frame(group, bg=PALETTE["surface"])
        row.pack(fill="x")
        entry = ttk.Entry(row, textvariable=variable, style="Modern.TEntry")
        entry.pack(side="left", fill="x", expand=True)

        button = None
        if button_text:
            button = ttk.Button(row, text=button_text, style="Secondary.TButton", command=button_command)
            button.pack(side="left", padx=(8, 0))

        if hint:
            tk.Label(
                group,
                text=hint,
                bg=PALETTE["surface"],
                fg=PALETTE["muted"],
                font=self.font_small,
            ).pack(anchor="w", pady=(6, 0))

        return group, entry, button

    def _on_form_configure(self, _event=None):
        bbox = self.form_canvas.bbox("all")
        if not bbox:
            return
        self.form_canvas.configure(scrollregion=bbox)
        self._update_form_scrollbar()

    def _on_canvas_configure(self, event):
        self.form_canvas.itemconfigure(self._form_window, width=event.width)
        self._update_form_scrollbar()

    def _update_form_scrollbar(self):
        bbox = self.form_canvas.bbox("all")
        if not bbox:
            return
        needed = bbox[3] - bbox[1]
        available = self.form_canvas.winfo_height()
        if needed <= available + 2:
            if self.form_scroll.winfo_ismapped():
                self.form_scroll.grid_remove()
        elif not self.form_scroll.winfo_ismapped():
            self.form_scroll.grid()

    def _bind_form_wheel(self, widget):
        widget.bind("<Button-4>", self._scroll_form)
        widget.bind("<Button-5>", self._scroll_form)
        widget.bind("<MouseWheel>", self._scroll_form)
        for child in widget.winfo_children():
            self._bind_form_wheel(child)

    def _scroll_form(self, event):
        if getattr(event, "num", None) == 4:
            self.form_canvas.yview_scroll(-2, "units")
        elif getattr(event, "num", None) == 5:
            self.form_canvas.yview_scroll(2, "units")
        elif getattr(event, "delta", 0) > 0:
            self.form_canvas.yview_scroll(-2, "units")
        else:
            self.form_canvas.yview_scroll(2, "units")
        return "break"

    def show_view(self, name, refresh=True):
        if name not in ("create", "manage"):
            return
        self._active_view = name
        self.create_view.grid_remove()
        self.manage_view.grid_remove()

        if name == "create":
            self.create_view.grid()
            if self.editing_path:
                self.page_title_var.set("Editar acceso")
                self.page_subtitle_var.set(f"Modificando {self.editing_path.name}")
            else:
                self.page_title_var.set("Crear acceso")
                self.page_subtitle_var.set("Genera un lanzador .desktop y extrae el ícono de tus AppImage.")
        else:
            self.manage_view.grid()
            self.page_title_var.set("Administrar accesos")
            self.page_subtitle_var.set("Edita o elimina los lanzadores .desktop de tu usuario.")
            if refresh:
                self.refresh_desktop_list(update_status=True)

        self._set_nav_active(name)

    def _build_manage_view(self):
        self.manage_view.columnconfigure(0, weight=1)
        self.manage_view.rowconfigure(1, weight=1)

        toolbar = tk.Frame(self.manage_view, bg=PALETTE["bg"])
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        toolbar.columnconfigure(1, weight=1)

        tk.Label(
            toolbar,
            text="Buscar",
            bg=PALETTE["bg"],
            fg=PALETTE["muted"],
            font=self.font_body,
        ).grid(row=0, column=0, padx=(0, 10))
        search = ttk.Entry(toolbar, textvariable=self.search_var, style="Modern.TEntry", width=32)
        search.grid(row=0, column=1, sticky="w")
        self.search_entry = search
        self.search_var.trace_add("write", self._on_search_change)

        tk.Label(
            toolbar,
            textvariable=self.count_var,
            bg=PALETTE["bg"],
            fg=PALETTE["muted"],
            font=self.font_small,
        ).grid(row=0, column=2, padx=(14, 12))
        ttk.Button(toolbar, text="Actualizar", style="Secondary.TButton", command=self.refresh_desktop_list).grid(
            row=0, column=3
        )

        card = tk.Frame(
            self.manage_view,
            bg=PALETTE["surface"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
        )
        card.grid(row=1, column=0, sticky="nsew")
        card.columnconfigure(0, weight=1)
        card.rowconfigure(0, weight=1)

        table = tk.Frame(card, bg=PALETTE["surface"])
        table.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)

        columns = ("name", "exec", "icon", "file")
        self.tree = ttk.Treeview(table, columns=columns, show="headings", selectmode="browse", style="Modern.Treeview")
        self.tree.heading("name", text="NOMBRE", anchor="w")
        self.tree.heading("exec", text="EJECUTABLE", anchor="w")
        self.tree.heading("icon", text="ÍCONO", anchor="center")
        self.tree.heading("file", text="ARCHIVO", anchor="w")
        self.tree.column("name", width=160, minwidth=110, stretch=True)
        self.tree.column("exec", width=190, minwidth=110, stretch=True)
        self.tree.column("icon", width=80, minwidth=64, stretch=False, anchor="center")
        self.tree.column("file", width=140, minwidth=110, stretch=False)

        scroll = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview, style="Modern.Vertical.TScrollbar")
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.tree_scroll = scroll
        self.tree.bind("<Configure>", lambda _event: self._update_tree_scrollbar())
        self.tree.bind("<Double-1>", self.edit_selected)
        self.tree.bind("<Return>", self.edit_selected)
        self.tree.bind("<Delete>", lambda _event: self.delete_selected())
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)
        self.tree.tag_configure("odd", background=PALETTE["row_alt"])
        self.tree.tag_configure("even", background=PALETTE["surface"])

        self.empty_label = tk.Label(
            table,
            text="",
            bg=PALETTE["surface"],
            fg=PALETTE["muted"],
            font=self.font_body,
            justify="center",
        )

        actions = tk.Frame(self.manage_view, bg=PALETTE["bg"])
        actions.grid(row=2, column=0, sticky="ew", pady=(14, 0))
        actions.columnconfigure(0, weight=1)

        display_dir = str(self.apps_dir).replace(str(Path.home()), "~", 1)
        tk.Label(
            actions,
            text=f"Se guardan en {display_dir}",
            bg=PALETTE["bg"],
            fg=PALETTE["muted"],
            font=self.font_small,
        ).grid(row=0, column=0, sticky="w")
        self._btn_edit = ttk.Button(actions, text="Editar", style="Secondary.TButton", command=self.edit_selected)
        self._btn_edit.grid(row=0, column=1, padx=(0, 8))
        self._btn_delete = ttk.Button(actions, text="Eliminar", style="Danger.TButton", command=self.delete_selected)
        self._btn_delete.grid(row=0, column=2)
        self._btn_edit.state(["disabled"])
        self._btn_delete.state(["disabled"])

    def _on_tree_select(self, _event=None):
        if not hasattr(self, "_btn_edit"):
            return
        state = ["!disabled"] if self.tree.selection() else ["disabled"]
        self._btn_edit.state(state)
        self._btn_delete.state(state)

    def _on_search_change(self, *_args):
        if hasattr(self, "tree"):
            self.refresh_desktop_list(update_status=False)

    def _update_tree_scrollbar(self):
        if not hasattr(self, "tree_scroll"):
            return
        try:
            first, last = self.tree.yview()
            if last - first >= 0.999:
                if self.tree_scroll.winfo_ismapped():
                    self.tree_scroll.grid_remove()
            elif not self.tree_scroll.winfo_ismapped():
                self.tree_scroll.grid()
        except tk.TclError:
            return

    def clear_form(self):
        self.name_var.set("")
        self.exec_var.set("")
        self.icon_var.set("")
        self.categories_var.set("Utility;")
        self.terminal_var.set(False)
        self.editing_path = None
        self.extracted_icon_path = None
        self._btn_generate.configure(text="Generar .desktop")
        if self._active_view == "create":
            self.page_title_var.set("Crear acceso")
            self.page_subtitle_var.set("Genera un lanzador .desktop y extrae el ícono de tus AppImage.")
        self.status_var.set("Campos restablecidos — nuevo acceso.")

    def _slug(self, text: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", text.strip().lower()).strip("-")
        return slug or "custom-app"

    def _read_desktop_entry(self, path: Path):
        parser = configparser.ConfigParser(interpolation=None)
        parser.optionxform = str
        try:
            parser.read(path, encoding="utf-8")
            if "Desktop Entry" in parser:
                return dict(parser["Desktop Entry"])
        except Exception:
            pass
        return None

    @staticmethod
    def _entry_value(entry, key, default=""):
        if not entry:
            return default
        lowered = key.lower()
        for name, value in entry.items():
            if name.lower() == lowered:
                return value
        return default

    @staticmethod
    def _exec_path_from_field(value: str) -> str:
        raw = (value or "").strip()
        for code in ("%U", "%u", "%F", "%f", "%i", "%c", "%k"):
            raw = raw.replace(code, "")
        raw = raw.strip()
        if raw.startswith('"'):
            end = raw.find('"', 1)
            if end != -1:
                return raw[1:end]
        parts = raw.split()
        return parts[0] if parts else ""

    def _valid_extracted_icon(self, marker: str):
        """Devuelve la ruta del ícono solo si está dentro de icons_dir."""
        if not marker:
            return None
        try:
            candidate = Path(marker)
            if not candidate.is_absolute():
                return None
            resolved = candidate.resolve()
            icons_root = self.icons_dir.resolve()
            if icons_root not in resolved.parents:
                return None
            return resolved if resolved.is_file() else None
        except OSError:
            return None

    def _icon_referenced_elsewhere(self, icon_path: Path) -> bool:
        try:
            target = icon_path.resolve()
        except OSError:
            target = icon_path
        for desktop_file in self.apps_dir.glob("*.desktop"):
            entry = self._read_desktop_entry(desktop_file)
            icon_field = self._entry_value(entry, "Icon").strip()
            if not icon_field:
                continue
            try:
                if Path(icon_field).resolve() == target:
                    return True
            except OSError:
                continue
        return False

    def _update_desktop_database(self):
        if shutil.which("update-desktop-database"):
            subprocess.run(
                ["update-desktop-database", str(self.apps_dir)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

    @staticmethod
    def _section_set(section, key, value):
        for existing in list(section.keys()):
            if existing.lower() == key.lower():
                section[existing] = value
                return
        section[key] = value

    @staticmethod
    def _section_remove(section, key):
        for existing in list(section.keys()):
            if existing.lower() == key.lower():
                del section[existing]

    def _save_edited_desktop(self, path, name, exec_cmd, terminal, icon_path, categories, marker):
        """Actualiza el .desktop conservando claves y secciones ajenas a la app."""
        parser = configparser.ConfigParser(interpolation=None)
        parser.optionxform = str
        parser.read(path, encoding="utf-8")
        if "Desktop Entry" not in parser:
            parser.add_section("Desktop Entry")
        section = parser["Desktop Entry"]

        if not any(key.lower() == "type" for key in section):
            section["Type"] = "Application"

        self._section_set(section, "Name", name)
        self._section_set(section, "Exec", exec_cmd)
        self._section_set(section, "Terminal", "true" if terminal else "false")
        if icon_path:
            self._section_set(section, "Icon", icon_path)
        else:
            self._section_remove(section, "Icon")
        if categories:
            self._section_set(section, "Categories", categories)
        else:
            self._section_remove(section, "Categories")
        if marker:
            self._section_set(section, "X-DesktopCreator-ExtractedIcon", marker)
        else:
            self._section_remove(section, "X-DesktopCreator-ExtractedIcon")

        with path.open("w", encoding="utf-8") as handle:
            parser.write(handle)

    def refresh_desktop_list(self, select_path=None, update_status=True):
        if not hasattr(self, "tree"):
            return
        self.tree.delete(*self.tree.get_children())
        count = 0
        total = 0
        query = self.search_var.get().strip().lower()
        desktop_files = sorted(self.apps_dir.glob("*.desktop"), key=lambda p: p.name.lower())
        for desktop_file in desktop_files:
            total += 1
            entry = self._read_desktop_entry(desktop_file) or {}
            name = self._entry_value(entry, "Name", desktop_file.stem) or desktop_file.stem
            exec_raw = self._entry_value(entry, "Exec")
            icon_raw = self._entry_value(entry, "Icon").strip()
            marker = self._entry_value(entry, "X-DesktopCreator-ExtractedIcon").strip()
            icon_kind = "Extraído" if marker else ("Manual" if icon_raw else "—")
            haystack = f"{name} {exec_raw} {desktop_file.name}".lower()
            if query and query not in haystack:
                continue
            self.tree.insert(
                "",
                "end",
                iid=str(desktop_file),
                values=(name, self._exec_path_from_field(exec_raw), icon_kind, desktop_file.name),
                tags=("odd" if count % 2 else "even",),
            )
            count += 1

        if hasattr(self, "count_var"):
            if query:
                self.count_var.set(f"{count} de {total}")
            elif total == 1:
                self.count_var.set("1 acceso")
            else:
                self.count_var.set(f"{total} accesos")

        if hasattr(self, "empty_label"):
            if count == 0:
                text = (
                    "No hay coincidencias para tu búsqueda."
                    if query
                    else "Aún no hay accesos .desktop.\nCrea el primero desde «Crear acceso»."
                )
                self.empty_label.configure(text=text)
                self.empty_label.place(relx=0.5, rely=0.5, anchor="center")
            else:
                self.empty_label.place_forget()

        if update_status:
            location = str(self.apps_dir).replace(str(Path.home()), "~", 1)
            if count == 0:
                self.status_var.set(f"No hay accesos .desktop en {location}.")
            elif count == 1:
                self.status_var.set(f"1 acceso encontrado en {location}.")
            else:
                self.status_var.set(f"{count} accesos encontrados en {location}.")
        self.root.after_idle(self._update_tree_scrollbar)
        if select_path is not None:
            iid = str(Path(select_path))
            if self.tree.exists(iid):
                self.tree.selection_set(iid)
                self.tree.focus(iid)
                self.tree.see(iid)
        self._on_tree_select()

    def _selected_desktop_path(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Sin selección", "Selecciona un acceso .desktop de la lista.")
            return None
        return Path(selection[0])

    def edit_selected(self, event=None):
        path = self._selected_desktop_path()
        if path is None or not path.exists():
            return
        entry = self._read_desktop_entry(path)
        if not entry:
            messagebox.showerror("Error", f"No se pudo leer {path.name}.")
            return

        self.name_var.set(self._entry_value(entry, "Name") or path.stem)
        self.exec_var.set(self._exec_path_from_field(self._entry_value(entry, "Exec")))
        self.icon_var.set(self._entry_value(entry, "Icon"))
        self.categories_var.set(self._entry_value(entry, "Categories") or "Utility;")
        terminal = self._entry_value(entry, "Terminal", "false").strip().lower()
        self.terminal_var.set(terminal in {"true", "1", "yes"})
        marker = self._entry_value(entry, "X-DesktopCreator-ExtractedIcon").strip()
        self.extracted_icon_path = marker or None
        self.editing_path = path
        self._btn_generate.configure(text="Guardar cambios")
        self.show_view("create")
        self.status_var.set(f"Editando {path.name} — ajusta los campos y pulsa «Guardar cambios».")

    def delete_selected(self):
        path = self._selected_desktop_path()
        if path is None or not path.exists():
            return

        entry = self._read_desktop_entry(path) or {}
        marker = self._entry_value(entry, "X-DesktopCreator-ExtractedIcon").strip()
        icon_path = self._valid_extracted_icon(marker)

        detail = f"¿Eliminar el acceso «{path.name}»?"
        if icon_path:
            detail += f"\n\nTambién se eliminará el ícono extraído del AppImage:\n{icon_path}"
        if not messagebox.askyesno("Eliminar acceso", detail):
            return

        try:
            path.unlink()
        except OSError as exc:
            messagebox.showerror("Error", f"No se pudo eliminar el archivo:\n{exc}")
            return

        removed_icon = False
        if icon_path and not self._icon_referenced_elsewhere(icon_path):
            try:
                icon_path.unlink()
                removed_icon = True
            except OSError:
                pass

        if self.editing_path == path:
            self.clear_form()

        self._update_desktop_database()
        self.refresh_desktop_list(update_status=False)
        message = f"Eliminado: {path.name}"
        if removed_icon:
            message += f" — ícono eliminado: {icon_path.name}"
        elif icon_path:
            message += " — el ícono se conserva porque otro acceso lo usa"
        self.status_var.set(message)

    def pick_executable(self):
        path_str = filedialog.askopenfilename(title="Selecciona un ejecutable o .AppImage")
        if not path_str:
            return

        path = Path(path_str)
        self.exec_var.set(str(path))

        if not self.name_var.get().strip():
            clean_name = re.sub(r"[-_](x86_64|aarch64|arm64|linux).*", "", path.stem, flags=re.I)
            clean_name = clean_name.replace("-", " ").replace("_", " ").strip().title()
            self.name_var.set(clean_name or path.stem)

        if path.suffix.lower() == ".appimage":
            extracted_icon, internal_name, internal_cats = self.extract_appimage_metadata(path)
            if extracted_icon:
                self.icon_var.set(extracted_icon)
                self.extracted_icon_path = extracted_icon
                self.status_var.set(f"Ícono extraído: {extracted_icon}")
            else:
                self.status_var.set("No se encontró ícono automático en el AppImage.")
            if internal_name and messagebox.askyesno("Nombre detectado", f"¿Usar nombre interno '{internal_name}'?"):
                self.name_var.set(internal_name)
            if internal_cats:
                self.categories_var.set(internal_cats)

    def pick_icon(self):
        icon_path = filedialog.askopenfilename(
            title="Selecciona un ícono",
            filetypes=[("Imágenes", "*.png *.svg *.xpm *.jpg *.jpeg"), ("Todos", "*.*")],
        )
        if icon_path:
            self.icon_var.set(icon_path)
            self.extracted_icon_path = None

    def extract_appimage_metadata(self, appimage_path: Path):
        mode = appimage_path.stat().st_mode
        appimage_path.chmod(mode | stat.S_IXUSR)

        slug = self._slug(self.name_var.get() or appimage_path.stem)
        internal_name = None
        internal_cats = None
        icon_candidates = []

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            try:
                subprocess.run(
                    [str(appimage_path), "--appimage-extract"],
                    cwd=tmp_path,
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except subprocess.CalledProcessError:
                return None, None, None

            squash_root = tmp_path / "squashfs-root"
            if not squash_root.exists():
                return None, None, None

            desktop_files = list(squash_root.glob("*.desktop"))
            if desktop_files:
                parser = configparser.ConfigParser(interpolation=None)
                parser.optionxform = str
                try:
                    parser.read(desktop_files[0], encoding="utf-8")
                    if "Desktop Entry" in parser:
                        entry = parser["Desktop Entry"]
                        internal_name = entry.get("Name")
                        internal_cats = entry.get("Categories")
                        icon_field = entry.get("Icon")
                        if icon_field:
                            for f in squash_root.rglob("*"):
                                if f.is_file() and f.stem == icon_field and f.suffix.lower() in {".png", ".svg", ".xpm"}:
                                    icon_candidates.append(f)
                except Exception:
                    pass

            dir_icon = squash_root / ".DirIcon"
            if dir_icon.exists():
                resolved = dir_icon.resolve() if dir_icon.is_symlink() else dir_icon
                if resolved.is_file():
                    icon_candidates.append(resolved)

            pngs = [p for p in squash_root.rglob("*.png") if p.is_file()]
            pngs.sort(key=lambda p: p.stat().st_size, reverse=True)
            icon_candidates.extend(pngs)

            for candidate in icon_candidates:
                if not candidate.exists():
                    continue
                ext = candidate.suffix.lower() if candidate.suffix else ".png"
                if ext not in {".png", ".svg", ".xpm", ".jpg", ".jpeg"}:
                    ext = ".png"
                dest = self.icons_dir / f"{slug}{ext}"
                shutil.copy2(candidate, dest)
                return str(dest), internal_name, internal_cats

        return None, internal_name, internal_cats

    def generate_desktop(self):
        name = self.name_var.get().strip()
        exec_path = self.exec_var.get().strip()
        icon_path = self.icon_var.get().strip()
        categories = self.categories_var.get().strip()

        if not name or not exec_path:
            messagebox.showwarning("Faltan datos", "Indica al menos el nombre y la ruta del ejecutable.")
            return

        if categories and not categories.endswith(";"):
            categories += ";"

        editing = self.editing_path is not None
        if editing:
            desktop_file = self.editing_path
        else:
            desktop_file = self.apps_dir / f"{self._slug(name)}.desktop"
            if desktop_file.exists() and not messagebox.askyesno(
                "Ya existe",
                f"Ya existe «{desktop_file.name}».\n¿Deseas sobrescribirlo?",
            ):
                return

        previous_marker = ""
        if editing:
            previous_entry = self._read_desktop_entry(desktop_file) or {}
            previous_marker = self._entry_value(previous_entry, "X-DesktopCreator-ExtractedIcon").strip()

        exec_cmd = f'"{exec_path}"' if " " in exec_path else exec_path
        if exec_path.lower().endswith(".appimage"):
            exec_cmd = f"{exec_cmd} %U"

        extracted_marker = ""
        if icon_path and self.extracted_icon_path:
            try:
                if Path(icon_path).expanduser().resolve() == Path(self.extracted_icon_path).expanduser().resolve():
                    extracted_marker = self.extracted_icon_path
            except OSError:
                pass

        lines = [
            "[Desktop Entry]",
            "Type=Application",
            f"Name={name}",
            f"Exec={exec_cmd}",
            f"Terminal={'true' if self.terminal_var.get() else 'false'}",
        ]
        if icon_path:
            lines.append(f"Icon={icon_path}")
        if categories:
            lines.append(f"Categories={categories}")
        if extracted_marker:
            lines.append(f"X-DesktopCreator-ExtractedIcon={extracted_marker}")

        if editing:
            self._save_edited_desktop(
                desktop_file,
                name,
                exec_cmd,
                self.terminal_var.get(),
                icon_path,
                categories,
                extracted_marker,
            )
        else:
            desktop_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        desktop_file.chmod(desktop_file.stat().st_mode | stat.S_IXUSR)

        # Si se reemplazó el ícono extraído anterior, se limpia para no dejar huérfanos.
        if previous_marker and previous_marker != extracted_marker:
            old_icon = self._valid_extracted_icon(previous_marker)
            if old_icon and not self._icon_referenced_elsewhere(old_icon):
                try:
                    old_icon.unlink()
                except OSError:
                    pass

        self._update_desktop_database()
        self.refresh_desktop_list(select_path=desktop_file, update_status=False)

        action = "Actualizado" if editing else "Creado"
        self.status_var.set(f"{action}: {desktop_file.name}")
        messagebox.showinfo(
            "Listo",
            f"Acceso {('actualizado' if editing else 'creado')} en:\n{desktop_file}",
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = DesktopEntryGenerator(root)
    root.mainloop()
