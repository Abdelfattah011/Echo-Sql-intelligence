"""Slack Request Verification Middleware

Ensures all incoming requests are genuinely from Slack using HMAC signature verification.
"""

import hmac
import hashlib
import time
import logging
from typing import Optional
from fastapi import Request, HTTPException, Header
from starlette.middleware.base import BaseHTTPMiddleware

from bot.config.settings import settings

logger = logging.getLogger("echo.bot.slack_verification")


class SlackVerificationError(Exception):
    """Raised when Slack signature verification fails."""
    pass


class SlackRequestVerifier:
    """
    Verifies Slack request signatures according to Slack's security protocol.

    Slack signs each request with a timestamp and HMAC-SHA256 signature.
    We verify the signature matches our signing secret and the timestamp is recent.
    """

    def __init__(self, signing_secret: str, tolerance_seconds: int = 300):
        self.signing_secret = signing_secret.encode("utf-8")
        self.tolerance_seconds = tolerance_seconds

    def verify(self, request_body: bytes, timestamp: str, signature: str) -> bool:
        """
        Verify a Slack request signature.

        Args:
            request_body: Raw request body bytes
            timestamp: X-Slack-Request-Timestamp header value
            signature: X-Slack-Signature header value

        Returns:
            True if valid, raises SlackVerificationError if invalid
        """
        # Check timestamp freshness (prevent replay attacks)
        try:
            request_ts = int(timestamp)
        except ValueError:
            raise SlackVerificationError("Invalid timestamp format")

        current_ts = int(time.time())
        if abs(current_ts - request_ts) > self.tolerance_seconds:
            raise SlackVerificationError(
                f"Request timestamp too old: {current_ts - request_ts}s > {self.tolerance_seconds}s"
            )

        # Build the basestring: "v0:{timestamp}:{body}"
        basestring = f"v0:{timestamp}:{request_body.decode('utf-8')}"

        # Calculate expected signature
        expected_signature = "v0=" + hmac.new(
            self.signing_secret,
            basestring.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

        # Constant-time comparison to prevent timing attacks
        if not hmac.compare_digest(expected_signature, signature):
            raise SlackVerificationError("Signature mismatch")

        return True


class SlackVerificationMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware that verifies all Slack requests.

    Excludes health check endpoints from verification.
    """

    EXCLUDED_PATHS = {"/health", "/ready", "/metrics"}

    def __init__(self, app, signing_secret: Optional[str] = None):
        super().__init__(app)
        self.verifier = SlackRequestVerifier(
            signing_secret or settings.SLACK_SIGNING_SECRET
        )

    async def dispatch(self, request: Request, call_next):
        # Skip verification for excluded paths
        if request.url.path in self.EXCLUDED_PATHS:
            return await call_next(request)

        # Skip for non-Slack webhook endpoints (internal API calls)
        if not request.url.path.startswith("/slack/"):
            return await call_next(request)

        # Get headers
        timestamp = request.headers.get("X-Slack-Request-Timestamp")
        signature = request.headers.get("X-Slack-Signature")

        if not timestamp or not signature:
            logger.warning(f"Missing Slack headers for {request.url.path}")
            raise HTTPException(
                status_code=401,
                detail="Missing Slack verification headers"
            )

        # Read body
        body = await request.body()

        try:
            self.verifier.verify(body, timestamp, signature)
        except SlackVerificationError as e:
            logger.warning(f"Slack verification failed: {e}")
            raise HTTPException(
                status_code=401,
                detail="Invalid Slack signature"
            )

        # Re-create request with body for downstream handlers
        # (FastAPI consumes body, so we need to make it available again)
        async def receive():
            return {"type": "http.request", "body": body, "more_body": False}

        request._receive = receive

        return await call_next(request)


def verify_slack_request(
    request: Request,
    x_slack_signature: str = Header(None, alias="X-Slack-Signature"),
    x_slack_request_timestamp: str = Header(None, alias="X-Slack-Request-Timestamp")
) -> bool:
    """
    Dependency for FastAPI route-level verification.

    Usage:
        @app.post("/slack/events")
        async def slack_events(request: Request, verified: bool = Depends(verify_slack_request)):
            ...
    """
    if request.url.path in SlackVerificationMiddleware.EXCLUDED_PATHS:
        return True

    body = await request.body()
    verifier = SlackRequestVerifier(settings.SLACK_SIGNING_SECRET)

    try:
        verifier.verify(body, x_slack_request_timestamp, x_slack_signature)
        return True
    except SlackVerificationError as e:
        logger.warning(f"Slack verification failed: {e}")
        raise HTTPException(status_code=401, detail="Invalid Slack signature")