import re
from typing import Any, Dict, List, Optional
from Engine.detectors.base_detector import BaseBugDetector
from Engine.security.hardener import QueryHardener

class SecurityInjectionDetector(BaseBugDetector):
    """Detects potential SQL injection patterns, unsafe string concatenation, or unparameterized dynamic filters."""

    detector_name = "SecurityInjectionDetector"

    _DANGEROUS_PATTERNS = [
        re.compile(r"([';])\s*(?:OR|AND)\s+['\"]?\d+['\"]?\s*=\s*['\"]?\d+", re.IGNORECASE),
        re.compile(r"UNION\s+ALL\s+SELECT", re.IGNORECASE),
        re.compile(r"exec\s*\(|execute\s*\(", re.IGNORECASE),
        re.compile(r"DROP\s+TABLE|TRUNCATE\s+TABLE", re.IGNORECASE),
    ]

    def detect(
        self,
        parsed_steps: List[Dict[str, Any]],
        step_trace: List[Dict[str, Any]],
        db_connection: Any = None,
        *args,
        **kwargs,
    ) -> Optional[Dict[str, Any]]:

        hardener = QueryHardener()

        for step in self.as_dict_list(step_trace):
            sql = self.step_sql(step)
            if not sql:
                continue

            for pattern in self._DANGEROUS_PATTERNS:
                if pattern.search(sql):
                    security_report = hardener.get_security_recommendation(sql)
                    return self.report(
                        bug_type="Potential SQL Injection / Unsafe Query",
                        severity="Critical",
                        confidence="high",
                        suspicious_step_id=step.get("step_id"),
                        scope=step.get("scope"),
                        description=(
                            "The query contains patterns often associated with SQL injection vulnerabilities "
                            "or destructive administrative commands (e.g., DROP/TRUNCATE)."
                        ),
                        evidence={
                            "matched_sql": sql,
                            "hardened_sql": security_report.get("hardened_sql"),
                            "extracted_parameters": security_report.get("extracted_parameters")
                        },
                        suggested_fix="Use parameterized queries and restrict user input directly concatenated into SQL strings. ECHO has automatically generated a hardened parameterized version.",
                    )

        return None
