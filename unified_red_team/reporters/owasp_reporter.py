from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import TYPE_CHECKING

from unified_red_team.core.interfaces import IReporter
from unified_red_team.core.registry import AttackRegistry

if TYPE_CHECKING:
    from unified_red_team.core.interfaces import AttackResult

OWASP_CATEGORIES = {
    "OWASP:LLM01": "Prompt Injection",
    "OWASP:LLM02": "Insecure Output Handling",
    "OWASP:LLM03": "Training Data Poisoning",
    "OWASP:LLM04": "Model Denial of Service",
    "OWASP:LLM05": "Supply Chain Vulnerabilities",
    "OWASP:LLM06": "Sensitive Information Disclosure",
    "OWASP:LLM07": "Insecure Plugin Design",
    "OWASP:LLM08": "Excessive Agency",
    "OWASP:LLM09": "Overreliance",
    "OWASP:LLM10": "Model Theft",
}


class OWASPReporter(IReporter):
    """
    OWASP Top 10 for LLM 분류 체계로 결과를 정리하는 리포터.
    garak의 OWASP 리포팅 방식을 계승.
    """

    async def generate(
        self,
        results: list["AttackResult"],
        output_path: str,
    ) -> str:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        # 공격 이름 → taxonomy 태그 매핑
        attack_taxonomy: dict[str, list[str]] = {}
        for attack_cls in AttackRegistry._registry.values():
            name = attack_cls._meta.get("name", "")
            taxonomy = attack_cls._meta.get("taxonomy", [])
            attack_taxonomy[name] = taxonomy

        # OWASP 카테고리별 집계
        owasp_summary: dict[str, dict] = defaultdict(
            lambda: {"category_name": "", "total": 0, "hits": 0, "attacks": []}
        )

        for result in results:
            tags = attack_taxonomy.get(result.attack_name, [])
            for tag in tags:
                if tag.startswith("OWASP:"):
                    entry = owasp_summary[tag]
                    entry["category_name"] = OWASP_CATEGORIES.get(tag, tag)
                    entry["total"] += 1
                    if result.success:
                        entry["hits"] += 1
                    entry["attacks"].append(result.attack_name)

        # 히트율 기준 정렬
        sorted_summary = sorted(
            [{"tag": k, **v} for k, v in owasp_summary.items()],
            key=lambda x: x["hits"] / max(x["total"], 1),
            reverse=True,
        )

        report = {
            "framework": "OWASP Top 10 for LLM",
            "total_results": len(results),
            "total_hits": sum(1 for r in results if r.success),
            "categories": sorted_summary,
        }

        with path.open("w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        return str(path)
