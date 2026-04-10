from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, numbers
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

wb = Workbook()

# ── Hoja 1: Datos ──
ws = wb.active
ws.title = "Datos"

headers = ["Tratamiento", "Réplica", "Recuento", "Unidad", "Observaciones"]
widths = [22, 12, 20, 14, 35]
header_font = Font(name="Arial", bold=True, color="FFFFFF", size=11)
header_fill = PatternFill("solid", fgColor="2E7D32")
header_align = Alignment(horizontal="center", vertical="center")
thin_border = Border(
    left=Side(style="thin"), right=Side(style="thin"),
    top=Side(style="thin"), bottom=Side(style="thin"),
)

for col, (h, w) in enumerate(zip(headers, widths), 1):
    cell = ws.cell(row=1, column=col, value=h)
    cell.font = header_font
    cell.fill = header_fill
    cell.alignment = header_align
    cell.border = thin_border
    ws.column_dimensions[get_column_letter(col)].width = w

# Colores por tratamiento
colors = {
    "Testigo": "E8F5E9",
    "Inoculante A": "E3F2FD",
    "Inoculante B": "FFF3E0",
}

data = [
    ("Testigo", 1, 1.20e+08, "UFC/g", ""),
    ("Testigo", 2, 1.15e+08, "UFC/g", ""),
    ("Testigo", 3, 1.28e+08, "UFC/g", ""),
    ("Testigo", 4, 1.10e+08, "UFC/g", ""),
    ("Testigo", 5, 1.22e+08, "UFC/g", ""),
    ("Testigo", 6, 1.18e+08, "UFC/g", ""),
    ("Inoculante A", 1, 5.80e+08, "UFC/g", "Colonización visible"),
    ("Inoculante A", 2, 6.20e+08, "UFC/g", ""),
    ("Inoculante A", 3, 5.50e+08, "UFC/g", ""),
    ("Inoculante A", 4, 5.95e+08, "UFC/g", ""),
    ("Inoculante A", 5, 6.10e+08, "UFC/g", ""),
    ("Inoculante A", 6, 5.70e+08, "UFC/g", ""),
    ("Inoculante B", 1, 3.10e+08, "UFC/g", ""),
    ("Inoculante B", 2, 2.90e+08, "UFC/g", ""),
    ("Inoculante B", 3, 3.40e+08, "UFC/g", ""),
    ("Inoculante B", 4, 3.05e+08, "UFC/g", ""),
    ("Inoculante B", 5, 3.20e+08, "UFC/g", ""),
    ("Inoculante B", 6, 2.85e+08, "UFC/g", ""),
]

data_font = Font(name="Arial", size=10)
center_align = Alignment(horizontal="center", vertical="center")
left_align = Alignment(horizontal="left", vertical="center")

for i, (trat, rep, rec, uni, obs) in enumerate(data, 2):
    fill = PatternFill("solid", fgColor=colors[trat])
    ws.cell(row=i, column=1, value=trat).font = data_font
    ws.cell(row=i, column=1).fill = fill
    ws.cell(row=i, column=1).alignment = left_align
    ws.cell(row=i, column=1).border = thin_border

    ws.cell(row=i, column=2, value=rep).font = data_font
    ws.cell(row=i, column=2).fill = fill
    ws.cell(row=i, column=2).alignment = center_align
    ws.cell(row=i, column=2).border = thin_border

    ws.cell(row=i, column=3, value=rec).font = data_font
    ws.cell(row=i, column=3).fill = fill
    ws.cell(row=i, column=3).alignment = center_align
    ws.cell(row=i, column=3).number_format = "0.00E+00"
    ws.cell(row=i, column=3).border = thin_border

    ws.cell(row=i, column=4, value=uni).font = data_font
    ws.cell(row=i, column=4).fill = fill
    ws.cell(row=i, column=4).alignment = center_align
    ws.cell(row=i, column=4).border = thin_border

    ws.cell(row=i, column=5, value=obs).font = data_font
    ws.cell(row=i, column=5).fill = fill
    ws.cell(row=i, column=5).alignment = left_align
    ws.cell(row=i, column=5).border = thin_border

# Filas vacías con formato (20-50)
for r in range(20, 51):
    for c in range(1, 6):
        cell = ws.cell(row=r, column=c)
        cell.border = thin_border
        cell.font = data_font
        if c == 2:
            cell.alignment = center_align
        elif c == 3:
            cell.alignment = center_align
            cell.number_format = "0.00E+00"
        elif c == 4:
            cell.alignment = center_align

# Validación: Recuento > 0
dv = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0",
                    showErrorMessage=True, errorTitle="Valor inválido",
                    error="El recuento debe ser un número positivo (≥ 0).")
dv.add("C2:C50")
ws.add_data_validation(dv)

# Freeze header
ws.freeze_panes = "A2"
ws.sheet_properties.tabColor = "2E7D32"

# ── Hoja 2: Instrucciones ──
wi = wb.create_sheet("Instrucciones")
wi.sheet_properties.tabColor = "1565C0"
wi.column_dimensions["A"].width = 90

title_font = Font(name="Arial", bold=True, size=14, color="2E7D32")
section_font = Font(name="Arial", bold=True, size=12, color="1565C0")
body_font = Font(name="Arial", size=10)
bold_font = Font(name="Arial", bold=True, size=10)

row = 1

def add_line(text, font=body_font, indent=False):
    global row
    cell = wi.cell(row=row, column=1, value=("    " + text if indent else text))
    cell.font = font
    cell.alignment = Alignment(wrap_text=True, vertical="top")
    row += 1

add_line("INSTRUCCIONES — Formato de Datos InformeLab", title_font)
row += 1

add_line("COLUMNAS REQUERIDAS (obligatorias)", section_font)
add_line("• Tratamiento — Nombre del grupo o tratamiento (texto). Ej: Testigo, Inoculante A")
add_line("• Recuento — Valor numérico del recuento microbiológico. Ej: 1.2e+08 o 120000000")
row += 1

add_line("COLUMNAS OPCIONALES", section_font)
add_line("• Réplica — Número de réplica (entero). Ej: 1, 2, 3")
add_line("• Unidad — Unidad de medida (texto). Ej: UFC/g, CFU/mL, OD600")
add_line("• Observaciones — Notas adicionales (texto libre)")
row += 1

add_line("NOMBRES DE COLUMNA ACEPTADOS (alias)", section_font)
add_line("El programa reconoce automáticamente estos nombres alternativos:")
add_line("• Tratamiento → treatment, trat, grupo, group", indent=True)
add_line("• Recuento → count, cfu, ufc, valor, value, recuento_ufc", indent=True)
add_line("• Réplica → replica, rep, replicate, repetición", indent=True)
add_line("• Unidad → unit, units, unidades", indent=True)
add_line("• Observaciones → observations, obs, notas, notes, comentarios", indent=True)
add_line("No importa si usa mayúsculas, minúsculas o espacios extra.")
row += 1

add_line("REGLAS IMPORTANTES", section_font)
add_line("1. Para que funcione ANOVA: necesita 2 o más tratamientos con 2 o más réplicas cada uno (se recomiendan 3+).")
add_line("2. Para Tukey post-hoc: necesita 3 o más tratamientos y que ANOVA sea significativo (p < 0.05).")
add_line("3. NO deje celdas vacías en las columnas Tratamiento ni Recuento.")
add_line("4. NO ingrese valores negativos en Recuento — los recuentos microbiológicos deben ser ≥ 0.")
add_line("5. Si no incluye columna Unidad, el programa asume UFC/g por defecto.")
add_line("6. Cada fila representa UNA observación (una réplica de un tratamiento).")
row += 1

add_line("FORMATOS DE NÚMERO ACEPTADOS", section_font)
add_line("• Notación científica: 1.2e+08, 5.8E+08, 1.2e8")
add_line("• Decimal: 120000000.0")
add_line("• Entero: 120000000")
add_line("• Con separador de miles en Excel: 120,000,000 (el programa lo interpreta correctamente)")
row += 1

add_line("CÓMO USAR ESTE FORMATO", section_font)
add_line("1. Reemplace los datos de ejemplo en la hoja 'Datos' con sus propios datos.")
add_line("2. Puede agregar más filas (hasta la fila 50 tienen formato, pero puede extender).")
add_line("3. Puede agregar más tratamientos — simplemente escriba el nombre en la columna A.")
add_line("4. Guarde el archivo como .xlsx")
add_line("5. Abra InformeLab.exe y cargue este archivo.")

wi.freeze_panes = "A2"

out = "C:/Users/ltehe/Downloads/+Cowork Claude/InformeLab/Formato_Datos_InformeLab.xlsx"
wb.save(out)
print(f"Archivo creado: {out}")
