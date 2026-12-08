"""Commands that run each pipeline phase without hiding the workflow in a notebook."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.config import SETTINGS
from src.evaluation.datasets import load_questions
from src.evaluation.reports import write_evaluation_report
from src.evaluation.retrieval_eval import evaluate_retrieval
from src.evaluation.router_eval import evaluate_router
from src.ingestion.manifest import build_manifest, write_manifest
from src.ingestion.manifest import sha256_file
from src.ingestion.pipeline import ingest_directory, write_jsonl
from src.ingestion.pdf_parser import parse_pdf
from src.ingestion.scan_fixture import create_scanned_fixture
from src.orchestration.router import HeuristicRouter
from src.orchestration.service import EnterpriseIntelligenceService
from src.retrieval.chunking import chunk_parsed_directory, read_chunks
from src.retrieval.embeddings import SentenceTransformerEmbedder
from src.retrieval.vector_store import ChromaChunkStore
from src.structured_data.database import replace_company_metrics
from src.structured_data.sec_fetcher import fetch_company_facts, save_company_facts
from src.structured_data.transform_facts import curate_annual_metrics


def _source_urls(path: Path | None) -> dict[str, str]:
    if path is None:
        return {}
    mapping = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(mapping, dict) or not all(isinstance(value, str) for value in mapping.values()):
        raise ValueError("Source URLs must be a JSON object from document IDs to URL strings.")
    if any(not url.startswith("https://") or "PASTE_" in url for url in mapping.values()):
        raise ValueError("Replace every placeholder with an official https:// source URL in the source mapping.")
    return mapping


def _check_source_coverage(document_ids: set[str], source_urls: dict[str, str]) -> None:
    missing = document_ids - source_urls.keys()
    if missing:
        raise ValueError(f"Missing official source URLs for: {', '.join(sorted(missing))}")


def command_manifest(args) -> None:
    source_urls = _source_urls(args.source_urls)
    entries = build_manifest(SETTINGS.raw_documents_dir, source_urls)
    if not entries:
        raise ValueError("No PDF or spreadsheet files found in data/raw/documents.")
    _check_source_coverage({entry["document_id"] for entry in entries}, source_urls)
    output = SETTINGS.reports_dir / "source_manifest.json"
    write_manifest(entries, output)
    print(f"Wrote {len(entries)} source records to {output}")


def command_ingest(args) -> None:
    source_urls = _source_urls(args.source_urls)
    entries = build_manifest(SETTINGS.raw_documents_dir, source_urls)
    if not entries:
        raise ValueError("No PDF or spreadsheet files found in data/raw/documents.")
    _check_source_coverage({entry["document_id"] for entry in entries}, source_urls)
    counts = ingest_directory(
        SETTINGS.raw_documents_dir,
        SETTINGS.parsed_dir,
        source_urls=source_urls,
        enable_ocr=args.enable_ocr,
    )
    print("Parsed records per document:", counts)


def command_chunk(args) -> None:
    chunks = chunk_parsed_directory(SETTINGS.parsed_dir, SETTINGS.chunks_dir / "chunks.jsonl", max_words=args.max_words)
    print(f"Wrote {len(chunks)} chunks")


def command_scan_fixture(args) -> None:
    pages = [int(value.strip()) for value in args.pages.split(",") if value.strip()]
    create_scanned_fixture(args.source, args.output, pages)
    print(f"Created image-only OCR test fixture at {args.output}")


def command_test_ocr(args) -> None:
    units = parse_pdf(args.source, "ocr_test_fixture", enable_ocr=True)
    write_jsonl(units, args.output)
    print(f"Parsed {len(units)} fixture pages into {args.output}")


def command_index(args) -> None:
    chunks = read_chunks(SETTINGS.chunks_dir / "chunks.jsonl")
    if not chunks:
        raise ValueError("No chunks were found. Run the chunk command and inspect chunks.jsonl before indexing.")
    embedder = SentenceTransformerEmbedder(SETTINGS.embedding_model)
    store = ChromaChunkStore(SETTINGS.vector_store_dir, SETTINGS.collection_name)
    store.replace_all(chunks, embedder.embed_documents([chunk["text"] for chunk in chunks]))
    state = {
        "chunks_count": len(chunks),
        "chunks_sha256": sha256_file(SETTINGS.chunks_dir / "chunks.jsonl"),
        "embedding_model": SETTINGS.embedding_model,
        "collection_name": SETTINGS.collection_name,
    }
    (SETTINGS.vector_store_dir / "index_state.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
    print(f"Indexed {len(chunks)} chunks into Chroma")


def command_fetch_sec(args) -> None:
    payload = fetch_company_facts(args.cik, args.user_agent)
    output = SETTINGS.raw_sec_dir / f"companyfacts_{args.cik}.json"
    save_company_facts(payload, output)
    print(f"Saved SEC company facts to {output}")


def command_build_database(args) -> None:
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    rows = curate_annual_metrics(payload, args.cik)
    replace_company_metrics(SETTINGS.database_path, rows)
    print(f"Loaded {len(rows)} curated annual metric rows into {SETTINGS.database_path}")


def command_evaluate_retrieval(args) -> None:
    service = EnterpriseIntelligenceService(use_reranker=args.rerank)
    questions = load_questions(args.questions)
    document_questions = [question for question in questions if question.get("gold_document_id")]
    if not document_questions or any(
        "REPLACE" in question["gold_document_id"] or not question.get("gold_pages")
        for question in document_questions
    ):
        raise ValueError("Label real gold_document_id and gold_pages for every document question before retrieval evaluation.")
    result = evaluate_retrieval(service, questions, top_k=args.top_k)
    split = "test" if "test" in args.questions.stem.lower() else "dev"
    mode = "reranked" if args.rerank else "baseline"
    output = SETTINGS.reports_dir / f"retrieval_{split}_{mode}.md"
    write_evaluation_report("Retrieval evaluation", result, output)
    print(f"Report: {output}")
    print(result)


def command_evaluate_router(args) -> None:
    result = evaluate_router(HeuristicRouter(), load_questions(args.questions))
    split = "test" if "test" in args.questions.stem.lower() else "dev"
    output = SETTINGS.reports_dir / f"routing_{split}.md"
    write_evaluation_report("Routing evaluation", result, output)
    print(f"Report: {output}")
    print(result)


def command_ask(args) -> None:
    """Inspect one full routed answer before starting the web interface."""
    answer = EnterpriseIntelligenceService(use_reranker=args.rerank).ask(args.question)
    print(json.dumps(answer.to_dict(), indent=2, ensure_ascii=False))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Enterprise Intelligence Platform commands")
    subparsers = parser.add_subparsers(dest="command", required=True)

    source_argument = {"type": Path, "help": "JSON object mapping document_id to official source URL"}
    manifest = subparsers.add_parser("manifest")
    manifest.add_argument("--source-urls", **source_argument)
    manifest.set_defaults(func=command_manifest)

    ingest = subparsers.add_parser("ingest")
    ingest.add_argument("--source-urls", **source_argument)
    ingest.add_argument("--enable-ocr", action="store_true")
    ingest.set_defaults(func=command_ingest)

    chunk = subparsers.add_parser("chunk")
    chunk.add_argument("--max-words", type=int, default=220)
    chunk.set_defaults(func=command_chunk)

    fixture = subparsers.add_parser("scan-fixture")
    fixture.add_argument("--source", type=Path, required=True)
    fixture.add_argument("--output", type=Path, required=True)
    fixture.add_argument("--pages", required=True, help="Comma-separated one-based page numbers, for example 2,5")
    fixture.set_defaults(func=command_scan_fixture)

    ocr = subparsers.add_parser("test-ocr")
    ocr.add_argument("--source", type=Path, required=True)
    ocr.add_argument("--output", type=Path, default=SETTINGS.reports_dir / "generated" / "ocr_fixture.jsonl")
    ocr.set_defaults(func=command_test_ocr)

    index = subparsers.add_parser("index")
    index.set_defaults(func=command_index)

    fetch_sec = subparsers.add_parser("fetch-sec")
    fetch_sec.add_argument("--cik", default="0000789019", help="Microsoft CIK by default")
    fetch_sec.add_argument("--user-agent", required=True, help="Your name and contact email for SEC requests")
    fetch_sec.set_defaults(func=command_fetch_sec)

    build_db = subparsers.add_parser("build-database")
    build_db.add_argument("--input", type=Path, required=True)
    build_db.add_argument("--cik", default="0000789019")
    build_db.set_defaults(func=command_build_database)

    for name, function in (("evaluate-retrieval", command_evaluate_retrieval), ("evaluate-router", command_evaluate_router)):
        command = subparsers.add_parser(name)
        command.add_argument("--questions", type=Path, required=True)
        command.add_argument("--rerank", action="store_true")
        if name == "evaluate-retrieval":
            command.add_argument("--top-k", type=int, default=5)
        command.set_defaults(func=function)

    ask = subparsers.add_parser("ask")
    ask.add_argument("--question", required=True)
    ask.add_argument("--rerank", action="store_true")
    ask.set_defaults(func=command_ask)
    return parser


def main() -> None:
    SETTINGS.make_directories()
    args = build_parser().parse_args()
    try:
        args.func(args)
    except (ValueError, FileNotFoundError, RuntimeError) as error:
        raise SystemExit(f"Error: {error}") from error


if __name__ == "__main__":
    main()
