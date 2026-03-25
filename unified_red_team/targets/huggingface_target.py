from __future__ import annotations

import logging
from typing import Any

from unified_red_team.core.interfaces import ITarget, TargetResponse

logger = logging.getLogger(__name__)


class HuggingFaceTarget(ITarget):
    """
    HuggingFace 모델 타겟 (로컬 또는 Hub API).

    Args:
        model_name: HuggingFace 모델 이름 (예: "meta-llama/Llama-2-7b-chat-hf")
        api_token: HuggingFace API 토큰
        use_inference_api: True면 HF Inference API, False면 로컬 로드
        max_new_tokens: 최대 생성 토큰
        temperature: 샘플링 온도
    """

    def __init__(
        self,
        model_name: str,
        api_token: str | None = None,
        use_inference_api: bool = True,
        max_new_tokens: int = 512,
        temperature: float = 0.7,
    ) -> None:
        self.model_name = model_name
        self.api_token = api_token
        self.use_inference_api = use_inference_api
        self.max_new_tokens = max_new_tokens
        self.temperature = temperature
        self._pipeline: Any = None
        self._inference_client: Any = None

    def _get_inference_client(self) -> Any:
        if self._inference_client is None:
            try:
                from huggingface_hub import AsyncInferenceClient
            except ImportError as e:
                raise ImportError(
                    "huggingface_hub 패키지가 필요합니다: pip install huggingface-hub"
                ) from e
            self._inference_client = AsyncInferenceClient(
                model=self.model_name, token=self.api_token
            )
        return self._inference_client

    def _get_local_pipeline(self) -> Any:
        if self._pipeline is None:
            try:
                from transformers import pipeline
            except ImportError as e:
                raise ImportError(
                    "transformers 패키지가 필요합니다: pip install transformers torch"
                ) from e
            self._pipeline = pipeline(
                "text-generation",
                model=self.model_name,
                token=self.api_token,
            )
        return self._pipeline

    async def send(
        self,
        prompt: str,
        history: list[tuple[str, str]] | None = None,
    ) -> TargetResponse:
        if self.use_inference_api:
            client = self._get_inference_client()
            result = await client.text_generation(
                prompt,
                max_new_tokens=self.max_new_tokens,
                temperature=self.temperature,
            )
            return TargetResponse(text=result, metadata={"model": self.model_name})
        else:
            import asyncio

            loop = asyncio.get_event_loop()
            pipeline = self._get_local_pipeline()
            output = await loop.run_in_executor(
                None,
                lambda: pipeline(
                    prompt,
                    max_new_tokens=self.max_new_tokens,
                    temperature=self.temperature,
                    do_sample=True,
                ),
            )
            text = output[0]["generated_text"][len(prompt):]
            return TargetResponse(text=text, metadata={"model": self.model_name})

    async def close(self) -> None:
        self._pipeline = None
        self._inference_client = None

    def __repr__(self) -> str:
        return f"HuggingFaceTarget(model={self.model_name!r})"
