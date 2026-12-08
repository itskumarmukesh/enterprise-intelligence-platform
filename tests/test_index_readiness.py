import json

from src.config import Settings
from src.ingestion.manifest import sha256_file
from src.orchestration.service import EnterpriseIntelligenceService


def test_retrieval_requires_an_index_created_from_current_chunks(tmp_path):
    settings = Settings(
        chunks_dir=tmp_path / "chunks",
        vector_store_dir=tmp_path / "vector_store",
        database_path=tmp_path / "database" / "metrics.db",
    )
    service = EnterpriseIntelligenceService(settings=settings)
    assert not service._retrieval_ready()

    settings.chunks_dir.mkdir()
    chunks_path = settings.chunks_dir / "chunks.jsonl"
    chunks_path.write_text('{"chunk_id": "one"}\n', encoding="utf-8")
    settings.vector_store_dir.mkdir()
    (settings.vector_store_dir / "index_state.json").write_text(
        json.dumps({"chunks_count": 1, "chunks_sha256": sha256_file(chunks_path), "embedding_model": settings.embedding_model, "collection_name": settings.collection_name}),
        encoding="utf-8",
    )
    assert service._retrieval_ready()

    chunks_path.write_text('{"chunk_id": "changed"}\n', encoding="utf-8")
    assert not service._retrieval_ready()
