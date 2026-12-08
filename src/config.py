"""Central paths and settings used across the project.

Keeping paths here means ingestion, retrieval, evaluation and the web app all
refer to the same folders. It also makes later deployment configuration easier.
"""

from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    raw_documents_dir: Path = PROJECT_ROOT / "data" / "raw" / "documents"
    raw_sec_dir: Path = PROJECT_ROOT / "data" / "raw" / "sec"
    parsed_dir: Path = PROJECT_ROOT / "data" / "processed" / "parsed_documents"
    chunks_dir: Path = PROJECT_ROOT / "data" / "processed" / "chunks"
    vector_store_dir: Path = PROJECT_ROOT / "data" / "vector_store"
    database_path: Path = PROJECT_ROOT / "database" / "investor_intelligence.db"
    evaluation_dir: Path = PROJECT_ROOT / "evaluation"
    reports_dir: Path = PROJECT_ROOT / "reports"
    logs_dir: Path = PROJECT_ROOT / "reports" / "logs"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    collection_name: str = "investor_chunks"

    def make_directories(self) -> None:
        """Create project-owned output folders; raw source files remain user supplied."""
        for path in (
            self.parsed_dir,
            self.chunks_dir,
            self.vector_store_dir,
            self.database_path.parent,
            self.reports_dir,
            self.logs_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)


SETTINGS = Settings()
