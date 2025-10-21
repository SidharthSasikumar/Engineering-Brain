from functools import lru_cache
from typing import List, Optional

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AuthSettings(BaseModel):
    issuer: str = Field("http://localhost/issuer", alias="OIDC_ISSUER")
    audience: str = Field("eng-brain", alias="OIDC_AUDIENCE")
    jwks_url: str = Field("http://localhost/jwks.json", alias="OIDC_JWKS_URL")


class OpenAISettings(BaseModel):
    api_key: str = Field("test-key", alias="OPENAI_API_KEY")
    model: str = Field("gpt-4.1-mini", alias="OPENAI_CHAT_MODEL")
    embedding_model: str = Field("text-embedding-3-large", alias="OPENAI_EMBEDDING_MODEL")


class PineconeSettings(BaseModel):
    api_key: str = Field("test", alias="PINECONE_API_KEY")
    index: str = Field("eng-brain", alias="PINECONE_INDEX")


class WeaviateSettings(BaseModel):
    url: str = Field("http://localhost:8080", alias="WEAVIATE_URL")
    api_key: Optional[str] = Field(None, alias="WEAVIATE_API_KEY")
    class_name: str = Field("Document", alias="WEAVIATE_CLASS_NAME")


class DatabaseSettings(BaseModel):
    url: str = Field("postgresql://postgres:postgres@localhost:5432/eng_brain", alias="DB_URL")


class AtlassianSettings(BaseModel):
    base_url: str = Field("https://example.atlassian.net", alias="ATLASSIAN_BASE")
    user: str = Field("bot@example.com", alias="ATLASSIAN_USER")
    token: str = Field("test", alias="ATLASSIAN_TOKEN")


class StorageSettings(BaseModel):
    bucket: Optional[str] = Field(None, alias="S3_BUCKET")
    endpoint: Optional[str] = Field(None, alias="S3_ENDPOINT")
    access_key: Optional[str] = Field(None, alias="S3_ACCESS_KEY")
    secret_key: Optional[str] = Field(None, alias="S3_SECRET_KEY")


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="allow")

    use_weaviate: bool = Field(False, alias="USE_WEAVIATE")
    fallback_embedding_model: str = Field("all-MiniLM-L6-v2")
    enable_prometheus: bool = Field(True, alias="ENABLE_PROMETHEUS")
    prometheus_port: int = Field(9000, alias="PROMETHEUS_PORT")
    langsmith_project: Optional[str] = Field(None, alias="LANGCHAIN_PROJECT")
    reranker_model: str = Field("cohere")
    hybrid_mm_k: int = Field(10)
    rerank_top_k: int = Field(6)
    max_context_chunks: int = Field(8)
    enable_secret_scrub: bool = Field(True)
    pii_labels: List[str] = Field(default_factory=list)

    auth: AuthSettings
    openai: OpenAISettings
    pinecone: Optional[PineconeSettings] = Field(default_factory=PineconeSettings)
    weaviate: Optional[WeaviateSettings] = Field(default_factory=WeaviateSettings)
    database: Optional[DatabaseSettings] = Field(default_factory=DatabaseSettings)
    atlassian: Optional[AtlassianSettings] = Field(default_factory=AtlassianSettings)
    storage: Optional[StorageSettings] = None


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    return AppSettings()
