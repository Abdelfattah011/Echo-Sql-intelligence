"""GitHub Webhook Handler - Proactive PR Analysis

Listens for GitHub Pull Request events, extracts SQL from changes,
runs ECHO analysis, and posts results as PR comments.
"""

import hashlib
import hmac
import logging
import re
import time
from typing import Dict, Any, List, Optional, Set
from dataclasses import dataclass
from pathlib import Path

from bot.config.settings import settings
from bot.services.echo_client import EchoClient, EchoAnalysisResult
from bot.services.github_client import get_github_client, GitHubClient
from bot.middleware.pii_scrubber import scrub_sql_query
from bot.middleware.audit_log import get_audit_logger, AuditEventType, AuditSeverity

logger = logging.getLogger("echo.bot.github_webhook")


@dataclass
class PRContext:
    """Context information for a Pull Request."""
    repo_full_name: str
    pr_number: int
    pr_title: str
    pr_url: str
    base_branch: str
    head_branch: str
    head_sha: str
    author: str
    changed_files: List[Dict[str, Any]]


@dataclass
class SQLExtraction:
    """A SQL query extracted from a file diff."""
    file_path: str
    sql: str
    line_start: int
    line_end: int
    context: str  # surrounding code for context


class SQLParser:
    """
    Extracts SQL queries from various file types and diff contexts.
    """

    # File extensions that may contain SQL
    SQL_EXTENSIONS = {
        ".sql", ".py", ".js", ".ts", ".java", ".go", ".rs", ".php",
        ".rb", ".cs", ".kt", ".scala", ".clj", ".hs", ".ml", ".fs",
        ".yml", ".yaml", ".json", ".xml", ".properties", ".ini"
    }

    # SQL patterns in code
    SQL_PATTERNS = [
        # Python f-strings, triple quotes
        re.compile(r'(?s)(["\']{3})(?:sql)?\s*(SELECT|WITH|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|MERGE|TRUNCATE).*?\1', re.IGNORECASE),
        # Python single/double quotes with SQL keywords
        re.compile(r'(?s)(["\'])(?:sql)?\s*(SELECT|WITH|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|MERGE|TRUNCATE).*?\1', re.IGNORECASE),
        # JavaScript template literals
        re.compile(r'(?s)`\s*(SELECT|WITH|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|MERGE|TRUNCATE).*?`', re.IGNORECASE),
        # JavaScript/TypeScript strings
        re.compile(r'(?s)(["\'])(?:sql)?\s*(SELECT|WITH|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|MERGE|TRUNCATE).*?\1', re.IGNORECASE),
        # Raw SQL in .sql files
        re.compile(r'(?s)(SELECT|WITH|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|MERGE|TRUNCATE)\b.*?(?=;|$)', re.IGNORECASE),
    ]

    # Patterns to exclude (test data, comments, etc.)
    EXCLUDE_PATTERNS = [
        re.compile(r"(?i)test[_\s]?data"),
        re.compile(r"(?i)mock"),
        re.compile(r"(?i)fixture"),
        re.compile(r"(?i)sample"),
        re.compile(r"(?i)example"),
        re.compile(r"(?i)placeholder"),
        re.compile(r"(?i)dummy"),
    ]

    @classmethod
    def is_sql_file(cls, file_path: str) -> bool:
        """Check if file extension suggests SQL content."""
        return Path(file_path).suffix.lower() in cls.SQL_EXTENSIONS

    @classmethod
    def extract_from_content(cls, content: str, file_path: str) -> List[SQLExtraction]:
        """Extract SQL queries from file content."""
        extractions = []

        if not content or len(content.strip()) < 10:
            return extractions

        # Check if this looks like a test/mock file
        if any(p.search(file_path) for p in cls.EXCLUDE_PATTERNS):
            return extractions

        lines = content.split("\n")

        for pattern in cls.SQL_PATTERNS:
            for match in pattern.finditer(content):
                sql = match.group(0).strip()

                # Clean up quotes/backticks
                sql = re.sub(r"^(['\"`]){1,3}", "", sql)
                sql = re.sub(r"(['\"`]){1,3}$", "", sql)

                # Skip if too short or looks like test data
                if len(sql) < 20:
                    continue

                if any(p.search(sql) for p in cls.EXCLUDE_PATTERNS):
                    continue

                # Calculate line numbers
                before_match = content[:match.start()]
                line_start = before_match.count("\n") + 1
                line_end = line_start + sql.count("\n")

                # Get context (5 lines before and after)
                context_start = max(0, line_start - 6)
                context_end = min(len(lines), line_end + 5)
                context = "\n".join(lines[context_start:context_end])

                extractions.append(SQLExtraction(
                    file_path=file_path,
                    sql=sql,
                    line_start=line_start,
                    line_end=line_end,
                    context=context
                ))

        # Deduplicate by SQL content
        seen = set()
        unique = []
        for ext in extractions:
            key = ext.sql.strip().lower()
            if key not in seen:
                seen.add(key)
                unique.append(ext)

        return unique

    @classmethod
    def extract_from_diff(cls, diff: str, file_path: str) -> List[SQLExtraction]:
        """Extract SQL from a git diff (only added/modified lines)."""
        # Parse diff to get added lines
        added_lines = []
        current_line = 0

        for line in diff.split("\n"):
            if line.startswith("@@"):
                # Parse hunk header: @@ -old_start,old_count +new_start,new_count @@
                match = re.search(r"\+(\d+)", line)
                if match:
                    current_line = int(match.group(1))
            elif line.startswith("+"):
                # Added line
                added_lines.append((current_line, line[1:]))
                current_line += 1
            elif not line.startswith("-"):
                # Context line
                current_line += 1

        if not added_lines:
            return []

        # Reconstruct content from added lines
        added_content = "\n".join(line for _, line in added_lines)
        return cls.extract_from_content(added_content, file_path)


class GitHubWebhookHandler:
    """
    Handles GitHub webhook events for PR analysis.
    """

    def __init__(self, echo_client: EchoClient, webhook_secret: Optional[str] = None):
        self.echo_client = echo_client
        self.webhook_secret = webhook_secret or settings.GITHUB_WEBHOOK_SECRET
        self.sql_parser = SQLParser()

    def verify_signature(self, payload: bytes, signature_header: str) -> bool:
        """Verify GitHub webhook signature."""
        if not self.webhook_secret:
            logger.warning("No GitHub webhook secret configured, skipping verification")
            return True

        if not signature_header or not signature_header.startswith("sha256="):
            return False

        expected_signature = "sha256=" + hmac.new(
            self.webhook_secret.encode("utf-8"),
            payload,
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(expected_signature, signature_header)

    async def handle_pull_request_event(
        self,
        payload: Dict[str, Any],
        echo_client: EchoClient
    ) -> Dict[str, Any]:
        """
        Handle pull_request event (opened, synchronize, reopened).

        Fetches diff, analyzes SQL, and posts results as PR comments.
        """
        action = payload.get("action")
        if action not in ("opened", "synchronize", "reopened", "ready_for_review"):
            return {"status": "ignored", "reason": f"action '{action}' not handled"}

        pr = payload.get("pull_request", {})
        repo = payload.get("repository", {})

        context = PRContext(
            repo_full_name=repo.get("full_name", ""),
            pr_number=pr.get("number", 0),
            pr_title=pr.get("title", ""),
            pr_url=pr.get("html_url", ""),
            base_branch=pr.get("base", {}).get("ref", ""),
            head_branch=pr.get("head", {}).get("ref", ""),
            head_sha=pr.get("head", {}).get("sha", ""),
            author=pr.get("user", {}).get("login", ""),
            changed_files=[]
        )

        if not settings.GITHUB_TOKEN:
            logger.warning("No GitHub token configured, skipping PR comment posting")
            return {"status": "error", "reason": "GitHub token not configured"}

        # Get diff from GitHub API
        try:
            github_client = get_github_client()
            diff_content = await github_client.get_pr_diff(
                owner=context.repo_full_name.split("/")[0],
                repo=context.repo_full_name.split("/")[1],
                pr_number=context.pr_number
            )
        except Exception as e:
            logger.error(f"Failed to fetch PR diff: {e}")
            return {"status": "error", "reason": f"Failed to fetch diff: {e}"}

        # Analyze the diff
        findings = await self.analyze_pr_diff(context, diff_content)

        # Audit log PR analysis
        audit = get_audit_logger()
        audit.log_pr_analyzed(context.pr_number, context.repo_full_name, len(findings))

        # Post results as PR comments
        try:
            github_client = get_github_client()

            # 1. Post main analysis comment
            comment_body = self.format_pr_comment(findings, context)
            await github_client.post_or_update_analysis_comment(
                owner=context.repo_full_name.split("/")[0],
                repo=context.repo_full_name.split("/")[1],
                pr_number=context.pr_number,
                analysis_body=comment_body,
                context=context
            )

            audit.log_pr_comment_posted(context.pr_number, context.repo_full_name, "analysis_summary")

            # 2. Post line-specific fix suggestions
            if findings:
                await github_client.post_line_specific_fixes(
                    owner=context.repo_full_name.split("/")[0],
                    repo=context.repo_full_name.split("/")[1],
                    pr_number=context.pr_number,
                    context=context,
                    findings=findings
                )

                audit.log_pr_comment_posted(context.pr_number, context.repo_full_name, "fix_suggestions")

            logger.info(f"Successfully posted ECHO analysis to PR #{context.pr_number}")

        except Exception as e:
            logger.error(f"Failed to post PR comments: {e}")
            return {"status": "error", "reason": f"Failed to post comments: {e}"}

        return {
            "status": "success",
            "findings_count": len(findings),
            "pr_number": context.pr_number,
            "repo": context.repo_full_name
        }

    async def analyze_pr_diff(
        self,
        context: PRContext,
        diff_content: str
    ) -> List[Dict[str, Any]]:
        """
        Analyze a PR diff for SQL issues.

        Returns list of findings formatted for PR comments.
        """
        findings = []

        # Parse the diff
        # GitHub diff format: each file starts with "diff --git a/... b/..."
        file_diffs = self._parse_diff(diff_content)

        for file_path, file_diff in file_diffs.items():
            if not self.sql_parser.is_sql_file(file_path):
                continue

            extractions = self.sql_parser.extract_from_diff(file_diff, file_path)

            for extraction in extractions:
                # Scrub PII before sending to ECHO
                clean_sql, pii_findings = scrub_sql_query(extraction.sql)

                if not clean_sql.strip():
                    continue

                try:
                    # Analyze with ECHO
                    result = await self.echo_client.investigate(clean_sql)

                    # Only report if issues found
                    if result.detected_bugs:
                        findings.append({
                            "file": file_path,
                            "line_start": extraction.line_start,
                            "line_end": extraction.line_end,
                            "sql": extraction.sql[:500] + ("..." if len(extraction.sql) > 500 else ""),
                            "verdict": result.verdict,
                            "bugs": result.detected_bugs,
                            "first_suspicious_step": result.first_suspicious_step,
                            "pii_scrubbed": len(pii_findings) > 0,
                            "pii_report": pii_findings
                        })

                except Exception as e:
                    logger.error(f"Failed to analyze SQL in {file_path}: {e}")
                    findings.append({
                        "file": file_path,
                        "line_start": extraction.line_start,
                        "line_end": extraction.line_end,
                        "sql": extraction.sql[:200],
                        "error": str(e),
                        "verdict": "analysis_failed"
                    })

        return findings

    def _parse_diff(self, diff: str) -> Dict[str, str]:
        """Parse a unified diff into file -> diff mapping."""
        files = {}
        current_file = None
        current_diff = []

        for line in diff.split("\n"):
            if line.startswith("diff --git"):
                # Save previous file
                if current_file:
                    files[current_file] = "\n".join(current_diff)

                # Extract file path: diff --git a/path b/path
                match = re.search(r"diff --git a/(.+) b/(.+)", line)
                if match:
                    current_file = match.group(2)
                    current_diff = [line]
                else:
                    current_file = None
                    current_diff = []
            elif current_file:
                current_diff.append(line)

        # Save last file
        if current_file:
            files[current_file] = "\n".join(current_diff)

        return files

    def format_pr_comment(self, findings: List[Dict[str, Any]], context: PRContext) -> str:
        """
        Format findings as a professional PR comment.
        """
        if not findings:
            return self._format_clean_comment(context)

        # Group by severity
        high_severity = [f for f in findings if any(
            b.get("severity", "").lower() == "high" for b in f.get("bugs", [])
        )]
        medium_severity = [f for f in findings if any(
            b.get("severity", "").lower() == "medium" for b in f.get("bugs", [])
        ) and f not in high_severity]
        other_severity = [f for f in findings if f not in high_severity and f not in medium_severity]

        lines = [
            f"## ◈ ECHO SQL Analysis Report",
            f"",
            f"**PR:** [{context.pr_title}]({context.pr_url}) | **Author:** @{context.author} | **Branch:** `{context.head_branch}` → `{context.base_branch}`",
            f"**Commit:** `{context.head_sha[:8]}` | **Files Analyzed:** {len(set(f['file'] for f in findings))}",
            f"",
            f"---",
            f""
        ]

        # Summary
        total_bugs = sum(len(f.get("bugs", [])) for f in findings)
        lines.append(f"### 📊 Summary: **{total_bugs} issues** found across {len(findings)} SQL queries")
        lines.append(f"")

        if high_severity:
            lines.append(f"🔴 **High Severity:** {len(high_severity)} query(ies)")
        if medium_severity:
            lines.append(f"🟡 **Medium Severity:** {len(medium_severity)} query(ies)")
        if other_severity:
            lines.append(f"🟢 **Low/Info:** {len(other_severity)} query(ies)")

        lines.append(f"")

        # Detailed findings
        for severity_group, label in [
            (high_severity, "🔴 High Severity"),
            (medium_severity, "🟡 Medium Severity"),
            (other_severity, "🟢 Other Findings")
        ]:
            if not severity_group:
                continue

            lines.append(f"### {label}")
            lines.append(f"")

            for finding in severity_group:
                lines.append(self._format_finding(finding))

        # Footer
        lines.extend([
            f"---",
            f"",
            f"*Analysis by [ECHO]({settings.ECHO_API_URL}) • ",
            f"[View in Dashboard]({settings.ECHO_API_URL}/dashboard?pr={context.pr_number}) • ",
            f"[Configure]({settings.ECHO_API_URL}/settings)*"
        ])

        return "\n".join(lines)

    def _format_finding(self, finding: Dict[str, Any]) -> str:
        """Format a single finding for PR comment."""
        file_link = f"`{finding['file']}:{finding['line_start']}-{finding['line_end']}`"
        verdict = finding.get("verdict", "unknown").replace("_", " ").title()

        bugs = finding.get("bugs", [])
        bug_types = ", ".join(set(b.get("bug_type", "Unknown") for b in bugs))

        lines = [
            f"#### {file_link}",
            f"**Verdict:** {verdict} | **Types:** {bug_types}",
            f"",
            f"```sql",
            finding.get("sql", ""),
            f"```",
            f""
        ]

        # Add bug details
        for bug in bugs[:3]:  # Limit to top 3 bugs per query
            severity = bug.get("severity", "Unknown")
            desc = bug.get("description", "")
            step = bug.get("suspicious_step_id", "")
            fix = bug.get("suggested_fix", "")

            emoji = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}.get(severity, "⚪")
            lines.append(f"{emoji} **{bug.get('bug_type', 'Issue')}** ({severity})")
            if step:
                lines.append(f"  *Step:* `{step}`")
            lines.append(f"  *Description:* {desc}")
            if fix:
                lines.append(f"  *Suggested Fix:* {fix}")
            lines.append(f"")

        if finding.get("pii_scrubbed"):
            lines.append("🔒 *PII was automatically scrubbed before analysis*")
            lines.append("")

        return "\n".join(lines)

    def _format_clean_comment(self, context: PRContext) -> str:
        """Format comment when no issues found."""
        return f"""## ◈ ECHO SQL Analysis Report

**PR:** [{context.pr_title}]({context.pr_url}) | **Author:** @{context.author} | **Branch:** `{context.head_branch}` → `{context.base_branch}`
**Commit:** `{context.head_sha[:8]}`

---

### ✅ No SQL Issues Found

ECHO analyzed all SQL queries in this PR and found no silent bugs.

*Analysis by [ECHO]({settings.ECHO_API_URL}) • [View in Dashboard]({settings.ECHO_API_URL}/dashboard?pr={context.pr_number})"""


# Singleton handler
_github_handler = None


def get_github_handler(echo_client: EchoClient = None) -> GitHubWebhookHandler:
    """Get or create the global GitHub webhook handler."""
    global _github_handler
    if _github_handler is None:
        from bot.services.echo_client import get_echo_client
        _github_handler = GitHubWebhookHandler(echo_client or get_echo_client())
    return _github_handler