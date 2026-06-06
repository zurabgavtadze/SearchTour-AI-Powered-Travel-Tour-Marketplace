from langchain_core.documents import Document
from app.services.rag_retrieve import retrieve
from app.services.rag_retrieve import retrieve, RetrievalConfig


class FakeVectorStore:
    def as_retriever(self, **kwargs):
        # not used in this test (we will force similarity_search path)
        return self

    def similarity_search(self, query: str, k: int = 4, **kwargs):
        # mix of paths: ages + trip-types + policies
        docs = [
            Document(page_content="ages 12+", metadata={"path": "guides/why/ages/12-plus.md", "chunk_id": "a"}),
            Document(page_content="trip types", metadata={"path": "guides/why/trip-types/private.md", "chunk_id": "b"}),
            Document(page_content="policy text", metadata={"path": "policies/booking-cancellations.md", "chunk_id": "c"}),
        ]
        return docs[:k]


def test_retrieve_filters_by_paths_prefixes():
    vs = FakeVectorStore()

    chunks = retrieve(
        query="anything",
        context=None,
        vectorstore=vs,
        doc_types=["guide", "policy"],
        paths_prefixes=["guides/why/ages/"],
        config=RetrievalConfig(min_chunk_chars=0),
    )


    assert len(chunks) == 1
    assert chunks[0].url_or_path_or_none == "guides/why/ages/12-plus.md"
