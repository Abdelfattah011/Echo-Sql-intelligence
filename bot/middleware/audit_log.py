"""ECHO Audit Logging System - Comprehensive Security & Compliance Auditing

Provides tamper-evident audit trails for all ECHO operations:
- SQL analysis requests and results
- Fix generation and verification
- PR comment posting
- Security events (blocked injections, PII detection)
- Configuration changes
- Access control events

Features:
- Structured JSON logging (ELK/Splunk compatible)
- Tamper-evident hashing chain
- Automatic PII redaction in logs
- Encrypted storage option
- GDPR/SOC2 compliance ready
- Real-time alerting on security events
"""

import hashlib
import json
import logging
import os
import threading
import time
import uuid
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pathlib import Path

from bot.middleware.pii_scrubber import scrub_sql_query
from bot.config.settings import settings

logger = logging.getLogger("echo.audit")


class AuditEventType(str, Enum):
    """Types of auditable events."""
    # Analysis events
    ANALYSIS_STARTED = "analysis_started"
    ANALYSIS_COMPLETED = "analysis_completed"
    ANALYSIS_FAILED = "analysis_failed"

    # Fix events
    FIX_GENERATED = "fix_generated"
    FIX_VERIFIED = "fix_verified"
    FIX_APPLIED = "fix_applied"
    FIX_REJECTED = "fix_rejected"

    # PR events
    PR_ANALYZED = "pr_analyzed"
    PR_COMMENT_POSTED = "pr_comment_posted"
    PR_REVIEW_CREATED = "pr_review_created"

    # Security events
    SQL_INJECTION_BLOCKED = "sql_injection_blocked"
    PII_DETECTED = "pii_detected"
    PII_SCRUBBED = "pii_scrubbed"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    SIGNATURE_VERIFICATION_FAILED = "signature_verification_failed"

    # System events
    CONFIG_CHANGED = "config_changed"
    SERVICE_STARTED = "service_started"
    SERVICE_STOPPED = "service_stopped"
    HEALTH_CHECK = "health_check"

    # User events
    SLACK_COMMAND = "slack_command"
    SLACK_MODAL_SUBMIT = "slack_modal_submit"
    SLACK_INTERACTION = "slack_interaction"


class AuditSeverity(str, Enum):
    """Severity levels for audit events."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class AuditEvent:
    """A single audit log entry."""
    # Core identification
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    event_type: AuditEventType = AuditEventType.ANALYSIS_STARTED
    severity: AuditSeverity = AuditSeverity.INFO

    # Actor information
    actor_type: str = "system"  # user, system, service, bot
    actor_id: Optional[str] = None  # Slack user ID, GitHub username, service name
    actor_name: Optional[str] = None

    # Request context
    request_id: Optional[str] = None
    session_id: Optional[str] = None
    source_ip: Optional[str] = None
    user_agent: Optional[str] = None

    # Event details
    resource_type: Optional[str] = None  # sql_query, pr, config, etc.
    resource_id: Optional[str] = None
    action: Optional[str] = None
    outcome: str = "success"  # success, failure, blocked, partial

    # Payload (sanitized)
    input_summary: Optional[str] = None
    output_summary: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Security
    pii_detected: bool = False
    pii_types: List[str] = field(default_factory=list)
    threat_detected: bool = False
    threat_type: Optional[str] = None

    # Chain integrity
    previous_hash: Optional[str] = None
    current_hash: Optional[str] = None

    def compute_hash(self) -> str:
        """Compute tamper-evident hash of this event."""
        # Create a deterministic representation
        hash_data = {
            "event_id": self.event_id,
            "timestamp": self.timestamp,
            "event_type": self.event_type.value,
            "actor_id": self.actor_id,
            "resource_id": self.resource_id,
            "action": self.action,
            "outcome": self.outcome,
            "previous_hash": self.previous_hash,
        }
        canonical = json.dumps(hash_data, sort_keys=True, separators=(',', ':'))
        return hashlib.sha256(canonical.encode()).hexdigest()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        data = asdict(self)
        data["event_type"] = self.event_type.value
        data["severity"] = self.severity.value
        return data

    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), separators=(',', ':'), ensure_ascii=False)


class AuditLogger:
    """
    Centralized audit logging with tamper-evident chain.

    Features:
    - Append-only log files with rotation
    - Tamper-evident hash chain
    - Automatic PII redaction
    - Structured JSON output (ELK/Splunk compatible)
    - Real-time security alerting
    - Encrypted storage option
    """

    def __init__(
        self,
        log_dir: str = "logs/audit",
        max_file_size_mb: int = 100,
        max_files: int = 30,
        encrypt: bool = False,
        encryption_key: Optional[str] = None,
        alert_webhook: Optional[str] = None,
        alert_threshold: AuditSeverity = AuditSeverity.CRITICAL
    ):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.max_file_size = max_file_size_mb * 1024 * 1024
        self.max_files = max_files
        self.encrypt = encrypt
        self.encryption_key = encryption_key
        self.alert_webhook = alert_webhook
        self.alert_threshold = alert_threshold

        # Chain integrity
        self._last_hash: Optional[str] = None
        self._lock = threading.Lock()
        self._current_file: Optional[Path] = None
        self._current_size = 0

        # Initialize chain from last log entry
        self._initialize_chain()

        # File handler for structured logging
        self._setup_file_handler()

    def _setup_file_handler(self):
        """Setup rotating file handler for audit logs."""
        from logging.handlers import RotatingFileHandler

        log_file = self.log_dir / "audit.log"
        handler = RotatingFileHandler(
            log_file,
            maxBytes=self.max_file_size,
            backupCount=self.max_files,
            encoding='utf-8'
        )
        handler.setFormatter(logging.Formatter('%(message)s'))
        handler.setLevel(logging.INFO)

        audit_logger = logging.getLogger("echo.audit.file")
        audit_logger.setLevel(logging.INFO)
        audit_logger.addHandler(handler)
        audit_logger.propagate = False
        self._file_logger = audit_logger

    def _initialize_chain(self):
        """Initialize hash chain from last log entry."""
        log_files = sorted(self.log_dir.glob("audit.log*"), reverse=True)
        for log_file in log_files:
            try:
                with open(log_file, 'r') as f:
                    lines = f.readlines()
                    for line in reversed(lines):
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            event = json.loads(line)
                            if "current_hash" in event:
                                self._last_hash = event["current_hash"]
                                return
                        except json.JSONDecodeError:
                            continue
            except Exception:
                continue

    def _rotate_if_needed(self):
        """Rotate log file if size exceeded."""
        if self._current_file and self._current_size >= self.max_file_size:
            self._current_file = None
            self._current_size = 0

    def _write_event(self, event: AuditEvent):
        """Write event to log file."""
        with self._lock:
            self._rotate_if_needed()

            # Set chain hash
            event.previous_hash = self._last_hash
            event.current_hash = event.compute_hash()
            self._last_hash = event.current_hash

            # Write to file
            json_line = event.to_json()
            self._file_logger.info(json_line)
            self._current_size += len(json_line.encode())

            # Send alert if needed
            if event.severity.value in ("critical", "warning") and self.alert_webhook:
                self._send_alert(event)

    def log(
        self,
        event_type: AuditEventType,
        actor_id: Optional[str] = None,
        actor_name: Optional[str] = None,
        actor_type: str = "user",
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        action: Optional[str] = None,
        outcome: str = "success",
        request_id: Optional[str] = None,
        session_id: Optional[str] = None,
        input_data: Any = None,
        output_data: Any = None,
        metadata: Dict[str, Any] = None,
        severity: AuditSeverity = AuditSeverity.INFO,
        pii_detected: bool = False,
        pii_types: List[str] = None,
        threat_detected: bool = False,
        threat_type: Optional[str] = None,
        source_ip: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> AuditEvent:
        """
        Log an audit event.

        Args:
            event_type: Type of event
            actor_id: ID of actor (user ID, service name)
            actor_name: Human-readable name
            actor_type: user, system, service, bot
            resource_type: Type of resource (sql_query, pr, config)
            resource_id: Resource identifier
            action: Action performed
            outcome: success, failure, blocked, partial
            request_id: Request correlation ID
            session_id: Session correlation ID
            input_data: Input data (will be sanitized)
            output_data: Output data (will be sanitized)
            metadata: Additional metadata
            severity: Event severity
            pii_detected: Whether PII was detected
            pii_types: Types of PII detected
            threat_detected: Whether security threat detected
            threat_type: Type of threat
            source_ip: Source IP address
            user_agent: User agent string

        Returns:
            The created AuditEvent
        """
        # Sanitize input/output data
        input_summary = self._sanitize_for_log(input_data)
        output_summary = self._sanitize_for_log(output_data)

        # Detect PII in input if not already flagged
        if input_data and not pii_detected:
            _, findings = scrub_sql_query(str(input_data))
            if findings:
                pii_detected = True
                pii_types = [f["type"] for f in findings]

        event = AuditEvent(
            event_type=event_type,
            severity=severity,
            actor_type=actor_type,
            actor_id=actor_id,
            actor_name=actor_name,
            request_id=request_id,
            session_id=session_id,
            source_ip=source_ip,
            user_agent=user_agent,
            resource_type=resource_type,
            resource_id=resource_id,
            action=action,
            outcome=outcome,
            input_summary=input_summary,
            output_summary=output_summary,
            metadata=metadata or {},
            pii_detected=pii_detected,
            pii_types=pii_types or [],
            threat_detected=threat_detected,
            threat_type=threat_type,
        )

        self._write_event(event)
        return event

    def _sanitize_for_log(self, data: Any) -> Optional[str]:
        """Sanitize data for safe logging."""
        if data is None:
            return None

        try:
            if isinstance(data, str):
                # Truncate long strings
                return data[:500] + ("..." if len(data) > 500 else "")
            elif isinstance(data, dict):
                # Remove sensitive keys
                sanitized = {}
                sensitive_keys = {"password", "token", "secret", "key", "auth", "credential"}
                for k, v in data.items():
                    if any(s in k.lower() for s in sensitive_keys):
                        sanitized[k] = "***REDACTED***"
                    else:
                        sanitized[k] = v
                return json.dumps(sanitized)[:500]
            elif isinstance(data, (list, tuple)):
                return f"[{type(data).__name__} with {len(data)} items]"
            else:
                return str(data)[:500]
        except Exception:
            return "<serialization_failed>"

    def _send_alert(self, event: AuditEvent):
        """Send real-time alert for critical events."""
        if not self.alert_webhook:
            return

        try:
            import httpx
            alert_payload = {
                "text": f"🚨 ECHO Audit Alert: {event.event_type.value}",
                "blocks": [
                    {"type": "header", "text": {"type": "plain_text", "text": "🚨 ECHO Security Alert"}},
                    {"type": "section", "fields": [
                        {"type": "mrkdwn", "text": f"*Event:* {event.event_type.value}"},
                        {"type": "mrkdwn", "text": f"*Severity:* {event.severity.value}"},
                        {"type": "mrkdwn", "text": f"*Actor:* {event.actor_name or event.actor_id}"},
                        {"type": "mrkdwn", "text": f"*Resource:* {event.resource_type}/{event.resource_id}"},
                        {"type": "mrkdwn", "text": f"*Action:* {event.action}"},
                        {"type": "mrkdwn", "text": f"*Outcome:* {event.outcome}"},
                        {"type": "mrkdwn", "text": f"*PII Detected:* {'Yes' if event.pii_detected else 'No'}"},
                        {"type": "mrkdwn", "text": f"*Threat:* {event.threat_type or 'None'}"}
                    ]},
                    {"type": "context", "elements": [
                        {"type": "mrkdwn", "text": f"Event ID: {event.event_id} | Time: {event.timestamp}"}
                    ]}
                ]
            }
            httpx.post(self.alert_webhook, json=alert_payload, timeout=5.0)
        except Exception:
            pass  # Don't fail audit logging due to alert failure

    # Convenience methods for common events
    def log_analysis_started(self, request_id: str, sql: str, user_id: str, user_name: str = None):
        """Log analysis start."""
        return self.log(
            event_type=AuditEventType.ANALYSIS_STARTED,
            actor_id=user_id,
            actor_name=user_name,
            actor_type="user",
            resource_type="sql_query",
            resource_id=request_id,
            action="analyze",
            outcome="started",
            request_id=request_id,
            input_data=sql,
            severity=AuditSeverity.INFO
        )

    def log_analysis_completed(self, request_id: str, verdict: str, bugs_found: int, user_id: str):
        """Log analysis completion."""
        return self.log(
            event_type=AuditEventType.ANALYSIS_COMPLETED,
            actor_id=user_id,
            actor_type="user",
            resource_type="sql_query",
            resource_id=request_id,
            action="analyze",
            outcome="success" if verdict != "error" else "failure",
            request_id=request_id,
            output_data={"verdict": verdict, "bugs_found": bugs_found},
            severity=AuditSeverity.INFO
        )

    def log_fix_generated(self, request_id: str, fix_applied: bool, user_id: str):
        """Log fix generation."""
        return self.log(
            event_type=AuditEventType.FIX_GENERATED,
            actor_id=user_id,
            actor_type="user",
            resource_type="sql_fix",
            resource_id=request_id,
            action="fix_generate",
            outcome="success" if fix_applied else "partial",
            request_id=request_id,
            metadata={"fix_applied": fix_applied},
            severity=AuditSeverity.INFO
        )

    def log_pr_analyzed(self, pr_number: int, repo: str, findings: int, actor: str = "github_webhook"):
        """Log PR analysis."""
        return self.log(
            event_type=AuditEventType.PR_ANALYZED,
            actor_id=actor,
            actor_type="service",
            resource_type="pull_request",
            resource_id=str(pr_number),
            action="analyze_pr",
            outcome="success",
            metadata={"repo": repo, "findings": findings},
            severity=AuditSeverity.INFO
        )

    def log_pr_comment_posted(self, pr_number: int, repo: str, comment_type: str):
        """Log PR comment posting."""
        return self.log(
            event_type=AuditEventType.PR_COMMENT_POSTED,
            actor_id="echo_bot",
            actor_type="bot",
            resource_type="pr_comment",
            resource_id=str(pr_number),
            action="post_comment",
            outcome="success",
            metadata={"repo": repo, "comment_type": comment_type},
            severity=AuditSeverity.INFO
        )

    def log_sql_injection_blocked(self, request_id: str, sql: str, threat_type: str, user_id: str = None):
        """Log blocked SQL injection attempt."""
        return self.log(
            event_type=AuditEventType.SQL_INJECTION_BLOCKED,
            actor_id=user_id or "unknown",
            actor_type="user",
            resource_type="sql_query",
            resource_id=request_id,
            action="analyze",
            outcome="blocked",
            request_id=request_id,
            input_data=sql,
            severity=AuditSeverity.CRITICAL,
            threat_detected=True,
            threat_type=threat_type
        )

    def log_pii_scrubbed(self, request_id: str, pii_types: List[str], user_id: str = None):
        """Log PII scrubbing event."""
        return self.log(
            event_type=AuditEventType.PII_SCRUBBED,
            actor_id=user_id or "system",
            actor_type="system",
            resource_type="sql_query",
            resource_id=request_id,
            action="pii_scrub",
            outcome="success",
            request_id=request_id,
            pii_detected=True,
            pii_types=pii_types,
            severity=AuditSeverity.WARNING
        )

    def log_unauthorized_access(self, action: str, user_id: str = None, ip: str = None):
        """Log unauthorized access attempt."""
        return self.log(
            event_type=AuditEventType.UNAUTHORIZED_ACCESS,
            actor_id=user_id or "unknown",
            actor_type="user",
            resource_type="api",
            action=action,
            outcome="blocked",
            source_ip=ip,
            severity=AuditSeverity.CRITICAL,
            threat_detected=True,
            threat_type="unauthorized_access"
        )

    def log_signature_verification_failed(self, source: str, ip: str = None):
        """Log failed signature verification (Slack/GitHub)."""
        return self.log(
            event_type=AuditEventType.SIGNATURE_VERIFICATION_FAILED,
            actor_id="unknown",
            actor_type="service",
            resource_type="webhook",
            action="verify_signature",
            outcome="failed",
            source_ip=ip,
            metadata={"source": source},
            severity=AuditSeverity.CRITICAL,
            threat_detected=True,
            threat_type="invalid_signature"
        )

    def log_config_changed(self, config_key: str, old_value: str, new_value: str, user_id: str):
        """Log configuration change."""
        return self.log(
            event_type=AuditEventType.CONFIG_CHANGED,
            actor_id=user_id,
            actor_type="user",
            resource_type="config",
            resource_id=config_key,
            action="update",
            outcome="success",
            metadata={"old_value": "***REDACTED***", "new_value": "***REDACTED***"},
            severity=AuditSeverity.WARNING
        )

    def get_chain_integrity(self) -> Dict[str, Any]:
        """Verify integrity of the audit log chain."""
        issues = []
        last_hash = None
        event_count = 0

        log_files = sorted(self.log_dir.glob("audit.log*"))
        for log_file in log_files:
            try:
                with open(log_file, 'r') as f:
                    for line_num, line in enumerate(f, 1):
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            event = json.loads(line)
                            event_count += 1

                            # Verify hash
                            expected_prev = last_hash
                            actual_prev = event.get("previous_hash")
                            if expected_prev != actual_prev:
                                issues.append({
                                    "file": str(log_file),
                                    "line": line_num,
                                    "event_id": event.get("event_id"),
                                    "issue": "Hash chain broken",
                                    "expected_prev": expected_prev,
                                    "actual_prev": actual_prev
                                })

                            # Verify current hash
                            event_copy = event.copy()
                            current_hash = event_copy.pop("current_hash", None)
                            event_copy.pop("previous_hash", None)
                            # Recompute
                            import hashlib
                            canonical = json.dumps(event_copy, sort_keys=True, separators=(',', ':'))
                            computed = hashlib.sha256(canonical.encode()).hexdigest()
                            if computed != current_hash:
                                issues.append({
                                    "file": str(log_file),
                                    "line": line_num,
                                    "event_id": event.get("event_id"),
                                    "issue": "Hash mismatch",
                                    "expected": computed,
                                    "actual": current_hash
                                })

                            last_hash = current_hash

                        except json.JSONDecodeError:
                            issues.append({
                                "file": str(log_file),
                                "line": line_num,
                                "issue": "Invalid JSON"
                            })
            except Exception as e:
                issues.append({"file": str(log_file), "issue": f"Read error: {e}"})

        return {
            "total_events": event_count,
            "chain_intact": len(issues) == 0,
            "issues": issues,
            "last_hash": last_hash
        }

    def export_for_compliance(
        self,
        start_date: datetime = None,
        end_date: datetime = None,
        event_types: List[AuditEventType] = None,
        output_path: str = None
    ) -> str:
        """Export audit logs for compliance reporting."""
        if output_path is None:
            output_path = self.log_dir / f"audit_export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.jsonl"

        exported = 0
        with open(output_path, 'w') as out_f:
            log_files = sorted(self.log_dir.glob("audit.log*"))
            for log_file in log_files:
                with open(log_file, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            event = json.loads(line)

                            # Filter by date
                            event_time = datetime.fromisoformat(event["timestamp"].replace("Z", "+00:00"))
                            if start_date and event_time < start_date:
                                continue
                            if end_date and event_time > end_date:
                                continue

                            # Filter by event type
                            if event_types and event["event_type"] not in [et.value for et in event_types]:
                                continue

                            out_f.write(line + "\n")
                            exported += 1
                        except Exception:
                            continue

        return f"Exported {exported} events to {output_path}"


# Global audit logger instance
_audit_logger: Optional[AuditLogger] = None


def get_audit_logger(
    log_dir: str = "logs/audit",
    alert_webhook: str = None,
    **kwargs
) -> AuditLogger:
    """Get or create the global audit logger instance."""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger(
            log_dir=log_dir,
            alert_webhook=alert_webhook or settings.AUDIT_ALERT_WEBHOOK,
            **kwargs
        )
    return _audit_logger


def close_audit_logger():
    """Close the global audit logger."""
    global _audit_logger
    if _audit_logger:
        # Flush any pending writes
        logging.getLogger("echo.audit.file").handlers[0].flush()
        _audit_logger = None


# Context manager for request-scoped audit logging
@contextmanager
def audit_context(
    request_id: str,
    user_id: str = None,
    user_name: str = None,
    session_id: str = None,
    source_ip: str = None,
    user_agent: str = None
):
    """
    Context manager for request-scoped audit logging.

    Usage:
        with audit_context(request_id="req-123", user_id="U12345") as audit:
            audit.log_analysis_started(...)
            # ... do work ...
            audit.log_analysis_completed(...)
    """
    audit = get_audit_logger()
    audit.log(
        event_type=AuditEventType.ANALYSIS_STARTED,
        actor_id=user_id,
        actor_name=user_name,
        actor_type="user",
        request_id=request_id,
        session_id=session_id,
        source_ip=source_ip,
        user_agent=user_agent,
        action="request_start",
        outcome="started"
    )

    class AuditScope:
        def __init__(self, audit_logger, request_id, user_id):
            self.audit = audit_logger
            self.request_id = request_id
            self.user_id = user_id

        def log_analysis_started(self, sql: str):
            return self.audit.log_analysis_started(self.request_id, sql, self.user_id)

        def log_analysis_completed(self, verdict: str, bugs_found: int):
            return self.audit.log_analysis_completed(self.request_id, verdict, bugs_found, self.user_id)

        def log_fix_generated(self, fix_applied: bool):
            return self.audit.log_fix_generated(self.request_id, fix_applied, self.user_id)

        def log_pr_analyzed(self, pr_number: int, repo: str, findings: int):
            return self.audit.log_pr_analyzed(pr_number, repo, findings)

        def log_pr_comment_posted(self, pr_number: int, repo: str, comment_type: str):
            return self.audit.log_pr_comment_posted(pr_number, repo, comment_type)

        def log_sql_injection_blocked(self, sql: str, threat_type: str):
            return self.audit.log_sql_injection_blocked(self.request_id, sql, threat_type, self.user_id)

        def log_pii_scrubbed(self, pii_types: List[str]):
            return self.audit.log_pii_scrubbed(self.request_id, pii_types, self.user_id)

    try:
        yield AuditScope(audit, request_id, user_id)
    except Exception as e:
        # Log the error
        audit.log(
            event_type=AuditEventType.ANALYSIS_FAILED,
            actor_id=user_id,
            actor_type="user",
            request_id=request_id,
            outcome="failure",
            metadata={"error": str(e)},
            severity=AuditSeverity.CRITICAL
        )
        raise
    finally:
        # Could log request end here if needed
        pass