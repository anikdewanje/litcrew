# litcrew

An agentic pipeline for the literature review of a master's thesis on
**Database-Centric Agentic Architecture for Evacuation Coordination**.

`litcrew` automates the search → triage → read → annotate → export loop
for academic papers, using [CrewAI](https://github.com/crewAIInc/crewAI)
agents backed by a local Ollama model and a SQLite "blackboard" that all
agents read from and write to.

## Thesis context

- **Title:** Database-Centric Agentic Architecture for Evacuation Coordination
- **Research question:** How can a database-centric agentic architecture for
  evacuation coordination be designed and implemented such that, compared
  to a workflow-based baseline, it improves decision quality, response
  time, and replanning capability?
- **Scenario:** Hamburg storm surge, evacuating a 300-resident nursing home
  with 8 organizational agents (LangGraph + PostgreSQL event log) versus a
  plain-Python workflow baseline.

The full scoring rubric lives in
[`litcrew/prompts/triage_rubric.md`](litcrew/prompts/triage_rubric.md)
and is loaded as agent backstory so every decision is grounded in the
thesis scope.

## Pipeline at a glance

```
OpenAlex search ──▶ SQLite blackboard ──▶ Triage agent (LLM)
                                            │
                                            ▼
                                       PDF fetcher
                                            │
                                            ▼
                                  Reading / notes agent
                                            │
                                            ▼
                          Markdown export ──▶ Zotero sync
```

All agents share `data/litcrew.db` (papers, notes, events) and
`litcrew/prompts/triage_rubric.md` (the thesis-specific rubric).

## Repository layout

```
litcrew/
├── litcrew/
│   ├── clusters.py        # Thesis-specific cluster definitions + search queries
│   ├── db.py              # SQLite schema + query helpers (the "blackboard")
│   ├── search.py          # OpenAlex search → insert into the DB
│   ├── triage.py          # CrewAI agent that scores candidate papers
│   ├── prompts/
│   │   └── triage_rubric.md
│   └── tools/
│       ├── openalex.py         # OpenAlex API client
│       ├── batch_download.py   # PDF downloader
│       ├── report_missing_pdfs.py
│       ├── zotero_sync.py      # Push kept papers to a Zotero library
│       └── export_keepers.py   # Markdown reports grouped by cluster
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Setup

1. **Clone and create a virtual environment**

   ```bash
   git clone https://github.com/<your-username>/litcrew.git
   cd litcrew
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure environment variables**

   ```bash
   cp .env.example .env
   # then edit .env with your values
   ```

   See [Environment variables](#environment-variables) below.

3. **Initialize the database**

   ```bash
   python -m litcrew.db
   ```

   This creates `data/litcrew.db` with the `papers`, `notes`, and `events`
   tables. (The file itself is gitignored.)

4. **Start Ollama** (if running locally)

   ```bash
   ollama serve
   # in another shell, pull a model
   ollama pull llama3.1
   ```

   Or use any OpenAI-compatible endpoint by pointing `OLLAMA_BASE_URL`
   at it.

## Environment variables

| Variable           | Required | Purpose                                                                 |
| ------------------ | -------- | ----------------------------------------------------------------------- |
| `OLLAMA_BASE_URL`  | yes      | OpenAI-compatible endpoint for the triage LLM.                          |
| `OLLAMA_API_KEY`   | no       | Only needed for Ollama Cloud models; leave empty for local models.      |
| `OPENALEX_EMAIL`   | no       | Puts you in OpenAlex's "polite pool" with higher rate limits.           |
| `ZOTERO_API_KEY`   | no       | Required only for `python -m litcrew.tools.zotero_sync`.                |
| `ZOTERO_USER_ID`   | no       | Required only for `python -m litcrew.tools.zotero_sync`.                |

Real `.env` values are **never** committed; only `.env.example` is
tracked.

## Usage

Each step is a standalone CLI that you can run independently.

```bash
# 1. Search OpenAlex with the cluster queries and insert results
python -m litcrew.search                       # all clusters
python -m litcrew.search "langgraph-agentic"    # one cluster

# 2. Triage candidates with the LLM agent
python -m litcrew.triage                       # all clusters
python -m litcrew.triage "event-sourcing-coordination"

# 3. Fetch PDFs for the kept papers
python -m litcrew.tools.batch_download

# 4. Export Markdown reports grouped by cluster
python -m litcrew.tools.export_keepers

# 5. (Optional) Push kept papers into a Zotero library
python -m litcrew.tools.zotero_sync
```

Outputs land in `output/by_cluster/<cluster>.md` and are gitignored.
The `events` table in the SQLite DB logs every agent action for
auditability.

## Design notes

- **Blackboard pattern:** `litcrew.db` is a single SQLite file every
  module reads and writes. There is no message bus between agents —
  they communicate by reading the same rows. This mirrors the
  append-only event-log substrate the thesis itself proposes.
- **Thesis-tuned clusters:** `litcrew/clusters.py` is the only file
  that encodes the research question. Edit queries there to retarget
  the pipeline.
- **No silent drops:** every batch error and every triage decision is
  recorded in the `events` table.

## Roadmap

- [ ] Reading agent that writes structured `notes` rows from PDF text
- [ ] Replacement of the SQLite blackboard with PostgreSQL + LISTEN/NOTIFY
      (the same substrate the thesis proposes) for end-to-end realism
- [ ] Eval harness over the `evaluation-metrics-coordination` cluster

## License

[MIT](LICENSE)

## Citation

If you use `litcrew` in your own thesis or paper, a citation is
appreciated but not required. Suggested form:

> Anik Dewanje. *litcrew — an agentic literature-review pipeline for a
> database-centric evacuation coordination thesis.* 2026.
> https://github.com/<your-username>/litcrew
