from src.orchestration.document_answer import make_extractive_document_answer


def test_extractive_answer_cites_the_sentence_source():
    matches = [
        {"chunk_id": "one", "text": "General company information with enough words to count as a sentence.", "metadata": {"document_id": "first", "source_url": "https://example.com/first"}},
        {"chunk_id": "two", "text": "Cloud risks include service outages and infrastructure failures for customers.", "metadata": {"document_id": "second", "source_url": "https://example.com/second"}},
    ]
    answer = make_extractive_document_answer("What are cloud risks?", matches)
    assert "[Source 2]" in answer.text
    assert answer.citations[1].document_id == "second"
