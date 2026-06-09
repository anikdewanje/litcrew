"""SQLite blackboard for the litcrew literature review pipeline."""
import sqlite3
import json
from pathlib import Path
from typing import Optional

DB_PATH = Path("data/litcrew.db")


SCHEMA = """
CREATE TABLE IF NOT EXISTS papers (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    openalex_id     TEXT UNIQUE,
    doi             TEXT,
    title           TEXT NOT NULL,
    authors         TEXT,
    year            INTEGER,
    venue           TEXT,
    abstract        TEXT,
    cluster         TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'candidate',
    relevance_score REAL,
    triage_reason   TEXT,
    is_comparison   INTEGER DEFAULT 0,
    pdf_path        TEXT,
    added_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS notes (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    paper_id             INTEGER NOT NULL REFERENCES papers(id),
    problem              TEXT,
    method               TEXT,
    finding              TEXT,
    limitations          TEXT,
    relevance_to_thesis  TEXT,
    key_quotes           TEXT,
    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS events (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    agent     TEXT,
    action    TEXT,
    paper_id  INTEGER,
    payload   TEXT,
    ts        TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_papers_cluster ON papers(cluster);
CREATE INDEX IF NOT EXISTS idx_papers_status  ON papers(status);
CREATE INDEX IF NOT EXISTS idx_papers_score   ON papers(relevance_score);
"""


def get_conn() -> sqlite3.Connection:
    """Return a connection with row factory set to dict-like rows."""
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Create tables and indexes if they don't exist. Idempotent."""
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()
    print(f"OK litcrew database initialized at {DB_PATH.resolve()}")


def log_event(agent: str, action: str, paper_id: Optional[int] = None,
              payload: Optional[dict] = None) -> None:
    """Append an audit event."""
    conn = get_conn()
    conn.execute(
        "INSERT INTO events(agent, action, paper_id, payload) VALUES (?, ?, ?, ?)",
        (agent, action, paper_id, json.dumps(payload or {}))
    )
    conn.commit()
    conn.close()


def stats() -> dict:
    """Return counts by cluster and status — useful for `litcrew status`."""
    conn = get_conn()
    rows = conn.execute(
        "SELECT cluster, status, COUNT(*) AS n FROM papers GROUP BY cluster, status"
    ).fetchall()
    total_papers = conn.execute("SELECT COUNT(*) FROM papers").fetchone()[0]
    total_notes = conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
    conn.close()
    return {
        "total_papers": total_papers,
        "total_notes": total_notes,
        "by_cluster_status": [dict(r) for r in rows],
    }

def add_paper(openalex_id: str, title: str, authors: str, year: int,
              cluster: str, venue: str = "", abstract: str = "",
              doi: str = "") -> Optional[int]:
    """Insert a paper if not already present. Returns paper_id or None if duplicate."""
    conn = get_conn()
    try:
        cur = conn.execute(
            """INSERT OR IGNORE INTO papers
               (openalex_id, doi, title, authors, year, venue, abstract, cluster)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (openalex_id, doi, title, authors, year, venue, abstract, cluster)
        )
        conn.commit()
        if cur.rowcount == 0:
            return None  # already existed
        return cur.lastrowid
    finally:
        conn.close()


def get_candidates(cluster: str = None, limit: int = 100) -> list[dict]:
    """Fetch papers with status='candidate', optionally filtered by cluster."""
    conn = get_conn()
    q = """SELECT id, title, authors, year, venue, abstract, cluster
           FROM papers WHERE status='candidate'"""
    params = []
    if cluster:
        q += " AND cluster=?"
        params.append(cluster)
    q += " ORDER BY id LIMIT ?"
    params.append(limit)
    rows = [dict(r) for r in conn.execute(q, params).fetchall()]
    conn.close()
    return rows


def update_triage(paper_id: int, status: str, score: float,
                  reason: str, is_comparison: bool = False) -> None:
    """Persist a triage decision for a paper."""
    conn = get_conn()
    conn.execute(
        """UPDATE papers
           SET status=?, relevance_score=?, triage_reason=?, is_comparison=?
           WHERE id=?""",
        (status, score, reason, 1 if is_comparison else 0, paper_id)
    )
    conn.commit()
    conn.close()
    log_event("triage", "triaged", paper_id, {
        "status": status, "score": score, "is_comparison": is_comparison
    })


def get_papers_to_read(cluster: str = None, limit: int = 15) -> list[dict]:
    """Fetch top-scored 'keep' papers that haven't been read yet."""
    conn = get_conn()
    q = """SELECT id, openalex_id, doi, title, authors, year, venue,
                  abstract, cluster, relevance_score, is_comparison
           FROM papers
           WHERE status='keep'"""
    params = []
    if cluster:
        q += " AND cluster=?"
        params.append(cluster)
    q += " ORDER BY is_comparison DESC, relevance_score DESC LIMIT ?"
    params.append(limit)
    rows = [dict(r) for r in conn.execute(q, params).fetchall()]
    conn.close()
    return rows


def update_pdf_path(paper_id: int, pdf_path: str) -> None:
    conn = get_conn()
    conn.execute("UPDATE papers SET pdf_path=? WHERE id=?", (pdf_path, paper_id))
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print(stats())