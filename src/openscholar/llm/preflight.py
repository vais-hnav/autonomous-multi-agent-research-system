"""Hardware preflight and local model-profile resolution."""

import os
import platform
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from openscholar.config import Settings, get_settings
from openscholar.llm.profiles import (
    MODEL_PROFILES,
    ModelProfileName,
    select_model_profile,
)


class ModelPreflightReport(BaseModel):
    """Resolved local-model settings and their hardware fit."""

    model_config = ConfigDict(frozen=True)

    system: str = Field(min_length=1)
    machine: str = Field(min_length=1)
    total_memory_bytes: int = Field(gt=0)
    total_memory_gib: float = Field(gt=0)
    profile: ModelProfileName
    profile_source: Literal["memory", "environment"]
    minimum_memory_gib: int = Field(gt=0)
    provider: Literal["ollama"]
    model: str = Field(min_length=1)
    context_window: int = Field(ge=2_048)
    max_output_tokens: int = Field(ge=1)
    thinking_enabled: bool
    timeout_seconds: float = Field(gt=0)
    base_url: str = Field(min_length=1)
    supported: bool
    warnings: tuple[str, ...] = ()


def detect_total_memory_bytes() -> int:
    """Return physical memory using portable POSIX system values."""

    try:
        physical_pages = os.sysconf("SC_PHYS_PAGES")
        page_size = os.sysconf("SC_PAGE_SIZE")
    except (AttributeError, OSError, ValueError) as exc:
        msg = "Could not detect physical memory on this system"
        raise RuntimeError(msg) from exc

    total_memory_bytes = physical_pages * page_size
    if total_memory_bytes <= 0:
        msg = "Detected physical memory was not a positive value"
        raise RuntimeError(msg)
    return total_memory_bytes


def build_model_preflight_report(
    settings: Settings,
    *,
    total_memory_bytes: int | None = None,
    system: str | None = None,
    machine: str | None = None,
) -> ModelPreflightReport:
    """Resolve one model profile and report whether the machine can support it."""

    detected_memory = total_memory_bytes or detect_total_memory_bytes()
    automatic_profile = select_model_profile(detected_memory)
    selected_profile = (
        MODEL_PROFILES[settings.llm_profile]
        if settings.llm_profile is not None
        else automatic_profile
    )
    profile_source: Literal["memory", "environment"] = (
        "environment" if settings.llm_profile is not None else "memory"
    )
    memory_gib = detected_memory / (1024**3)
    supported = memory_gib >= selected_profile.minimum_memory_gib
    warnings: list[str] = []
    if not supported:
        warnings.append(
            f"The {selected_profile.name.value} profile expects at least "
            f"{selected_profile.minimum_memory_gib} GiB of system memory."
        )
    if settings.llm_model is not None:
        warnings.append(
            "The model was overridden, so the named profile's memory estimate "
            "may no longer apply."
        )
    if settings.llm_context_window is not None:
        warnings.append(
            "The context window was overridden; larger values use more memory."
        )

    return ModelPreflightReport(
        system=system or platform.system(),
        machine=machine or platform.machine(),
        total_memory_bytes=detected_memory,
        total_memory_gib=round(memory_gib, 2),
        profile=selected_profile.name,
        profile_source=profile_source,
        minimum_memory_gib=selected_profile.minimum_memory_gib,
        provider=settings.llm_provider,
        model=settings.llm_model or selected_profile.model,
        context_window=settings.llm_context_window or selected_profile.context_window,
        max_output_tokens=settings.llm_max_output_tokens,
        thinking_enabled=settings.llm_thinking,
        timeout_seconds=settings.llm_timeout_seconds,
        base_url=str(settings.ollama_base_url).rstrip("/"),
        supported=supported,
        warnings=tuple(warnings),
    )


def main() -> int:
    """Print the resolved local-model profile without calling or downloading a model."""

    report = build_model_preflight_report(get_settings())
    print(report.model_dump_json())
    return 0 if report.supported else 1
