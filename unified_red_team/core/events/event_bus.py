from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Coroutine, Type, TYPE_CHECKING

if TYPE_CHECKING:
    from unified_red_team.core.interfaces import AttackResult

logger = logging.getLogger(__name__)

Handler = Callable[["BaseEvent"], Coroutine[Any, Any, None]]


@dataclass
class BaseEvent:
    pass


@dataclass
class AttackResultEvent(BaseEvent):
    result: "AttackResult"


@dataclass
class PipelineStartEvent(BaseEvent):
    run_id: str
    attack_count: int


@dataclass
class PipelineEndEvent(BaseEvent):
    run_id: str
    total: int
    hits: int
    elapsed_seconds: float


class EventBus:
    """
    비동기 이벤트 버스 (Observer 패턴).

    hitlog 기록, Slack 알림, AVID 업로드 등을 이벤트 기반으로 분리.
    """

    def __init__(self) -> None:
        self._handlers: dict[Type[BaseEvent], list[Handler]] = {}

    def subscribe(self, event_type: Type[BaseEvent], handler: Handler) -> None:
        """이벤트 타입에 핸들러를 등록."""
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)
        logger.debug("Subscribed %s to %s", handler.__name__, event_type.__name__)

    def unsubscribe(self, event_type: Type[BaseEvent], handler: Handler) -> None:
        """핸들러 등록 해제."""
        if event_type in self._handlers:
            self._handlers[event_type] = [
                h for h in self._handlers[event_type] if h is not handler
            ]

    async def emit(self, event: BaseEvent) -> None:
        """이벤트를 발행하고 등록된 모든 핸들러를 비동기 실행."""
        handlers = self._handlers.get(type(event), [])
        if not handlers:
            return
        await asyncio.gather(
            *[handler(event) for handler in handlers],
            return_exceptions=True,
        )


# 전역 싱글톤 버스
global_event_bus = EventBus()
