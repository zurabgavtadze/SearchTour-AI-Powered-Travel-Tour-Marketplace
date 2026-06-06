import types
import pytest

from app.services import tools as tools_svc
from app.services import slot_recovery
from app.store import session_state


class FakeTourRepo:
    def __init__(self, tours):
        self._tours = tours

    def all(self):
        return list(self._tours)


def make_tour(tour_id: str):
    from app.schemas.tour import Tour
    return Tour(
        id=tour_id,
        slug="x",
        title="Italy and France",
        destinations=["Rome", "Paris"],
        trip_type="Small Group",
        travel_style=["Adventure"],
        currency="EUR",
        price_per_person=1000,
        duration_days=5,
    )


@pytest.mark.asyncio
async def test_pricing_followup_runs_tool():
    session_id = "S1"
    session_state.clear_pending(session_id)

    tours = [make_tour("5DCAT")]
    repo = FakeTourRepo(tours)

    # turn 1: missing tour id
    pending = session_state.get_pending(session_id)
    rr = slot_recovery.resolve_slots(kind="pricing", question="price for 4 travelers", history=[], pending=pending)
    session_state.set_pending(session_id, session_state.PendingState(kind="pricing", slots=rr.slots, updated_at=session_state._now()))
    assert "tour_id" in rr.missing

    # turn 2: user provides tour id only
    pending2 = session_state.get_pending(session_id)
    rr2 = slot_recovery.resolve_slots(kind="pricing", question="tour 5DCAT", history=[types.SimpleNamespace(role="user", content="price for 4 travelers")], pending=pending2)
    assert rr2.has_all()

    out = await tools_svc.run_tools(
        question=slot_recovery.synthesize_question("pricing", rr2.slots),
        context=None,
        tour_repo=repo,
        settings=None,
    )
    assert "price_quote" in out


@pytest.mark.asyncio
async def test_refund_followup_runs_tool():
    session_id = "S2"
    session_state.clear_pending(session_id)

    tours = [make_tour("5DCAT")]
    repo = FakeTourRepo(tours)

    # turn 1: user asks refund but missing slots
    pending = session_state.get_pending(session_id)
    rr = slot_recovery.resolve_slots(kind="refund", question="refund for tour 5DCAT", history=[], pending=pending)
    session_state.set_pending(session_id, session_state.PendingState(kind="refund", slots=rr.slots, updated_at=session_state._now()))
    assert set(rr.missing) == {"paid_amount", "days_before_departure"}

    # turn 2: user provides remaining slots
    pending2 = session_state.get_pending(session_id)
    rr2 = slot_recovery.resolve_slots(
        kind="refund",
        question="paid 1000 and cancel 10 days before departure",
        history=[types.SimpleNamespace(role="user", content="refund for tour 5DCAT")],
        pending=pending2,
    )
    assert rr2.has_all()

    out = await tools_svc.run_tools(
        question=slot_recovery.synthesize_question("refund", rr2.slots),
        context=None,
        tour_repo=repo,
        settings=None,
    )
    assert "refund_calc" in out
