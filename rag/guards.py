from __future__ import annotations

from fastapi import HTTPException


class PermissionGate:
    @staticmethod
    def ensure(question: str, groups: list[str]) -> None:
        if not question.strip():
            raise HTTPException(status_code=400, detail="Empty question")
        if not groups:
            raise HTTPException(status_code=403, detail="No visibility groups assigned")
