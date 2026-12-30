# Vercel entrypoint: every request is rewritten here (see vercel.json) and served by the FastAPI `app`.
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # make the `app` package importable

from app.main import app  # noqa: E402,F401
