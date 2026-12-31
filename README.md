# ProcureGuard

**Autonomous Supply Chain RFQ Reconciliation, Policy Guardrails & Auditable HITL Control Tower**

ProcureGuard is a lightweight, audit-ready AI procurement prototype built with a **3-file Python architecture** (`engine.py`, `evals.py`, `app.py`). It ingests raw vendor quotes (manual entry, CSV, or JSON), sanitizes prompt-injection attempts, normalizes multi-currency pricing and freight terms, enforces deterministic policy rules (`R1`–`R4`), and persists every run and human-in-the-loop (HITL) decision to SQLite.

---

## Architecture

```text
01 Sanitize ──▶ 02 Extract ──▶ 03 FX & Freight ──▶ 04 R1–R4 Gate ──▶ 05 SQLite Audit
  (Regex)      (LLM + Regex)   (USD / Flat vs Unit)  (Policy Rules)    (HITL + Export)