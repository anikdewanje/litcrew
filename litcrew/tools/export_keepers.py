"""Export all 'keep' papers as readable markdown, grouped by cluster."""
from pathlib import Path
from litcrew.db import get_conn

OUTPUT = Path("output/keepers_by_cluster.md")
CLUSTER_FILES_DIR = Path("output/by_cluster")


def fetch_keepers() -> list[dict]:
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("""
        SELECT id, openalex_id, doi, title, authors, year, venue,
               abstract, cluster, status, relevance_score, is_comparison,
               triage_reason, pdf_path
        FROM papers
        WHERE status IN ('keep', 'read')
        ORDER BY cluster, is_comparison DESC, relevance_score DESC
    """).fetchall()]
    conn.close()
    return rows


def render_paper(p: dict) -> list[str]:
    cmp = " **[COMPARISON POINT]**" if p["is_comparison"] else ""
    pdf_status = "✅ PDF available" if p.get("pdf_path") else "⚠️  No PDF"
    doi_clean = (p.get("doi") or "").replace("https://doi.org/", "")

    lines = [
        f"### {p['title']}{cmp}",
        "",
        f"- **{p['authors']}** ({p['year']}) — *{p['venue']}*",
        f"- **Relevance:** {p['relevance_score']:.1f}/10 · {pdf_status}",
        f"- **Why kept:** {p['triage_reason']}",
    ]
    if doi_clean:
        lines.append(f"- **DOI:** https://doi.org/{doi_clean}")
    lines.append(f"- **OpenAlex:** https://openalex.org/{p['openalex_id']}")
    lines.append("")
    if p.get("abstract"):
        lines.append("> " + p["abstract"].replace("\n", " "))
        lines.append("")
    return lines


def write_combined(papers: list[dict]) -> None:
    by_cluster: dict[str, list[dict]] = {}
    for p in papers:
        by_cluster.setdefault(p["cluster"], []).append(p)

    out = []
    out.append("# litcrew — kept papers by cluster")
    out.append("")
    out.append(f"Total: **{len(papers)} papers**, "
               f"{sum(1 for p in papers if p['is_comparison'])} comparison points.")
    out.append("")
    out.append("## Table of contents")
    for c in sorted(by_cluster.keys()):
        out.append(f"- [{c}](#{c}) ({len(by_cluster[c])} papers)")
    out.append("")

    for cluster in sorted(by_cluster.keys()):
        papers_c = by_cluster[cluster]
        out.append(f"## {cluster}")
        out.append("")
        out.append(f"_{len(papers_c)} papers_")
        out.append("")
        for p in papers_c:
            out.extend(render_paper(p))
        out.append("---")
        out.append("")

    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote {OUTPUT}")


def write_per_cluster(papers: list[dict]) -> None:
    """Also write one file per cluster — useful for NotebookLM
    where you might want one notebook per cluster."""
    CLUSTER_FILES_DIR.mkdir(parents=True, exist_ok=True)
    by_cluster: dict[str, list[dict]] = {}
    for p in papers:
        by_cluster.setdefault(p["cluster"], []).append(p)

    for cluster, papers_c in by_cluster.items():
        out = [f"# {cluster}", "", f"_{len(papers_c)} papers_", ""]
        for p in papers_c:
            out.extend(render_paper(p))
        path = CLUSTER_FILES_DIR / f"{cluster}.md"
        path.write_text("\n".join(out), encoding="utf-8")
        print(f"  Wrote {path}")


if __name__ == "__main__":
    papers = fetch_keepers()
    write_combined(papers)
    write_per_cluster(papers)
    print(f"\nDone. {len(papers)} papers exported.")