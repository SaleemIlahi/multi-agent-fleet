import sys
from src.orchestrator import FleetOrchestrator
from src.config import SEED_DIR, CASE_ID, AMENDMENT_ROLE, AMENDMENT_THRESHOLD

def main():
    print(f"AMENDMENT: role={AMENDMENT_ROLE} threshold={AMENDMENT_THRESHOLD}")
    
    # Run the orchestrator on SEED_DIR
    orchestrator = FleetOrchestrator(seed_dir=SEED_DIR)
    orchestrator.run_pipeline()

if __name__ == "__main__":
    main()
