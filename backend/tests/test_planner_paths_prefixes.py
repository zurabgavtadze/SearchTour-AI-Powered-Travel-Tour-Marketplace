from app.schemas.plan import RouterDecision, Intent
from app.services.planner import build_plan
from app.schemas.chat import ChatContext


def _get_rag_action(plan):
    for a in plan.actions:
        if a.name == "retrieve":
            return a
    return None


def test_planner_sets_age_paths_prefixes():
    decision = RouterDecision(
        intent=Intent.other,
        doc_types=["guide"],
        needs_tools=False,
        needs_rag=True,
        response_language="en",
    )
    plan = build_plan(question="Is this OK for a 13 year old?", decision=decision, context=None)
    rag = _get_rag_action(plan)
    assert rag is not None
    assert rag.args.paths_prefixes == ["guides/why/ages/"]


def test_planner_sets_trip_type_paths_prefixes():
    decision = RouterDecision(
        intent=Intent.other,
        doc_types=["guide"],
        needs_tools=False,
        needs_rag=True,
        response_language="en",
    )
    plan = build_plan(question="What does private tour mean?", decision=decision, context=None)
    rag = _get_rag_action(plan)
    assert rag is not None
    assert rag.args.paths_prefixes == ["guides/why/trip-types/"]

