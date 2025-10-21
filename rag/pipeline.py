from __future__ import annotations

from typing import Any, Dict, Iterable, List, Tuple

from langchain_core.documents import Document
from langchain_core.runnables import RunnablePassthrough
from langchain_core.tracers.context import tracing_v2_enabled
from langchain_openai import ChatOpenAI

from core.config import get_settings
from core.logging import get_logger
from rag.guards import PermissionGate
from rag.prompts import BASE_PROMPT
from rag.rewriter import QuestionRewriter
from retrieval.vectorstore import get_vectorstore

log = get_logger(__name__)


class CitationFormatter:
    @staticmethod
    def format_docs(docs: Iterable[Document]) -> Tuple[str, str]:
        context_chunks: List[str] = []
        citation_lines: List[str] = []
        for idx, doc in enumerate(docs, start=1):
            context_chunks.append(doc.page_content)
            meta = doc.metadata or {}
            source = meta.get("path") or meta.get("doc_id") or "unknown"
            citation_lines.append(f"[{idx}] {meta.get('source_type', 'doc')} → {source}")
        return "\n\n---\n\n".join(context_chunks), "\n".join(citation_lines)


class RAGPipeline:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.llm = ChatOpenAI(model=self.settings.openai.model, temperature=0)
        self.vectorstore = get_vectorstore()
        self.rewriter = QuestionRewriter()

    def build_chain(self, groups: Iterable[str], tenant_id: str):
        retriever = self.vectorstore.as_retriever(groups=groups, tenant_id=tenant_id)

        def _map_inputs(inputs: Dict[str, Any]) -> Dict[str, Any]:
            docs = inputs["docs"]
            context, citations = CitationFormatter.format_docs(docs)
            return {
                "question": inputs["question"],
                "context": context,
                "citations": citations,
            }

        chain = (
            {
                "docs": retriever,
                "question": RunnablePassthrough(),
            }
            | _map_inputs
            | BASE_PROMPT
            | self.llm
        )
        return chain

    def invoke(self, question: str, *, groups: Iterable[str], tenant_id: str, history: List[Tuple[str, str]] | None = None):
        PermissionGate.ensure(question, list(groups))
        rewritten = self.rewriter.rewrite(question, history)
        chain = self.build_chain(groups=groups, tenant_id=tenant_id)
        if self.settings.langsmith_project:
            with tracing_v2_enabled(project_name=self.settings.langsmith_project):
                return chain.invoke(rewritten)
        return chain.invoke(rewritten)


def get_pipeline() -> RAGPipeline:
    return RAGPipeline()
