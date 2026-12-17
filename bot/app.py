"""ECHO Slack Bot - Main Application

Proactive SQL Intelligence Agent for Slack with Astryx Design System.

Transforms ECHO from reactive tool to proactive observability agent.
Architectural Blueprints:
- Event-Driven Sentinel: On-demand + proactive PR monitoring
- Zero-Trust Security: HMAC verification + PII scrubbing
- Astryx Design System: Meta-inspired UI with liquid glass foundation
- Full ECHO Engine Integration: 5 detectors + LLM explainer + Fix Generator
"""

import asyncio
import logging
import os
import signal
import sys
import time
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Request, Response, HTTPException, Depends, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from slack_bolt.async_app import AsyncApp
from slack_bolt.adapter.fastapi.async_handler import AsyncSlackRequestHandler
from slack_sdk.errors import SlackApiError

from bot.config.settings import settings, THEME_CONFIG, ASTRYX_TOKENS
from bot.middleware.pii_scrubber import get_scrubber, scrub_sql_query
from bot.middleware.slack_verification import SlackVerificationMiddleware, verify_slack_request
from bot.middleware.audit_log import get_audit_logger, close_audit_logger, AuditEventType, AuditSeverity
from bot.services.echo_client import get_echo_client, close_echo_client, EchoClient
from bot.services.github_webhook import get_github_handler, GitHubWebhookHandler
from bot.services.github_client import get_github_client, close_github_client
from bot.components.slack_blocks import EchoBlocks, build_blocks

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='{"time": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "message": "%(message)s"}'
)
logger = logging.getLogger("echo.bot")

# Global instances
slack_app: Optional[AsyncApp] = None
slack_handler: Optional[AsyncSlackRequestHandler] = None
echo_client: Optional[EchoClient] = None
github_handler: Optional[GitHubWebhookHandler] = None
audit_logger: Optional[AuditLogger] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager - Astryx integration."""
    global slack_app, slack_handler, echo_client, github_handler, audit_logger

    logger.info("🚀 Starting ECHO Slack Bot with Astryx Design System...")

    # Initialize Audit Logger
    global audit_logger
    audit_logger = get_audit_logger(
        log_dir=settings.AUDIT_LOG_DIR,
        alert_webhook=settings.AUDIT_ALERT_WEBHOOK,
        max_file_size_mb=settings.AUDIT_MAX_FILE_SIZE_MB,
        max_files=settings.AUDIT_MAX_FILES,
        encrypt=settings.AUDIT_ENCRYPT,
        encryption_key=settings.ENCRYPTION_KEY
    )
    audit_logger.log(
        event_type=AuditEventType.SERVICE_STARTED,
        actor_id="system",
        actor_type="system",
        action="startup",
        outcome="success",
        severity=AuditSeverity.INFO,
        metadata={"version": "1.0.0", "design_system": settings.DESIGN_SYSTEM}
    )

    # Initialize ECHO client
    global echo_client
    echo_client = EchoClient()
    await echo_client._ensure_client()

    # Verify ECHO API connectivity
    try:
        health = await echo_client.health_check()
        logger.info(f"✅ ECHO API connected (Astryx mode)")
    except Exception as e:
        logger.warning(f"⚠️ ECHO API not reachable: {e}")

    # Initialize GitHub handler
    global github_handler
    github_handler = GitHubWebhookHandler(echo_client)

    # Initialize Slack Bolt App
    global slack_app
    slack_app = AsyncApp(
        token=settings.SLACK_BOT_TOKEN,
        signing_secret=settings.SLACK_SIGNING_SECRET,
        logger=logger,
    )

    global slack_handler
    slack_handler = AsyncSlackRequestHandler(slack_app)

    # Register Slack event handlers
    register_slack_handlers(slack_app)

    logger.info("✅ ECHO Slack Bot Astryx mode started successfully")

    yield

    # Cleanup
    logger.info("🛑 Shutting down ECHO Slack Bot...")
    await close_echo_client()
    await close_github_client()
    if slack_app:
        await slack_app.client.close()

    # Log shutdown
    if audit_logger:
        audit_logger.log(
            event_type=AuditEventType.SERVICE_STOPPED,
            actor_id="system",
            actor_type="system",
            action="shutdown",
            outcome="success",
            severity=AuditSeverity.INFO
        )

    await close_audit_logger()
    logger.info("✅ Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="ECHO Slack Bot",
    description="Proactive SQL Intelligence Agent for Slack - Astryx Design System",
    version="1.0.0",
    lifespan=lifespan
)

# Add Slack verification middleware
app.add_middleware(SlackVerificationMiddleware, signing_secret=settings.SLACK_SIGNING_SECRET)

# Mount static files
static_dir = os.path.join(os.path.dirname(__file__), "ui", "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

templates_dir = os.path.join(os.path.dirname(__file__), "ui", "templates")
templates = Jinja2Templates(directory=templates_dir) if os.path.exists(templates_dir) else None


# ============================================================================
# Slack Event Handlers
# ============================================================================

def register_slack_handlers(app: AsyncApp):
    """Register all Slack event handlers."""

    @app.event("app_mention")
    async def handle_mention(event, say, client):
        """Handle @Echo mentions."""
        text = event.get("text", "")
        user = event.get("user")
        channel = event.get("channel")

        # Remove bot mention from text
        import re
        clean_text = re.sub(r"<@[A-Z0-9]+>", "", text).strip()

        if not clean_text:
            await say(blocks=build_blocks(EchoBlocks.welcome()))
            return

        # Parse command
        parts = clean_text.split(maxsplit=1)
        command = parts[0].lower() if parts else "help"
        query = parts[1] if len(parts) > 1 else ""

        await process_command(command, query, user, channel, say, client)

    @app.event("message")
    async def handle_message(event, say, client):
        """Handle direct messages."""
        # Only respond to DMs (channel starts with D)
        channel = event.get("channel", "")
        if channel.startswith("D"):
            text = event.get("text", "").strip()
            user = event.get("user")

            if not text:
                return

            parts = text.split(maxsplit=1)
            command = parts[0].lower() if parts else "help"
            query = parts[1] if len(parts) > 1 else ""

            await process_command(command, query, user, channel, say, client)

    @app.command("/echo")
    async def handle_slash_command(ack, command, say, client):
        """Handle /echo slash command."""
        await ack()

        text = command.get("text", "").strip()
        user = command.get("user_id")
        channel = command.get("channel_id")

        if not text:
            await say(blocks=build_blocks(EchoBlocks.welcome()))
            return

        parts = text.split(maxsplit=1)
        cmd = parts[0].lower() if parts else "help"
        query = parts[1] if len(parts) > 1 else ""

        await process_command(cmd, query, user, channel, say, client)

    @app.action("echo_analyze")
    async def action_analyze(ack, body, say, client):
        await ack()
        await client.views_open(
            trigger_id=body["trigger_id"],
            view=get_query_modal("analyze")
        )

    @app.action("echo_fix")
    async def action_fix(ack, body, say, client):
        await ack()
        await client.views_open(
            trigger_id=body["trigger_id"],
            view=get_query_modal("fix")
        )

    @app.action("echo_plan")
    async def action_plan(ack, body, say, client):
        await ack()
        await client.views_open(
            trigger_id=body["trigger_id"],
            view=get_query_modal("plan")
        )

    @app.view_submission("echo_query_modal")
    async def handle_modal_submission(ack, body, client, view):
        await ack()
        values = view["state"]["values"]
        query = values.get("query_block", {}).get("query_input", {}).get("value", "")
        action_type = view.get("private_metadata", "analyze")

        user = body["user"]["id"]
        # Send to user's DM
        try:
            dm = await client.conversations_open(users=[user])
            channel = dm["channel"]["id"]
            await process_command(action_type, query, user, channel, None, client, is_modal=True)
        except Exception as e:
            logger.error(f"Failed to open DM: {e}")

    @app.action("echo_copy_fix")
    async def action_copy_fix(ack, body, say, client):
        await ack()
        fixed_sql = body["actions"][0].get("value", "")
        await say(
            text=f"Here's the fixed SQL:\n```sql\n{fixed_sql}\n```",
            blocks=build_blocks([
                {"type": "section", "text": {"type": "mrkdwn", "text": f"✅ **Fixed SQL copied:**\n```sql\n{fixed_sql}\n```"}}
            ])
        )

    @app.action("echo_apply_fix")
    async def action_apply_fix(ack, body, say, client):
        await ack()
        proposed_sql = body["actions"][0].get("value", "")
        user = body["user"]["id"]
        channel = body["channel"]["id"]

        echo = await get_echo_client()
        result = await echo.investigate(proposed_sql)

        await say(
            blocks=build_blocks(EchoBlocks.analysis_result(result)),
            channel=channel
        )

    @app.action("echo_reverify")
    async def action_reverify(ack, body, say, client):
        await ack()


async def process_command(
    command: str,
    query: str,
    user: str,
    channel: str,
    say,
    client,
    is_modal: bool = False
):
    """Process a command from Slack."""
    echo = await get_echo_client()
    audit = get_audit_logger()

    request_id = f"slack-{user}-{int(time.time() * 1000)}"

    # Scrub PII from query
    clean_query, pii_findings = scrub_sql_query(query)

    if pii_findings:
        audit.log_pii_scrubbed(request_id, [f["type"] for f in pii_findings], user)

    if not clean_query.strip() and command != "help":
        await _send_response(
            channel, client, say,
            blocks=build_blocks(EchoBlocks.error("No valid SQL query provided", query)),
            is_modal=is_modal
        )
        return

    # Audit log the command
    audit.log(
        event_type=AuditEventType.SLACK_COMMAND,
        actor_id=user,
        actor_type="user",
        request_id=f"slack-{user}-{int(time.time() * 1000)}",
        resource_type="sql_query",
        action=command,
        outcome="started",
        input_data=query,
        severity=AuditSeverity.INFO
    )

    # Show thinking indicator
    if not is_modal and say:
        thinking_msg = await say(blocks=build_blocks(EchoBlocks.analysis_started(clean_query)))

    try:
        if command in ("analyze", "a"):
            result = await echo.investigate_with_plan(clean_query)
            blocks = EchoBlocks.analysis_result(result)

            # Audit log
            audit.log_analysis_completed(
                request_id=f"slack-{user}-{int(time.time() * 1000)}",
                verdict=result.get("verdict", "unknown"),
                bugs_found=len(result.get("detected_bugs", [])),
                user_id=user
            )

        elif command in ("fix", "f"):
            result = await echo.fix(clean_query, verify=True)
            blocks = EchoBlocks.fix_result(result)

            # Audit log
            audit.log_fix_generated(
                request_id=f"slack-{user}-{int(time.time() * 1000)}",
                fix_applied=result.get("applied", False),
                user_id=user
            )

        elif command in ("plan", "p"):
            result = await echo.execution_plan(clean_query)
            blocks = build_blocks([
                HeaderBlock("📊 Execution Plan Analysis").to_dict(),
                DividerBlock().to_dict(),
                SectionBlock(f"```sql\n{clean_query[:500]}\n```").to_dict(),
                SectionBlock(f"**Summary:** {result.get('summary', 'N/A')}").to_dict(),
                SectionBlock(f"**Bottlenecks:** {len(result.get('bottlenecks', []))}").to_dict(),
                ActionsBlock(elements=[
                    ButtonElement("🔍 Full Analysis", "echo_analyze", "primary", clean_query[:200]),
                    ButtonElement("🛠 Fix Issues", "echo_fix", "default", clean_query[:200])
                ]).to_dict()
            ])

        elif command in ("guard", "g"):
            result = await echo.guard_inspect(clean_query)
            blocks = build_blocks([
                HeaderBlock("🛡 Query Guard Report").to_dict(),
                DividerBlock().to_dict(),
                SectionBlock(f"```sql\n{clean_query[:500]}\n```").to_dict(),
                SectionBlock(f"**Safe:** {result.get('safe', 'Unknown')}").to_dict(),
                SectionBlock(f"**Action:** {result.get('action', 'N/A')}").to_dict(),
            ])

        elif command in ("drift", "d"):
            result = await echo.schema_drift(clean_query)
            blocks = build_blocks([
                HeaderBlock("🔄 Schema Drift Detection").to_dict(),
                DividerBlock().to_dict(),
                SectionBlock(f"```sql\n{clean_query[:500]}\n```").to_dict(),
                SectionBlock(f"**Drifts Found:** {len(result.get('drifts', []))}").to_dict(),
            ])

        elif command in ("save", "s"):
            result = await echo.save_benchmark(clean_query)
            blocks = build_blocks([
                HeaderBlock("💾 Benchmark Save Result").to_dict(),
                DividerBlock().to_dict(),
                SectionBlock(f"```sql\n{clean_query[:500]}\n```").to_dict(),
                SectionBlock(f"**Status:** {result.get('status', 'Unknown')}").to_dict(),
                SectionBlock(f"**Message:** {result.get('message', '')}").to_dict(),
            ])

        elif command in ("memory", "m"):
            result = await echo.memory_search(clean_query)
            blocks = build_blocks([
                HeaderBlock("🧠 Smart Memory Search").to_dict(),
                DividerBlock().to_dict(),
                SectionBlock(f"```sql\n{clean_query[:500]}\n```").to_dict(),
                SectionBlock(f"**Found:** {result.get('found', False)}").to_dict(),
                *([SectionBlock(f"**Fixed SQL:**\n```sql\n{result['fixed_sql']}\n```").to_dict()] if result.get('found') else [])
            ])

        else:  # help
            blocks = EchoBlocks.help()

        # Add PII notice if anything was scrubbed
        if pii_findings:
            scrubber = get_scrubber()
            pii_report = scrubber.get_scrub_report(pii_findings)
            blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": f"🔒 {pii_report}"}]})

        await _send_response(channel, client, say, blocks=build_blocks(blocks), is_modal=is_modal)

        # Log success
        audit.log(
            event_type=AuditEventType.SLACK_COMMAND,
            actor_id=user,
            actor_type="user",
            action=command,
            outcome="success",
            severity=AuditSeverity.INFO
        )

    except Exception as e:
        logger.exception(f"Command processing failed: {e}")

        # Audit log the failure
        audit.log(
            event_type=AuditEventType.ANALYSIS_FAILED,
            actor_id=user,
            actor_type="user",
            action=command,
            outcome="failure",
            metadata={"error": str(e)},
            severity=AuditSeverity.CRITICAL
        )

        await _send_response(
            channel, client, say,
            blocks=build_blocks(EchoBlocks.error(str(e), clean_query)),
            is_modal=is_modal
        )


async def _send_response(
    channel: str,
    client,
    say,
    blocks: list,
    is_modal: bool = False,
    text: str = "ECHO Analysis"
):
    """Send response to Slack."""
    try:
        if is_modal:
            if client:
                await client.chat_postMessage(
                    channel=channel,
                    blocks=blocks,
                    text=text
                )
        elif say:
            await say(blocks=blocks, text=text)
        elif client:
            await client.chat_postMessage(
                channel=channel,
                blocks=blocks,
                text=text
            )
    except SlackApiError as e:
        logger.error(f"Failed to send Slack message: {e}")


def get_query_modal(action_type: str) -> dict:
    """Generate a modal view for query input."""
    primary = EchoBlocks._get_astrox_primary()
    return {
        "type": "modal",
        "callback_id": "echo_query_modal",
        "private_metadata": action_type,
        "title": {"type": "plain_text", "text": f"ECHO: {action_type.title()}", "emoji": True},
        "submit": {"type": "plain_text", "text": "Run", "emoji": True},
        "close": {"type": "plain_text", "text": "Cancel", "emoji": True},
        "blocks": [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*ECHO {action_type.title()}*\nPaste your SQL query below. PII will be auto-scrubbed."
                }
            },
            {"type": "divider"},
            {
                "type": "input",
                "block_id": "query_block",
                "label": {"type": "plain_text", "text": "SQL Query", "emoji": True},
                "element": {
                    "type": "plain_text_input",
                    "action_id": "query_input",
                    "multiline": True,
                    "placeholder": {"type": "plain_text", "text": "SELECT * FROM orders JOIN customers ..."}
                }
            }
        ]
    }


# ============================================================================
# FastAPI Routes
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint - Astryx style."""
    echo = await get_echo_client()
    echo_health = await echo.health_check()
    return {
        "status": "healthy",
        "bot": "ECHO Slack Bot",
        "version": "1.0.0",
        "design_system": settings.DESIGN_SYSTEM,
        "echo_api": echo_health,
        "theme": THEME_CONFIG["name"]
    }


@app.get("/ready")
async def readiness_check():
    """Readiness check for Kubernetes."""
    echo = await get_echo_client()
    try:
        await echo.health_check()
        return {"ready": True}
    except Exception:
        return {"ready": False}


@app.post("/slack/events")
async def slack_events(request: Request):
    """Slack Events API endpoint."""
    if slack_handler:
        return await slack_handler.handle(request)
    raise HTTPException(status_code=503, detail="Slack handler not initialized")


@app.post("/slack/commands")
async def slack_commands(request: Request):
    """Slack Slash Commands endpoint."""
    if slack_handler:
        return await slack_handler.handle(request)
    raise HTTPException(status_code=503, detail="Slack handler not initialized")


@app.post("/slack/interactions")
async def slack_interactions(request: Request):
    """Slack Interactions (buttons, modals) endpoint."""
    if slack_handler:
        return await slack_handler.handle(request)
    raise HTTPException(status_code=503, detail="Slack handler not initialized")


@app.post("/github/webhook")
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: str = Header(None),
    x_github_event: str = Header(None)
):
    """GitHub Webhook endpoint for PR analysis - Astryx mode."""
    payload = await request.body()

    if github_handler and not github_handler.verify_signature(payload, x_hub_signature_256 or ""):
        raise HTTPException(status_code=401, detail="Invalid GitHub signature")

    if x_github_event == "pull_request":
        import json
        payload_dict = json.loads(payload)

        # Process in background to respond quickly to GitHub
        background_tasks.add_task(process_github_pr, payload_dict)

    return {"status": "accepted"}


async def process_github_pr(payload: dict):
    """Process GitHub PR event in background."""
    try:
        echo = await get_echo_client()
        handler = get_github_handler(echo)

        # Handle the event
        result = await handler.handle_pull_request_event(payload, echo)

        if result.get("status") == "ready_for_analysis" and result.get("requires_diff_fetch"):
            logger.info(f"PR analysis ready for {result['context'].repo_full_name}#{result['context'].pr_number}")
            # Would fetch diff and analyze in production

    except Exception as e:
        logger.exception(f"GitHub PR processing failed: {e}")


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Liquid Glass Dashboard with Astryx Design System."""
    if templates:
        return templates.TemplateResponse("dashboard.html", {
            "request": request,
            "theme": THEME_CONFIG,
            "bot_name": settings.BOT_NAME,
            "bot_emoji": settings.BOT_EMOJI,
            "design_system": settings.DESIGN_SYSTEM,
            "astrox_tokens": ASTRYX_TOKENS
        })
    return HTMLResponse(content=LIQUID_GLASS_DASHBOARD_HTML, media_type="text/html")


@app.get("/dashboard/pr/{pr_number}", response_class=HTMLResponse)
async def pr_dashboard(request: Request, pr_number: int):
    """PR-specific dashboard view - Astryx theme."""
    if templates:
        return templates.TemplateResponse("pr_dashboard.html", {
            "request": request,
            "theme": THEME_CONFIG,
            "pr_number": pr_number,
            "design_system": settings.DESIGN_SYSTEM
        })
    return HTMLResponse(content=f"<h1>PR #{pr_number} Dashboard</h1>", media_type="text/html")


# ============================================================================
# Liquid Glass Dashboard HTML with Astryx Integration
# ============================================================================

LIQUID_GLASS_DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ECHO - SQL Intelligence Dashboard (Astryx Mode)</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
    <style>
        :root {
            --primary: #065F8C;
            --secondary: #0F172A;
            --accent: #10B981;
            --error: #EF4444;
            --warning: #F59E0B;
            --success: #059669;

            --glass-blur: 24px;
            --glass-opacity: 0.15;
            --glass-border: rgba(255, 255, 255, 0.08);
            --glass-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);

            --bg: #0F172A;
            --surface: #1E293B;
            --border: #475569;

            --text-primary: #F1F5F9;
            --text-secondary: #64748B;
            --text-muted: #94A3B8;

            --transition: 250ms ease-out;
        }

        * { margin: 0; padding: 0; box-sizing: border-box; }

        body {
            font-family: 'Space Grotesk', system-ui, sans-serif;
            background: var(--bg);
            color: var(--text-primary);
            min-height: 100vh;
            overflow-x: hidden;
        }

        .mono { font-family: 'JetBrains Mono', monospace; }

        /* Astryx Celestial Background */
        #stars, #meteors, #aurora {
            position: fixed;
            top: 0; left: 0;
            width: 100%; height: 100%;
            pointer-events: none;
            z-index: 0;
        }

        .star {
            position: absolute;
            border-radius: 50%;
            background: white;
            animation: twinkle 3s ease-in-out infinite;
        }

        .meteor {
            position: absolute;
            width: 2px;
            height: 100px;
            background: linear-gradient(to bottom, transparent, var(--primary), transparent);
            animation: meteor 8s linear infinite;
            transform: rotate(-45deg);
            opacity: 0.6;
        }

        .aurora {
            position: absolute;
            border-radius: 50%;
            filter: blur(120px);
            opacity: 0.1;
            animation: aurora 20s ease-in-out infinite;
        }

        @keyframes twinkle {
            0%, 100% { opacity: 0.3; transform: scale(1); }
            50% { opacity: 1; transform: scale(1.2); }
        }

        @keyframes meteor {
            0% { transform: translate(-100vh, 100vh) rotate(-45deg); opacity: 0; }
            10% { opacity: 0.6; }
            90% { opacity: 0.6; }
            100% { transform: translate(100vw, -100vw) rotate(-45deg); opacity: 0; }
        }

        @keyframes aurora {
            0%, 100% { transform: translate(-50%, -50%) scale(1); opacity: 0.1; }
            50% { transform: translate(-50%, -50%) scale(1.5); opacity: 0.2; }
        }

        /* Astryx Liquid Glass Components */
        .glass {
            background: rgba(255, 255, 255, var(--glass-opacity));
            backdrop-filter: blur(var(--glass-blur));
            -webkit-backdrop-filter: blur(var(--glass-blur));
            border: 1px solid var(--glass-border);
            box-shadow: var(--glass-shadow);
            border-radius: 16px;
        }

        .glass-card {
            @apply glass p-5 transition-all duration-300 hover:border-primary/30 hover:shadow-[0_8px_24px_rgba(6,95,140,0.15)];
        }

        .glass-panel {
            @apply glass p-6;
        }

        .btn-primary {
            @apply px-5 py-2.5 rounded-xl font-medium transition-all duration-200
                bg-gradient-to-r from-primary to-secondary text-white
                hover:from-primary/90 hover:to-secondary/90 hover:shadow-[0_8px_24px_rgba(6,95,140,0.3)]
                active:scale-[0.97] disabled:opacity-50;
        }

        .btn-secondary {
            @apply px-5 py-2.5 rounded-xl font-medium transition-all duration-200
                bg-white/5 border border-white/10 text-white
                hover:bg-white/10 hover:border-primary/30 active:scale-[0.97];
        }

        .btn-danger {
            @apply px-5 py-2.5 rounded-xl font-medium transition-all duration-200
                bg-red-500/20 border border-red-500/30 text-red-400
                hover:bg-red-500/10 hover:border-red-500/30 active:scale-[0.97];
        }

        .btn-ghost {
            @apply px-5 py-2.5 rounded-xl font-medium transition-all duration-200
                bg-transparent text-white hover:bg-white/5 hover:border-white/20 active:scale-[0.97];
        }

        .input-glass {
            @apply w-full px-4 py-3 rounded-xl bg-white/5 border border-white/10
                text-white placeholder-white/30 focus:outline-none
                focus:border-primary/30 focus:ring-2 focus:ring-primary/20
                transition-all duration-200;
        }

        .metric-card {
            @apply glass-card relative overflow-hidden;
        }

        .metric-card::before {
            content: '';
            position: absolute;
            top: 0; left: 0; right: 0;
            height: 2px;
            background: linear-gradient(90deg, var(--primary), var(--secondary));
        }

        .status-badge {
            @apply px-2.5 py-1 rounded-full text-xs font-medium;
        }

        .status-high { @apply status-badge bg-red-500/20 text-red-400 border border-red-500/30; }
        .status-medium { @apply status-badge bg-amber-500/20 text-amber-400 border border-amber-500/30; }
        .status-low { @apply status-badge bg-emerald-500/20 text-emerald-400 border border-emerald-500/30; }
        .status-clean { @apply status-badge bg-emerald-500/20 text-emerald-400 border border-emerald-500/30; }

        .sql-block {
            @apply mono text-sm bg-black/50 rounded-xl p-3 overflow-x-auto
                border border-white/5 text-primary;
        }

        .pipeline-step {
            @apply flex items-center gap-2 p-2 rounded-xl bg-white/5 border border-white/10
                transition-all duration-200;
        }

        .pipeline-step.suspicious {
            @apply border-red-500/50 bg-red-500/10;
        }

        .pipeline-step.success {
            @apply border-emerald-500/50 bg-emerald-500/10;
        }

        @media (prefers-reduced-motion: reduce) {
            *, *::before, *::after {
                animation-duration: 0.01ms !important;
                transition-duration: 0.01ms !important;
            }
        }

        ::-webkit-scrollbar { width: 8px; height: 8px; }
        ::-webkit-scrollbar-track { background: var(--bg); }
        ::-webkit-scrollbar-thumb { background: linear-gradient(var(--primary), var(--secondary)); border-radius: 4px; }
        ::-webkit-scrollbar-thumb:hover { background: linear-gradient(var(--secondary), var(--primary)); }
    </style>
</head>
<body>
    <div id="stars"></div>
    <div id="meteors"></div>
    <div id="aurora"></div>

    <div class="relative z-10 min-h-screen">
        <!-- Navigation -->
        <nav class="glass px-5 py-3 mx-4 mt-4 rounded-2xl border border-white/5">
            <div class="max-w-2xl mx-auto flex items-center justify-between">
                <div class="flex items-center gap-2">
                    <div class="w-8 h-8 rounded-xl bg-gradient-to-br from-primary to-secondary flex items-center justify-center text-white font-bold mono">
                        ◈
                    </div>
                    <span class="font-semibold text-lg">ECHO</div>
                    <span class="text-xs text-white/50">SQL Intelligence</span>
                </div>
                <div class="flex items-center gap-2">
                    <a href="/dashboard" class="text-white/60 hover:text-primary transition-colors text-sm">Dashboard</a>
                    <a href="/health" class="text-white/60 hover:text-primary transition-colors mono text-sm">Health</a>
                    <span class="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" title="Live"></span>
                </div>
            </div>
        </nav>

        <!-- Hero Section -->
        <section class="px-5 py-8 max-w-2xl mx-auto">
            <div class="glass-panel max-w-2xl mx-auto text-center">
                <h1 class="text-3xl md:text-4xl font-bold mb-3 bg-gradient-to-r from-primary to-secondary bg-clip-text text-transparent">
                    Proactive SQL Intelligence
                </h1>
                <p class="text-lg md:text-xl text-white/70 mb-6 max-w-2xl mx-auto">
                    ECHO catches silent SQL bugs that don't throw errors but corrupt your data.
                    Transform from reactive debugging to proactive prevention.
                </p>
                <div class="flex flex-wrap items-center justify-center gap-3">
                    <button class="btn-primary" onclick="openAnalyzeModal()">
                        Analyze Query
                    </button>
                    <button class="btn-secondary" onclick="openFixModal()">
                        Fix Query
                    </button>
                    <button class="btn-secondary" onclick="openPlanModal()">
                        Execution Plan
                    </button>
                </div>
            </div>
        </section>

        <!-- Features Grid - Astryx 5 Bug Types -->
        <section class="px-5 py-8">
            <h2 class="text-xl font-bold mb-6 text-center">Detection Capabilities</h2>
            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-3">
                <div class="glass-card group">
                    <div class="w-10 h-10 rounded-xl bg-red-500/20 flex items-center justify-center mb-3 group-hover:scale-110 transition-transform">
                        <svg class="w-5 h-5 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"/>
                        </svg>
                    </div>
                    <h3 class="text-sm font-medium mb-2">JOIN Fan-out</h3>
                    <p class="text-xs text-white/60">Row multiplication from non-unique keys</p>
                </div>
                <div class="glass-card group">
                    <div class="w-10 h-10 rounded-xl bg-amber-500/20 flex items-center justify-center mb-3 group-hover:scale-110 transition-transform">
                        <svg class="w-5 h-5 text-amber-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
                        </svg>
                    </div>
                    <h3 class="text-sm font-medium mb-2">Inflated Totals</h3>
                    <p class="text-xs text-white/60">SUM/COUNT on duplicated rows</p>
                </div>
                <div class="glass-card group">
                    <div class="w-10 h-10 rounded-xl bg-blue-500/20 flex items-center justify-center mb-3 group-hover:scale-110 transition-transform">
                        <svg class="w-5 h-5 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/>
                        </svg>
                    </div>
                    <h3 class="text-sm font-medium mb-2">Lost Rows LEFT JOIN</h3>
                    <p class="text-xs text-white/60">WHERE converts LEFT to INNER</p>
                </div>
                <div class="glass-card group">
                    <div class="w-10 h-10 rounded-xl bg-orange-500/20 flex items-center justify-center mb-3 group-hover:scale-110 transition-transform">
                        <svg class="w-5 h-5 text-orange-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/>
                        </svg>
                    </div>
                    <h3 class="text-sm font-medium mb-2">NULL Join Keys</h3>
                    <p class="text-xs text-white/60">NULL values fail to match</p>
                </div>
                <div class="glass-card group">
                    <div class="w-10 h-10 rounded-xl bg-emerald-500/20 flex items-center justify-center mb-3 group-hover:scale-110 transition-transform">
                        <svg class="w-5 h-5 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4"/>
                        </svg>
                    </div>
                    <h3 class="text-sm font-medium mb-2">Key Type Mismatch</h3>
                    <p class="text-xs text-white/60">INT vs VARCHAR casts</p>
                </div>
            </div>
        </section>

        <!-- Live Analysis Pipeline -->
        <section class="px-5 py-8">
            <h2 class="text-xl font-bold mb-6 text-center">Live Analysis Pipeline</h2>
            <div class="glass-panel">
                <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    <div>
                        <label class="block text-sm font-medium text-white/60 mb-2">SQL Query</label>
                        <textarea id="demoQuery" class="input-glass mono" rows="6" placeholder="Paste your SQL here...">SELECT o.status, SUM(o.amount) as total FROM orders o JOIN customers c ON o.customer_id = c.customer_id JOIN customer_addresses a ON c.customer_id = a.customer_id GROUP BY o.status;</textarea>
                    </div>
                    <div id="demoResult" class="space-y-3">
                        <div class="glass-card">
                            <p class="text-white/50 text-center py-4">Run analysis to see pipeline</p>
                        </div>
                    </div>
                </div>
                <div class="flex gap-3 mt-5">
                    <button id="analyzeBtn" class="btn-primary flex-1" onclick="runAnalysis()">Analyze</button>
                    <button id="fixBtn" class="btn-secondary flex-1" onclick="runFix()">Fix</button>
                    <button id="planBtn" class="btn-secondary flex-1" onclick="runPlan()">Plan</button>
                </div>
            </div>
        </section>

        <!-- Security & Integration -->
        <section class="px-5 py-8">
            <h2 class="text-xl font-bold mb-6 text-center">Enterprise Security</h2>
            <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div class="glass-card">
                    <div class="w-10 h-10 rounded-xl bg-primary/20 flex items-center justify-center mb-3">
                        <svg class="w-5 h-5 text-primary" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"/>
                        </svg>
                    </div>
                    <h3 class="text-sm font-medium mb-2">PII Scrubbing</h3>
                    <p class="text-xs text-white/60">All queries auto-scrubbed for sensitive data</p>
                </div>
                <div class="glass-card">
                    <div class="w-10 h-10 rounded-xl bg-secondary/20 flex items-center justify-center mb-3">
                        <svg class="w-5 h-5 text-secondary" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4"/>
                        </svg>
                    </div>
                    <h3 class="text-sm font-medium mb-2">Proactive PR Monitoring</h3>
                    <p class="text-xs text-white/60">GitHub webhook auto-analyzes SQL PR changes</p>
                </div>
                <div class="glass-card">
                    <div class="w-10 h-10 rounded-xl bg-success/20 flex items-center justify-center mb-3">
                        <svg class="w-5 h-5 text-success" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m5.618-4.491a3 3 0 014.243 0L15 9.924a3 3 0 01-.488 1.398H11a3 3 0 01-3-3H6a3 3 0 01-3-3v9a3 3 0 003 3z"/>
                        </svg>
                    </div>
                    <h3 class="text-sm font-medium mb-2">Zero Data Retention</h3>
                    <p class="text-xs text-white/60">Ephemeral analysis only</p>
                </div>
            </div>
        </section>

        <!-- Footer -->
        <footer class="px-5 py-6 border-t border-white/5">
            <div class="max-w-2xl mx-auto flex flex-col md:flex-row items-center justify-between gap-3 text-xs text-white/50">
                <p>ECHO SQL Intelligence • Astryx Mode v1.0.0</p>
                <div class="flex items-center gap-3">
                    <a href="#" class="hover:text-primary transition-colors">Docs</a>
                    <a href="#" class="hover:text-primary transition-colors">Security</a>
                    <a href="#" class="hover:text-primary transition-colors">Privacy</a>
                </div>
            </div>
        </footer>
    </div>

    <script>
        // ============================================
        // Celestial Background
        // ============================================
        const STAR_COUNT = 80;
        const METEOR_COUNT = 6;

        const starsContainer = document.getElementById('stars');
        const meteorsContainer = document.getElementById('meteors');
        const auroraContainer = document.getElementById('aurora');

        for (let i = 0; i < STAR_COUNT; i++) {
            const star = document.createElement('div');
            star.className = 'star';
            star.style.cssText = `
                left: ${Math.random() * 100}%;
                top: ${Math.random() * 100}%;
                width: ${Math.random() * 2 + 0.5}px;
                height: ${Math.random() * 2 + 0.5}px;
                animation-delay: ${Math.random() * 3}s;
                animation-duration: ${Math.random() * 2 + 2}s;
                opacity: ${Math.random() * 0.5 + 0.2};
            `;
            starsContainer.appendChild(star);
        }

        for (let i = 0; i < METEOR_COUNT; i++) {
            const meteor = document.createElement('div');
            meteor.className = 'meteor';
            meteor.style.cssStyle = `
                left: ${Math.random() * 100}%;
                top: -100px;
                animation-delay: ${Math.random() * 8}s;
                animation-duration: ${Math.random() * 4 + 6}s;
                opacity: ${Math.random() * 0.5 + 0.3};
            `;
            meteorsContainer.appendChild(meteor);
        }

        for (let i = 0; i < 3; i++) {
            const aurora = document.createElement('div');
            aurora.className = 'aurora';
            const colors = ['var(--primary)', 'var(--secondary)', 'var(--accent)'];
            aurora.style.cssText = `
                left: ${Math.random() * 100}%;
                top: ${Math.random() * 100}%;
                width: ${Math.random() * 300 + 200}px;
                height: ${Math.random() * 300 + 200}px;
                background: ${colors[i % colors.length]};
                animation-delay: ${Math.random() * 10}s;
                animation-duration: ${Math.random() * 10 + 15}s;
            `;
            auroraContainer.appendChild(aurora);
        }

        // ============================================
        // Analysis Pipeline
        // ============================================
        const demoQuery = document.getElementById('demoQuery');
        const demoResult = document.getElementById('demoResult');
        const analyzeBtn = document.getElementById('analyzeBtn');
        const fixBtn = document.getElementById('fixBtn');
        const planBtn = document.getElementById('planBtn');

        async function callEchoAPI(endpoint, sql) {
            try {
                const response = await fetch(`/api/echo/${endpoint}`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ sql })
                });
                return await response.json();
            } catch (e) {
                console.error('ECHO API error:', e);
                return { error: e.message };
            }
        }

        function renderPipeline(result) {
            if (!result || !result.step_trace) {
                return '<p class="text-white/50 text-center py-4">No pipeline data</p>';
            }

            const steps = result.step_trace;
            const suspicious = result.first_suspicious_step;

            return steps.map((step, i) => {
                const isSuspicious = step.step_id === suspicious;
                const status = step.status === 'success' ? 'success' : (step.status === 'failed' ? 'failed' : 'pending');
                const cls = isSuspicious ? 'suspicious' : status;

                return `
                    <div class="pipeline-step ${cls}">
                        <span class="w-6 h-6 rounded-full flex items-center justify-center mono text-xs font-bold">
                            ${i + 1}
                        </span>
                        <span class="mono text-sm font-medium w-20">${step.step_type}</span>
                        <span class="flex-1 mono text-white/60">${step.name || ''}</span>
                        <span class="mono text-lg font-bold ${isSuspicious ? 'text-red-400' : 'text-emerald-400'}">
                            ${step.row_count !== null ? step.row_count.toLocaleString() : '—'}
                        </span>
                        <span class="text-white/40 mono text-xs">${step.row_count !== null ? 'rows' : ''}</span>
                        ${isSuspicious ? '<span class="status-high">SUSPICIOUS</span>' : ''}
                    </div>
                `;
            }).join('');
        }

        function renderResult(result) {
            if (result.error) {
                return `<div class="glass-card"><p class="text-red-400">Error: ${result.error}</p></div>`;
            }

            const verdict = result.verdict || 'unknown';
            const verdictInfo = {
                'no_issues_found': {emoji: '✅', label: 'Clean', color: 'text-emerald-400'},
                'issues_found': {emoji: '⚠️', label: 'Issues Found', color: 'text-amber-400'},
                'error': {emoji: '❌', label: 'Error', color: 'text-red-400'}
            };
            const v = verdictInfo[verdict] || {emoji: '❓', label: 'Unknown', color: 'text-white/50'};

            let html = `<div class="glass-card">
                <div class="flex items-center justify-between mb-3">
                    <span class="text-2xl">${v.emoji}</span>
                    <span class="font-bold ${v.color}">${v.label}</span>
                </div>`;

            if (result.detected_bugs && result.detected_bugs.length > 0) {
                html += '<div class="space-y-2 mb-3">';
                result.detected_bugs.forEach(bug => {
                    const severityColor = {
                        'High': 'text-red-400 border-red-500/30 bg-red-500/10',
                        'Medium': 'text-amber-400 border-amber-500/30 bg-amber-500/10',
                        'Low': 'text-emerald-400 border-emerald-500/30 bg-emerald-500/10'
                    }[bug.severity] || 'text-white/60';
                    html += `
                        <div class="p-2 rounded-xl border ${severityColor}">
                            <div class="flex items-center gap-1 mb-1">
                                <span class="font-bold">${bug.bug_type}</span>
                                <span class="px-1 py-0.5 rounded text-xs font-medium ${severityColor}">${bug.severity}</span>
                            </div>
                            <p class="text-white/70 text-sm">${bug.description?.slice(0, 150)}</p>
                            ${bug.suspicious_step_id ? `<p class="mono text-xs text-white/50 mt-0.5">Step: ${bug.suspicious_step_id}</p>` : ''}
                        </div>
                    `;
                });
                html += '</div>';
            }

            html += `
                <div class="pt-3 border-t border-white/5">
                    <div class="grid grid-cols-2 gap-2 text-center text-sm">
                        <div><span class="mono text-lg font-bold">${result.step_trace?.length || 0}</span><br><span class="text-white/50">Steps</span></div>
                        <div><span class="mono text-lg font-bold">${result.profiling?.total_ms?.toFixed(0) || 0}</span><br><span class="text-white/50">ms Total</span></div>
                    </div>
                    <div class="mt-2">
                        <strong class="block mb-1">Pipeline:</strong>
                        <div class="space-y-1">${renderPipeline(result)}</div>
                    </div>
                </div>
            </div>`;
            return html;
        }

        async function runAnalysis() {
            const sql = demoQuery.value.trim();
            if (!sql) return alert('Please enter a SQL query');

            analyzeBtn.disabled = true;
            analyzeBtn.textContent = 'Analyzing...';
            demoResult.innerHTML = '<div class="glass-card"><p class="text-white/50 text-center py-4">Running analysis...</p></div>';

            const result = await callEchoAPI('investigate', sql);
            demoResult.innerHTML = renderResult(result);

            analyzeBtn.disabled = false;
            analyzeBtn.textContent = 'Analyze';
        }

        async function runFix() {
            const sql = demoQuery.value.trim();
            if (!sql) return alert('Please enter a SQL query');

            fixBtn.disabled = true;
            fixBtn.textContent = 'Generating Fix...';
            demoResult.innerHTML = '<div class="glass-card"><p class="text-white/50 text-center py-4">Generating and verifying fix...</p></div>';

            const result = await callEchoAPI('fix', sql);
            demoResult.innerHTML = renderResult(result);

            fixBtn.disabled = false;
            fixBtn.textContent = 'Fix';
        }

        async function runPlan() {
            const sql = demoQuery.value.trim();
            if (!sql) return alert('Please enter a SQL query');

            planBtn.disabled = true;
            planBtn.textContent = 'Analyzing Plan...';
            demoResult.innerHTML = '<div class="glass-card"><p class="text-white/50 text-center py-4">Analyzing execution plan...</p></div>';

            const result = await callEchoAPI('plan', sql);
            demoResult.innerHTML = `
                <div class="glass-card">
                    <h3 class="font-bold text-sm mb-2">Execution Plan Analysis</h3>
                    <p class="text-white/60 text-sm mb-2">${result.summary || 'No summary'}</p>
                    <div class="sql-block text-xs">${JSON.stringify(result, null, 2).slice(0, 1200)}</div>
                </div>
            `;

            planBtn.disabled = false;
            planBtn.textContent = 'Plan';
        }

        // Run on load
        runAnalysis();

        // ============================================
        // Modal Functions
        // ============================================
        function openAnalyzeModal() {
            openModal('analyze');
        }
        function openFixModal() {
            openModal('fix');
        }
        function openPlanModal() {
            openModal('plan');
        }

        function openModal(type) {
            const modal = document.createElement('div');
            modal.className = 'fixed inset-0 z-50 flex items-center justify-center p-4';
            modal.innerHTML = `
                <div class="absolute inset-0 bg-black/70 backdrop-blur-sm" onclick="this.parentElement.remove()"></div>
                <div class="glass-panel w-full max-w-2xl relative max-h-[80vh] overflow-auto">
                    <div class="flex items-center justify-between mb-4">
                        <h2 class="text-xl font-bold">ECHO: ${type.charAt(0).toUpperCase() + type.slice(1)}</h2>
                        <button onclick="this.closest('.fixed').remove()" class="text-white/50 hover:text-white text-xl leading-none">&times;</button>
                    </div>
                    <textarea id="modalQuery" class="input-glass mono mb-4" rows="8" placeholder="Paste your SQL query here..."></textarea>
                    <div class="flex gap-2">
                        <button class="btn-primary" onclick="runModalAction('${type}')">Run ${type.charAt(0).toUpperCase() + type.slice(1)}</button>
                        <button class="btn-ghost" onclick="this.closest('.fixed').remove()">Cancel</button>
                    </div>
                    <div id="modalResult" class="mt-3"></div>
                </div>
            `;
            document.body.appendChild(modal);
        }

        async function runModalAction(type) {
            const sql = document.getElementById('modalQuery').value.trim();
            const resultDiv = document.getElementById('modalResult');
            if (!sql) return;

            resultDiv.innerHTML = '<div class="glass-card"><p class="text-white/50 text-center py-4">Processing...</p></div>';

            const endpoint = type === 'analyze' ? 'investigate' : type === 'fix' ? 'fix' : 'plan';
            const result = await callEchoAPI(endpoint, sql);
            resultDiv.innerHTML = renderResult(result);
        }

        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                const modal = document.querySelector('.fixed.inset-0');
                if (modal) modal.remove();
            }
        });
    </script>
</body>
</html>
"""