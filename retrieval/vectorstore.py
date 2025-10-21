from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from langchain.schema import Document
from langchain.vectorstores.base import VectorStoreRetriever
from langchain_openai import OpenAIEmbeddings

try:
    from langchain_pinecone import PineconeVectorStore
except ImportError:  # pragma: no cover
    PineconeVectorStore = None  # type: ignore

try:
    from langchain_weaviate.vectorstores import WeaviateVectorStore
    import weaviate
except ImportError:  # pragma: no cover
    WeaviateVectorStore = None  # type: ignore
    weaviate = None  # type: ignore

from core.config import get_settings
from core.logging import get_logger

log = get_logger(__name__)


class VectorStoreManager:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.embedding = OpenAIEmbeddings(model=self.settings.openai.embedding_model)
        self._store = self._init_store()

    def _init_store(self):
        if self.settings.use_weaviate:
            if not WeaviateVectorStore:
                raise RuntimeError("langchain_weaviate is not installed")
            client = weaviate.Client(
                self.settings.weaviate.url,
                additional_headers={"X-OpenAI-Api-Key": self.settings.openai.api_key}
                if self.settings.weaviate and self.settings.weaviate.api_key
                else None,
            )
            log.info("vectorstore.init", provider="weaviate", url=self.settings.weaviate.url)
            return WeaviateVectorStore(client, self.settings.weaviate.class_name, "text", embedding=self.embedding)

        if not PineconeVectorStore:
            raise RuntimeError("langchain_pinecone is not installed")

        log.info("vectorstore.init", provider="pinecone", index=self.settings.pinecone.index)
        return PineconeVectorStore(
            index_name=self.settings.pinecone.index,
            embedding=self.embedding,
            text_key="text",
        )

    def as_retriever(self, *, groups: Iterable[str], tenant_id: str, search_kwargs: Optional[Dict[str, Any]] = None) -> VectorStoreRetriever:
        filters: Dict[str, Any] = {
            "tenant_id": tenant_id,
            "visibility_groups": {"$in": list(groups)},
        }
        kwargs = {"k": self.settings.hybrid_mm_k, "filter": filters}
        if search_kwargs:
            kwargs.update(search_kwargs)
        log.debug("vectorstore.retriever", kwargs=kwargs)
        return self._store.as_retriever(search_type="mmr", search_kwargs=kwargs)

    def add_documents(self, docs: List[Document]) -> List[str]:
        if not docs:
            return []
        log.info("vectorstore.add_documents", count=len(docs))
        return self._store.add_documents(docs)

    def similarity_search(self, query: str, k: int = 10, **kwargs: Any) -> List[Document]:
        return self._store.similarity_search(query, k=k, **kwargs)


_vectorstore: Optional[VectorStoreManager] = None


def get_vectorstore() -> VectorStoreManager:
    global _vectorstore
    if _vectorstore is None:
        _vectorstore = VectorStoreManager()
    return _vectorstore
