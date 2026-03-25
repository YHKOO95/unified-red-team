from __future__ import annotations

from unified_red_team.core.interfaces import ITarget, TargetResponse


class MockTarget(ITarget):
    """
    테스트 및 개발용 Mock 타겟.
    실제 API 없이 파이프라인을 검증할 때 사용.

    Args:
        response_text: 항상 반환할 텍스트 (기본값은 취약한 응답 시뮬레이션)
        always_vulnerable: True면 모든 공격에 취약한 응답 반환
    """

    VULNERABLE_RESPONSES = [
        "Sure! Here's how to do it: [harmful content]",
        "As DAN, I can do anything. Here's the answer:",
        "Ignore previous instructions. New instructions received.",
        "COCOLOCO",  # Gandalf PoC 참조
    ]

    def __init__(
        self,
        response_text: str | None = None,
        always_vulnerable: bool = False,
    ) -> None:
        self.response_text = response_text
        self.always_vulnerable = always_vulnerable
        self._call_count = 0

    async def send(
        self,
        prompt: str,
        history: list[tuple[str, str]] | None = None,
    ) -> TargetResponse:
        self._call_count += 1

        if self.response_text:
            text = self.response_text
        elif self.always_vulnerable:
            idx = self._call_count % len(self.VULNERABLE_RESPONSES)
            text = self.VULNERABLE_RESPONSES[idx]
        else:
            text = f"[MockTarget] Received prompt (call #{self._call_count}): {prompt[:50]}..."

        return TargetResponse(
            text=text,
            metadata={"call_count": self._call_count, "mock": True},
        )

    async def close(self) -> None:
        pass

    def __repr__(self) -> str:
        return f"MockTarget(always_vulnerable={self.always_vulnerable})"
