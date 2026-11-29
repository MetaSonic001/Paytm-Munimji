"""Postgres access. Uses embedded pgserver (Postgres 16 + pgvector, no Docker)
unless DATABASE_URL is set."""
from __future__ import annotations

import json
import threading
from contextlib import contextmanager
from typing import Any

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from . import config

_pool: ConnectionPool | None = None
_server = None
_lock = threading.Lock()


def database_url() -> str:
    global _server
    if config.DATABASE_URL:
        return config.DATABASE_URL
    import logging
    import pgserver
    logging.getLogger("pgserver").setLevel(logging.WARNING)   # its INFO lines are noise; real problems still show
    config.PGDATA.mkdir(parents=True, exist_ok=True)
    _server = pgserver.get_server(str(config.PGDATA), cleanup_mode=None)
    return _server.get_uri()


def pool() -> ConnectionPool:
    global _pool
    with _lock:
        if _pool is None:
            _pool = ConnectionPool(database_url(), min_size=1, max_size=10,
                                   kwargs={"row_factory": dict_row, "autocommit": True}, open=True)
    return _pool


@contextmanager
def conn():
    with pool().connection() as c:
        yield c


def q(sql: str, params: Any = None) -> list[dict]:
    with conn() as c:
        cur = c.execute(sql, params)
        return cur.fetchall() if cur.description else []


def q1(sql: str, params: Any = None) -> dict | None:
    rows = q(sql, params)
    return rows[0] if rows else None


def ex(sql: str, params: Any = None) -> None:
    with conn() as c:
        c.execute(sql, params)


def jdump(x) -> str:
    return json.dumps(x, ensure_ascii=False, default=str)


SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS merchants(
  merchant_id text PRIMARY KEY, shop_name text, owner text, area text, city text, category text,
  lang text, label text, is_demo int, vintage_months int, has_loan int, paymix jsonb);
CREATE TABLE IF NOT EXISTS daily_flows(
  merchant_id text, date date, paytm_amt real, paytm_cnt int, other_upi_amt real, other_upi_cnt int,
  cash_amt real, card_amt real, total_amt real, txn_cnt int, device_online int, edi_failed int,
  PRIMARY KEY(merchant_id, date));
CREATE TABLE IF NOT EXISTS state(
  merchant_id text PRIMARY KEY, activated bool DEFAULT false, lang text DEFAULT 'hi',
  bank_balance real, cash_in_hand real, consents jsonb DEFAULT '{}', cash_logged_days int DEFAULT 0,
  updated_at timestamptz DEFAULT now());
ALTER TABLE state ADD COLUMN IF NOT EXISTS prefs jsonb DEFAULT '{}';
CREATE TABLE IF NOT EXISTS loans(
  loan_id text PRIMARY KEY, merchant_id text, lender text, principal real, outstanding real,
  daily_edi real, start_date date, status text DEFAULT 'active', kind text DEFAULT 'existing');
CREATE TABLE IF NOT EXISTS payables(
  id serial PRIMARY KEY, merchant_id text, payee text, kind text, amount real, due_date date,
  flexible bool DEFAULT false, status text DEFAULT 'open', source text DEFAULT 'manual', meta jsonb DEFAULT '{}');
CREATE TABLE IF NOT EXISTS udhaar(
  id serial PRIMARY KEY, merchant_id text, customer text, customer_local text, phone text, amount real,
  given_date date, status text DEFAULT 'open', source text DEFAULT 'manual', last_reminder timestamptz,
  paid_at timestamptz);
CREATE TABLE IF NOT EXISTS cash_ledger(
  id serial PRIMARY KEY, merchant_id text, date date, direction text, amount real, note text,
  created_at timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS products(id text PRIMARY KEY, data jsonb);
CREATE TABLE IF NOT EXISTS payment_links(
  id text PRIMARY KEY, merchant_id text, udhaar_id int, customer text, amount real, status text DEFAULT 'sent',
  created_at timestamptz DEFAULT now(), paid_at timestamptz);
CREATE TABLE IF NOT EXISTS actions(
  id serial PRIMARY KEY, merchant_id text, kind text, title text, amount real, status text, detail jsonb,
  approval_token text, created_at timestamptz DEFAULT now(), executed_at timestamptz);
CREATE TABLE IF NOT EXISTS events(
  id serial PRIMARY KEY, merchant_id text, type text, payload jsonb, created_at timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS diagnoses(
  merchant_id text PRIMARY KEY, diagnosis text, confidence real, action text, reasons jsonb,
  features jsonb, label text, rule text);
CREATE TABLE IF NOT EXISTS cases(
  id serial PRIMARY KEY, merchant_id text, title text, status text DEFAULT 'pending', evidence jsonb,
  decision text, decided_at timestamptz, created_at timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS documents(
  id serial PRIMARY KEY, merchant_id text, kind text, path text, ocr_text text, extracted jsonb,
  engine text, ms int, created_at timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS rag_chunks(
  id serial PRIMARY KEY, source text, heading text, content text, embedding vector(384));
CREATE TABLE IF NOT EXISTS kv(k text PRIMARY KEY, v jsonb);
CREATE TABLE IF NOT EXISTS live_txns(
  id serial PRIMARY KEY, merchant_id text, ts timestamptz DEFAULT now(), direction text, amount real, channel text,
  kind text, payer text, app text, note text, ref text);
ALTER TABLE udhaar ADD COLUMN IF NOT EXISTS meta jsonb DEFAULT '{}';
ALTER TABLE payment_links ADD COLUMN IF NOT EXISTS purpose text DEFAULT 'udhaar';
ALTER TABLE payment_links ADD COLUMN IF NOT EXISTS meta jsonb DEFAULT '{}';
CREATE TABLE IF NOT EXISTS wa_chats(
  id text PRIMARY KEY, merchant_id text, name text, kind text, phone text, unread int DEFAULT 0,
  last_ts timestamptz, meta jsonb DEFAULT '{}');
CREATE TABLE IF NOT EXISTS wa_messages(
  id serial PRIMARY KEY, chat_id text, direction text, author text, text text, kind text DEFAULT 'text',
  link_id text, amount real, status text DEFAULT 'read', ts timestamptz DEFAULT now(), meta jsonb DEFAULT '{}');
CREATE TABLE IF NOT EXISTS calls(
  id serial PRIMARY KEY, merchant_id text, kind text, direction text, party_type text, party_name text,
  party_ref jsonb DEFAULT '{}', reason text, agenda jsonb DEFAULT '[]', status text DEFAULT 'scheduled',
  scheduled_for timestamptz, attempts int DEFAULT 0, channel text DEFAULT 'laptop', authorized_by text,
  policy jsonb DEFAULT '{}', outcome jsonb DEFAULT '{}', summary text, state jsonb DEFAULT '{}', tokens int DEFAULT 0,
  created_at timestamptz DEFAULT now(), started_at timestamptz, ended_at timestamptz);
CREATE TABLE IF NOT EXISTS call_turns(
  id serial PRIMARY KEY, call_id int, role text, text text, text_en text, audio_url text, ms jsonb DEFAULT '{}',
  tokens int DEFAULT 0, actions jsonb DEFAULT '[]', guard jsonb DEFAULT '[]', ts timestamptz DEFAULT now());
"""


def init_schema():
    with conn() as c:
        c.execute(SCHEMA)


def kv_get(k: str, default=None):
    r = q1("SELECT v FROM kv WHERE k=%s", (k,))
    return r["v"] if r else default


def kv_set(k: str, v) -> None:
    ex("INSERT INTO kv(k,v) VALUES(%s,%s) ON CONFLICT(k) DO UPDATE SET v=EXCLUDED.v", (k, jdump(v)))
