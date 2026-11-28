"""Evaluate PaddleOCR-VL-1.6 (local GPU) on the real photos in data/docs. Result (28 Nov 2026): rejected, see README.

Run with the separate GPU venv:
    backend/.venv-vl/Scripts/python.exe backend/tests/paddle_vl_eval.py
Prints raw text per document, speed, peak VRAM, and a score against the ground-truth JSON.
"""
from __future__ import annotations

import json
import re
import sys
import time
from difflib import SequenceMatcher
from pathlib import Path

import torch
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor

ROOT = Path(__file__).resolve().parents[2]
DOCS = [("khata", ROOT / "data/docs/khata/khata_rahul_nov2026"), ("khata", ROOT / "data/docs/khata/khata_rahul_nov2026_page2"),
        ("bill", ROOT / "data/docs/bills/bill_shree_ganesh_handwritten"), ("bill", ROOT / "data/docs/bills/bill_om_sai_dairy"),
        ("bill", ROOT / "data/docs/bills/bill_jai_bhavani_traders")]
MODEL = "PaddlePaddle/PaddleOCR-VL-1.6"
DEV = str.maketrans("०१२३४५६७८९", "0123456789")


def load():
    t = time.time()
    proc = AutoProcessor.from_pretrained(MODEL)
    model = AutoModelForImageTextToText.from_pretrained(MODEL, dtype=torch.bfloat16).to("cuda").eval()
    print(f"loaded in {time.time() - t:.1f}s, VRAM {torch.cuda.memory_allocated() / 2**30:.2f} GB")
    return proc, model


def ocr(proc, model, path: Path, task: str = "OCR:", max_pixels: int = 1280 * 28 * 28) -> tuple[str, float]:
    image = Image.open(path).convert("RGB")
    msgs = [{"role": "user", "content": [{"type": "image", "image": image}, {"type": "text", "text": task}]}]
    inputs = proc.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True, return_dict=True, return_tensors="pt").to(model.device)
    torch.cuda.synchronize(); t = time.time()
    with torch.inference_mode():
        out = model.generate(**inputs, max_new_tokens=1024, do_sample=False)
    torch.cuda.synchronize()
    return proc.decode(out[0][inputs["input_ids"].shape[-1]:-1]), time.time() - t


def score_khata(text: str, gt: dict) -> dict:
    t = text.translate(DEV)
    nums = {int(x.replace(",", "")) for x in re.findall(r"\d{1,2},\d{3}|\d{3,5}", t)}
    amounts = [e["amount"] for e in gt["entries"]]
    names = []
    for e in gt["entries"]:
        best = max((SequenceMatcher(None, e["name_devanagari"], ln.strip()).ratio() for ln in re.split(r"[\n|]|\s{2,}", text) if ln.strip()), default=0)
        names.append((e["name_devanagari"], round(best, 2)))
    return {"amounts_found": f"{sum(a in nums for a in amounts)}/{len(amounts)}", "balance_found": gt["balance_written"] in nums,
            "names_exact_or_close(>=0.8)": f"{sum(s >= 0.8 for _, s in names)}/{len(names)}", "names": names}


def score_bill(text: str, gt: dict) -> dict:
    nums = {int(x.replace(",", "")) for x in re.findall(r"\d{1,2},\d{3}|\d{2,5}", text)}
    lines = [i["amount"] for i in gt["items"]]
    return {"supplier_ok": gt["supplier"].split()[0].lower() in text.lower(), "line_amounts_found": f"{sum(a in nums for a in lines)}/{len(lines)}", "total_found": gt["amount"] in nums}


if __name__ == "__main__":
    if not torch.cuda.is_available():
        sys.exit("CUDA not available in this venv")
    proc, model = load()
    for kind, base in DOCS:
        gt = json.loads(base.with_suffix(".json").read_text(encoding="utf-8"))
        for task in ("OCR:",):
            torch.cuda.reset_peak_memory_stats()
            text, secs = ocr(proc, model, base.with_suffix(".jpg"), task, 2048 * 28 * 28 if task == "Spotting:" else 1280 * 28 * 28)
            sc = score_khata(text, gt) if kind == "khata" else score_bill(text, gt)
            print(f"\n===== {kind} · {task} · {secs:.1f}s · peak VRAM {torch.cuda.max_memory_allocated() / 2**30:.2f} GB")
            print(text[:1500])
            print("SCORE:", json.dumps(sc, ensure_ascii=False))
