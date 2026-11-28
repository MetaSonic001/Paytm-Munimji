"""Render realistic demo documents for Rahul General Stores (Borivali West).

- 2 handwritten udhaar khata pages (Devanagari + digits, Kalam handwriting font)
- 2 printed supplier invoices (GST-style)
Rendered as HTML -> headless Edge/Chrome screenshot -> Pillow "phone photo" effects.
Each image gets a ground-truth JSON next to it for OCR scoring.

Run: python -m data_gen.documents
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

from .calendar import DATA

FONTS = Path(__file__).parent / "fonts"
OUT_K = DATA / "docs" / "khata"
OUT_B = DATA / "docs" / "bills"

BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]

# Rahul's open udhaar (sum = 14,200) -- also seeded into the DB
UDHAAR = [
    ("12/11", "रमेश पाटिल", "Ramesh Patil", 2400), ("14/11", "सुनील जाधव", "Sunil Jadhav", 1850),
    ("15/11", "मीना शाह", "Meena Shah", 1200), ("16/11", "आरिफ खान", "Arif Khan", 2100),
    ("18/11", "प्रिया नायर", "Priya Nair", 950), ("19/11", "विकास गुप्ता", "Vikas Gupta", 1600),
    ("21/11", "कविता मोरे", "Kavita More", 1300), ("22/11", "दीपक जोशी", "Deepak Joshi", 1500),
    ("24/11", "अनीता देसाई", "Anita Desai", 1300),
]
PAID = [("08/11", "संजय कदम", "Sanjay Kadam", 800), ("10/11", "रेखा पवार", "Rekha Pawar", 1150)]


def browser() -> str:
    for b in BROWSERS:
        if Path(b).exists():
            return b
    raise RuntimeError("Edge/Chrome not found for rendering")


def screenshot(html: str, out_png: Path, w: int, h: int):
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "page.html"
        for f in FONTS.glob("*.ttf"):
            shutil.copy(f, Path(td) / f.name)
        p.write_text(html, encoding="utf-8")
        subprocess.run([browser(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        f"--window-size={w},{h}", f"--screenshot={out_png}", p.as_uri()],
                       check=True, capture_output=True, timeout=60)


def phone_photo(src: Path, dst: Path, angle: float, seed: int):
    rng = np.random.default_rng(seed)
    im = Image.open(src).convert("RGB")
    W, H = im.size
    bg = Image.new("RGB", (int(W * 1.12), int(H * 1.1)), (92, 74, 58))  # wooden counter
    noise = (rng.normal(0, 10, (bg.size[1], bg.size[0], 1)) * np.ones(3)).astype(np.int16)
    bga = np.clip(np.asarray(bg, dtype=np.int16) + noise, 0, 255).astype(np.uint8)
    bg = Image.fromarray(bga)
    page = im.rotate(angle, expand=True, fillcolor=(92, 74, 58), resample=Image.BICUBIC)
    bg.paste(page, ((bg.size[0] - page.size[0]) // 2, (bg.size[1] - page.size[1]) // 2))
    # uneven lighting: vignette + warm cast
    yy, xx = np.mgrid[0:bg.size[1], 0:bg.size[0]]
    cx, cy = bg.size[0] * rng.uniform(0.35, 0.6), bg.size[1] * rng.uniform(0.3, 0.5)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / max(bg.size)
    light = (1.05 - 0.45 * d)[..., None]
    arr = np.clip(np.asarray(bg, dtype=np.float32) * light * np.array([1.03, 1.0, 0.94]), 0, 255)
    arr += rng.normal(0, 4, arr.shape)
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    out = ImageEnhance.Contrast(out).enhance(0.95)
    out.save(dst, quality=88)


KHATA_CSS = """
@font-face{font-family:Kalam;src:url(Kalam-Regular.ttf)}
@font-face{font-family:KalamB;src:url(Kalam-Bold.ttf)}
body{margin:0;background:#f3ecd7}
.page{width:900px;min-height:1200px;padding:40px 50px 40px 110px;box-sizing:border-box;position:relative;
 background:repeating-linear-gradient(#f3ecd7 0 47px,#9bb3d6 47px 48px);font-family:Kalam;color:#1b2a6b}
.page:before{content:'';position:absolute;left:88px;top:0;bottom:0;width:2px;background:#d9534f}
h1{font-family:KalamB;font-size:44px;margin:0 0 10px;line-height:48px;color:#14205a}
.row{display:flex;font-size:34px;line-height:48px;height:48px}
.d{width:120px}.n{flex:1}.a{width:160px;text-align:right}
.paid{text-decoration:line-through;color:#3d4a8a}
.note{font-size:28px;line-height:48px;color:#a02020}
.tot{font-family:KalamB;font-size:36px;line-height:48px;border-top:3px solid #1b2a6b;margin-top:6px}
"""


def khata_html(rows, paid, title, footer):
    def row(r, cls=""):
        tilt = np.random.uniform(-0.4, 0.4)
        return (f'<div class="row {cls}" style="transform:rotate({tilt:.2f}deg)"><span class="d">{r[0]}</span>'
                f'<span class="n">{r[1]}</span><span class="a">{r[3]:,}</span></div>').replace(",", ",")
    body = "".join(row(r, "paid") for r in paid) + "".join(row(r) for r in rows)
    return (f"<html><head><meta charset='utf-8'><style>{KHATA_CSS}</style></head><body><div class='page'>"
            f"<h1>{title}</h1>{body}<div class='tot'>{footer}</div>"
            f"<div class='note'>जमा = कटा हुआ</div></div></body></html>")


BILL_CSS = """
body{margin:0;background:#fff;font-family:Arial, sans-serif;color:#111}
.b{width:820px;padding:36px;box-sizing:border-box}
.h{display:flex;justify-content:space-between;border-bottom:2px solid #111;padding-bottom:10px}
.h h2{margin:0;font-size:28px}.s{font-size:15px;line-height:21px}
table{width:100%;border-collapse:collapse;margin-top:16px;font-size:16px}
td,th{border:1px solid #333;padding:6px 8px}th{background:#eee}
.r{text-align:right}.big{font-size:22px;font-weight:bold}
.due{margin-top:14px;font-size:18px;font-weight:bold;border:2px dashed #b00;padding:8px;color:#b00;display:inline-block}
"""


def bill_html(b):
    items = "".join(f"<tr><td>{i+1}</td><td>{it[0]}</td><td class='r'>{it[1]}</td><td class='r'>{it[2]:,.2f}</td>"
                    f"<td class='r'>{it[1]*it[2]:,.2f}</td></tr>" for i, it in enumerate(b["items"]))
    sub = sum(q * r for _, q, r in b["items"])
    gst = round(sub * b["gst_pct"] / 100, 2)
    total = round(sub + gst)
    b["amount"] = total
    return (f"<html><head><meta charset='utf-8'><style>{BILL_CSS}</style></head><body><div class='b'>"
            f"<div class='h'><div><h2>{b['supplier']}</h2><div class='s'>{b['address']}<br>GSTIN: {b['gstin']}<br>Ph: {b['phone']}</div></div>"
            f"<div class='s' style='text-align:right'><b>TAX INVOICE</b><br>Invoice No: {b['invoice_no']}<br>Date: {b['invoice_date_print']}<br>"
            f"Credit: {b['credit_days']} days</div></div>"
            f"<div class='s' style='margin-top:12px'><b>Bill To:</b> Rahul General Stores, Shop 4, Chandavarkar Rd, Borivali West, Mumbai 400092</div>"
            f"<table><tr><th>#</th><th>Item</th><th>Qty</th><th>Rate</th><th>Amount</th></tr>{items}"
            f"<tr><td colspan=4 class='r'>Sub total</td><td class='r'>{sub:,.2f}</td></tr>"
            f"<tr><td colspan=4 class='r'>GST {b['gst_pct']}%</td><td class='r'>{gst:,.2f}</td></tr>"
            f"<tr><td colspan=4 class='r big'>Grand Total</td><td class='r big'>Rs. {total:,.0f}</td></tr></table>"
            f"<div class='due'>PAYMENT DUE: {b['due_date_print']}</div></div></body></html>")


BILLS = [
    {"file": "bill_shree_ganesh_distributors", "supplier": "Shree Ganesh Distributors",
     "address": "Gala 12, Dahisar Check Naka, Mumbai 400068", "gstin": "27ABCDE1234F1Z5", "phone": "98200 11223",
     "invoice_no": "SGD/26-27/4471", "invoice_date": "2026-11-19", "invoice_date_print": "19/11/2026",
     "due_date": "2026-12-03", "due_date_print": "03/12/2026", "credit_days": 14, "gst_pct": 5,
     "items": [("Wheat Atta 10kg", 12, 455.0), ("Toor Dal 1kg", 30, 148.0), ("Sugar 5kg", 10, 228.0),
               ("Sunflower Oil 1L", 36, 142.0), ("Basmati Rice 5kg", 8, 520.0), ("Tea 500g", 12, 236.0),
               ("Biscuits carton", 6, 410.0), ("Detergent 1kg", 15, 98.0)]},
    {"file": "bill_om_sai_dairy", "supplier": "Om Sai Dairy & Farm Products",
     "address": "Shop 7, Kulupwadi, Borivali East, Mumbai 400066", "gstin": "27PQRSX5678K1Z2", "phone": "99300 44556",
     "invoice_no": "OSD-1189", "invoice_date": "2026-11-25", "invoice_date_print": "25/11/2026",
     "due_date": "2026-12-02", "due_date_print": "02/12/2026", "credit_days": 7, "gst_pct": 0,
     "items": [("Milk pouch 500ml (crate)", 20, 230.0), ("Curd 400g", 40, 32.0), ("Paneer 200g", 25, 78.0),
               ("Butter 100g", 20, 58.0)]},
]


def main():
    OUT_K.mkdir(parents=True, exist_ok=True); OUT_B.mkdir(parents=True, exist_ok=True)
    np.random.seed(7)
    tmp = Path(tempfile.mkdtemp())
    pages = [
        ("khata_rahul_page1", UDHAAR[:5], PAID, "उधार खाता — नवंबर 2026", 1.2),
        ("khata_rahul_page2", UDHAAR[5:], [], "उधार खाता — नवंबर (आगे)", -1.0),
    ]
    for i, (name, rows, paid, title, angle) in enumerate(pages):
        footer = f"बाकी: {sum(r[3] for r in rows):,}"
        png = tmp / f"{name}.png"
        screenshot(khata_html(rows, paid, title, footer), png, 900, 1200)
        phone_photo(png, OUT_K / f"{name}.jpg", angle, seed=i)
        gt = {"entries": [{"date": f"2026-11-{r[0][:2]}", "name": r[2], "name_devanagari": r[1], "amount": r[3],
                           "type": "given"} for r in rows] +
                         [{"date": f"2026-11-{r[0][:2]}", "name": r[2], "name_devanagari": r[1], "amount": r[3],
                           "type": "paid"} for r in paid]}
        (OUT_K / f"{name}.json").write_text(json.dumps(gt, ensure_ascii=False, indent=2), encoding="utf-8")
    for j, b in enumerate(BILLS):
        png = tmp / f"{b['file']}.png"
        screenshot(bill_html(b), png, 820, 1000)
        phone_photo(png, OUT_B / f"{b['file']}.jpg", [2.0, -2.5][j], seed=10 + j)
        gt = {k: b[k] for k in ("supplier", "invoice_no", "invoice_date", "due_date", "amount", "gstin")}
        (OUT_B / f"{b['file']}.json").write_text(json.dumps(gt, indent=2), encoding="utf-8")
        print(b["file"], gt["amount"])
    print("documents ->", OUT_K, OUT_B)


if __name__ == "__main__":
    main()
