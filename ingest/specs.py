from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, List

import yaml
from langchain_core.documents import Document

from core.logging import get_logger
from ingest.chunking import split_text_by_type

log = get_logger(__name__)


def load_spec(path: Path) -> Dict:
    with path.open("r", encoding="utf-8") as fp:
        return yaml.safe_load(fp)


def expand_openapi(spec: Dict) -> Iterable[tuple[str, Dict]]:
    base = spec.get("info", {}).get("title", "api")
    for path, operations in spec.get("paths", {}).items():
        for method, definition in operations.items():
            summary = definition.get("summary") or definition.get("operationId") or ""
            key = f"{base} {method.upper()} {path}"
            yield key, definition | {"summary": summary, "method": method, "path": path}


def spec_to_documents(path: Path, *, tenant_id: str, groups: Iterable[str]) -> List[Document]:
    spec = load_spec(path)
    docs: List[Document] = []
    for header, definition in expand_openapi(spec):
        text = yaml.dump(definition, sort_keys=False)
        for chunk in split_text_by_type(text, is_code=True):
            meta = {
                "tenant_id": tenant_id,
                "doc_id": f"spec:{path}:{header}",
                "source_type": "spec",
                "spec_path": str(path),
                "path": header,
                "visibility_groups": list(groups),
            }
            docs.append(Document(page_content=f"{header}\n\n{text}", metadata=meta))
    log.info("ingest.specs.document", file=str(path), chunks=len(docs))
    return docs
