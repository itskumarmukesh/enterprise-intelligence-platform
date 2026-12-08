"""Local embedding model wrapper.

Embeddings transform text into number vectors.  Similar meanings produce nearby
vectors, allowing retrieval to find evidence even when wording differs.
"""

from __future__ import annotations

from collections.abc import Sequence


class SentenceTransformerEmbedder:
    def __init__(self, model_name: str) -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as error:
            raise RuntimeError(
                "Local embeddings require sentence-transformers. Run: pip install -r requirements.txt"
            ) from error
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        vectors = self.model.encode(list(texts), normalize_embeddings=True, show_progress_bar=True)
        return vectors.tolist()

    def embed_query(self, query: str) -> list[float]:
        return self.model.encode(query, normalize_embeddings=True).tolist()
