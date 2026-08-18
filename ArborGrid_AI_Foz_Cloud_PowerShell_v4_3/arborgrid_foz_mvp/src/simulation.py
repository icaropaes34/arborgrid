"""Criação transparente e reprodutível do cenário demonstrativo."""

from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd


DEFAULT_PILOT_SIZE = 500


def _stable_hash_values(values: pd.Series) -> np.ndarray:
    """Hash de 64 bits estável entre processos e versões do Pandas."""

    return np.fromiter(
        (
            int.from_bytes(
                hashlib.blake2b(
                    str(value).encode("utf-8"),
                    digest_size=8,
                    person=b"ArborGridAI",
                ).digest(),
                byteorder="big",
                signed=False,
            )
            for value in values
        ),
        dtype=np.uint64,
        count=len(values),
    )


def _with_stable_score(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    result["_stable_score"] = _stable_hash_values(result["Ativo"])
    return result


def stable_sample_points(df: pd.DataFrame, limit: int | None) -> pd.DataFrame:
    """Amostra pontos sempre da mesma forma, sem depender de aleatoriedade global."""

    if limit is None or limit >= len(df):
        return df.copy().reset_index(drop=True)
    if limit <= 0:
        return df.iloc[0:0].copy()
    scored = _with_stable_score(df)
    return (
        scored.sort_values(["_stable_score", "Ativo"])
        .head(limit)
        .drop(columns="_stable_score")
        .reset_index(drop=True)
    )


def build_simulated_pilot(
    reference_points: pd.DataFrame,
    sample_size: int = DEFAULT_PILOT_SIZE,
) -> pd.DataFrame:
    """Enriquece uma amostra de coordenadas reais com atributos simulados.

    A seleção e os valores são derivados de um hash estável do identificador. Assim,
    o mesmo ponto recebe sempre o mesmo cenário em cada execução do aplicativo.
    """

    required = {"Ativo", "Latitude", "Longitude"}
    missing = sorted(required.difference(reference_points.columns))
    if missing:
        raise ValueError("Colunas ausentes para criar o piloto: " + ", ".join(missing))

    pilot = stable_sample_points(reference_points, min(sample_size, len(reference_points)))
    stable_hash = _stable_hash_values(pilot["Ativo"])

    species_bucket = stable_hash % np.uint64(100)
    pilot["Espécie"] = np.select(
        [
            species_bucket < 18,
            species_bucket < 32,
            species_bucket < 42,
            species_bucket < 55,
        ],
        [
            "Eucalipto (Risco Alto)",
            "Ipê (Risco Médio)",
            "Leucena (Risco Alto)",
            "Grama/Baixa",
        ],
        default="Nenhuma",
    )

    clearance_bucket = (stable_hash >> np.uint64(8)) % np.uint64(100)
    close_to_grid = clearance_bucket < 24
    near_distance = 0.40 + (
        ((stable_hash >> np.uint64(16)) % np.uint64(155)).astype(float) / 100.0
    )
    safe_distance = 2.20 + (
        ((stable_hash >> np.uint64(24)) % np.uint64(801)).astype(float) / 100.0
    )
    pilot["Distância LiDAR (m)"] = np.where(
        close_to_grid, near_distance, safe_distance
    ).round(2)

    solar_options = np.array([0, 0, 0, 0, 0, 15, 30, 45, 75, 100, 150], dtype=float)
    solar_index = (
        (stable_hash >> np.uint64(40)) % np.uint64(len(solar_options))
    ).astype(int)
    pilot["Energia Solar (kW)"] = solar_options[solar_index]

    if "Município" not in pilot.columns:
        pilot["Município"] = "Foz do Iguaçu"
    pilot["Alimentador"] = "Não disponível na base PS"
    pilot["Data da Inspeção"] = "Cenário demonstrativo"
    pilot["Fonte dos Dados"] = (
        "Coordenada real (Todos_PS_GEO.csv); vegetação, LiDAR e GD simulados"
    )
    pilot["Origem do Risco"] = "SIMULADO — MVP do hackathon"

    preferred_order = [
        "Ativo",
        "Latitude",
        "Longitude",
        "Espécie",
        "Distância LiDAR (m)",
        "Energia Solar (kW)",
        "Município",
        "Alimentador",
        "Fonte dos Dados",
        "Data da Inspeção",
        "Código Município",
        "Origem Coordenada",
        "Origem do Risco",
    ]
    existing = [column for column in preferred_order if column in pilot.columns]
    remaining = [column for column in pilot.columns if column not in existing]
    return pilot[existing + remaining].reset_index(drop=True)
