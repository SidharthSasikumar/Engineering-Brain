import re
from typing import Iterable, Tuple

SECRET_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"(?i)aws(.{0,20})?(secret|key)[\s:=]+[A-Za-z0-9/+=]{20,}"),
    re.compile(r"(?i)api[_-]?key[\s:=]+[A-Za-z0-9]{16,}"),
    re.compile(r"(?i)token[\s:=]+[A-Za-z0-9\-_.]{16,}"),
    re.compile(r"(?i)password[\s:=]+[^\s]{8,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
)


class SecretMasker:
    """Mask suspicious secret tokens from text before indexing."""

    def __init__(self, replacement: str = "<redacted>") -> None:
        self.replacement = replacement

    def scrub(self, text: str) -> str:
        if not text:
            return text
        for pattern in SECRET_PATTERNS:
            text = pattern.sub(self.replacement, text)
        return text

    def scrub_many(self, chunks: Iterable[str]) -> Iterable[str]:
        for chunk in chunks:
            yield self.scrub(chunk)
