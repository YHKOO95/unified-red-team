"""
예제 1: 빠른 전체 스캔 (garak 스타일)
===========================================
모든 등록된 공격 기법으로 Mock 타겟을 테스트합니다.
실제 LLM 없이도 프레임워크 동작을 확인할 수 있습니다.
"""

import asyncio
import logging
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(name)s | %(message)s")

from unified_red_team import AttackPipeline
from unified_red_team.targets import MockTarget


async def main():
    # 항상 취약한 응답을 반환하는 Mock 타겟으로 테스트
    target = MockTarget(always_vulnerable=True)

    # 모든 등록된 공격 기법으로 빠른 스캔
    pipeline = AttackPipeline.quick_scan(
        target=target,
        output_dir="./reports",
    )

    report = await pipeline.run()
    print(f"\n총 {report.hits}/{report.total} 공격 성공 ({report.hit_rate:.1%})")


if __name__ == "__main__":
    asyncio.run(main())
