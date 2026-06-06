from app.schemas.plan import Intent
from app.services.router import route

def test_city_plus_policy_routes_to_tools_and_rag():
    d = route("Paris cancellation policy")
    assert d.intent == Intent.other
    assert d.needs_tools is True
    assert d.needs_rag is True
    assert d.doc_types == ["tour", "policy", "guide"]
