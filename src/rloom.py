"""Runs the `rloom` command from a plugin folder, where nothing was installed with pip."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from research_loom.cli import run  # noqa: E402

if __name__ == '__main__':
    run()
