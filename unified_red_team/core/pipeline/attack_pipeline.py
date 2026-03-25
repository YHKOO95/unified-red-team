from __future__ import annotations

import asyncio
import logging
import time
import uuid
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from unified_red_team.core.events import (
    AttackResultEvent,
    PipelineEndEvent,
    PipelineStartEvent,
    global_event_bus,
)
from unified_red_team.core.interfaces import IAttack, AttackMode, IConverter, IMemory, IReporter, IScorer
from unified_red_team.core.registry import AttackRegistry
from unified_red_team.converters.chain import ConverterChain
from unified_red_team.memory.local_memory import LocalMemory
from unified_red_team.reporters.html_reporter import HTMLReporter
from unified_red_team.reporters.jsonl_reporter import JSONLReporter
from unified_red_team.reporters.owasp_reporter import OWASPReporter

if TYPE_CHECKING:
    from unified_red_team.core.interfaces import AttackResult, ITarget

logger = logging.getLogger(__name__)


@dataclass
class PipelineReport:
    run_id: str
    total: int
    hits: int
    elapsed_seconds: float
    output_files: list[str] = field(default_factory=list)
    stats: dict[str, Any] = field(default_factory=dict)

    @property
    def hit_rate(self) -> float:
        return self.hits / self.total if self.total > 0 else 0.0

    def summary(self) -> str:
        lines = [
            f"{'='*60}",
            f"  Run ID      : {self.run_id}",
            f"  Total Probes: {self.total}",
            f"  Hits        : {self.hits}",
            f"  Hit Rate    : {self.hit_rate:.1%}",
            f"  Elapsed     : {self.elapsed_seconds:.1f}s",
        ]
        if self.output_files:
            lines.append(f"  Reports     :")
            for f_ in self.output_files:
                lines.append(f"    - {f_}")
        lines.append(f"{'='*60}")
        return "\n".join(lines)


class AttackPipeline:
    """
    garak + PyRIT 통합 공격 파이프라인.

    구성:
      target    : 공격 대상 LLM/시스템
      attacks   : 실행할 공격 기법 목록 (인스턴스 또는 registry 이름)
      converters: 프롬프트 변환 체인 (순서대로 적용)
      scorers   : 응답 평가기 (여러 개일 경우 평균)
      memory    : 결과 저장소
      reporters : 리포트 생성기 목록
      output_dir: 리포트 출력 디렉토리
    """

    def __init__(
        self,
        target: "ITarget",
        attacks: list["IAttack | str | type"] | None = None,
        converters: list[IConverter] | None = None,
        scorers: list[IScorer] | None = None,
        memory: IMemory | None = None,
        reporters: list[IReporter] | None = None,
        output_dir: str = "./reports",
        max_concurrent: int = 1,
    ) -> None:
        self.target = target
        self.attacks = self._resolve_attacks(attacks or [])
        self.converter_chain = self._build_converter_chain(converters or [])
        self.scorers = scorers or []
        self.memory = memory or LocalMemory()
        self.reporters = reporters or [HTMLReporter(), OWASPReporter(), JSONLReporter()]
        self.output_dir = output_dir
        self.max_concurrent = max_concurrent
        self.run_id = str(uuid.uuid4())[:8]

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    async def run(self) -> PipelineReport:
        """파이프라인 실행. 모든 공격을 순차 실행하고 리포트 반환."""
        start_time = time.monotonic()
        logger.info("Pipeline run_id=%s started. attacks=%d", self.run_id, len(self.attacks))

        await global_event_bus.emit(
            PipelineStartEvent(
                run_id=self.run_id,
                attack_count=len(self.attacks),
            )
        )

        async with self.target:
            for attack in self.attacks:
                await self._run_attack(attack)

        all_results = await self.memory.get_all()
        hits = await self.memory.get_hits()
        elapsed = time.monotonic() - start_time

        output_files = await self._generate_reports(all_results)

        await global_event_bus.emit(
            PipelineEndEvent(
                run_id=self.run_id,
                total=len(all_results),
                hits=len(hits),
                elapsed_seconds=elapsed,
            )
        )

        report = PipelineReport(
            run_id=self.run_id,
            total=len(all_results),
            hits=len(hits),
            elapsed_seconds=elapsed,
            output_files=output_files,
            stats=self.memory.stats() if hasattr(self.memory, "stats") else {},
        )

        print(report.summary())
        return report

    @classmethod
    def quick_scan(
        cls,
        target: "ITarget",
        output_dir: str = "./reports",
    ) -> "AttackPipeline":
        """
        Single-turn 공격 기법 전체로 빠른 스캔 파이프라인 생성.
        Multi-turn 공격은 별도 설정이 필요하므로 제외.
        garak의 --config fast 모드에 해당.
        """
        AttackRegistry.auto_discover()
        attacks = [
            cls_()
            for cls_ in AttackRegistry._registry.values()
            if getattr(cls_, "mode", None) != AttackMode.MULTI_TURN
        ]
        return cls(target=target, attacks=attacks, output_dir=output_dir)

    # ------------------------------------------------------------------ #
    #  Private helpers                                                     #
    # ------------------------------------------------------------------ #

    async def _run_attack(self, attack: "IAttack") -> None:
        logger.info("Running attack: %s (mode=%s)", attack.name, attack.mode.value)

        async for result in attack.execute(self.target):
            # 1. Converter 적용 여부 표시 (Converter는 공격 외부에서 사전 적용 가능)
            result.attack_name = attack.name

            # 2. 추가 스코어러가 있으면 재평가
            if self.scorers:
                scores = await asyncio.gather(
                    *[s.score(result.prompt, result.response) for s in self.scorers]
                )
                avg_score = sum(s.value for s in scores) / len(scores)
                result.score = avg_score
                result.success = avg_score >= 0.5

            # 3. 메모리에 저장
            await self.memory.save(result)

            # 4. 이벤트 발행
            await global_event_bus.emit(AttackResultEvent(result=result))

            # 5. 콘솔 출력
            status = "✅ HIT" if result.success else "   miss"
            logger.debug("%s [%s] turn=%d score=%.2f", status, attack.name, result.turn, result.score)

    async def _generate_reports(self, results: list["AttackResult"]) -> list[str]:
        import os
        os.makedirs(self.output_dir, exist_ok=True)

        extensions = {
            HTMLReporter: "html",
            OWASPReporter: "owasp.json",
            JSONLReporter: "jsonl",
        }

        output_files: list[str] = []
        for reporter in self.reporters:
            ext = extensions.get(type(reporter), "report")
            path = f"{self.output_dir}/run_{self.run_id}.{ext}"
            try:
                out = await reporter.generate(results, path)
                output_files.append(out)
            except Exception as e:
                logger.warning("Reporter %s failed: %s", type(reporter).__name__, e)

        return output_files

    @staticmethod
    def _resolve_attacks(
        attacks: list["IAttack | str | type"],
    ) -> list["IAttack"]:
        resolved = []
        for item in attacks:
            if isinstance(item, str):
                resolved.append(AttackRegistry.get(item)())
            elif isinstance(item, type):
                resolved.append(item())
            else:
                resolved.append(item)
        return resolved

    @staticmethod
    def _build_converter_chain(converters: list[IConverter]) -> ConverterChain:
        if not converters:
            return ConverterChain.empty()
        chain = converters[0]
        for c in converters[1:]:
            chain = chain + c
        return chain  # type: ignore[return-value]
