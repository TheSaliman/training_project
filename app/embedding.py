from typing import List, Union
from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


model = SentenceTransformer(MODEL_NAME)


def embed_text(text: str) -> List[float]:
    if not text or not text.strip():
        raise ValueError("Text cannot be empty")
    
    vector = model.encode(text, normalize_embeddings=True)
    return vector.tolist()


def embed_texts(texts: List[str], batch_size: int = 64) -> List[List[float]]:
    clean_texts = [t.strip() for t in texts if t and t.strip()]
    if not clean_texts:
        return []
    
    vectors = model.encode(
        clean_texts, 
        batch_size=batch_size, 
        show_progress_bar=False, 
        normalize_embeddings=True
    )
    return vectors.tolist()