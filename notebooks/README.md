# Learning Notebooks

The production pipeline lives in `src/` and is exercised from the command
line. These notebooks are small learning companions, not an alternative copy
of the pipeline.

Open them in JupyterLab only after the matching Build Guide step has produced
data:

| Notebook | Open after | Why it exists |
|---|---|---|
| `01_inspect_parsed_documents.ipynb` | Step 4 | Lets you inspect page metadata and extraction quality before retrieval hides bad data. |
| `02_read_evaluation_results.ipynb` | Step 8 | Lets you read the generated evaluation report and connect each metric to the question-level evidence. |

If you change business logic, change the Python module in `src/` and add a
test. Keep notebooks for inspection, learning, and explanation. That is how
you avoid the common problem of a project that works only in one notebook's
hidden execution state.
