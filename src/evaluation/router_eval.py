"""Evaluate route selection separately from retrieval and answer quality."""

from __future__ import annotations


def evaluate_router(router, questions: list[dict]) -> dict:
    details: list[dict] = []
    for question in questions:
        decision = router.classify(question["question"])
        expected = question["expected_route"]
        predicted = str(decision.route)
        details.append(
            {
                "id": question["id"],
                "question": question["question"],
                "expected": expected,
                "predicted": predicted,
                "correct": predicted == expected,
                "reason": decision.reason,
            }
        )
    accuracy = sum(row["correct"] for row in details) / len(details) if details else None
    return {"questions_scored": len(details), "accuracy": accuracy, "details": details}
