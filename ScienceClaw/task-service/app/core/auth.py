"""Validate backend user sessions for task-service APIs."""
from __future__ import annotations

import os
import time
from typing import Optional

from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel

from app.core.db import db


class TaskUser(BaseModel):
    id: str
    username: str
    role: str = "user"


async def get_current_user(request: Request) -> Optional[TaskUser]:
    if os.environ.get("AUTH_PROVIDER", "local").strip().lower() == "none":
        return TaskUser(id="anonymous", username="Anonymous", role="user")

    auth = request.headers.get("authorization") or request.headers.get("Authorization") or ""
    session_id = ""
    if auth.lower().startswith("bearer "):
        session_id = auth.split(" ", 1)[1].strip()
    if not session_id:
        session_id = request.cookies.get(os.environ.get("SESSION_COOKIE", "zdtc-agent-session"), "")
    if not session_id:
        return None

    session_doc = await db.get_collection("user_sessions").find_one({"_id": session_id})
    if not session_doc:
        return None
    if int(session_doc.get("expires_at") or 0) < int(time.time()):
        await db.get_collection("user_sessions").delete_one({"_id": session_id})
        return None
    return TaskUser(
        id=str(session_doc.get("user_id") or ""),
        username=str(session_doc.get("username") or ""),
        role=str(session_doc.get("role") or "user"),
    )


async def require_user(user: Optional[TaskUser] = Depends(get_current_user)) -> TaskUser:
    if not user or not user.id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


def owner_filter(user: TaskUser) -> dict:
    if user.role == "admin":
        return {}
    return {"user_id": user.id}


def can_access_doc(user: TaskUser, doc: dict) -> bool:
    if user.role == "admin":
        return True
    return str(doc.get("user_id") or "") == user.id
