"""Munimji MCP server: official MCP Python SDK (FastMCP), Streamable HTTP, stateless.

Mounted inside FastAPI at /mcp/ . Any MCP client (MCP Inspector, Claude Desktop,
the Munimji LangGraph agent, or a Paytm agent) can use these tools.
Auth: Authorization: Bearer <MCP_TOKEN>  (or ?token=... for quick testing).
"""
from __future__ import annotations

import json

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from . import config, db, tools
from .services import forecast, policy

mcp = FastMCP("Munimji (Paytm merchant cash-flow tools)", stateless_http=True, json_response=True,
              streamable_http_path="/")
RO = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
MONEY = ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=False)
M = config.DEMO_MERCHANT


@mcp.tool(annotations=RO)
def get_merchant_profile(merchant_id: str = M) -> dict:
    """Shop name, owner, area, category, language and consent status."""
    return tools.get_merchant_profile(merchant_id, via="mcp")


@mcp.tool(annotations=RO)
def get_money_map(merchant_id: str = M) -> dict:
    """Which money sources Munimji can see (Paytm, bank via Account Aggregator, cash) and current balances."""
    return tools.get_money_map(merchant_id, via="mcp")


@mcp.tool(annotations=RO)
def get_cash_forecast(merchant_id: str = M) -> dict:
    """14-day cash forecast (Chronos-2 + Monte Carlo): next 7 days and the first likely shortfall with its drivers."""
    return tools.get_cash_forecast(merchant_id, via="mcp")


@mcp.tool(annotations=RO)
def get_udhaar(merchant_id: str = M) -> dict:
    """Customer credit (udhaar) the shop is owed: entries, open total, link status."""
    return tools.get_udhaar(merchant_id, via="mcp")


@mcp.tool(annotations=RO)
def get_payables(merchant_id: str = M) -> dict:
    """Upcoming payments the shop must make: rent, suppliers, salary, bills."""
    return tools.get_payables(merchant_id, via="mcp")


@mcp.tool(annotations=RO)
def get_loan(merchant_id: str = M) -> dict:
    """Existing Paytm-distributed loans and daily repayment (EDI)."""
    return tools.get_loan(merchant_id, via="mcp")


@mcp.tool(annotations=RO)
def get_aa_bank_statement(merchant_id: str = M, days: int = 7) -> dict:
    """Bank credits from all UPI apps / cards via Account Aggregator (needs AA consent, rule R7)."""
    return tools.get_aa_bank_statement(merchant_id, days, via="mcp")


@mcp.tool(annotations=RO)
def get_credit_offers(amount: float, merchant_id: str = M) -> dict:
    """Loan offers from lending partners for an amount, with Key Fact Statement and the policy check. Does not apply."""
    return tools.get_credit_offers(merchant_id, amount, via="mcp")


@mcp.tool(annotations=RO)
def get_diagnosis(merchant_id: str = M) -> dict:
    """Merchant health diagnosis with SHAP reasons (seasonal, device issue, QR diversion, decline, growth...)."""
    d = tools.get_diagnosis(merchant_id, via="mcp")
    return json.loads(json.dumps(d, default=str))


@mcp.tool(annotations=RO)
def search_knowledge(query: str) -> dict:
    """Search Munimji's knowledge (loan terms, RBI digital lending rules summary, FAQ, Paytm context)."""
    return tools.search_knowledge(query, via="mcp")


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False))
def log_cash(cash_in: float = 0, cash_out: float = 0, note: str = "", merchant_id: str = M) -> dict:
    """Record cash the merchant reports (cash sales in, cash paid out)."""
    return tools.log_cash(merchant_id, cash_in, cash_out, note, via="mcp")


@mcp.tool(annotations=MONEY)
def send_udhaar_links(action_id: int, approval_token: str, merchant_id: str = M) -> dict:
    """Send Paytm payment links to customers who owe udhaar. Requires approval_token from the merchant's app (R1)."""
    return tools.send_udhaar_links(merchant_id, action_id, approval_token, via="mcp")


@mcp.tool(annotations=MONEY)
def reschedule_payable(payable_id: int, new_date: str, defer_amount: float, action_id: int, approval_token: str) -> dict:
    """Split a supplier payment: pay part on the due date, defer the rest. Requires approval_token (R1)."""
    return tools.reschedule_payable(payable_id, new_date, defer_amount, action_id, approval_token, via="mcp")


@mcp.tool(annotations=MONEY)
def apply_credit(product_id: str, amount: float, action_id: int, approval_token: str, merchant_id: str = M) -> dict:
    """Apply for an approved, policy-checked loan offer. Requires approval_token (R1). Lender decides."""
    return tools.apply_credit(merchant_id, product_id, amount, action_id, approval_token, via="mcp")


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False))
def soundbox_announce(text: str, merchant_id: str = M) -> dict:
    """Speak a short message on the merchant's Soundbox."""
    return tools.soundbox_announce(merchant_id, text, via="mcp")


@mcp.resource("munimji://merchant/{merchant_id}/moneymap")
def moneymap_resource(merchant_id: str) -> str:
    """Money map for a merchant (coverage + balances)."""
    return json.dumps(tools.get_money_map(merchant_id, via="mcp"), default=str)


@mcp.resource("munimji://policy/rules")
def policy_resource() -> str:
    """Munimji's deterministic guardrails R1–R9."""
    return json.dumps(policy.RULES, ensure_ascii=False)


@mcp.prompt()
def morning_briefing(merchant_id: str = M, language: str = "Hindi") -> str:
    """Prompt template: a 3-sentence morning cash briefing for the Soundbox."""
    return (f"Using get_money_map, get_cash_forecast and get_udhaar for {merchant_id}, write a 3-sentence morning briefing "
            f"in {language}: yesterday's sales, the next shortfall (if any) with ₹ gap and day, and one action.")


class TokenAuth:
    """Tiny ASGI auth wrapper for the MCP endpoint."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            hdrs = {k.decode().lower(): v.decode() for k, v in scope.get("headers", [])}
            qs = scope.get("query_string", b"").decode()
            ok = hdrs.get("authorization") == f"Bearer {config.MCP_TOKEN}" or f"token={config.MCP_TOKEN}" in qs
            if not ok and scope.get("method") != "OPTIONS":
                body = b'{"error":"unauthorized: send Authorization: Bearer <MCP_TOKEN>"}'
                await send({"type": "http.response.start", "status": 401,
                            "headers": [(b"content-type", b"application/json")]})
                await send({"type": "http.response.body", "body": body})
                return
        await self.app(scope, receive, send)
