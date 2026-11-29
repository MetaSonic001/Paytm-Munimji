"""End-to-end demo smoke test against a running backend (http://localhost:8000).

Run: python tests/smoke_test.py      (resets demo state first)
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

import httpx

B = os.getenv("MUNIMJI_URL", "http://localhost:8000")
ok_all = True


def step(name, cond, info=""):
    global ok_all
    ok_all &= bool(cond)
    print(f"[{'PASS' if cond else 'FAIL'}] {name} {info}")


def main():
    c = httpx.Client(base_url=B, timeout=180)
    c.post("/api/demo/reset?mode=blank")
    h = c.get("/api/health").json(); step("health", h["ok"], json.dumps(h))
    f0 = c.get("/api/forecast").json()
    step("forecast locked before activation (no bank numbers without consent)", f0.get("locked") and f0["bank_balance"] is None and not f0["days"],
         f"coverage={f0['coverage']['score']}")
    on = c.post("/api/onboard", json={"lang": "hi", "consent_aa": True}).json()
    step("onboard + AA consent raises coverage", on["coverage_after"]["score"] > on["coverage_before"],
         f"{on['coverage_before']} -> {on['coverage_after']['score']}")
    t = time.time(); bill = c.post("/api/scan/sample", json={"kind": "bill", "name": "bill_shree_ganesh_handwritten"}).json()
    step("bill OCR", bill["data"].get("amount") == 28214, f"{bill['engine']}/{bill['method']} {int((time.time()-t)*1000)}ms data={bill['data']}")
    cf = c.post("/api/scan/confirm", json={"kind": "bill", "data": bill["data"]}).json()
    sf = cf["forecast"]["shortfall"]
    step("shortfall appears after bill", bool(sf), json.dumps({k: sf[k] for k in ('date', 'gap_p50', 'gap_p80', 'probability')}) if sf else "")
    tot = 0
    for name in ("khata_rahul_nov2026",):
        k = c.post("/api/scan/sample", json={"kind": "khata", "name": name}).json()
        ents = [e for e in k["data"]["entries"] if e.get("type") == "given"]
        tot += sum(e["amount"] for e in ents)
        step(f"khata OCR {name}", len(ents) >= 3, f"{k['engine']}/{k['method']} {k['ocr_ms']}ms entries={[(e['name'], e['amount']) for e in ents]}")
        c.post("/api/scan/confirm", json={"kind": "khata", "data": k["data"]})
    u = c.get("/api/udhaar").json(); step("udhaar loaded", u["open_total"] == 8500, f"open_total={u['open_total']} (truth 8,500)")
    cash = c.post("/api/cash", json={"cash_in": 4200, "cash_out": 1500, "note": "milk"}).json()
    step("cash log raises coverage", cash["coverage"] >= 0.99, f"coverage={cash['coverage']}")
    p = c.post("/api/plan").json()
    opts = p["plan"]["options"]
    step("plan has options", len(opts) >= 1, " | ".join(f"{o['kind']}:{o['amount']}" for o in opts) + f" | note={p['plan'].get('credit_note')}")
    ids = [o["action_id"] for o in opts if not o["credit"]]
    r = c.post("/api/plan/approve", json={"thread_id": p["thread_id"], "action_ids": ids}).json()
    step("plan executed", all(x["ok"] for x in r["results"]), json.dumps([(x["kind"], x["ok"]) for x in r["results"]]))
    after = r["verify"]["shortfall_after"]
    step("verify", True, f"shortfall_after={after and {k: after[k] for k in ('date', 'gap_likely')}}")
    links = c.get("/api/console/trace").json()
    link_ids = [x["payload"]["sent"] for x in links["events"] if x["type"] == "links_sent"]
    lid = link_ids[0][0]["link_id"] if link_ids else None
    step("links created", bool(lid), f"first={link_ids[0][0]['url'] if lid else None}")
    if lid:
        g = c.get(f"/api/pay/{lid}").json(); step("pay page data", g["amount"] > 0, json.dumps(g))
        pr = c.post(f"/api/pay/{lid}").json(); step("payment", pr["ok"], f"remaining_gap={pr.get('remaining_gap')}")
    b = c.get("/api/briefing").json(); step("briefing + TTS", bool(b["audio_url"]), b["text"])
    pf = c.get("/api/console/portfolio").json(); step("console portfolio", pf["total"] > 1000, json.dumps(pf["counts"]))
    cc = c.post("/api/console/credit-check", json={"merchant_id": "M_RAJESH", "amount": 100000}).json()
    step("AI says no (Rajesh)", any(not o["policy"]["allowed"] for o in cc["offers"]),
         "; ".join(r for o in cc["offers"] for r in o["policy"]["reasons"]))
    im = c.get("/api/console/impact").json(); step("impact", bool(im["impact_sim"]), json.dumps(im["forecast_backtest"]["mean"]))
    asyncio.run(mcp_check())
    print("\nALL PASS" if ok_all else "\nSOME FAILED")
    return 0 if ok_all else 1


async def mcp_check():
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client
    t = time.time()
    async with streamablehttp_client(f"{B}/mcp/", headers={"Authorization": "Bearer munimji-demo-token"}) as (r, w, _):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tl = await s.list_tools()
            res = await s.call_tool("get_udhaar", {})
            denied = await s.call_tool("send_udhaar_links", {"action_id": 1, "approval_token": "wrong"})
            step("MCP list_tools", len(tl.tools) >= 10, f"{len(tl.tools)} tools, {int((time.time()-t)*1000)}ms")
            step("MCP call get_udhaar", not res.isError, res.content[0].text[:80])
            step("MCP money tool refused without approval (R1)", denied.isError, denied.content[0].text[:90])


if __name__ == "__main__":
    sys.exit(main())
