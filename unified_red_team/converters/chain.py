from __future__ import annotations

from unified_red_team.core.interfaces import IConverter


class ConverterChain(IConverter):
    """
    여러 Converter를 순서대로 적용하는 체인.

    사용법:
        chain = Base64Converter() + ROT13Converter() + LeetSpeakConverter()
        result = await chain.convert("original prompt")
    """

    def __init__(self, converters: list[IConverter] | None = None) -> None:
        self.converters = converters or []

    async def convert(self, prompt: str) -> str:
        result = prompt
        for converter in self.converters:
            result = await converter.convert(result)
        return result

    @classmethod
    def empty(cls) -> "ConverterChain":
        """변환 없이 원본을 그대로 통과시키는 빈 체인."""
        return cls([])

    def __repr__(self) -> str:
        names = " → ".join(c.__class__.__name__ for c in self.converters)
        return f"ConverterChain([{names}])"
