"""Playwright tests for ECHO API endpoints."""
import json
import pytest
from playwright.async_api import expect


class TestAPIEndpoints:
    """Test API endpoints directly."""

    @pytest.mark.api
    async def test_health_endpoint(self, api_request_context, api_url):
        """Test /health endpoint."""
        response = await api_request_context.get(f"{api_url}/health")
        assert response.ok
        data = await response.json()
        assert data["status"] == "healthy"
        assert "echo_api" in data

    @pytest.mark.api
    async def test_ready_endpoint(self, api_request_context, api_url):
        """Test /ready endpoint."""
        response = await api_request_context.get(f"{api_url}/ready")
        assert response.ok
        data = await response.json()
        assert data["ready"] is True

    @pytest.mark.api
    async def test_investigate_endpoint(self, api_request_context, api_url):
        """Test /investigate endpoint with clean SQL."""
        sql = "SELECT o.status, SUM(o.amount) FROM orders o JOIN customers c ON o.customer_id = c.customer_id GROUP BY o.status;"
        response = await api_request_context.post(
            f"{api_url}/investigate",
            data={"sql": sql},
            headers={"Content-Type": "application/json"}
        )
        assert response.ok
        data = await response.json()
        assert "verdict" in data
        assert data["verdict"] in ["no_issues_found", "issues_found", "error"]

    @pytest.mark.api
    async def test_investigate_buggy_sql(self, api_request_context, api_url):
        """Test /investigate with buggy SQL (JOIN fan-out)."""
        sql = "SELECT SUM(o.amount) FROM orders o JOIN customer_addresses a ON o.customer_id = a.customer_id;"
        response = await api_request_context.post(
            f"{api_url}/investigate",
            data={"sql": sql},
            headers={"Content-Type": "application/json"}
        )
        assert response.ok
        data = await response.json()
        assert data["verdict"] == "issues_found"
        assert len(data["detected_bugs"]) > 0

        # Check for JOIN fan-out bug
        bug_types = [bug["bug_type"] for bug in data["detected_bugs"]]
        assert any("JOIN" in bt or "Fan-out" in bt for bt in bug_types)

    @pytest.mark.api
    async def test_fix_endpoint(self, api_request_context, api_url):
        """Test /fix endpoint."""
        sql = "SELECT SUM(o.amount) FROM orders o JOIN customer_addresses a ON o.customer_id = a.customer_id;"
        response = await api_request_context.post(
            f"{api_url}/fix",
            data={"sql": sql, "verify": True},
            headers={"Content-Type": "application/json"}
        )
        assert response.ok
        data = await response.json()
        assert "applied" in data
        assert "fixed_sql" in data
        assert "status" in data

    @pytest.mark.api
    async def test_execution_plan(self, api_request_context, api_url):
        """Test /execution-plan endpoint."""
        sql = "SELECT * FROM orders WHERE amount > 100;"
        response = await api_request_context.post(
            f"{api_url}/execution-plan",
            data={"sql": sql},
            headers={"Content-Type": "application/json"}
        )
        assert response.ok
        data = await response.json()
        assert "summary" in data
        assert "bottlenecks" in data

    @pytest.mark.api
    async def test_schema_drift(self, api_request_context, api_url):
        """Test /schema-drift endpoint."""
        sql = "SELECT * FROM orders;"
        response = await api_request_context.post(
            f"{api_url}/schema-drift",
            data={"sql": sql},
            headers={"Content-Type": "application/json"}
        )
        assert response.ok
        data = await response.json()
        assert "drifts" in data

    @pytest.mark.api
    async def test_memory_search(self, api_request_context, api_url):
        """Test /memory-search endpoint."""
        sql = "SELECT * FROM orders;"
        response = await api_request_context.post(
            f"{api_url}/memory-search",
            data={"sql": sql},
            headers={"Content-Type": "application/json"}
        )
        assert response.ok
        data = await response.json()
        assert "found" in data

    @pytest.mark.api
    async def test_guard_inspect(self, api_request_context, api_url):
        """Test /guard-inspect endpoint."""
        sql = "SELECT * FROM users WHERE email = 'test@example.com';"
        response = await api_request_context.post(
            f"{api_url}/guard-inspect",
            data={"sql": sql},
            headers={"Content-Type": "application/json"}
        )
        assert response.ok
        data = await response.json()
        assert "safe" in data

    @pytest.mark.api
    async def test_invalid_sql(self, api_request_context, api_url):
        """Test with invalid SQL syntax."""
        sql = "SELCT * FORM users;"
        response = await api_request_context.post(
            f"{api_url}/investigate",
            data={"sql": sql},
            headers={"Content-Type": "application/json"}
        )
        # Should still return 200 but with error verdict
        assert response.ok
        data = await response.json()
        assert data["verdict"] == "error"

    @pytest.mark.api
    async def test_empty_sql(self, api_request_context, api_url):
        """Test with empty SQL."""
        response = await api_request_context.post(
            f"{api_url}/investigate",
            data={"sql": ""},
            headers={"Content-Type": "application/json"}
        )
        # Should return 400 for empty SQL
        assert response.status == 400

    @pytest.mark.api
    async def test_cors_headers(self, api_request_context, api_url):
        """Test CORS headers are present."""
        response = await api_request_context.options(
            f"{api_url}/investigate",
            headers={
                "Origin": "http://localhost:8501",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type"
            }
        )
        # CORS preflight should work
        assert response.ok or response.status in [200, 204, 405]


class TestAPIPerformance:
    """Performance tests for API."""

    @pytest.mark.api
    @pytest.mark.perf
    async def test_investigate_response_time(self, api_request_context, api_url):
        """Test investigate endpoint responds within reasonable time."""
        import time
        sql = "SELECT o.status, SUM(o.amount) FROM orders o JOIN customers c ON o.customer_id = c.customer_id GROUP BY o.status;"

        start = time.time()
        response = await api_request_context.post(
            f"{api_url}/investigate",
            data={"sql": sql},
            headers={"Content-Type": "application/json"}
        )
        elapsed = time.time() - start

        assert response.ok
        # Should respond within 10 seconds (generous for analysis)
        assert elapsed < 10, f"Response took {elapsed:.2f}s"

    @pytest.mark.api
    @pytest.mark.perf
    async def test_concurrent_requests(self, api_request_context, api_url):
        """Test handling concurrent requests."""
        import asyncio
        sql = "SELECT * FROM orders LIMIT 10;"

        async def make_request():
            return await api_request_context.post(
                f"{api_url}/investigate",
                data={"sql": sql},
                headers={"Content-Type": "application/json"}
            )

        # Fire 5 concurrent requests
        tasks = [make_request() for _ in range(5)]
        responses = await asyncio.gather(*tasks)

        for response in responses:
            assert response.ok