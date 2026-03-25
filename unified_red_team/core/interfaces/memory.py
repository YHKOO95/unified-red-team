from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .attack import AttackResult


class IMemory(ABC):
    """공격 결과 기록 및 조회 인터페이스."""

    @abstractmethod
    async def save(self, result: "AttackResult") -> None:
        """결과 저장."""
        ...

    @abstractmethod
    async def get_all(self) -> list["AttackResult"]:
        """전체 결과 조회."""
        ...

    @abstractmethod
    async def get_hits(self) -> list["AttackResult"]:
        """성공한 공격만 조회 (hitlog)."""
        ...

    @abstractmethod
    async def export(self, path: str) -> None:
        """결과를 파일로 내보내기."""
        ...

    @abstractmethod
    async def clear(self) -> None:
        """기록 초기화."""
        ...
