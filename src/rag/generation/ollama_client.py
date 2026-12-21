"""Тонка обгортка над Python-бібліотекою ollama: один виклик чату з детермінованими параметрами."""


def chat(cfg: dict, messages: list) -> str:
    g = cfg["generation"]
    try:
        import ollama
    except ImportError:
        raise SystemExit("Не встановлено пакет ollama. Виконайте: python -m pip install ollama")
    try:
        resp = ollama.chat(model=g["model"], messages=messages,
                           options={"temperature": g.get("temperature", 0), "num_ctx": g.get("num_ctx", 8192),
                                    "num_predict": g.get("max_tokens", 300)})
    except Exception as e:  # ConnectionError, ResponseError (модель не завантажена) тощо
        raise SystemExit(f"Ollama недоступна або модель «{g['model']}» не завантажена: {e}\n"
                         f"Перевірте, що Ollama запущена, і виконайте: ollama pull {g['model']}")
    return resp.message.content
