"""Playwright test configuration and fixtures for ECHO project."""
import os
import pytest
from playwright.async_api import async_playwright


@pytest.fixture(scope="session")
def base_url():
    """Base URL for the ECHO dashboard."""
    return os.getenv("ECHO_DASHBOARD_URL", "http://localhost:8501")


@pytest.fixture(scope="session")
def api_url():
    """Base URL for the ECHO API."""
    return os.getenv("ECHO_API_URL", "http://localhost:8000")


@pytest.fixture(scope="function")
async def page():
    """Create a new browser page for each test."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 720},
            ignore_https_errors=True,
        )
        page = await context.new_page()
        yield page
        await context.close()
        await browser.close()


@pytest.fixture(scope="function")
async def authenticated_page(page, base_url):
    """Page that's already navigated to the dashboard."""
    await page.goto(base_url, wait_until="networkidle")
    # Wait for Streamlit to fully load
    await page.wait_for_selector('[data-testid="stApp"]', timeout=30000)
    yield page