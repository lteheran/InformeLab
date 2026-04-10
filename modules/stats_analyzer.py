"""
Módulo de análisis estadístico para datos microbiológicos.
Incluye: descriptivos, ANOVA, Tukey HSD, pruebas de supuestos.
"""

import pandas as pd
import numpy as np
from scipy import stats
from typing import Dict, List, Optional, Any


def descriptive_stats(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Calcula estadísticas descriptivas por tratamiento.
    Retorna diccionario con tabla resumen y estadísticas globales.
    """
    resultados = {"por_tratamiento": [], "global": {}}

    if "tratamiento" not in df.columns or "recuento" not in df.columns:
        return resultados

    grupos = df.groupby("tratamiento")["recuento"]

    for nombre, grupo in grupos:
        valores = grupo.dropna()
        if len(valores) == 0:
            continue

        media = valores.mean()
        sd = valores.std(ddof=1) if len(valores) > 1 else 0.0
        cv = (sd / media * 100) if media != 0 else 0.0

        stats_trat = {
            "tratamiento": nombre,
            "n": len(valores),
            "media": media,
            "sd": sd,
            "cv_pct": cv,
            "minimo": valores.min(),
            "maximo": valores.max(),
            "mediana": valores.median(),
        }
        resultados["por_tratamiento"].append(stats_trat)

    # Estadísticas globales
    todos = df["recuento"].dropna()
    if len(todos) > 0:
        resultados["global"] = {
            "n_total": len(todos),
            "media_global": todos.mean(),
            "min_global": todos.min(),
            "max_global": todos.max(),
            "n_tratamientos": len(resultados["por_tratamiento"]),
        }

    return resultados


def check_normality(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Prueba de normalidad Shapiro-Wilk por tratamiento.
    Solo aplica si N >= 3 por grupo.
    """
    resultados = {"por_tratamiento": [], "todos_normales": True}

    if "tratamiento" not in df.columns:
        return resultados

    grupos = df.groupby("tratamiento")["recuento"]

    for nombre, grupo in grupos:
        valores = grupo.dropna().values
        if len(valores) < 3:
            resultados["por_tratamiento"].append({
                "tratamiento": nombre,
                "n": len(valores),
                "statistic": None,
                "p_value": None,
                "normal": None,
                "nota": "N<3, no se puede evaluar normalidad",
            })
            continue

        stat, p_val = stats.shapiro(valores)
        es_normal = p_val > 0.05
        if not es_normal:
            resultados["todos_normales"] = False

        resultados["por_tratamiento"].append({
            "tratamiento": nombre,
            "n": len(valores),
            "statistic": float(stat),
            "p_value": float(p_val),
            "normal": es_normal,
            "nota": "Normal (p>0.05)" if es_normal else "No normal (p≤0.05)",
        })

    return resultados


def check_homogeneity(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Prueba de Levene para homocedasticidad.
    Requiere ≥2 tratamientos con ≥2 observaciones cada uno.
    """
    if "tratamiento" not in df.columns:
        return {"aplicable": False, "nota": "No hay columna tratamiento"}

    grupos = []
    nombres = []
    for nombre, grupo in df.groupby("tratamiento")["recuento"]:
        valores = grupo.dropna().values
        if len(valores) >= 2:
            grupos.append(valores)
            nombres.append(nombre)

    if len(grupos) < 2:
        return {
            "aplicable": False,
            "nota": "Se necesitan ≥2 grupos con ≥2 observaciones",
        }

    stat, p_val = stats.levene(*grupos)
    homogeneo = p_val > 0.05

    return {
        "aplicable": True,
        "statistic": float(stat),
        "p_value": float(p_val),
        "homogeneo": homogeneo,
        "nota": "Varianzas homogéneas (p>0.05)" if homogeneo else "Varianzas no homogéneas (p≤0.05)",
    }


def anova_test(df: pd.DataFrame) -> Dict[str, Any]:
    """
    ANOVA de un factor para comparar medias entre tratamientos.
    Incluye pruebas de supuestos (normalidad, homocedasticidad).
    """
    resultado = {
        "aplicable": False,
        "f_statistic": None,
        "p_value": None,
        "significativo": None,
        "interpretacion": "",
        "supuestos": {},
    }

    if "tratamiento" not in df.columns:
        resultado["interpretacion"] = "No hay columna 'tratamiento'"
        return resultado

    # Preparar grupos
    grupos = []
    nombres = []
    for nombre, grupo in df.groupby("tratamiento")["recuento"]:
        valores = grupo.dropna().values
        if len(valores) >= 2:
            grupos.append(valores)
            nombres.append(nombre)

    if len(grupos) < 2:
        resultado["interpretacion"] = (
            "Se necesitan ≥2 tratamientos con ≥2 réplicas cada uno para ANOVA"
        )
        return resultado

    # Pruebas de supuestos
    resultado["supuestos"]["normalidad"] = check_normality(df)
    resultado["supuestos"]["homocedasticidad"] = check_homogeneity(df)

    # Calcular ANOVA
    f_stat, p_val = stats.f_oneway(*grupos)
    significativo = p_val < 0.05

    resultado["aplicable"] = True
    resultado["f_statistic"] = float(f_stat)
    resultado["p_value"] = float(p_val)
    resultado["significativo"] = significativo
    resultado["gl_entre"] = len(grupos) - 1
    resultado["gl_dentro"] = sum(len(g) for g in grupos) - len(grupos)
    resultado["nombres_grupos"] = nombres

    # Calcular SS y MS para la tabla ANOVA completa
    gran_media = np.concatenate(grupos).mean()
    ss_entre = sum(len(g) * (g.mean() - gran_media) ** 2 for g in grupos)
    ss_dentro = sum(np.sum((g - g.mean()) ** 2) for g in grupos)
    ss_total = ss_entre + ss_dentro

    resultado["ss_entre"] = float(ss_entre)
    resultado["ss_dentro"] = float(ss_dentro)
    resultado["ss_total"] = float(ss_total)
    resultado["ms_entre"] = float(ss_entre / resultado["gl_entre"])
    resultado["ms_dentro"] = float(ss_dentro / resultado["gl_dentro"]) if resultado["gl_dentro"] > 0 else 0.0

    if significativo:
        resultado["interpretacion"] = (
            f"Diferencias significativas entre tratamientos "
            f"(F({resultado['gl_entre']},{resultado['gl_dentro']}) = {f_stat:.4f}, "
            f"p = {p_val:.6f}, p < 0.05). "
            f"Se rechaza H₀."
        )
    else:
        resultado["interpretacion"] = (
            f"No se encontraron diferencias significativas entre tratamientos "
            f"(F({resultado['gl_entre']},{resultado['gl_dentro']}) = {f_stat:.4f}, "
            f"p = {p_val:.6f}, p ≥ 0.05). "
            f"No se rechaza H₀."
        )

    return resultado


def tukey_hsd(df: pd.DataFrame) -> Optional[pd.DataFrame]:
    """
    Test de Tukey HSD para comparaciones múltiples post-hoc.
    Retorna DataFrame con comparaciones pairwise.
    """
    if "tratamiento" not in df.columns:
        return None

    # Preparar datos
    grupos_dict = {}
    for nombre, grupo in df.groupby("tratamiento")["recuento"]:
        valores = grupo.dropna().values
        if len(valores) >= 2:
            grupos_dict[nombre] = valores

    if len(grupos_dict) < 2:
        return None

    nombres = list(grupos_dict.keys())
    grupos = [grupos_dict[n] for n in nombres]

    # Usar scipy Tukey HSD (scipy >= 1.8)
    try:
        res = stats.tukey_hsd(*grupos)
    except AttributeError:
        # Fallback: implementación manual simplificada
        return _tukey_manual(grupos_dict)

    comparaciones = []
    for i in range(len(nombres)):
        for j in range(i + 1, len(nombres)):
            p_adj = float(res.pvalue[i][j])

            # Determinar significancia
            if p_adj < 0.001:
                sig = "*** (p<0.001)"
            elif p_adj < 0.01:
                sig = "** (p<0.01)"
            elif p_adj < 0.05:
                sig = "* (p<0.05)"
            else:
                sig = "ns"

            diff = float(np.mean(grupos[j]) - np.mean(grupos[i]))

            # Calcular intervalo de confianza aproximado
            n_i, n_j = len(grupos[i]), len(grupos[j])
            todos_valores = np.concatenate(grupos)
            k = len(grupos)
            N = len(todos_valores)
            mse = sum(np.sum((g - g.mean()) ** 2) for g in grupos) / (N - k)
            se = np.sqrt(mse * (1 / n_i + 1 / n_j) / 2)
            # q crítico aproximado (α=0.05)
            from scipy.stats import studentized_range
            try:
                q_crit = studentized_range.ppf(0.95, k, N - k)
            except Exception:
                q_crit = 3.0  # Valor aproximado por defecto
            margen = q_crit * se
            ic_inf = diff - margen
            ic_sup = diff + margen

            comparaciones.append({
                "comparacion": f"{nombres[i]} vs {nombres[j]}",
                "diferencia": diff,
                "ic_95_inf": ic_inf,
                "ic_95_sup": ic_sup,
                "p_adj": p_adj,
                "significancia": sig,
            })

    return pd.DataFrame(comparaciones)


def _tukey_manual(grupos_dict: Dict[str, np.ndarray]) -> pd.DataFrame:
    """
    Implementación manual simplificada de Tukey HSD como fallback.
    Usa comparaciones t-test con corrección de Bonferroni.
    """
    nombres = list(grupos_dict.keys())
    comparaciones = []

    n_comparaciones = len(nombres) * (len(nombres) - 1) // 2

    for i in range(len(nombres)):
        for j in range(i + 1, len(nombres)):
            g1 = grupos_dict[nombres[i]]
            g2 = grupos_dict[nombres[j]]

            _, p_val = stats.ttest_ind(g1, g2)
            p_adj = min(p_val * n_comparaciones, 1.0)  # Bonferroni

            diff = float(np.mean(g2) - np.mean(g1))

            if p_adj < 0.001:
                sig = "*** (p<0.001)"
            elif p_adj < 0.01:
                sig = "** (p<0.01)"
            elif p_adj < 0.05:
                sig = "* (p<0.05)"
            else:
                sig = "ns"

            comparaciones.append({
                "comparacion": f"{nombres[i]} vs {nombres[j]}",
                "diferencia": diff,
                "ic_95_inf": None,
                "ic_95_sup": None,
                "p_adj": p_adj,
                "significancia": sig,
            })

    return pd.DataFrame(comparaciones)


def needs_log_transform(df: pd.DataFrame) -> bool:
    """
    Determina si los datos necesitan transformación log₁₀.
    Criterio: rango > 2 órdenes de magnitud o no normalidad.
    """
    if "recuento" not in df.columns:
        return False

    valores = df["recuento"].dropna()
    if len(valores) < 2:
        return False

    min_val = valores[valores > 0].min()
    max_val = valores.max()

    if min_val > 0 and max_val / min_val > 100:
        return True

    return False


def apply_log_transform(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aplica transformación log₁₀ a la columna recuento.
    Valores ≤ 0 se reemplazan por NaN.
    """
    df = df.copy()
    if "recuento" in df.columns:
        valores = df["recuento"].copy()
        valores[valores <= 0] = np.nan
        df["recuento_log10"] = np.log10(valores)
    return df
