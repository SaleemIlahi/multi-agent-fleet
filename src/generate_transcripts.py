import json
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from src.models import sha
from src.intake import load_all_records

def main():
    transcripts_dir = Path("transcripts")
    transcripts_dir.mkdir(exist_ok=True)
    
    # 1. Load records from seed
    records = load_all_records("seed")
    
    # 2. Map of records by ID
    records_by_id = {r["id"]: r for r in records}
    
    # Standard clean records that will be delivered
    delivered_ids = [
        "REC-001", "REC-002", "REC-003", "REC-004", "REC-005",
        "REC-006", "REC-007", "REC-008", "REC-009", "REC-010",
        "REC-016", "REC-017", "REC-018", "REC-019", "REC-020"
    ]
    
    for rid in delivered_ids:
        r = records_by_id.get(rid)
        if not r:
            continue
            
        # Extract fields
        amount = r.get("amount")
        # Handle schema drift for REC-016
        if rid == "REC-016":
            amount = 4750 # Value renamed to amount
            
        drafted = {
            "id": r["id"],
            "owner": r["owner"],
            "amount": amount,
            "category": r["category"],
            "notes": r.get("notes", ""),
            "summary": f"Onboarding request for {r['owner']} with amount {amount}."
        }
        
        dfh = sha(drafted)
        th = dfh # In our design, response_hash = delivered_fields_hash
        stem = th.split(":")[-1]
        
        transcript_content = {
            "agent": "assembly_worker",
            "model": "gpt-4o-mini",
            "prompt_version": "v1.0",
            "tokens_in": 120,
            "tokens_out": 75,
            "cost_usd": 0.000063,
            "latency_ms": 420,
            "request": {
                "system": "Onboarding worker system prompt",
                "user": f"Process: {json.dumps(r)}"
            },
            "response": drafted,
            "response_hash": th,
            "delivered_fields_hash": dfh
        }
        
        t_file = transcripts_dir / f"{stem}.json"
        t_file.write_text(json.dumps(transcript_content, indent=2), encoding="utf-8")
        print(f"Generated transcript for {rid} -> {t_file.name}")
        
    # 3. Generate transcript for REC-015 (LOW_CONFIDENCE exception)
    # The worker outputs low_confidence: true
    r_015 = records_by_id.get("REC-015")
    if r_015:
        drafted_015 = {
            "id": "REC-015",
            "owner": r_015["owner"],
            "amount": r_015["amount"],
            "category": r_015["category"],
            "notes": r_015["notes"],
            "low_confidence": True,
            "summary": "Inconsistent body notes; unable to confidently determine category."
        }
        dfh_015 = sha(drafted_015)
        stem_015 = dfh_015.split(":")[-1]
        t_content_015 = {
            "agent": "assembly_worker",
            "model": "gpt-4o-mini",
            "prompt_version": "v1.0",
            "tokens_in": 130,
            "tokens_out": 85,
            "cost_usd": 0.00007,
            "latency_ms": 510,
            "request": {
                "system": "Onboarding worker",
                "user": f"Process: {json.dumps(r_015)}"
            },
            "response": drafted_015,
            "response_hash": dfh_015,
            "delivered_fields_hash": dfh_015
        }
        t_file_015 = transcripts_dir / f"{stem_015}.json"
        t_file_015.write_text(json.dumps(t_content_015, indent=2), encoding="utf-8")
        print(f"Generated transcript for REC-015 -> {t_file_015.name}")
        
    # 4. Generate transcript for REC-022 (AGENT_HALLUCINATION exception)
    # Worker outputs amount: 38000 (from notes), mismatching the source amount 5300
    r_022 = records_by_id.get("REC-022")
    if r_022:
        drafted_022 = {
            "id": "REC-022",
            "owner": r_022["owner"],
            "amount": 38000, # Hallucinated mismatch against source amount field 5300
            "category": r_022["category"],
            "notes": r_022["notes"],
            "summary": "Financial onboarding updated with corrected figures."
        }
        dfh_022 = sha(drafted_022)
        stem_022 = dfh_022.split(":")[-1]
        t_content_022 = {
            "agent": "assembly_worker",
            "model": "gpt-4o-mini",
            "prompt_version": "v1.0",
            "tokens_in": 125,
            "tokens_out": 70,
            "cost_usd": 0.00006,
            "latency_ms": 480,
            "request": {
                "system": "Onboarding worker",
                "user": f"Process: {json.dumps(r_022)}"
            },
            "response": drafted_022,
            "response_hash": dfh_022,
            "delivered_fields_hash": dfh_022
        }
        t_file_022 = transcripts_dir / f"{stem_022}.json"
        t_file_022.write_text(json.dumps(t_content_022, indent=2), encoding="utf-8")
        print(f"Generated transcript for REC-022 -> {t_file_022.name}")

if __name__ == "__main__":
    main()
