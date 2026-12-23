# CampusPilot — cited answers from campus documents

CampusPilot is a small, production-minded retrieval API that answers campus and placement questions using only a curated Markdown knowledge base. Every supported answer includes source citations; low-confidence questions get an explicit “not found” response rather than a fabricated policy.

> **Demo data warning:** The included content is fictional sample text, not NIT Patna policy or OpenWorldX information. Replace it with approved documents before representing it as real institutional content.

## Why this project is useful

This demonstrates an end-to-end AI/backend workflow: document ingestion and chunking, three retrieval strategies (TF-IDF lexical, sentence-transformer semantic embeddings, and reciprocal-rank-fusion hybrid), confidence thresholding, cited responses, HTTP API design, input validation, tests, retrieval evaluation, containerization, and CI. Lexical retrieval works without a model download. Semantic and hybrid modes use the local `all-MiniLM-L6-v2` sentence-transformer; on first semantic/hybrid query, it downloads the model and runs on CPU. No paid API key is required.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000` for the CampusPilot chat interface. Open `http://127.0.0.1:8000/docs` for the interactive API playground.

## Frontend

The responsive chat UI is served by FastAPI at `/`. It includes example prompts, retrieval-mode selection, cited source badges, connection status, and a link to the API playground. Its HTML, CSS, and JavaScript live in `frontend/`; the browser calls the same-origin `/v1/query` API.

## Example request

```bash
curl -X POST http://127.0.0.1:8000/v1/query \
  -H 'Content-Type: application/json' \
  -d '{"question":"Where do students submit internship applications?","top_k":3,"method":"hybrid"}'
```

The response contains `answer`, `grounded`, `confidence`, `retrieval_method`, and cited source files. Choose `method` as `lexical`, `semantic`, or `hybrid`; omit it to use `hybrid`. Try a question unrelated to the knowledge base to see the safe fallback. The first semantic or hybrid query downloads the embedding model (internet required once); lexical mode does not.

## API

| Method | Route | Purpose |
|---|---|---|
| GET | `/health` | Service health and indexed chunk count |
| GET | `/v1/sources` | List indexed files |
| POST | `/v1/query` | Retrieve a cited answer (`question`, optional `top_k`, optional `method`: `lexical` / `semantic` / `hybrid`) |
| POST | `/v1/admin/reload` | Re-index Markdown files after edits |

## Add your own documents

1. Put approved `.md` files in `knowledge_base/` (one source per file).
2. Use descriptive headings and short factual paragraphs; remove personal or confidential data.
3. Restart the service or call `/v1/admin/reload`.
4. Update `evals/questions.jsonl` with representative questions and expected source files.
5. Run `pytest -q` and `python evals/run_eval.py` before publishing.

The reload route is unauthenticated for local demonstration. Add authentication and authorization before exposing it publicly. Do not put student records, private resumes, credentials, or non-public placement data into a public demo.

## Tests and retrieval evaluation

```bash
pytest -q
python evals/run_eval.py
```

The evaluator reports Recall@5 for lexical, semantic, and hybrid modes on the same tiny labeled set. This is a starter evaluation, not proof of production quality: build a larger, reviewed question set with paraphrases and unanswerable questions before drawing conclusions.

## Run with Docker

```bash
docker build -t campuspilot .
docker run --rm -p 8000:8000 campuspilot
```

## Design notes / next steps

- Tune score thresholds and compare the three included modes on a larger reviewed dataset; hybrid mode combines ranked lists with reciprocal-rank fusion.
- Add persistent vector storage, document versioning, access controls, rate limits, structured logging, and observability.
- Optionally add an LLM answer-synthesis layer, but preserve citations and evaluate hallucination/grounding behavior.
- Keep data provenance, freshness, and permission checks attached to every indexed document.

## License

MIT. The sample knowledge-base text is only demo content; verify and replace it before real use.
