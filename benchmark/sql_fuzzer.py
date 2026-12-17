"""ECHO SQL Fuzzer: Generates thousands of synthetic SQL queries with syntax,
logical, and semantic errors for robust testing and detection.
"""

import json
import random
from pathlib import Path
from typing import Any, Dict, List
import sqlglot
from sqlglot import expressions as exp

OUTPUT_DIR = Path(__file__).parent / "fuzzed"
OUTPUT_DIR.mkdir(exist_ok=True, parents=True)
OUTPUT_FILE = OUTPUT_DIR / "fuzzed_cases.json"

BASE_QUERIES = [
    "SELECT id, name, email FROM users WHERE age > 20 ORDER BY name LIMIT 5",
    "SELECT u.name, SUM(o.total) AS t FROM customers u JOIN orders o ON u.id = o.customer_id GROUP BY u.name HAVING SUM(o.total) > 10",
    "SELECT status, COUNT(*) FROM orders WHERE total BETWEEN 1 AND 99 GROUP BY status ORDER BY 2 DESC LIMIT 5",
    "WITH t AS (SELECT id, age FROM users) SELECT id FROM t WHERE age IS NOT NULL",
    "SELECT name FROM users WHERE id IN (SELECT customer_id FROM orders WHERE status = 'done')",
    "UPDATE users SET email = 'x' WHERE id = 1",
    "DELETE FROM orders WHERE total < 0",
    "INSERT INTO users (id, name) VALUES (1, 'a')",
]

ERROR_TYPES = [
    "missing_comma",
    "missing_from",
    "invalid_operator",
    "unclosed_string",
    "missing_paren",
    "clause_order",
    "null_comparison",
    "aggregate_in_where",
    "contradictory_and",
    "integer_division",
]

def fuzz_query(sql: str, rng: random.Random) -> List[Dict[str, Any]]:
    cases = []
    tokens = sql.split()
    if len(tokens) < 3:
        return cases

    # 1. Missing comma mutation
    if "," not in sql and len(tokens) > 4:
        # remove a comma or join words
        mutated = sql.replace("id, name", "id name").replace("status, count", "status count")
        if mutated != sql:
            cases.append({"id": f"fuzz_comma_{rng.randint(1000,9999)}", "bug": "missing_comma", "sql": mutated})

    # 2. Invalid operator mutation
    mutated = sql.replace("=", "===").replace("!=", "=!")
    if mutated != sql:
        cases.append({"id": f"fuzz_op_{rng.randint(1000,9999)}", "bug": "invalid_operator", "sql": mutated})

    # 3. NULL comparison mutation
    if "IS NULL" in sql:
        mutated = sql.replace("IS NULL", "= NULL")
        cases.append({"id": f"fuzz_null_{rng.randint(1000,9999)}", "bug": "null_comparison", "sql": mutated})

    # 4. Unclosed string mutation
    if "'" in sql:
        parts = sql.split("'")
        if len(parts) >= 3:
            mutated = parts[0] + "'" + parts[1] + (parts[2] if len(parts) > 2 else "")
            cases.append({"id": f"fuzz_str_{rng.randint(1000,9999)}", "bug": "unclosed_string", "sql": mutated})

    # 5. Clause order mutation
    if "ORDER BY" in sql and "WHERE" in sql:
        # put order before where incorrectly
        parts = sql.split("WHERE")
        if len(parts) == 2:
            mutated = f"{parts[0]} WHERE {parts[1].split('ORDER BY')[0]} ORDER BY {parts[1].split('ORDER BY')[1]}" if "ORDER BY" in parts[1] else sql
            # force wrong order
            mutated = sql.replace("WHERE", "ORDER BY... WHERE").replace("ORDER BY", "", 1)
            # simpler approach
            mutated = "SELECT * FROM users ORDER BY name WHERE age > 20"
            cases.append({"id": f"fuzz_clause_{rng.randint(1000,9999)}", "bug": "clause_order", "sql": mutated})

    return cases

def generate_fuzzed_dataset(target_count: int = 1000) -> List[Dict[str, Any]]:
    rng = random.Random(42)
    all_cases = []

    # Generate variations
    while len(all_cases) < target_count:
        base = rng.choice(BASE_QUERIES)
        fuzzes = fuzz_query(base, rng)
        for f in fuzzes:
            if f not in all_cases:
                all_cases.append(f)
        # Add some random token swaps
        toks = base.split()
        if len(toks) > 3:
            i, j = rng.sample(range(len(toks)), 2)
            toks[i], toks[j] = toks[j], toks[i]
            mutated_sql = " ".join(toks)
            all_cases.append({
                "id": f"fuzz_rand_{len(all_cases)+1:04d}",
                "bug": "synthetic_fuzz",
                "sql": mutated_sql
            })
        if len(all_cases) >= target_count:
            break

    return all_cases[:target_count]

def main():
    print("Generating massive fuzzed SQL dataset...")
    cases = generate_fuzzed_dataset(1500)
    with OUTPUT_FILE.open("w", encoding="utf-8") as f:
        json.dump(cases, f, indent=4, ensure_ascii=False)
    print(f"Successfully generated {len(cases)} fuzzed cases at {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
