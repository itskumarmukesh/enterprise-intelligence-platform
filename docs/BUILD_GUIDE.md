# Complete Build Guide

This is the start-to-finish guide for the project. Follow the order. Each step
has a purpose, expected output, and completion check.

## Step 0 — Create the environment

**Why:** The project needs its own Python packages. A separate environment
prevents package versions from interfering with other projects.

Open Anaconda Prompt and run:

```bat
conda create -n enterprise-intel python=3.11 -y
conda activate enterprise-intel
cd C:\Users\slmkc\OneDrive\Desktop\TRACK\PhaseI\enterprise-intelligence-platform
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

**Expected result:** `python --version` shows Python 3.11 and package
installation completes without errors.

**Do not install Tesseract yet** unless you are ready for the OCR phase.

JupyterLab is installed by `requirements-dev.txt`. Use its companion notebooks
only after the matching pipeline step; `notebooks/README.md` explains why.

Run this small dependency check before moving on:

```bat
python -c "import chromadb, fastapi, fitz, pandas, sentence_transformers, streamlit; print('Runtime imports OK')"
python -m pytest tests -q
```

**Completion check:** You see `Runtime imports OK` and the tests pass. If an
import fails, fix the environment now; later pipeline errors are harder to
understand when the package setup is incomplete.

To open the learning notebooks, run `jupyter lab` from the project root in the
activated environment. Open the notebook under `notebooks/` and select the
`enterprise-intel` Python kernel.

---

## Step 1 — Start version control

**Why:** Git records what changed and lets you return to a working version.

```bat
git init
git add .
git commit -m "Initialize Enterprise Intelligence Platform scaffold"
```

**Expected result:** Git shows one initial commit. Confirm that `.env`, raw
documents, databases, and vector-store files are not staged.

---

## Step 2 — Build the source register

**Why:** A citation is only trustworthy if you know the original file and URL.

1. Visit [Microsoft Investor Relations](https://www.microsoft.com/investor/AnnualReports/default.aspx).
2. Download a small, coherent first corpus:
   - FY2025 Annual Report
   - FY2025 Form 10-K
   - FY2025 shareholder letter
   - FY2025 Q1, Q2, and Q3 10-Q filings
   - One or two official earnings releases
3. Put all PDFs in `data/raw/documents/`.
4. Use clear stable names, for example:

```text
msft_fy2025_annual_report.pdf
msft_fy2025_10k.pdf
msft_fy2025_q1_10q.pdf
msft_fy2025_q2_10q.pdf
msft_fy2025_q3_10q.pdf
```

5. Copy `configs/sources.example.json` to `configs/sources.json`:

```bat
copy configs\sources.example.json configs\sources.json
```
6. Replace every placeholder URL with the official Microsoft or SEC source URL.
   Add one JSON entry for every additional file you downloaded; the example
   lists only three starter names.
7. Add the same source details to `docs/DATA_SOURCES.md`.

The JSON keys must equal the filename without `.pdf` (lowercase, spaces and
punctuation converted to underscores). The manifest and ingestion commands
check this, because a missing URL would make a citation impossible to verify.

**Expected result:** Each PDF has an official URL and a predictable document ID.
For example, `msft_fy2025_annual_report.pdf` becomes
`msft_fy2025_annual_report`.

---

## Step 3 — Create the source manifest

**Why:** The manifest records filename, size, hash, type, and source URL. The
hash lets you prove which exact file the pipeline used.

```bat
python -m src.cli manifest --source-urls configs/sources.json
```

Open `reports/source_manifest.json`.

**Completion check:** Every downloaded PDF appears once and has a SHA-256 hash.

---

## Step 4 — Parse normal PDFs

**Why:** Retrieval cannot search a PDF directly. Parsing converts each page into
structured text while preserving the document ID, source URL, page number, and
extraction method.

```bat
python -m src.cli ingest --source-urls configs/sources.json
```

Look inside `data/processed/parsed_documents/`.

**Completion check:** Open a JSONL file. Confirm that each line contains:

- `document_id`
- `page_start`
- `section_title` where the heuristic found one
- `text`
- `source_url`
- `extraction_method`

**Do not continue if pages have wrong numbers or empty text.** Fix parsing first.

Open `notebooks/01_inspect_parsed_documents.ipynb` in JupyterLab after this
step. It gives you a guided inspection without duplicating the production code.

---

## Step 5 — Test OCR fallback

**Why:** Some enterprise files are scans, so there is no native text layer.
OCR is only used where native extraction is insufficient.

1. Install the Tesseract desktop application for Windows.
2. Open a new terminal and confirm:

```bat
tesseract --version
```

3. Create an image-only fixture from a source document:

```bat
python -m src.cli scan-fixture --source data/raw/documents/msft_fy2025_annual_report.pdf --output tests/fixtures/msft_scanned_pages.pdf --pages 2,5
```

4. Parse the fixture separately from your real document corpus:

```bat
python -m src.cli test-ocr --source tests/fixtures/msft_scanned_pages.pdf
```

**Completion check:** In `reports/generated/ocr_fixture.jsonl`, the fixture
pages show `"extraction_method": "ocr"` and contain readable text. Compare
them with the corresponding original PDF pages. The fixture stays outside the
real search index. Its page 1 corresponds to the first page listed in
`--pages` above, so use the original PDF for final citations.

---

## Step 6 — Chunk source content

**Why:** A whole annual report is too large to retrieve precisely. Chunks are
small, meaningful evidence blocks that retain the source page and heading.

```bat
python -m src.cli chunk --max-words 220
```

Open `data/processed/chunks/chunks.jsonl`.

**Completion check:** Review five chunks manually. Each should have text, a
document ID, page range, and source URL. A chunk should be understandable with
its heading and should not contain unrelated sections.

Change `--max-words` only after recording the baseline retrieval score.

---

## Step 7 — Build the vector index

**Why:** Embeddings turn chunks into vectors that allow semantic retrieval: a
question can find related evidence even when wording differs.

```bat
python -m src.cli index
```

The first run downloads the local embedding model. This can take time but does
not require a GPU.

Test one document question before building the UI:

```bat
python -m src.cli ask --question "What risks does Microsoft identify for its cloud business?"
```

**Completion check:** The output lists a `documents` route, source citations,
and retrieved chunk IDs. `data/vector_store/index_state.json` records the
chunk-file hash used to build the index; if chunks change later, rebuild the
index. Read the cited page yourself and decide whether it actually supports the
answer.

---

## Step 8 — Write the evaluation set

**Why:** A few good-looking answers do not prove retrieval works. Evaluation
measures whether the correct evidence is found repeatedly.

1. Read the full corpus yourself.
2. Use `evaluation/questions_dev.jsonl` as the development set.
3. Create 20 development questions and 10 test questions.
4. For document questions, record the correct document ID and page numbers.
5. Keep the test questions separate while improving chunking or retrieval.

Use these categories:

| Category | Development questions | Test questions |
|---|---:|---:|
| Document retrieval | 8 | 4 |
| Financial SQL | 5 | 3 |
| Hybrid | 4 | 2 |
| Difficult or abstention | 3 | 1 |

Run the baseline evaluation:

```bat
python -m src.cli evaluate-retrieval --questions evaluation/questions_dev.jsonl
python -m src.cli evaluate-router --questions evaluation/questions_dev.jsonl
```

**Completion check:** `reports/retrieval_dev_baseline.md` and
`reports/routing_dev.md` exist. Do not claim results until placeholder
document IDs have been replaced with real labels.

Open `notebooks/02_read_evaluation_results.ipynb` after creating the report.
To verify either notebook from a terminal, run:

```bat
python -m jupyter nbconvert --execute --to notebook --inplace notebooks\01_inspect_parsed_documents.ipynb
python -m jupyter nbconvert --execute --to notebook --inplace notebooks\02_read_evaluation_results.ipynb
```

---

## Step 9 — Add reranking

**Why:** Vector search quickly finds broadly related chunks. A reranker reads
the question and candidate chunk together to improve their final order.

Run the same development evaluation with reranking:

```bat
python -m src.cli evaluate-retrieval --questions evaluation/questions_dev.jsonl --rerank
```

**Completion check:** Compare `reports/retrieval_dev_baseline.md` with
`reports/retrieval_dev_reranked.md`. Compare Recall@5, MRR, and page accuracy.
Keep the reranker only if it improves a measured result or helps an important
failure case. Record the decision in your evaluation notes.

---

## Step 10 — Download and curate SEC financial facts

**Why:** Exact financial answers should come from a structured data source, not
from a language model reading an annual-report paragraph.

Use your real name and contact email in the SEC user agent:

```bat
python -m src.cli fetch-sec --cik 0000789019 --user-agent "Your Name your.email@example.com"
python -m src.cli build-database --input data/raw/sec/companyfacts_0000789019.json --cik 0000789019
```

**Completion check:** `database/investor_intelligence.db` exists and the
terminal reports the number of curated metric rows.

Open a few rows and compare their `period_end` and values with the corresponding
SEC facts. The curator uses the fact's reporting end date for the fiscal year;
the 10-K filing year can also contain comparative observations for earlier
years. It retains a June year-end and a roughly one-year duration for flow
metrics, which is specific to this Microsoft learning corpus.

Test the route:

```bat
python -m src.cli ask --question "Show revenue for the last five fiscal years."
```

The output must include SQL, returned rows, and SEC company-facts citations.

---

## Step 11 — Test safe SQL behavior

**Why:** Text-to-SQL is valuable only when it cannot modify data or read
unapproved tables.

Run:

```bat
python -m pytest tests -q
```

Read `tests/test_sql_safety.py`. It checks that valid `SELECT` queries work and
that mutation commands or forbidden tables are rejected.

**Completion check:** All tests pass before moving to the interface.

---

## Step 12 — Enable optional answer synthesis

**Why:** The application works without a model provider by returning evidence
excerpts. A language model makes those excerpts easier to read, but must remain
inside the evidence boundary.

Copy `.env.example` to a local `.env` file that is never committed. Set the
provider-specific values described in `README.md`:

```bat
copy .env.example .env
```

```text
LLM_BASE_URL=...
LLM_API_KEY=...
LLM_MODEL=...
```

The model prompt contains only retrieved chunks. If the response does not use
valid `[Source N]` references, the system falls back to extractive evidence.

**Completion check:** Ask a document question and confirm that every `[Source N]`
marker refers to a source shown below the answer.

---

## Step 13 — Run the backend and interface

Open two terminals in the project root. Activate `enterprise-intel` in both.

Terminal 1:

```bat
uvicorn src.api.main:app --reload
```

Terminal 2:

```bat
streamlit run app/streamlit_app.py
```

**Completion check:** The browser opens the Streamlit app. Test one question of
each type: document, SQL, hybrid, and unsupported.

---

## Step 14 — Write failure cases

**Why:** Every retrieval system has limits. Documenting them proves engineering
judgment and gives you a backlog for improvement.

Create `reports/failure_cases.md`. Record at least five cases using this table:

| Question | Expected behavior | Actual behavior | Root cause | Improvement |
|---|---|---|---|---|

Include at least one weak retrieval case, one bad routing case, one unsupported
request, one OCR issue, and one ambiguous financial question.

---

## Step 15 — Evaluate final quality

1. Freeze your chunking, embedding model, reranker choice, and routing rules.
2. Run the held-out test set once (add `--rerank` to the retrieval command only
   if that was your frozen choice):

```bat
python -m src.cli evaluate-retrieval --questions evaluation/questions_test.jsonl
python -m src.cli evaluate-router --questions evaluation/questions_test.jsonl
```

   The retrieval output is `reports/retrieval_test_baseline.md` (or
   `retrieval_test_reranked.md` with the flag). Routing writes
   `reports/routing_test.md`. Development reports stay intact.
3. Score answer quality with `evaluation/rubric.md`.
4. Write the results in `reports/answer_evaluation.md`.
5. Update the README only with measured scores.

Never tune the system based on the held-out test results. If you improve it,
create a new test set or clearly state that the old one is no longer held out.

---

## Step 16 — Containerize and demo

Build local containers only after the app works without Docker:

```bat
docker compose up --build
```

Then use `docs/DEMO_SCRIPT.md` to record a short portfolio demo.

**Completion check:** A new user can clone the repository, install dependencies,
add documented data sources, run the pipeline, evaluate it, and launch the app.

---

## Common problems

| Problem | Likely reason | Fix |
|---|---|---|
| `No module named src` | Command was run from the wrong directory | `cd` to the repository root |
| `tesseract is not installed` | Windows Tesseract app is missing or not on PATH | Install it, reopen terminal, run `tesseract --version` |
| Chroma returns no results | Chunks were changed after indexing | Rerun `python -m src.cli index` |
| SEC returns 403 | User agent is missing or poor | Use real name plus contact email |
| SQL says metric unsupported | Metric is not in the curated mapping | Add and document a validated XBRL tag in `transform_facts.py` |
| Streamlit cannot reach API | FastAPI is not running | Start `uvicorn src.api.main:app --reload` first |
| LLM returns no answer | Environment variables are missing or provider is unavailable | Check variables; the app will fall back to evidence excerpts |
