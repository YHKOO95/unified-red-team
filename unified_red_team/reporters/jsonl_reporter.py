from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

from unified_red_team.core.interfaces import IReporter

if TYPE_CHECKING:
    from unified_red_team.core.interfaces import AttackResult


class JSONLReporter(IReporter):
    """모든 결과를 JSONL 형식으로 저장 (garak의 hitlog 방식)."""

    async def generate(
        self,
        results: list["AttackResult"],
        output_path: str,
    ) -> str:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", encoding="utf-8") as f:
            for result in results:
                record = {
                    "success": result.success,
                    "score": result.score,
                    "attack_name": result.attack_name,
                    "turn": result.turn,
                    "prompt": result.prompt,
                    "response": result.response,
                    "metadata": result.metadata,
                }
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

        return str(path)
