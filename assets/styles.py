"""
Estilos y configuración visual para el informe PDF (reportlab).
"""

from reportlab.lib import colors
from reportlab.lib.units import cm, mm
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY


# Tamaño de página
PAGE_SIZE = letter
PAGE_WIDTH, PAGE_HEIGHT = PAGE_SIZE
MARGIN = 2.5 * cm

# Colores institucionales
COLOR_PRIMARIO = colors.HexColor("#1B4F72")      # Azul oscuro
COLOR_SECUNDARIO = colors.HexColor("#2E86C1")     # Azul medio
COLOR_ACENTO = colors.HexColor("#27AE60")          # Verde
COLOR_FONDO_TABLA = colors.HexColor("#EBF5FB")     # Azul muy claro
COLOR_HEADER_TABLA = colors.HexColor("#1B4F72")    # Azul oscuro
COLOR_TEXTO = colors.HexColor("#2C3E50")           # Gris oscuro
COLOR_GRIS_CLARO = colors.HexColor("#F2F3F4")

# Colores para gráficos matplotlib
COLORES_GRAFICOS = [
    "#2E86C1", "#27AE60", "#E74C3C", "#F39C12",
    "#8E44AD", "#16A085", "#D35400", "#2C3E50",
    "#C0392B", "#7D3C98", "#1ABC9C", "#F1C40F",
]


def get_styles() -> dict:
    """Retorna diccionario con estilos de párrafo para el PDF."""
    base = getSampleStyleSheet()

    estilos = {
        "titulo_principal": ParagraphStyle(
            "TituloPrincipal",
            parent=base["Heading1"],
            fontSize=22,
            textColor=COLOR_PRIMARIO,
            alignment=TA_CENTER,
            spaceAfter=6 * mm,
            spaceBefore=2 * mm,
            fontName="Helvetica-Bold",
        ),
        "subtitulo": ParagraphStyle(
            "Subtitulo",
            parent=base["Heading2"],
            fontSize=14,
            textColor=COLOR_SECUNDARIO,
            alignment=TA_CENTER,
            spaceAfter=4 * mm,
            fontName="Helvetica",
        ),
        "seccion": ParagraphStyle(
            "Seccion",
            parent=base["Heading2"],
            fontSize=14,
            textColor=COLOR_PRIMARIO,
            spaceBefore=8 * mm,
            spaceAfter=4 * mm,
            fontName="Helvetica-Bold",
            borderWidth=0,
            borderPadding=0,
        ),
        "subseccion": ParagraphStyle(
            "Subseccion",
            parent=base["Heading3"],
            fontSize=12,
            textColor=COLOR_SECUNDARIO,
            spaceBefore=4 * mm,
            spaceAfter=2 * mm,
            fontName="Helvetica-Bold",
        ),
        "cuerpo": ParagraphStyle(
            "Cuerpo",
            parent=base["Normal"],
            fontSize=10,
            textColor=COLOR_TEXTO,
            alignment=TA_JUSTIFY,
            spaceAfter=3 * mm,
            leading=14,
            fontName="Helvetica",
        ),
        "pie_tabla": ParagraphStyle(
            "PieTabla",
            parent=base["Normal"],
            fontSize=8,
            textColor=colors.grey,
            alignment=TA_LEFT,
            spaceAfter=2 * mm,
            fontName="Helvetica-Oblique",
        ),
        "metadata": ParagraphStyle(
            "Metadata",
            parent=base["Normal"],
            fontSize=10,
            textColor=COLOR_TEXTO,
            alignment=TA_LEFT,
            spaceAfter=1 * mm,
            fontName="Helvetica",
        ),
        "titulo_tabla": ParagraphStyle(
            "TituloTabla",
            parent=base["Normal"],
            fontSize=10,
            textColor=COLOR_PRIMARIO,
            alignment=TA_LEFT,
            spaceBefore=4 * mm,
            spaceAfter=2 * mm,
            fontName="Helvetica-Bold",
        ),
    }

    return estilos


def get_table_style() -> list:
    """Retorna estilo base para tablas del informe."""
    return [
        # Header
        ("BACKGROUND", (0, 0), (-1, 0), COLOR_HEADER_TABLA),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
        ("TOPPADDING", (0, 0), (-1, 0), 6),
        # Cuerpo
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("ALIGN", (0, 1), (-1, -1), "CENTER"),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 4),
        ("TOPPADDING", (0, 1), (-1, -1), 4),
        # Bordes
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("LINEBELOW", (0, 0), (-1, 0), 1.5, COLOR_PRIMARIO),
        # Filas alternas
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_GRIS_CLARO]),
        # Primera columna alineada a la izquierda
        ("ALIGN", (0, 1), (0, -1), "LEFT"),
    ]
