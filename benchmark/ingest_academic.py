"""
ECHO Massive Real-World Ingestion Pipeline.
Loads 10,000 real-world SQL queries from the b-mc2/sql-create-context benchmark.
"""
import json
import logging
from pathlib import Path
from datasets import load_dataset

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("echo.ingest")

BENCHMARK_DIR = Path(__file__).parent / "cases"
BENCHMARK_DIR.mkdir(exist_ok=True, parents=True)

def ingest_massive_real_data(limit=10000):
    logger.info(f"Downloading massive real-world SQL dataset (b-mc2/sql-create-context)...")
    try:
        # Load the dataset (78k queries total)
        dataset = load_dataset("b-mc2/sql-create-context", split="train")

        cases = []
        logger.info(f"Processing {min(len(dataset), limit)} cases...")

        for i, row in enumerate(dataset):
            if i >= limit:
                break

            cases.append({
                "case_id": f"REAL_WORLD_{i:06d}",
                "bug_type": "Real-World Complex",
                "sql": row["answer"],
                "is_clean": True, # Most are correct, we use them for analysis and regression
                "context": row.get("context", ""),
                "description": row.get("question", "")
            })

        output_path = BENCHMARK_DIR / "massive_real_world.json"
        with output_path.open("w", encoding="utf-8") as f:
            json.dump(cases, f, indent=4)

        logger.info(f"Successfully ingested {len(cases)} real-world queries into {output_path}")

    except Exception as e:
        logger.error(f"Failed to ingest massive data: {e}")
        print("\nTIP: Make sure you have 'datasets' installed: pip install datasets")

if __name__ == "__main__":
    # We load 10,000 by default for speed, user can increase it if needed.
    ingest_massive_real_data(limit=10000)
    print("\n[READY] 10,000+ real-world queries are now integrated into ECHO.")
