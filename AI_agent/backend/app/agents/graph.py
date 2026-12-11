from __future__ import annotations

import re
import time
import uuid
from typing import Annotated, Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.agents.tools import analytics_last_month, check_eligibility
from app.auth import AuthUser
from app.config import get_settings
from app.db.models import Trace
from app.providers.llm import get_llm_provider
from app.retrieval.search import retrieve, to_evidence
from app.schemas import ChatMetrics, ChatResponse, Citation


class AgentState(TypedDict, total=False):
    question: str
    username: str
    role: str
    access_groups: list[str]
    routes: list[str]
    evidence: list[dict[str, Any]]
    analytics: dict[str, Any]
    eligibility: dict[str, Any]
    extras: list[str]
    answer: str
    citations: list[dict[str, Any]]
    status: str
    errors: list[str]
    country_hint: str | None
    customer_id: str | None


def _classify(state: AgentState) -> AgentState:
    q = state["question"].lower()
    routes: list[str] = []

    wants_analytics = any(
        h in q
        for h in (
            "how many",
            "sold last month",
            "revenue",
            "packages were sold",
            "metrics",
            "last month",
        )
    ) and any(h in q for h in ("sold", "package", "purchase", "revenue", "metric", "how many"))
    has_customer = bool(re.search(r"\bc\d{3,}\b", q))
    wants_eligibility = has_customer or (
        ("eligible" in q or "eligibility" in q)
        and ("customer" in q or "am i" in q or "is synthetic" in q)
    )
    wants_knowledge = any(
        h in q
        for h in (
            "allowance",
            "premium",
            "cost",
            "price",
            "cancel",
            "policy",
            "faq",
            "plan",
            "support",
            "gb",
            "minutes",
            "rules",
            "what is",
            "how much",
            "does",
            "roaming allowance",
        )
    )

    if wants_analytics:
        routes.append("analytics")
    if wants_eligibility:
        routes.append("eligibility")
    # Add knowledge for policy/plan questions, mixed asks, abstentions, or when nothing else matched
    if wants_knowledge or not routes or ("profit" in q and "annual" in q):
        routes.append("knowledge")
    # Pure eligibility / pure analytics — avoid noisy RAG unless policy also requested
    if routes == ["eligibility", "knowledge"] and not wants_knowledge:
        routes = ["eligibility"]
    if routes == ["analytics", "knowledge"] and not wants_knowledge:
        routes = ["analytics"]
    if "profit" in q and "annual" in q:
        routes = ["knowledge"]

    seen: set[str] = set()
    uniq: list[str] = []
    for r in routes:
        if r not in seen:
            seen.add(r)
            uniq.append(r)

    country = None
    if "germany" in q or "deutschland" in q:
        country = "DE"
    cust = re.search(r"\b(C\d{3,})\b", state["question"], re.I)
    return {
        **state,
        "routes": uniq,
        "country_hint": country,
        "customer_id": cust.group(1).upper() if cust else None,
        "extras": [],
        "errors": [],
    }


def _knowledge_node(db: Session, user: AuthUser):
    def run(state: AgentState) -> AgentState:
        if "knowledge" not in state.get("routes", []):
            return state
        try:
            chunks = retrieve(
                db, state["question"], user, country=state.get("country_hint")
            )
            evidence = to_evidence(chunks)
            return {**state, "evidence": evidence}
        except Exception as exc:  # noqa: BLE001
            errors = list(state.get("errors") or [])
            errors.append(f"knowledge:{exc}")
            return {**state, "errors": errors, "evidence": state.get("evidence") or []}

    return run


def _analytics_node(db: Session):
    def run(state: AgentState) -> AgentState:
        if "analytics" not in state.get("routes", []):
            return state
        try:
            data = analytics_last_month(db)
            extras = list(state.get("extras") or [])
            extras.append(data["summary"])
            return {**state, "analytics": data, "extras": extras}
        except Exception as exc:  # noqa: BLE001
            errors = list(state.get("errors") or [])
            errors.append(f"analytics:{exc}")
            return {**state, "errors": errors}

    return run


def _eligibility_node(db: Session, user: AuthUser):
    def run(state: AgentState) -> AgentState:
        if "eligibility" not in state.get("routes", []):
            return state
        if user.role not in {"admin", "analyst"} and "employee" == user.role:
            # Employees may check eligibility in this demo if asking about a customer
            pass
        customer_id = state.get("customer_id")
        if not customer_id:
            extras = list(state.get("extras") or [])
            extras.append(
                "Please specify a synthetic customer ID (e.g. C101) to check eligibility."
            )
            return {
                **state,
                "extras": extras,
                "status": "clarification",
            }
        try:
            result = check_eligibility(db, customer_id)
            extras = list(state.get("extras") or [])
            label = "eligible" if result["eligible"] else "not eligible"
            extras.append(
                f"Eligibility result: customer {customer_id} is {label} for "
                f"{result['destination']}. {result['reason']} "
                "(Deterministic tool result — not a document citation.)"
            )
            return {**state, "eligibility": result, "extras": extras}
        except Exception as exc:  # noqa: BLE001
            errors = list(state.get("errors") or [])
            errors.append(f"eligibility:{exc}")
            return {**state, "errors": errors}

    return run


def _synthesize(state: AgentState) -> AgentState:
    llm = get_llm_provider()
    evidence = state.get("evidence") or []
    extras = state.get("extras") or []
    if state.get("status") == "clarification" and not evidence:
        return {
            **state,
            "answer": extras[0] if extras else "Need clarification.",
            "citations": [],
            "status": "clarification",
        }
    answer, citations, status = llm.generate(
        state["question"], evidence, extras=extras
    )
    if state.get("errors") and status == "answered":
        status = "partial"
        answer = (
            "Partial results (one or more tools failed):\n"
            + "; ".join(state["errors"])
            + "\n\n"
            + answer
        )
    return {
        **state,
        "answer": answer,
        "citations": [c.model_dump() for c in citations],
        "status": status,
    }


def build_graph(db: Session, user: AuthUser):
    # Node names must not collide with AgentState keys (LangGraph channels).
    graph = StateGraph(AgentState)
    graph.add_node("classify", _classify)
    graph.add_node("run_knowledge", _knowledge_node(db, user))
    graph.add_node("run_analytics", _analytics_node(db))
    graph.add_node("run_eligibility", _eligibility_node(db, user))
    graph.add_node("synthesize", _synthesize)

    graph.add_edge(START, "classify")
    graph.add_edge("classify", "run_knowledge")
    graph.add_edge("run_knowledge", "run_analytics")
    graph.add_edge("run_analytics", "run_eligibility")
    graph.add_edge("run_eligibility", "synthesize")
    graph.add_edge("synthesize", END)
    return graph.compile()


def run_agent(db: Session, user: AuthUser, question: str) -> ChatResponse:
    started = time.perf_counter()
    trace_id = str(uuid.uuid4())
    settings = get_settings()
    app = build_graph(db, user)
    initial: AgentState = {
        "question": question,
        "username": user.username,
        "role": user.role,
        "access_groups": user.access_groups,
        "routes": [],
        "evidence": [],
        "extras": [],
        "errors": [],
    }
    final = app.invoke(initial)
    latency_ms = int((time.perf_counter() - started) * 1000)

    citations = [Citation(**c) for c in (final.get("citations") or [])]
    status = final.get("status") or "answered"
    route = final.get("routes") or []

    db.add(
        Trace(
            trace_id=trace_id,
            username=user.username,
            route=",".join(route),
            status=status,
            retrieved_ids=",".join(
                e.get("chunk_id", "") for e in (final.get("evidence") or [])
            ),
            model_version=f"{settings.llm_provider}/{settings.embedding_provider}",
            latency_ms=latency_ms,
            error_status=";".join(final.get("errors") or []) or None,
        )
    )
    db.commit()

    return ChatResponse(
        answer=final.get("answer") or "",
        citations=citations,
        route=route,
        trace_id=trace_id,
        status=status,  # type: ignore[arg-type]
        metrics=ChatMetrics(latency_ms=latency_ms),
        mode=settings.llm_provider,
        evidence=final.get("evidence") or [],
    )
