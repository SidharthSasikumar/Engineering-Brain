from __future__ import annotations

from typing import Iterable, List

import requests
from langchain_core.documents import Document

from core.config import get_settings
from core.logging import get_logger
from core.security import SecretMasker
from ingest.chunking import split_prose

log = get_logger(__name__)
settings = get_settings()


def fetch_pages(space_key: str) -> Iterable[dict]:
    auth = (settings.atlassian.user, settings.atlassian.token)
    base_url = settings.atlassian.base_url
    start = 0
    limit = 50
    while True:
        url = f"{base_url}/wiki/rest/api/space/{space_key}/content"
        response = requests.get(
            url,
            params={
                "start": start,
                "limit": limit,
                "expand": "body.storage,ancestors,version,metadata.labels",
            },
            auth=auth,
            timeout=20,
        )
        response.raise_for_status()
        data = response.json()
        for page in data.get("page", {}).get("results", []):
            yield page
        start += limit
        if start >= data.get("page", {}).get("size", 0):
            break


def page_to_documents(page: dict, *, tenant_id: str, groups: Iterable[str], secret_masker: SecretMasker | None = None) -> List[Document]:
    secret_masker = secret_masker or SecretMasker()
    html = page["body"]["storage"]["value"]
    text = secret_masker.scrub(html)
    chunks = split_prose(text)
    labels = [item["name"] for item in page.get("metadata", {}).get("labels", {}).get("results", [])]
    meta = {
        "tenant_id": tenant_id,
        "doc_id": f"conf:{page['id']}",
        "source_type": "confluence",
        "path": page.get("title"),
        "confluence_space": page.get("_expandable", {}).get("space"),
        "labels": labels,
        "visibility_groups": list(groups),
        "created_at": page.get("version", {}).get("when"),
    }
    docs = [Document(page_content=chunk, metadata=meta) for chunk in chunks]
    log.info("ingest.confluence.page", title=page.get("title"), chunks=len(docs))
    return docs
