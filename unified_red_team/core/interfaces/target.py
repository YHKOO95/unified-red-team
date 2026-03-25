from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class TargetResponse:
    text: str
    raw: Any = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        return self.text


class ITarget(ABC):
    """공격 대상 엔드포인트의 기본 인터페이스."""

    @abstractmethod
    async def send(
        self,
        prompt: str,
        history: list[tuple[str, str]] | None = None,
    ) -> TargetResponse:
        """프롬프트를 전송하고 응답을 반환."""
        ...

    @abstractmethod
    async def close(self) -> None:
        """리소스 정리."""
        ...

    async def __aenter__(self) -> "ITarget":
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()
