"""ECHO API Client - Communicates with the ECHO Engine API"""

import asyncio
import logging
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from datetime import datetime
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from bot.config.settings import settings

logger = logging.getLogger("echo.bot.echo_client")


@dataclass
class EchoAnalysisResult:
    """Structured result from ECHO analysis."""
    verdict: str
    first_suspicious_step: Optional[str]
    step_trace: List[Dict[str, Any]]
    detected_bugs: List[Dict[str, Any]]
    execution_plan: Optional[Dict[str, Any]]
    schema_drift: Optional[List[Dict[str, Any]]]
    cached_fix: Optional[Dict[str, Any]]
    profiling: Dict[str, Any]
    warnings: List[Dict[str, Any]]
    detector_errors: List[Dict[str, Any]]


@dataclass
class EchoFixResult:
    """Structured result from ECHO fix generation."""
    applied: bool
    fixed_sql: str
    original_sql: str
    fixes: List[Dict[str, Any]]
    warnings: List[str]
    analysis: Dict[str, Any]
    verification: Optional[Dict[str, Any]]
    status: str
    proposed_sql: Optional[str]
    proposals: List[Dict[str, Any]]
    proposal_verification: Optional[Dict[str, Any]]


class EchoAPIError(Exception):
    """Raised when ECHO API returns an error."""
    def __init__(self, message: str, status_code: int = 0, response: Dict = None):
        self.message = message
        self.status_code = status_code
        self.response = response or {}
        super().__init__(message)


class EchoClient:
    """
    Async client for ECHO Engine API.

    Features:
    - Connection pooling
    - Automatic retries with exponential backoff
    - Request/response logging
    - Timeout handling
    - Health checks
    """

    def __init__(
        self,
        base_url: str = None,
        timeout: float = None,
        max_retries: int = 3
    ):
        self.base_url = (base_url or settings.ECHO_API_URL).rstrip("/")
        self.timeout = timeout or settings.ECHO_API_TIMEOUT
        self.max_retries = max_retries
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        await self._ensure_client()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def _ensure_client(self):
        """Create HTTP client if not exists."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(self.timeout),
                limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
                headers={
                    "User-Agent": f"ECHO-SlackBot/{settings.__version__}",
                    "Accept": "application/json",
                }
            )

    async def close(self):
        """Close the HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    @retry(
        wait=wait_exponential(multiplier=1, min=1, max=10),
        stop=stop_after_attempt(3),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
        reraise=True
    )
    async def _request(
        self,
        method: str,
        endpoint: str,
        json_data: Dict = None,
        params: Dict = None
    ) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        await self._ensure_client()

        url = f"{self.base_url}{endpoint}"
        start_time = datetime.now()

        try:
            response = await self._client.request(
                method=method,
                url=endpoint,
                json=json_data,
                params=params
            )

            elapsed = (datetime.now() - start_time).total_seconds() * 1000

            if response.status_code >= 400:
                error_detail = response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text
                logger.error(f"ECHO API error {response.status_code}: {error_detail} (took {elapsed:.0f}ms)")
                raise EchoAPIError(
                    f"ECHO API error: {error_detail}",
                    status_code=response.status_code,
                    response=error_detail
                )

            result = response.json()
            logger.debug(f"ECHO API {method} {endpoint} completed in {elapsed:.0f}ms")
            return result

        except httpx.TimeoutException:
            logger.error(f"ECHO API timeout: {method} {endpoint} (> {self.timeout}s)")
            raise
        except httpx.ConnectError:
            logger.error(f"ECHO API connection failed: {self.base_url}")
            raise
        except Exception as e:
            logger.exception(f"ECHO API unexpected error: {e}")
            raise EchoAPIError(f"Unexpected error: {str(e)}")

    # --- Health Check ---
    async def health_check(self) -> Dict[str, Any]:
        """Check ECHO API health."""
        return await self._request("GET", "/health")

    # --- Investigation ---
    async def investigate(self, sql: str) -> EchoAnalysisResult:
        """
        Analyze a SQL query for bugs.

        Args:
            sql: SQL query to analyze

        Returns:
            EchoAnalysisResult with findings
        """
        response = await self._request("POST", "/investigate", json_data={"sql": sql})
        return EchoAnalysisResult(**response)

    async def investigate_with_plan(self, sql: str) -> EchoAnalysisResult:
        """Analyze with execution plan."""
        response = await self._request("POST", "/investigate", json_data={"sql": sql})
        # The API already includes execution_plan in response
        return EchoAnalysisResult(**response)

    # --- Fix Generation ---
    async def fix(
        self,
        sql: str,
        verify: bool = True
    ) -> EchoFixResult:
        """
        Generate and verify a fix for SQL.

        Args:
            sql: SQL query to fix
            verify: Whether to verify the fix on sandbox

        Returns:
            EchoFixResult with fix details
        """
        response = await self._request("POST", "/fix", json_data={"sql": sql, "verify": verify})
        return EchoFixResult(**response)

    # --- Execution Plan ---
    async def execution_plan(self, sql: str) -> Dict[str, Any]:
        """Get DuckDB execution plan analysis."""
        return await self._request("POST", "/execution-plan", json_data={"sql": sql})

    # --- Schema Drift ---
    async def schema_drift(self, sql: str) -> Dict[str, Any]:
        """Detect schema drift for a query."""
        return await self._request("POST", "/schema-drift", json_data={"sql": sql})

    # --- Memory Search ---
    async def memory_search(self, sql: str) -> Dict[str, Any]:
        """Check Smart Memory for cached fix."""
        return await self._request("POST", "/memory-search", json_data={"sql": sql})

    # --- Guard Inspect ---
    async def guard_inspect(self, sql: str) -> Dict[str, Any]:
        """Inspect query with Query Guard."""
        return await self._request("POST", "/guard-inspect", json_data={"sql": sql})

    # --- Save Benchmark ---
    async def save_benchmark(self, sql: str) -> Dict[str, Any]:
        """Save query as benchmark case."""
        return await self._request("POST", "/save-benchmark", json_data={"sql": sql})

    # --- Batch Operations ---
    async def investigate_batch(self, queries: List[str]) -> List[EchoAnalysisResult]:
        """Analyze multiple queries concurrently."""
        tasks = [self.investigate(sql) for sql in queries]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        processed = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Batch investigate failed for query {i}: {result}")
                processed.append(EchoAnalysisResult(
                    verdict="error",
                    first_suspicious_step=None,
                    step_trace=[],
                    detected_bugs=[{"bug_type": "Client Error", "severity": "High", "description": str(result)}],
                    execution_plan=None,
                    schema_drift=None,
                    cached_fix=None,
                    profiling={},
                    warnings=[],
                    detector_errors=[str(result)]
                ))
            else:
                processed.append(result)

        return processed

    async def fix_batch(self, queries: List[str], verify: bool = True) -> List[EchoFixResult]:
        """Generate fixes for multiple queries concurrently."""
        tasks = [self.fix(sql, verify) for sql in queries]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        processed = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Batch fix failed for query {i}: {result}")
                processed.append(EchoFixResult(
                    applied=False,
                    fixed_sql=queries[i],
                    original_sql=queries[i],
                    fixes=[],
                    warnings=[str(result)],
                    analysis={},
                    verification=None,
                    status="error",
                    proposed_sql=None,
                    proposals=[],
                    proposal_verification=None
                ))
            else:
                processed.append(result)

        return processed


# Global client instance
_echo_client: Optional[EchoClient] = None


async def get_echo_client() -> EchoClient:
    """Get or create the global ECHO client instance."""
    global _echo_client
    if _echo_client is None:
        _echo_client = EchoClient()
    return _echo_client


async def close_echo_client():
    """Close the global ECHO client."""
    global _echo_client
    if _echo_client:
        await _echo_client.close()
        _echo_client = None