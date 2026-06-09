"""Generate a markdown report of papers needing manual PDF download."""
from pathlib import Path
from litcrew.db import get_conn

OUTPUT = Path("output/manual_download_needed.md")


def build_report() -> None:
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("""
        SELECT id, openalex_id, doi, title, authors, year, venue, cluster,
               relevance_score, is_comparison, triage_reason, pdf_path
        FROM papers
        WHERE status IN ('keep', 'read')
        ORDER BY is_comparison DESC, cluster, relevance_score DESC
    """).fetchall()]
    conn.close()

    missing = [r for r in rows if not r.get("pdf_path")
               or not Path(r["pdf_path"]).exists()]

    OUTPUT.parent.mkdir(exist_ok=True)
    lines = []
    lines.append("# Papers needing manual PDF download")
    lines.append("")
    lines.append(f"Generated from litcrew. **{len(missing)} papers** could not be "
                 "fetched automatically.")
    lines.append("")
    lines.append("Priority is by cluster importance and relevance score. "
                 "**Comparison-point papers (CMP) are highest priority** — these "
                 "are direct prior work the thesis defense will probe.")
    lines.append("")
    lines.append("Workflow: open the DOI link, download the PDF, "
                 "save it as `pdfs/<openalex_id>.pdf`, and re-run `python -m "
                 "litcrew.tools.batch_download` to register the path in the DB.")
    lines.append("")

    by_cluster: dict[str, list[dict]] = {}
    for r in missing:
        by_cluster.setdefault(r["cluster"], []).append(r)

    for cluster in sorted(by_cluster.keys()):
        papers = by_cluster[cluster]
        lines.append(f"## {cluster} ({len(papers)} papers)")
        lines.append("")
        for p in papers:
            cmp = " **[CMP]**" if p["is_comparison"] else ""
            lines.append(f"### {p['title']}{cmp}")
            lines.append("")
            lines.append(f"- **Authors:** {p['authors']}")
            lines.append(f"- **Year:** {p['year']} — *{p['venue']}*")
            lines.append(f"- **Score:** {p['relevance_score']:.1f}")
            lines.append(f"- **Triage reason:** {p['triage_reason']}")
            if p["doi"]:
                doi_clean = p["doi"].replace("https://doi.org/", "")
                lines.append(f"- **DOI:** [{doi_clean}](https://doi.org/{doi_clean})")
            lines.append(f"- **OpenAlex:** "
                         f"[{p['openalex_id']}](https://openalex.org/{p['openalex_id']})")
            lines.append(f"- **Save as:** `pdfs/{p['openalex_id']}.pdf`")
            lines.append("")

    OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUTPUT} — {len(missing)} papers listed.")


if __name__ == "__main__":
    build_report()