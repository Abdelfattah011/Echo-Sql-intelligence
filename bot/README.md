# ECHO Slack Bot - Collaborative SQL Intelligence Platform

Transforms ECHO from a reactive debugging tool into a **proactive, collaborative SQL Intelligence platform** that lives where your team works: **Slack** and **GitHub**.

## 🎯 Core Capabilities

| Feature | Description |
|---------|-------------|
| **On-Demand Analysis** | `@Echo analyze SELECT ...` - Instant SQL debugging in Slack |
| **Proactive PR Monitoring** | Auto-analyzes SQL changes in GitHub PRs, posts findings as comments |
| **Fix Generation** | Generates verified fixes with before/after proof |
| **Security First** | PII scrubbing (30+ patterns), HMAC verification, SQL injection blocking |
| **Audit Trail** | Tamper-evident audit logs for compliance (SOC2/GDPR ready) |
| **Astryx Design** | Meta-inspired liquid glass UI with celestial background |

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.12+
- Slack App with Bot Token & Signing Secret
- GitHub Personal Access Token (for PR comments)
- ECHO API running at `ECHO_API_URL`
- (Optional) Ollama for LLM explanations

### 2. Configuration
```bash
cd bot
cp .env.example .env
# Edit .env with your tokens
```

Required environment variables:
```env
SLACK_BOT_TOKEN=xoxb-your-token
SLACK_SIGNING_SECRET=your-secret
SLACK_APP_TOKEN=xapp-your-app-token  # for Socket Mode

ECHO_API_URL=http://localhost:8000
ECHO_API_TIMEOUT=30

GITHUB_TOKEN=ghp-your-github-token
GITHUB_WEBHOOK_SECRET=your-webhook-secret
```

### 3. Run Locally
```bash
# Install dependencies
pip install -r ../requirements.txt

# Run the bot
uvicorn bot.app:app --host 0.0.0.0 --port 8080 --reload
```

### 4. Deploy with Docker
```bash
docker compose -f bot/docker-compose.yml up --build -d
```

## 📋 Slack Commands

| Command | Description |
|---------|-------------|
| `/echo analyze <SQL>` | Full analysis with step trace |
| `/echo fix <SQL>` | Generate & verify fix |
| `/echo plan <SQL>` | Execution plan analysis |
| `/echo guard <SQL>` | Security scan |
| `/echo drift <SQL>` | Schema drift detection |
| `/echo save <SQL>` | Save to benchmark |
| `/echo memory <SQL>` | Smart Memory lookup |

**Mention Bot:** `@Echo analyze SELECT * FROM orders JOIN customers...`

## 🔧 GitHub Integration

### Webhook Setup
1. Go to GitHub Repo → Settings → Webhooks
2. Add webhook: `https://your-domain.com/github/webhook`
3. Content type: `application/json`
4. Events: Pull requests (opened, synchronize, reopened)
4. Secret: `GITHUB_WEBHOOK_SECRET`

### What Happens
1. Developer opens PR with SQL changes
2. ECHO fetches diff via GitHub API
3. Extracts SQL from added/modified lines
5. Runs full ECHO analysis (5 detectors)
6. Posts **analysis summary** as PR comment
7. Posts **line-specific fix suggestions** as review comments

## 📊 Astryx Design System

- **Primary**: `#065F8C` (Meta Blue)
- **Secondary**: `#0F172A` (Dark Slate)
- **Accent**: `#10B981` (Success Green)
- **Full Palette**: Slate/Blue/Gray 50-900
- **Typography**: System fonts + JetBrains Mono
- **Liquid Glass**: Blurred panels, celestial background

## 🔒 Security Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    ZERO-TRUST ARCHITECTURE                  │
├─────────────────────────────────────────────────────────────┤
│  Slack Requests    │ HMAC-SHA256 verification (anti-replay) │
│  GitHub Webhooks   │ HMAC-SHA256 signature verification     │
│  PII Scrubbing     │ 30+ patterns (email, phone, keys, etc) │
│  SQL Injection     │ Query Guard blocks unsafe patterns      │
│  Ephemeral Data    │ No persistence of SQL payloads          │
│  Audit Logging     │ Tamper-evident hash chain + alerts      │
└─────────────────────────────────────────────────────────────┘
```

### PII Patterns Detected (30+)
- Email addresses, Phone numbers (US/Intl)
- Credit cards (Luhn validated)
- SSN, API keys (AWS, GitHub, GitLab, Slack)
- JWT tokens, Private keys
- Connection strings, IP addresses
- Cloud identifiers (GCP, Azure)

## 📝 Audit Logging

### Events Tracked
- **Analysis**: started, completed, failed
- **Fixes**: generated, verified, applied, rejected
- **PR**: analyzed, comments posted, reviews created
- **Security**: SQL injection blocked, PII scrubbed, unauthorized access
- **System**: startup, shutdown, config changes

### Features
- **Tamper-Evident**: SHA-256 hash chain
- **Structured JSON**: ELK/Splunk compatible
- **PII Redaction**: Automatic in logs
- **Real-time Alerts**: Slack webhook for critical events
- **Compliance Export**: Date/type filtered exports

## 🚀 CI/CD Quality Gate

### GitHub Actions Workflows

| Workflow | Trigger | Purpose |
|----------|---------|---------|
| `echo-quality-gate.yml` | PR to main | Blocks merge if detection rate drops |
| `slack-bot-deploy.yml` | Push to main | Builds & deploys Slack Bot |
| `scheduled-health-report.yml` | Daily/Weekly | Sends health reports to Slack |

### Quality Gate Metrics
- **Detection Rate**: Must not drop below baseline
- **False Positive Rate**: Must not increase above baseline
- **Per-Type Detection**: Each bug type tracked separately
- **Right Step Accuracy**: Must maintain accuracy
- **Performance**: Avg execution time tracked

## 📁 Project Structure

```
bot/
├── app.py                      # Main FastAPI + Slack Bolt app
├── config/
│   └── settings.py             # Astryx design system config
├── middleware/
│   ├── pii_scrubber.py         # 30+ PII patterns
│   ├── slack_verification.py   # HMAC verification
│   └── audit_log.py            # Tamper-evident audit logging
├── services/
│   ├── echo_client.py          # ECHO API async client
│   ├── github_webhook.py       # PR analysis & comment posting
│   └── github_client.py        # GitHub API client
├── components/
│   └── slack_blocks.py         # Astryx-themed Block Kit
├── config/
│   └── settings.py             # Pydantic settings
├── .env.example                # Configuration template
├── Dockerfile                  # Container image
├── docker-compose.yml          # Full stack deployment
├── DEPLOYMENT_CHECKLIST.md     # 60-item checklist
└── README.md                   # This file
```

## 🔧 Configuration Reference

### Required Variables
```env
# Slack (REQUIRED)
SLACK_BOT_TOKEN=xoxb-...
SLACK_SIGNING_SECRET=...
SLACK_APP_TOKEN=xapp-...

# ECHO API
ECHO_API_URL=http://localhost:8000

# GitHub (for PR comments)
GITHUB_TOKEN=ghp_...
GITHUB_WEBHOOK_SECRET=...

# Optional
DATABASE_URL=postgresql://...
AUDIT_ALERT_WEBHOOK=https://hooks.slack.com/...
```

## 🧪 Testing

```bash
# Run tests
pip install pytest pytest-asyncio httpx
python -m pytest bot/ -v

# Lint
pip install ruff
ruff check bot/
ruff format --check bot/

# Type check
pip install mypy
mypy bot/ --ignore-missing-imports
```

## 📈 Monitoring

### Health Endpoints
- `GET /health` - Bot + ECHO API health
- `GET /ready` - Kubernetes readiness probe

### Slack Channel Reports
Daily/weekly health reports with:
- Detection rates by bug type
- False positive trends
- Performance metrics
- Baseline comparisons

## 🤝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature/amazing-feature`
3. Run tests & lint: `make check`
4. Commit changes: `git commit -m 'Add amazing feature'`
5. Push branch: `git push origin feature/amazing-feature`
6. Open Pull Request

## 📄 License

MIT License - see LICENSE file for details.

## 🙏 Acknowledgments

- **ECHO Engine** - Core SQL intelligence
- **Astryx** - Meta's design system
- **Slack Bolt** - Slack integration framework
- **sqlglot** - SQL parsing
- **DuckDB** - In-memory SQL execution

---

**Built with ❤️ for teams who take SQL quality seriously.**

*ECHO: Your data is wrong. ECHO finds out why.*