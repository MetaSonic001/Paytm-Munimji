"""Start the Munimji backend (API + MCP + embedded Postgres) on port 8000.

    python app.py

Works with any Python: if it isn't the project's .venv, it re-launches itself with .venv's Python.
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VENV_PY = HERE / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

if __name__ == "__main__":
    os.chdir(HERE)
    os.environ["PYTHONPATH"] = str(HERE)
    os.environ["PYTHONIOENCODING"] = "utf-8"
    if VENV_PY.exists() and Path(sys.prefix).resolve() != (HERE / ".venv").resolve():
        sys.exit(subprocess.call([str(VENV_PY), str(Path(__file__).resolve()), *sys.argv[1:]]))
    if not VENV_PY.exists():
        print("No backend/.venv found. Create it first:  python -m venv .venv  then  .venv\\Scripts\\pip install -r requirements.txt")

    sys.path.insert(0, str(HERE))
    import uvicorn
    from app import config  # the app/ package (packages take precedence over this file)

    print("\n  Munimji backend starting (loading models, about 20 s)...", flush=True)
    # host 0.0.0.0 = listen on every network interface, so both this laptop (localhost) and phones on the
    # Wi-Fi (the LAN IP) can connect. The addresses to actually open are printed under READY.
    # log_level "warning" hides uvicorn's startup lines and per-request logs; errors still show.
    port = int(os.environ.setdefault("PORT", "8000"))
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, log_level="warning")
