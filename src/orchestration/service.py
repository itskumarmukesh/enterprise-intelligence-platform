"""One service that coordinates routing, retrieval, SQL and citations."""

from __future__ import annotations

import json
from pathlib import Path

from src.config import SETTINGS, Settings
from src.ingestion.manifest import sha256_file
from src.orchestration.document_answer import make_grounded_document_answer
from src.orchestration.research_agent import make_research_plan
from src.orchestration.router import HeuristicRouter, QueryRoute
from src.orchestration.sql_answer import make_sql_answer
from src.retrieval.embeddings import SentenceTransformerEmbedder
from src.retrieval.vector_store import ChromaChunkStore
from src.schemas import Answer
from src.structured_data.database import execute_select
from src.structured_data.sql_generator import generate_baseline_sql, validate_sql


class EnterpriseIntelligenceService:
    """A small orchestration layer that stays usable before an LLM is configured."""

    def __init__(self, settings: Settings = SETTINGS, use_reranker: bool = False) -> None:
        self.settings = settings
        self.router = HeuristicRouter()
        self.use_reranker = use_reranker
        self.embedder: SentenceTransformerEmbedder | None = None
        self.store: ChromaChunkStore | None = None

    def _retrieval_ready(self) -> bool:
        """Confirm that the index was built from the current chunk file.

        Checking only for the vector-store folder is not enough: the folder is
        created early in the project and can contain an index for stale chunks.
        """
        chunks_path = self.settings.chunks_dir / "chunks.jsonl"
        state_path = self.settings.vector_store_dir / "index_state.json"
        if not chunks_path.exists() or not state_path.exists():
            return False
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
            return (
                state.get("chunks_count", 0) > 0
                and state.get("chunks_sha256") == sha256_file(chunks_path)
                and state.get("embedding_model") == self.settings.embedding_model
                and state.get("collection_name") == self.settings.collection_name
            )
        except (OSError, ValueError):
            return False

    def _get_retrieval_components(self) -> tuple[SentenceTransformerEmbedder, ChromaChunkStore]:
        if self.embedder is None:
            self.embedder = SentenceTransformerEmbedder(self.settings.embedding_model)
        if self.store is None:
            self.store = ChromaChunkStore(self.settings.vector_store_dir, self.settings.collection_name)
        return self.embedder, self.store

    def retrieve(self, question: str, count: int = 5) -> list[dict]:
        if not self._retrieval_ready():
            raise RuntimeError("The document index is missing or stale. Run `python -m src.cli index` after chunking the current documents.")
        embedder, store = self._get_retrieval_components()
        matches = store.query(embedder.embed_query(question), n_results=20 if self.use_reranker else count)
        if self.use_reranker and matches:
            from src.retrieval.reranker import CrossEncoderReranker

            matches = CrossEncoderReranker(self.settings.reranker_model).rerank(question, matches, top_k=count)
        return matches[:count]

    def _sql(self, question: str, route: str) -> Answer:
        sql = generate_baseline_sql(question)
        if sql is None:
            return Answer(
                text="I could not map that question to a supported financial metric. Try revenue, net income, cash, assets, operating income, R&D, or operating cash flow.",
                route=route,
            )
        validated_sql = validate_sql(sql)
        if not Path(self.settings.database_path).exists():
            return Answer(
                text="The financial database has not been built yet. Run the SEC ingestion and database build step first.",
                route=route,
                debug={"sql": validated_sql},
            )
        return make_sql_answer(question, validated_sql, execute_select(self.settings.database_path, validated_sql), route=route)

    def ask(self, question: str) -> Answer:
        decision = self.router.classify(question)
        route = str(decision.route)

        if decision.route == QueryRoute.CLARIFY:
            return Answer(text="Please ask a fuller question, for example: 'Show revenue for the last five fiscal years.'", route=route)
        if decision.route == QueryRoute.SQL:
            answer = self._sql(question, route)
        elif decision.route == QueryRoute.DOCUMENTS:
            if not self._retrieval_ready():
                answer = Answer(
                    text="The document index has not been built from the current corpus. Complete chunking, then run `python -m src.cli index` before asking document questions.",
                    route=route,
                )
            else:
                answer = make_grounded_document_answer(question, self.retrieve(question), route=route)
        elif decision.route == QueryRoute.HYBRID:
            numeric = self._sql(question, route)
            if not self._retrieval_ready():
                answer = Answer(
                    text=numeric.text + "\n\nDocument evidence is unavailable until you build an index from the current corpus.",
                    route=route,
                    citations=numeric.citations,
                    table=numeric.table,
                    chart=numeric.chart,
                    debug=numeric.debug,
                )
            else:
                evidence = self.retrieve(question)
                narrative = make_grounded_document_answer(question, evidence, route=route)
                answer = Answer(
                    text=numeric.text + "\n\n" + narrative.text,
                    route=route,
                    citations=numeric.citations + narrative.citations,
                    table=numeric.table,
                    chart=numeric.chart,
                    debug={**numeric.debug, **narrative.debug},
                )
        else:
            if not self._retrieval_ready():
                answer = Answer(
                    text="The research route needs a current document index. Complete ingestion, chunking, and indexing first.",
                    route=route,
                )
            else:
                evidence = self.retrieve(question)
                draft = make_grounded_document_answer(question, evidence, route=route)
                draft.text = "This question needs a multi-step research pass.\n\nPlan:\n- " + "\n- ".join(make_research_plan(question)) + "\n\n" + draft.text
                if generate_baseline_sql(question):
                    numeric = self._sql(question, route)
                    draft.text += "\n\n" + numeric.text
                    draft.citations += numeric.citations
                    draft.table = numeric.table
                    draft.chart = numeric.chart
                    draft.debug.update(numeric.debug)
                answer = draft

        answer.debug["routing_reason"] = decision.reason
        return answer
