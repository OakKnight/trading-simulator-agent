from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    database_host: str = "localhost"
    database_port: int = 3306
    database_username: str = "root"
    database_password: str = "000000"
    database_name: str = "trading_simulator"

    secret_key: str = "your-super-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    openai_api_key: str = ""
    openai_base_url: str = "https://api.deepseek.com/v1"

    tavily_api_key: str = ""
    tavily_api_url: str = "https://api.tavily.com"

    # Qdrant cloud
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""

    # DashScope (embedding)
    dashscope_api_key: str = ""
    dashscope_embedding_model: str = "text-embedding-v3"

    # Embedding LLM (DashScope-compatible)
    embedding_api_key: str = ""
    embedding_model_id: str = "text-embedding-v3"
    embedding_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    embedding_timeout: int = 60
    embedding_provider: str = "dashscope"

    # Legacy fallback names
    llm_api_key: str = ""

    # DashScope LLM settings (chat model, base URL)
    llm_model_id: str = ""
    llm_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    llm_timeout: int = 60
    llm_provider: str = "dashscope"

    # Neo4j Aura
    neo4j_uri: str = ""
    neo4j_username: str = ""
    neo4j_password: str = ""
    neo4j_database: str = ""
    neo4j_max_connection_lifetime: int = 3600
    neo4j_max_connection_pool_size: int = 50
    neo4j_connection_timeout: int = 60
    aura_instanceid: str = ""
    aura_instancename: str = ""

    class Config:
        env_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env")


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

DATABASE_URL = f"mysql+pymysql://{settings.database_username}:{settings.database_password}@{settings.database_host}:{settings.database_port}/{settings.database_name}"
