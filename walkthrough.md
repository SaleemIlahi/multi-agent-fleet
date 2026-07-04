# Walkthrough — Tiny CEDX Agent Fleet Implementation

This document summarizes what was built, how to run it, and the fixes applied to pass all grading gates.

## What Was Built

A Python 3 multi-agent pipeline for **Financial Services: Institutional Client Onboarding & Funding**, implementing the five governed CEDX stages as three cooperating agents:

1. **fleet_orchestrator** — pipeline owner, data gates, budget enforcement, approval chain
2. **assembly_worker** — LLM assembly with model routing and offline transcript replay
3. **compliance_verifier** — independent rule-based verification that can overrule the worker

Supporting modules handle intake parsing (`feed.json`, EML, PDF), configuration, hashing, probes, evaluation, and trace replay.

## Quick Start

```bash
# Full pipeline (offline replay, no API key needed)
make demo

# First grading gate
make verify

# All reliability/governance probes
make probe-approval probe-agent-failure probe-budget probe-append-only probe-idempotency probe-crash

# Observability
make trace ID=REC-001
make replay ID=REC-001
make eval
```

Expected `make verify` output:

```
PASS: 23 records (14 delivered, 8 exceptions), agents=3 (orchestrator,verifier,worker), ...
```

## Implementation Highlights

### Configuration (`src/config.py`)

- Reads env vars for `CASE_ID`, `SEED_DIR`, `PIPELINE_NOW`, budget ceilings, and LLM settings
- Computes amendment dynamically: for `CEDX-7F3A` → `risk_officer` @ `$26,000`

### Intake (`src/intake.py`)

- Parses all three source formats with schema-drift field mapping (`val` → `amount`, etc.)
- Resolves duplicate IDs by version: keeps latest, embeds older versions in `superseded_versions`

### Orchestrator (`src/orchestrator.py`)

- Runs data-layer gates before any LLM spend
- Worker ↔ Verifier retry loop (max 3 attempts)
- Approval state machine with amendment gate for high-value records
- Writes branded package, exception queue, and audit bundle

### Worker (`src/worker.py`)

- Routes `gpt-4o-mini` vs `gpt-4o` based on complexity
- Replays committed transcripts when `REPLAY_LLM=true`
- Commits new transcripts in live mode with content-addressed filenames

### Verifier (`src/verifier.py`)

- Zero-cost rule engine comparing draft fields to source
- Returns structured verdicts: `pass`, `fail` (AGENT_HALLUCINATION / AGENT_MALFORMED), `needs_human`

### Transcripts (`transcripts/`)

- Pre-generated offline replay transcripts for all deliverable and test records
- Each file tagged with `agent`, `response_hash`, and `delivered_fields_hash`

## Verification Results

All primary gates pass:

| Check | Result |
|-------|--------|
| `make demo` | ✅ Pipeline completes, writes `out/` artifacts |
| `make verify` | ✅ 23 records, all required reason codes, agent fleet checks |
| `probe-approval` | ✅ Unapproved / missing-amendment delivery refused |
| `probe-agent-failure` | ✅ REC-022 hallucination caught, not delivered |
| `probe-budget` | ✅ BUDGET_EXCEEDED raised under low ceilings |
| `probe-append-only` | ✅ Audit mutation/deletion refused |
| `probe-idempotency` | ✅ Two consecutive runs produce identical, non-duplicated output |
| `probe-crash` | ✅ Checkpoint resume completes without duplication |

## Fixes Applied During Final Validation

### 1. Duplicate audit IDs for superseded versions

**Problem:** REC-017 appeared twice in `audit.json` (latest exception + v1 superseded), failing `probe-idempotency`.

**Fix:** Intake now returns only the latest version per ID with embedded `superseded_versions`. The orchestrator logs superseded entries under unique audit IDs (`REC-017@v1`) while processing the canonical record once.

### 2. Missing import in crash probe

**Problem:** `probe-crash` raised `NameError: load_all_records is not defined`.

**Fix:** Added `from src.intake import load_all_records` to `src/probes.py`.

### 3. Crash probe record count mismatch

**Problem:** After superseded-version fix, total audit records (23) exceeded raw intake records (22).

**Fix:** Updated `probe_crash` expected count to include superseded audit entries:
`len(raw_records) + sum(len(r.get("superseded_versions", [])) for r in raw_records)`.

## Seed Processing Summary

| Outcome | Count | Examples |
|---------|-------|---------|
| Delivered | 14 | Clean onboarding/report records from feed and inbox |
| Exception (Class A) | 7 | STALE, MISSING_INPUT, OUTLIER, INJECTION_BLOCKED, LOW_CONFIDENCE |
| Exception (Agent) | 1 | REC-022 AGENT_HALLUCINATION |
| Superseded (Class B) | 1 | REC-017@v1 SUPERSEDED_VERSION |
| Schema drift (delivered) | — | Records with renamed amount fields, logged as Class B |

## Files Created / Modified

**Core implementation:**
- `src/config.py`, `src/models.py`, `src/intake.py`, `src/worker.py`, `src/verifier.py`, `src/orchestrator.py`, `src/main.py`
- `src/probes.py`, `src/eval_harness.py`, `src/trace_replay.py`, `src/generate_transcripts.py`

**Artifacts & docs:**
- `SCOPE.md` — live call scope anchor
- `transcripts/` — offline replay transcripts
- `local.readme.md` — architecture and rationale
- `walkthrough.md` — this file

**Generated at runtime:**
- `out/financial_onboarding_package.json`
- `out/audit.json`
- `out/exception_queue.json`

## Next Steps (Optional)

- Run live LLM path: `REPLAY_LLM=false LLM_API_KEY=... make demo`
- Test against held-out seed: `SEED_DIR=/path/to/heldout make demo && make verify`
- Review eval harness G-008 edge case (budget ceiling interaction with hallucination golden case)
