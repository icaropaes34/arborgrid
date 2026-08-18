"""Extrai o recorte de Foz do CSV estadual de pontos de suporte.

Uso:
    python scripts/build_foz_assets.py --input caminho/Todos_PS_GEO.csv
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


FOZ_IBGE_CODE = "4108304"
EXPECTED_COLUMNS = ["Municipio", "Cod municipio", "PS", "Latitude", "Longitude"]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while chunk := source.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def build_subset(input_path: Path, output_path: Path, metadata_path: Path) -> None:
    selected_chunks: list[pd.DataFrame] = []
    source_rows = 0

    for chunk in pd.read_csv(
        input_path,
        chunksize=250_000,
        dtype={"Municipio": "string", "Cod municipio": "string", "PS": "string"},
        decimal=",",
        encoding="utf-8-sig",
    ):
        missing = sorted(set(EXPECTED_COLUMNS).difference(chunk.columns))
        if missing:
            raise ValueError("Colunas ausentes no CSV original: " + ", ".join(missing))
        source_rows += len(chunk)
        selected = chunk.loc[chunk["Cod municipio"].eq(FOZ_IBGE_CODE), EXPECTED_COLUMNS]
        if not selected.empty:
            selected_chunks.append(selected.copy())

    if not selected_chunks:
        raise ValueError("Nenhum ponto de Foz do Iguaçu foi encontrado.")

    result = pd.concat(selected_chunks, ignore_index=True).rename(
        columns={
            "Municipio": "Município",
            "Cod municipio": "Código Município",
            "PS": "Ativo",
        }
    )
    result["Ativo"] = result["Ativo"].astype("string").str.strip()
    result["Município"] = "Foz do Iguaçu"
    result["Origem Coordenada"] = "Todos_PS_GEO.csv — georreferenciamento real"
    result = result[
        [
            "Ativo",
            "Latitude",
            "Longitude",
            "Município",
            "Código Município",
            "Origem Coordenada",
        ]
    ].sort_values("Ativo")

    if result.isna().any().any():
        raise ValueError("O recorte de Foz contém campos vazios.")
    if result["Ativo"].duplicated().any():
        raise ValueError("O recorte de Foz contém identificadores duplicados.")
    if result[["Latitude", "Longitude"]].duplicated().any():
        raise ValueError("O recorte de Foz contém coordenadas duplicadas.")
    if (~result["Latitude"].between(-90, 90)).any():
        raise ValueError("O recorte contém latitude inválida.")
    if (~result["Longitude"].between(-180, 180)).any():
        raise ValueError("O recorte contém longitude inválida.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(
        output_path,
        index=False,
        encoding="utf-8-sig",
        float_format="%.7f",
    )

    metadata = {
        "source_file": input_path.name,
        "source_sha256": sha256_file(input_path),
        "source_rows": source_rows,
        "municipality": "Foz do Iguaçu",
        "ibge_code": FOZ_IBGE_CODE,
        "selected_rows": int(len(result)),
        "source_coordinate_format": "vírgula decimal",
        "output_coordinate_format": "ponto decimal com 7 casas",
        "source_crs": "SIRGAS 2000 (EPSG:4674)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "data_truth": {
            "Ativo": "real da base fornecida",
            "Latitude": "real da base fornecida",
            "Longitude": "real da base fornecida",
            "vegetation_lidar_solar": "não presentes; simulados apenas no piloto",
        },
    }
    metadata_path.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"Fonte: {source_rows:,} registros")
    print(f"Foz do Iguaçu: {len(result):,} pontos únicos")
    print(f"CSV: {output_path}")
    print(f"Metadados: {metadata_path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/pontos_suporte_foz.csv"),
    )
    parser.add_argument(
        "--metadata",
        type=Path,
        default=Path("data/pontos_suporte_foz.metadata.json"),
    )
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    build_subset(arguments.input, arguments.output, arguments.metadata)

