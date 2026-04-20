"""ROBO Data Glossary 환경변수 설정"""

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Optional
from urllib.parse import quote_plus

from dotenv import find_dotenv, load_dotenv

# .env 파일 로드 (프로젝트 내부 → 상위 디렉토리 순으로 탐색)
project_root = Path(__file__).resolve().parents[1]
_env_path = project_root / ".env"
if not _env_path.exists():
    _env_path = find_dotenv(usecwd=True)
load_dotenv(dotenv_path=_env_path)


@dataclass(frozen=True)
class DatabaseConfig:
    url: str = field(default_factory=lambda: os.getenv("SUPABASE_DB_URL", ""))
    host: str = field(default_factory=lambda: os.getenv("SUPABASE_DB_HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(os.getenv("SUPABASE_DB_PORT", "54322")))
    user: str = field(default_factory=lambda: os.getenv("SUPABASE_DB_USER", "postgres"))
    password: str = field(default_factory=lambda: os.getenv("SUPABASE_DB_PASSWORD", "postgres"))
    database: str = field(default_factory=lambda: os.getenv("SUPABASE_DB_NAME", "postgres"))
    pool_min_size: int = field(default_factory=lambda: int(os.getenv("SUPABASE_DB_POOL_MIN_SIZE", "1")))
    pool_max_size: int = field(default_factory=lambda: int(os.getenv("SUPABASE_DB_POOL_MAX_SIZE", "10")))
    command_timeout_seconds: int = field(default_factory=lambda: int(os.getenv("SUPABASE_DB_COMMAND_TIMEOUT", "60")))

    @property
    def dsn(self) -> str:
        if self.url:
            return self.url

        password = quote_plus(self.password)
        return f"postgresql://{self.user}:{password}@{self.host}:{self.port}/{self.database}"


@dataclass(frozen=True)
class SupabaseConfig:
    url: str = field(default_factory=lambda: os.getenv("SUPABASE_URL", "http://127.0.0.1:54321"))
    anon_key: str = field(default_factory=lambda: os.getenv("SUPABASE_ANON_KEY", ""))
    service_role_key: str = field(default_factory=lambda: os.getenv("SUPABASE_SERVICE_ROLE_KEY", ""))
    studio_url: str = field(default_factory=lambda: os.getenv("SUPABASE_STUDIO_URL", "http://127.0.0.1:54323"))


@dataclass(frozen=True)
class LLMConfig:
    api_base: str = field(default_factory=lambda: os.getenv("LLM_API_BASE", "https://api.openai.com/v1"))
    api_key: str = field(default_factory=lambda: os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY", ""))
    model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "gpt-4.1"))
    max_tokens: int = field(default_factory=lambda: int(os.getenv("LLM_MAX_TOKENS", "32768")))
    reasoning_effort: str = field(default_factory=lambda: os.getenv("LLM_REASONING_EFFORT", "medium"))
    is_custom: bool = field(default_factory=lambda: os.getenv("IS_CUSTOM_LLM", "").lower() == "true")
    company_name: Optional[str] = field(default_factory=lambda: os.getenv("COMPANY_NAME"))
    temperature: float = field(default_factory=lambda: float(os.getenv("LLM_TEMPERATURE", "0.2")))
    reasoning_models: frozenset = field(default_factory=lambda: frozenset({
        "gpt-5", "o1", "o1-pro", "o1-mini", "o1-preview", "o3", "o3-mini", "o4-mini"
    }))
    embedding_model: str = field(default_factory=lambda: os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"))
    cache_enabled: bool = field(default_factory=lambda: os.getenv("LLM_CACHE_ENABLED", "true").lower() == "true")
    cache_db_path: str = field(default_factory=lambda: os.getenv("LLM_CACHE_DB", ".llm_cache.db"))


@dataclass(frozen=True)
class PathConfig:
    base_dir: str = field(default_factory=lambda: str(Path(__file__).resolve().parents[2]))


@dataclass(frozen=True)
class GlossaryConfig:
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    supabase: SupabaseConfig = field(default_factory=SupabaseConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)
    path: PathConfig = field(default_factory=PathConfig)

    version: str = "2.0.0"
    api_prefix: str = "/robo"
    host: str = field(default_factory=lambda: os.getenv("HOST", "0.0.0.0"))


@lru_cache(maxsize=1)
def get_settings() -> GlossaryConfig:
    return GlossaryConfig()


settings = get_settings()
