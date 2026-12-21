"""Обгортка над sentence-transformers: одна модель для чанків і запитів."""
_MODELS = {}


def get_model(cfg: dict):
    """Завантажує модель один раз (ваги кешуються Hugging Face у профілі користувача)."""
    emb = cfg["embeddings"]
    key = (emb["model"], emb.get("device", "cpu"))
    if key not in _MODELS:
        from sentence_transformers import SentenceTransformer
        _MODELS[key] = SentenceTransformer(emb["model"], device=emb.get("device", "cpu"))
    return _MODELS[key]


def encode(cfg: dict, texts, *, is_query: bool = False, show_progress: bool = False):
    """Кодує тексти у матрицю векторів; для запитів застосовується query_prefix, для чанків — doc_prefix."""
    emb = cfg["embeddings"]
    prefix = emb.get("query_prefix" if is_query else "doc_prefix") or ""
    return get_model(cfg).encode(
        [prefix + t for t in texts],
        batch_size=emb.get("batch_size", 32),
        normalize_embeddings=emb.get("normalize", True),
        show_progress_bar=show_progress,
        convert_to_numpy=True,
    )
