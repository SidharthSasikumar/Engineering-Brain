from __future__ import annotations

import argparse
from pathlib import Path

from core.logging import configure_logging, get_logger
from ingest.confluence import fetch_pages, page_to_documents
from ingest.git_docs import GitDocLoader
from ingest.jira import fetch_issues, issue_to_documents
from ingest.specs import spec_to_documents
from retrieval.vectorstore import get_vectorstore

configure_logging()
log = get_logger(__name__)


def load_git(args: argparse.Namespace) -> None:
    loader = GitDocLoader(args.repo, branch=args.branch)
    docs = loader.load(tenant_id=args.tenant_id, groups=args.groups.split(","))
    get_vectorstore().add_documents(docs)
    log.info("cli.load_git.done", documents=len(docs))


def load_confluence(args: argparse.Namespace) -> None:
    groups = args.groups.split(",")
    all_docs = []
    for page in fetch_pages(args.space):
        all_docs.extend(page_to_documents(page, tenant_id=args.tenant_id, groups=groups))
    get_vectorstore().add_documents(all_docs)
    log.info("cli.load_confluence.done", documents=len(all_docs))


def load_jira(args: argparse.Namespace) -> None:
    groups = args.groups.split(",")
    all_docs = []
    for issue in fetch_issues(args.project):
        all_docs.extend(issue_to_documents(issue, tenant_id=args.tenant_id, groups=groups))
    get_vectorstore().add_documents(all_docs)
    log.info("cli.load_jira.done", documents=len(all_docs))


def load_spec(args: argparse.Namespace) -> None:
    groups = args.groups.split(",")
    path = Path(args.file)
    docs = spec_to_documents(path, tenant_id=args.tenant_id, groups=groups)
    get_vectorstore().add_documents(docs)
    log.info("cli.load_spec.done", documents=len(docs))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Engineering Brain Ingestion CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    git_parser = subparsers.add_parser("load-git", help="Ingest Markdown docs from a git repository")
    git_parser.add_argument("--repo", required=True)
    git_parser.add_argument("--branch", default="main")
    git_parser.add_argument("--tenant-id", required=True)
    git_parser.add_argument("--groups", required=True, help="Comma separated visibility groups")
    git_parser.set_defaults(func=load_git)

    conf_parser = subparsers.add_parser("load-confluence", help="Ingest Confluence space")
    conf_parser.add_argument("--space", required=True)
    conf_parser.add_argument("--tenant-id", required=True)
    conf_parser.add_argument("--groups", required=True)
    conf_parser.set_defaults(func=load_confluence)

    jira_parser = subparsers.add_parser("load-jira", help="Ingest Jira project")
    jira_parser.add_argument("--project", required=True)
    jira_parser.add_argument("--tenant-id", required=True)
    jira_parser.add_argument("--groups", required=True)
    jira_parser.set_defaults(func=load_jira)

    spec_parser = subparsers.add_parser("load-spec", help="Ingest API specification")
    spec_parser.add_argument("--file", required=True)
    spec_parser.add_argument("--tenant-id", required=True)
    spec_parser.add_argument("--groups", required=True)
    spec_parser.set_defaults(func=load_spec)

    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
