"""Run searches across all clusters and populate the blackboard."""
from litcrew.db import init_db, add_paper, log_event, stats
from litcrew.tools.openalex import search as openalex_search
from litcrew.clusters import CLUSTERS


def run_cluster(cluster_name: str, cluster_cfg: dict) -> dict:
    """Run all queries for a single cluster. Returns counts."""
    print(f"\n{'='*70}")
    print(f"Cluster: {cluster_name}")
    print(f"  {cluster_cfg['description']}")
    print(f"{'='*70}")

    added = 0
    skipped = 0

    for query in cluster_cfg["queries"]:
        print(f"\n  Query: {query}")
        max_n = cluster_cfg.get("max_per_query", 25)
        try:
            results = list(openalex_search(query, max_results=max_n))
        except Exception as e:
            print(f"    ERROR: {e}")
            continue

        for paper in results:
            if not paper["title"]:
                continue
            paper_id = add_paper(
                openalex_id=paper["openalex_id"],
                doi=paper["doi"],
                title=paper["title"],
                authors=paper["authors"],
                year=paper["year"],
                venue=paper["venue"],
                abstract=paper["abstract"],
                cluster=cluster_name,
            )
            if paper_id:
                added += 1
            else:
                skipped += 1

        print(f"    Found {len(results)}  |  Added {added}  Skipped (dupe) {skipped}")

    log_event("search", "cluster_complete", payload={
        "cluster": cluster_name, "added": added, "skipped": skipped
    })
    return {"added": added, "skipped": skipped}


def run_all(only: list[str] = None) -> None:
    """Run search across all clusters (or only the named ones)."""
    init_db()
    totals = {"added": 0, "skipped": 0}

    for name, cfg in CLUSTERS.items():
        if only and name not in only:
            continue
        result = run_cluster(name, cfg)
        totals["added"] += result["added"]
        totals["skipped"] += result["skipped"]

    print(f"\n{'='*70}")
    print(f"DONE. Total added: {totals['added']}  |  Total dupes skipped: {totals['skipped']}")
    print(f"{'='*70}")
    print("\nDatabase stats:")
    for row in stats()["by_cluster_status"]:
        print(f"  {row['cluster']:30s}  {row['status']:12s}  {row['n']:4d}")


if __name__ == "__main__":
    import sys
    only = sys.argv[1:] if len(sys.argv) > 1 else None
    run_all(only=only)