"""Regra determinística de risco da ArborGrid AI."""

from __future__ import annotations

import pandas as pd


CRITICAL_WIND_KMH = 50.0
MIN_CLEARANCE_M = 2.0
STORM_PREVENTIVE_CLEARANCE_M = 5.0

STATUS_CRITICAL = "Risco Crítico"
STATUS_PREVENTIVE = "Alerta Preventivo"
STATUS_STABLE = "Estável"

STATUS_COLOR = {
    STATUS_CRITICAL: "red",
    STATUS_PREVENTIVE: "orange",
    STATUS_STABLE: "green",
}

STATUS_PRIORITY = {
    STATUS_CRITICAL: 1,
    STATUS_PREVENTIVE: 2,
    STATUS_STABLE: 3,
}


def _validated_preventive_clearance(value: float) -> float:
    preventive_clearance = float(value)
    if preventive_clearance < MIN_CLEARANCE_M:
        raise ValueError(
            "A faixa preventiva de tempestade não pode ser menor que "
            f"{MIN_CLEARANCE_M:.1f} m."
        )
    return preventive_clearance


def classify_risk(
    wind_kmh: float,
    lidar_distance_m: float,
    storm_preventive_clearance_m: float = STORM_PREVENTIVE_CLEARANCE_M,
) -> str:
    """Classifica um ativo com risco crítico e projeção preventiva de copa.

    As comparações são estritas. Sob vento acima de 50 km/h, a faixa entre 2 m
    e o limite preventivo configurado passa a laranja, representando possível
    oscilação ou projeção da vegetação em direção à rede.
    """

    wind = float(wind_kmh)
    distance = float(lidar_distance_m)
    preventive_clearance = _validated_preventive_clearance(
        storm_preventive_clearance_m
    )

    if wind > CRITICAL_WIND_KMH and distance < MIN_CLEARANCE_M:
        return STATUS_CRITICAL
    if distance < MIN_CLEARANCE_M:
        return STATUS_PREVENTIVE
    if wind > CRITICAL_WIND_KMH and distance < preventive_clearance:
        return STATUS_PREVENTIVE
    return STATUS_STABLE


def explain_risk(
    wind_kmh: float,
    lidar_distance_m: float,
    storm_preventive_clearance_m: float = STORM_PREVENTIVE_CLEARANCE_M,
) -> str:
    """Explica, em linguagem operacional, qual condição determinou o estado."""

    wind = float(wind_kmh)
    distance = float(lidar_distance_m)
    preventive_clearance = _validated_preventive_clearance(
        storm_preventive_clearance_m
    )
    status = classify_risk(wind, distance, preventive_clearance)

    if status == STATUS_CRITICAL:
        return "Vento > 50 km/h e LiDAR < 2 m"
    if status == STATUS_PREVENTIVE and distance < MIN_CLEARANCE_M:
        return "LiDAR < 2 m; requer inspeção preventiva"
    if status == STATUS_PREVENTIVE:
        return (
            "Vento > 50 km/h e LiDAR < "
            f"{preventive_clearance:g} m; faixa de projeção da copa"
        )
    return "Fora das faixas de risco do cenário atual"


def apply_risk(
    df: pd.DataFrame,
    wind_kmh: float,
    storm_preventive_clearance_m: float = STORM_PREVENTIVE_CLEARANCE_M,
) -> pd.DataFrame:
    """Retorna uma cópia do DataFrame com status, cor e prioridade operacional."""

    preventive_clearance = _validated_preventive_clearance(
        storm_preventive_clearance_m
    )
    result = df.copy()
    result["Vento Considerado (km/h)"] = float(wind_kmh)
    result["Faixa Preventiva Tempestade (m)"] = preventive_clearance
    result["Status"] = result["Distância LiDAR (m)"].map(
        lambda distance: classify_risk(wind_kmh, distance, preventive_clearance)
    )
    result["Critério Acionado"] = result["Distância LiDAR (m)"].map(
        lambda distance: explain_risk(wind_kmh, distance, preventive_clearance)
    )
    result["Cor"] = result["Status"].map(STATUS_COLOR)
    result["Prioridade"] = result["Status"].map(STATUS_PRIORITY).astype(int)
    return result.sort_values(
        by=["Prioridade", "Distância LiDAR (m)", "Ativo"],
        ascending=[True, True, True],
    ).reset_index(drop=True)


def threatened_solar_kw(df: pd.DataFrame) -> float:
    """Soma a geração distribuída associada somente aos ativos críticos."""

    critical = df["Status"] == STATUS_CRITICAL
    return float(df.loc[critical, "Energia Solar (kW)"].sum())
