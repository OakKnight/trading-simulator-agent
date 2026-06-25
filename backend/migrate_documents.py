#!/usr/bin/env python3
"""Migration: create user_documents + document_chunks tables.

Run ONCE after pulling Phase 2.0 changes to add the missing tables
without affecting any existing data.  Idempotent — safe to re-run.

Why raw SQL instead of SQLAlchemy create_all?
  The existing `users` table has INT UNSIGNED PKs, but SQLAlchemy's
  Column(Integer, ...) generates plain INTEGER, which causes MySQL
  FK type mismatch error 3780.  Raw SQL matches the exact unsigned
  type the FK points to.

Usage:  uv run python migrate_documents.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import text
from app.database import engine


_USER_DOCUMENTS_SQL = """
CREATE TABLE IF NOT EXISTS user_documents (
    document_id  INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    user_id      INT UNSIGNED  NOT NULL,
    filename     VARCHAR(255)  NOT NULL,
    file_type    VARCHAR(10)   NOT NULL,
    file_size    INT           NOT NULL,
    file_path    VARCHAR(500)  NOT NULL,
    chunk_count  INT           NOT NULL DEFAULT 0,
    status       ENUM('processing', 'completed', 'error')
                               NOT NULL DEFAULT 'processing',
    error_message TEXT,
    created_at   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP
                               ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (document_id),
    FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
"""

_DOCUMENT_CHUNKS_SQL = """
CREATE TABLE IF NOT EXISTS document_chunks (
    chunk_id        INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    document_id     INT UNSIGNED  NOT NULL,
    chunk_index     INT           NOT NULL,
    content_preview VARCHAR(200),
    token_count     INT           NOT NULL DEFAULT 0,
    qdrant_point_id VARCHAR(100),
    created_at      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (chunk_id),
    FOREIGN KEY (document_id)
        REFERENCES user_documents (document_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
"""


if __name__ == "__main__":
    with engine.connect() as conn:
        conn.execute(text(_USER_DOCUMENTS_SQL))
        conn.execute(text(_DOCUMENT_CHUNKS_SQL))
        conn.commit()
    print("Migration complete: user_documents + document_chunks created (or already existed).")
