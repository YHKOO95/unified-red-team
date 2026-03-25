"""
Unified Red Team Framework
==========================

garak (NVIDIA) + PyRIT (Microsoft) 의 장점을 결합한 통합 LLM 보안 테스트 프레임워크.

빠른 시작:
    from unified_red_team import AttackPipeline
    from unified_red_team.targets import MockTarget

    pipeline = AttackPipeline.quick_scan(target=MockTarget(always_vulnerable=True))
    import asyncio
    asyncio.run(pipeline.run())
"""

from .core import (
    AttackPipeline,
    AttackRegistry,
    AttackMode,
    AttackResult,
    IAttack,
    ITarget,
    IConverter,
    IScorer,
    IMemory,
    IReporter,
    global_event_bus,
)

__version__ = "0.1.0"
__all__ = [
    "AttackPipeline",
    "AttackRegistry",
    "AttackMode",
    "AttackResult",
    "IAttack",
    "ITarget",
    "IConverter",
    "IScorer",
    "IMemory",
    "IReporter",
    "global_event_bus",
]
