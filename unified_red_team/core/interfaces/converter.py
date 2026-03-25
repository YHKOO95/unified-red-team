from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass


class IConverter(ABC):
    """입력 프롬프트를 변환하는 인터페이스."""

    @abstractmethod
    async def convert(self, prompt: str) -> str:
        """프롬프트를 변환하여 반환."""
        ...

    def __add__(self, other: "IConverter") -> "ConverterChain":
        """converter1 + converter2 로 체이닝 지원."""
        from unified_red_team.converters.chain import ConverterChain
        if isinstance(self, ConverterChain):
            return ConverterChain(self.converters + [other])
        return ConverterChain([self, other])

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}()"
