# Concepts by Phase

Use this document when you want to understand why a file exists before reading its code.

| Phase | Concept | Plain-language meaning | Main project code |
|---|---|---|---|
| Source register | Data provenance | You can prove where each document came from and which exact file was used. | `ingestion/manifest.py` |
| PDF parsing | Extraction | A PDF becomes page-level text records that software can search. | `ingestion/pdf_parser.py` |
| OCR | Optical character recognition | Image-only pages are converted into text. OCR can make mistakes, so source-page citations remain essential. | `ingestion/pdf_parser.py` |
| Structure-aware chunking | Evidence boundaries | Chunks keep their heading, page, and source instead of being arbitrary slices of characters. | `retrieval/chunking.py` |
| Embeddings | Meaning-based search | Text becomes number vectors; similar meanings are placed near each other. | `retrieval/embeddings.py` |
| Vector database | Fast retrieval | Chroma stores vectors plus citation metadata and returns relevant evidence quickly. | `retrieval/vector_store.py` |
| Reranking | Precision improvement | A second model reorders initial search results to place the most relevant evidence first. | `retrieval/reranker.py` |
| Evaluation | Measurement | Retrieval is measured against answers you labeled, rather than judged by a few examples. | `evaluation/` |
| Curated data mart | Trusted numeric source | SEC data is reduced to a small, inspectable financial table before SQL generation. | `structured_data/` |
| Natural language to SQL baseline | Transparent metric rules | Simple questions map to fixed, inspectable SELECT queries. The database opens read-only for answers. | `structured_data/sql_generator.py`, `structured_data/database.py` |
| Router | Tool selection | The system chooses document search, SQL, both, research, or clarification. | `orchestration/router.py` |
| Grounded generation | Evidence-bound writing | The model receives selected evidence only and must cite it. | `orchestration/document_answer.py` |
| Citations | Traceability | A user can open the document page or SEC source behind an answer. | `retrieval/citations.py` |
| Observability | Debugging evidence | Query logs reveal whether a failure started in routing, retrieval, SQL, or response generation. | `observability.py` |
| Testing | Repeatability | Small checks catch regressions when code changes. | `tests/` |
| Docker | Reproducible execution | The application can run in the same environment on another machine. | `Dockerfile`, `docker-compose.yml` |

## Why we do not start with an agent

An agent is an orchestration layer. If parsing, retrieval, SQL, citations, and
evaluation are weak, an agent only makes the failure harder to diagnose. This
project earns its complexity in stages: first evidence, then measurement, then
tool routing, and finally slower multi-step research.
