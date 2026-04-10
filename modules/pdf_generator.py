"""
Módulo de generación de informes PDF profesionales.
Usa reportlab para maquetación completa con tablas, gráficos y formato científico.
"""

import io
import os
import tempfile
from datetime import datetime
from typing import Dict, Any, Optional, List

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # Backend sin GUI para generación de imágenes
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

from reportlab.lib import colors
from reportlab.lib.units import cm, mm
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image, PageBreak, HRFlowable, KeepTogether,
)
from reportlab.lib.styles import ParagraphStyle

# Importar estilos propios
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from assets.styles import (
    get_styles, get_table_style, COLORES_GRAFICOS,
    COLOR_PRIMARIO, COLOR_SECUNDARIO, MARGIN, PAGE_WIDTH, PAGE_HEIGHT,
)


def _format_number(val: float, precision: int = 4) -> str:
    """Formatea números como enteros con separador de miles (punto)."""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return "-"
    # Valores muy pequeños (p-values, coeficientes): mantener decimales
    if abs(val) < 1 and val != 0:
        return f"{val:.{precision}f}"
    # Todo lo demás: entero con separador de miles
    return f"{int(round(val)):,}".replace(",", ".")


def _create_bar_chart(stats_data: Dict, unit: str) -> bytes:
    """
    Crea gráfico de barras con error bars (media ± SD).
    Retorna imagen PNG como bytes.
    """
    tratamientos = [s["tratamiento"] for s in stats_data["por_tratamiento"]]
    medias = [s["media"] for s in stats_data["por_tratamiento"]]
    sds = [s["sd"] for s in stats_data["por_tratamiento"]]

    n_trats = len(tratamientos)
    colores = COLORES_GRAFICOS[:n_trats]

    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(
        range(n_trats), medias, yerr=sds,
        color=colores, edgecolor="white", linewidth=1.2,
        capsize=5, error_kw={"linewidth": 1.5, "capthick": 1.5},
        alpha=0.85, width=0.6,
    )

    # Etiquetas sobre barras (enteros con separador de miles)
    for bar, media in zip(bars, medias):
        label = f"{int(round(media)):,}".replace(",", ".")
        ax.text(
            bar.get_x() + bar.get_width() / 2, bar.get_height() * 1.02,
            label,
            ha="center", va="bottom", fontsize=8, fontweight="bold",
        )

    ax.set_xticks(range(n_trats))
    ax.set_xticklabels(tratamientos, fontsize=10)
    ax.set_ylabel(f"Recuento ({unit})", fontsize=11)
    ax.set_title("Media de recuentos por tratamiento (± SD)", fontsize=13, fontweight="bold")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(
        lambda x, _: f"{int(round(x)):,}".replace(",", ".")
    ))

    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def _create_boxplot(df: pd.DataFrame, unit: str) -> bytes:
    """
    Crea box plot por tratamiento.
    Usa escala log si el rango es mayor a 2 órdenes de magnitud.
    """
    if "tratamiento" not in df.columns or "recuento" not in df.columns:
        return b""

    tratamientos = df["tratamiento"].unique().tolist()
    datos = [df[df["tratamiento"] == t]["recuento"].dropna().values for t in tratamientos]

    # Determinar si usar escala log
    todos = df["recuento"].dropna()
    usar_log = False
    if len(todos) > 0:
        min_pos = todos[todos > 0].min() if (todos > 0).any() else 1
        max_val = todos.max()
        if max_val / min_pos > 100:
            usar_log = True

    n_trats = len(tratamientos)
    colores = COLORES_GRAFICOS[:n_trats]

    fig, ax = plt.subplots(figsize=(8, 5))
    bp = ax.boxplot(
        datos, labels=tratamientos, patch_artist=True,
        widths=0.5, showmeans=True,
        meanprops={"marker": "D", "markerfacecolor": "red", "markersize": 6},
        flierprops={"marker": "o", "markerfacecolor": "gray", "markersize": 5},
    )

    for patch, color in zip(bp["boxes"], colores):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)

    if usar_log:
        ax.set_yscale("log")
        ax.set_ylabel(f"Recuento ({unit}) - Escala log", fontsize=11)
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(
            lambda x, _: f"{int(round(x)):,}".replace(",", ".") if x >= 1 else f"{x:.2f}"
        ))
    else:
        ax.set_ylabel(f"Recuento ({unit})", fontsize=11)
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(
            lambda x, _: f"{int(round(x)):,}".replace(",", ".")
        ))

    ax.set_title("Distribución de recuentos por tratamiento", fontsize=13, fontweight="bold")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def _create_heatmap(df: pd.DataFrame) -> Optional[bytes]:
    """
    Crea heatmap de recuentos (tratamientos × réplicas).
    Solo si hay columna 'réplica' y múltiples tratamientos.
    """
    if "replica" not in df.columns or "tratamiento" not in df.columns:
        return None

    try:
        pivot = df.pivot_table(
            values="recuento", index="tratamiento",
            columns="replica", aggfunc="first",
        )
    except Exception:
        return None

    if pivot.shape[0] < 2 or pivot.shape[1] < 2:
        return None

    # Normalizar valores [0-1] por fila para visualización
    norm_data = pivot.copy()
    for idx in norm_data.index:
        row = norm_data.loc[idx]
        rmin, rmax = row.min(), row.max()
        if rmax > rmin:
            norm_data.loc[idx] = (row - rmin) / (rmax - rmin)
        else:
            norm_data.loc[idx] = 0.5

    fig, ax = plt.subplots(figsize=(max(6, pivot.shape[1] * 1.2), max(4, pivot.shape[0] * 0.8)))
    im = ax.imshow(norm_data.values, cmap="viridis", aspect="auto")

    ax.set_xticks(range(pivot.shape[1]))
    ax.set_xticklabels([f"Rep {int(c)}" for c in pivot.columns], fontsize=9)
    ax.set_yticks(range(pivot.shape[0]))
    ax.set_yticklabels(pivot.index, fontsize=9)

    # Agregar valores en celdas (enteros con separador de miles)
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            val = pivot.iloc[i, j]
            if not np.isnan(val):
                texto = f"{int(round(val)):,}".replace(",", ".")
                color_texto = "white" if norm_data.iloc[i, j] < 0.5 else "black"
                ax.text(j, i, texto, ha="center", va="center",
                        fontsize=7, color=color_texto, fontweight="bold")

    ax.set_title("Mapa de calor: Recuentos por tratamiento y réplica",
                 fontsize=12, fontweight="bold")
    plt.colorbar(im, ax=ax, label="Valor normalizado", shrink=0.8)

    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def _get_logo_path() -> Optional[str]:
    """Busca el logo de Cenipalma en la carpeta assets."""
    if getattr(sys, "frozen", False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name in ("logo_cenipalma.png", "logo_cenipalma.jpg", "logo_cenipalma.jpeg"):
        path = os.path.join(base, "assets", name)
        if os.path.exists(path):
            return path
    return None


def _build_header(metadata: Dict[str, str], estilos: dict) -> list:
    """Construye la sección de encabezado del informe."""
    elements = []

    # Logo de Cenipalma
    logo_path = _get_logo_path()
    if logo_path:
        logo = Image(logo_path, width=5 * cm, height=2.5 * cm, kind="proportional")
        elements.append(logo)
        elements.append(Spacer(1, 3 * mm))

    # Línea decorativa superior
    elements.append(HRFlowable(
        width="100%", thickness=2, color=COLOR_PRIMARIO,
        spaceAfter=5 * mm, spaceBefore=0,
    ))

    elements.append(Paragraph("INFORME DE LABORATORIO", estilos["titulo_principal"]))
    elements.append(Paragraph("Análisis Microbiológico Cuantitativo", estilos["subtitulo"]))

    elements.append(HRFlowable(
        width="100%", thickness=1, color=COLOR_SECUNDARIO,
        spaceAfter=5 * mm, spaceBefore=2 * mm,
    ))

    # Tabla de metadatos
    meta_data = [
        ["Proyecto/Referencia:", metadata.get("proyecto", "-")],
        ["Analista:", metadata.get("analista", "-")],
        ["Fecha de análisis:", metadata.get("fecha", "-")],
        ["Institución:", metadata.get("institucion", "-")],
        ["Método:", metadata.get("metodo", "-")],
        ["Toma de muestra:", metadata.get("toma_muestra", "-")],
    ]

    meta_table = Table(meta_data, colWidths=[5 * cm, 12 * cm])
    meta_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("TEXTCOLOR", (0, 0), (0, -1), COLOR_PRIMARIO),
        ("TEXTCOLOR", (1, 0), (1, -1), colors.black),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("ALIGN", (0, 0), (0, -1), "RIGHT"),
        ("ALIGN", (1, 0), (1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 5 * mm))

    return elements


def _build_objective(metadata: Dict[str, str], df: pd.DataFrame, estilos: dict) -> list:
    """Construye la sección de objetivo."""
    elements = []
    elements.append(Paragraph("1. OBJETIVO", estilos["seccion"]))

    tratamientos = df["tratamiento"].unique().tolist() if "tratamiento" in df.columns else []
    n_trats = len(tratamientos)
    metodo = metadata.get("metodo", "recuento microbiológico")

    texto = (
        f"Evaluación cuantitativa de poblaciones microbianas mediante {metodo}, "
        f"comparando {n_trats} tratamiento(s) experimentales. "
        f"El presente informe resume los resultados obtenidos, incluyendo "
        f"estadísticas descriptivas y análisis de varianza cuando corresponda."
    )
    elements.append(Paragraph(texto, estilos["cuerpo"]))
    return elements


def _build_methods(metadata: Dict[str, str], df: pd.DataFrame, unit: str,
                   options: Dict[str, bool], estilos: dict) -> list:
    """Construye la sección de métodos."""
    elements = []
    elements.append(Paragraph("2. MÉTODOS", estilos["seccion"]))

    tratamientos = df["tratamiento"].unique().tolist() if "tratamiento" in df.columns else []
    n_obs = len(df)

    # Párrafo de diseño experimental
    texto_diseno = (
        f"Se evaluaron {len(tratamientos)} tratamiento(s): "
        f"{', '.join(str(t) for t in tratamientos)}. "
        f"El número total de observaciones fue {n_obs}."
    )
    elements.append(Paragraph(texto_diseno, estilos["cuerpo"]))

    # Párrafo de método
    metodo = metadata.get("metodo", "No especificado")
    texto_metodo = (
        f"<b>Método de cuantificación:</b> {metodo}. "
        f"Los resultados se expresan en {unit}."
    )
    elements.append(Paragraph(texto_metodo, estilos["cuerpo"]))

    # Párrafo de análisis estadístico
    analisis = ["estadísticas descriptivas (media, SD, CV%, mediana, rango)"]
    if options.get("anova", False):
        analisis.append("ANOVA de un factor (α = 0.05)")
    if options.get("tukey", False):
        analisis.append("test de Tukey HSD para comparaciones post-hoc")

    texto_stats = (
        f"<b>Análisis estadístico:</b> Se realizaron los siguientes análisis: "
        f"{'; '.join(analisis)}. "
        f"Los cálculos se ejecutaron con scipy (Python)."
    )
    elements.append(Paragraph(texto_stats, estilos["cuerpo"]))

    # Observaciones
    obs = metadata.get("observaciones", "").strip()
    if obs:
        elements.append(Paragraph(f"<b>Observaciones:</b> {obs}", estilos["cuerpo"]))

    return elements


def _build_descriptive_table(stats_data: Dict, unit: str, estilos: dict) -> list:
    """Construye la tabla de estadísticas descriptivas."""
    elements = []

    elements.append(Paragraph("3.1 Estadísticas descriptivas", estilos["subseccion"]))
    elements.append(Paragraph(
        "<b>Tabla 1.</b> Estadísticas descriptivas por tratamiento.",
        estilos["titulo_tabla"],
    ))

    # Header
    header = ["Tratamiento", "N", "Media", "SD", "CV (%)", "Mín", "Máx", "Mediana"]
    data = [header]

    for s in stats_data["por_tratamiento"]:
        row = [
            str(s["tratamiento"]),
            str(s["n"]),
            _format_number(s["media"]),
            _format_number(s["sd"]),
            f"{s['cv_pct']:.1f}",
            _format_number(s["minimo"]),
            _format_number(s["maximo"]),
            _format_number(s["mediana"]),
        ]
        data.append(row)

    col_widths = [3.5 * cm, 1.2 * cm, 2.5 * cm, 2.5 * cm, 1.8 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm]
    table = Table(data, colWidths=col_widths)
    table.setStyle(TableStyle(get_table_style()))

    elements.append(table)
    elements.append(Paragraph(
        f"<i>Nota: Unidades = {unit}. SD = Desviación Estándar. CV = Coeficiente de Variación.</i>",
        estilos["pie_tabla"],
    ))

    return elements


def _build_anova_table(anova_result: Dict, estilos: dict) -> list:
    """Construye la tabla ANOVA."""
    elements = []

    elements.append(Paragraph("3.2 Análisis de Varianza (ANOVA)", estilos["subseccion"]))

    if not anova_result.get("aplicable", False):
        elements.append(Paragraph(
            f"<i>{anova_result.get('interpretacion', 'ANOVA no aplicable.')}</i>",
            estilos["cuerpo"],
        ))
        return elements

    elements.append(Paragraph(
        "<b>Tabla 2.</b> Análisis de Varianza de un factor.",
        estilos["titulo_tabla"],
    ))

    # Tabla ANOVA
    header = ["Fuente", "SS", "gl", "MS", "F", "p-valor", "Sig."]

    sig_str = "* (p<0.05)" if anova_result["significativo"] else "ns"
    if anova_result["p_value"] < 0.001:
        sig_str = "*** (p<0.001)"
    elif anova_result["p_value"] < 0.01:
        sig_str = "** (p<0.01)"

    data = [
        header,
        [
            "Tratamiento",
            _format_number(anova_result["ss_entre"], 3),
            str(anova_result["gl_entre"]),
            _format_number(anova_result["ms_entre"], 3),
            f"{anova_result['f_statistic']:.4f}",
            f"{anova_result['p_value']:.6f}",
            sig_str,
        ],
        [
            "Error",
            _format_number(anova_result["ss_dentro"], 3),
            str(anova_result["gl_dentro"]),
            _format_number(anova_result["ms_dentro"], 3),
            "", "", "",
        ],
        [
            "Total",
            _format_number(anova_result["ss_total"], 3),
            str(anova_result["gl_entre"] + anova_result["gl_dentro"]),
            "", "", "", "",
        ],
    ]

    col_widths = [2.5 * cm, 3 * cm, 1.2 * cm, 3 * cm, 2.2 * cm, 2.5 * cm, 3 * cm]
    table = Table(data, colWidths=col_widths)
    table.setStyle(TableStyle(get_table_style()))

    elements.append(table)
    elements.append(Spacer(1, 3 * mm))
    elements.append(Paragraph(
        f"<b>Interpretación:</b> {anova_result['interpretacion']}",
        estilos["cuerpo"],
    ))

    # Supuestos
    supuestos = anova_result.get("supuestos", {})
    if supuestos:
        elements.append(Paragraph("Verificación de supuestos:", estilos["cuerpo"]))

        homo = supuestos.get("homocedasticidad", {})
        if homo.get("aplicable"):
            elements.append(Paragraph(
                f"&nbsp;&nbsp;• Homocedasticidad (Levene): p = {homo['p_value']:.4f} — {homo['nota']}",
                estilos["cuerpo"],
            ))

        norm = supuestos.get("normalidad", {})
        if norm.get("por_tratamiento"):
            for t in norm["por_tratamiento"]:
                if t["p_value"] is not None:
                    elements.append(Paragraph(
                        f"&nbsp;&nbsp;• Normalidad '{t['tratamiento']}' (Shapiro-Wilk): "
                        f"p = {t['p_value']:.4f} — {t['nota']}",
                        estilos["cuerpo"],
                    ))

    return elements


def _build_tukey_table(tukey_df: Optional[pd.DataFrame], estilos: dict) -> list:
    """Construye la tabla de comparaciones Tukey."""
    elements = []

    elements.append(Paragraph("3.3 Comparaciones múltiples (Tukey HSD)", estilos["subseccion"]))

    if tukey_df is None or tukey_df.empty:
        elements.append(Paragraph(
            "<i>Test de Tukey no aplicable (se requiere ANOVA significativo).</i>",
            estilos["cuerpo"],
        ))
        return elements

    elements.append(Paragraph(
        "<b>Tabla 3.</b> Comparaciones pairwise — Test de Tukey HSD.",
        estilos["titulo_tabla"],
    ))

    header = ["Comparación", "Diferencia", "IC 95% inf", "IC 95% sup", "p-adj", "Sig."]
    data = [header]

    for _, row in tukey_df.iterrows():
        ic_inf = _format_number(row["ic_95_inf"], 3) if row["ic_95_inf"] is not None else "-"
        ic_sup = _format_number(row["ic_95_sup"], 3) if row["ic_95_sup"] is not None else "-"
        data.append([
            str(row["comparacion"]),
            _format_number(row["diferencia"], 3),
            ic_inf,
            ic_sup,
            f"{row['p_adj']:.6f}",
            str(row["significancia"]),
        ])

    col_widths = [3.5 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm, 3 * cm]
    table = Table(data, colWidths=col_widths)
    table.setStyle(TableStyle(get_table_style()))

    elements.append(table)
    elements.append(Paragraph(
        "<i>Nota: * p&lt;0.05, ** p&lt;0.01, *** p&lt;0.001, ns = no significativo.</i>",
        estilos["pie_tabla"],
    ))

    return elements


def _build_conclusions(stats_data: Dict, anova_result: Optional[Dict],
                       tukey_df: Optional[pd.DataFrame], estilos: dict) -> list:
    """Genera conclusiones automáticas basadas en los resultados."""
    elements = []
    elements.append(Paragraph("4. CONCLUSIONES", estilos["seccion"]))

    parrafos = []

    # Conclusión descriptiva
    if stats_data.get("por_tratamiento"):
        mejor = max(stats_data["por_tratamiento"], key=lambda x: x["media"])
        peor = min(stats_data["por_tratamiento"], key=lambda x: x["media"])
        parrafos.append(
            f"El tratamiento con mayor recuento promedio fue "
            f"<b>{mejor['tratamiento']}</b> ({_format_number(mejor['media'])}), "
            f"mientras que el menor fue <b>{peor['tratamiento']}</b> "
            f"({_format_number(peor['media'])})."
        )

    # Conclusión ANOVA
    if anova_result and anova_result.get("aplicable"):
        if anova_result["significativo"]:
            parrafos.append(
                f"El análisis de varianza reveló diferencias estadísticamente significativas "
                f"entre los tratamientos evaluados (p = {anova_result['p_value']:.6f}). "
                f"Esto indica que al menos uno de los tratamientos produce un efecto "
                f"diferencial en los recuentos microbianos."
            )
        else:
            parrafos.append(
                f"El análisis de varianza no detectó diferencias significativas "
                f"entre los tratamientos (p = {anova_result['p_value']:.4f}). "
                f"Las variaciones observadas pueden atribuirse al error experimental."
            )

    # Conclusión Tukey
    if tukey_df is not None and not tukey_df.empty:
        sig_comparisons = tukey_df[tukey_df["significancia"] != "ns"]
        if len(sig_comparisons) > 0:
            pares = sig_comparisons["comparacion"].tolist()
            parrafos.append(
                f"Las comparaciones post-hoc (Tukey HSD) identificaron diferencias "
                f"significativas en: {', '.join(pares)}."
            )

    for p in parrafos:
        elements.append(Paragraph(p, estilos["cuerpo"]))

    return elements


def _footer(canvas, doc):
    """Dibuja pie de página en cada hoja."""
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    # Número de página
    canvas.drawRightString(
        PAGE_WIDTH - MARGIN, MARGIN - 10 * mm,
        f"Página {doc.page}",
    )
    # Línea
    canvas.setStrokeColor(COLOR_SECUNDARIO)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN, MARGIN - 5 * mm, PAGE_WIDTH - MARGIN, MARGIN - 5 * mm)
    # Texto institucional
    canvas.drawString(
        MARGIN, MARGIN - 10 * mm,
        f"Informe generado automáticamente — InformeLab v1.3.0 — {datetime.now().strftime('%Y-%m-%d %H:%M')}",
    )
    canvas.restoreState()


def generate_report(
    df: pd.DataFrame,
    stats_data: Dict[str, Any],
    anova_result: Optional[Dict[str, Any]],
    tukey_df: Optional[pd.DataFrame],
    metadata: Dict[str, str],
    options: Dict[str, bool],
    unit: str = "UFC/g",
) -> bytes:
    """
    Genera el informe PDF completo.
    Retorna el PDF como bytes (no guarda a disco).
    """
    estilos = get_styles()
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=MARGIN + 5 * mm,
        title="Informe de Laboratorio - Análisis Microbiológico",
        author=metadata.get("analista", ""),
    )

    elements = []

    # 1. ENCABEZADO
    elements.extend(_build_header(metadata, estilos))

    # 2. OBJETIVO
    elements.extend(_build_objective(metadata, df, estilos))

    # 3. MÉTODOS
    elements.extend(_build_methods(metadata, df, unit, options, estilos))

    # 4. RESULTADOS
    elements.append(Paragraph("3. RESULTADOS", estilos["seccion"]))

    # 4.1 Tabla descriptiva
    if options.get("descriptivos", True):
        elements.extend(_build_descriptive_table(stats_data, unit, estilos))

    # 4.2 ANOVA
    if options.get("anova", False) and anova_result:
        elements.extend(_build_anova_table(anova_result, estilos))

    # 4.3 Tukey
    if options.get("tukey", False) and tukey_df is not None:
        elements.extend(_build_tukey_table(tukey_df, estilos))

    # 4.4 Gráficos
    if options.get("graficos", True):
        elements.append(Paragraph("3.4 Visualizaciones", estilos["subseccion"]))

        # Gráfico de barras
        try:
            bar_png = _create_bar_chart(stats_data, unit)
            bar_img = Image(io.BytesIO(bar_png), width=15 * cm, height=9.5 * cm)
            elements.append(Paragraph(
                "<b>Figura 1.</b> Media de recuentos por tratamiento (± desviación estándar).",
                estilos["titulo_tabla"],
            ))
            elements.append(bar_img)
            elements.append(Spacer(1, 5 * mm))
        except Exception:
            pass

        # Box plot
        try:
            box_png = _create_boxplot(df, unit)
            if box_png:
                box_img = Image(io.BytesIO(box_png), width=15 * cm, height=9.5 * cm)
                elements.append(Paragraph(
                    "<b>Figura 2.</b> Distribución de recuentos por tratamiento (box plot).",
                    estilos["titulo_tabla"],
                ))
                elements.append(box_img)
                elements.append(Spacer(1, 5 * mm))
        except Exception:
            pass

        # Heatmap
        try:
            heat_png = _create_heatmap(df)
            if heat_png:
                heat_img = Image(io.BytesIO(heat_png), width=14 * cm, height=8 * cm)
                elements.append(Paragraph(
                    "<b>Figura 3.</b> Mapa de calor de recuentos por tratamiento y réplica.",
                    estilos["titulo_tabla"],
                ))
                elements.append(heat_img)
        except Exception:
            pass

    # 5. CONCLUSIONES
    elements.extend(_build_conclusions(stats_data, anova_result, tukey_df, estilos))

    # 6. ANEXO: Datos crudos
    elements.append(PageBreak())
    elements.append(Paragraph("ANEXO: Datos crudos", estilos["seccion"]))

    # Tabla con todos los datos
    cols_mostrar = [c for c in df.columns if c in ["tratamiento", "replica", "recuento", "unidad", "observaciones"]]
    if not cols_mostrar:
        cols_mostrar = df.columns.tolist()

    header = [str(c).capitalize() for c in cols_mostrar]
    data_raw = [header]
    for _, row in df.head(100).iterrows():  # Limitar a 100 filas
        fila = []
        for c in cols_mostrar:
            val = row[c]
            if c == "recuento" and isinstance(val, float) and not np.isnan(val):
                fila.append(f"{int(round(val)):,}".replace(",", "."))
            elif isinstance(val, float) and not np.isnan(val):
                if val == int(val):
                    fila.append(str(int(val)))
                else:
                    fila.append(f"{val:.4f}")
            elif pd.isna(val):
                fila.append("-")
            else:
                fila.append(str(val))
        data_raw.append(fila)

    if len(df) > 100:
        data_raw.append([f"... ({len(df) - 100} filas adicionales)"] + [""] * (len(cols_mostrar) - 1))

    raw_table = Table(data_raw)
    raw_table.setStyle(TableStyle(get_table_style()))
    elements.append(raw_table)

    # Construir PDF
    doc.build(elements, onFirstPage=_footer, onLaterPages=_footer)

    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
