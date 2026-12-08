# Enterprise Intelligence Platform

An evidence-first AI system for asking questions over public investor documents and curated SEC financial data.

## Why this project exists

The goal is not to make a generic PDF chatbot. The system keeps source metadata through ingestion, measures retrieval quality with hand-labeled questions, sends numeric questions through a guarded SQLite path, and shows citations for every factual answer.

## Architecture

```text
PDF / CSV / XLSX -> parsed records -> structure-aware chunks -> embeddings -> Chroma
SEC company facts -> curated metric table -> SQLite
User question -> router -> document retrieval / safe SQL / hybrid -> answer with citations
```

## Build order

1. Record official sources in `docs/DATA_SOURCES.md`.
2. Place downloaded PDFs in `data/raw/documents/`.
3. Create a manifest, parse files, and inspect JSONL output.
4. Chunk and index the corpus.
5. Create and label at least 30 evaluation questions before tuning retrieval.
6. Fetch SEC facts, build the SQLite database, and manually inspect results.
7. Run retrieval and routing evaluations.
8. Start FastAPI and Streamlit.

For a detailed explanation of every command, expected output, completion check,
and common error, follow [the complete build guide](docs/BUILD_GUIDE.md). For
the concepts behind each module, read [Concepts by Phase](docs/CONCEPTS_BY_PHASE.md).
For the exact remaining hands-on work and portfolio definition of done, read
[Project Status](docs/PROJECT_STATUS.md).

## Setup

Create and activate a Python 3.11 environment, then install dependencies:

```bat
python -m pip install -r requirements-dev.txt
```

`requirements.txt` is the lean runtime dependency list used by Docker;
`requirements-dev.txt` additionally installs JupyterLab and pytest for this
learning project.

Tesseract is only required for the OCR phase. Install the Windows application separately, then ensure its executable is available on your system path.

JupyterLab is included for the two learning notebooks in `notebooks/`. The
production pipeline remains in `src/` so it can be tested and run outside a
notebook.

## Commands

Run commands from the repository root:

```bat
python -m src.cli manifest --source-urls configs/sources.json
python -m src.cli ingest --source-urls configs/sources.json
python -m src.cli chunk
python -m src.cli index
python -m src.cli fetch-sec --user-agent "Your Name your.email@example.com"
python -m src.cli build-database --input data/raw/sec/companyfacts_0000789019.json
python -m src.cli evaluate-retrieval --questions evaluation/questions_dev.jsonl
python -m src.cli evaluate-router --questions evaluation/questions_dev.jsonl
```

Start the backend in one terminal:

```bat
uvicorn src.api.main:app --reload
```

Start the interface in a second terminal:

```bat
streamlit run app/streamlit_app.py
```

## Current answer mode

The project runs without an LLM key by returning evidence excerpts with citations. This proves that retrieval and citations work before a language model is introduced.

To enable grounded synthesis later, set these environment variables in your local environment or secret manager, never in a committed file:

```text
LLM_BASE_URL=<your OpenAI-compatible API base URL>
LLM_API_KEY=<your private key>
LLM_MODEL=<your chosen model>
```

The model receives only selected evidence from `build_grounded_prompt`; it does not access the database or raw documents directly.

## Evaluation

`evaluation/questions_dev.jsonl` and `evaluation/questions_test.jsonl` are templates. Replace placeholder document IDs and pages after downloading and reading sources. Keep test questions separate while improving retrieval.

## Limitations

See `docs/SECURITY_AND_LIMITATIONS.md`. This project is a portfolio-scale slice of an enterprise system; real deployments also require authentication, permissions, governance, monitoring, and human review.
