# ECHO Slack Bot - Deployment Checklist

## 📋 Pre-Deployment Checklist

### 1. Environment Configuration
- [ ] Copy `.env.example` to `.env` in `bot/`
- [ ] Set `SLACK_BOT_TOKEN` - from Slack App management
- [ ] Set `SLACK_SIGNING_SECRET` - from Slack App management
- [ ] Set `SLACK_APP_TOKEN` - for Socket Mode (optional)
- [ ] Set `ECHO_API_URL` - URL of ECHO API backend (e.g., `http://localhost:8000` or production URL)
- [ ] Set `ECHO_API_TIMEOUT` - request timeout in seconds (default: 30)
- [ ] Set `PII_SCRUBBING_ENABLED` - `true` or `false`
- [ ] Set `ENCRYPTION_KEY` - 32-character key for sensitive data (optional)
- [ ] Set `BOT_NAME` - display name (default: "Echo")
- [ ] Set `BOT_EMOJI` - emoji identifier (default: "◈")
- [ ] Set `LOG_LEVEL` - `DEBUG`, `INFO`, `WARNING`, `ERROR`
- [ ] Set `LOG_FORMAT` - `json` or `text`

### 2. GitHub Integration (Optional)
- [ ] Set `GITHUB_WEBHOOK_SECRET` - secret for verifying webhook signatures
- [ ] Set `PR_ANALYSIS_ENABLED` - `true` to enable PR scanning
- [ ] Configure GitHub App with proper permissions:
  - `contents:read` - to fetch PR diffs
  - `pull-requests:read` - to read PR metadata
  - `metadata:read` - to read PR information

### 3. Slack App Configuration
- [ ] Create Slack App at https://api.slack.com/apps/
- [ ] Bot Token Scopes (add these):
  - `apps:read` - for app mention events
  - `channels:read` - for DM detection
  - `chat:write` - to send messages
  - `commands:admin` - for slash commands
  - `commands:write` - to register commands
  - `im:read` - for direct messages
  - `im:write` - to reply to DMs
  - `mpim:read` - for group DMs
  - `mpim:write` - to reply in group DMs
  - `reactions:read` - for analyzing reactions
  - `users:read` - to get user info
  - `users:read.email` - to get user email
- [ ] Add slash command `/echo`:
  - Request URL: `https://your-bot-domain.com/slack/commands`
  - Enable "Escape Channel Names"
- [ ] Add event subscriptions:
  - `app_mention` - for `@Echo` mentions
  - `message` - for direct messages (optional)
- [ ] Verify Request URL with Slack
- [ ] Set Signing Secret in bot config

### 4. ECHO API Backend
- [ ] Ensure ECHO API is running at configured `ECHO_API_URL`
- [ ] API endpoints available:
  - `GET /health` - health check
  - `POST /investigate` - SQL analysis
  - `POST /fix` - fix generation with verification
  - `POST /execution-plan` - DuckDB execution plan
  - `POST /schema-drift` - schema drift detection
  - `POST /memory-search` - Smart Memory lookup
  - `POST /save-benchmark` - save benchmark cases
- [ ] Verify API responds correctly with test SQL: `SELECT SUM(o.amount) FROM orders o JOIN customer_addresses a ON o.customer_id = a.customer_id;`
- [ ] Ensure PostgreSQL is configured for benchmark storage (if saving cases)

### 5. Ollama / LLM Configuration (for explanations)
- [ ] Install Ollama: https://ollama.com
- [ ] Pull model: `ollama pull llama3.2` (or your preferred model)
- [ ] Start Ollama: `ollama serve`
- [ ] Configure `ECHO_LLM_PROVIDER=ollama`
- [ ] Set `ECHO_LLM_BASE_URL=http://localhost:11434/v1`
- [ ] Set `ECHO_LLM_MODEL=llama3.2`
- [ ] OR configure OpenAI/Anthropic API keys if using hosted LLMs

### 6. Security Review
- [ ] Verify `SLACK_SIGNING_SECRET` is kept secure (not committed to repo)
- [ ] Verify `PII_SCRUBBING_ENABLED=true` for production
- [ ] Ensure no hardcoded secrets in codebase
- [ ] Verify HMAC signature validation is active
- [ ] Test PII scrubbing with sample queries containing:
  - Email addresses
  - Phone numbers
  - API keys/tokens
  - SSN numbers
  - Connection strings

### 7. Docker Deployment
- [ ] Build and run with: `docker compose -f bot/docker-compose.yml up --build -d`
- [ ] Verify all services start:
  - `api` - FastAPI backend
  - `postgres` - PostgreSQL for benchmark storage
  - `ollama` - LLM service (optional)
  - `echo-bot` - Slack Bot service on port 8080
- [ ] Check health endpoints:
  - `http://localhost:8080/health`
  - `http://localhost:8000/health`
- [ ] Test Slack Bot responds in a test channel

### 8. Testing Checklist
- [ ] Test `/echo-analyze` command with clean SQL (no bugs)
- [ ] Test `/echo-analyze` command with buggy SQL (JOIN fan-out, inflated totals, etc.)
- [ ] Test `/echo-fix` command with verification
- [ ] Test `/echo-plan` command for execution plans
- [ ] Test `/echo-guard` command for security scanning
- [ ] Test `/echo-drift` command for schema drift
- [ ] Test `/echo-save` command to save benchmark cases
- [ ] Test modal interactions (analyze/fix/plan modals)
- [ ] Test button interactions (copy fix, re-analyze, etc.)
- [ ] Test PR webhook endpoint with sample payload
- [ ] Test error handling for malformed SQL
- [ ] Test PII scrubbing with various input patterns

### 9. Monitoring & Observability
- [ ] Verify logs are outputting correctly (JSON format by default)
- [ ] Set up log aggregation if needed (ELK, Datadog, etc.)
- [ ] Monitor Slack API error rates
- [ ] Monitor ECHO API response times
- [ ] Set up alerting for failed analyses
- [ ] Monitor Docker container health

### 9. Browser Compatibility
- [ ] Test dashboard in Chrome, Firefox, Safari, Edge
- [ ] Verify responsive design on mobile/tablet/desktop
- [ ] Test dark mode (if applicable)
- [ ] Verify reduced motion preferences work

### 10. Post-Launch
- [ ] Monitor first 24 hours of Slack interactions
- [ ] Collect user feedback on usefulness
- [ ] Track bug detection rates
- [ ] Monitor false positive/negative rates
- [ ] Plan feature enhancements based on usage

## 🚀 Quick Start Commands

```bash
# 1. Initialize environment
cd C:\Users\Lenovo\OneDrive\Desktop\Echo-main
cp bot\.env.example bot\.env
# Edit bot/.env with your values

# 2. Start all services
docker compose -f bot/docker-compose.yml up --build -d

# 2a. Or start just the bot:
cd bot
uvicorn bot.app:app --host 0.0.0.0 --port 8080

# 3. Test the bot
# In Slack, type: /echo-analyze SELECT SUM(amount) FROM orders o JOIN customer_addresses a ON o.customer_id = a.customer_id;

# 4. Test PR monitoring
# Push a PR with SQL changes to your GitHub repo
# The bot will automatically analyze and comment
```

## 🆘 Troubleshooting

| Issue | Solution |
|-------|----------|
| Bot not responding | Check `SLACK_BOT_TOKEN` and signing secret |
| API calls failing | Verify `ECHO_API_URL` and ensure ECHO backend is running |
| PII not being scrubbed | Ensure `PII_SCRUBBING_ENABLED=true` and restart bot |
| PR webhook not firing | Verify `GITHUB_WEBHOOK_SECRET` and GitHub App permissions |
| Dashboard not loading | Check static file serving and Tailwind CSS config |
| Slow performance | Verify Ollama is running with correct model, reduce STAR_COUNT if needed |

## 📞 Support

- **GitHub Issues**: https://github.com/meta/astryx/issues (for design system questions)
- **Slack API Questions**: https://api.slack.com/support
- **ECHO Engine**: Check `bot/logs/` directory for detailed logs
- **Security**: Contact principal architect for security concerns