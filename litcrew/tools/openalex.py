"""OpenAlex API client. Free, no key required.

Docs: https://docs.openalex.org/
"""
import os
import time
import requests
from typing import Iterator
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://api.openalex.org/works"
EMAIL = os.getenv("OPENALEX_EMAIL", "")


def _reconstruct_abstract(inverted_index: dict) -> str:
    """OpenAlex stores abstracts as inverted indices (word -> [positions]).
    Reconstruct readable text."""
    if not inverted_index:
        return ""
    positions = [(pos, word) for word, ps in inverted_index.items() for pos in ps]
    positions.sort()
    return " ".join(word for _, word in positions)


def search(query: str, from_year: int = 2015, per_page: int = 25,
           max_results: int = 25) -> Iterator[dict]:
    """Search OpenAlex and yield normalized paper records.

    Args:
        query: Search string. OpenAlex supports boolean operators in quotes,
               e.g. '"multi-agent system" AND evacuation'.
        from_year: Earliest publication year to include.
        per_page: Page size (max 200).
        max_results: Hard cap on results returned across all pages.

    Yields:
        Dict with keys: openalex_id, doi, title, authors, year, venue, abstract.
    """
    params = {
        "search": query,
        "per-page": min(per_page, 200),
        "filter": f"from_publication_date:{from_year}-01-01,type:article",
        "sort": "relevance_score:desc",
    }
    if EMAIL:
        params["mailto"] = EMAIL

    url = BASE_URL
    yielded = 0

    while url and yielded < max_results:
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        for work in data.get("results", []):
            if yielded >= max_results:
                return

            authors = ", ".join(
                a["author"]["display_name"]
                for a in work.get("authorships", [])[:5]
            )
            venue = ""
            if work.get("primary_location") and work["primary_location"].get("source"):
                venue = work["primary_location"]["source"].get("display_name", "")

            yield {
                "openalex_id": work["id"].split("/")[-1],  # e.g. "W2741809807"
                "doi": (work.get("doi") or "").replace("https://doi.org/", ""),
                "title": work.get("title", "") or "",
                "authors": authors,
                "year": work.get("publication_year") or 0,
                "venue": venue,
                "abstract": _reconstruct_abstract(work.get("abstract_inverted_index")),
            }
            yielded += 1

        # Pagination: OpenAlex uses cursor pagination via `next_cursor`
        next_cursor = data.get("meta", {}).get("next_cursor")
        if next_cursor and yielded < max_results:
            params["cursor"] = next_cursor
            params.pop("page", None)
            time.sleep(0.1)  # be polite
        else:
            url = None


if __name__ == "__main__":
    # Smoke test
    print("Testing OpenAlex search with 5 results for 'multi-agent evacuation'...")
    for i, paper in enumerate(search("multi-agent evacuation", max_results=5), 1):
        print(f"\n[{i}] {paper['year']} — {paper['title'][:90]}")
        print(f"    {paper['authors'][:80]}")
        print(f"    {paper['abstract'][:150]}...")