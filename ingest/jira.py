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


def fetch_issues(project_key: str) -> Iterable[dict]:
    auth = (settings.atlassian.user, settings.atlassian.token)
    base_url = settings.atlassian.base_url
    jql = f"project={project_key} order by updated desc"
    start_at = 0
    max_results = 50
    while True:
        url = f"{base_url}/rest/api/3/search"
        response = requests.get(
            url,
            params={
                "jql": jql,
                "startAt": start_at,
                "maxResults": max_results,
                "expand": "renderedFields",
            },
            auth=auth,
            timeout=20,
        )
        response.raise_for_status()
        data = response.json()
        for issue in data.get("issues", []):
            yield issue
        start_at += max_results
        if start_at >= data.get("total", 0):
            break


def issue_to_documents(issue: dict, *, tenant_id: str, groups: Iterable[str], secret_masker: SecretMasker | None = None) -> List[Document]:
    secret_masker = secret_masker or SecretMasker()
    fields = issue.get("fields", {})
    rendered = issue.get("renderedFields", {})
    description = fields.get("description") or rendered.get("description", "")
    comments = rendered.get("comment", {}).get("comments", [])
    comment_text = "\n\n".join(c.get("body", "") for c in comments)
    summary = fields.get("summary", "")
    combined = f"{issue['key']} {summary}\n\n{description}\n\n{comment_text}"
    sanitized = secret_masker.scrub(combined)
    chunks = split_prose(sanitized)
    labels = fields.get("labels", [])
    meta = {
        "tenant_id": tenant_id,
        "doc_id": f"jira:{issue['id']}",
        "source_type": "jira",
        "path": f"{issue['key']} {summary}",
        "jira_project": fields.get("project", {}).get("key"),
        "labels": labels,
        "visibility_groups": list(groups),
        "created_at": fields.get("created"),
        "updated_at": fields.get("updated"),
    }
    docs = [Document(page_content=chunk, metadata=meta) for chunk in chunks]
    log.info("ingest.jira.issue", key=issue.get("key"), chunks=len(docs))
    return docs
