"""
ECHO Schema Drift & Delta Predictor.
Tracks database schema snapshots, detects schema drift (column type mismatches, dropped columns, missing tables),
and warns developers before query execution or commit.
"""

import sqlite3
import logging
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import sqlglot
from sqlglot import expressions as exp

log = logging.getLogger("echo.schema_drift")

class SchemaDriftPredictor:
    """Tracks schema versions and detects drift between expected query schemas and live database schemas."""

    def __init__(self, db_path: str = "memory/schema_snapshots.db"):
        base_dir = Path(__file__).resolve().parents[2]
        self.db_path = base_dir / db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._init_db()

    def _init_db(self):
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS schema_snapshots (
                    table_name TEXT PRIMARY KEY,
                    columns_json TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def snapshot_table(self, conn: Any, table_name: str) -> List[Dict[str, str]]:
        """Extracts live column names and types from DuckDB/PostgreSQL connection."""
        columns = []
        try:
            cursor = conn.execute(f"DESCRIBE {table_name}")
            rows = cursor.fetchall()
            for row in rows:
                # DuckDB describe format: (column_name, column_type, null, default, ...)
                if len(row) >= 2:
                    columns.append({"name": str(row[0]), "type": str(row[1])})
        except Exception as exc:
            log.warning(f"Could not snapshot table {table_name}: {exc}")
        return columns

    def update_snapshot(self, conn: Any, table_names: List[str]) -> Dict[str, Any]:
        """Takes snapshots of specified tables and stores them."""
        changes = {}
        for tname in table_names:
            new_cols = self.snapshot_table(conn, tname)
            if not new_cols:
                continue
            new_json = json.dumps(new_cols, sort_keys=True)

            cursor = self.conn.execute("SELECT columns_json FROM schema_snapshots WHERE table_name = ?", (tname,))
            row = cursor.fetchone()

            if row is None:
                changes[tname] = {"status": "created", "columns": new_cols}
            else:
                old_json = row[0]
                if old_json != new_json:
                    changes[tname] = {"status": "drifted", "old": json.loads(old_json), "new": new_cols}
                else:
                    changes[tname] = {"status": "unchanged"}

            with self.conn:
                self.conn.execute("""
                    INSERT INTO schema_snapshots (table_name, columns_json, updated_at)
                    VALUES (?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(table_name) DO UPDATE SET
                        columns_json = excluded.columns_json,
                        updated_at = CURRENT_TIMESTAMP
                """, (tname, new_json))

        return changes

    def detect_query_drift(self, sql: str, conn: Any) -> List[Dict[str, Any]]:
        """
        Analyzes a SQL query, extracts referenced tables and columns,
        and checks against live database schema snapshots for drift or missing elements.
        """
        drifts = []
        try:
            ast = sqlglot.parse_one(sql, read="duckdb")
            tables = {t.name for t in ast.find_all(exp.Table) if t.name}

            # Update/Fetch snapshots for referenced tables
            self.update_snapshot(conn, list(tables))

            for tname in tables:
                cursor = self.conn.execute("SELECT columns_json FROM schema_snapshots WHERE table_name = ?", (tname,))
                row = cursor.fetchone()
                if not row:
                    continue
                live_cols = {c["name"].lower(): c["type"] for c in json.loads(row[0])}

                # Find columns referenced in query for this table
                for col in ast.find_all(exp.Column):
                    if col.table and col.table.lower() != tname.lower():
                        continue
                    cname = col.name.lower()
                    if cname and cname != "*" and cname not in live_cols:
                        drifts.append({
                            "table": tname,
                            "column": col.name,
                            "issue": "Missing Column / Schema Drift",
                            "message": f"Column '{col.name}' referenced in query does not exist in table '{tname}' (Schema Drift detected)."
                        })
        except Exception as exc:
            log.warning(f"Query drift detection failed: {exc}")

        return drifts

# Singleton instance
schema_drift = SchemaDriftPredictor()
