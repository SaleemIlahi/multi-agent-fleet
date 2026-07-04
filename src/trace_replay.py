import sys
import json
from pathlib import Path

def print_trace(record_id: str):
    audit_file = Path("out/audit.json")
    if not audit_file.exists():
        print(f"Error: audit file not found at {audit_file}. Run 'make demo' first.")
        sys.exit(1)
        
    try:
        audit = json.loads(audit_file.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"Error reading audit file: {e}")
        sys.exit(1)
        
    records = audit.get("records", [])
    rec = next((r for r in records if r["id"] == record_id), None)
    if not rec:
        print(f"Record {record_id} not found in audit log.")
        sys.exit(1)
        
    print(f"====================================================")
    print(f"AGENT TRACE FOR RECORD: {record_id}")
    print(f"Status: {rec.get('status')}")
    print(f"Reason: {rec.get('reason_code')} (Class: {rec.get('reason_class')})")
    print(f"====================================================")
    
    trace = rec.get("agent_trace", [])
    if not trace:
        print("No agent trace spans found for this record.")
    else:
        for idx, span in enumerate(trace):
            print(f"Step {idx+1}: [{span.get('agent')}]")
            print(f"  Model:         {span.get('model')}")
            print(f"  Prompt Ver:    {span.get('prompt_version')}")
            print(f"  Tokens (In/Out): {span.get('tokens_in')} / {span.get('tokens_out')}")
            print(f"  Cost (USD):    ${span.get('cost_usd', 0.0):.6f}")
            print(f"  Latency (ms):  {span.get('latency_ms')} ms")
            print(f"  Status:        {span.get('status')}")
            if span.get("verdict"):
                print(f"  Verdict:       {span.get('verdict')}")
            print()

def print_lineage(record_id: str):
    audit_file = Path("out/audit.json")
    if not audit_file.exists():
        print(f"Error: audit file not found. Run 'make demo' first.")
        sys.exit(1)
        
    try:
        audit = json.loads(audit_file.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
        
    records = audit.get("records", [])
    rec = next((r for r in records if r["id"] == record_id), None)
    if not rec:
        print(f"Record {record_id} not found.")
        sys.exit(1)
        
    print(f"====================================================")
    print(f"DATA LINEAGE FOR RECORD: {record_id}")
    print(f"====================================================")
    print(f"Source Format:       {rec.get('source_format')}")
    print(f"Source Version Hash: {rec.get('source_version_hash')}")
    print(f"Delivered Hash:      {rec.get('delivered_fields_hash')}")
    print(f"Transcript Hash:     {rec.get('transcript_hash')}")
    print(f"Delivered Fields:    {json.dumps(rec.get('delivered_fields'), indent=2)}")
    print(f"Approval State Trail:")
    for step in rec.get("approval_trail", []):
        reason_str = f" ({step['reason']})" if step.get("reason") else ""
        print(f"  - [{step['ts']}] {step['state']} by {step['actor']}{reason_str}")
        
    # Find matching audit events
    events = [e for e in audit.get("events", []) if e.get("record_id") == record_id]
    if events:
        print(f"\nAudit Event Log occurrences:")
        for e in events:
            print(f"  - [{e['ts']}] Seq {e['seq']}: {e['actor']} - {e['action']}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 trace_replay.py [trace|replay] [record_id]")
        sys.exit(1)
        
    cmd = sys.argv[1]
    rid = sys.argv[2]
    
    if cmd == "trace":
        print_trace(rid)
    elif cmd == "replay":
        print_lineage(rid)
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)
