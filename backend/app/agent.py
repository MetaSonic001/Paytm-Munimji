"""LangGraph: (1) the proactive Munimji loop with a human-approval interrupt,
(2) the conversational agent that uses the MCP tools (English pivot)."""
from __future__ import annotations

import asyncio
import time
import uuid
from typing import Any, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from . import config, events, tools
from .services import planner, policy

# ---------------- 1) proactive loop ----------------


class LoopState(TypedDict, total=False):
    merchant_id: str
    money_map: dict
    forecast: dict
    diagnosis: dict
    plan: dict
    approved: list[int]
    results: list[dict]
    verify: dict


def n_money_map(s: LoopState):
    events.trace("graph: see the money", via="langgraph")
    return {"money_map": tools.get_money_map(s["merchant_id"], via="langgraph")}


def n_forecast(s: LoopState):
    events.trace("graph: forecast 14 days", via="langgraph")
    return {"forecast": tools.get_cash_forecast(s["merchant_id"], via="langgraph")}


def n_diagnose(s: LoopState):
    events.trace("graph: diagnose", via="langgraph")
    return {"diagnosis": tools.get_diagnosis(s["merchant_id"], via="langgraph")}


def n_plan(s: LoopState):
    events.trace("graph: plan options (non-credit first)", via="langgraph")
    p = planner.build_plan(s["merchant_id"])
    p.pop("forecast", None)
    return {"plan": p}


def n_approve(s: LoopState):
    if not s["plan"].get("options"):
        return {"approved": []}
    events.trace("graph: waiting for merchant approval (R1)", via="langgraph")
    ids = interrupt({"plan": s["plan"]})
    return {"approved": list(ids or [])}


def n_execute(s: LoopState):
    from .db import q1
    results = []
    for aid in s.get("approved", []):
        a = q1("SELECT * FROM actions WHERE id=%s", (aid,))
        if not a:
            continue
        tok = policy.issue_token(aid)
        d = a["detail"]
        try:
            if a["kind"] == "collect_udhaar":
                r = tools.send_udhaar_links(s["merchant_id"], aid, tok, via="langgraph")
            elif a["kind"] == "split_supplier":
                r = tools.reschedule_payable(d["payable_id"], d["new_date"], d["defer_amount"], aid, tok, via="langgraph")
            elif a["kind"] == "credit":
                r = tools.apply_credit(s["merchant_id"], d["product_id"], a["amount"], aid, tok, via="langgraph")
            else:
                r = {"skipped": a["kind"]}
            results.append({"action_id": aid, "kind": a["kind"], "ok": True, "result": r})
        except Exception as e:
            results.append({"action_id": aid, "kind": a["kind"], "ok": False, "error": str(e)})
    return {"results": results}


def n_verify(s: LoopState):
    events.trace("graph: verify (re-forecast)", via="langgraph")
    f = tools.get_cash_forecast(s["merchant_id"], via="langgraph")
    v = {"shortfall_after": f["shortfall"], "money_now": f["money_now"]}
    events.emit("forecast_updated", {"reason": "plan executed", "shortfall": f["shortfall"]}, s["merchant_id"])
    return {"verify": v}


def _build():
    g = StateGraph(LoopState)
    for name, fn in [("money_map", n_money_map), ("forecast", n_forecast), ("diagnose", n_diagnose),
                     ("plan", n_plan), ("approve", n_approve), ("execute", n_execute), ("verify", n_verify)]:
        g.add_node(name, fn)
    g.add_edge(START, "money_map"); g.add_edge("money_map", "forecast"); g.add_edge("forecast", "diagnose")
    g.add_edge("diagnose", "plan"); g.add_edge("plan", "approve"); g.add_edge("approve", "execute")
    g.add_edge("execute", "verify"); g.add_edge("verify", END)
    return g.compile(checkpointer=MemorySaver())


LOOP = _build()


def start_loop(merchant_id: str = config.DEMO_MERCHANT) -> dict:
    tid = f"loop-{uuid.uuid4().hex[:8]}"
    cfg = {"configurable": {"thread_id": tid}}
    out = LOOP.invoke({"merchant_id": merchant_id}, cfg)
    plan = out.get("plan") or {}
    return {"thread_id": tid, "plan": plan, "waiting_for_approval": "__interrupt__" in out}


def resume_loop(thread_id: str, approved_ids: list[int]) -> dict:
    cfg = {"configurable": {"thread_id": thread_id}}
    out = LOOP.invoke(Command(resume=approved_ids), cfg)
    return {"results": out.get("results", []), "verify": out.get("verify")}


# ---------------- 2) conversational agent over MCP ----------------
SYSTEM = """You are Munimji, the AI cash-flow helper inside the Paytm Soundbox and Paytm for Business app,
serving a small Indian shopkeeper (merchant_id={mid}, Rahul General Stores, Borivali West, Mumbai).
Today is {today}. Rules:
- ALWAYS use tools for any number. Quote ₹ amounts exactly as tools return them. Never add, subtract or derive new numbers.
- Answer in at most 2 short sentences (under 40 words), plain text, no markdown, warm and practical, like a trusted munim.
- "Udhaar" means money customers owe the shop: use get_udhaar (not get_loan). "Kitna kam padega / shortfall" -> get_cash_forecast.
- Call the single most relevant tool first; do not call extra tools you don't need.
- Loan questions without an amount: call get_credit_offers with amount 10000.
- You cannot move money or send messages yourself. If an action is needed, say the merchant can approve it
  on the Munimji screen (plan buttons). Loans: mention lender, APR, total cost and 1-day cooling-off (use tools).
- For rules/terms/how-it-works questions use search_knowledge.
- If the merchant reports cash (e.g. "aaj 4200 cash aaya, 1500 doodhwale ko diya"), call log_cash with those numbers.
"""
_agent = None
_agent_lock = asyncio.Lock()


async def get_agent():
    global _agent
    async with _agent_lock:
        if _agent is None:
            from langchain_groq import ChatGroq
            from langchain_mcp_adapters.client import MultiServerMCPClient
            from langgraph.prebuilt import create_react_agent
            client = MultiServerMCPClient({"munimji": {
                "url": f"http://127.0.0.1:{config.PORT}/mcp/", "transport": "streamable_http",
                "headers": {"Authorization": f"Bearer {config.MCP_TOKEN}"}}})
            mcp_tools = await client.get_tools()
            keep = {"get_cash_forecast", "get_money_map", "get_udhaar", "get_payables", "get_loan", "get_credit_offers",
                    "search_knowledge", "log_cash", "get_diagnosis", "get_aa_bank_statement"}
            mcp_tools = [t for t in mcp_tools if t.name in keep]
            llm = ChatGroq(model=config.GROQ_MODEL, api_key=config.GROQ_API_KEY, temperature=0.2, max_tokens=2000,
                           reasoning_effort="low")
            _agent = create_react_agent(llm, mcp_tools)
    return _agent


async def ask(english: str, merchant_id: str = config.DEMO_MERCHANT) -> dict:
    t = time.time()
    agent = await get_agent()
    sys = SYSTEM.format(mid=merchant_id, today=config.DEMO_TODAY.strftime("%A %d %B %Y"))
    res = await agent.ainvoke({"messages": [("system", sys), ("user", english)]}, {"recursion_limit": 8})
    msgs = res["messages"]
    tool_calls = [m.name for m in msgs if getattr(m, "type", "") == "tool"]
    tool_text = "\n".join(str(m.content) for m in msgs if getattr(m, "type", "") == "tool")
    answer = msgs[-1].content if msgs else ""
    return {"answer": answer, "tools": tool_calls, "tool_text": tool_text, "ms": int((time.time() - t) * 1000)}
