"""Small, inspectable router baseline.

An LLM router can be added later, but this rule-based version gives us a
measurable baseline and makes routing failures easy to understand.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class QueryRoute(StrEnum):
    DOCUMENTS = "documents"
    SQL = "sql"
    HYBRID = "hybrid"
    RESEARCH = "research"
    CLARIFY = "clarify"


NUMERIC_TERMS = {
    "revenue",
    "sales",
    "net income",
    "profit",
    "operating income",
    "r&d",
    "research and development",
    "cash",
    "assets",
    "operating cash flow",
    "how much",
    "trend",
    "chart",
}
DOCUMENT_TERMS = {"risk", "risks", "strategy", "discuss", "mentioned", "explain", "management", "competition"}
RESEARCH_TERMS = {"compare", "across", "versus", "over time", "changed between"}


@dataclass(frozen=True)
class RoutingDecision:
    route: QueryRoute
    reason: str


class HeuristicRouter:
    def classify(self, question: str) -> RoutingDecision:
        lowered = question.lower().strip()
        if len(lowered.split()) < 3:
            return RoutingDecision(QueryRoute.CLARIFY, "The question is too short to choose a reliable source.")

        has_numeric = any(term in lowered for term in NUMERIC_TERMS)
        has_document = any(term in lowered for term in DOCUMENT_TERMS)
        has_research = any(term in lowered for term in RESEARCH_TERMS)

        if has_research and has_numeric and has_document:
            return RoutingDecision(QueryRoute.RESEARCH, "The question compares several evidence needs.")
        if has_numeric and (has_document or "why" in lowered):
            return RoutingDecision(QueryRoute.HYBRID, "The question needs a number and document-based explanation.")
        if has_numeric:
            return RoutingDecision(QueryRoute.SQL, "The question asks for a supported financial metric or trend.")
        if has_research:
            return RoutingDecision(QueryRoute.RESEARCH, "The question needs comparison across sources.")
        return RoutingDecision(QueryRoute.DOCUMENTS, "The question is best answered from company documents.")
