from __future__ import annotations

from typing import List, Tuple

from langchain_openai import ChatOpenAI

from core.config import get_settings


class QuestionRewriter:
    def __init__(self) -> None:
        settings = get_settings()
        self.llm = ChatOpenAI(model=settings.openai.model, temperature=0)

    def rewrite(self, question: str, history: List[Tuple[str, str]] | None = None) -> str:
        if not history:
            return question
        messages = [
            ("system", "Rewrite the user's question so it is self-contained."),
        ]
        for user_msg, assistant_msg in history[-5:]:
            messages.append(("human", user_msg))
            messages.append(("ai", assistant_msg))
        messages.append(("human", f"Question: {question}"))
        response = self.llm.invoke(messages)
        return response.content.strip() or question
