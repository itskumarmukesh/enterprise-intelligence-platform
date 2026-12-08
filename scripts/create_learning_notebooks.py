"""Create the two small JupyterLab learning notebooks used by this project.

This is intentionally a generator rather than hand-maintained notebook JSON.
Run it from the repository root only if the notebooks need to be recreated.
"""

from pathlib import Path

import nbformat as nbf


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = ROOT / "notebooks"


def write_notebook(filename: str, cells: list) -> None:
    notebook = nbf.v4.new_notebook(cells=cells)
    notebook.metadata["kernelspec"] = {
        "display_name": "Python 3 (enterprise-intel)",
        "language": "python",
        "name": "python3",
    }
    notebook.metadata["language_info"] = {"name": "python", "version": "3.11"}
    NOTEBOOKS.mkdir(exist_ok=True)
    nbf.write(notebook, NOTEBOOKS / filename)


def markdown(text: str):
    return nbf.v4.new_markdown_cell(text)


def code(text: str):
    return nbf.v4.new_code_cell(text)


def build_parsed_document_notebook() -> None:
    write_notebook(
        "01_inspect_parsed_documents.ipynb",
        [
            markdown("# Inspect parsed documents\n\n## Goal\n\nCheck that PDF extraction preserved the evidence needed later: document ID, page number, source URL, extraction method, and readable text.\n\nUse this after Step 4 of `docs/BUILD_GUIDE.md`."),
            markdown("## Why this matters\n\nRetrieval cannot repair bad parsing. If a page has incorrect text or metadata here, later citations can look correct while pointing to the wrong evidence."),
            code("from pathlib import Path\nimport json\n\ncurrent_dir = Path.cwd().resolve()\nproject_root = current_dir.parent if current_dir.name == 'notebooks' else current_dir\nparsed_dir = project_root / 'data' / 'processed' / 'parsed_documents'\nprint(f'Looking for parsed data in: {parsed_dir}')"),
            markdown("## 1. Load a small preview\n\nWe read only a few JSONL records first. This keeps the inspection fast and lets us spot metadata problems before analysing the whole corpus."),
            code("records = []\nfor path in sorted(parsed_dir.glob('*.jsonl')):\n    with path.open(encoding='utf-8') as file:\n        for line in file:\n            records.append(json.loads(line))\n\nif not records:\n    print('No parsed records yet. Complete Build Guide Step 4, then run this notebook again.')\nelse:\n    print(f'Loaded {len(records):,} parsed page records from {len(list(parsed_dir.glob(\"*.jsonl\")))} file(s).')\n    for record in records[:3]:\n        print('\\n---')\n        print('Document:', record['document_id'])\n        print('Page:', record['page_start'])\n        print('Method:', record['extraction_method'])\n        print('URL:', record['source_url'])\n        print('Text preview:', record['text'][:300].replace('\\n', ' '))"),
            markdown("## 2. Run basic quality checks\n\nThese checks do not prove that the content is correct. They locate pages you must compare with the original PDF."),
            code("if records:\n    missing_url = [r for r in records if not r.get('source_url')]\n    empty_or_placeholder = [r for r in records if len(r.get('text', '').strip()) < 40 or r.get('text', '').startswith('[No text')] ]\n    ocr_pages = [r for r in records if r.get('extraction_method') == 'ocr']\n\n    print('Records missing an official URL:', len(missing_url))\n    print('Empty or near-empty pages:', len(empty_or_placeholder))\n    print('Pages extracted with OCR:', len(ocr_pages))\n\n    if empty_or_placeholder:\n        print('\\nFirst page requiring review:', {key: empty_or_placeholder[0].get(key) for key in ['document_id', 'page_start', 'source_url', 'extraction_method']})"),
            markdown("## Checks before proceeding\n\n- Open at least three original PDF pages and compare them with the extracted text.\n- Check every OCR page, because OCR can misread numbers and tables.\n- Fix bad source URLs or page numbers before running chunking.\n\n## Next step\n\nWhen the metadata and text are trustworthy, continue with Step 6: structure-aware chunking."),
        ],
    )


def build_evaluation_notebook() -> None:
    write_notebook(
        "02_read_evaluation_results.ipynb",
        [
            markdown("# Read retrieval evaluation results\n\n## Goal\n\nUnderstand what Recall@k, MRR, and citation-page accuracy say about evidence retrieval. Use this after Step 8 in `docs/BUILD_GUIDE.md`."),
            markdown("## Important rule\n\nA metric is trustworthy only when its gold document IDs and page labels were created by reading the original sources. Placeholder labels and test questions used during tuning do not count as final evidence."),
            code("from pathlib import Path\n\ncurrent_dir = Path.cwd().resolve()\nproject_root = current_dir.parent if current_dir.name == 'notebooks' else current_dir\nreport_path = project_root / 'reports' / 'retrieval_dev_baseline.md'\nprint(f'Looking for: {report_path}')"),
            markdown("## 1. Read the generated report\n\nThe command-line evaluation writes a Markdown report so that results can be committed, reviewed, and compared over time."),
            code("if report_path.exists():\n    print(report_path.read_text(encoding='utf-8'))\nelse:\n    print('No report yet. Run: python -m src.cli evaluate-retrieval --questions evaluation/questions_dev.jsonl')"),
            markdown("## How to interpret the three retrieval metrics\n\n- **Recall@5:** Did the correct document appear anywhere in the first five results? Higher is better.\n- **MRR:** How near the top did the first correct document appear? A correct result at rank 1 earns 1.0; at rank 2 it earns 0.5.\n- **Gold page hit@5:** When a gold page is supplied, did a retrieved chunk from the correct document include one of those pages? This measures retrieval, not whether the final answer cited correctly.\n\nDo not improve a model based on the held-out test set. Make changes using development questions, freeze the choices, then run the test set once."),
            markdown("## Next step\n\nRun the same development questions with `--rerank`, compare the reports, and record why you kept or rejected reranking. Then test failure cases one by one, not only the average score."),
        ],
    )


if __name__ == "__main__":
    build_parsed_document_notebook()
    build_evaluation_notebook()
    print("Created learning notebooks in", NOTEBOOKS)
