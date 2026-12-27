import secrets

from pgvector.psycopg import register_vector
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from . import config

SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS settings (key text PRIMARY KEY, value text NOT NULL);
CREATE TABLE IF NOT EXISTS workspaces (
  id text PRIMARY KEY, created timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS documents (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  workspace text REFERENCES workspaces ON DELETE CASCADE,  -- NULL: sample document everyone sees
  title text NOT NULL, filename text NOT NULL, sha256 text NOT NULL,
  roles text[] NOT NULL, data bytea NOT NULL,
  status text NOT NULL DEFAULT 'queued', done int NOT NULL DEFAULT 0, total int NOT NULL DEFAULT 0,
  pages int NOT NULL DEFAULT 0, ocr_pages int NOT NULL DEFAULT 0, error text,
  created timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS chunks (
  id bigserial PRIMARY KEY,
  document uuid NOT NULL REFERENCES documents ON DELETE CASCADE,
  page int NOT NULL, section text NOT NULL, text text NOT NULL, lines jsonb NOT NULL,
  words tsvector NOT NULL, embedding vector(384) NOT NULL);
CREATE INDEX IF NOT EXISTS chunks_words ON chunks USING gin (words);
CREATE INDEX IF NOT EXISTS chunks_document ON chunks (document);
CREATE TABLE IF NOT EXISTS answers (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  workspace text NOT NULL REFERENCES workspaces ON DELETE CASCADE,
  role text NOT NULL, question text NOT NULL, mode text NOT NULL, found boolean NOT NULL,
  body jsonb NOT NULL, trace jsonb NOT NULL, feedback int,
  created timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS llm_usage (
  day date PRIMARY KEY DEFAULT current_date, answers int NOT NULL DEFAULT 0);
"""

pool = ConnectionPool(
    config.DATABASE_URL, min_size=1, max_size=4, open=False,
    kwargs={"row_factory": dict_row, "autocommit": True}, configure=register_vector,
    check=ConnectionPool.check_connection,
)


def start() -> None:
    import psycopg

    with psycopg.connect(config.DATABASE_URL, autocommit=True) as conn:
        conn.execute(SCHEMA)
        conn.execute("INSERT INTO settings VALUES ('cookie_key', %s) ON CONFLICT DO NOTHING",
                     (secrets.token_hex(32),))
    pool.open(wait=True, timeout=30)


def rows(sql: str, args=()) -> list[dict]:
    with pool.connection() as conn:
        cur = conn.execute(sql, args)
        return cur.fetchall() if cur.description else []


def row(sql: str, args=()) -> dict | None:
    found = rows(sql, args)
    return found[0] if found else None
