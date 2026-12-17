# Playwright Tests for ECHO

End-to-end tests for ECHO Dashboard, API, and Slack Bot integration.

## Quick Start

```bash
# 1. Install Playwright and browsers
cd C:\Users\Lenovo\OneDrive\Desktop\Echo-main
pip install playwright pytest-playwright
playwright install chromium

# 2. Start the application (in separate terminal)
python run_all.py

# 3. Run tests
# All tests
pytest tests/playwright/ -v

# Only dashboard UI tests (no API needed)
pytest tests/playwright/test_dashboard.py -v

# Only API tests (requires running API)
pytest tests/playwright/test_api.py -v -m api

# Only bot integration tests
pytest tests/playwright/test_bot.py -v -m api

# With headed browser (see what's happening)
pytest tests/playwright/ -v --headed

# With slow motion
pytest tests/playwright/ -v --slowmo=1000
```

## Test Categories

| File | Description | Requires API |
|------|-------------|--------------|
| `test_dashboard.py` | Dashboard UI, interactions, responsiveness, accessibility | Some |
| `test_api.py` | Direct API endpoint testing | Yes |
| `test_bot.py` | Slack Bot integration via dashboard | Yes |

## Running Specific Tests

```bash
# Run only load tests
pytest tests/playwright/test_dashboard.py::TestDashboardLoad -v

# Run only interaction tests
pytest tests/playwright/test_dashboard.py::TestDashboardInteractions -v

# Run only API tests
pytest tests/playwright/test_api.py -v -m api

# Run only bot tests
pytest tests/playwright/test_bot.py -v -m api

# Run performance tests
pytest tests/playwright/ -v -m perf

# Run accessibility tests
pytest tests/playwright/test_dashboard.py::TestDashboardAccessibility -v
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `ECHO_DASHBOARD_URL` | `http://localhost:8501` | Dashboard URL |
| `ECHO_API_URL` | `http://localhost:8000` | API URL |

## CI/CD Integration

```yaml
# .github/playwright.yml
name: Playwright Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install playwright pytest-playwright
          playwright install chromium
      - name: Start services
        run: |
          python run_all.py &
          sleep 60  # wait for services
      - name: Run Playwright tests
        run: pytest tests/playwright/ -v
      - name: Upload screenshots on failure
        if: failure()
        uses: actions/upload-artifact@v4
        with:
          name: playwright-screenshots
          path: test-results/
```

## Debugging

```bash
# Run with debug output
DEBUG=pw:api pytest tests/playwright/test_dashboard.py -v --headed

# Generate trace
pytest tests/playwright/test_dashboard.py --trace=on

# Open trace viewer
playwright show-trace trace.zip
```

## Test Markers

| Marker | Description |
|--------|-------------|
| `@pytest.mark.api` | Requires running API |
| `@pytest.mark.perf` | Performance test |

Run only API tests: `pytest -m api`
Run only perf tests: `pytest -m perf`
Skip API tests: `pytest -m "not api"`