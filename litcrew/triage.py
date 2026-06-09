"""Triage agent: scores candidate papers by relevance to the thesis."""
import os
import json
from pathlib import Path
from dotenv import load_dotenv
from crewai import Agent, Task, Crew, Process, LLM
from pydantic import BaseModel, Field

from litcrew.db import get_candidates, update_triage, log_event, stats

load_dotenv()

RUBRIC_PATH = Path("litcrew/prompts/triage_rubric.md")


class TriageDecision(BaseModel):
    """Structured output the agent must produce for each paper."""
    paper_id: int
    score: float = Field(ge=0, le=10)
    status: str = Field(pattern="^(keep|maybe|discard)$")
    is_comparison: bool = False
    reason: str = Field(max_length=300)


class TriageBatch(BaseModel):
    decisions: list[TriageDecision]


def build_triage_agent() -> Agent:
    """Construct the triage agent with the rubric loaded as backstory context."""
    rubric = RUBRIC_PATH.read_text(encoding="utf-8")

    llm = LLM(
        model="glm-5:cloud",
        base_url=os.getenv("OLLAMA_BASE_URL"),
        temperature=0.1,  # low — we want consistent judgments
    )

    return Agent(
        role="Academic Relevance Triage Specialist",
        goal=(
            "Score each paper 0-10 for relevance to the thesis described in the rubric. "
            "Return a JSON list of decisions, one per paper. Be strict but fair. "
            "Always return valid JSON matching the required schema."
        ),
        backstory=(
            "You are a meticulous PhD student who has read thousands of abstracts "
            "and can spot relevance in seconds. You apply this rubric consistently:\n\n"
            f"{rubric}"
        ),
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )


def triage_batch(papers: list[dict], agent: Agent) -> list[TriageDecision]:
    """Send a batch of papers to the agent and parse decisions."""
    # Format papers as a numbered list the agent can reason over
    paper_list = "\n\n".join(
        f"PAPER ID {p['id']}\n"
        f"Title: {p['title']}\n"
        f"Authors: {p['authors']}\n"
        f"Year: {p['year']}\n"
        f"Venue: {p['venue']}\n"
        f"Cluster (assigned by search): {p['cluster']}\n"
        f"Abstract: {p['abstract'][:1200] if p['abstract'] else '(no abstract)'}"
        for p in papers
    )

    task = Task(
        description=(
            f"Triage the following {len(papers)} papers using the rubric in your backstory.\n\n"
            f"For EACH paper, output a JSON object with:\n"
            f"  - paper_id (int, exactly as given)\n"
            f"  - score (float 0-10)\n"
            f"  - status ('keep', 'maybe', or 'discard')\n"
            f"  - is_comparison (bool — true if it's a direct architecture comparison point)\n"
            f"  - reason (one sentence, max 25 words)\n\n"
            f"Return ONLY a JSON object of the form:\n"
            f'{{"decisions": [{{...}}, {{...}}, ...]}}\n'
            f"with one entry per paper. No prose, no markdown fences, no explanation outside JSON.\n\n"
            f"PAPERS:\n\n{paper_list}"
        ),
        expected_output=(
            "A JSON object with a 'decisions' key containing a list of triage decisions, "
            "one per paper, matching the schema above."
        ),
        agent=agent,
        output_pydantic=TriageBatch,
    )

    crew = Crew(agents=[agent], tasks=[task], process=Process.sequential, verbose=False)
    result = crew.kickoff()

    # CrewAI returns the parsed pydantic model on the result
    if hasattr(result, "pydantic") and result.pydantic:
        return result.pydantic.decisions

    # Fallback: parse raw output
    raw = str(result)
    # strip markdown fences if present
    raw = raw.replace("```json", "").replace("```", "").strip()
    parsed = TriageBatch(**json.loads(raw))
    return parsed.decisions


def run_triage(cluster: str = None, batch_size: int = 10, limit: int = None) -> None:
    """Triage candidate papers, optionally filtered by cluster."""
    candidates = get_candidates(cluster=cluster, limit=limit or 10000)
    if not candidates:
        print("No candidate papers found.")
        return

    print(f"Triaging {len(candidates)} papers" +
          (f" in cluster '{cluster}'" if cluster else "") +
          f" in batches of {batch_size}...")

    agent = build_triage_agent()
    counts = {"keep": 0, "maybe": 0, "discard": 0, "comparison": 0, "errors": 0}

    for i in range(0, len(candidates), batch_size):
        batch = candidates[i:i + batch_size]
        batch_num = i // batch_size + 1
        total_batches = (len(candidates) + batch_size - 1) // batch_size
        print(f"\nBatch {batch_num}/{total_batches} ({len(batch)} papers)...")

        try:
            decisions = triage_batch(batch, agent)
        except Exception as e:
            print(f"  ERROR in batch: {e}")
            log_event("triage", "batch_error", payload={"error": str(e), "batch": batch_num})
            counts["errors"] += len(batch)
            continue

        seen_ids = set()
        for d in decisions:
            if d.paper_id in seen_ids:
                continue
            seen_ids.add(d.paper_id)
            update_triage(
                paper_id=d.paper_id,
                status=d.status,
                score=d.score,
                reason=d.reason,
                is_comparison=d.is_comparison,
            )
            counts[d.status] += 1
            if d.is_comparison:
                counts["comparison"] += 1

        # Show a couple of decisions per batch as sanity check
        for d in decisions[:2]:
            tag = " [COMPARISON]" if d.is_comparison else ""
            print(f"  [{d.paper_id}] {d.status:7s} {d.score:.1f}{tag}  {d.reason[:90]}")

    print(f"\n{'='*70}")
    print(f"Triage complete. keep={counts['keep']}  maybe={counts['maybe']}  "
          f"discard={counts['discard']}  comparison={counts['comparison']}  "
          f"errors={counts['errors']}")
    print(f"{'='*70}")


if __name__ == "__main__":
    import sys
    cluster = sys.argv[1] if len(sys.argv) > 1 else None
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else None
    run_triage(cluster=cluster, limit=limit)