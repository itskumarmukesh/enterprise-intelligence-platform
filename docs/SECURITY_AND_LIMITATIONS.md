# Security and Limitations

## Current safeguards

- Raw documents and secrets are ignored by Git.
- `.dockerignore` prevents a local `.env`, raw documents, databases, and
  generated retrieval data from being copied into a Docker build context.
- The financial database is opened read-only from the query layer.
- SQL validation permits only a single `SELECT` statement against `company_metrics`.
- Citations come from source metadata stored during ingestion.

## Production work still required

- User authentication and role-based document permissions
- Encryption, secret management and audit logging
- Document retention and deletion policies
- Content safety controls and rate limits
- Monitoring for retrieval drift and model-quality changes
- Human review for high-impact financial or legal decisions

## Data limitations

- The corpus covers one company and selected reporting periods.
- PDF parsing or OCR errors can affect extracted text.
- SEC XBRL concepts can vary across companies and filings.
- Valid `[Source N]` markers check citation numbers, not whether the model's
  words are fully supported. Human review and answer evaluation are required.
- The platform summarizes evidence; it does not provide financial advice.
