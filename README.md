# Asistente de documentos

Ask questions about PDF manuals and get answers that cite the exact line and page.
Concept demo by PyTech Digital. The sample company and its documents are invented.

- **Read**: PDFium keeps the position of every line; pages without text go through Tesseract OCR.
- **Index**: PostgreSQL with pgvector, `multilingual-e5-small` vectors computed on the server's CPU.
- **Search**: by meaning and by exact words, merged by rank; role permission is part of the SQL.
- **Answer**: Claude with citations. An answer without a citation is not shown.
- **Measure**: every question is logged, and 20 fixed questions form an acceptance test.

## Run it

    docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=rag pgvector/pgvector:pg18
    docker build -t asistente . && docker run --network host -e COOKIE_SECURE=0 -e ANTHROPIC_API_KEY asistente

| Variable | Meaning |
|---|---|
| `DATABASE_URL` | PostgreSQL address |
| `ANTHROPIC_API_KEY` | Without it the service shows the closest passage instead of writing an answer |
| `LLM_MODEL`, `LLM_EFFORT` | Default `claude-opus-5-6`, `low` |
| `LLM_ANSWERS_PER_DAY` | Daily spending cap, default 100 answers for all visitors together |

Tests: `PYTHONPATH=. pytest`. Sample PDFs: `python scripts/make_seed.py`.
