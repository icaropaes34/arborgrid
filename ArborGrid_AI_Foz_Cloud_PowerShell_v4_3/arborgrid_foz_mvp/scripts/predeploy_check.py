"""Verificação local simples antes de publicar o ArborGrid AI."""

from __future__ import annotations

import re
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
EXPECTED_CSV_LINES = 44_487  # Cabeçalho + 44.486 pontos.
SECRET_PATTERN = re.compile(
    r"(?<![0-9a-fA-F])[0-9a-fA-F]{32}(?![0-9a-fA-F])"
)
TEXT_SUFFIXES = {".py", ".md", ".txt", ".toml", ".json", ".bat", ".gitignore"}
IGNORED_PARTS = {".venv", "__pycache__", ".pytest_cache"}


def _project_files() -> list[Path]:
    return [
        path
        for path in PROJECT_DIR.rglob("*")
        if path.is_file() and not IGNORED_PARTS.intersection(path.parts)
    ]


def main() -> int:
    errors: list[str] = []
    required_paths = [
        PROJECT_DIR / "app.py",
        PROJECT_DIR / "requirements.txt",
        PROJECT_DIR / "data" / "pontos_suporte_foz.csv",
        PROJECT_DIR / ".gitignore",
    ]
    for path in required_paths:
        if not path.is_file():
            errors.append(f"Arquivo obrigatório ausente: {path.relative_to(PROJECT_DIR)}")

    real_secrets = PROJECT_DIR / ".streamlit" / "secrets.toml"
    if real_secrets.exists():
        errors.append(
            "Existe .streamlit/secrets.toml nesta pasta. Não faça upload desse "
            "arquivo pelo navegador; use o pacote cloud limpo e cadastre a chave "
            "diretamente na tela Secrets do Streamlit Cloud."
        )

    gitignore = PROJECT_DIR / ".gitignore"
    if gitignore.is_file():
        ignored_text = gitignore.read_text(encoding="utf-8")
        if ".streamlit/secrets.toml" not in ignored_text:
            errors.append(".gitignore não protege .streamlit/secrets.toml.")

    csv_path = PROJECT_DIR / "data" / "pontos_suporte_foz.csv"
    if csv_path.is_file():
        with csv_path.open("rb") as csv_file:
            line_count = sum(1 for _ in csv_file)
        if line_count != EXPECTED_CSV_LINES:
            errors.append(
                f"A base deveria ter {EXPECTED_CSV_LINES} linhas, mas tem {line_count}."
            )

    for path in _project_files():
        if path.suffix.lower() not in TEXT_SUFFIXES and path.name != ".gitignore":
            continue
        if path.name == "secrets.toml.example":
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if SECRET_PATTERN.search(content):
            errors.append(
                "Possível chave de API encontrada em "
                f"{path.relative_to(PROJECT_DIR)}. Remova-a antes da publicação."
            )

    if errors:
        print("FALHA NA VERIFICAÇÃO DE PUBLICAÇÃO:\n")
        for error in errors:
            print(f"- {error}")
        return 1

    print("VERIFICAÇÃO CONCLUÍDA COM SUCESSO")
    print("- app.py e requirements.txt encontrados")
    print("- base com 44.486 pontos encontrada")
    print("- nenhum segredo aparente encontrado no projeto")
    print("- pacote pronto para upload no GitHub e Streamlit Cloud")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
