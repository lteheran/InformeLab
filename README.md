# InformeLab v1.3.0

Programa Windows ejecutable (.exe) con interfaz grafica para generar informes de laboratorio microbiologico en PDF con analisis estadistico completo.

## Funcionalidades

- **Importacion de datos** desde Excel (.xlsx) o CSV con deteccion automatica de formato
- **Estadisticas descriptivas**: media, SD, CV%, mediana, minimo, maximo
- **ANOVA de un factor** con pruebas de supuestos (Shapiro-Wilk, Levene)
- **Test de Tukey HSD** post-hoc para comparaciones multiples
- **Graficos**: barras con error bars, box plots, heatmap
- **Informe PDF profesional** con formato cientifico
- **Ejecutable Windows** standalone (no requiere Python instalado)

## Capturas

La interfaz incluye:
- Selector de archivo Excel/CSV
- Vista previa de datos (primeras 5 filas)
- Campos de metadatos (analista, fecha, institucion, metodo)
- Opciones de analisis (descriptivos, ANOVA, Tukey, graficos)
- Validacion de datos antes de generar el informe

## Instalacion

### Opcion 1: Ejecutable (usuarios finales)
1. Descargar `InformeLab.exe` desde [Releases](../../releases)
2. Ejecutar directamente (no requiere Python)

### Opcion 2: Desde codigo fuente
```bash
git clone https://github.com/lteheran/InformeLab.git
cd InformeLab
pip install -r requirements.txt
python main.py
```

### Generar ejecutable
```bash
pip install pyinstaller
python version_info.py
pyinstaller --onefile --windowed --name InformeLab --version-file version_info.txt --add-data "assets;assets" --add-data "modules;modules" --hidden-import=reportlab.pdfgen --hidden-import=reportlab.platypus --hidden-import=reportlab.lib.pagesizes --hidden-import=scipy.stats --hidden-import=openpyxl --hidden-import=numpy --hidden-import=matplotlib --hidden-import=matplotlib.backends.backend_agg --hidden-import=PIL --collect-submodules=reportlab --collect-submodules=scipy main.py
```
El ejecutable se genera en `dist/InformeLab.exe`.

## Formato de datos de entrada

### Columnas requeridas
| Columna | Tipo | Obligatoria | Descripcion |
|---|---|---|---|
| Tratamiento | texto | Si | Nombre del grupo o tratamiento |
| Recuento | numerico | Si | Valor del recuento microbiologico |
| Replica | entero | No | Numero de replica |
| Unidad | texto | No | Unidad de medida (default: UFC/g) |
| Observaciones | texto | No | Notas adicionales |

### Ejemplo minimo (CSV)
```csv
Tratamiento,Replica,Recuento
Testigo,1,120000000
Testigo,2,115000000
Inoculante A,1,580000000
Inoculante A,2,620000000
```

El programa acepta notacion cientifica (`5.95E+08`) y la convierte automaticamente a numeros enteros.

### Alias aceptados
Las columnas se reconocen con nombres alternativos:
- **Tratamiento**: treatment, trat, grupo, group
- **Recuento**: count, cfu, ufc, valor, value
- **Replica**: rep, replicate, repeticion
- **Unidad**: unit, units, unidades
- **Observaciones**: observations, obs, notas, notes

## Estructura del proyecto

```
InformeLab/
├── main.py                  # GUI principal (tkinter)
├── modules/
│   ├── data_loader.py       # Carga Excel/CSV
│   ├── validators.py        # Validacion de datos
│   ├── stats_analyzer.py    # ANOVA, Tukey, descriptivos
│   └── pdf_generator.py     # Generacion de PDF (reportlab)
├── assets/
│   └── styles.py            # Estilos del PDF
├── version_info.py          # Metadata del .exe
├── crear_formato.py         # Genera plantilla Excel de ejemplo
├── requirements.txt         # Dependencias Python
├── CHANGELOG.txt            # Historial de cambios
└── Formato_Datos_InformeLab.xlsx  # Plantilla de ejemplo
```

## Stack tecnologico

| Componente | Libreria |
|---|---|
| GUI | tkinter |
| Datos | pandas + openpyxl |
| Estadistica | scipy.stats + numpy |
| Graficos | matplotlib |
| PDF | reportlab |
| Empaquetado | PyInstaller |

## Requisitos (desde codigo fuente)

- Python 3.11+
- Dependencias en `requirements.txt`

## Licencia

MIT

## Autor

Luis Teheran - [GitHub](https://github.com/lteheran)
