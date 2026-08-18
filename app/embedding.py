from typing import List, Union
from sentence_transformers import SentenceTransformer

MODEL_NAME = "intfloat/multilingual-e5-base"


model = SentenceTransformer(MODEL_NAME)


def embed_query(query: str) -> List[float]:
    """
    Embed a user search query.
    E5 requires the 'query: ' prefix.
    """
    clean_q = query.strip()
    if not clean_q:
        raise ValueError("Query cannot be empty")

    prefixed_query = f"query: {clean_q}"
    vector = model.encode(prefixed_query, normalize_embeddings=True)
    return vector.tolist()


def embed_passages(texts: List[str], batch_size: int = 32) -> List[List[float]]:
    """
    Embed book metadata strings in batch for storage.
    E5 requires the 'passage: ' prefix.
    """
    prefixed_texts = [
        f"passage: {t.strip()}" for t in texts if t and t.strip()
    ]
    if not prefixed_texts:
        return []

    vectors = model.encode(
        prefixed_texts,
        batch_size=batch_size,
        show_progress_bar=False,
        normalize_embeddings=True,
    )
    return vectors.tolist()