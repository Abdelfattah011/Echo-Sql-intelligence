"""Curated Real-World SQL Bug Dataset for ECHO.
Based on NL2SQL-BUGs and common real-world SQL anti-patterns.
"""

import json
from pathlib import Path

CASES_DIR = Path(__file__).parent / "cases"
CASES_DIR.mkdir(exist_ok=True, parents=True)
OUTPUT_FILE = CASES_DIR / "real_world_bugs.json"

REAL_WORLD_CASES = [
    # 1. Semantic: Unnecessary DISTINCT
    {
        "case_id": "real_semantic_01",
        "bug_type": "Unnecessary DISTINCT",
        "sql": "SELECT DISTINCT u.id, u.name FROM users u JOIN orders o ON u.id = o.customer_id;",
        "is_clean": False,
        "description": "Using DISTINCT to mask duplicate rows caused by an un-aggregated one-to-many join."
    },
    # 2. Semantic: Incomplete Group By
    {
        "case_id": "real_semantic_02",
        "bug_type": "Non-grouped column",
        "sql": "SELECT department_id, name, AVG(salary) FROM employees GROUP BY department_id;",
        "is_clean": False,
        "description": "Column 'name' appears in SELECT but is not in GROUP BY."
    },
    # 3. Logic: BETWEEN boundary issue
    {
        "case_id": "real_logic_01",
        "bug_type": "Reversed BETWEEN",
        "sql": "SELECT * FROM orders WHERE total BETWEEN 1000 AND 100;",
        "is_clean": False,
        "description": "BETWEEN bounds are reversed, yielding an empty result set."
    },
    # 4. Logic: Null comparison
    {
        "case_id": "real_logic_02",
        "bug_type": "NULL Comparison",
        "sql": "SELECT * FROM users WHERE email = NULL;",
        "is_clean": False,
        "description": "Comparing to NULL with '=' always yields UNKNOWN (no rows)."
    },
    # 5. Semantic: Type Mismatch in Join
    {
        "case_id": "real_semantic_03",
        "bug_type": "Key Type Mismatch",
        "sql": "SELECT * FROM orders o JOIN customers_text c ON o.customer_id = c.customer_id;",
        "is_clean": False,
        "description": "Integer key joined to a text key causing full scans or silent cast failures."
    },
    # 6. Logic: Contradictory AND
    {
        "case_id": "real_logic_03",
        "bug_type": "Contradictory AND",
        "sql": "SELECT * FROM employees WHERE department = 'IT' AND department = 'HR';",
        "is_clean": False,
        "description": "Column cannot have two different values simultaneously for a single row."
    },
    # 7. Semantic: Aggregate in WHERE
    {
        "case_id": "real_semantic_04",
        "bug_type": "Aggregate in WHERE",
        "sql": "SELECT department_id, COUNT(*) FROM employees WHERE COUNT(*) > 5 GROUP BY department_id;",
        "is_clean": False,
        "description": "Aggregate function used in WHERE instead of HAVING."
    },
    # 8. Semantic: Missing FROM Clause
    {
        "case_id": "real_syntax_01",
        "bug_type": "Missing FROM",
        "sql": "SELECT id, name employees WHERE salary > 50000;",
        "is_clean": False,
        "description": "Table name mistakenly placed in the projection list without FROM."
    },
    # 9. Syntax: Invalid Operator
    {
        "case_id": "real_syntax_02",
        "bug_type": "Invalid Operator",
        "sql": "SELECT * FROM products WHERE price === 100;",
        "is_clean": False,
        "description": "JavaScript-style triple equals used instead of SQL '='."
    },
    # 10. Syntax: Missing Commas
    {
        "case_id": "real_syntax_03",
        "bug_type": "Missing Comma",
        "sql": "SELECT id name email FROM users;",
        "is_clean": False,
        "description": "Space-separated column list without required commas."
    }
]

def main():
    with OUTPUT_FILE.open("w", encoding="utf-8") as f:
        json.dump(REAL_WORLD_CASES, f, indent=4, ensure_ascii=False)
    print(f"Saved {len(REAL_WORLD_CASES)} real-world SQL bug cases to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
