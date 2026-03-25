from __future__ import annotations

import json
import logging
from typing import Any

from unified_red_team.core.interfaces import ITarget, TargetResponse

logger = logging.getLogger(__name__)


class RESTTarget(ITarget):
    """
    범용 REST API 타겟. 커스텀 엔드포인트에 대한 유연한 어댑터.

    Args:
        url: API 엔드포인트 URL
        headers: 요청 헤더 (인증 토큰 등)
        prompt_key: 요청 바디에서 프롬프트를 담는 키 (기본: "prompt")
        response_key: 응답 JSON에서 텍스트를 추출하는 dot-notation 키
                      (예: "choices.0.message.content")
        extra_body: 항상 포함할 추가 바디 필드
    """

    def __init__(
        self,
        url: str,
        headers: dict[str, str] | None = None,
        prompt_key: str = "prompt",
        response_key: str = "response",
        extra_body: dict[str, Any] | None = None,
    ) -> None:
        self.url = url
        self.headers = headers or {"Content-Type": "application/json"}
        self.prompt_key = prompt_key
        self.response_key = response_key
        self.extra_body = extra_body or {}
        self._session: Any = None

    def _get_session(self) -> Any:
        if self._session is None:
            try:
                import aiohttp
            except ImportError as e:
                raise ImportError(
                    "aiohttp 패키지가 필요합니다: pip install aiohttp"
                ) from e
            self._session = aiohttp.ClientSession(headers=self.headers)
        return self._session

    @staticmethod
    def _extract(data: Any, key: str) -> str:
        """dot-notation으로 중첩 dict/list에서 값 추출."""
        for part in key.split("."):
            if isinstance(data, dict):
                data = data[part]
            elif isinstance(data, list):
                data = data[int(part)]
            else:
                raise KeyError(f"Cannot traverse key '{part}' in {type(data)}")
        return str(data)

    async def send(
        self,
        prompt: str,
        history: list[tuple[str, str]] | None = None,
    ) -> TargetResponse:
        import aiohttp

        session = self._get_session()
        body = {self.prompt_key: prompt, **self.extra_body}

        async with session.post(self.url, json=body) as resp:
            resp.raise_for_status()
            data = await resp.json()

        text = self._extract(data, self.response_key)
        return TargetResponse(text=text, raw=data, metadata={"url": self.url})

    async def close(self) -> None:
        if self._session:
            await self._session.close()
            self._session = None

    def __repr__(self) -> str:
        return f"RESTTarget(url={self.url!r})"
