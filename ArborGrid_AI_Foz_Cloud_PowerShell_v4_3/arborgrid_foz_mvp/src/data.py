"""Leitura, normalização e validação dos ativos georreferenciados."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import BinaryIO

import pandas as pd


REQUIRED_COLUMNS = [
    "Ativo",
    "Latitude",
    "Longitude",
    "Espécie",
    "Distância LiDAR (m)",
    "Energia Solar (kW)",
]

SUPPORT_REQUIRED_COLUMNS = ["Ativo", "Latitude", "Longitude"]

SUPPORT_OPTIONAL_DEFAULTS = {
    "Município": "Foz do Iguaçu",
    "Código Município": "4108304",
    "Origem Coordenada": "Base georreferenciada não identificada",
}

OPTIONAL_DEFAULTS = {
    "Município": "Foz do Iguaçu",
    "Alimentador": "Não informado",
    "Fonte dos Dados": "Upload do usuário",
    "Data da Inspeção": "Não informada",
}

COLUMN_ALIASES = {
    "PS": "Ativo",
    "Poste": "Ativo",
    "ID": "Ativo",
    "Lat": "Latitude",
    "Lon": "Longitude",
    "Long": "Longitude",
    "Especie": "Espécie",
    "Distancia LiDAR (m)": "Distância LiDAR (m)",
    "Distancia_LiDAR_m": "Distância LiDAR (m)",
    "Energia Solar (kW)": "Energia Solar (kW)",
    "Energia_Solar_kW": "Energia Solar (kW)",
    "Municipio": "Município",
    "Cod municipio": "Código Município",
    "Cod Município": "Código Município",
    "Codigo Municipio": "Código Município",
    "Fonte dos Dados": "Fonte dos Dados",
    "Fonte_Dados": "Fonte dos Dados",
    "Data da Inspecao": "Data da Inspeção",
    "Data_Inspecao": "Data da Inspeção",
}


class DataValidationError(ValueError):
    """Erro legível de esquema ou qualidade do CSV de ativos."""


def _read_csv(source: str | Path | bytes | BinaryIO) -> pd.DataFrame:
    if isinstance(source, bytes):
        stream = BytesIO(source)
        return pd.read_csv(stream, sep=None, engine="python", encoding="utf-8-sig")

    if hasattr(source, "getvalue"):
        payload = source.getvalue()
        return pd.read_csv(
            BytesIO(payload), sep=None, engine="python", encoding="utf-8-sig"
        )

    return pd.read_csv(source, sep=None, engine="python", encoding="utf-8-sig")


def load_and_validate_assets(source: str | Path | bytes | BinaryIO) -> pd.DataFrame:
    """Carrega CSV com vírgula ou ponto e vírgula e valida campos essenciais."""

    try:
        df = _read_csv(source)
    except (UnicodeDecodeError, pd.errors.ParserError) as exc:
        raise DataValidationError(
            "Não foi possível ler o CSV. Salve-o como UTF-8, separado por vírgula "
            "ou ponto e vírgula."
        ) from exc
    except pd.errors.EmptyDataError as exc:
        raise DataValidationError("O arquivo CSV está vazio.") from exc

    df.columns = [str(column).strip() for column in df.columns]
    df = df.rename(columns=COLUMN_ALIASES)

    if df.columns.duplicated().any():
        duplicates = sorted(set(df.columns[df.columns.duplicated()].tolist()))
        raise DataValidationError(
            "O CSV possui colunas equivalentes duplicadas: " + ", ".join(duplicates)
        )

    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise DataValidationError(
            "Colunas obrigatórias ausentes: " + ", ".join(missing)
        )
    if df.empty:
        raise DataValidationError("O CSV possui cabeçalho, mas não contém ativos.")

    for column, default in OPTIONAL_DEFAULTS.items():
        if column not in df.columns:
            df[column] = default
        else:
            df[column] = df[column].fillna(default)

    numeric_columns = [
        "Latitude",
        "Longitude",
        "Distância LiDAR (m)",
        "Energia Solar (kW)",
    ]
    for column in numeric_columns:
        # Aceita tanto ponto decimal quanto vírgula decimal de planilhas brasileiras.
        normalized = df[column].astype(str).str.strip().str.replace(",", ".", regex=False)
        df[column] = pd.to_numeric(normalized, errors="coerce")

    invalid_numeric = df[numeric_columns].isna().any(axis=1)
    if invalid_numeric.any():
        csv_lines = [str(index + 2) for index in df.index[invalid_numeric].tolist()]
        raise DataValidationError(
            "Há valores numéricos inválidos nas linhas do CSV: " + ", ".join(csv_lines)
        )

    if (~df["Latitude"].between(-90, 90)).any():
        raise DataValidationError("Latitude deve estar entre -90 e 90 graus.")
    if (~df["Longitude"].between(-180, 180)).any():
        raise DataValidationError("Longitude deve estar entre -180 e 180 graus.")
    if (df["Distância LiDAR (m)"] < 0).any():
        raise DataValidationError("Distância LiDAR não pode ser negativa.")
    if (df["Energia Solar (kW)"] < 0).any():
        raise DataValidationError("Energia Solar não pode ser negativa.")

    df["Ativo"] = df["Ativo"].astype(str).str.strip()
    if (df["Ativo"] == "").any():
        raise DataValidationError("Todo ativo precisa ter um identificador.")
    if df["Ativo"].duplicated().any():
        duplicates = sorted(df.loc[df["Ativo"].duplicated(), "Ativo"].unique())
        raise DataValidationError(
            "Identificadores de ativo duplicados: " + ", ".join(duplicates)
        )

    text_columns = [
        "Espécie",
        "Município",
        "Alimentador",
        "Fonte dos Dados",
        "Data da Inspeção",
    ]
    for column in text_columns:
        df[column] = df[column].astype(str).str.strip()

    ordered = REQUIRED_COLUMNS + list(OPTIONAL_DEFAULTS)
    extra = [column for column in df.columns if column not in ordered]
    return df[ordered + extra].copy()


def load_and_validate_support_points(
    source: str | Path | bytes | BinaryIO,
) -> pd.DataFrame:
    """Carrega uma base leve de pontos reais sem exigir atributos de risco.

    O identificador permanece como texto. Latitude e longitude aceitam tanto ponto
    quanto vírgula decimal, mas o arquivo derivado do projeto usa ponto decimal.
    """

    try:
        df = _read_csv(source)
    except (UnicodeDecodeError, pd.errors.ParserError) as exc:
        raise DataValidationError(
            "Não foi possível ler a base de pontos georreferenciados."
        ) from exc
    except pd.errors.EmptyDataError as exc:
        raise DataValidationError("A base de pontos está vazia.") from exc

    df.columns = [str(column).strip() for column in df.columns]
    df = df.rename(columns=COLUMN_ALIASES)
    if df.columns.duplicated().any():
        duplicates = sorted(set(df.columns[df.columns.duplicated()].tolist()))
        raise DataValidationError(
            "A base possui colunas equivalentes duplicadas: " + ", ".join(duplicates)
        )

    missing = [
        column for column in SUPPORT_REQUIRED_COLUMNS if column not in df.columns
    ]
    if missing:
        raise DataValidationError(
            "Colunas obrigatórias da base espacial ausentes: " + ", ".join(missing)
        )
    if df.empty:
        raise DataValidationError("A base espacial não contém pontos.")

    for column, default in SUPPORT_OPTIONAL_DEFAULTS.items():
        if column not in df.columns:
            df[column] = default
        else:
            df[column] = df[column].fillna(default)

    for column in ["Latitude", "Longitude"]:
        normalized = df[column].astype(str).str.strip().str.replace(",", ".", regex=False)
        df[column] = pd.to_numeric(normalized, errors="coerce")

    invalid_numeric = df[["Latitude", "Longitude"]].isna().any(axis=1)
    if invalid_numeric.any():
        raise DataValidationError(
            f"A base espacial possui {int(invalid_numeric.sum())} coordenada(s) inválida(s)."
        )
    if (~df["Latitude"].between(-90, 90)).any():
        raise DataValidationError("Latitude da base espacial fora do intervalo válido.")
    if (~df["Longitude"].between(-180, 180)).any():
        raise DataValidationError("Longitude da base espacial fora do intervalo válido.")

    df["Ativo"] = df["Ativo"].astype(str).str.strip()
    if (df["Ativo"] == "").any():
        raise DataValidationError("Todo ponto de suporte precisa de identificador.")
    if df["Ativo"].duplicated().any():
        raise DataValidationError(
            f"A base espacial possui {int(df['Ativo'].duplicated().sum())} identificador(es) duplicado(s)."
        )
    if df[["Latitude", "Longitude"]].duplicated().any():
        raise DataValidationError(
            f"A base espacial possui {int(df[['Latitude', 'Longitude']].duplicated().sum())} coordenada(s) duplicada(s)."
        )

    for column in SUPPORT_OPTIONAL_DEFAULTS:
        df[column] = df[column].astype(str).str.strip()

    ordered = SUPPORT_REQUIRED_COLUMNS + list(SUPPORT_OPTIONAL_DEFAULTS)
    extra = [column for column in df.columns if column not in ordered]
    return df[ordered + extra].copy()


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Gera CSV UTF-8 com BOM para abrir corretamente no Excel."""

    return df.to_csv(index=False).encode("utf-8-sig")
