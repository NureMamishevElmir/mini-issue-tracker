"""Читання налаштувань FR-08 зі змінних середовища під час запуску застосунку."""
import os
from collections.abc import Mapping

from app.triage.service import TriageService

ENV_PROVIDER = "TRIAGE_PROVIDER"
ENV_ALGORITHM = "TRIAGE_ALGORITHM"


def build_service_from_env(env: Mapping[str, str] | None = None) -> TriageService:
    """TRIAGE_PROVIDER: disabled (типово), mock або llm; TRIAGE_ALGORITHM: base (типово).

    Двійник MockLLM і реальна модель потребують об'єкта провайдера, тому зі змінних
    середовища створюється лише режим disabled; решту передають у create_app явно.
    """
    env = os.environ if env is None else env
    mode = env.get(ENV_PROVIDER) or "disabled"
    algorithm = env.get(ENV_ALGORITHM) or "base"
    if mode != "disabled":
        raise ValueError(
            f"{ENV_PROVIDER}={mode}: об'єкт провайдера передають у create_app(triage_service=...)"
        )
    return TriageService(mode="disabled", algorithm=algorithm)
