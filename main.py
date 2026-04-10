"""
InformeLab v1.3.0 — Generador de Informes de Laboratorio Microbiológico
Punto de entrada principal con interfaz gráfica (tkinter).
"""

VERSION = "1.3.0"

import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from datetime import datetime
from typing import Optional

import pandas as pd
from PIL import ImageTk, Image as PILImage

# Ajustar path para imports cuando se ejecuta como .exe (PyInstaller)
if getattr(sys, "frozen", False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, BASE_DIR)

from modules.data_loader import load_file, get_preview, detect_unit, get_treatments
from modules.validators import validate_all, normalizar_columnas
from modules.stats_analyzer import (
    descriptive_stats, anova_test, tukey_hsd,
    needs_log_transform, apply_log_transform,
)
from modules.pdf_generator import generate_report


class InformeLab(tk.Tk):
    """Ventana principal de la aplicación."""

    def __init__(self):
        super().__init__()

        self.title(f"InformeLab v{VERSION} — Generador de Informes Microbiológicos")
        self.geometry("900x750")
        self.minsize(800, 650)
        self.configure(bg="#f0f2f5")

        # Estado interno
        self.df: Optional[pd.DataFrame] = None
        self.filepath: Optional[str] = None
        self.validated: bool = False

        self._create_widgets()
        self._update_status("Listo. Seleccione un archivo Excel o CSV para comenzar.")

    # ─── Construcción de la GUI ──────────────────────────────────

    def _create_widgets(self):
        """Crea todos los widgets de la ventana principal."""
        # Estilo ttk
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", padding=6, font=("Segoe UI", 10))
        style.configure("TLabel", font=("Segoe UI", 10), background="#f0f2f5")
        style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"), background="#f0f2f5")
        style.configure("TCheckbutton", font=("Segoe UI", 10), background="#f0f2f5")
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"))

        # Contenedor principal con scroll
        main_canvas = tk.Canvas(self, bg="#f0f2f5", highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=main_canvas.yview)
        self.scrollable_frame = ttk.Frame(main_canvas, style="TFrame")
        style.configure("TFrame", background="#f0f2f5")

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: main_canvas.configure(scrollregion=main_canvas.bbox("all"))
        )

        main_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        main_canvas.configure(yscrollcommand=scrollbar.set)

        # Bind mousewheel
        def _on_mousewheel(event):
            main_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        main_canvas.bind_all("<MouseWheel>", _on_mousewheel)

        main_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        frame = self.scrollable_frame
        pad = {"padx": 15, "pady": 5}

        # ── Logo + Título ──
        header_frame = ttk.Frame(frame)
        header_frame.pack(fill="x", **pad)

        # Intentar cargar logo
        self._logo_image = None
        for logo_name in ("logo_cenipalma.png", "logo_cenipalma.jpg", "logo_cenipalma.jpeg"):
            logo_path = os.path.join(BASE_DIR, "assets", logo_name)
            if os.path.exists(logo_path):
                try:
                    img = PILImage.open(logo_path)
                    img.thumbnail((180, 80), PILImage.LANCZOS)
                    self._logo_image = ImageTk.PhotoImage(img)
                    logo_label = ttk.Label(header_frame, image=self._logo_image)
                    logo_label.pack(side="left", padx=(0, 15))
                except Exception:
                    pass
                break

        title_frame = ttk.Frame(header_frame)
        title_frame.pack(side="left", anchor="w")
        ttk.Label(
            title_frame, text=f"InformeLab v{VERSION}", style="Header.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            title_frame, text="Generador de Informes de Laboratorio Microbiológico",
        ).pack(anchor="w")

        ttk.Separator(frame, orient="horizontal").pack(fill="x", padx=15, pady=10)

        # ── Sección 1: Selector de archivo ──
        file_frame = ttk.LabelFrame(frame, text=" 1. Archivo de datos ", padding=10)
        file_frame.pack(fill="x", **pad)

        row_file = ttk.Frame(file_frame)
        row_file.pack(fill="x")

        self.file_var = tk.StringVar(value="Ningún archivo seleccionado")
        ttk.Label(row_file, textvariable=self.file_var, width=60).pack(side="left", fill="x", expand=True)
        ttk.Button(row_file, text="Examinar...", command=self._browse_file).pack(side="right")

        # ── Sección 2: Vista previa ──
        preview_frame = ttk.LabelFrame(frame, text=" 2. Vista previa de datos ", padding=10)
        preview_frame.pack(fill="x", **pad)

        # Treeview para tabla
        tree_container = ttk.Frame(preview_frame)
        tree_container.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(tree_container, height=5, show="headings")
        tree_scroll_y = ttk.Scrollbar(tree_container, orient="vertical", command=self.tree.yview)
        tree_scroll_x = ttk.Scrollbar(tree_container, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=tree_scroll_y.set, xscrollcommand=tree_scroll_x.set)

        self.tree.pack(side="left", fill="both", expand=True)
        tree_scroll_y.pack(side="right", fill="y")
        tree_scroll_x.pack(side="bottom", fill="x")

        # ── Sección 3: Metadatos ──
        meta_frame = ttk.LabelFrame(frame, text=" 3. Metadatos del informe ", padding=10)
        meta_frame.pack(fill="x", **pad)

        # Grid de campos
        campos = [
            ("Analista:", "analista_var", "entry", None),
            ("Fecha análisis (YYYY-MM-DD):", "fecha_var", "entry", None),
            ("Institución:", "inst_var", "combo", ["Cenipalma"]),
            ("Proyecto / Referencia:", "proyecto_var", "entry", None),
            ("Método utilizado:", "metodo_var", "combo", ["Recuento en placa"]),
            ("Toma de muestra:", "muestra_var", "combo",
             ["Muestra tomada por Cenipalma", "Muestra remitida al laboratorio"]),
        ]

        for i, (label, var_name, widget_type, values) in enumerate(campos):
            ttk.Label(meta_frame, text=label).grid(row=i, column=0, sticky="w", pady=3, padx=(0, 10))
            var = tk.StringVar()
            setattr(self, var_name, var)

            if widget_type == "combo":
                w = ttk.Combobox(meta_frame, textvariable=var, values=values, width=40, state="readonly")
                w.current(0)
            else:
                w = ttk.Entry(meta_frame, textvariable=var, width=42)

            w.grid(row=i, column=1, sticky="w", pady=3)

        # Fecha por defecto
        self.fecha_var.set(datetime.now().strftime("%Y-%m-%d"))

        # Observaciones (multiline)
        ttk.Label(meta_frame, text="Observaciones:").grid(
            row=len(campos), column=0, sticky="nw", pady=3, padx=(0, 10),
        )
        self.obs_text = scrolledtext.ScrolledText(meta_frame, width=40, height=3, font=("Segoe UI", 10))
        self.obs_text.grid(row=len(campos), column=1, sticky="w", pady=3)

        # ── Sección 4: Opciones de análisis ──
        options_frame = ttk.LabelFrame(frame, text=" 4. Opciones de análisis ", padding=10)
        options_frame.pack(fill="x", **pad)

        self.opt_descriptivos = tk.BooleanVar(value=True)
        self.opt_anova = tk.BooleanVar(value=True)
        self.opt_tukey = tk.BooleanVar(value=True)
        self.opt_graficos = tk.BooleanVar(value=True)

        checks = [
            (self.opt_descriptivos, "Incluir estadísticas descriptivas"),
            (self.opt_anova, "ANOVA (si hay múltiples tratamientos)"),
            (self.opt_tukey, "Test de Tukey post-hoc"),
            (self.opt_graficos, "Incluir gráficos en PDF"),
        ]

        for i, (var, text) in enumerate(checks):
            ttk.Checkbutton(options_frame, text=text, variable=var).grid(
                row=i // 2, column=i % 2, sticky="w", padx=10, pady=3,
            )

        # ── Sección 5: Botones de acción ──
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill="x", padx=15, pady=10)

        self.btn_validate = ttk.Button(
            btn_frame, text="Validar datos", command=self._validate_data,
        )
        self.btn_validate.pack(side="left", padx=5)

        self.btn_generate = ttk.Button(
            btn_frame, text="Generar PDF", command=self._generate_pdf_thread,
            style="Accent.TButton",
        )
        self.btn_generate.pack(side="left", padx=5)
        self.btn_generate.configure(state="disabled")

        # ── Barra de estado ──
        self.status_var = tk.StringVar()
        status_bar = ttk.Label(
            self, textvariable=self.status_var, relief="sunken", anchor="w",
            font=("Segoe UI", 9),
        )
        status_bar.pack(side="bottom", fill="x")

        # Barra de progreso
        self.progress = ttk.Progressbar(self, mode="indeterminate", length=200)
        self.progress.pack(side="bottom", fill="x")

    # ─── Métodos de la GUI ───────────────────────────────────────

    def _update_status(self, msg: str):
        """Actualiza la barra de estado."""
        self.status_var.set(f"  {msg}")
        self.update_idletasks()

    def _browse_file(self):
        """Diálogo para seleccionar archivo Excel o CSV."""
        filetypes = [
            ("Archivos de datos", "*.xlsx *.xls *.csv *.tsv"),
            ("Excel", "*.xlsx *.xls"),
            ("CSV", "*.csv"),
            ("TSV", "*.tsv"),
            ("Todos", "*.*"),
        ]
        path = filedialog.askopenfilename(
            title="Seleccionar archivo de datos",
            filetypes=filetypes,
        )
        if not path:
            return

        self.filepath = path
        self.file_var.set(os.path.basename(path))
        self.validated = False
        self.btn_generate.configure(state="disabled")
        self._update_status(f"Cargando archivo: {os.path.basename(path)}...")

        try:
            self.df = load_file(path)
            self._show_preview()
            self._update_status(
                f"Archivo cargado: {len(self.df)} filas, "
                f"{len(self.df.columns)} columnas. "
                f"Tratamientos: {', '.join(get_treatments(self.df))}"
            )
        except Exception as e:
            messagebox.showerror("Error al cargar archivo", str(e))
            self._update_status(f"Error: {e}")
            self.df = None

    def _show_preview(self):
        """Muestra las primeras filas en el Treeview."""
        # Limpiar tabla anterior
        self.tree.delete(*self.tree.get_children())
        for col in self.tree["columns"]:
            self.tree.heading(col, text="")

        if self.df is None:
            return

        preview = get_preview(self.df, n_rows=5)
        columns = preview.columns.tolist()

        self.tree["columns"] = columns
        for col in columns:
            self.tree.heading(col, text=col.capitalize())
            self.tree.column(col, width=120, anchor="center")

        for _, row in preview.iterrows():
            values = []
            for col_name, val in row.items():
                if pd.isna(val):
                    values.append("")
                elif isinstance(val, float):
                    if col_name == "recuento":
                        values.append(f"{int(round(val)):,}".replace(",", "."))
                    elif val == int(val):
                        values.append(str(int(val)))
                    else:
                        values.append(f"{val:.4f}")
                else:
                    values.append(str(val))
            self.tree.insert("", "end", values=values)

    def _validate_data(self):
        """Ejecuta validaciones sobre los datos cargados."""
        if self.df is None:
            messagebox.showwarning("Sin datos", "Primero seleccione un archivo de datos.")
            return

        self._update_status("Validando datos...")

        is_valid, messages = validate_all(self.df)

        if is_valid:
            self.validated = True
            self.btn_generate.configure(state="normal")
            msg = "Validación exitosa.\n\n"
            if messages:
                # Mostrar advertencias si hay
                warnings = [m for m in messages if m.startswith("⚠")]
                if warnings:
                    msg += "Advertencias:\n" + "\n".join(warnings)
            messagebox.showinfo("Validación OK", msg.strip())
            self._update_status("Datos validados correctamente. Puede generar el PDF.")
        else:
            self.validated = False
            self.btn_generate.configure(state="disabled")
            msg = "Se encontraron errores:\n\n" + "\n".join(f"• {m}" for m in messages)
            messagebox.showerror("Errores de validación", msg)
            self._update_status("Validación fallida. Corrija los errores e intente de nuevo.")

    def _generate_pdf_thread(self):
        """Lanza la generación de PDF en un hilo separado para no bloquear la GUI."""
        if not self.validated or self.df is None:
            messagebox.showwarning("No validado", "Primero valide los datos.")
            return

        # Preguntar ruta de guardado
        save_path = filedialog.asksaveasfilename(
            title="Guardar informe PDF",
            defaultextension=".pdf",
            filetypes=[("PDF", "*.pdf")],
            initialfile=f"Informe_Lab_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
        )
        if not save_path:
            return

        # Deshabilitar botones durante generación
        self.btn_generate.configure(state="disabled")
        self.btn_validate.configure(state="disabled")
        self.progress.start(10)
        self._update_status("Generando informe PDF... Por favor espere.")

        def worker():
            try:
                pdf_bytes = self._generate_pdf()
                with open(save_path, "wb") as f:
                    f.write(pdf_bytes)

                self.after(0, lambda: self._on_pdf_complete(save_path))
            except Exception as e:
                self.after(0, lambda: self._on_pdf_error(str(e)))

        thread = threading.Thread(target=worker, daemon=True)
        thread.start()

    def _generate_pdf(self) -> bytes:
        """Ejecuta todo el pipeline de análisis y genera el PDF."""
        df = self.df.copy()

        # Detectar unidad
        unit = detect_unit(df)

        # Metadatos
        metadata = {
            "analista": self.analista_var.get(),
            "fecha": self.fecha_var.get(),
            "institucion": self.inst_var.get(),
            "proyecto": self.proyecto_var.get(),
            "metodo": self.metodo_var.get(),
            "toma_muestra": self.muestra_var.get(),
            "observaciones": self.obs_text.get("1.0", "end-1c"),
        }

        # Opciones
        options = {
            "descriptivos": self.opt_descriptivos.get(),
            "anova": self.opt_anova.get(),
            "tukey": self.opt_tukey.get(),
            "graficos": self.opt_graficos.get(),
        }

        # Análisis estadístico
        stats_data = descriptive_stats(df)

        anova_result = None
        tukey_df = None

        if options["anova"]:
            anova_result = anova_test(df)

            # Tukey solo si ANOVA es significativo
            if options["tukey"] and anova_result.get("significativo", False):
                tukey_df = tukey_hsd(df)

        # Generar PDF
        pdf_bytes = generate_report(
            df=df,
            stats_data=stats_data,
            anova_result=anova_result,
            tukey_df=tukey_df,
            metadata=metadata,
            options=options,
            unit=unit,
        )

        return pdf_bytes

    def _on_pdf_complete(self, save_path: str):
        """Callback cuando el PDF se genera exitosamente."""
        self.progress.stop()
        self.btn_generate.configure(state="normal")
        self.btn_validate.configure(state="normal")
        self._update_status(f"PDF generado exitosamente: {save_path}")

        result = messagebox.askyesno(
            "PDF generado",
            f"Informe guardado en:\n{save_path}\n\n¿Desea abrir el archivo?",
        )
        if result:
            os.startfile(save_path)

    def _on_pdf_error(self, error_msg: str):
        """Callback cuando hay error en la generación."""
        self.progress.stop()
        self.btn_generate.configure(state="normal")
        self.btn_validate.configure(state="normal")
        self._update_status(f"Error al generar PDF: {error_msg}")
        messagebox.showerror("Error al generar PDF", error_msg)


def main():
    """Punto de entrada de la aplicación."""
    app = InformeLab()
    app.mainloop()


if __name__ == "__main__":
    main()
