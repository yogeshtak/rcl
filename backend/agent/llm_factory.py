"""LLM factory — returns AzureChatOpenAI per role.

Reasoning models (o3, o4-mini, o1, o1-mini) have a different temperature contract:
  - They only accept temperature=1 (their internal sampling is handled differently).
  - We detect them by deployment name prefix and strip the temperature kwarg.
"""
from __future__ import annotations

from langchain_openai import AzureChatOpenAI

from agent.config import settings

_REASONING_PREFIXES = ("o1", "o3", "o4")


def _is_reasoning_model(deployment: str) -> bool:
    return deployment.lower().startswith(_REASONING_PREFIXES)


def _make(deployment: str, temperature: float) -> AzureChatOpenAI | None:
    if not settings.is_azure_configured():
        return None

    kwargs: dict = {
        "azure_deployment": deployment,
        "azure_endpoint": settings.azure_openai_endpoint,
        "api_key": settings.azure_openai_api_key,
        "api_version": settings.azure_openai_api_version,
    }

    if _is_reasoning_model(deployment):
        # o-series models: temperature must be 1 (the API enforces this).
        # max_completion_tokens replaces max_tokens for these models.
        kwargs["temperature"] = 1
        kwargs["max_completion_tokens"] = 16000
    else:
        kwargs["temperature"] = temperature

    return AzureChatOpenAI(**kwargs)


def get_router_llm() -> AzureChatOpenAI | None:
    return _make(settings.router_model_deployment, settings.router_temperature)


def get_clarifier_llm() -> AzureChatOpenAI | None:
    return _make(settings.clarifier_model_deployment, settings.clarifier_temperature)


def get_domain_agent_llm() -> AzureChatOpenAI | None:
    return _make(settings.domain_agent_model_deployment, settings.domain_agent_temperature)


def get_synthesizer_llm() -> AzureChatOpenAI | None:
    return _make(settings.synthesizer_model_deployment, settings.synthesizer_temperature)


def get_memory_writer_llm() -> AzureChatOpenAI | None:
    return _make(settings.memory_writer_model_deployment, settings.memory_writer_temperature)
