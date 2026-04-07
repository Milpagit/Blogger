#!/usr/bin/env python
"""
Startup script for Windows — fixes venv path inheritance under uvicorn --reload.
Run with:  python run.py
"""
import sys
import os
from pathlib import Path

# Ensure this venv's site-packages are on sys.path for spawned subprocesses
venv_site = Path(__file__).parent / ".venv" / "Lib" / "site-packages"
if venv_site.exists() and str(venv_site) not in sys.path:
    sys.path.insert(0, str(venv_site))

# Set PYTHONPATH so spawned subprocesses inherit the venv
current_pythonpath = os.environ.get("PYTHONPATH", "")
paths_to_add = [str(venv_site), str(Path(__file__).parent)]
os.environ["PYTHONPATH"] = os.pathsep.join(paths_to_add + ([current_pythonpath] if current_pythonpath else []))

import uvicorn

if __name__ == "__main__":
    # reload=False avoids Windows multiprocessing/spawn venv inheritance issues
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
    )
