from src.retrieval.citation_validator import has_valid_source_markers


def test_accepts_valid_source_markers():
    assert has_valid_source_markers("Revenue rose. [Source 1]", evidence_count=2)


def test_rejects_invented_source_markers():
    assert not has_valid_source_markers("Revenue rose. [Source 3]", evidence_count=2)


def test_rejects_answer_without_source_markers():
    assert not has_valid_source_markers("Revenue rose.", evidence_count=2)
