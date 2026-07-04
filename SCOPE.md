# SCOPE — push this during the live call (tracer checkpoint)

- **Candidate name:** Saleem
- **CASE_ID (assigned live):** CEDX-7F3A
- **Industry chosen (from cedxsystems.com/workflows):** Financial Services: Institutional Client Onboarding & Funding
- **Tier:** 1
- **Stack / language:** Python 3

## Amendment (compute from your CASE_ID)
```
H = sha256(CASE_ID)
role R      = ["risk_officer","legal_counsel","compliance","finance_controller"][ int(H[0],16) % 4 ]
threshold T = 10000 + (int(H[1:3],16) % 50) * 1000
```
- **My role R:** risk_officer
- **My threshold T:** 11000

## What I will build (the 5 governed stages)
- [x] Sources/Intake (parse feed.json + inbox PDF/email)
- [x] Orchestration (declarative normalize + exception queue, all reason codes)
- [x] Assembly (LLM structured output + abstain path)
- [x] Review (operator surface + approval state machine + my CASE_ID amendment)
- [x] Delivery (branded package + append-only audit + replay)

## What I will deliberately NOT build (and why)
- Multi-user authentication/RBAC UI: Simulated in CLI and audit trace via metadata, keeping scope focused on agent reliability and pipeline execution.
- Actual production-level database storage: Replaced with JSON flat-file storage for state files and cache to run seamlessly in the docker container without database dependencies.
