"""Metrics for whether retrieval returns hand-labeled evidence."""

from __future__ import annotations

from statistics import mean


def evaluate_retrieval(service, questions: list[dict], top_k: int = 5) -> dict:
    """Calculate document Recall@k and MRR for questions with gold documents."""
    scored: list[dict] = []
    for question in questions:
        gold = question.get("gold_document_id")
        if not gold:
            continue
        matches = service.retrieve(question["question"], count=top_k)
        retrieved_ids = [match["metadata"]["document_id"] for match in matches]
        rank = next((index + 1 for index, document_id in enumerate(retrieved_ids) if document_id == gold), None)
        gold_pages = {int(page) for page in question.get("gold_pages", [])}
        retrieved_pages = {
            int(match["metadata"]["page_start"])
            for match in matches
            if match["metadata"].get("document_id") == gold and match["metadata"].get("page_start") not in (None, "")
        }
        scored.append(
            {
                "id": question["id"],
                "question": question["question"],
                "gold_document_id": gold,
                "retrieved_document_ids": retrieved_ids,
                "hit_at_k": rank is not None,
                "reciprocal_rank": 1 / rank if rank else 0.0,
                "gold_pages": sorted(gold_pages),
                "retrieved_gold_pages": sorted(retrieved_pages),
                "page_hit": bool(gold_pages.intersection(retrieved_pages)) if gold_pages else None,
            }
        )

    page_rows = [row for row in scored if row["page_hit"] is not None]
    return {
        "questions_scored": len(scored),
        "recall_at_k": mean([row["hit_at_k"] for row in scored]) if scored else None,
        "mrr": mean([row["reciprocal_rank"] for row in scored]) if scored else None,
        "gold_page_hit_at_k": mean([row["page_hit"] for row in page_rows]) if page_rows else None,
        "details": scored,
    }
