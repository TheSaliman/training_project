from typing import List, Union
import requests

from dotenv import load_dotenv
import os

load_dotenv()

EMBEDDER_URL = os.getenv("EMBEDDER_URL")
EMBEDDER_MODEL = os.getenv("EMBEDDER_MODEL")

def encode(sentences: str | list[str]):
    response = requests.post(
        url=EMBEDDER_URL,
        headers={
            "Content-Type": "application/json",
        },
        json={
            "model": EMBEDDER_MODEL,
            "input": sentences
        }
    )
    return response.json()['embeddings']

def embed_query(query: str) -> List[float]:
    vector = encode(query)[0]
    return vector


def embed_passages(texts: List[str]) -> List[List[float]]:
    vectors = encode(texts)
    return vectors