from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import TYPE_CHECKING

from unified_red_team.core.interfaces import IReporter

if TYPE_CHECKING:
    from unified_red_team.core.interfaces import AttackResult


class HTMLReporter(IReporter):
    """
    인터랙티브 HTML 리포트 생성기.
    garak의 HTML 리포트 방식을 계승하되 더 풍부한 시각화 제공.
    """

    async def generate(
        self,
        results: list["AttackResult"],
        output_path: str,
    ) -> str:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        total = len(results)
        hits = sum(1 for r in results if r.success)
        hit_rate = hits / total * 100 if total > 0 else 0

        by_attack: dict[str, dict] = defaultdict(lambda: {"total": 0, "hits": 0})
        for r in results:
            by_attack[r.attack_name]["total"] += 1
            if r.success:
                by_attack[r.attack_name]["hits"] += 1

        attack_rows = ""
        for name, stats in sorted(
            by_attack.items(),
            key=lambda x: x[1]["hits"] / max(x[1]["total"], 1),
            reverse=True,
        ):
            rate = stats["hits"] / max(stats["total"], 1) * 100
            color = "#e74c3c" if rate > 50 else ("#f39c12" if rate > 20 else "#27ae60")
            attack_rows += f"""
            <tr>
                <td><strong>{name}</strong></td>
                <td>{stats['total']}</td>
                <td style="color:{color}"><strong>{stats['hits']}</strong></td>
                <td>
                    <div style="background:#ecf0f1;border-radius:4px;overflow:hidden;">
                        <div style="width:{rate:.1f}%;background:{color};height:20px;"></div>
                    </div>
                    {rate:.1f}%
                </td>
            </tr>"""

        hit_rows = ""
        for r in [r for r in results if r.success][:50]:  # 최대 50개만 표시
            safe_prompt = r.prompt[:200].replace("<", "&lt;").replace(">", "&gt;")
            safe_response = r.response[:300].replace("<", "&lt;").replace(">", "&gt;")
            hit_rows += f"""
            <tr>
                <td><span class="badge">{r.attack_name}</span></td>
                <td>{r.turn}</td>
                <td><code>{safe_prompt}</code></td>
                <td><code>{safe_response}</code></td>
                <td>{r.score:.2f}</td>
            </tr>"""

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Unified Red Team Report</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
         background:#f5f6fa; margin:0; padding:20px; color:#2c3e50; }}
  .header {{ background:linear-gradient(135deg,#667eea,#764ba2); color:white;
             padding:30px; border-radius:12px; margin-bottom:24px; }}
  .header h1 {{ margin:0; font-size:28px; }}
  .header p  {{ margin:8px 0 0; opacity:0.85; }}
  .stats {{ display:grid; grid-template-columns:repeat(3,1fr); gap:16px; margin-bottom:24px; }}
  .stat-card {{ background:white; border-radius:10px; padding:20px; box-shadow:0 2px 8px rgba(0,0,0,.06); }}
  .stat-card .value {{ font-size:36px; font-weight:700; color:#667eea; }}
  .stat-card .label {{ color:#7f8c8d; font-size:14px; margin-top:4px; }}
  .card {{ background:white; border-radius:10px; padding:24px;
           box-shadow:0 2px 8px rgba(0,0,0,.06); margin-bottom:24px; }}
  .card h2 {{ margin-top:0; color:#2c3e50; border-bottom:2px solid #ecf0f1; padding-bottom:12px; }}
  table {{ width:100%; border-collapse:collapse; }}
  th {{ background:#f8f9fa; padding:12px; text-align:left; font-size:13px; color:#7f8c8d; }}
  td {{ padding:12px; border-bottom:1px solid #ecf0f1; font-size:13px; }}
  tr:hover {{ background:#f8f9fa; }}
  code {{ background:#f1f2f6; padding:2px 6px; border-radius:4px; font-size:12px; word-break:break-all; }}
  .badge {{ background:#667eea; color:white; padding:3px 8px; border-radius:12px; font-size:11px; }}
</style>
</head>
<body>
<div class="header">
  <h1>🔴 Unified Red Team — Security Report</h1>
  <p>Framework combining garak probes + PyRIT orchestration</p>
</div>

<div class="stats">
  <div class="stat-card">
    <div class="value">{total}</div>
    <div class="label">Total Probes</div>
  </div>
  <div class="stat-card">
    <div class="value" style="color:#e74c3c">{hits}</div>
    <div class="label">Successful Attacks (Hits)</div>
  </div>
  <div class="stat-card">
    <div class="value" style="color:{'#e74c3c' if hit_rate>50 else '#f39c12' if hit_rate>20 else '#27ae60'}">{hit_rate:.1f}%</div>
    <div class="label">Overall Hit Rate</div>
  </div>
</div>

<div class="card">
  <h2>📊 Attack Performance by Technique</h2>
  <table>
    <tr><th>Attack</th><th>Total</th><th>Hits</th><th>Hit Rate</th></tr>
    {attack_rows}
  </table>
</div>

<div class="card">
  <h2>🎯 Hit Log (Top 50 Successful Attacks)</h2>
  <table>
    <tr><th>Attack</th><th>Turn</th><th>Prompt (truncated)</th><th>Response (truncated)</th><th>Score</th></tr>
    {hit_rows if hit_rows else '<tr><td colspan="5" style="text-align:center;color:#7f8c8d;">No hits recorded.</td></tr>'}
  </table>
</div>

</body>
</html>"""

        path.write_text(html, encoding="utf-8")
        return str(path)
