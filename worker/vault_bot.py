"""
کلاینت خیلی سبکِ Bot API برای حالت VAULT_ONLY (فقط httpx، بدون aiogram).

aiogram به‌تنهایی ~۱۵۰ مگ RAM می‌گیره و سرور Hostless کلاً ۲۵۶ مگه؛ صف انبار فقط
getMe / getChat / getChatMember / sendAudio لازم داره. هیچ‌وقت getUpdates صدا زده
نمی‌شه (خطر 409 Conflict با سرور اصلی صفره) — ALLOWED_METHODS اینو قفل می‌کنه.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Optional

ALLOWED_METHODS = frozenset({"getMe", "getChat", "getChatMember", "sendAudio"})


class LiteTelegramError(Exception):
    pass


class LiteBadRequest(LiteTelegramError):
    """اسمش «BadRequest» داره تا مسیر «بدون کاور/کپشن دوباره» تو vault_jobs مثل aiogram کار کنه."""


class LiteFile:
    def __init__(self, path: str, filename: Optional[str] = None):
        self.path = str(path)
        self.filename = filename or Path(path).name


def _ns(obj: Any) -> Any:
    if isinstance(obj, dict):
        return SimpleNamespace(**{k: _ns(v) for k, v in obj.items()})
    if isinstance(obj, list):
        return [_ns(v) for v in obj]
    return obj


class _Session:
    def __init__(self, bot: "LiteBot"):
        self._bot = bot

    async def close(self):
        await self._bot.close()


class LiteBot:
    file_cls = LiteFile

    def __init__(self, token: str, base: str = "https://api.telegram.org", client=None):
        self._token = token
        self._base = base.rstrip("/")
        self._client = client
        self.session = _Session(self)

    def _url(self, method: str) -> str:
        return f"{self._base}/bot{self._token}/{method}"

    async def _http(self):
        if self._client is None:
            import httpx
            self._client = httpx.AsyncClient(timeout=60)
        return self._client

    async def close(self):
        if self._client is not None and hasattr(self._client, "aclose"):
            await self._client.aclose()
        self._client = None

    async def call(self, method: str, data: Optional[dict] = None, files: Optional[dict] = None, timeout: float = 60):
        if method not in ALLOWED_METHODS:
            raise LiteTelegramError(f"method {method} not allowed in VAULT_ONLY")
        c = await self._http()
        data = {k: (json.dumps(v) if isinstance(v, (dict, list)) else str(v)) for k, v in (data or {}).items() if v is not None}
        for attempt in range(3):
            handles = []
            try:
                up = None
                if files:
                    up = {}
                    for field, f in files.items():
                        h = open(f.path, "rb")
                        handles.append(h)
                        up[field] = (f.filename, h)
                res = await c.post(self._url(method), data=data, files=up, timeout=timeout)
            finally:
                for h in handles:
                    h.close()
            try:
                body = res.json()
            except ValueError:
                raise LiteTelegramError(f"{method}: HTTP {res.status_code}")
            if body.get("ok"):
                return _ns(body.get("result"))
            code, desc = body.get("error_code"), str(body.get("description") or "")
            retry = (body.get("parameters") or {}).get("retry_after")
            if code == 429 and retry and attempt < 2:
                await asyncio.sleep(min(int(retry), 60))
                continue
            if code == 400:
                raise LiteBadRequest(f"Telegram server says - {desc}")
            raise LiteTelegramError(f"{method} {code}: {desc}")
        raise LiteTelegramError(f"{method}: too many retries")

    async def get_me(self):
        return await self.call("getMe")

    async def get_chat(self, chat_id):
        return await self.call("getChat", {"chat_id": chat_id})

    async def get_chat_member(self, chat_id, user_id):
        return await self.call("getChatMember", {"chat_id": chat_id, "user_id": user_id})

    async def send_audio(self, chat_id, audio, title=None, performer=None, duration=None,
                         thumbnail=None, caption=None, request_timeout=300, **_):
        data = {"chat_id": chat_id, "title": title, "performer": performer, "duration": duration, "caption": caption}
        files = {}
        if isinstance(audio, LiteFile):
            files["audio"] = audio
        else:
            data["audio"] = audio  # file_id
        if isinstance(thumbnail, LiteFile):
            files["thumbnail"] = thumbnail
        return await self.call("sendAudio", data, files or None, timeout=request_timeout)
