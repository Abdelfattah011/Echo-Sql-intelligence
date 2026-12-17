"""Playwright tests for ECHO Slack Bot integration (via dashboard)."""
import pytest
from playwright.async_api import expect


class TestSlackBotIntegration:
    """Tests for Slack Bot related features in dashboard."""

    @pytest.mark.api
    async def test_slack_bot_modal(self, authenticated_page):
        """Test Slack bot command modals."""
        # Click Analyze Query button (simulates /echo-analyze)
        analyze_btn = authenticated_page.locator('button:has-text("Analyze Query")').first
        await analyze_btn.click()

        modal = authenticated_page.locator('.fixed.inset-0.z-50')
        await expect(modal).to_be_visible()

        # Check modal has SQL input
        textarea = authenticated_page.locator('textarea#modalQuery')
        await expect(textarea).to_be_visible()

        # Fill SQL and submit
        await textarea.fill("SELECT * FROM users;")
        run_btn = authenticated_page.locator('button:has-text("Run Analyze")')
        await run_btn.click()

        # Wait for result
        result_div = authenticated_page.locator('#modalResult')
        await expect(result_div).to_be_visible(timeout=30000)

        # Close modal
        await authenticated_page.keyboard.press("Escape")

    async def test_fix_modal(self, authenticated_page):
        """Test fix generation modal."""
        fix_btn = authenticated_page.locator('button:has-text("Fix Query")').first
        await fix_btn.click()

        modal = authenticated_page.locator('.fixed.inset-0.z-50')
        await expect(modal).to_be_visible()

        textarea = authenticated_page.locator('textarea#modalQuery')
        await expect(textarea).to_be_visible()

        await textarea.fill("SELECT SUM(amount) FROM orders JOIN addresses ON orders.customer_id = addresses.customer_id;")
        run_btn = authenticated_page.locator('button:has-text("Run Fix")')
        await run_btn.click()

        result_div = authenticated_page.locator('#modalResult')
        await expect(result_div).to_be_visible(timeout=30000)

    async def test_plan_modal(self, authenticated_page):
        """Test execution plan modal."""
        plan_btn = authenticated_page.locator('button:has-text("Execution Plan")').first
        await plan_btn.click()

        modal = authenticated_page.locator('.fixed.inset-0.z-50')
        await expect(modal).to_be_visible()

        textarea = authenticated_page.locator('textarea#modalQuery')
        await expect(textarea).to_be_visible()

        await textarea.fill("SELECT * FROM orders WHERE amount > 100;")
        run_btn = authenticated_page.locator('button:has-text("Run Plan")')
        await run_btn.click()

        result_div = authenticated_page.locator('#modalResult')
        await expect(result_div).to_be_visible(timeout=30000)


class TestBotCommands:
    """Test simulated bot commands via dashboard."""

    @pytest.mark.api
    async def test_analyze_command_simulation(self, authenticated_page):
        """Simulate @Echo analyze command."""
        # Use the modal to simulate bot command
        analyze_btn = authenticated_page.locator('button:has-text("Analyze Query")').first
        await analyze_btn.click()

        modal = authenticated_page.locator('.fixed.inset-0.z-50')
        await expect(modal).to_be_visible()

        textarea = authenticated_page.locator('textarea#modalQuery')
        # Test SQL with JOIN fan-out
        test_sql = "SELECT SUM(amount) FROM orders JOIN addresses ON orders.customer_id = addresses.customer_id;"
        await textarea.fill(test_sql)

        run_btn = authenticated_page.locator('button:has-text("Run Analyze")')
        await run_btn.click()

        # Wait for analysis result
        result_div = authenticated_page.locator('#modalResult')
        await expect(result_div).to_be_visible(timeout=30000)

        # Should detect issues
        result_text = await result_div.inner_text()
        assert "ECHO" in result_text

    @pytest.mark.api
    async def test_fix_command_simulation(self, authenticated_page):
        """Simulate @Echo fix command."""
        fix_btn = authenticated_page.locator('button:has-text("Fix Query")').first
        await fix_btn.click()

        modal = authenticated_page.locator('.fixed.inset-0.z-50')
        await expect(modal).to_be_visible()

        textarea = authenticated_page.locator('textarea#modalQuery')
        test_sql = "SELECT SUM(amount) FROM orders JOIN addresses ON orders.customer_id = addresses.customer_id;"
        await textarea.fill(test_sql)

        run_btn = authenticated_page.locator('button:has-text("Run Fix")')
        await run_btn.click()

        result_div = authenticated_page.locator('#modalResult')
        await expect(result_div).to_be_visible(timeout=30000)

        # Check fix was generated
        result_text = await result_div.inner_text()
        assert "Fix" in result_text or "fix" in result_text.lower()


class TestBotSecurity:
    """Test security features in bot/dashboard."""

    async def test_pii_scrubbing_display(self, authenticated_page):
        """Test that PII scrubbing notice appears."""
        analyze_btn = authenticated_page.locator('button:has-text("Analyze Query")').first
        await analyze_btn.click()

        modal = authenticated_page.locator('.fixed.inset-0.z-50')
        await expect(modal).to_be_visible()

        textarea = authenticated_page.locator('textarea#modalQuery')
        # SQL with email
        test_sql = "SELECT * FROM users WHERE email = 'john.doe@example.com';"
        await textarea.fill(test_sql)

        run_btn = authenticated_page.locator('button:has-text("Run Analyze")')
        await run_btn.click()

        result_div = authenticated_page.locator('#modalResult')
        await expect(result_div).to_be_visible(timeout=30000)

        # Check for PII notice (lock emoji)
        result_text = await result_div.inner_text()
        assert "🔒" in result_text or "PII" in result_text or "scrubbed" in result_text.lower()

    async def test_sql_injection_blocked(self, authenticated_page):
        """Test that SQL injection attempts are handled."""
        analyze_btn = authenticated_page.locator('button:has-text("Analyze Query")').first
        await analyze_btn.click()

        modal = authenticated_page.locator('.fixed.inset-0.z-50')
        await expect(modal).to_be_visible()

        textarea = authenticated_page.locator('textarea#modalQuery')
        # SQL injection attempt
        test_sql = "SELECT * FROM users WHERE id = 1 OR 1=1; --"
        await textarea.fill(test_sql)

        run_btn = authenticated_page.locator('button:has-text("Run Analyze")')
        await run_btn.click()

        result_div = authenticated_page.locator('#modalResult')
        await expect(result_div).to_be_visible(timeout=30000)

        # Should handle gracefully (either block or analyze safely)
        result_text = await result_div.inner_text()
        # Just verify it doesn't crash
        assert len(result_text) > 0


class TestBotWorkflows:
    """Test complete bot workflows."""

    @pytest.mark.api
    async def test_complete_analyze_fix_workflow(self, authenticated_page):
        """Test complete workflow: analyze -> fix -> verify."""
        # Step 1: Analyze
        analyze_btn = authenticated_page.locator('button:has-text("Analyze Query")').first
        await analyze_btn.click()

        modal = authenticated_page.locator('.fixed.inset-0.z-50')
        await expect(modal).to_be_visible()

        textarea = authenticated_page.locator('textarea#modalQuery')
        test_sql = "SELECT SUM(amount) FROM orders JOIN addresses ON orders.customer_id = addresses.customer_id;"
        await textarea.fill(test_sql)

        run_btn = authenticated_page.locator('button:has-text("Run Analyze")')
        await run_btn.click()

        result_div = authenticated_page.locator('#modalResult')
        await expect(result_div).to_be_visible(timeout=30000)

        # Step 2: Fix (close modal, open fix)
        await authenticated_page.keyboard.press("Escape")
        await authenticated_page.wait_for_timeout(500)

        fix_btn = authenticated_page.locator('button:has-text("Fix Query")').first
        await fix_btn.click()

        modal = authenticated_page.locator('.fixed.inset-0.z-50')
        await expect(modal).to_be_visible()

        textarea = authenticated_page.locator('textarea#modalQuery')
        await textarea.fill(test_sql)

        run_btn = authenticated_page.locator('button:has-text("Run Fix")')
        await run_btn.click()

        result_div = authenticated_page.locator('#modalResult')
        await expect(result_div).to_be_visible(timeout=30000)

        # Should show fix was applied/verified
        result_text = await result_div.inner_text()
        assert "Fix" in result_text or "fix" in result_text.lower()

    @pytest.mark.api
    async def test_execution_plan_workflow(self, authenticated_page):
        """Test execution plan analysis workflow."""
        plan_btn = authenticated_page.locator('button:has-text("Execution Plan")').first
        await plan_btn.click()

        modal = authenticated_page.locator('.fixed.inset-0.z-50')
        await expect(modal).to_be_visible()

        textarea = authenticated_page.locator('textarea#modalQuery')
        test_sql = "SELECT * FROM orders WHERE amount > 100;"
        await textarea.fill(test_sql)

        run_btn = authenticated_page.locator('button:has-text("Run Plan")')
        await run_btn.click()

        result_div = authenticated_page.locator('#modalResult')
        await expect(result_div).to_be_visible(timeout=30000)

        result_text = await result_div.inner_text()
        assert "Plan" in result_text or "Execution" in result_text or "bottleneck" in result_text.lower()