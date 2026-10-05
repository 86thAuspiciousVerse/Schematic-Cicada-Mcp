"""Compatibility entry point for the generic MinerU precise API script.

Old hard-coded modes are replaced by explicit submit/poll/fetch inputs.
"""
import runpy
from pathlib import Path

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().parents[1] / "tooling/mineru/convert.py"),
                  run_name="__main__")
