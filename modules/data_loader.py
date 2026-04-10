"""
Módulo de carga de datos desde archivos Excel (.xlsx) y CSV.
Normaliza columnas y prepara el DataFrame para análisis.
"""

import pandas as pd
import os
from typing import Tuple, Optional
from modules.validators import normalizar_columnas


def load_from_excel(filepath: str, sheet_name: Optional[str] = None) -> pd.DataFrame:
    """
    Carga datos desde archivo Excel (.xlsx).
    Si no se especifica hoja, usa la primera.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Archivo no encontrado: {filepath}")

    kwargs = {"engine": "openpyxl"}
    if sheet_name:
        kwargs["sheet_name"] = sheet_name

    df = pd.read_excel(filepath, **kwargs)
    df = normalizar_columnas(df)
    df = _limpiar_dataframe(df)
    return df


def load_from_csv(filepath: str, sep: Optional[str] = None) -> pd.DataFrame:
    """
    Carga datos desde archivo CSV.
    Detecta automáticamente el separador si no se especifica.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Archivo no encontrado: {filepath}")

    # Detectar separador automáticamente
    if sep is None:
        with open(filepath, "r", encoding="utf-8-sig") as f:
            primera_linea = f.readline()
        if ";" in primera_linea and "," not in primera_linea:
            sep = ";"
        elif "\t" in primera_linea:
            sep = "\t"
        else:
            sep = ","

    df = pd.read_csv(filepath, sep=sep, encoding="utf-8-sig")
    df = normalizar_columnas(df)
    df = _limpiar_dataframe(df)
    return df


def load_file(filepath: str) -> pd.DataFrame:
    """
    Detecta el tipo de archivo y carga con el método apropiado.
    Soporta: .xlsx, .xls, .csv, .tsv
    """
    ext = os.path.splitext(filepath)[1].lower()

    if ext in (".xlsx", ".xls"):
        return load_from_excel(filepath)
    elif ext == ".csv":
        return load_from_csv(filepath)
    elif ext == ".tsv":
        return load_from_csv(filepath, sep="\t")
    else:
        raise ValueError(
            f"Formato de archivo no soportado: '{ext}'. "
            f"Use .xlsx, .csv o .tsv"
        )


def _limpiar_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Limpieza general del DataFrame:
    - Eliminar filas completamente vacías
    - Convertir recuento a numérico
    - Limpiar strings en tratamiento
    """
    # Eliminar filas completamente vacías
    df = df.dropna(how="all").reset_index(drop=True)

    # Limpiar columna tratamiento
    if "tratamiento" in df.columns:
        df["tratamiento"] = df["tratamiento"].astype(str).str.strip()

    # Convertir recuento a numérico
    if "recuento" in df.columns:
        df["recuento"] = pd.to_numeric(df["recuento"], errors="coerce")

    # Convertir replica a entero si existe
    if "replica" in df.columns:
        df["replica"] = pd.to_numeric(df["replica"], errors="coerce")

    return df


def get_preview(df: pd.DataFrame, n_rows: int = 5) -> pd.DataFrame:
    """Retorna las primeras n filas para vista previa."""
    return df.head(n_rows)


def detect_unit(df: pd.DataFrame) -> str:
    """
    Detecta la unidad de medida del dataset.
    Busca en columna 'unidad' o infiere del contexto.
    """
    if "unidad" in df.columns:
        unidades = df["unidad"].dropna().unique()
        if len(unidades) == 1:
            return str(unidades[0])
        elif len(unidades) > 1:
            return str(unidades[0]) + " (mixto)"

    # Si no hay columna unidad, retornar genérico
    return "UFC/g"


def get_treatments(df: pd.DataFrame) -> list:
    """Retorna lista de tratamientos únicos."""
    if "tratamiento" in df.columns:
        return df["tratamiento"].dropna().unique().tolist()
    return []
