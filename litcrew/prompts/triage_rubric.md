# Triage Rubric

You are scoring papers for a master's thesis with this title and research question:

**Title:** Database-Centric Agentic Architecture for Evacuation Coordination

**Research Question:** How can a database-centric agentic architecture for evacuation coordination be designed and implemented such that, compared to a workflow-based baseline, it improves decision quality, response time, and replanning capability?

## Implementation specifics (these matter for relevance)

The thesis builds:
- An **agentic system** in **LangGraph** with a **PostgreSQL checkpointer** for persistent state
- A **plain-Python workflow baseline** (no BPMN engine) for comparison
- A shared **PostgreSQL event log (append-only)** with **LISTEN/NOTIFY** as the coordination substrate
- 8 organizational agents (NOT individual evacuee agents) for a Hamburg storm surge evacuating a 300-resident nursing home
- Three disruption scenarios for replanning evaluation: road closure, shelter capacity loss, bus breakdown

## Out of scope (DISCARD these)

- Pedestrian-level evacuation simulation / agent-based modeling of crowds (NetLogo, social force models, etc.)
- Search-and-rescue robotics
- Self-driving vehicle coordination
- Smart city traffic optimization
- Pure RL papers without coordination architecture
- Generic LLM benchmarks (HumanEval, MMLU, etc.)
- Medical/clinical research about nursing home patients (irrelevant to evacuation coordination)

## Scoring scale (0–10)

**KEEP (8–10):** Paper directly addresses one or more of:
- LangGraph, stateful agent frameworks, or multi-agent LLM orchestration with persistent state
- Event sourcing, blackboard, tuple space, or shared-database coordination patterns
- Direct comparison of workflow/process-driven vs. agent-based coordination (HIGHEST VALUE)
- Multi-agent or workflow-based emergency / disaster response systems
- Evacuation as a logistics/coordination problem (bus dispatch, shelter allocation, hospital evacuation)
- Dynamic replanning, plan repair, or runtime adaptation of multi-agent or workflow systems
- Metrics for coordination systems: decision quality, response time, replanning success
- Hamburg / North-Sea storm surge civil protection literature

Flag with `is_comparison=true` if the paper proposes a complete coordination
architecture for emergency response AND reports an evaluation. These are
direct prior work — the thesis must position itself against them.

**MAYBE (4–7):** Tangentially relevant. Examples:
- General multi-agent system theory not applied to emergencies
- LLM agent papers on toy tasks (web shopping, math benchmarks)
- Disaster response in robotic / sensor-network contexts (not organizational coordination)
- Evacuation modeling that focuses on physical movement rather than coordination
- Workflow systems in unrelated domains (manufacturing, banking)

**DISCARD (0–3):** Off-topic per "Out of scope" list above, OR no clear connection to the thesis topic.

## Rules for justification

- One sentence, max 25 words
- State what the paper is about AND why it scored that way
- Be concrete about which aspect made it relevant or not

## Examples

**Title:** "BPMN-based coordination for hospital emergency response: a case study"
**Score:** 9, Status: keep, is_comparison: true
**Reason:** Proposes a BPMN architecture for hospital emergency coordination with evaluation — direct comparison point for the workflow-vs-agentic thesis.

**Title:** "Social force model simulation of evacuation in a high-rise fire"
**Score:** 1, Status: discard
**Reason:** Pedestrian-level evacuation ABM — explicitly out of scope per thesis (organizational agents only, residents are passive).

**Title:** "LangGraph: building stateful, multi-actor applications with LLMs"
**Score:** 9, Status: keep, is_comparison: false
**Reason:** Foundational paper on the exact agentic framework used in the thesis implementation.

**Title:** "Event sourcing patterns for microservice coordination"
**Score:** 8, Status: keep, is_comparison: false
**Reason:** Directly relevant to the database-centric event-log architecture chosen for the thesis.

**Title:** "A reinforcement learning approach to bus route optimization in Singapore"
**Score:** 3, Status: discard
**Reason:** Bus optimization but for routine transit, not emergency coordination or replanning under disruption.