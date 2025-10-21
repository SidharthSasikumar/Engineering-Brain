from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path
from typing import Iterable, List

import frontmatter
from git import Repo
from langchain_core.documents import Document

from core.logging import get_logger
from core.security import SecretMasker
from ingest.chunking import split_text_by_type

log = get_logger(__name__)

SUPPORTED_EXTENSIONS = {".md", ".rst", ".txt"}


class GitDocLoader:
    def __init__(self, repo_url: str, branch: str = "main", *, secret_masker: SecretMasker | None = None):
        self.repo_url = repo_url
        self.branch = branch
        self.secret_masker = secret_masker or SecretMasker()

    def _clone_repo(self) -> Path:
        tmp_dir = Path(tempfile.mkdtemp(prefix="eng-brain-"))
        log.info("ingest.git.clone", repo=self.repo_url, dest=str(tmp_dir))
        Repo.clone_from(self.repo_url, tmp_dir, branch=self.branch, depth=1)
        return tmp_dir

    def _load_file(self, path: Path) -> List[Document]:
        text = path.read_text(encoding="utf-8", errors="ignore")
        cleaned = self.secret_masker.scrub(text)
        meta = {
            "tenant_id": self.tenant_id,
            "doc_id": f"git:{self.repo_url}:{path.relative_to(self.repo_path)}",
            "source_type": "repo",
            "repo": self.repo_url,
            "path": str(path.relative_to(self.repo_path)),
            "visibility_groups": self.groups,
        }
        front = frontmatter.loads(cleaned)
        body = front.content
        parts: List[str] = list(split_text_by_type(body))
        docs: List[Document] = []
        for part in parts:
            content_hash = hashlib.sha256(part.encode("utf-8")).hexdigest()
            meta_with_hash = {**meta, "content_hash": content_hash}
            docs.append(Document(page_content=part, metadata=meta_with_hash))
        return docs

    def load(self, tenant_id: str, groups: Iterable[str]) -> List[Document]:
        self.tenant_id = tenant_id
        self.groups = list(groups)
        self.repo_path = self._clone_repo()
        documents: List[Document] = []
        for root, _, files in os.walk(self.repo_path):
            for file in files:
                path = Path(root) / file
                if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                    continue
                docs = self._load_file(path)
                if docs:
                    documents.extend(docs)
        log.info("ingest.git.loaded", count=len(documents))
        return documents
