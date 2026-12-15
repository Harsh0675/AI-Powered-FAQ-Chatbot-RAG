"""Turn text into vectors for meaning-based search.

Two sources, both optional: a paid embeddings API, or a small multilingual model that
runs on this computer. Without either, search falls back to keywords.
"""
import logging
from functools import lru_cache

from . import llm

log = logging.getLogger("faq")


@lru_cache(maxsize=2)
def _local_model(name: str):
    """Load the on-computer model once. Returns None when it isn't installed or can't be downloaded."""
    try:
        from fastembed import TextEmbedding

        model = TextEmbedding(name)
    except Exception as error:
        log.warning("Local embedding model unavailable (%s); using keyword search", type(error).__name__)
        return None
    return lambda texts: [vector.tolist() for vector in model.embed(texts)]


def uses_api(settings) -> bool:
    return bool(settings.llm_api_key and settings.embedding_model)


def embed(settings, texts: list[str]) -> list | None:
    if not texts:
        return None
    if uses_api(settings):
        return llm.embed(settings, texts)
    model = _local_model(settings.local_embedding_model) if settings.local_embedding_model else None
    return model(texts) if model else None
