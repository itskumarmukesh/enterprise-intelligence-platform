"""HTTP API for the user interface and future integrations."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.config import SETTINGS
from src.observability import RequestTimer, log_query, new_request_id
from src.orchestration.service import EnterpriseIntelligenceService


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


def create_app() -> FastAPI:
    app = FastAPI(title="Enterprise Intelligence Platform", version="0.1.0")
    service = EnterpriseIntelligenceService()

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.post("/ask")
    def ask(request: AskRequest) -> dict:
        request_id = new_request_id()
        try:
            with RequestTimer() as timer:
                result = service.ask(request.question).to_dict()
            result["request_id"] = request_id
            log_query(SETTINGS.logs_dir / "queries.jsonl", request_id, request.question, result, timer.elapsed_ms)
            return result
        except RuntimeError as error:
            log_query(
                SETTINGS.logs_dir / "queries.jsonl",
                request_id,
                request.question,
                {"route": None, "citations": [], "debug": {}},
                0,
                error=str(error),
            )
            raise HTTPException(status_code=503, detail=str(error)) from error

    return app


app = create_app()
