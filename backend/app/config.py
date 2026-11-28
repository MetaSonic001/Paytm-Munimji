from __future__ import annotations

import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
DATA = ROOT / "data"
STATIC = BACKEND / "static"
load_dotenv(ROOT / ".env")

# Quiet, offline-friendly model loading: if Chronos-2 is already downloaded, don't phone Hugging Face on every start
# (faster, no noisy HTTP logs, works without internet). Delete the cache or set HF_HUB_OFFLINE=0 to re-download.
if (Path.home() / ".cache" / "huggingface" / "hub" / "models--amazon--chronos-2").exists():
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
os.environ.setdefault("TQDM_DISABLE", "1")   # hides the "Loading weights" progress bar
os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")
import logging as _logging
for _n in ("httpx", "huggingface_hub", "pgserver", "mcp"):
    _logging.getLogger(_n).setLevel(_logging.WARNING)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
GROQ_FAST_MODEL = os.getenv("GROQ_FAST_MODEL", "openai/gpt-oss-20b")
GROQ_STT_MODEL = os.getenv("GROQ_STT_MODEL", "whisper-large-v3-turbo")
GROQ_VISION_MODEL = os.getenv("GROQ_VISION_MODEL", "")

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()   # empty -> embedded pgserver
PGDATA = Path(os.getenv("PGDATA_DIR", str(ROOT / ".pgdata")))

PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "").strip()   # backend as seen by phones; empty -> auto-detect
WEB_BASE_URL = os.getenv("WEB_BASE_URL", "").strip()         # pay page host; empty -> auto-detect


def lan_ip() -> str:
    """The laptop's address on the current Wi-Fi/hotspot (re-checked each call, so switching networks just works)."""
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))   # no packet is sent; this only picks the outgoing interface
            return s.getsockname()[0]
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return "127.0.0.1"


def web_base_url() -> str:
    return WEB_BASE_URL or f"http://{lan_ip()}:3000"


def public_base_url() -> str:
    return PUBLIC_BASE_URL or f"http://{lan_ip()}:8000"
MCP_TOKEN = os.getenv("MCP_TOKEN", "munimji-demo-token")
PORT = int(os.getenv("PORT", "8000"))   # the agent calls its own MCP server on this port

DEMO_MERCHANT = "M_RAHUL"
DEMO_TODAY = date.fromisoformat(os.getenv("DEMO_TODAY", "2026-11-28"))
OCR_ENGINE = os.getenv("OCR_ENGINE", "ocria")   # ocria | paddle | groq

STATIC.mkdir(parents=True, exist_ok=True)
(STATIC / "tts").mkdir(exist_ok=True)
(STATIC / "uploads").mkdir(exist_ok=True)


def has_groq() -> bool:
    return bool(GROQ_API_KEY)
