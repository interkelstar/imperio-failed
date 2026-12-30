"""Piper child entry for the original parallel.render command line."""
from pathlib import Path
import sys


if __name__ == '__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from check import emit
    emit()
