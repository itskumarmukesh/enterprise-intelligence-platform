"""Evidence-first document answers and prompts for a later LLM provider."""

from __future__ import annotations

import re

import requests

from src.orchestration.llm_provider import OpenAICompatibleChatClient
from src.retrieval.citations import citation_from_match
from src.retrieval.citation_validator import has_valid_source_markers
from src.schemas import Answer


def build_grounded_prompt(question: str, matches: list[dict]) -> str:
    """Make the evidence boundary explicit for any later hosted or local LLM.

    The language model receives only retrieved evidence and is told to abstain
    when that evidence is insufficient.  This prompt is data, not hidden logic:
    it should be versioned and evaluated like any other project component.
    """
    evidence = "\n\n".join(
        f"[Source {index}: {citation_from_match(match).label}]\n{match['text']}"
        for index, match in enumerate(matches, start=1)
    )
    return f"""Answer the question using only the evidence below.
If the evidence does not support an answer, say that clearly.
Place [Source N] after each factual claim. Do not invent a source.

Question: {question}

Evidence:
{evidence}
"""


def _best_sentences(question: str, matches: list[dict], count: int = 2) -> list[tuple[int, str]]:
    """Readable fallback used before an answer-generation model is configured."""
    keywords = {token for token in re.findall(r"[a-zA-Z]{3,}", question.lower())}
    scored: list[tuple[int, int, str]] = []
    for source_number, match in enumerate(matches, start=1):
        sentences = re.split(r"(?<=[.!?])\s+", match["text"].replace("\n", " "))
        for sentence in sentences:
            cleaned = sentence.strip()
            if len(cleaned) < 40:
                continue
            score = len(keywords.intersection(set(re.findall(r"[a-zA-Z]{3,}", cleaned.lower()))))
            scored.append((score, source_number, cleaned))
    return [(source_number, sentence) for _, source_number, sentence in sorted(scored, reverse=True)[:count]]


def make_extractive_document_answer(question: str, matches: list[dict], route: str = "documents") -> Answer:
    """Return evidence excerpts before an LLM is connected.

    This is intentionally conservative.  It proves retrieval and citations work
    without misleading the user into believing a generative model was used.
    """
    if not matches:
        return Answer(
            text="I could not find enough evidence in the current corpus to answer that question.",
            route=route,
        )
    sentences = _best_sentences(question, matches)
    text = (
        "Relevant excerpts: " + " ".join(f"{sentence} [Source {source_number}]" for source_number, sentence in sentences)
        if sentences else "Relevant evidence was retrieved; inspect the cited sources."
    )
    citations = [citation_from_match(match) for match in matches]
    return Answer(text=text, route=route, citations=citations, debug={"retrieved_chunk_ids": [m["chunk_id"] for m in matches]})


def make_grounded_document_answer(question: str, matches: list[dict], route: str = "documents") -> Answer:
    """Use a configured model for synthesis, otherwise return honest excerpts.

    Retrieval and citations remain the same in either mode. The model turns
    selected evidence into readable prose; it never accesses raw files or SQL.
    """
    client = OpenAICompatibleChatClient.from_environment()
    if client is None or not matches:
        return make_extractive_document_answer(question, matches, route=route)
    try:
        text = client.complete(build_grounded_prompt(question, matches))
    except requests.RequestException as error:
        fallback = make_extractive_document_answer(question, matches, route=route)
        fallback.debug["llm_error"] = str(error)
        return fallback
    if not has_valid_source_markers(text, len(matches)):
        fallback = make_extractive_document_answer(question, matches, route=route)
        fallback.debug["llm_error"] = "The generated answer did not contain valid evidence markers."
        return fallback
    return Answer(
        text=text,
        route=route,
        citations=[citation_from_match(match) for match in matches],
        debug={"retrieved_chunk_ids": [match["chunk_id"] for match in matches], "answer_mode": "llm_grounded"},
    )
