"""Sync 'keep' papers to a Zotero library with cluster tags."""
import os
from pathlib import Path
from dotenv import load_dotenv
from pyzotero import zotero

from litcrew.db import get_conn, log_event

load_dotenv()


def get_zotero_client():
    api_key = os.getenv("ZOTERO_API_KEY")
    user_id = os.getenv("ZOTERO_USER_ID")
    if not api_key or not user_id:
        raise SystemExit(
            "ZOTERO_API_KEY and ZOTERO_USER_ID must be set in .env"
        )
    return zotero.Zotero(user_id, "user", api_key)


def fetch_papers_to_sync(only_kept: bool = True, only_unsynced: bool = True) -> list[dict]:
    """Pull papers from the DB. By default, only 'keep' or 'read' papers
    that haven't been pushed to Zotero yet."""
    conn = get_conn()
    q = """SELECT id, openalex_id, doi, title, authors, year, venue,
                  abstract, cluster, status, relevance_score,
                  is_comparison, triage_reason
           FROM papers WHERE 1=1"""
    if only_kept:
        q += " AND status IN ('keep', 'read')"
    rows = [dict(r) for r in conn.execute(q).fetchall()]
    conn.close()

    if only_unsynced:
        # Filter to those without a sync event yet
        synced_ids = _get_synced_paper_ids()
        rows = [r for r in rows if r["id"] not in synced_ids]

    return rows


def _get_synced_paper_ids() -> set[int]:
    """Return set of paper_ids already pushed to Zotero (per event log)."""
    conn = get_conn()
    rows = conn.execute(
        "SELECT DISTINCT paper_id FROM events WHERE agent='zotero' AND action='synced'"
    ).fetchall()
    conn.close()
    return {r[0] for r in rows if r[0] is not None}


def build_zotero_item(paper: dict) -> dict:
    """Convert a litcrew paper row to a Zotero journalArticle item."""
    # Parse authors string back into list of {firstName, lastName}
    creators = []
    for full in (paper["authors"] or "").split(","):
        full = full.strip()
        if not full:
            continue
        parts = full.split()
        if len(parts) == 1:
            creators.append({"creatorType": "author", "lastName": parts[0],
                             "firstName": ""})
        else:
            creators.append({"creatorType": "author",
                             "lastName": parts[-1],
                             "firstName": " ".join(parts[:-1])})

    tags = [
        {"tag": f"#{paper['cluster']}"},
        {"tag": "litcrew"},
    ]
    if paper.get("is_comparison"):
        tags.append({"tag": "comparison-point"})
    if paper.get("status") == "read":
        tags.append({"tag": "litcrew-read"})

    return {
        "itemType": "journalArticle",
        "title": paper["title"] or "(no title)",
        "creators": creators,
        "abstractNote": paper.get("abstract") or "",
        "publicationTitle": paper.get("venue") or "",
        "date": str(paper.get("year")) if paper.get("year") else "",
        "DOI": paper.get("doi") or "",
        "url": f"https://openalex.org/{paper['openalex_id']}" if paper.get("openalex_id") else "",
        "tags": tags,
        "extra": (
            f"litcrew_id: {paper['id']}\n"
            f"relevance_score: {paper.get('relevance_score')}\n"
            f"triage_reason: {paper.get('triage_reason') or ''}"
        ),
    }


def sync(dry_run: bool = False) -> None:
    papers = fetch_papers_to_sync()
    if not papers:
        print("No new papers to sync.")
        return

    print(f"Syncing {len(papers)} papers to Zotero...")
    if dry_run:
        for p in papers[:5]:
            print(f"  [DRY] {p['cluster']:30s} — {p['title'][:80]}")
        print(f"  ... and {len(papers) - 5} more")
        return

    zot = get_zotero_client()

    # Zotero accepts up to 50 items per create_items call
    batch_size = 50
    succeeded = 0
    failed = 0

    for i in range(0, len(papers), batch_size):
        chunk = papers[i:i + batch_size]
        items = [build_zotero_item(p) for p in chunk]

        try:
            resp = zot.create_items(items)
        except Exception as e:
            print(f"  Batch {i//batch_size + 1} failed: {e}")
            failed += len(chunk)
            continue

        # Zotero returns a dict with 'successful' and 'failed' subdicts keyed by index
        successful = resp.get("successful", {})
        for idx_str, item in successful.items():
            idx = int(idx_str)
            paper_id = chunk[idx]["id"]
            zotero_key = item.get("key", "")
            log_event("zotero", "synced", paper_id, {"zotero_key": zotero_key})
            succeeded += 1

        for idx_str, err in resp.get("failed", {}).items():
            idx = int(idx_str)
            paper_id = chunk[idx]["id"]
            print(f"  Failed: paper_id={paper_id} — {err}")
            log_event("zotero", "sync_failed", paper_id, {"error": str(err)})
            failed += 1

        print(f"  Batch {i//batch_size + 1}: {len(successful)} ok, "
              f"{len(resp.get('failed', {}))} failed")

    print(f"\nDone. Synced {succeeded}, failed {failed}.")


if __name__ == "__main__":
    import sys
    dry = "--dry-run" in sys.argv
    sync(dry_run=dry)