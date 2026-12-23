from pathlib import Path
from app.core import KnowledgeBase

def test_answer_returns_citations_and_grounded_context(tmp_path: Path):
    (tmp_path / "policy.md").write_text("# Internship Policy\nApplications must be submitted through the placement portal before the listed deadline.")
    kb = KnowledgeBase(tmp_path, min_lexical_score=0.0)
    result = kb.answer("Where should I submit internship applications?", method="lexical")
    assert result["grounded"] is True
    assert result["sources"][0]["file"] == "policy.md"
    assert "placement portal" in result["answer"]

def test_unknown_query_is_not_fabricated(tmp_path: Path):
    (tmp_path / "policy.md").write_text("# Policy\nApplications are submitted online through the portal.")
    kb = KnowledgeBase(tmp_path, min_lexical_score=0.5)
    result = kb.answer("What is the cafeteria menu?", method="lexical")
    assert result["grounded"] is False
    assert result["sources"] == []

def test_chunk_overlap():
    chunks = KnowledgeBase.split(" ".join(str(i) for i in range(150)), max_words=100, overlap=10)
    assert len(chunks) == 2
    assert chunks[0].split()[-10:] == chunks[1].split()[:10]


def test_hybrid_fuses_lexical_and_semantic_results(tmp_path: Path, monkeypatch):
    (tmp_path / "a.md").write_text("# A\nalpha document text")
    (tmp_path / "b.md").write_text("# B\nbeta document text")
    kb = KnowledgeBase(tmp_path, min_lexical_score=0.0)
    monkeypatch.setattr(kb, "search_semantic", lambda query, limit: [kb._result(1, 0.8, "semantic"), kb._result(0, 0.7, "semantic")])
    results = kb.search("alpha", limit=2, method="hybrid")
    assert len(results) == 2
    assert results[0]["retrieval"] in {"lexical+semantic", "semantic"}
    assert all(0 <= result["score"] <= 1 for result in results)
