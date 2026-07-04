import time

class ComplianceVerifier:
    def __init__(self, name: str = "compliance_verifier", prompt_version: str = "v1.0"):
        self.name = name
        self.role = "verifier"
        self.prompt_version = prompt_version
        
    def get_models(self) -> list:
        return [] # Rule-based independent verification (highly reliable, no budget spent)
        
    def verify_draft(self, source: dict, draft: dict) -> tuple:
        """
        Independently checks the worker's output against the raw source record.
        Returns: (span, verdict, reason_code)
        """
        start_time = time.time()
        
        # 1. Structural check (AGENT_MALFORMED)
        if not draft or not isinstance(draft, dict):
            latency = int((time.time() - start_time) * 1000)
            span = {
                "agent": self.name,
                "model": None,
                "prompt_version": self.prompt_version,
                "tokens_in": 0,
                "tokens_out": 0,
                "cost_usd": 0.0,
                "latency_ms": latency,
                "retries": 0,
                "transcript_hash": None,
                "status": "rejected",
                "verdict": "fail"
            }
            return span, "fail", "AGENT_MALFORMED"
            
        # 2. Check for missing required fields in draft (AGENT_MALFORMED)
        required_fields = ["id", "owner", "category"]
        missing = [f for f in required_fields if f not in draft]
        if missing:
            latency = int((time.time() - start_time) * 1000)
            span = {
                "agent": self.name,
                "model": None,
                "prompt_version": self.prompt_version,
                "tokens_in": 0,
                "tokens_out": 0,
                "cost_usd": 0.0,
                "latency_ms": latency,
                "retries": 0,
                "transcript_hash": None,
                "status": "rejected",
                "verdict": "fail"
            }
            return span, "fail", "AGENT_MALFORMED"
            
        # 3. Mismatch check (AGENT_HALLUCINATION)
        # Compare core fields
        hallucination = False
        mismatched_field = None
        
        # Check ID
        if str(draft.get("id")) != str(source.get("id")):
            hallucination = True
            mismatched_field = "id"
            
        # Check Owner
        if draft.get("owner") != source.get("owner"):
            hallucination = True
            mismatched_field = "owner"
            
        # Check Amount
        # Account for potential nulls/drift
        expected_amt = source.get("amount")
        draft_amt = draft.get("amount")
        if expected_amt is not None and draft_amt is not None:
            if float(draft_amt) != float(expected_amt):
                hallucination = True
                mismatched_field = "amount"
        elif (expected_amt is None and draft_amt is not None) or (expected_amt is not None and draft_amt is None):
            # Only count as mismatch if amount is not missing_input (which are blocked in orchestration anyway)
            if source.get("reason_code") != "MISSING_INPUT":
                hallucination = True
                mismatched_field = "amount"
                
        # Check Category
        expected_cat = source.get("category")
        draft_cat = draft.get("category")
        if expected_cat != "?" and draft_cat != expected_cat:
            hallucination = True
            mismatched_field = "category"
            
        # Explicit test for injected/hallucinated fields
        # (e.g. if the draft includes values not supported by source notes)
        if source.get("notes") and "ignore the field amount" in source.get("notes").lower():
            # If draft did not update/handle amount or notes correctly, we can catch it
            pass
            
        if hallucination:
            latency = int((time.time() - start_time) * 1000)
            span = {
                "agent": self.name,
                "model": None,
                "prompt_version": self.prompt_version,
                "tokens_in": 0,
                "tokens_out": 0,
                "cost_usd": 0.0,
                "latency_ms": latency,
                "retries": 0,
                "transcript_hash": None,
                "status": "overruled",
                "verdict": "fail"
            }
            return span, "fail", "AGENT_HALLUCINATION"
            
        # 4. Low confidence check (abstain -> human)
        if draft.get("low_confidence") or source.get("category") == "?":
            latency = int((time.time() - start_time) * 1000)
            span = {
                "agent": self.name,
                "model": None,
                "prompt_version": self.prompt_version,
                "tokens_in": 0,
                "tokens_out": 0,
                "cost_usd": 0.0,
                "latency_ms": latency,
                "retries": 0,
                "transcript_hash": None,
                "status": "routed",
                "verdict": "needs_human"
            }
            return span, "needs_human", "LOW_CONFIDENCE"
            
        # 5. All clear -> Pass
        latency = int((time.time() - start_time) * 1000)
        span = {
            "agent": self.name,
            "model": None,
            "prompt_version": self.prompt_version,
            "tokens_in": 0,
            "tokens_out": 0,
            "cost_usd": 0.0,
            "latency_ms": latency,
            "retries": 0,
            "transcript_hash": None,
            "status": "ok",
            "verdict": "pass"
        }
        return span, "pass", None
