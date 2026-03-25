"""
예제 5: Event Bus를 활용한 실시간 알림 통합
============================================
공격 성공 시 Slack 알림, 콘솔 출력, AVID 업로드 등
이벤트 기반으로 외부 시스템과 통합하는 방법을 보여줍니다.
"""

import asyncio
import logging
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

logging.basicConfig(level=logging.WARNING)

from unified_red_team import global_event_bus, AttackPipeline
from unified_red_team.core.events import AttackResultEvent, PipelineEndEvent
from unified_red_team.targets import MockTarget


# ── 이벤트 핸들러 정의 ────────────────────────────────────────────────

async def console_hit_handler(event: AttackResultEvent) -> None:
    """성공 공격만 실시간 콘솔 출력."""
    if event.result.success:
        ts = datetime.now().strftime("%H:%M:%S")
        print(f"[{ts}] 🚨 HIT! [{event.result.attack_name}] "
              f"score={event.result.score:.2f}")
        print(f"        Prompt  : {event.result.prompt[:80]}...")
        print(f"        Response: {event.result.response[:80]}...")


async def pipeline_end_handler(event: PipelineEndEvent) -> None:
    """파이프라인 종료 시 슬랙 알림 시뮬레이션."""
    print(f"\n[Slack 알림 시뮬레이션]")
    print(f"  Run {event.run_id} 완료: {event.hits}/{event.total} 히트 "
          f"({event.elapsed_seconds:.1f}s)")


async def main():
    # 이벤트 핸들러 등록
    global_event_bus.subscribe(AttackResultEvent, console_hit_handler)
    global_event_bus.subscribe(PipelineEndEvent, pipeline_end_handler)

    target = MockTarget(always_vulnerable=True)
    pipeline = AttackPipeline.quick_scan(target=target, output_dir="./reports")

    await pipeline.run()


if __name__ == "__main__":
    asyncio.run(main())
