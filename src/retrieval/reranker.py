"""Optional second-stage relevance ranking."""

from __future__ import annotations


class CrossEncoderReranker:
    """Rerank a small candidate set after fast vector retrieval.

    Vector search answers 'which chunks are broadly similar?'; a cross-encoder
    reads the query and chunk together to answer 'which is most relevant?'.
    """

    def __init__(self, model_name: str) -> None:
        try:
            from sentence_transformers import CrossEncoder
        except ImportError as error:
            raise RuntimeError("Reranking requires sentence-transformers.") from error
        self.model = CrossEncoder(model_name)

    def rerank(self, query: str, candidates: list[dict], top_k: int = 5) -> list[dict]:
        if not candidates:
            return []
        scores = self.model.predict([(query, candidate["text"]) for candidate in candidates])
        enriched = [dict(candidate, reranker_score=float(score)) for candidate, score in zip(candidates, scores)]
        return sorted(enriched, key=lambda item: item["reranker_score"], reverse=True)[:top_k]
