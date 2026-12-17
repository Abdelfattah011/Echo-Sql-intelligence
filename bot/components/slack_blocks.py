"""ECHO Slack Bot - Astryx Design System Block Kit

Astryx-inspired Block Kit components with Meta design system aesthetics.
"""

import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum

from bot.config.settings import THEME_CONFIG, ASTRYX_TOKENS


class BlockType(str, Enum):
    SECTION = "section"
    DIVIDER = "divider"
    IMAGE = "image"
    ACTIONS = "actions"
    CONTEXT = "context"
    INPUT = "input"
    HEADER = "header"
    FILE = "file"


class TextType(str, Enum):
    PLAIN = "plain_text"
    MARKDOWN = "mrkdwn"


@dataclass
class SlackBlock:
    """Base class for Slack blocks."""
    type: BlockType
    block_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        raise NotImplementedError


@dataclass
class HeaderBlock(SlackBlock):
    """Header block with emoji support."""
    text: str
    emoji: bool = True

    def __init__(self, text: str, block_id: str = None, emoji: bool = True):
        self.type = BlockType.HEADER
        self.text = text
        self.block_id = block_id
        self.emoji = emoji

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type.value,
            "text": {
                "type": TextType.PLAIN.value,
                "text": self.text,
                "emoji": self.emoji
            },
            "block_id": self.block_id
        }


@dataclass
class SectionBlock(SlackBlock):
    """Section block with markdown text and optional accessory."""
    text: str
    accessory: Optional[Dict] = None
    fields: Optional[List[Dict]] = None

    def __init__(
        self,
        text: str,
        block_id: str = None,
        accessory: Dict = None,
        fields: List[str] = None
    ):
        self.type = BlockType.SECTION
        self.text = text
        self.block_id = block_id
        self.accessory = accessory
        self.fields = [{"type": TextType.MARKDOWN.value, "text": f} for f in fields] if fields else None

    def to_dict(self) -> Dict[str, Any]:
        result = {
            "type": self.type.value,
            "text": {"type": TextType.MARKDOWN.value, "text": self.text},
            "block_id": self.block_id
        }
        if self.accessory:
            result["accessory"] = self.accessory
        if self.fields:
            result["fields"] = self.fields
        return result


@dataclass
class DividerBlock(SlackBlock):
    """Divider block."""

    def __init__(self, block_id: str = None):
        self.type = BlockType.DIVIDER
        self.block_id = block_id

    def to_dict(self) -> Dict[str, Any]:
        return {"type": self.type.value, "block_id": self.block_id}


@dataclass
class ContextBlock(SlackBlock):
    """Context block with small text elements."""
    elements: List[Dict]

    def __init__(self, elements: List[str], block_id: str = None):
        self.type = BlockType.CONTEXT
        self.elements = [{"type": TextType.MARKDOWN.value, "text": e} for e in elements]
        self.block_id = block_id

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type.value,
            "elements": self.elements,
            "block_id": self.block_id
        }


@dataclass
class ActionsBlock(SlackBlock):
    """Actions block with buttons."""
    elements: List[Dict]

    def __init__(self, elements: List[Dict], block_id: str = None):
        self.type = BlockType.ACTIONS
        self.elements = elements
        self.block_id = block_id

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type.value,
            "elements": self.elements,
            "block_id": self.block_id
        }


@dataclass
class ButtonElement:
    """Button element for actions block."""
    text: str
    action_id: str
    style: str = "primary"  # primary, danger, default
    value: str = ""
    url: str = None
    confirm: Dict = None

    def to_dict(self) -> Dict[str, Any]:
        result = {
            "type": "button",
            "text": {"type": TextType.PLAIN.value, "text": self.text, "emoji": True},
            "action_id": self.action_id,
            "style": self.style,
            "value": self.value
        }
        if self.url:
            result["url"] = self.url
        if self.confirm:
            result["confirm"] = self.confirm
        return result


@dataclass
class SelectElement:
    """Select menu element."""
    placeholder: str
    action_id: str
    options: List[Dict]
    initial_option: Dict = None

    def to_dict(self) -> Dict[str, Any]:
        result = {
            "type": "static_select",
            "placeholder": {"type": TextType.PLAIN.value, "text": self.placeholder, "emoji": True},
            "action_id": self.action_id,
            "options": self.options
        }
        if self.initial_option:
            result["initial_option"] = self.initial_option
        return result


# ============================================================================
# ECHO-Specific Block Builders with Astryx Design System
# ============================================================================

class EchoBlocks:
    """Pre-built block templates for ECHO Slack Bot using Astryx design system."""

    # Astryx color palette references
    ASTROX_BLUE = "#065F8C"
    ASTROX_DARK = "#0F172A"
    ASTROX_SUCCESS = "#10B981"
    ASTROX_ERROR = "#EF4444"
    ASTROX_WARNING = "#F59E0B"

    @staticmethod
    def _get_astrox_primary():
        return "#065F8C"

    @staticmethod
    def _get_astrox_secondary():
        return "#0F172A"

    @staticmethod
    def _get_astrox_success():
        return "#10B981"

    @staticmethod
    def _get_astrox_error():
        return "#EF4444"

    @staticmethod
    def _get_astrox_accent():
        return "#F59E0B"

    # ========================================================================
    # Welcome Message - Astryx Theme
    # ========================================================================

    @staticmethod
    def welcome() -> List[Dict]:
        """Welcome message when bot is added to channel - Astryx theme."""
        primary = EchoBlocks._get_astrox_primary()
        secondary = EchoBlocks._get_astrox_secondary()

        return [
            HeaderBlock("◈ ECHO SQL Intelligence Active").to_dict(),
            DividerBlock().to_dict(),
            SectionBlock(
                f"*ECHO* - Your Proactive SQL Intelligence Agent\n\n"
                f"I detect silent SQL bugs that corrupt data without throwing errors:\n"
                f"• 🔵 **JOIN Fan-out** - Row multiplication from non-unique keys\n"
                f"• 🟢 **Inflated Totals** - SUM/COUNT on duplicated rows\n"
                f"• 🔴 **Lost Rows** - LEFT JOIN converted to INNER JOIN\n"
                f"• 🟠 **NULL Keys** - Silent row loss from NULL joins\n"
                f"• 🟡 **Type Mismatch** - Implicit casting issues\n\n"
                f"*Mention me: `@Echo analyze SELECT ...`*"
            ).to_dict(),
            DividerBlock().to_dict(),
            ActionsBlock(elements=[
                ButtonElement("🔍 Analyze Query", "echo_analyze", "primary", "analyze"),
                ButtonElement("🛠 Fix Query", "echo_fix", "default", "fix"),
                ButtonElement("📊 Execution Plan", "echo_plan", "default", "plan"),
                ButtonElement("⚙️ Settings", "echo_settings", "default", "settings")
            ]).to_dict(),
            ContextBlock(elements=[
                f"Design: Astryx • Theme: {THEME_CONFIG['name']} • "
                f"Privacy: PII auto-scrubbed • Security: Verified"
            ]).to_dict()
        ]

    # ========================================================================
    # Analysis Started - with Pipeline Visualization
    # ========================================================================

    @staticmethod
    def analysis_started(query_preview: str) -> List[Dict]:
        """Show analysis in progress - Astryx style."""
        primary = EchoBlocks._get_astrox_primary()
        return [
            HeaderBlock("◈ Analyzing SQL...").to_dict(),
            SectionBlock(
                f"```sql\n{query_preview[:200]}{'...' if len(query_preview) > 200 else ''}\n```",
            ).to_dict(),
            ContextBlock(elements=[
                f"Parsing with sqlglot • Running steps on DuckDB • "
                "Running detectors • Generating explanation"
            ]).to_dict()
        ]

    # ========================================================================
    # Analysis Result - Full Format
    # ========================================================================

    @staticmethod
    def analysis_result(result: Dict) -> List[Dict]:
        """Format full analysis result - Astryx theme."""
        blocks = []

        # Header with verdict
        verdict = result.get("verdict", "unknown")
        verdict_emoji = {
            "no_issues_found": "✅",
            "issues_found": "⚠️",
            "error": "❌"
        }.get(verdict, "❓")

        primary = EchoBlocks._get_astrox_primary()

        blocks.append(HeaderBlock(f"{verdict_emoji} ECHO Analysis Complete").to_dict())
        blocks.append(DividerBlock().to_dict())

        # Verdict summary with Astryx colors
        bugs = result.get("detected_bugs", [])
        step_trace = result.get("step_trace", [])

        if verdict == "no_issues_found":
            blocks.append(SectionBlock(
                f"✅ **Clean Query**\n"
                f"No silent SQL bugs detected across all 5 categories."
            ).to_dict())
        else:
            # Bug summary with colors
            high = sum(1 for b in bugs if b.get("severity") == "High")
            medium = sum(1 for b in bugs if b.get("severity") == "Medium")
            low = sum(1 for b in bugs if b.get("severity") == "Low")

            # Astryx-colored summary parts
            summary_parts = [f"**{len(bugs)} issue(s) found**"]
            if high:
                summary_parts.append(f"🔴 {high} High")
            if medium:
                summary_parts.append(f"🟠 {medium} Medium")
            if low:
                summary_parts.append(f"🟡 {low} Low")

            summary = " ".join(summary_parts)
            blocks.append(SectionBlock(summary).to_dict())

            # Top bug detail
            if bugs:
                top_bug = bugs[0]
                blocks.append(SectionBlock(
                    f"🎯 **{top_bug.get('bug_type', 'Issue')}**\n"
                    f"*Step:* `{top_bug.get('suspicious_step_id', 'N/A')}`\n"
                    f"*Severity:* {top_bug.get('severity', 'Unknown')}\n"
                    f"*Description:* {top_bug.get('description', '')[:300]}"
                ).to_dict())

        # Step trace visualization
        if step_trace:
            trace_text = EchoBlocks._format_step_trace(step_trace, result.get("first_suspicious_step"))
            blocks.append(SectionBlock(f"**Step Trace:**\n{trace_text}").to_dict())

        # Actions
        blocks.append(DividerBlock().to_dict())
        blocks.append(ActionsBlock(elements=[
            ButtonElement("🛠 Generate Fix", "echo_fix", "primary", result.get("query", "")[:200]),
            ButtonElement("📊 Execution Plan", "echo_plan", "default", result.get("query", "")[:200]),
            ButtonElement("💾 Save to Benchmark", "echo_benchmark", "default", result.get("query", "")[:200]),
            ButtonElement("🔍 Re-analyze", "echo_reanalyze", "default", result.get("query", "")[:200])
        ]).to_dict())

        # Astryx-style footer with profiling
        profiling = result.get("profiling", {})
        blocks.append(ContextBlock(elements=[
            f"⏱ {profiling.get('total_ms', 0):.0f}ms total • "
            f"🔍 {profiling.get('steps_ms', 0):.0f}ms steps • "
            f"🤖 {profiling.get('detectors_ms', 0):.0f}ms detectors • "
            f"🛡 PII scrubbed"
        ]).to_dict())

        return blocks

    @staticmethod
    def _format_step_trace(step_trace: List[Dict], suspicious_step: str = None) -> str:
        """Format step trace as visual pipeline - Astryx style."""
        lines = []
        for i, step in enumerate(step_trace):
            step_id = step.get("step_id", f"step_{i+1}")
            step_type = step.get("step_type", "UNKNOWN")
            rows = step.get("row_count")
            status = step.get("status", "unknown")

            is_suspicious = step_id == suspicious_step
            # Astryx colors: red for suspicious, emerald for success, amber for warning
            if is_suspicious:
                emoji = "🔴"
                row_str = f"{rows:,}" if rows is not None else "—"
                lines.append(f"{emoji} `{step_id}` | {step_type:<12} | {row_str:>10} rows")

            elif status == "success":
                emoji = "✅"
                row_str = f"{rows:,}" if rows is not None else "—"
                lines.append(f"{emoji} `{step_id}` | {step_type:<12} | {row_str:>10} rows")

            else:
                emoji = "❌"
                row_str = f"{rows:,}" if rows is not None else "—"
                lines.append(f"{emoji} `{step_id}` | {step_type:<12} | {row_str:>10} rows")

        return "```\n" + "\n".join(lines) + "\n```"

    # ========================================================================
    # Fix Result - Astryx Format
    # ========================================================================

    @staticmethod
    def fix_result(result: Dict) -> List[Dict]:
        """Format fix generation result - Astryx theme."""
        blocks = []

        applied = result.get("applied", False)
        status = result.get("status", "none")

        # Astryx status colors
        status_colors = {
            "verified": ("✅ **Fix Verified & Applied**", "#10B981"),
            "applied": ("⚠️ **Fix Applied**", "#F59E0B"),
            "applied_unverified": ("⚠️ **Fix Applied (Unverified)**", "#F59E0B"),
            "suggested": ("💡 **Fix Suggested** (Review Required)", "#F59E0B"),
            "none": ("ℹ️ **No Fix Available**", "#64748B")
        }

        status_label, status_color = status_colors.get(status, ("ℹ️ **No Fix Available**", "#64748B"))

        blocks.append(HeaderBlock(status_label).to_dict())
        blocks.append(DividerBlock().to_dict())

        # Show diff with Astryx colors
        original = result.get("original_sql", "")
        fixed = result.get("fixed_sql", "")

        if fixed and fixed != original:
            blocks.append(SectionBlock(
                f"**Original:**\n```sql\n{original[:500]}\n```\n"
                f"**Fixed:**\n```sql\n{fixed[:500]}\n```",
            ).to_dict())

        # Fix details
        fixes = result.get("fixes", [])
        if fixes:
            fix_details = []
            for fix in fixes:
                strategy = fix.get("strategy_used", "unknown")
                table = fix.get("target_table", "")
                explanation = fix.get("explanation", "")
                fix_details.append(f"• **{strategy}** on `{table}`: {explanation}")

            blocks.append(SectionBlock(f"**Fixes Applied:**\n" + "\n".join(fix_details)).to_dict())

        # Verification - Astryx style
        verification = result.get("verification")
        if verification:
            passed = verification.get("passed")
            rows_before = verification.get("rows_before")
            rows_after = verification.get("rows_after")
            total_before = verification.get("total_before")
            total_after = verification.get("total_after")

            # Astryx verification badge
            if passed:
                ver_text = "✅ **Verification PASSED**"
                ver_color = "#10B981"
            elif passed is False:
                ver_text = "❌ **Verification FAILED**"
                ver_color = "#EF4444"
            else:
                ver_text = "⚠️ **Not Verified Yet**"
                ver_color = "#F59E0B"

            blocks.append(SectionBlock(ver_text).to_dict())

            # Row/total comparison
            ver_lines = []
            if rows_before is not None and rows_after is not None:
                ver_lines.append(f"Rows: {rows_before:,} → {rows_after:,}")
            if total_before is not None and total_after is not None:
                ver_lines.append(f"Total: {total_before:,.2f} → {total_after:,.2f}")

            if ver_lines:
                blocks.append(SectionBlock("\n".join(ver_lines)).to_dict())

        # Actions with Astryx primary button
        actions = [
            ButtonElement("📋 Copy Fixed SQL", "echo_copy_fix", "primary", fixed[:200]),
            ButtonElement("🔄 Re-verify", "echo_reverify", "default", ""),
        ]
        if not applied and result.get("proposed_sql"):
            actions.insert(0, ButtonElement("✅ Apply Fix", "echo_apply_fix", "primary", result["proposed_sql"][:200]))

        blocks.append(ActionsBlock(elements=actions).to_dict())

        return blocks

    # ========================================================================
    # PR Comment - Astryx Format
    # ========================================================================

    @staticmethod
    def pr_comment(findings: List[Dict], context: Dict) -> List[Dict]:
        """Format PR analysis as Slack message - Astryx theme."""
        primary = EchoBlocks._get_astrox_primary()
        secondary = EchoBlocks._get_astrox_secondary()

        blocks = []

        total_bugs = sum(len(f.get("bugs", [])) for f in findings)

        blocks.append(HeaderBlock("◈ ECHO PR Analysis").to_dict())
        blocks.append(SectionBlock(
            f"*PR:* <{context.get('pr_url', '#')}|{context.get('pr_title', 'Unknown')}> "
            f"| *Repo:* {context.get('repo', 'Unknown')}\n"
            f"*Author:* @{context.get('author', 'Unknown')} | "
            f"*Branch:* `{context.get('head_branch', '?')}` → `{context.get('base_branch', '?')}`\n"
            f"*SQL Queries Analyzed:* {len(findings)} | *Issues Found:* {total_bugs}",
        ).to_dict())

        if findings:
            # Show top findings with Astryx colors
            for finding in findings[:3]:
                bugs = finding.get("bugs", [])
                bug_types = ", ".join(set(b.get("bug_type", "Unknown") for b in bugs))
                file_info = finding.get("file", "Unknown")

                # Determine severity color
                severity_color = "#EF4444"  # default red
                for bug in bugs:
                    if bug.get("severity") == "High":
                        severity_color = "#EF4444"
                        break
                    elif bug.get("severity") == "Medium":
                        severity_color = "#F59E0B"
                        break

                blocks.append(SectionBlock(
                    f"📄 `{file_info}:{finding.get('line_start', '?')}`",
                ).to_dict())
                # Add bug types and SQL as text
                blocks[-1]["text"] = {
                    "type": "mrkdwn",
                    "text": f"📄 `{file_info}:{finding.get('line_start', '?')}`\n"
                    f"Types: {bug_types}\n"
                    f"```sql\n{finding.get('sql', '')[:200]}\n```"
                }

        if len(findings) > 3:
            blocks.append(ContextBlock(elements=[
                f"... and {len(findings) - 3} more query(ies) with issues"
            ]).to_dict())
        else:
            blocks.append(SectionBlock("✅ **No SQL issues found in this PR.**").to_dict())

        blocks.append(DividerBlock().to_dict())
        blocks.append(ActionsBlock(elements=[
            ButtonElement("🔍 View Full Report", "echo_pr_report", "primary", context.get("pr_url", "")),
            ButtonElement("📊 Dashboard", "echo_dashboard", "default", ""),
        ]).to_dict())

        return blocks

    @staticmethod
    def _format_clean_comment(context: Dict) -> str:
        """Format comment when no issues found - Astryx style."""
        primary = EchoBlocks._get_astrox_primary()
        return f"""## ◈ ECHO PR Analysis

**PR:** [{context.get('pr_title', 'Unknown')}]({context.get('pr_url', '#')}) | **Author:** @{context.get('author', 'Unknown')} | **Branch:** `{context.get('head_branch', '?')}` → `{context.get('base_branch', '?')}`
**Commit:** `{context.get('head_sha', '?')[:8]}`

---

### ✅ No SQL Issues Found

ECHO analyzed all SQL queries in this PR and found no silent bugs.

*Analysis by ECHO • [View Dashboard]("")
"""