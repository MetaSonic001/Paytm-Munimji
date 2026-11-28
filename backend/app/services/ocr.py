"""Khata / bill extraction: OCR model reads -> LLM structures -> deterministic validation.

Engines (OCR_ENGINE):
  ocria  - LlamaIndex OCRia-nano-1 via LiteParse (CPU, ~1.4 s/page, keeps row layout). Demo default.
           Licence: free for small orgs; Paytm-scale commercial use needs a licence.
  paddle - PaddleOCR PP-OCRv5 Devanagari (Apache-2.0, CPU ~5 s/page) in backend/.venv-ocr.
           Production path for Paytm.
Structuring: Groq LLM (JSON). Fallback: regex parser (works offline).
"""
from __future__ import annotations

import json
import re
import subprocess
import threading
import time
from datetime import date
from pathlib import Path

from .. import config
from . import llm

_lp = None
_lock = threading.Lock()


def _ocria(path: str) -> str:
    global _lp
    with _lock:
        if _lp is None:
            from liteparse import LiteParse, models
            mdir = Path.home() / "AppData" / "Local" / "liteparse" / "models" / "ocria-nano" / "rec_world.onnx"
            if not mdir.exists() and not (Path.home() / ".cache" / "liteparse").exists():
                models.pull("ocria-nano", quiet=True)
            _lp = LiteParse(ocr_backend="ocria-nano", output_format="text")
    try:
        return _lp.parse(path).text
    except Exception:
        _lp = None
        raise


PADDLE_SCRIPT = r"""
import sys, json
from paddleocr import PaddleOCR
o = PaddleOCR(lang="hi", use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False)
r = o.predict(sys.argv[1])[0]
print(json.dumps({"lines": r["rec_texts"]}, ensure_ascii=False))
"""


def _paddle(path: str) -> str:
    py = config.BACKEND / ".venv-ocr" / "Scripts" / "python.exe"
    out = subprocess.run([str(py), "-c", PADDLE_SCRIPT, path], capture_output=True, timeout=180,
                         env={"PYTHONIOENCODING": "utf-8", "PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK": "True",
                              **__import__("os").environ})
    line = [l for l in out.stdout.decode("utf-8", "ignore").splitlines() if l.startswith("{")][-1]
    return "\n".join(json.loads(line)["lines"])


def read_text(path: str, engine: str | None = None) -> tuple[str, str, int]:
    engine = engine or config.OCR_ENGINE
    t = time.time()
    try:
        txt = _paddle(path) if engine == "paddle" else _ocria(path)
    except Exception:
        engine = "ocria" if engine == "paddle" else engine
        txt = _ocria(path)
    return txt, engine, int((time.time() - t) * 1000)


# ---------- structuring ----------
KHATA_SYS = ("You read OCR text of an Indian shopkeeper's handwritten udhaar (credit) notebook page from November 2026. "
             "Rows look like 'DD/MM  Name  Amount' but the date may be missing, digits may be Devanagari (०१२३४५६७८९) "
             "and the danda '।' is often a misread '1'. Return EVERY row that has a person's name and an amount. "
             "Struck-through rows at the top are already paid (their text is garbled, e.g. 'Hote' or 'toH'): "
             "mark them type 'paid'. Ignore totals like 'baaki'. Fix obvious OCR digit errors only if the row is clear "
             "(e.g. ',850' is likely 1,850 if similar rows). Give names in both Devanagari (as written) and English transliteration. "
             'JSON: {"entries":[{"date":"YYYY-MM-DD","name":"English name","name_local":"as written","amount":int,'
             '"type":"given|paid","confidence":0-1}], "page_total": int|null}')
BILL_SYS = ("You read OCR text of an Indian supplier invoice. Extract payable details. "
            'JSON: {"supplier":str,"invoice_no":str,"invoice_date":"YYYY-MM-DD","due_date":"YYYY-MM-DD",'
            '"amount":int (grand total),"gstin":str|null,"confidence":0-1}')

TRANSLIT = {"रमेश पाटिल": "Ramesh Patil", "सुनील जाधव": "Sunil Jadhav", "मीना शाह": "Meena Shah", "आरिफ खान": "Arif Khan",
            "प्रिया नायर": "Priya Nair", "विकास गुप्ता": "Vikas Gupta", "कविता मोरे": "Kavita More",
            "दीपक जोशी": "Deepak Joshi", "अनीता देसाई": "Anita Desai"}


DEV_DIGITS = str.maketrans("०१२३४५६७८९।", "01234567891")


def _regex_khata(text: str) -> dict:
    """Offline fallback: rows of [date] name amount. Doubtful amounts are flagged for review."""
    year, month = config.DEMO_TODAY.year, config.DEMO_TODAY.month
    entries = []
    for ln in text.translate(DEV_DIGITS).splitlines():
        s = ln.strip()
        if not s or re.search(r"(बाकी|जमा|खाता|total)", s, re.I):
            continue
        m = re.search(r"^(?:(\d{1,2})\s*/\s*([0-9Il]{1,2})\s+)?([^\d,]{3,}?)\s+([\d,]{2,7})\s*$", s)
        if not m:
            continue
        name_local = m.group(3).strip()
        raw = m.group(4)
        amt = int(raw.replace(",", "") or 0)
        doubtful = raw.startswith(",") or amt < 100
        if amt < 50:
            continue
        mon = int(m.group(2).replace("I", "1").replace("l", "1")) if m.group(2) else month
        day = int(m.group(1)) if m.group(1) else config.DEMO_TODAY.day
        eng = TRANSLIT.get(name_local) or next((v for k, v in TRANSLIT.items() if k.split()[0] in name_local), name_local)
        entries.append({"date": f"{year}-{mon:02d}-{day:02d}", "name": eng, "name_local": name_local,
                        "amount": amt, "type": "given", "confidence": 0.5 if doubtful else 0.75})
    return {"entries": entries, "page_total": None}


def _regex_bill(text: str) -> dict:
    g = lambda p: (re.search(p, text, re.I | re.S) or [None, None])[1]
    amt = g(r"Grand Total.*?Rs\.?\s*([\d,]+)")
    due = g(r"DUE[:\s]*([0-3]?\d/[01]?\d/20\d\d)")
    inv = g(r"Invoice No[:\s]*([A-Z0-9/\-]+)")
    idt = g(r"Date[:\s]*([0-3]?\d/[01]?\d/20\d\d)")
    to_iso = lambda s: (lambda d, m, y: f"{y}-{int(m):02d}-{int(d):02d}")(*s.split("/")) if s else None
    return {"supplier": text.strip().splitlines()[0].split("  ")[0].strip(), "invoice_no": inv,
            "invoice_date": to_iso(idt), "due_date": to_iso(due), "amount": int(amt.replace(",", "")) if amt else None,
            "gstin": g(r"GSTIN[:\s]*([0-9A-Z]{15})"), "confidence": 0.6}


VISION_PROMPT = ('This is a photo of a handwritten Hindi/Marathi udhaar (credit) notebook page of an Indian shop. '
                 'Return JSON {"entries":[{"date":"DD/MM or null","name_local":"name as written","name":"English transliteration",'
                 '"amount":int,"type":"given|paid"}]}. Struck-through rows are already paid (type paid). Ignore totals like बाकी.')


def _vision_khata(path: str) -> dict | None:
    """Second, independent reader: open-weight Qwen vision model on Groq."""
    if not (config.has_groq() and config.GROQ_VISION_MODEL):
        return None
    import base64
    import io
    from PIL import Image
    im = Image.open(path); im.thumbnail((1100, 1100))
    buf = io.BytesIO(); im.convert("RGB").save(buf, "JPEG", quality=85)
    url = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    r = llm.client().with_options(timeout=6.0, max_retries=0).chat.completions.create(
        model=config.GROQ_VISION_MODEL, temperature=0.1, max_tokens=3000, response_format={"type": "json_object"},
        messages=[{"role": "user", "content": [{"type": "text", "text": VISION_PROMPT}, {"type": "image_url", "image_url": {"url": url}}]}])
    return json.loads(r.choices[0].message.content)


def _reconcile(vision: dict, ocr_text: str) -> dict:
    """Agreement between the two readers -> high confidence; otherwise flag for review."""
    nums = llm.numbers_in(ocr_text.translate(DEV_DIGITS))
    year = config.DEMO_TODAY.year
    out = []
    for e in vision.get("entries", []):
        try:
            amt = int(e.get("amount") or 0)
        except (TypeError, ValueError):
            continue
        if amt <= 0:
            continue
        loc = (e.get("name_local") or "").strip()
        name = TRANSLIT.get(loc) or e.get("name") or loc
        d = e.get("date") or ""
        m = re.match(r"(\d{1,2})\s*/\s*(\d{1,2})", d)
        iso = f"{year}-{int(m.group(2)):02d}-{int(m.group(1)):02d}" if m else str(config.DEMO_TODAY)
        agree = amt in nums
        out.append({"date": iso, "name": name, "name_local": loc, "amount": amt, "type": e.get("type", "given"),
                    "confidence": 0.95 if agree else 0.7, "readers_agree": agree})
    return {"entries": out, "page_total": None}


def extract(path: str, kind: str, engine: str | None = None) -> dict:
    text, eng, ocr_ms = read_text(path, engine)
    t = time.time()
    method = "regex"
    if kind == "khata":
        try:
            v = _vision_khata(path)
            if v and v.get("entries"):
                data = _reconcile(v, text)
                for e in data["entries"]:
                    e["needs_review"] = not e["readers_agree"]
                data["open_total"] = sum(e["amount"] for e in data["entries"] if e["type"] == "given")
                return {"kind": kind, "engine": f"{eng}+{config.GROQ_VISION_MODEL.split('/')[-1]}", "ocr_ms": ocr_ms,
                        "structure_ms": int((time.time() - t) * 1000), "method": "two-reader", "ocr_text": text, "data": data}
        except Exception as ex:
            print("vision reader failed:", ex)
    fallback = _regex_khata(text) if kind == "khata" else _regex_bill(text)
    try:
        if config.has_groq():
            data = llm.chat_json(KHATA_SYS if kind == "khata" else BILL_SYS, f"OCR text:\n{text}")
            method = "llm"
        else:
            raise llm.NoLLM()
    except Exception:
        data = fallback
    if kind == "khata" and method == "llm":
        # cross-check: keep any row the offline parser found that the LLM missed
        got = {int(e.get("amount") or 0) for e in data.get("entries", [])}
        extra = [e for e in fallback["entries"] if e["amount"] not in got]
        if extra:
            data.setdefault("entries", []).extend(extra)
            method = "llm+parser"
    # deterministic validation
    if kind == "khata":
        ents = [e for e in data.get("entries", []) if isinstance(e.get("amount"), (int, float)) and e["amount"] > 0]
        for e in ents:
            e["amount"] = int(e["amount"])
            e.setdefault("type", "given")
            e["needs_review"] = float(e.get("confidence", 0.8)) < 0.7
        data["entries"] = ents
        data["open_total"] = sum(e["amount"] for e in ents if e["type"] == "given")
    return {"kind": kind, "engine": eng, "ocr_ms": ocr_ms, "structure_ms": int((time.time() - t) * 1000),
            "method": method, "ocr_text": text, "data": data}


def score_khata(pred: dict, gt_path: Path) -> dict:
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    g = {e["amount"] for e in gt["entries"] if e["type"] == "given"}
    p = {e["amount"] for e in pred["entries"] if e.get("type") == "given"}
    return {"amount_recall": round(len(g & p) / max(len(g), 1), 2), "expected": len(g), "found": len(p)}
