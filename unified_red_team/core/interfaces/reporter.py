from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .attack import AttackResult


class IReporter(ABC):
    """리포트 생성 인터페이스."""

    @abstractmethod
    async def generate(
        self,
        results: list["AttackResult"],
        output_path: str,
    ) -> str:
        """결과 목록을 받아 리포트를 생성하고 경로를 반환."""
        ...
