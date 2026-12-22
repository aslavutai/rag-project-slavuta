"""Налаштування pytest: повільні поведінкові тести з викликом Ollama запускаються лише за --run-llm."""
import pytest


def pytest_addoption(parser):
    parser.addoption("--run-llm", action="store_true", default=False,
                     help="запускати поведінкові тести, що викликають Ollama та індекс (~2-3 хв)")


def pytest_configure(config):
    config.addinivalue_line("markers", "llm: тест викликає локальну модель через Ollama (потрібен --run-llm)")


def pytest_collection_modifyitems(config, items):
    if config.getoption("--run-llm"):
        return
    skip = pytest.mark.skip(reason="потрібен --run-llm (виклик Ollama)")
    for item in items:
        if "llm" in item.keywords:
            item.add_marker(skip)
