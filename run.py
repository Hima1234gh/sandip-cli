"""Loads .env, then starts app.py. The 'erp' command runs this file."""

import os
import runpy
from pathlib import Path

from configure import read_env

values = read_env()
os.environ.update(values)
if values.get("SOLVER") != "gemini":
    os.environ.pop("GEMINI_API_KEY", None)

runpy.run_path(str(Path(__file__).with_name("app.py")), run_name="__main__")