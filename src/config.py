import os
import hashlib

# Environment Variables
CASE_ID = os.getenv("CASE_ID", "CEDX-7F3A")
REPLAY_LLM = os.getenv("REPLAY_LLM", "true").lower() == "true"
SEED_DIR = os.getenv("SEED_DIR", "seed")
PIPELINE_NOW = os.getenv("PIPELINE_NOW", "2026-06-26")

# Per-record ceilings
try:
    MAX_COST_USD_PER_RECORD = float(os.getenv("MAX_COST_USD_PER_RECORD", "0.02"))
except ValueError:
    MAX_COST_USD_PER_RECORD = 0.02

try:
    MAX_STEPS_PER_RECORD = int(os.getenv("MAX_STEPS_PER_RECORD", "10"))
except ValueError:
    MAX_STEPS_PER_RECORD = 10

# LLM Keys/Configuration
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "")

# Compute CASE_ID amendment
def compute_amendment(case_id: str):
    h = hashlib.sha256(case_id.encode("utf-8")).hexdigest().lower()
    roles = ["risk_officer", "legal_counsel", "compliance", "finance_controller"]
    r = roles[int(h[0], 16) % 4]
    t = 10000 + (int(h[1:3], 16) % 50) * 1000
    return r, t

AMENDMENT_ROLE, AMENDMENT_THRESHOLD = compute_amendment(CASE_ID)

# Token Pricing Table (USD per 1,000,000 tokens)
MODEL_PRICING = {
    # Cheap models
    "gpt-4o-mini": {"input": 0.150, "output": 0.600},
    "claude-3-5-haiku": {"input": 0.800, "output": 4.000},
    "gemini-1.5-flash": {"input": 0.075, "output": 0.300},
    
    # Strong models
    "gpt-4o": {"input": 5.000, "output": 15.000},
    "claude-3-5-sonnet": {"input": 3.000, "output": 15.000},
    "gemini-1.5-pro": {"input": 1.250, "output": 5.000},
}

def get_cost(model: str, tokens_in: int, tokens_out: int) -> float:
    # Use gpt-4o-mini as default pricing if unknown
    price = MODEL_PRICING.get(model, MODEL_PRICING["gpt-4o-mini"])
    cost_in = (tokens_in or 0) * (price["input"] / 1_000_000)
    cost_out = (tokens_out or 0) * (price["output"] / 1_000_000)
    return cost_in + cost_out
