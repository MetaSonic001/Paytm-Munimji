#!/usr/bin/env bash
# Dev helper: restart the backend in the background (logs -> backend/api.log)
cd "$(dirname "$0")"
(netstat -ano | grep ":8000 " | grep LISTEN | awk '{print $5}' | sort -u | xargs -I{} taskkill //PID {} //F) >/dev/null 2>&1
sleep 2
(PYTHONPATH=. PYTHONIOENCODING=utf-8 ./.venv/Scripts/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > api.log 2>&1 &)
for i in $(seq 1 60); do curl -s localhost:8000/api/health >/dev/null && break; sleep 1; done
curl -s localhost:8000/api/health; echo
