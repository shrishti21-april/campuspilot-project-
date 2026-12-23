"""Compare retrieval strategies on a shared labeled set: python evals/run_eval.py"""
import json
import sys
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from app.core import KnowledgeBase

kb = KnowledgeBase(root / "knowledge_base")
rows = [json.loads(line) for line in (root / "evals/questions.jsonl").read_text().splitlines() if line.strip()]
methods = ("lexical", "semantic", "hybrid")
for method in methods:
    hits = 0
    print(f"\n{method.upper()}")
    for row in rows:
        results = kb.search(row["question"], limit=5, method=method)
        ok = any(result["source"] == row["expected_source"] for result in results)
        hits += int(ok)
        print(f"{'PASS' if ok else 'FAIL'} | {row['question']} | expected={row['expected_source']} | got={[result['source'] for result in results]}")
    print(f"Recall@5: {hits}/{len(rows)} = {hits / len(rows):.1%}")
