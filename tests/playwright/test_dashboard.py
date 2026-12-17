"""Playwright tests for ECHO Dashboard UI."""
import pytest
from playwright.async_api import expect


class TestDashboardLoad:
    """Tests for basic dashboard loading and rendering."""

    async def test_dashboard_loads(self, authenticated_page):
        """Test that the dashboard loads successfully."""
        # Check main title is visible
        title = authenticated_page.locator('h1:has-text("Proactive SQL Intelligence")')
        await expect(title).to_be_visible(timeout=10000)

        # Check subtitle/description
        subtitle = authenticated_page.locator('text="ECHO catches silent SQL bugs"')
        await expect(subtitle).to_be_visible()

    async def test_navigation_bar(self, authenticated_page):
        """Test navigation bar elements."""
        nav = authenticated_page.locator('nav.glass')
        await expect(nav).to_be_visible()

        # Check brand/logo
        brand = authenticated_page.locator('text=ECHO')
        await expect(brand.first).to_be_visible()

        # Check nav links
        dashboard_link = authenticated_page.locator('a:has-text("Dashboard")')
        await expect(dashboard_link).to_be_visible()

        health_link = authenticated_page.locator('a:has-text("Health")')
        await expect(health_link).to_be_visible()

        # Check live indicator
        live_indicator = authenticated_page.locator('span[title="Live"]')
        await expect(live_indicator).to_be_visible()

    async def test_hero_section(self, authenticated_page):
        """Test hero section with CTA buttons."""
        # Check main heading
        heading = authenticated_page.locator('h1:has-text("Proactive SQL Intelligence")')
        await expect(heading).to_be_visible()

        # Check CTA buttons
        analyze_btn = authenticated_page.locator('button:has-text("Analyze Query")')
        await expect(analyze_btn).to_be_visible()

        fix_btn = authenticated_page.locator('button:has-text("Fix Query")')
        await expect(fix_btn).to_be_visible()

        plan_btn = authenticated_page.locator('button:has-text("Execution Plan")')
        await expect(plan_btn).to_be_visible()

    async def test_features_grid(self, authenticated_page):
        """Test detection capabilities grid (5 bug types)."""
        # Should have 5 feature cards
        cards = authenticated_page.locator('.glass-card.group')
        await expect(cards).to_have_count(5)

        # Check each bug type is present
        bug_types = [
            "JOIN Fan-out",
            "Inflated Totals",
            "Lost Rows LEFT JOIN",
            "NULL Join Keys",
            "Key Type Mismatch"
        ]

        for bug_type in bug_types:
            card_text = authenticated_page.locator(f'h3:has-text("{bug_type}")')
            await expect(card_text).to_be_visible()

    async def test_live_analysis_section(self, authenticated_page):
        """Test live analysis pipeline section."""
        section = authenticated_page.locator('h2:has-text("Live Analysis Pipeline")')
        await expect(section).to_be_visible()

        # Check SQL textarea
        textarea = authenticated_page.locator('textarea#demoQuery')
        await expect(textarea).to_be_visible()

        # Check default SQL is populated
        value = await textarea.input_value()
        assert "SELECT" in value
        assert "JOIN" in value

        # Check action buttons
        analyze_btn = authenticated_page.locator('button#analyzeBtn:has-text("Analyze")')
        await expect(analyze_btn).to_be_enabled()

        fix_btn = authenticated_page.locator('button#fixBtn:has-text("Fix")')
        await expect(fix_btn).to_be_enabled()

        plan_btn = authenticated_page.locator('button#planBtn:has-text("Execution Plan")')
        await expect(plan_btn).to_be_enabled()


class TestDashboardInteractions:
    """Tests for interactive features."""

    async def test_modal_opening(self, authenticated_page):
        """Test that modals open correctly."""
        # Click Analyze Query button
        analyze_btn = authenticated_page.locator('button:has-text("Analyze Query")').first
        await analyze_btn.click()

        # Check modal opens
        modal = authenticated_page.locator('.fixed.inset-0.z-50')
        await expect(modal).to_be_visible()

        # Check modal title
        modal_title = authenticated_page.locator('h2:has-text("ECHO: Analyze")')
        await expect(modal_title).to_be_visible()

        # Close modal
        close_btn = authenticated_page.locator('button:has-text("×")')
        await close_btn.click()
        await expect(modal).not_to_be_visible()

    async def test_feature_card_hover(self, authenticated_page):
        """Test feature card hover effects."""
        card = authenticated_page.locator('.glass-card.group').first
        await card.hover()
        # Check scale transform (hard to test precisely, but can check class)
        await expect(card).to_have_class('glass-card group')


class TestDashboardAPIIntegration:
    """Tests that require API to be running."""

    @pytest.mark.api
    async def test_analyze_query(self, authenticated_page):
        """Test analyze query functionality."""
        # This test requires API to be running
        # Fill SQL and click analyze
        textarea = authenticated_page.locator('textarea#demoQuery')
        await textarea.fill("SELECT * FROM users JOIN orders ON users.id = orders.user_id;")

        analyze_btn = authenticated_page.locator('button#analyzeBtn:has-text("Analyze")')
        await analyze_btn.click()

        # Wait for result
        result_card = authenticated_page.locator('.glass-card:has-text("ECHO Analysis")')
        await expect(result_card).to_be_visible(timeout=30000)

        # Check result shows verdict
        result_text = await result_card.inner_text()
        assert "ECHO" in result_text

    @pytest.mark.api
    async def test_fix_generation(self, authenticated_page):
        """Test fix generation."""
        textarea = authenticated_page.locator('textarea#demoQuery')
        await textarea.fill("SELECT SUM(amount) FROM orders JOIN addresses ON orders.customer_id = addresses.customer_id;")

        fix_btn = authenticated_page.locator('button#fixBtn:has-text("Fix")')
        await fix_btn.click()

        # Wait for fix result
        result_card = authenticated_page.locator('.glass-card:has-text("Fix")')
        await expect(result_card).to_be_visible(timeout=30000)

    @pytest.mark.api
    async def test_execution_plan(self, authenticated_page):
        """Test execution plan analysis."""
        textarea = authenticated_page.locator('textarea#demoQuery')
        await textarea.fill("SELECT * FROM orders WHERE amount > 100;")

        plan_btn = authenticated_page.locator('button#planBtn:has-text("Plan")')
        await plan_btn.click()

        result_card = authenticated_page.locator('.glass-card:has-text("Execution Plan")')
        await expect(result_card).to_be_visible(timeout=30000)


class TestDashboardResponsiveness:
    """Tests for responsive design."""

    async def test_mobile_viewport(self, page, base_url):
        """Test dashboard on mobile viewport."""
        await page.set_viewport_size({"width": 375, "height": 667})
        await page.goto(base_url, wait_until="networkidle")
        await page.wait_for_selector('[data-testid="stApp"]', timeout=30000)

        # Check navigation still works
        nav = page.locator('nav.glass')
        await expect(nav).to_be_visible()

        # Hero section should stack
        hero = page.locator('h1:has-text("Proactive SQL Intelligence")')
        await expect(hero).to_be_visible()

    async def test_tablet_viewport(self, page, base_url):
        """Test dashboard on tablet viewport."""
        await page.set_viewport_size({"width": 768, "height": 1024})
        await page.goto(base_url, wait_until="networkidle")
        await page.wait_for_selector('[data-testid="stApp"]', timeout=30000)

        # Grid should be 2 columns on tablet
        cards = page.locator('.glass-card.group')
        await expect(cards).to_have_count(5)


class TestDashboardAccessibility:
    """Basic accessibility tests."""

    async def test_keyboard_navigation(self, authenticated_page):
        """Test keyboard navigation works."""
        # Tab through main elements
        await authenticated_page.keyboard.press("Tab")
        focused = await authenticated_page.evaluate("document.activeElement.tagName")
        assert focused in ["A", "BUTTON", "INPUT", "TEXTAREA"]

    async def test_color_contrast(self, authenticated_page):
        """Basic check that text is visible (not same as background)."""
        text_elements = authenticated_page.locator('text="ECHO"')
        first = text_elements.first
        color = await first.evaluate("el => getComputedStyle(el).color")
        bg = await first.evaluate("el => getComputedStyle(el).backgroundColor")
        # Just verify they're different (basic check)
        assert color != bg

    async def test_aria_labels(self, authenticated_page):
        """Check important elements have aria labels or accessible names."""
        buttons = authenticated_page.locator('button')
        count = await buttons.count()
        for i in range(count):
            btn = buttons.nth(i)
            # Check button has accessible name
            name = await btn.get_attribute("aria-label") or await btn.inner_text()
            assert name.strip(), f"Button {i} has no accessible name"


class TestDashboardPerformance:
    """Basic performance checks."""

    @pytest.mark.perf
    async def test_page_load_time(self, page, base_url):
        """Measure page load time."""
        import time
        start = time.time()
        await page.goto(base_url, wait_until="networkidle")
        await page.wait_for_selector('[data-testid="stApp"]', timeout=30000)
        load_time = time.time() - start

        # Should load within reasonable time
        assert load_time < 15, f"Page load took {load_time:.2f}s, expected < 15s"

    @pytest.mark.perf
    async def test_no_console_errors(self, page, base_url):
        """Check for JavaScript console errors."""
        errors = []
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

        await page.goto(base_url, wait_until="networkidle")
        await page.wait_for_selector('[data-testid="stApp"]', timeout=30000)

        # Filter out known harmless errors
        real_errors = [e for e in errors if not any(
            skip in e.lower() for skip in ["favicon", "websocket", "extension"]
        )]

        assert not real_errors, f"Console errors found: {real_errors}"


class TestDashboardTheme:
    """Test dark theme and visual consistency."""

    async def test_dark_theme(self, authenticated_page):
        """Verify dark theme is applied."""
        body_bg = await authenticated_page.evaluate(
            "getComputedStyle(document.body).backgroundColor"
        )
        # Should be dark (#050814 or similar)
        assert body_bg in ["rgb(5, 8, 20)", "#050814", "rgba(5, 8, 20, 1)"]

    async def test_glass_morphism(self, authenticated_page):
        """Verify glass morphism styles are applied."""
        glass_card = authenticated_page.locator('.glass-card').first
        backdrop_filter = await glass_card.evaluate(
            "el => getComputedStyle(el).backdropFilter"
        )
        assert "blur" in backdrop_filter.lower()

    async def test_celestial_background(self, authenticated_page):
        """Verify celestial background elements exist."""
        stars = authenticated_page.locator('#stars')
        await expect(stars).to_be_attached()

        meteors = authenticated_page.locator('#meteors')
        await expect(meteors).to_be_attached()

        aurora = authenticated_page.locator('#aurora')
        await expect(aurora).to_be_attached()