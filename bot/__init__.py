"""ECHO Slack Bot - Collaborative SQL Intelligence Platform

A proactive SQL intelligence agent that lives in Slack and GitHub,
providing on-demand analysis, proactive PR monitoring, and verified fixes.

Architecture:
- Event-Driven Sentinel: On-demand + proactive PR monitoring
- Zero-Trust Security: HMAC verification + PII scrubbing
- Astryx Design System: Meta-inspired UI with liquid glass foundation
- Full ECHO Engine Integration: 5 detectors + LLM explainer + Fix Generator
"""

__version__ = "1.0.0"
__author__ = "ECHO Team"
__all__ = [
    "app",
    "settings",
    "EchoClient",
    "GitHubWebhookHandler",
    "GitHubClient",
    "EchoBlocks",
    "AuditLogger",
]