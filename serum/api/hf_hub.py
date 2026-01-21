"""
HuggingFace Hub API functions for programmatic access.

Provides async functions for dashboard integration and programmatic
push operations to HuggingFace Hub.

Example usage:
    from serum.api.hf_hub import push_fingerprint_to_hub, validate_hf_token

    # Async context (e.g., FastAPI endpoint)
    async def push_to_hf():
        result = await push_fingerprint_to_hub(
            fingerprint_path="./fingerprints/fp_legal",
            repo_id="myuser/legal-eval"
        )
        return result
"""

import asyncio
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class HFPushResult:
    """Result of a HuggingFace Hub push operation."""

    success: bool
    repo_id: Optional[str] = None
    repo_url: Optional[str] = None
    version: Optional[str] = None
    instruction_count: int = 0
    commit_url: Optional[str] = None
    errors: List[str] = field(default_factory=list)
    private: bool = False


async def push_fingerprint_to_hub(
    fingerprint_path: str,
    repo_id: str,
    version: Optional[str] = None,
    private: bool = False,
    token: Optional[str] = None,
    commit_message: Optional[str] = None,
    create_pr: bool = False,
) -> HFPushResult:
    """
    Async function to push a fingerprint to HuggingFace Hub.

    For use in async contexts like web dashboards and FastAPI endpoints.

    Args:
        fingerprint_path: Path to the fingerprint directory.
        repo_id: HuggingFace repository ID (e.g., "user/dataset-name").
        version: Specific version to push.
        private: Create private repository.
        token: HuggingFace API token (defaults to HF_TOKEN env var).
        commit_message: Custom commit message.
        create_pr: Create a pull request instead of direct push.

    Returns:
        HFPushResult with operation details.

    Example:
        result = await push_fingerprint_to_hub(
            fingerprint_path="./fingerprints/fp_legal_abc",
            repo_id="myuser/legal-behavioral-eval",
            private=True
        )
        if result.success:
            print(f"Pushed to {result.repo_url}")
    """
    try:
        from ..export.hf_hub_exporter import HFHubExporter
    except ImportError:
        return HFPushResult(
            success=False,
            errors=["huggingface_hub not installed. Install with: pip install 'serum[hf]'"]
        )

    def _sync_push():
        exporter = HFHubExporter(token=token)
        return exporter.push_to_hub(
            fingerprint_path=Path(fingerprint_path),
            repo_id=repo_id,
            version=version,
            private=private,
            commit_message=commit_message,
            create_pr=create_pr,
        )

    # Run sync operation in executor for async compatibility
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, _sync_push)

    # Convert to HFPushResult
    if result.get("success"):
        commit_info = result.get("commit_info", {})
        return HFPushResult(
            success=True,
            repo_id=result.get("repo_id"),
            repo_url=result.get("repo_url"),
            version=result.get("version"),
            instruction_count=result.get("instruction_count", 0),
            commit_url=commit_info.get("commit_url") if commit_info else None,
            private=result.get("private", False),
            errors=[],
        )
    else:
        return HFPushResult(
            success=False,
            repo_id=repo_id,
            errors=result.get("errors", ["Unknown error"]),
        )


async def validate_hf_token(token: Optional[str] = None) -> Dict[str, Any]:
    """
    Validate HuggingFace token and return user info.

    Args:
        token: HuggingFace API token to validate. If None, uses HF_TOKEN env var.

    Returns:
        Dict with validation status and user info:
        - valid: bool - whether token is valid
        - username: str - HuggingFace username
        - email: str - user email (if available)
        - organizations: list - user's organization memberships
        - error: str - error message if invalid

    Example:
        result = await validate_hf_token(token="hf_xxx")
        if result["valid"]:
            print(f"Authenticated as {result['username']}")
    """
    try:
        from huggingface_hub import HfApi
    except ImportError:
        return {
            "valid": False,
            "error": "huggingface_hub not installed. Install with: pip install 'serum[hf]'"
        }

    # Use provided token or env var
    token = token or os.getenv("HF_TOKEN")
    if not token:
        return {
            "valid": False,
            "error": "No token provided. Set HF_TOKEN environment variable or pass token parameter."
        }

    def _validate():
        api = HfApi(token=token)
        try:
            user_info = api.whoami()
            return {
                "valid": True,
                "username": user_info.get("name"),
                "email": user_info.get("email"),
                "organizations": [
                    org.get("name") for org in user_info.get("orgs", [])
                ],
                "avatar_url": user_info.get("avatarUrl"),
            }
        except Exception as e:
            error_msg = str(e)
            if "401" in error_msg or "Unauthorized" in error_msg:
                return {"valid": False, "error": "Invalid or expired token"}
            return {"valid": False, "error": error_msg}

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _validate)


async def list_user_datasets(
    token: Optional[str] = None,
    author: Optional[str] = None,
    limit: int = 100,
) -> List[Dict[str, Any]]:
    """
    List datasets owned by the authenticated user or specified author.

    Args:
        token: HuggingFace API token.
        author: Username to filter by (defaults to authenticated user).
        limit: Maximum number of datasets to return.

    Returns:
        List of dataset info dicts with fields:
        - id: str - dataset ID
        - private: bool - whether dataset is private
        - downloads: int - download count
        - likes: int - like count
        - tags: list - dataset tags
        - last_modified: str - last modification date

    Example:
        datasets = await list_user_datasets(token="hf_xxx")
        for ds in datasets:
            print(f"{ds['id']}: {ds['downloads']} downloads")
    """
    try:
        from huggingface_hub import HfApi
    except ImportError:
        return []

    token = token or os.getenv("HF_TOKEN")

    def _list():
        api = HfApi(token=token)

        # Get author from token if not specified
        author_name = author
        if author_name is None and token:
            try:
                user_info = api.whoami()
                author_name = user_info.get("name")
            except Exception:
                return []

        if not author_name:
            return []

        try:
            datasets = list(api.list_datasets(author=author_name, limit=limit))
            return [
                {
                    "id": ds.id,
                    "private": getattr(ds, "private", False),
                    "downloads": getattr(ds, "downloads", 0),
                    "likes": getattr(ds, "likes", 0),
                    "tags": getattr(ds, "tags", []),
                    "last_modified": getattr(ds, "lastModified", None),
                }
                for ds in datasets
            ]
        except Exception:
            return []

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _list)


async def check_repo_exists(
    repo_id: str,
    token: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Check if a HuggingFace dataset repository exists.

    Args:
        repo_id: Repository ID to check (e.g., "user/dataset-name").
        token: HuggingFace API token (needed for private repos).

    Returns:
        Dict with:
        - exists: bool - whether repo exists
        - private: bool - whether repo is private (if exists)
        - error: str - error message if check failed

    Example:
        result = await check_repo_exists("myuser/my-dataset")
        if result["exists"]:
            print("Repository already exists")
    """
    try:
        from huggingface_hub import HfApi
    except ImportError:
        return {
            "exists": False,
            "error": "huggingface_hub not installed"
        }

    token = token or os.getenv("HF_TOKEN")

    def _check():
        api = HfApi(token=token)
        try:
            info = api.dataset_info(repo_id)
            return {
                "exists": True,
                "private": getattr(info, "private", False),
                "downloads": getattr(info, "downloads", 0),
                "likes": getattr(info, "likes", 0),
            }
        except Exception as e:
            if "404" in str(e) or "not found" in str(e).lower():
                return {"exists": False}
            return {"exists": False, "error": str(e)}

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _check)
