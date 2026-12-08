# Project Status and Definition of Done

This file separates what is already supplied in the repository from the work
that must be performed with the real corpus. That separation is important: a
repository is not an evaluated AI system until it has been run against
documented data and checked by a human.

## Supplied and ready to use

| Area | What is included | Where to learn/use it |
|---|---|---|
| Project intent and boundaries | A charter, success criteria, and non-goals | `docs/PROJECT_CHARTER.md` |
| Data provenance | Source register template and a hash-based manifest command | `docs/DATA_SOURCES.md`, `src/ingestion/manifest.py` |
| Mixed-format ingestion | PDF, CSV, XLSX parsing plus optional OCR fallback | `src/ingestion/` |
| Retrieval | Structure-aware chunks, local embeddings, Chroma, optional reranking, and citations | `src/retrieval/` |
| Structured-data path | SEC Company Facts download, curated SQLite table, and rule-generated `SELECT` queries | `src/structured_data/` |
| Orchestration | Transparent document / SQL / hybrid / research routing | `src/orchestration/` |
| Interface and API | FastAPI API and Streamlit chat interface | `src/api/main.py`, `app/streamlit_app.py` |
| Evaluation | Retrieval, citation-page, and routing measurements plus question templates | `src/evaluation/`, `evaluation/` |
| Quality controls | Unit tests, query logging, Docker files, security limitations, and demo plan | `tests/`, `src/observability.py`, `docs/` |
| Teaching path | A why/what/output build guide and Jupyter inspection notebooks | `docs/BUILD_GUIDE.md`, `notebooks/` |

## Verification already performed on the repository code

- Python source compilation completed without syntax errors.
- The unit-test suite covers chunking, routing, citation markers, retrieval
  evaluation, SQL safety, structured-data curation, and stale-index detection.
- Docker Compose configuration has been checked for syntax and local secrets
  are excluded from both Git and Docker build inputs.
- The notebooks have valid Jupyter format. Execute them from the dedicated
  project environment using the command in the Build Guide after installing
  `requirements-dev.txt`.

## Work that only you can complete with real evidence

These are not missing code tasks. They require the documents you choose,
careful reading, and any credentials you decide to use.

1. Create the Python 3.11 environment and install the dependencies.
2. Download the official Microsoft documents, record their real URLs, and run
   the manifest command.
3. Inspect parsed pages and OCR output. Do not accept automatically extracted
   text without looking at the original pages.
4. Write and label 20 development and 10 held-out test questions from the
   corpus. Only a human who checked the documents can truthfully supply the
   gold page labels.
5. Fetch SEC data with your own compliant user-agent, build the local database,
   and inspect several output rows against the SEC source.
6. Run baseline and reranked evaluation. Record the actual scores; do not put
   invented scores in the README.
7. Decide whether to configure an optional model provider. The extractive mode
   works without a key and is the correct baseline.
8. Write real failure cases after testing the complete application.

## Definition of done for the portfolio version

Call version 1 complete only when all items below are true:

- [ ] Every source document is listed with its official URL, date downloaded,
  and manifest hash.
- [ ] At least one scanned-page OCR fixture has been checked against its source.
- [ ] The vector index can retrieve and cite source pages for document questions.
- [ ] The SQLite answers show their SQL, returned rows, and SEC citations.
- [ ] Development results compare baseline retrieval with reranking.
- [ ] Held-out test results were run only after choices were frozen.
- [ ] At least five failure cases are documented honestly.
- [ ] `python -m pytest tests -q` passes in the project environment.
- [ ] A fresh clone can follow the README and `docs/BUILD_GUIDE.md` to reach a
  working local demo.
- [ ] The README contains measured results, limitations, and a short demo GIF
  or video link.

## What this project deliberately does not claim

It is not a production enterprise deployment, a universal answer engine, or
financial advice. Production gaps—including authentication, document-level
permissions, governance, monitoring, and human review—are listed in
`docs/SECURITY_AND_LIMITATIONS.md`. Stating these boundaries strengthens the
project because it distinguishes a complete portfolio slice from an unsupported
production claim.
