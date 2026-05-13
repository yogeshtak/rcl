import logging

from agent.config import settings

logger = logging.getLogger(__name__)

_langfuse = None


def setup_langfuse() -> None:
    global _langfuse
    if not settings.langfuse_enabled:
        return
    try:
        from langfuse import Langfuse  # type: ignore

        _langfuse = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
        )
        logger.info("Langfuse observability enabled (env=%s)", settings.langfuse_environment)
    except Exception as exc:
        logger.warning("Langfuse init failed — observability disabled: %s", exc)


def get_callbacks(thread_id: str, question: str) -> list:
    if not settings.langfuse_enabled or _langfuse is None:
        return []
    try:
        from langfuse.langchain import CallbackHandler  # type: ignore

        return [
            CallbackHandler(
                session_id=thread_id,
                tags=[settings.langfuse_environment],
                metadata={"question": question},
            )
        ]
    except Exception:
        return []
