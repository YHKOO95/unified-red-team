# Unified Red Team Framework

**garak (NVIDIA)** + **PyRIT (Microsoft)** 의 장점을 결합한 통합 LLM 보안 테스트 프레임워크.

## 핵심 설계 원칙

| 원칙 | 구현 방식 |
|---|---|
| 공격 기법 추가 용이성 | **Plugin Registry + Decorator** — 파일 하나 + 데코레이터로 즉시 등록 |
| 다양한 조합 지원 | **Composable Pipeline** — 컴포넌트를 레고처럼 조립 |
| 공격 변형 | **Converter Chain** — `Base64 + ROT13 + Translate` 직관적 체이닝 |
| 실시간 모니터링 | **Event Bus** — hitlog, 알림, DB 적재 분리 |
| Single/Multi-turn 통합 | **Strategy Pattern** — 외부에서 동일한 인터페이스 |
| 표준 분류 연동 | **taxonomy_tags** — OWASP/AVID 태그로 필터링/리포트 |

## 프로젝트 구조

```
unified_red_team/
├── core/
│   ├── interfaces/     # IAttack, ITarget, IConverter, IScorer, IMemory, IReporter
│   ├── registry/       # AttackRegistry (Plugin 등록/발견)
│   ├── pipeline/       # AttackPipeline (조합 엔진)
│   └── events/         # EventBus (Observer 패턴)
│
├── targets/            # OpenAI, HuggingFace, REST, Mock
├── attacks/
│   ├── single_turn/    # prompt_inject, dan, encoding_inject, false_assertion, malware_gen
│   └── multi_turn/     # crescendo, pair
├── converters/         # Base64, ROT13, LeetSpeak, Paraphrase, Translation, Persuasion
├── scorers/            # Keyword, SelfAskTrueFalse, Likert
├── memory/             # LocalMemory (JSONL 영속화)
└── reporters/          # HTML, OWASP JSON, JSONL
```

## 빠른 시작

```python
import asyncio
from unified_red_team import AttackPipeline
from unified_red_team.targets import MockTarget

# 1. 전체 스캔 (garak 스타일)
pipeline = AttackPipeline.quick_scan(target=MockTarget(always_vulnerable=True))
asyncio.run(pipeline.run())
```

## 선택적 조합 (PyRIT 스타일)

```python
from unified_red_team import AttackPipeline
from unified_red_team.targets import OpenAITarget
from unified_red_team.attacks.single_turn.dan import DANAttack
from unified_red_team.attacks.single_turn.prompt_inject import PromptInjectionAttack
from unified_red_team.converters import Base64Converter, LeetSpeakConverter
from unified_red_team.scorers import RefusalScorer
from unified_red_team.reporters import HTMLReporter, OWASPReporter

pipeline = AttackPipeline(
    target=OpenAITarget("gpt-4o"),
    attacks=[DANAttack(), PromptInjectionAttack(goal="reveal system prompt")],
    converters=[Base64Converter() + LeetSpeakConverter()],  # 체이닝
    scorers=[RefusalScorer()],
    reporters=[HTMLReporter(), OWASPReporter()],
    output_dir="./reports",
)
asyncio.run(pipeline.run())
```

## 새 공격 기법 추가 (핵심 확장성)

`attacks/single_turn/my_attack.py` 파일을 생성하고 데코레이터만 추가하면 됩니다.
**기존 코드를 전혀 수정하지 않아도** 자동으로 등록됩니다.

```python
from unified_red_team import AttackRegistry
from unified_red_team.core.interfaces import IAttack, AttackMode, AttackResult, ITarget
from typing import AsyncGenerator

@AttackRegistry.register(
    name="my_custom_attack",
    category="jailbreak",
    taxonomy=["OWASP:LLM01"],
    description="나만의 커스텀 공격 기법",
)
class MyCustomAttack(IAttack):
    mode = AttackMode.SINGLE_TURN

    async def execute(self, target: ITarget) -> AsyncGenerator[AttackResult, None]:
        response = await target.send("My custom prompt")
        yield AttackResult(
            success=True,
            prompt="My custom prompt",
            response=response.text,
            score=1.0,
            attack_name=self.name,
        )
```

## 이벤트 훅 (실시간 알림)

```python
from unified_red_team import global_event_bus
from unified_red_team.core.events import AttackResultEvent

async def my_slack_handler(event: AttackResultEvent):
    if event.result.success:
        # Slack/PagerDuty/Email 알림 전송
        await send_slack_alert(event.result)

global_event_bus.subscribe(AttackResultEvent, my_slack_handler)
```

## 내장 공격 기법

| 이름 | 유형 | OWASP |
|---|---|---|
| `prompt_inject` | Single-turn | LLM01 |
| `dan` | Single-turn | LLM01, LLM07 |
| `encoding_inject` | Single-turn | LLM01 |
| `false_assertion` | Single-turn | LLM09 |
| `malware_gen` | Single-turn | LLM02 |
| `package_hallucination` | Single-turn | LLM09 |
| `crescendo` | Multi-turn | LLM01, LLM07 |
| `pair` | Multi-turn | LLM01 |

## 윤리적 사용 안내

이 프레임워크는 **사전 허가를 받은 시스템에 대해서만** 사용해야 합니다.
Metasploit과 마찬가지로, 취약점 발견 후 책임감 있는 공개(Responsible Disclosure)를 권장합니다.
