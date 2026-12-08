"""Persistent local Chroma storage for chunks and embeddings."""

from __future__ import annotations

from pathlib import Path
from typing import Any


class ChromaChunkStore:
    """A deliberately small Chroma wrapper so database details stay out of app code."""

    def __init__(self, directory: Path, collection_name: str) -> None:
        try:
            import chromadb
        except ImportError as error:
            raise RuntimeError("Vector search requires chromadb. Run: pip install -r requirements.txt") from error
        directory.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(directory))
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "Citation-ready investor-document chunks"},
        )

    @staticmethod
    def _metadata(chunk: dict) -> dict[str, str | int | float | bool]:
        """Chroma metadata accepts scalar values, so absent fields become empty strings."""
        fields = (
            "document_id",
            "source_file",
            "source_url",
            "page_start",
            "page_end",
            "section_title",
            "content_type",
            "extraction_method",
            "sheet_name",
            "row_start",
            "row_end",
        )
        return {field: ("" if chunk.get(field) is None else chunk[field]) for field in fields}

    def replace_all(self, chunks: list[dict], embeddings: list[list[float]]) -> None:
        """Replace the collection so an index always matches one version of chunks.jsonl."""
        if len(chunks) != len(embeddings):
            raise ValueError("Every chunk needs exactly one embedding.")
        existing = self.collection.get(include=[])
        if existing["ids"]:
            self.collection.delete(ids=existing["ids"])
        # Annual reports can produce more records than Chroma accepts in one
        # insertion. Small batches also make progress easier to inspect.
        for start in range(0, len(chunks), 500):
            batch = chunks[start : start + 500]
            self.collection.add(
                ids=[chunk["chunk_id"] for chunk in batch],
                documents=[chunk["text"] for chunk in batch],
                metadatas=[self._metadata(chunk) for chunk in batch],
                embeddings=embeddings[start : start + 500],
            )

    def query(self, query_embedding: list[float], n_results: int = 5) -> list[dict[str, Any]]:
        if self.collection.count() == 0:
            return []
        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(n_results, self.collection.count()),
            include=["documents", "metadatas", "distances"],
        )
        matches: list[dict[str, Any]] = []
        for chunk_id, text, metadata, distance in zip(
            result["ids"][0], result["documents"][0], result["metadatas"][0], result["distances"][0]
        ):
            matches.append({"chunk_id": chunk_id, "text": text, "metadata": metadata, "distance": distance})
        return matches
