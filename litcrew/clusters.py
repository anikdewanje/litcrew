"""Thesis-specific cluster definitions and search queries.

Tuned to the actual thesis: 'Database-Centric Agentic Architecture for
Evacuation Coordination' — LangGraph + PostgreSQL event sourcing, compared
against a plain-Python workflow baseline, on the Hamburg/Augustinum storm
surge scenario.

Edit this file freely as queries reveal what works.
"""

CLUSTERS = {
    "langgraph-agentic": {
        "description": (
            "LangGraph, stateful LLM agents with persistent checkpointers, "
            "and multi-agent orchestration frameworks. Justifies the agentic "
            "implementation choice."
        ),
        "target_reads": 12,
        "queries": [
            'LangGraph AND (agent OR multi-agent)',
            '"LLM agent" AND (state OR persistence OR checkpoint)',
            '"agentic AI" AND (orchestration OR coordination)',
            '"multi-agent LLM" AND (planning OR replanning)',
            '"tool-using" AND "language model" AND agent',
        ],
        "max_per_query": 25,
    },

    "event-sourcing-coordination": {
        "description": (
            "Event sourcing, append-only logs, and database-as-coordination-medium "
            "patterns. Justifies the architectural core: PostgreSQL event log + "
            "LISTEN/NOTIFY as the coordination substrate."
        ),
        "target_reads": 12,
        "queries": [
            '"event sourcing" AND (coordination OR microservices OR distributed)',
            '"append-only log" AND (state OR coordination)',
            '"blackboard architecture" AND (multi-agent OR coordination)',
            '"shared state" AND "multi-agent system"',
            '"tuple space" AND coordination',
            'CQRS AND coordination',
        ],
        "max_per_query": 25,
    },

    "workflow-vs-agent-comparison": {
        "description": (
            "Direct comparisons between workflow/process-driven and agent-based "
            "coordination. The most valuable cluster — these are direct prior work "
            "for the thesis comparison."
        ),
        "target_reads": 15,  # highest priority — read deeply
        "queries": [
            '"workflow" AND "multi-agent" AND comparison',
            'BPMN AND "multi-agent" AND (evaluation OR comparison)',
            '"process-driven" AND "agent-based" AND coordination',
            '"orchestration" AND "choreography" AND agent',
            '"workflow" AND "agent" AND replanning',
        ],
        "max_per_query": 30,
    },

    "emergency-coordination-systems": {
        "description": (
            "Coordination systems for disaster/emergency response — multi-agent "
            "or workflow-based. Establishes prior art in the application domain."
        ),
        "target_reads": 12,
        "queries": [
            '"multi-agent system" AND ("disaster response" OR "emergency management")',
            '"agent-based" AND ("crisis coordination" OR "emergency coordination")',
            'BPMN AND "emergency response"',
            '"process-aware" AND (disaster OR emergency)',
            '"command and control" AND "emergency" AND software',
        ],
        "max_per_query": 25,
    },

    "evacuation-logistics-coordination": {
        "description": (
            "Evacuation as a coordination/logistics problem — bus dispatch, shelter "
            "allocation, route assignment for vulnerable populations. NOT pedestrian "
            "ABM (out of scope per thesis)."
        ),
        "target_reads": 10,
        "queries": [
            '"evacuation" AND ("bus dispatch" OR "vehicle routing" OR transport)',
            '"shelter allocation" AND evacuation',
            '"hospital evacuation" AND (logistics OR coordination)',
            '"nursing home" AND evacuation AND (planning OR logistics)',
            '"vulnerable population" AND evacuation AND coordination',
            'evacuation AND "decision support system"',
        ],
        "max_per_query": 25,
    },

    "replanning-dynamic-coordination": {
        "description": (
            "Dynamic replanning and adaptation under disruption — central to the "
            "thesis's third evaluation axis. Covers contingent planning, plan "
            "repair, and runtime adaptation."
        ),
        "target_reads": 10,
        "queries": [
            '"plan repair" AND ("multi-agent" OR coordination)',
            '"dynamic replanning" AND agent',
            '"runtime adaptation" AND workflow',
            '"contingent planning" AND multi-agent',
            'disruption AND (replanning OR "plan repair") AND agent',
        ],
        "max_per_query": 25,
    },

    "evaluation-metrics-coordination": {
        "description": (
            "How to measure coordination systems: decision quality, response-time "
            "latency, replanning success. Critical for the evaluation chapter."
        ),
        "target_reads": 8,
        "queries": [
            '"emergency response" AND ("response time" OR latency) AND evaluation',
            '"decision quality" AND (multi-agent OR coordination)',
            '"replanning" AND (evaluation OR metric OR benchmark)',
            '"agentic" AND benchmark AND evaluation',
            '"multi-agent system" AND evaluation AND metric',
        ],
        "max_per_query": 20,
    },

    "hamburg-civil-protection": {
        "description": (
            "Hamburg storm-surge / Sturmflut civil protection context. "
            "Mostly grey literature — keep small, expect to supplement manually "
            "from TIB / DNB / Behörde reports."
        ),
        "target_reads": 5,
        "queries": [
            '"Sturmflut" AND Hamburg',
            '"Katastrophenschutz" AND Hamburg',
            '"storm surge" AND Hamburg',
            '"Elbe" AND flood AND emergency',
            '"civil protection" AND Germany AND coordination',
        ],
        "max_per_query": 15,
    },
}