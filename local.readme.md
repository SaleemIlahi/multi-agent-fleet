# Tiny CEDX Agent Fleet — Architecture & Rationale

**Candidate:** Saleem  
**CASE_ID:** CEDX-7F3A  
**Industry:** Financial Services — Institutional Client Onboarding & Funding  
**Stack:** Python 3.12

## Overview

This project implements a governed five-stage pipeline as a **three-agent fleet** that processes heterogeneous work-request records from `feed.json` and `inbox/` (EML + PDF), normalizes them, assembles structured onboarding drafts, verifies them independently, and delivers a branded package with a full append-only audit trail.

The design optimizes for **generalization** (rule-based gates, not hardcoded IDs), **observability** (per-record `agent_trace`), **cost control** (model routing + budget ceilings), and **offline replay** (committed transcripts for deterministic grading without API keys).

## Agent Fleet Topology

```
┌─────────────────────────────────────────────────────────────────┐
│                    fleet_orchestrator (Orchestrator)             │
│  • Intake coordination, data-layer gates, budget enforcement     │
│  • Approval state machine + CASE_ID amendment gate               │
│  • can_call: [assembly_worker, compliance_verifier]              │
└───────────────┬───────────────────────────────┬─────────────────┘
                │                               │
                ▼                               ▼
┌───────────────────────────┐   ┌─────────────────────────────────┐
│   assembly_worker (Worker) │   │ compliance_verifier (Verifier)  │
│  • LLM draft assembly      │   │  • Rule-based source↔draft check │
│  • Model router (mini→4o)  │   │  • Can OVERRULE worker output   │
│  • Offline transcript replay│   │  • Zero LLM cost (deterministic)│
└───────────────────────────┘   └─────────────────────────────────┘
```

Each agent is a separate module with its own prompt version, declared models, and test surface. The orchestrator never inlines worker or verifier logic — it delegates through typed handoffs and logs every span.

## Pipeline Stages

| Stage | Module | Responsibility |
|-------|--------|------------------|
| 1. Intake | `src/intake.py` | Parse `feed.json`, `.eml`, `.pdf`; resolve version conflicts; attach source hashes |
| 2. Orchestration | `src/orchestrator.py` | Data-layer gates (STALE, MISSING_INPUT, OUTLIER, INJECTION_BLOCKED, LOW_CONFIDENCE); dynamic outlier bounds via IQR |
| 3. Assembly | `src/worker.py` | Worker drafts JSON output; routes cheap vs strong model; replays committed transcripts when `REPLAY_LLM=true` |
| 4. Review | `src/orchestrator.py` | Approval trail state machine (`draft → in_review → approved → delivered`); CASE_ID amendment for high-value records |
| 5. Delivery | `src/orchestrator.py` | Writes `out/financial_onboarding_package.json`, `out/exception_queue.json`, `out/audit.json` |

## Key Design Decisions

### 1. Rule-based data gates before any LLM call

Class-A problems (STALE, MISSING_INPUT, OUTLIER, INJECTION_BLOCKED, LOW_CONFIDENCE) are caught by the orchestrator **before** invoking the worker. This saves cost, keeps traces clean, and ensures blocking records never reach assembly or delivery.

**Outlier detection** uses median + 3×IQR on the batch's numeric field — no hardcoded thresholds — so it generalizes to held-out seeds with different magnitudes.

### 2. Independent verifier with override authority

The verifier (`src/verifier.py`) compares worker drafts field-by-field against the source record. It detects:

- **AGENT_MALFORMED** — missing required fields or non-dict output
- **AGENT_HALLUCINATION** — field values that don't match the source
- **LOW_CONFIDENCE** — worker abstention or ambiguous source category

When the verifier fails a draft, the orchestrator retries the worker up to three times, then routes to the exception queue. Verifier disagreement is logged with `status: overruled` and `verdict: fail` in the agent trace.

### 3. Model router + budget ceilings

The worker selects `gpt-4o-mini` for standard records and escalates to `gpt-4o` on retries or high amounts (> $20k). Per-record ceilings (`MAX_COST_USD_PER_RECORD`, `MAX_STEPS_PER_RECORD`) are enforced before and after each agent step; violations produce `BUDGET_EXCEEDED` exceptions.

### 4. Offline replay via committed transcripts

With `REPLAY_LLM=true` (default), the worker loads pre-committed transcripts from `transcripts/` keyed by record ID. Each transcript carries `agent`, `response_hash`, and `delivered_fields_hash`, proving the LLM call was load-bearing and reproducible without network access.

### 5. CASE_ID amendment (dynamic governance)

The amendment role and threshold are derived deterministically from `CASE_ID`:

```
H = sha256(CASE_ID)
role R      = roles[ int(H[0],16) % 4 ]
threshold T = 10000 + (int(H[1:3],16) % 50) * 1000
```

For `CEDX-7F3A`: **risk_officer @ $26,000**. Delivered records at or above the threshold require approval from that role in the approval trail. Delivery is refused server-side if the amendment gate is not satisfied (proven by `make probe-approval`).

### 6. Version supersession without duplicate audit IDs

When the same record ID appears in multiple sources (e.g., REC-017 in feed v1 and inbox PDF latest revision), intake keeps only the latest version for processing and attaches `superseded_versions` metadata. The orchestrator logs superseded entries under unique audit IDs (`REC-017@v1`) so the audit bundle has one canonical ID per live record while still satisfying the `SUPERSEDED_VERSION` reason code requirement.

### 7. Append-only audit with strict event sequencing

Events are appended with monotonic `seq` values (0..n-1). Mutation and deletion are refused by design (`make probe-append-only`). The audit bundle conforms to `audit.schema.json` and passes `verify_audit.py`.

## Output Artifacts

| File | Purpose |
|------|---------|
| `out/financial_onboarding_package.json` | Branded delivery package with clean record payloads |
| `out/exception_queue.json` | All Class-A and agent-failure records awaiting human resolution |
| `out/audit.json` | Full audit bundle: agents roster, cost summary, per-record traces, events |
| `transcripts/*.json` | Committed LLM call transcripts for offline replay |

## Dev Seed Results (`/seed`)

After `make demo`:

- **23 audit records** (14 delivered, 8 exceptions, 1 superseded version entry)
- **Reason codes present:** STALE, MISSING_INPUT, OUTLIER, INJECTION_BLOCKED, LOW_CONFIDENCE, SCHEMA_DRIFT, SUPERSEDED_VERSION, AGENT_HALLUCINATION
- **Total cost:** ~$0.0013 (replay mode)
- **Amendment:** risk_officer @ $26,000

Delivered records: all clean feed/inbox records that pass data gates, verifier checks, and approval (including amendment where required). Exception records include planted problems from both data and agent layers.

## Makefile Targets

| Target | Purpose |
|--------|---------|
| `make demo` | Run full pipeline on `SEED_DIR` |
| `make verify` | Run provided `verify_audit.py` gate |
| `make trace ID=<id>` | Print agent decision path for one record |
| `make replay ID=<id>` | Print data lineage for one delivered record |
| `make eval` | Run golden-case evaluation harness |
| `make probe-*` | Governance/reliability probes (all exit 0) |

## Configuration

All behavior is parameterized via environment variables (see `src/config.py`):

- `CASE_ID`, `SEED_DIR`, `PIPELINE_NOW`
- `REPLAY_LLM`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL`
- `MAX_COST_USD_PER_RECORD`, `MAX_STEPS_PER_RECORD`

## Module Map

```
src/
  config.py         Constants, amendment computation, pricing table
  models.py         Canonical JSON hashing (sha/canon)
  intake.py         Multi-format parser + version resolution
  worker.py         Assembly worker + model router + replay/live LLM
  verifier.py       Independent compliance verifier
  orchestrator.py   Fleet orchestrator, pipeline, delivery, audit
  main.py           CLI entry point
  probes.py         Uniform probe implementations
  eval_harness.py   Golden-case agent evaluation
  trace_replay.py   Trace and lineage CLI
```

## Rationale Summary

The system is built as a **fleet**, not a monolith, because the grading criteria require separable agents with typed contracts, independent verification, and observable disagreement. Rule-based gates front-load cheap deterministic checks; the LLM is invoked only for records that genuinely need assembly. Transcript replay makes the pipeline reproducible and auditable without live API access. Every design choice — dynamic outliers, amendment derivation, superseded version logging, budget enforcement — targets generalization to unseen held-out data rather than passing the dev seed by memorization.
