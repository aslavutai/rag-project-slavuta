"""Завантаження конфігурації та шляхи проєкту."""
from pathlib import Path

import yaml

# src/rag/config.py -> корінь репозиторію на три рівні вище
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "config" / "config.yaml"


def load_config(path=None) -> dict:
    """Читає YAML-конфігурацію; відсутній файл — помилка, а не мовчазні значення за замовчуванням."""
    p = Path(path) if path else DEFAULT_CONFIG
    if not p.is_absolute():
        p = Path.cwd() / p if (Path.cwd() / p).exists() else ROOT / p
    if not p.exists():
        raise FileNotFoundError(f"Конфігурацію не знайдено: {p}")
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def path_of(cfg: dict, key: str) -> Path:
    """Абсолютний шлях із розділу `paths` конфігурації."""
    return ROOT / cfg["paths"][key]
