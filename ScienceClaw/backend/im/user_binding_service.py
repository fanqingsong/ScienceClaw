from __future__ import annotations

import re
import secrets
import time
from typing import Optional

from backend.im.base import IMPlatform
from backend.im.user_binding import IMUserBinding, IMUserBindingManager
from backend.mongodb.db import db
from backend.security import normalize_lark_bind_code

_LARK_OPEN_ID_RE = re.compile(r"^ou_[A-Za-z0-9_-]+$")
_BIND_CODE_TTL_SECONDS = 600


class IMUserBindingService:
    def __init__(self, binding_repo: Optional[IMUserBindingManager] = None):
        self.binding_repo = binding_repo or IMUserBindingManager()

    def normalize_bind_code(self, raw_user_input: str) -> str:
        return normalize_lark_bind_code(raw_user_input)

    async def issue_lark_bind_code(self, platform_user_id: str) -> str:
        code = secrets.token_hex(4)
        now = int(time.time())
        await db.get_collection("im_bind_challenges").update_one(
            {"platform": IMPlatform.LARK.value, "platform_user_id": platform_user_id},
            {
                "$set": {
                    "platform": IMPlatform.LARK.value,
                    "platform_user_id": platform_user_id,
                    "code": code,
                    "created_at": now,
                    "expires_at": now + _BIND_CODE_TTL_SECONDS,
                }
            },
            upsert=True,
        )
        return code

    async def bind_lark_user(
        self,
        science_user_id: str,
        raw_lark_user_id: str,
        lark_union_id: Optional[str] = None,
    ) -> IMUserBinding:
        bind_code = self.normalize_bind_code(raw_lark_user_id)
        challenge = await db.get_collection("im_bind_challenges").find_one(
            {"platform": IMPlatform.LARK.value, "code": bind_code}
        )
        if not challenge or int(challenge.get("expires_at") or 0) < int(time.time()):
            raise ValueError("绑定码无效或已过期，请在飞书中重新向机器人发送任意消息获取新绑定码")
        lark_user_id = str(challenge.get("platform_user_id") or "")
        if not _LARK_OPEN_ID_RE.match(lark_user_id):
            raise ValueError("绑定码对应的飞书账号无效")
        binding = await self.binding_repo.create_binding(
            platform=IMPlatform.LARK,
            platform_user_id=lark_user_id,
            platform_union_id=lark_union_id,
            science_user_id=science_user_id,
        )
        await db.get_collection("im_bind_challenges").delete_one({"_id": challenge["_id"]})
        return binding

    async def get_lark_binding_status(self, science_user_id: str) -> Optional[IMUserBinding]:
        return await self.binding_repo.get_binding_by_science_user(
            platform=IMPlatform.LARK,
            science_user_id=science_user_id,
        )

    async def unbind_lark_user(self, science_user_id: str) -> bool:
        return await self.binding_repo.remove_binding_by_science_user(
            platform=IMPlatform.LARK,
            science_user_id=science_user_id,
        )
