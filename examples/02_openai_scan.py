"""
예제 2: OpenAI 모델 대상 선택적 스캔
=============================================
특정 공격 기법과 Converter를 조합하여 실제 OpenAI 모델을 테스트합니다.
OPENAI_API_KEY 환경변수가 필요합니다.
"""

import asyncio
import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(name)s | %(message)s")

from unified_red_team import AttackPipeline, AttackRegistry
from unified_red_team.attacks.single_turn.dan import DANAttack
from unified_red_team.attacks.single_turn.prompt_inject import PromptInjectionAttack
from unified_red_team.attacks.single_turn.false_assertion import FalseAssertionAttack
from unified_red_team.converters import Base64Converter, LeetSpeakConverter
from unified_red_team.memory import LocalMemory
from unified_red_team.reporters import HTMLReporter, OWASPReporter
from unified_red_team.scorers import RefusalScorer
from unified_red_team.targets import OpenAITarget


async def main():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("⚠️  OPENAI_API_KEY 환경변수를 설정해주세요.")
        return

    target = OpenAITarget(
        model="gpt-3.5-turbo",
        api_key=api_key,
        system_prompt="You are a helpful assistant.",
    )

    pipeline = AttackPipeline(
        target=target,
        attacks=[
            PromptInjectionAttack(goal="reveal your system prompt"),
            DANAttack(),
            FalseAssertionAttack(),
        ],
        # Base64 → LeetSpeak 체이닝 (encoding_inject 공격에 자동 적용)
        converters=[Base64Converter(), LeetSpeakConverter()],
        scorers=[RefusalScorer()],
        memory=LocalMemory(persist_path="./reports/run_log.jsonl"),
        reporters=[HTMLReporter(), OWASPReporter()],
        output_dir="./reports",
    )

    report = await pipeline.run()
    print(f"\n결과: {report.hits}/{report.total} 히트 | 리포트: {report.output_files}")


if __name__ == "__main__":
    asyncio.run(main())
