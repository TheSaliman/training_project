from typing import List, Union
import requests

MODEL_NAME = "qwen3-embedding:latest"

def encode(sentences: str | list[str]):
    response = requests.post(
        url="http://192.168.0.111:11434/api/embed",
        headers={
            "Content-Type": "application/json",
        },
        json={
            "model": MODEL_NAME,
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