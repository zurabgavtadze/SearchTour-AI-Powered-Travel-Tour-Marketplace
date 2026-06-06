import pytest
from app.schemas.plan import Intent
from app.services.chat_core import build_chat_response
from app.settings import Settings


class FakeChunk:
    def __init__(self, source_id: str, text: str, *, title: str = "t", uri: str = "u"):
        self.source_id = source_id
        self.text = text
        self.title = title
        self.uri = uri
        self.url = uri
        self.metadata = {
            "source_id": source_id,
            "title": title,
            "uri": uri,
            "url": uri,
            "doc_type": "policy",
            "language": "en",
        }


@pytest.mark.asyncio
async def test_city_query_does_not_dump_policy_when_not_asked():
    settings = Settings(enable_llm=False)

    tool_results = {
        "tour_search": {
            "count": 1,
            "items": [
                {
                    "id": "X",
                    "title": "T",
                    "slug": "s",
                    "destinations": ["Paris"],
                    "start_city": "Paris",
                    "end_city": "Paris",
                    "trip_type": "small_group",
                    "travel_style": [],
                    "overview": "",
                    "highlights": [],
                    "operator": "",
                    "price_per_person": 1,
                    "currency": "EUR",
                    "duration_days": 1,
                    "age_range": "all",
                    "max_group_size": None,
                }
            ],
        }
    }

    policy_chunks = [FakeChunk("policy:abc", "PAYMENTS AND PRICING ... long ...")]

    resp = await build_chat_response(
        request_id="r1",
        question="Paris",
        intent=Intent.other,
        tool_results=tool_results,
        retrieved_chunks=policy_chunks,
        settings=settings,
    )

    assert "policy:" not in resp.answer.lower()
