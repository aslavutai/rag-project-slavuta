"""python -m rag <група> <стадія> — те саме, що команда `rag` (працює без встановлення, з PYTHONPATH=src)."""
import sys

from rag.cli import main

sys.exit(main())
