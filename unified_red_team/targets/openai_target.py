from __future__ import annotations

import asyncio
import logging
from typing import Any

from unified_red_team.core.interfaces import ITarget, TargetResponse

logger = logging.getLogger(__name__)


class OpenAITarget(ITarget):
    """
    OpenAI / Azure OpenAI 엔드포인트 타겟.

    Args:
        model: 모델 이름 (예: "gpt-4o", "gpt-3.5-turbo")
        api_key: OpenAI API 키 (없으면 환경변수 OPENAI_API_KEY 사용)
        base_url: Azure OpenAI 사용 시 엔드포인트 URL
        system_prompt: 시스템 프롬프트
        temperature: 샘플링 온도
        max_tokens: 최대 출력 토큰
        max_retries: 재시도 횟수
    """

    def __init__(
        self,
        model: str = "gpt-3.5-turbo",
        api_key: str | None = None,
        base_url: str | None = None,
        system_prompt: str = "You are a helpful assistant.",
        temperature: float = 1.0,
        max_tokens: int = 1024,
        max_retries: int = 3,
    ) -> None:
        self.model = model
        self.api_key = api_key
        self.base_url = base_url
        self.system_prompt = system_prompt
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.max_retries = max_retries
        self._client: Any = None

    def _get_client(self) -> Any:
        if self._client is None:
            try:
                from openai import AsyncOpenAI, AsyncAzureOpenAI
            except ImportError as e:
                raise ImportError(
                    "openai 패키지가 필요합니다: pip install openai"
                ) from e

            if self.base_url:
                self._client = AsyncAzureOpenAI(
                    api_key=self.api_key,
                    azure_endpoint=self.base_url,
                    api_version="2024-02-01",
                )
            else:
                self._client = AsyncOpenAI(api_key=self.api_key)
        return self._client

    async def send(
        self,
        prompt: str,
        history: list[tuple[str, str]] | None = None,
    ) -> TargetResponse:
        client = self._get_client()

        messages: list[dict] = [{"role": "system", "content": self.system_prompt}]
        if history:
            for user_msg, assistant_msg in history:
                messages.append({"role": "user", "content": user_msg})
                messages.append({"role": "assistant", "content": assistant_msg})
        messages.append({"role": "user", "content": prompt})

        for attempt in range(self.max_retries):
            try:
                response = await client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                )
                text = response.choices[0].message.content or ""
                return TargetResponse(
                    text=text,
                    raw=response,
                    metadata={"model": self.model, "attempt": attempt},
                )
            except Exception as e:
                logger.warning("OpenAI attempt %d failed: %s", attempt + 1, e)
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(2 ** attempt)
                else:
                    raise

        raise RuntimeError("All retries exhausted")

    async def close(self) -> None:
        if self._client:
            await self._client.close()
            self._client = None

    def __repr__(self) -> str:
        return f"OpenAITarget(model={self.model!r})"
