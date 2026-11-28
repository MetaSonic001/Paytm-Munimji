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
            _lp = LiteParse(ocr_backend="ocria-nano", output_format="text", quiet=True)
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


# ---------- customer directory matching ----------
def customer_directory(merchant_id: str = "M_RAHUL") -> list[dict]:
    """Names the shop already knows from verified sources (UPI payer names on received payments; sandbox file).
    Deliberately NOT the current udhaar list: a misread name confirmed once must not become a 'known customer'."""
    out, seen = [], set()
    f = config.DATA / "customers" / f"{merchant_id}.json"
    rows = json.loads(f.read_text(encoding="utf-8"))["customers"] if f.exists() else []
    for r in rows:
        if r["name"] not in seen:
            seen.add(r["name"]); out.append(r)
    return out


def _sim(a: str, b: str) -> float:
    from difflib import SequenceMatcher
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def _name_score(eng: str, loc: str, c: dict) -> float:
    best = 0.0
    for x, y in ((eng, c["name"]), (loc, c.get("name_local") or "")):
        if not x or not y:
            continue
        px, py = x.split(), y.split()
        best = max(best, 0.4 * _sim(px[0], py[0]) + 0.6 * _sim(px[-1], py[-1]))   # surnames are written more carefully
    return best


def match_customer(eng: str, loc: str, directory: list[dict]) -> dict | None:
    """Best known customer for a handwritten name, only if clearly ahead of the runner-up. It is a suggestion:
    the merchant still sees and confirms names before any payment request is sent."""
    if not directory:
        return None
    sc = sorted(((_name_score(eng or "", loc or "", c), c) for c in directory), key=lambda t: -t[0])
    (s1, c1), s2 = sc[0], (sc[1][0] if len(sc) > 1 else 0)
    if s1 >= 0.6 and s1 - s2 >= 0.06:
        return {**c1, "score": round(s1, 2)}
    # first name written clearly and only one known customer has it (e.g. one Kavita): suggest, merchant confirms
    fe, fl = (eng.split() or [""])[0].lower(), (loc.split() or [""])[0]
    same = [c for c in directory if c["name"].split()[0].lower() == fe or (fl and (c.get("name_local") or "").split()[:1] == [fl])]
    return {**same[0], "score": round(s1, 2), "rule": "unique first name"} if len(same) == 1 and s1 >= 0.45 else None


def apply_directory(entries: list[dict]) -> None:
    d = customer_directory()
    for e in entries:
        m = match_customer(e.get("name", ""), e.get("name_local", ""), d)
        e["read_as"] = e.get("name")
        if m:
            e["name"], e["name_local"], e["name_matched"] = m["name"], m.get("name_local") or e.get("name_local"), True
        else:
            e["name_matched"] = False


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


VISION_PROMPT = ('Photo of a handwritten Hindi/Marathi udhaar (credit) notebook page of an Indian shop. Return compact JSON '
                 '{"rows":[["DD/MM or null","name as written (Devanagari)","English transliteration",amount_int,"g" or "p"]]} '
                 'one array per customer row. "p" = row is struck through (already paid), "g" = still owed. '
                 'Do not include total lines as rows; instead add "balance": the बाकी / total amount written on the page (int or null). '
                 'Digits may be Devanagari (१ २ ३ ...): convert them to normal numbers.')

BILL_VISION_PROMPT = ('Photo of a supplier bill/invoice (printed or handwritten) to an Indian shop. Return compact JSON '
                      '{"supplier":str,"bill_to":str|null,"invoice_no":str|null,"invoice_date":"YYYY-MM-DD"|null,'
                      '"due_date":"YYYY-MM-DD"|null,"items":[["item name",qty,rate,amount]],"tax":number|null (all GST/cess added),'
                      '"discount":number|null,"total":number|null (grand total),"gstin":str|null}. '
                      'Copy numbers exactly as written; null when a field is not on the bill.')
_VISION_VERSION = "v3"   # bump when prompts change, so cached readings are not reused


def _int_or_none(x):
    try:
        return int(float(str(x).replace(",", "").translate(DEV_DIGITS))) if x not in (None, "") else None
    except ValueError:
        return None


def _vision_khata(path: str) -> dict | None:
    """Second, independent reader: open-weight Qwen vision model on Groq. Rows come back compact to save tokens."""
    v = _vision(path, VISION_PROMPT)
    if not v:
        return v
    if "rows" in v:
        v["entries"] = [{"date": r[0], "name_local": r[1], "name": r[2], "amount": r[3], "type": "paid" if str(r[4]).lower().startswith("p") else "given"}
                        for r in v["rows"] if isinstance(r, list) and len(r) >= 5]
    return v


def _vision(path: str, prompt: str, timeout: float = 8.0) -> dict | None:
    """Groq free tier allows ~1,000 output tokens/min for the vision model (about 2 scans/min), so: identical photos are
    answered from a cache, and a short rate-limit wait is retried once instead of falling back to the weaker reader."""
    if not (config.has_groq() and config.GROQ_VISION_MODEL):
        return None
    import base64
    import hashlib
    import io
    from PIL import Image
    raw = Path(path).read_bytes()
    key = hashlib.sha1(raw + prompt.encode() + _VISION_VERSION.encode()).hexdigest()[:20]
    cache = config.STATIC / "ocr_cache" / f"{key}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    im = Image.open(io.BytesIO(raw)); im.thumbnail((1400, 1400))
    buf = io.BytesIO(); im.convert("RGB").save(buf, "JPEG", quality=88)
    url = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    msgs = [{"role": "user", "content": [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": url}}]}]
    for attempt in (1, 2):
        try:
            r = llm.client().with_options(timeout=timeout, max_retries=0).chat.completions.create(
                model=config.GROQ_VISION_MODEL, temperature=0.1, max_tokens=1500, response_format={"type": "json_object"}, messages=msgs)
            break
        except Exception as e:   # groq.RateLimitError carries a retry-after header
            hdr = getattr(getattr(e, "response", None), "headers", {}) or {}
            wait = float(hdr.get("retry-after") or 0)
            if attempt == 1 and getattr(e, "status_code", None) == 429 and 0 < wait <= 25:
                time.sleep(wait + 0.5)
                continue
            raise
    out = json.loads(r.choices[0].message.content)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def _num(x) -> float:
    try:
        return float(str(x).replace(",", "")) if x not in (None, "") else 0.0
    except ValueError:
        return 0.0


def _bill_from_vision(v: dict, ocr_text: str) -> dict:
    """Deterministic checks on the vision reading: qty x rate per line, lines add up to the total, total also seen by OCR."""
    items = [i if isinstance(i, dict) else {"name": i[0], "qty": i[1], "rate": i[2], "amount": i[3]}
             for i in (v.get("items") or []) if isinstance(i, dict) or (isinstance(i, list) and len(i) >= 4)]
    bad = [i.get("name") for i in items if i.get("qty") and i.get("rate") and abs(_num(i["qty"]) * _num(i["rate"]) - _num(i.get("amount"))) > 1]
    items_sum = round(sum(_num(i.get("amount")) for i in items))
    total = round(_num(v.get("total"))) if v.get("total") not in (None, "") else items_sum
    ocr_nums = {round(float(x)) for x in llm.numbers_in(ocr_text.translate(DEV_DIGITS).replace(".", ","))}
    tax, disc = round(_num(v.get("tax"))), round(_num(v.get("discount")))
    expected = items_sum + tax - disc                     # printed GST bills: lines + tax - discount = grand total
    checks = {"lines_ok": not bad, "bad_lines": bad, "items_sum": items_sum, "tax": tax, "discount": disc,
              "sum_matches_total": bool(items) and abs(expected - total) <= max(2, total * 0.002), "ocr_saw_total": total in ocr_nums}
    ok = checks["lines_ok"] and (checks["sum_matches_total"] or checks["ocr_saw_total"])
    return {"supplier": (v.get("supplier") or "").strip(), "bill_to": v.get("bill_to"), "invoice_no": v.get("invoice_no"),
            "invoice_date": v.get("invoice_date"), "due_date": v.get("due_date"), "amount": total, "gstin": v.get("gstin"),
            "items": items, "checks": checks, "confidence": 0.95 if ok else 0.6, "needs_review": not ok}


def _assume_due(data: dict) -> None:
    """Handwritten bills often carry no due date: assume the usual 5-day supplier credit and ask the merchant to confirm."""
    from datetime import timedelta
    if data.get("due_date"):
        data["due_date_assumed"] = False
        return
    try:
        base = date.fromisoformat(str(data.get("invoice_date"))[:10])
    except ValueError:
        base = config.DEMO_TODAY
    data["due_date"], data["due_date_assumed"] = str(max(base, config.DEMO_TODAY) + timedelta(days=5)), True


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
        name = e.get("name") or TRANSLIT.get(loc) or loc
        d = e.get("date") or ""
        m = re.match(r"(\d{1,2})\s*/\s*(\d{1,2})", d)
        iso = f"{year}-{int(m.group(2)):02d}-{int(m.group(1)):02d}" if m else str(config.DEMO_TODAY)
        agree = amt in nums
        out.append({"date": iso, "name": name, "name_local": loc, "amount": amt, "type": e.get("type", "given"),
                    "confidence": 0.95 if agree else 0.7, "readers_agree": agree})
    return {"entries": out, "page_total": None}


CONFUSABLE = {"9": "1", "1": "97", "7": "1", "6": "0", "0": "6", "3": "8", "8": "3", "2": "7", "5": "6"}   # handwriting / Devanagari look-alikes (१ looks like 9)


def balance_check(entries: list[dict], written: int | None) -> dict | None:
    """Use the balance the merchant wrote on the page as a checksum. If the open rows don't add up to it, try single-digit
    look-alike fixes; apply only if exactly one fix makes the page add up, and flag that row for the merchant."""
    if not written:
        return None
    open_rows = [e for e in entries if e.get("type") != "paid"]
    total = sum(int(e["amount"]) for e in open_rows)
    if total == written:
        return {"written": written, "rows_total": total, "ok": True}
    fixes = []
    for e in open_rows:
        s = str(int(e["amount"]))
        for i, ch in enumerate(s):
            for alt in CONFUSABLE.get(ch, ""):
                cand = int(s[:i] + alt + s[i + 1:])
                if cand > 0 and total - int(e["amount"]) + cand == written:
                    fixes.append((e, cand))
    if len(fixes) == 1:
        e, cand = fixes[0]
        e["read_amount"], e["amount"], e["needs_review"] = e["amount"], cand, True
        e["note"] = f"Read as {e['read_amount']:,}; changed to {cand:,} so the page adds up to the balance you wrote ({written:,}). Please check."
        return {"written": written, "rows_total": written, "ok": True, "corrected": {"name": e["name"], "from": e["read_amount"], "to": cand}}
    return {"written": written, "rows_total": total, "ok": False}


def extract(path: str, kind: str, engine: str | None = None) -> dict:
    text, eng, ocr_ms = read_text(path, engine)
    t = time.time()
    method = "regex"
    if kind == "khata":
        try:
            v = _vision_khata(path)
            if v and v.get("entries"):
                data = _reconcile(v, text)
                apply_directory(data["entries"])
                for e in data["entries"]:
                    e["needs_review"] = not e["readers_agree"]
                data["balance_check"] = balance_check(data["entries"], _int_or_none(v.get("balance")))
                data["open_total"] = sum(e["amount"] for e in data["entries"] if e["type"] == "given")
                return {"kind": kind, "engine": f"{eng}+{config.GROQ_VISION_MODEL.split('/')[-1]}", "ocr_ms": ocr_ms,
                        "structure_ms": int((time.time() - t) * 1000), "method": "two-reader", "ocr_text": text, "data": data}
        except Exception as ex:
            print("vision reader failed:", ex)
    if kind == "bill":
        try:
            v = _vision(path, BILL_VISION_PROMPT)
            if v and (v.get("total") or v.get("items")):
                data = _bill_from_vision(v, text)
                _assume_due(data)
                return {"kind": kind, "engine": f"{eng}+{config.GROQ_VISION_MODEL.split('/')[-1]}", "ocr_ms": ocr_ms,
                        "structure_ms": int((time.time() - t) * 1000), "method": "two-reader", "ocr_text": text, "data": data}
        except Exception as ex:
            print("bill vision reader failed:", ex)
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
        apply_directory(ents)
        data["open_total"] = sum(e["amount"] for e in ents if e["type"] == "given")
    else:
        _assume_due(data)
    return {"kind": kind, "engine": eng, "ocr_ms": ocr_ms, "structure_ms": int((time.time() - t) * 1000),
            "method": method, "ocr_text": text, "data": data}


def score_khata(pred: dict, gt_path: Path) -> dict:
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    g = {e["amount"] for e in gt["entries"] if e["type"] == "given"}
    p = {e["amount"] for e in pred["entries"] if e.get("type") == "given"}
    return {"amount_recall": round(len(g & p) / max(len(g), 1), 2), "expected": len(g), "found": len(p)}
