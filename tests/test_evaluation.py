from src.evaluation.retrieval_eval import evaluate_retrieval
from src.evaluation.router_eval import evaluate_router
from src.orchestration.router import HeuristicRouter


class FakeRetrievalService:
    def retrieve(self, *_args, **_kwargs):
        return [{"metadata": {"document_id": "annual_report"}}]


def test_retrieval_metrics_find_gold_document():
    result = evaluate_retrieval(
        FakeRetrievalService(),
        [{"id": "q1", "question": "What are risks?", "expected_route": "documents", "gold_document_id": "annual_report"}],
    )
    assert result["recall_at_k"] == 1
    assert result["mrr"] == 1


def test_router_evaluation_reports_accuracy():
    result = evaluate_router(
        HeuristicRouter(),
        [{"id": "q1", "question": "Show revenue for the last five years", "expected_route": "sql"}],
    )
    assert result["accuracy"] == 1
