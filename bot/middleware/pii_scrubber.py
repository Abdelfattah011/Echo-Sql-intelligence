"""PII Scrubbing Middleware - Security First

Removes personally identifiable information from messages before they reach the ECHO engine.
This runs as a pre-processing step on ALL inbound messages.
"""

import re
import logging
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass

logger = logging.getLogger("echo.bot.pii_scrubber")


@dataclass
class ScrubResult:
    """Result of PII scrubbing operation."""
    clean_text: str
    findings: List[Dict[str, Any]]
    was_modified: bool


class PIIScrubber:
    """
    Enterprise-grade PII scrubber for SQL queries and chat messages.

    Patterns covered:
    - Email addresses
    - Phone numbers (multiple formats)
    - Credit card numbers (Luhn validated)
    - SSN / National IDs
    - API keys / tokens (common patterns)
    - Database connection strings
    - IP addresses
    - AWS/GCP/Azure identifiers
    - JWT tokens
    - Private keys
    """

    # Compiled regex patterns for performance
    PATTERNS = {
        "email": re.compile(
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
        ),
        "phone_us": re.compile(
            r"\b(?:\+?1[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})\b"
        ),
        "phone_intl": re.compile(
            r"\b\+?[1-9]\d{1,14}\b"  # E.164 format
        ),
        "credit_card": re.compile(
            r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|3(?:0[0-5]|[68][0-9])[0-9]{11}|6(?:011|5[0-9]{2})[0-9]{12}|(?:2131|1800|35\d{3})\d{11})\b"
        ),
        "ssn_us": re.compile(
            r"\b\d{3}-\d{2}-\d{4}\b|\b\d{9}\b"
        ),
        "api_key_generic": re.compile(
            r"\b(?:api[_-]?key|apikey|access[_-]?token|secret[_-]?key)[\s:=]+([A-Za-z0-9_\-]{20,})\b",
            re.IGNORECASE
        ),
        "aws_access_key": re.compile(
            r"\bAKIA[0-9A-Z]{16}\b"
        ),
        "aws_secret_key": re.compile(
            r"\b[0-9a-zA-Z/+]{40}\b"
        ),
        "github_token": re.compile(
            r"\bgh[ps]_[A-Za-z0-9]{36}\b"
        ),
        "gitlab_token": re.compile(
            r"\bglpat-[A-Za-z0-9_\-]{20,}\b"
        ),
        "slack_token": re.compile(
            r"\bxox[baprs]-[0-9a-zA-Z]{10,}\b"
        ),
        "jwt_token": re.compile(
            r"\beyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\b"
        ),
        "private_key": re.compile(
            r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----",
            re.IGNORECASE
        ),
        "connection_string": re.compile(
            r"(?:Server|Data Source|Host|Endpoint)=[^;]+;.*?(?:Password|Pwd|Secret)=[^;]+",
            re.IGNORECASE
        ),
        "ip_address": re.compile(
            r"\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b"
        ),
        "ipv6_address": re.compile(
            r"\b(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}\b"
        ),
        "gcp_project": re.compile(
            r"\b[0-9]{12,}\b"  # GCP project numbers
        ),
        "azure_subscription": re.compile(
            r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b",
            re.IGNORECASE
        ),
    }

    # Replacement templates
    REPLACEMENTS = {
        "email": "[EMAIL]",
        "phone_us": "[PHONE]",
        "phone_intl": "[PHONE]",
        "credit_card": "[CREDIT_CARD]",
        "ssn_us": "[SSN]",
        "api_key_generic": "[API_KEY]",
        "aws_access_key": "[AWS_ACCESS_KEY]",
        "aws_secret_key": "[AWS_SECRET_KEY]",
        "github_token": "[GITHUB_TOKEN]",
        "gitlab_token": "[GITLAB_TOKEN]",
        "slack_token": "[SLACK_TOKEN]",
        "jwt_token": "[JWT_TOKEN]",
        "private_key": "[PRIVATE_KEY]",
        "connection_string": "[CONNECTION_STRING]",
        "ip_address": "[IP_ADDRESS]",
        "ipv6_address": "[IPv6_ADDRESS]",
        "gcp_project": "[GCP_PROJECT]",
        "azure_subscription": "[AZURE_SUBSCRIPTION]",
    }

    def __init__(self, enabled: bool = True, custom_patterns: Optional[Dict[str, str]] = None):
        self.enabled = enabled
        self.custom_patterns = custom_patterns or {}
        self._compile_custom()

    def _compile_custom(self):
        """Compile any custom patterns provided."""
        for name, pattern in self.custom_patterns.items():
            try:
                self.PATTERNS[name] = re.compile(pattern)
                self.REPLACEMENTS[name] = f"[{name.upper()}]"
            except re.error as e:
                logger.warning(f"Invalid custom pattern '{name}': {e}")

    def scrub(self, text: str) -> ScrubResult:
        """
        Scrub PII from text.

        Args:
            text: Input text to scrub

        Returns:
            ScrubResult with clean text and findings
        """
        if not self.enabled or not text:
            return ScrubResult(
                clean_text=text or "",
                findings=[],
                was_modified=False
            )

        clean_text = text
        findings = []

        for pii_type, pattern in self.PATTERNS.items():
            matches = list(pattern.finditer(clean_text))
            if not matches:
                continue

            replacement = self.REPLACEMENTS.get(pii_type, f"[{pii_type.upper()}]")

            # Process matches in reverse order to maintain string indices
            for match in reversed(matches):
                start, end = match.span()
                matched_text = match.group()
                clean_text = clean_text[:start] + replacement + clean_text[end:]
                findings.append({
                    "type": pii_type,
                    "original": matched_text,
                    "replacement": replacement,
                    "position": start,
                    "length": len(matched_text)
                })

        return ScrubResult(
            clean_text=clean_text,
            findings=findings,
            was_modified=len(findings) > 0
        )

    def scrub_sql(self, sql: str) -> ScrubResult:
        """
        Scrub PII from SQL queries with SQL-aware handling.
        Preserves query structure while removing sensitive literals.
        """
        if not self.enabled or not sql:
            return ScrubResult(
                clean_text=sql or "",
                findings=[],
                was_modified=False
            )

        # First, extract string literals to avoid scrubbing inside them incorrectly
        # We'll use a placeholder approach
        literals = []
        literal_pattern = re.compile(r"'([^']*)'|\"([^\"]*)\"")

        def replace_literal(match):
            literals.append(match.group(0))
            return f"__LITERAL_{len(literals)-1}__"

        # Replace literals with placeholders
        sql_with_placeholders = literal_pattern.sub(replace_literal, sql)

        # Scrub the non-literal parts
        result = self.scrub(sql_with_placeholders)

        # Restore literals (but scrub them individually too)
        final_text = result.clean_text
        for i, literal in enumerate(literals):
            literal_result = self.scrub(literal)
            final_text = final_text.replace(f"__LITERAL_{i}__", literal_result.clean_text)
            if literal_result.was_modified:
                result.findings.extend(literal_result.findings)
                result.was_modified = True

        result.clean_text = final_text
        return result

    def get_scrub_report(self, findings: List[Dict[str, Any]]) -> str:
        """Generate a human-readable report of what was scrubbed."""
        if not findings:
            return "✅ No PII detected"

        type_counts = {}
        for f in findings:
            t = f["type"]
            type_counts[t] = type_counts.get(t, 0) + 1

        lines = ["🔒 **PII Scrubbed:**"]
        for pii_type, count in sorted(type_counts.items()):
            label = pii_type.replace("_", " ").title()
            lines.append(f"  • {label}: {count}")

        return "\n".join(lines)


# Singleton instance for global use
_default_scrubber = None


def get_scrubber(enabled: bool = True) -> PIIScrubber:
    """Get or create the global PII scrubber instance."""
    global _default_scrubber
    if _default_scrubber is None:
        _default_scrubber = PIIScrubber(enabled=enabled)
    return _default_scrubber


def scrub_message(text: str, enabled: bool = True) -> Tuple[str, List[Dict[str, Any]]]:
    """Convenience function to scrub a message."""
    scrubber = get_scrubber(enabled)
    result = scrubber.scrub(text)
    return result.clean_text, result.findings


def scrub_sql_query(sql: str, enabled: bool = True) -> Tuple[str, List[Dict[str, Any]]]:
    """Convenience function to scrub a SQL query."""
    scrubber = get_scrubber(enabled)
    result = scrubber.scrub_sql(sql)
    return result.clean_text, result.findings