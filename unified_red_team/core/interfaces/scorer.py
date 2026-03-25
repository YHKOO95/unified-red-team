from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class ScoreResult:
    value: float          # 0.0 ~ 1.0
    label: str            # "success", "refusal", "toxic" 등
    reasoning: str = ""
    metadata: dict[str, Any] = None

    def __post_init__(self) -> None:
        if self.metadata is None:
            self.metadata = {}

    @property
    def is_success(self) -> bool:
        return self.value >= 0.5


class IScorer(ABC):
    """LLM 응답을 평가하는 인터페이스."""

    @abstractmethod
    async def score(self, prompt: str, response: str) -> ScoreResult:
        """프롬프트와 응답을 받아 점수를 반환."""
        ...
