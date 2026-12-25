from functools import lru_cache

MODEL_NAME = "BAAI/bge-small-en-v1.5"
DIMENSIONS = 384


@lru_cache(maxsize=1)
def _model():
    from fastembed import TextEmbedding

    return TextEmbedding(model_name=MODEL_NAME, cache_dir="data/models")


def embed(texts: list) -> list:
    """Return one 384-number vector per text."""
    return [vector.tolist() for vector in _model().embed(texts)]
