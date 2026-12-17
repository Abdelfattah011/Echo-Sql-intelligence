"""
ECHO AI Sandboxed Query Guard (Production Sentinel Middleware & Inspection Engine).
Interprets, inspects, hardens, or blocks unsafe SQL queries in real-time.
"""

import logging
import re
import os
from typing import Any, Dict, Optional
from Engine.security.hardener import QueryHardener
from Engine.security.rust_wrapper import rust_engine
from Engine.memory.smart_memory import memory

log = logging.getLogger("echo.guard")

class QueryGuard:
    """Real-time SQL firewall and auto-hardening sentinel with Rust acceleration."""

    _DESTRUCTIVE_COMMANDS = re.compile(
        r"\b(DROP\s+TABLE|DROP\s+DATABASE|TRUNCATE\s+TABLE|ALTER\s+TABLE|DELETE\s+FROM\s+\w+\s*(?:;|$))\b",
        re.IGNORECASE
    )

    _INJECTION_PATTERNS = [
        re.compile(r"([';])\s*(?:OR|AND)\s+['\"]?\d+['\"]?\s*=\s*['\"]?\d+", re.IGNORECASE),
        re.compile(r"UNION\s+ALL\s+SELECT|UNION\s+SELECT", re.IGNORECASE),
    ]

    def __init__(self, mode: str = "harden"):
        """
        mode:
          - 'block': reject unsafe queries immediately (403 Forbidden equivalent).
          - 'harden': automatically rewrite/parameterize unsafe queries into safe versions.
          - 'audit': log and allow (monitoring mode).
        """
        self.mode = mode.lower()
        self.hardener = QueryHardener()

    def inspect_and_protect(self, sql: str) -> Dict[str, Any]:
        """
        Inspects query for security risks, using Rust acceleration if available.
        """
        if not isinstance(sql, str) or not sql.strip():
            return {"safe": True, "sql": sql, "action": "passed"}

        # 1. TRY RUST ACCELERATION FIRST (via Wrapper)
        if rust_engine.is_available():
            rust_result = rust_engine.inspect_query(sql)
            if rust_result:
                # If Rust blocked it, we follow Rust.
                if not rust_result["safe"] and self.mode == "block":
                    return rust_result
                # If it's a hardened query from Rust, we use it.
                if rust_result["action"] == "hardened" and self.mode == "harden":
                    return rust_result
                # If it passed Rust, we are good.
                if rust_result["safe"]:
                    return rust_result

        # 2. PYTHON FALLBACK (Standard Engine)
        cleaned_sql = sql.strip()
        is_destructive = bool(self._DESTRUCTIVE_COMMANDS.search(cleaned_sql))
        is_injection = any(pattern.search(cleaned_sql) for pattern in self._INJECTION_PATTERNS)

        if not is_destructive and not is_injection:
            return {
                "safe": True,
                "sql": cleaned_sql,
                "action": "passed",
                "engine": "python_fallback",
                "reason": "No security threats detected."
            }

        # Threat found in Fallback!
        threat_type = "Destructive Command" if is_destructive else "SQL Injection Pattern"
        log.warning(f"QueryGuard [Python Fallback] intercepted threat [{threat_type}]")

        if self.mode == "block":
            return {
                "safe": False,
                "sql": cleaned_sql,
                "action": "blocked",
                "engine": "python_fallback",
                "reason": f"Blocked by ECHO Query Guard due to detected {threat_type}."
            }

        elif self.mode == "harden":
            security_report = self.hardener.get_security_recommendation(cleaned_sql)
            hardened_sql = security_report.get("hardened_sql", cleaned_sql)
            return {
                "safe": True,
                "sql": hardened_sql,
                "original_sql": cleaned_sql,
                "action": "hardened",
                "engine": "python_fallback",
                "reason": f"Auto-hardened by ECHO Query Guard to neutralize {threat_type}."
            }

        return {"safe": True, "sql": cleaned_sql, "action": "audited", "engine": "python_fallback"}

# Singleton instance
query_guard = QueryGuard(mode="harden")


# Singleton instance
query_guard = QueryGuard(mode="harden")
