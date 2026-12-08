"""Transparent planning for the later slow research route."""

from __future__ import annotations


def make_research_plan(question: str) -> list[str]:
    """Return inspectable sub-tasks instead of a hidden autonomous chain.

    The first project version keeps research inside the local corpus.  A future
    production version may add approved web domains and a human review gate.
    """
    return [
        "Identify the reports and fiscal periods named or implied by the question.",
        "Retrieve evidence for each part of the comparison.",
        "Query curated financial metrics if the question asks for a number or trend.",
        "Check that every conclusion has a source before composing the response.",
    ]
