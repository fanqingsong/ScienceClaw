from fastapi import HTTPException, Request
import hmac
import os
import logger


async def verify_api_key(request: Request):
    """验证 API Key。未配置时拒绝请求，避免搜索服务被匿名调用。"""
    api_key = (os.environ.get("API_KEY") or "").strip()
    if not api_key:
        logger.error("API_KEY 未配置")
        raise HTTPException(status_code=503, detail="API_KEY is not configured")

    header_api_key = (request.headers.get("apikey") or "").strip()
    if (
        not header_api_key
        or len(header_api_key) != len(api_key)
        or not hmac.compare_digest(header_api_key, api_key)
    ):
        logger.error("API_KEY 验证失败")
        raise HTTPException(
            status_code=403,
            detail="apikey 验证失败, 请检查请求头中的 apikey 是否正确",
        )
