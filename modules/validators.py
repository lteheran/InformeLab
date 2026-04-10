"""
Módulo de validación de datos microbiológicos.
Verifica estructura, tipos y consistencia del DataFrame de entrada.
"""

import pandas as pd
import numpy as np
from typing import Tuple, List


# Nombres de columnas requeridas (en minúsculas para comparación)
COLUMNAS_REQUERIDAS = ["tratamiento", "recuento"]
COLUMNAS_OPCIONALES = ["replica", "unidad", "observaciones"]
# Alias aceptados para cada columna
ALIAS_COLUMNAS = {
    "tratamiento": ["tratamiento", "treatment", "trat", "grupo", "group"],
    "recuento": ["recuento", "count", "cfu", "ufc", "valor", "value", "recuento_ufc"],
    "replica": ["replica", "réplica", "rep", "replicate", "repetición", "repeticion"],
    "unidad": ["unidad", "unit", "units", "unidades"],
    "observaciones": ["observaciones", "observations", "obs", "notas", "notes", "comentarios"],
}


def normalizar_columnas(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normaliza los nombres de columnas del DataFrame usando alias conocidos.
    Retorna DataFrame con columnas renombradas a nombres estándar.
    """
    df = df.copy()
    # Limpiar nombres: minúsculas, sin espacios extra
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

    renombrar = {}
    for nombre_estandar, aliases in ALIAS_COLUMNAS.items():
        for col in df.columns:
            if col in aliases and col != nombre_estandar:
                renombrar[col] = nombre_estandar
                break

    if renombrar:
        df = df.rename(columns=renombrar)

    return df


def validate_columns(df: pd.DataFrame) -> Tuple[bool, List[str]]:
    """
    Verifica que las columnas requeridas estén presentes en el DataFrame.
    Retorna (es_válido, lista_de_errores).
    """
    errores = []
    columnas = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

    # Verificar columnas requeridas (considerando alias)
    for col_req in COLUMNAS_REQUERIDAS:
        aliases = ALIAS_COLUMNAS.get(col_req, [col_req])
        encontrada = any(alias in columnas for alias in aliases)
        if not encontrada:
            errores.append(
                f"Columna requerida '{col_req}' no encontrada. "
                f"Alias aceptados: {', '.join(aliases)}"
            )

    if errores:
        return False, errores
    return True, []


def validate_numeric(df: pd.DataFrame) -> Tuple[bool, List[str]]:
    """
    Verifica que la columna 'recuento' contenga valores numéricos válidos.
    """
    errores = []

    if "recuento" not in df.columns:
        errores.append("Columna 'recuento' no encontrada para validación numérica.")
        return False, errores

    # Intentar convertir a numérico
    valores = pd.to_numeric(df["recuento"], errors="coerce")
    nulos = valores.isna()

    if nulos.any():
        filas_invalidas = df.index[nulos].tolist()
        n_invalidos = len(filas_invalidas)
        muestra = filas_invalidas[:5]
        errores.append(
            f"{n_invalidos} valor(es) no numérico(s) en 'recuento'. "
            f"Filas (primeras 5): {[i + 2 for i in muestra]}"  # +2 por header + 0-index
        )

    # Verificar valores negativos
    negativos = valores[valores < 0]
    if len(negativos) > 0:
        errores.append(
            f"{len(negativos)} valor(es) negativo(s) en 'recuento'. "
            f"Los recuentos microbiológicos no pueden ser negativos."
        )

    if errores:
        return False, errores
    return True, []


def validate_structure(df: pd.DataFrame) -> Tuple[bool, List[str]]:
    """
    Valida la estructura general: tratamientos, réplicas, consistencia.
    """
    errores = []
    advertencias = []

    if df.empty:
        errores.append("El archivo no contiene datos (DataFrame vacío).")
        return False, errores

    if len(df) < 2:
        errores.append("Se necesitan al menos 2 observaciones para el análisis.")
        return False, errores

    # Verificar que haya al menos un tratamiento
    if "tratamiento" in df.columns:
        tratamientos = df["tratamiento"].dropna().unique()
        if len(tratamientos) == 0:
            errores.append("No se encontraron tratamientos válidos.")

        # Verificar consistencia de réplicas (si existe la columna)
        if "replica" in df.columns:
            for trat in tratamientos:
                subset = df[df["tratamiento"] == trat]
                n_reps = len(subset)
                if n_reps < 2:
                    advertencias.append(
                        f"Tratamiento '{trat}' tiene solo {n_reps} réplica(s). "
                        f"Se recomiendan ≥3 para análisis estadístico."
                    )

    # Incluir advertencias como errores leves (no bloquean)
    mensajes = errores + [f"⚠ {a}" for a in advertencias]

    if errores:
        return False, mensajes
    return True, mensajes


def validate_all(df: pd.DataFrame) -> Tuple[bool, List[str]]:
    """
    Ejecuta todas las validaciones en secuencia.
    Retorna (es_válido, lista_completa_de_mensajes).
    """
    todos_mensajes = []

    # 1. Normalizar columnas
    df_norm = normalizar_columnas(df)

    # 2. Validar columnas
    ok_cols, msgs_cols = validate_columns(df_norm)
    todos_mensajes.extend(msgs_cols)
    if not ok_cols:
        return False, todos_mensajes

    # 3. Validar numéricos
    ok_num, msgs_num = validate_numeric(df_norm)
    todos_mensajes.extend(msgs_num)

    # 4. Validar estructura
    ok_struct, msgs_struct = validate_structure(df_norm)
    todos_mensajes.extend(msgs_struct)

    es_valido = ok_num and ok_struct
    return es_valido, todos_mensajes
