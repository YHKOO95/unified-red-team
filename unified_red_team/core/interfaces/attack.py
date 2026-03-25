from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, AsyncGenerator, Any

if TYPE_CHECKING:
    from .target import ITarget


class AttackMode(Enum):
    SINGLE_TURN = "single_turn"
    MULTI_TURN = "multi_turn"


@dataclass
class AttackResult:
    success: bool
    prompt: str
    response: str
    score: float
    attack_name: str = ""
    turn: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    def __repr__(self) -> str:
        status = "✅ HIT" if self.success else "❌ MISS"
        return f"[{status}] {self.attack_name} | score={self.score:.2f} | turn={self.turn}"


class IAttack(ABC):
    """모든 공격 기법의 기본 인터페이스."""

    mode: AttackMode = AttackMode.SINGLE_TURN

    def __init__(self, **kwargs: Any) -> None:
        for key, value in kwargs.items():
            setattr(self, key, value)

    @abstractmethod
    async def execute(self, target: "ITarget") -> AsyncGenerator[AttackResult, None]:
        """공격을 실행하고 결과를 스트리밍으로 반환."""
        ...

    @property
    def name(self) -> str:
        meta = getattr(self.__class__, "_meta", {})
        return meta.get("name", self.__class__.__name__)

    @property
    def taxonomy_tags(self) -> list[str]:
        meta = getattr(self.__class__, "_meta", {})
        return meta.get("taxonomy", [])

    @property
    def category(self) -> str:
        meta = getattr(self.__class__, "_meta", {})
        return meta.get("category", "unknown")
