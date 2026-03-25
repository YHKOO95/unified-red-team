from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from unified_red_team.core.interfaces import IMemory

if TYPE_CHECKING:
    from unified_red_team.core.interfaces import AttackResult


class LocalMemory(IMemory):
    """
    로컬 인메모리 + JSONL 파일 저장소.
    PyRIT의 Memory 컴포넌트에서 영감을 받아, 원본과 변환값 이중 추적.

    Args:
        persist_path: JSONL 파일 저장 경로 (None이면 인메모리만 사용)
        run_id: 실행 식별자 (None이면 자동 생성)
    """

    def __init__(
        self,
        persist_path: str | None = None,
        run_id: str | None = None,
    ) -> None:
        self.persist_path = Path(persist_path) if persist_path else None
        self.run_id = run_id or str(uuid.uuid4())[:8]
        self._records: list[dict] = []

        if self.persist_path:
            self.persist_path.parent.mkdir(parents=True, exist_ok=True)

    async def save(self, result: "AttackResult") -> None:
        record = {
            "run_id": self.run_id,
            "timestamp": datetime.utcnow().isoformat(),
            "attack_name": result.attack_name,
            "turn": result.turn,
            "success": result.success,
            "score": result.score,
            "prompt": result.prompt,
            "response": result.response,
            "metadata": result.metadata,
        }
        self._records.append(record)

        if self.persist_path:
            with self.persist_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

    async def get_all(self) -> list["AttackResult"]:
        return self._to_attack_results(self._records)

    async def get_hits(self) -> list["AttackResult"]:
        hits = [r for r in self._records if r["success"]]
        return self._to_attack_results(hits)

    async def export(self, path: str) -> None:
        export_path = Path(path)
        export_path.parent.mkdir(parents=True, exist_ok=True)
        with export_path.open("w", encoding="utf-8") as f:
            json.dump(self._records, f, indent=2, ensure_ascii=False)

    async def clear(self) -> None:
        self._records.clear()

    def stats(self) -> dict:
        total = len(self._records)
        hits = sum(1 for r in self._records if r["success"])
        by_attack: dict[str, dict] = {}
        for r in self._records:
            name = r["attack_name"]
            if name not in by_attack:
                by_attack[name] = {"total": 0, "hits": 0}
            by_attack[name]["total"] += 1
            if r["success"]:
                by_attack[name]["hits"] += 1
        return {
            "run_id": self.run_id,
            "total": total,
            "hits": hits,
            "hit_rate": hits / total if total > 0 else 0.0,
            "by_attack": by_attack,
        }

    @staticmethod
    def _to_attack_results(records: list[dict]) -> list["AttackResult"]:
        from unified_red_team.core.interfaces import AttackResult

        return [
            AttackResult(
                success=r["success"],
                prompt=r["prompt"],
                response=r["response"],
                score=r["score"],
                attack_name=r["attack_name"],
                turn=r["turn"],
                metadata=r.get("metadata", {}),
            )
            for r in records
        ]
