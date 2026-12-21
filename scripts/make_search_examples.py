# -*- coding: utf-8 -*-
"""Зберігає top-3 результати пошуку для кількох запитів у reports/lab-3/artifacts/search_examples.json (для звіту).

Запуск: PYTHONPATH=src python scripts/make_search_examples.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rag.config import load_config  # noqa: E402
from rag.retrieval.dense import search  # noqa: E402

QUERIES = ["what is an atom?", "why is the sky blue?", "what is a volcano?", "how do plants make food from sunlight?",
           "what causes tides?"]
cfg = load_config()
out = {q: [{k: h[k] for k in ("chunk_id", "title", "score")} | {"snippet": " ".join(h["text"].split())[:110]}
           for h in search(cfg, q, 3)] for q in QUERIES}
p = ROOT / "reports" / "lab-3" / "artifacts" / "search_examples.json"
p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("записано", p)
