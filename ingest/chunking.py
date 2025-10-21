from __future__ import annotations

from typing import Iterable, List

from langchain.text_splitter import RecursiveCharacterTextSplitter

PROSE_SPLITTER = RecursiveCharacterTextSplitter(chunk_size=1100, chunk_overlap=120)
CODE_SPLITTER = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=60)


def split_prose(text: str) -> List[str]:
    return PROSE_SPLITTER.split_text(text)


def split_code(text: str) -> List[str]:
    return CODE_SPLITTER.split_text(text)


def split_text_by_type(text: str, is_code: bool = False) -> Iterable[str]:
    splitter = CODE_SPLITTER if is_code else PROSE_SPLITTER
    yield from splitter.split_text(text)
