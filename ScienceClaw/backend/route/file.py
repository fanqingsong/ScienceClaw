import os
from pathlib import Path

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import FileResponse
from loguru import logger

from backend.deepagent.sessions import ScienceSessionNotFoundError, async_get_science_session
from backend.security import is_within_directory, workspace_session_id
from backend.user.dependencies import require_user, User

router = APIRouter(prefix="/file", tags=["file"])

_WORKSPACE_ROOT = Path(os.environ.get("WORKSPACE_DIR", "/home/scienceclaw"))
_ALLOWED_PREFIXES = [
    Path(p).resolve()
    for p in os.environ.get(
        "FILE_DOWNLOAD_ALLOWED_PREFIXES", "/home/scienceclaw"
    ).split(",")
    if p.strip()
]


@router.get("/download")
async def download_file(
    path: str = Query(..., min_length=1),
    current_user: User = Depends(require_user),
):
    """Download a workspace file that belongs to the current user's session."""
    logger.info(f"File download requested for path: {path}")
    try:
        target_path = Path(path).resolve()

        is_allowed = any(
            is_within_directory(target_path, prefix) or target_path == prefix
            for prefix in _ALLOWED_PREFIXES
        )
        if not is_allowed:
            logger.warning(f"Access denied for path: {path} (Resolved: {target_path})")
            raise HTTPException(status_code=403, detail="Access denied: Path not allowed")

        session_id = workspace_session_id(target_path, _WORKSPACE_ROOT)
        if not session_id:
            raise HTTPException(status_code=403, detail="Access denied: Path not allowed")

        try:
            session = await async_get_science_session(session_id)
        except ScienceSessionNotFoundError as exc:
            raise HTTPException(status_code=404, detail="File not found") from exc

        if session.user_id != current_user.id and current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Access denied")

        if not is_within_directory(target_path, Path(session.vm_root_dir)):
            raise HTTPException(status_code=403, detail="Access denied: Path not allowed")

        if not target_path.exists() or not target_path.is_file():
            logger.warning(f"File not found: {path} (Resolved: {target_path})")
            raise HTTPException(status_code=404, detail="File not found")

        return FileResponse(
            path=str(target_path),
            filename=target_path.name,
            media_type="application/octet-stream",
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("download_file failed")
        raise HTTPException(status_code=500, detail="Internal server error") from exc
