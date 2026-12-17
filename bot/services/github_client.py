"""GitHub API Client - Posts ECHO analysis results as PR comments

Provides professional PR comment posting with support for:
- Creating new review comments on specific lines
- Posting general PR comments with analysis summary
- Updating existing comments (to avoid spam)
- Threaded conversations for fix discussions
"""

import hashlib
import hmac
import logging
import re
from dataclasses import dataclass
from typing import Dict, Any, List, Optional
from datetime import datetime

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from bot.config.settings import settings
from bot.services.github_webhook import PRContext

logger = logging.getLogger("echo.bot.github_client")


@dataclass
class GitHubComment:
    """A comment to be posted on a PR."""
    body: str
    path: Optional[str] = None  # File path for line-specific comments
    line: Optional[int] = None  # Line number for line-specific comments
    side: str = "RIGHT"  # LEFT or RIGHT (for diff side)
    start_line: Optional[int] = None
    start_side: Optional[str] = None


class GitHubAPIError(Exception):
    """Raised when GitHub API returns an error."""
    def __init__(self, message: str, status_code: int = 0, response: Dict = None):
        self.message = message
        self.status_code = status_code
        self.response = response or {}
        super().__init__(message)


class GitHubClient:
    """
    Async GitHub API client for PR interactions.

    Features:
    - Connection pooling with httpx
    - Automatic retries with exponential backoff
    - Rate limit handling
    - Professional comment formatting
    - Comment deduplication (update vs create)
    """

    def __init__(
        self,
        token: str,
        base_url: str = "https://api.github.com",
        timeout: float = 30.0,
        max_retries: int = 3
    ):
        self.token = token
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self._client: Optional[httpx.AsyncClient] = None
        self._comment_cache: Dict[str, int] = {}  # comment fingerprint -> comment ID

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
                    "Authorization": f"Bearer {self.token}",
                    "Accept": "application/vnd.github.v3+json",
                    "User-Agent": f"ECHO-SQL-Intelligence/1.0",
                    "X-GitHub-Api-Version": "2022-11-28",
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

            # Handle rate limiting
            if response.status_code == 403 and "rate limit" in response.text.lower():
                reset_time = response.headers.get("X-RateLimit-Reset")
                logger.warning(f"GitHub rate limit hit. Reset at: {reset_time}")
                raise GitHubAPIError("Rate limit exceeded", status_code=403)

            if response.status_code >= 400:
                error_detail = response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text
                logger.error(f"GitHub API error {response.status_code}: {error_detail} (took {elapsed:.0f}ms)")
                raise GitHubAPIError(
                    f"GitHub API error: {error_detail}",
                    status_code=response.status_code,
                    response=error_detail
                )

            result = response.json()
            logger.debug(f"GitHub API {method} {endpoint} completed in {elapsed:.0f}ms")
            return result

        except httpx.TimeoutException:
            logger.error(f"GitHub API timeout: {method} {endpoint} (> {self.timeout}s)")
            raise
        except httpx.ConnectError:
            logger.error(f"GitHub API connection failed: {self.base_url}")
            raise
        except Exception as e:
            logger.exception(f"GitHub API unexpected error: {e}")
            raise GitHubAPIError(f"Unexpected error: {str(e)}")

    # --- PR Comments ---
    async def post_pr_comment(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        body: str
    ) -> Dict[str, Any]:
        """Post a general comment on a PR."""
        return await self._request(
            "POST",
            f"/repos/{owner}/{repo}/issues/{pr_number}/comments",
            json_data={"body": body}
        )

    async def post_review_comment(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        body: str,
        commit_sha: str,
        path: str,
        line: int,
        side: str = "RIGHT",
        start_line: Optional[int] = None,
        start_side: Optional[str] = None
    ) -> Dict[str, Any]:
        """Post a review comment on a specific line in a PR diff."""
        comment_data = {
            "body": body,
            "commit_id": commit_sha,
            "path": path,
            "line": line,
            "side": side
        }
        if start_line is not None:
            comment_data["start_line"] = start_line
        if start_side is not None:
            comment_data["start_side"] = start_side

        return await self._request(
            "POST",
            f"/repos/{owner}/{repo}/pulls/{pr_number}/comments",
            json_data=comment_data
        )

    async def create_review(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        commit_sha: str,
        body: str,
        comments: List[Dict[str, Any]],
        event: str = "COMMENT"  # APPROVE, REQUEST_CHANGES, COMMENT
    ) -> Dict[str, Any]:
        """Create a PR review with multiple comments."""
        return await self._request(
            "POST",
            f"/repos/{owner}/{repo}/pulls/{pr_number}/reviews",
            json_data={
                "commit_id": commit_sha,
                "body": body,
                "comments": comments,
                "event": event
            }
        )

    async def get_existing_comments(
        self,
        owner: str,
        repo: str,
        pr_number: int
    ) -> List[Dict[str, Any]]:
        """Fetch existing comments on a PR (both issue and review comments)."""
        # Get issue comments (general PR comments)
        issue_comments = await self._request(
            "GET",
            f"/repos/{owner}/{repo}/issues/{pr_number}/comments"
        )

        # Get review comments (line-specific)
        review_comments = await self._request(
            "GET",
            f"/repos/{owner}/{repo}/pulls/{pr_number}/comments"
        )

        return issue_comments + review_comments

    async def update_comment(
        self,
        owner: str,
        repo: str,
        comment_id: int,
        body: str
    ) -> Dict[str, Any]:
        """Update an existing comment."""
        return await self._request(
            "PATCH",
            f"/repos/{owner}/{repo}/issues/comments/{comment_id}",
            json_data={"body": body}
        )

    async def delete_comment(
        self,
        owner: str,
        repo: str,
        comment_id: int
    ) -> Dict[str, Any]:
        """Delete a comment."""
        return await self._request(
            "DELETE",
            f"/repos/{owner}/{repo}/issues/comments/{comment_id}"
        )

    # --- PR Info ---
    async def get_pr_info(
        self,
        owner: str,
        repo: str,
        pr_number: int
    ) -> Dict[str, Any]:
        """Get PR details."""
        return await self._request(
            "GET",
            f"/repos/{owner}/{repo}/pulls/{pr_number}"
        )

    async def get_pr_files(
        self,
        owner: str,
        repo: str,
        pr_number: int
    ) -> List[Dict[str, Any]]:
        """Get list of files changed in PR."""
        return await self._request(
            "GET",
            f"/repos/{owner}/{repo}/pulls/{pr_number}/files"
        )

    async def get_pr_diff(
        self,
        owner: str,
        repo: str,
        pr_number: int
    ) -> str:
        """Get raw diff for PR."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_number}",
                headers={
                    "Authorization": f"Bearer {self.token}",
                    "Accept": "application/vnd.github.v3.diff",
                }
            )
            response.raise_for_status()
            return response.text

    # --- Smart Comment Management ---
    def _generate_comment_fingerprint(self, body: str, path: str = None, line: int = None) -> str:
        """Generate a unique fingerprint for a comment to detect duplicates."""
        content = f"{path}:{line}:{body}" if path and line else body
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    async def post_or_update_analysis_comment(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        analysis_body: str,
        context: "PRContext"
    ) -> Dict[str, Any]:
        """
        Post or update the main ECHO analysis comment.

        Uses fingerprinting to avoid duplicate comments on subsequent pushes.
        """
        fingerprint = self._generate_comment_fingerprint(f"ECHO_ANALYSIS:{analysis_body[:200]}")
        cache_key = f"{owner}/{repo}/{pr_number}/{fingerprint}"

        # Check if we've posted this before
        if cache_key in self._comment_cache:
            comment_id = self._comment_cache[cache_key]
            logger.info(f"Updating existing ECHO comment {comment_id} on PR #{pr_number}")
            return await self.update_comment(owner, repo, comment_id, analysis_body)

        # Search for existing ECHO comment
        existing_comments = await self.get_existing_comments(owner, repo, pr_number)
        for comment in existing_comments:
            if "◈ ECHO SQL Analysis Report" in comment.get("body", ""):
                logger.info(f"Found existing ECHO comment {comment['id']}, updating...")
                self._comment_cache[cache_key] = comment["id"]
                return await self.update_comment(owner, repo, comment["id"], analysis_body)

        # No existing comment, create new one
        logger.info(f"Creating new ECHO analysis comment on PR #{pr_number}")
        result = await self.post_pr_comment(owner, repo, pr_number, analysis_body)
        self._comment_cache[cache_key] = result["id"]
        return result

    async def post_line_specific_fixes(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        context: "PRContext",
        findings: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Post fix suggestions as review comments on specific lines."""
        results = []

        # Get PR info for commit SHA
        pr_info = await self.get_pr_info(owner, repo, pr_number)
        commit_sha = pr_info.get("head", {}).get("sha")

        if not commit_sha:
            logger.warning("Could not get commit SHA for PR, skipping line-specific comments")
            return results

        # We'll create a review with multiple comments
        review_comments = []

        for finding in findings:
            bugs = finding.get("bugs", [])
            file_path = finding.get("file")
            line_start = finding.get("line_start")
            line_end = finding.get("line_end")

            if not file_path or not line_start or not commit_sha:
                continue

            # Build fix suggestion comment
            bug_types = ", ".join(set(b.get("bug_type", "Unknown") for b in bugs))
            fix_text = finding.get("sql", "")[:500]

            comment_body = f"""## 🛠 ECHO Fix Suggestion

**Issue:** {bug_types}
**Location:** `{file_path}:{line_start}-{line_end}`

```sql
{fix_text}
```

**Suggested Fix:**
"""
            # Add the first bug's suggested fix
            for bug in bugs[:1]:
                if bug.get("suggested_fix"):
                    comment_body += f"\n{bug['suggested_fix']}"

            comment_body += f"\n\n---\n*Generated by [ECHO SQL Intelligence]({settings.ECHO_API_URL})*"

            review_comments.append({
                "path": file_path,
                "line": line_start,
                "side": "RIGHT",
                "body": comment_body
            })

        if review_comments:
            try:
                result = await self.create_review(
                    owner=owner,
                    repo=repo,
                    pr_number=pr_number,
                    commit_sha=commit_sha,
                    body=f"## ◈ ECHO SQL Analysis - Fix Suggestions\n\nFound {len(review_comments)} location(s) with suggested fixes.",
                    comments=review_comments,
                    event="COMMENT"
                )
                results.append(result)
                logger.info(f"Posted {len(review_comments)} fix suggestions as review on PR #{pr_number}")
            except Exception as e:
                logger.error(f"Failed to create review with fix suggestions: {e}")

        return results


# Singleton instance
_github_client: Optional[GitHubClient] = None


def get_github_client(token: str = None) -> GitHubClient:
    """Get or create the global GitHub client instance."""
    global _github_client
    if _github_client is None:
        _github_client = GitHubClient(token or settings.GITHUB_TOKEN)
    return _github_client


async def close_github_client():
    """Close the global GitHub client."""
    global _github_client
    if _github_client:
        await _github_client.close()
        _github_client = None