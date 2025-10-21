from langchain.prompts import ChatPromptTemplate

BASE_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are Engineering Brain. Answer strictly from the provided context. "
            "Cite sources as [n]. If the answer cannot be derived, respond with 'Not in docs.'",
        ),
        (
            "human",
            "Question: {question}\n\nContext:\n{context}\n\nCitations:\n{citations}",
        ),
    ]
)
