"""python -m rag.embeddings — те саме, що `rag index`."""
import sys

from rag.cli import main

sys.exit(main(["index", *sys.argv[1:]]))
