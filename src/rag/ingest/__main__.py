"""python -m rag.ingest <стадія> — те саме, що `rag ingest <стадія>`."""
import sys

from rag.cli import main

sys.exit(main(["ingest", *sys.argv[1:]]))
