"""Lexical, semantic, and hybrid retrieval for CampusPilot."""
from dataclasses import dataclass
from pathlib import Path
import re
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

@dataclass
class Chunk:
    text: str
    source: str
    title: str

class KnowledgeBase:
    def __init__(self, directory: str | Path, min_lexical_score: float = 0.12, min_semantic_score: float = 0.25):
        self.directory = Path(directory)
        self.min_lexical_score = min_lexical_score
        self.min_semantic_score = min_semantic_score
        self.chunks: list[Chunk] = []
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True)
        self.matrix = None
        self._embedding_model = None
        self._embeddings = None
        self.reload()

    @staticmethod
    def split(text: str, max_words: int = 110, overlap: int = 20) -> list[str]:
        words = text.split()
        if not words:
            return []
        chunks, start = [], 0
        while start < len(words):
            end = min(start + max_words, len(words))
            chunks.append(" ".join(words[start:end]))
            if end == len(words):
                break
            start = end - overlap
        return chunks

    def reload(self) -> int:
        self.chunks = []
        for path in sorted(self.directory.glob("*.md")):
            raw = path.read_text(encoding="utf-8")
            title = next((line.lstrip("# ").strip() for line in raw.splitlines() if line.startswith("# ")), path.stem)
            body = re.sub(r"(?m)^#.*$", "", raw).strip()
            self.chunks.extend(Chunk(text, path.name, title) for text in self.split(body))
        texts = [chunk.text for chunk in self.chunks]
        self.matrix = self.vectorizer.fit_transform(texts) if texts else None
        if self._embedding_model is not None:
            self._embeddings = self._embedding_model.encode(texts, normalize_embeddings=True, convert_to_numpy=True) if texts else None
        return len(self.chunks)

    def _get_embedding_model(self):
        if self._embedding_model is None:
            from sentence_transformers import SentenceTransformer
            self._embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
        return self._embedding_model

    def _ensure_embeddings(self):
        if self._embeddings is None and self.chunks:
            model = self._get_embedding_model()
            self._embeddings = model.encode([chunk.text for chunk in self.chunks], normalize_embeddings=True, convert_to_numpy=True)

    def search_lexical(self, query: str, limit: int = 3) -> list[dict[str, Any]]:
        if self.matrix is None or not query.strip():
            return []
        scores = cosine_similarity(self.vectorizer.transform([query]), self.matrix).ravel()
        ranked = sorted(enumerate(scores), key=lambda item: item[1], reverse=True)
        return [self._result(index, float(score), "lexical") for index, score in ranked[:limit] if score >= self.min_lexical_score]

    def search_semantic(self, query: str, limit: int = 3) -> list[dict[str, Any]]:
        if not self.chunks or not query.strip():
            return []
        self._ensure_embeddings()
        query_vector = self._get_embedding_model().encode([query], normalize_embeddings=True, convert_to_numpy=True)[0]
        scores = self._embeddings @ query_vector
        ranked = sorted(enumerate(scores), key=lambda item: item[1], reverse=True)
        return [self._result(index, float(score), "semantic") for index, score in ranked[:limit] if score >= self.min_semantic_score]

    def search(self, query: str, limit: int = 3, method: str = "hybrid") -> list[dict[str, Any]]:
        """Search by lexical, semantic, or hybrid reciprocal-rank fusion."""
        if method == "lexical":
            return self.search_lexical(query, limit)
        if method == "semantic":
            return self.search_semantic(query, limit)
        if method != "hybrid":
            raise ValueError("method must be one of: lexical, semantic, hybrid")
        lexical = self.search_lexical(query, max(limit, 10))
        semantic = self.search_semantic(query, max(limit, 10))
        fused: dict[int, float] = {}
        methods: dict[int, set[str]] = {}
        # Reciprocal-rank fusion combines rankings without comparing unlike raw scores.
        for name, results in (("lexical", lexical), ("semantic", semantic)):
            for rank, result in enumerate(results, start=1):
                index = next(i for i, chunk in enumerate(self.chunks) if chunk.source == result["source"] and chunk.text == result["text"])
                fused[index] = fused.get(index, 0.0) + 1.0 / (60 + rank)
                methods.setdefault(index, set()).add(name)
        ranked = sorted(fused.items(), key=lambda item: item[1], reverse=True)[:limit]
        return [self._result(index, min(score / (2 / 61), 1.0), "+".join(sorted(methods[index]))) for index, score in ranked]

    def _result(self, index: int, score: float, method: str) -> dict[str, Any]:
        chunk = self.chunks[index]
        return {"source": chunk.source, "title": chunk.title, "text": chunk.text, "score": round(score, 4), "retrieval": method}

    def answer(self, query: str, limit: int = 3, method: str = "hybrid") -> dict[str, Any]:
        matches = self.search(query, limit, method)
        if not matches:
            return {"answer": "I couldn't find a reliable answer in the available documents. Try rephrasing, or add the relevant approved document to the knowledge base.", "grounded": False, "sources": [], "confidence": 0.0, "retrieval_method": method}
        answer = " ".join(match["text"] for match in matches[:2])
        return {"answer": answer, "grounded": True, "sources": [{"file": match["source"], "title": match["title"], "relevance": match["score"], "retrieval": match["retrieval"]} for match in matches], "confidence": matches[0]["score"], "retrieval_method": method}
