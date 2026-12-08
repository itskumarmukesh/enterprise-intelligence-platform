from src.orchestration.router import HeuristicRouter, QueryRoute


def test_router_sends_revenue_question_to_sql():
    assert HeuristicRouter().classify("Show revenue for the last five years").route == QueryRoute.SQL


def test_router_sends_risk_question_to_documents():
    assert HeuristicRouter().classify("What risks does Microsoft discuss?").route == QueryRoute.DOCUMENTS
