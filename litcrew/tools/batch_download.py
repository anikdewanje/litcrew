"""Report 'keep' papers still missing a usable PDF on disk."""
from pathlib import Path
from litcrew.db import get_conn, update_pdf_path

PDF_DIR = Path("pdfs")


def get_papers_needing_pdf() -> list[dict]:
    """All 'keep' (or 'read') papers without a working pdf_path."""
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("""
        SELECT id, openalex_id, doi, title, year, cluster,
               relevance_score, is_comparison, pdf_path
        FROM papers
        WHERE status IN ('keep', 'read')
        ORDER BY is_comparison DESC, relevance_score DESC
    """).fetchall()]
    conn.close()

    needing = []
    for p in rows:
        if p.get("pdf_path") and Path(p["pdf_path"]).exists():
            continue
        default = PDF_DIR / f"{p['openalex_id']}.pdf"
        if default.exists() and default.stat().st_size > 5000:
            update_pdf_path(p["id"], str(default))
            continue
        needing.append(p)
    return needing


if __name__ == "__main__":
    missing = get_papers_needing_pdf()
    print(f"{len(missing)} keep-papers still need a PDF.")
    for p in missing:
        marker = "[CMP]" if p["is_comparison"] else "     "
        print(f"  {marker} {p['title'][:85]}")
