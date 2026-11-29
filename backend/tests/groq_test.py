"""Tests the Groq-powered paths: OCR structuring, agent over MCP, voice (Whisper -> pivot -> Edge TTS)."""
import json
import sys
import time
from pathlib import Path

import httpx

B = "http://localhost:8000"
c = httpx.Client(base_url=B, timeout=180)
VOICE = Path(__file__).resolve().parents[2] / "data" / "voice"


def main():
    c.post("/api/demo/reset?mode=blank")
    c.post("/api/onboard", json={"lang": "hi", "consent_aa": True})
    b = c.post("/api/scan/sample", json={"kind": "bill", "name": "bill_shree_ganesh_handwritten"}).json()
    print("BILL", b["method"], b["ocr_ms"], b["structure_ms"], b["data"])
    c.post("/api/scan/confirm", json={"kind": "bill", "data": b["data"]})
    for p in (1,):
        k = c.post("/api/scan/sample", json={"kind": "khata", "name": "khata_rahul_nov2026"}).json()
        print(f"KHATA{p}", k["method"], k["ocr_ms"], k["structure_ms"], [(e["name"], e["amount"], e["type"]) for e in k["data"]["entries"]])
        c.post("/api/scan/confirm", json={"kind": "khata", "data": k["data"]})
    print("UDHAAR open_total", c.get("/api/udhaar").json()["open_total"], "(truth 8,500)")
    for q in ["Thursday ko kitna kam padega aur kyun?", "Agar main chhota loan lun to kitna byaaj lagega?"]:
        t = time.time(); r = c.post("/api/ask", json={"text": q, "lang": "hi"}).json()
        print("\nASK", q, f"{int((time.time()-t)*1000)}ms", r.get("timings"), r.get("tools"))
        print("  EN:", r.get("reply_en")); print("  HI:", r.get("reply"))
    for f in sorted(VOICE.glob("*.mp3")):
        t = time.time()
        r = c.post("/api/voice", files={"file": (f.name, f.read_bytes(), "audio/mpeg")}, data={"lang": "hi"})
        if r.status_code != 200:
            print("\nVOICE", f.name, "ERROR", r.status_code, r.text[:300]); continue
        r = r.json()
        print("\nVOICE", f.name, f"{int((time.time()-t)*1000)}ms", r["timings"], r.get("route"), r["tools"])
        print("  heard:", r["transcript"], "| lang:", r["lang"]); print("  EN:", r.get("english") or r.get("reply_en")); print("  reply:", r["reply"])


if __name__ == "__main__":
    main()
