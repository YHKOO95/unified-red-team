from __future__ import annotations

import importlib
import pkgutil
import logging
from typing import Type, TYPE_CHECKING

if TYPE_CHECKING:
    from unified_red_team.core.interfaces import IAttack

logger = logging.getLogger(__name__)


class AttackRegistry:
    """
    공격 기법을 자동으로 등록하고 조회하는 플러그인 레지스트리.

    사용법:
        @AttackRegistry.register(name="my_attack", category="injection", taxonomy=["OWASP:LLM01"])
        class MyAttack(IAttack):
            ...
    """

    _registry: dict[str, Type["IAttack"]] = {}

    @classmethod
    def register(
        cls,
        name: str,
        category: str,
        taxonomy: list[str] | None = None,
        description: str = "",
    ):
        """데코레이터: 공격 기법 클래스를 레지스트리에 등록."""
        if taxonomy is None:
            taxonomy = []

        def decorator(attack_cls: Type["IAttack"]) -> Type["IAttack"]:
            attack_cls._meta = {
                "name": name,
                "category": category,
                "taxonomy": taxonomy,
                "description": description,
            }
            cls._registry[name] = attack_cls
            logger.debug("Registered attack: %s (category=%s)", name, category)
            return attack_cls

        return decorator

    @classmethod
    def auto_discover(cls, package_name: str = "unified_red_team.attacks") -> None:
        """
        지정 패키지 내 모든 모듈을 탐색하여 @register 데코레이터가 붙은
        공격 기법을 자동으로 등록.
        """
        try:
            pkg = importlib.import_module(package_name)
            pkg_path = pkg.__path__  # type: ignore[attr-defined]
        except ImportError:
            logger.warning("Package not found: %s", package_name)
            return

        for finder, module_name, is_pkg in pkgutil.walk_packages(
            pkg_path, prefix=package_name + "."
        ):
            try:
                importlib.import_module(module_name)
            except Exception as e:
                logger.warning("Failed to import %s: %s", module_name, e)

        logger.info("Auto-discovered %d attack(s).", len(cls._registry))

    @classmethod
    def get(cls, name: str) -> Type["IAttack"]:
        """이름으로 공격 기법 클래스를 반환."""
        if name not in cls._registry:
            available = list(cls._registry.keys())
            raise KeyError(f"Attack '{name}' not found. Available: {available}")
        return cls._registry[name]

    @classmethod
    def get_by_taxonomy(cls, tag: str) -> list[Type["IAttack"]]:
        """taxonomy 태그로 공격 기법 목록을 반환."""
        return [
            attack_cls
            for attack_cls in cls._registry.values()
            if tag in attack_cls._meta.get("taxonomy", [])
        ]

    @classmethod
    def get_by_category(cls, category: str) -> list[Type["IAttack"]]:
        """카테고리로 공격 기법 목록을 반환."""
        return [
            attack_cls
            for attack_cls in cls._registry.values()
            if attack_cls._meta.get("category") == category
        ]

    @classmethod
    def list_all(cls) -> list[dict]:
        """등록된 모든 공격 기법의 메타데이터 목록을 반환."""
        return [
            {"name": name, **cls_._meta}
            for name, cls_ in cls._registry.items()
        ]

    @classmethod
    def clear(cls) -> None:
        """레지스트리 초기화 (테스트용)."""
        cls._registry.clear()
