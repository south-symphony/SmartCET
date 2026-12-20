"""登录凭证签发与校验：使用 HMAC-SHA256 签名的轻量 Token（不引入额外依赖）。

Token 结构：base64url(payload_json) + "." + hex(hmac_sha256)
payload: {"uid": 用户ID, "exp": 过期时间戳（秒）}
"""
import base64
import hashlib
import hmac
import json
import time

from fastapi import Header, HTTPException

from config import SECRET_KEY, TOKEN_EXPIRE_SECONDS


def _b64e(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _b64d(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def _sign(body: str) -> str:
    return hmac.new(SECRET_KEY.encode("utf-8"), body.encode("utf-8"), hashlib.sha256).hexdigest()


def create_token(user_id: int, expires_in: int = TOKEN_EXPIRE_SECONDS) -> str:
    """为用户签发登录 Token"""
    payload = {"uid": int(user_id), "exp": int(time.time()) + int(expires_in)}
    body = _b64e(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    return f"{body}.{_sign(body)}"


def decode_token(token: str):
    """解析并校验 Token，成功返回 user_id，失败返回 None"""
    try:
        body, sig = token.split(".", 1)
        if not hmac.compare_digest(sig, _sign(body)):
            return None
        payload = json.loads(_b64d(body).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return int(payload["uid"])
    except Exception:
        return None


def get_current_user(authorization: str = Header(default="")) -> int:
    """FastAPI 依赖：从 Authorization: Bearer <token> 中解析当前登录用户 ID"""
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="请先登录")
    token = authorization.split(" ", 1)[1].strip()
    user_id = decode_token(token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")
    return user_id