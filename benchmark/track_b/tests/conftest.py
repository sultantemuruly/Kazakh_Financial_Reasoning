import sys
from pathlib import Path

# track_b modules import each other flat (as when run with `python track_b/generate.py`).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
