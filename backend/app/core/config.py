"""Central settings. Every secret/knob comes from environment variables (.env file in dev)."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    secret_key: str = "dev-only-secret-change-me-dev-only-secret"
    frontend_origin: str = "http://localhost:3000"
    cookie_secure: bool = False
    cookie_samesite: str = "lax"       # lax | strict | none
    rate_limit_off: bool = False      # DEV ONLY: lets k6 measure raw throughput. Ignored in production.
    trust_proxy: bool = False         # true only behind a proxy you control (Render, Nginx): then X-Forwarded-For is trusted

    database_url: str = "sqlite+aiosqlite:///./samajh.db"
    # CA that signed the database's TLS certificate. Supabase signs with its own CA (download it from
    # Project Settings > Database > SSL Configuration); relative paths are resolved from the backend folder.
    database_ca_cert: str = "prod-ca-2021.crt"
    redis_url: str = ""               # empty = no Redis: the app uses its SQL database instead (see core/kv.py)

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash"
    gemini_fallback_models: str = "gemini-3.5-flash-lite"   # comma separated; used when the main model is busy
    gemini_concurrency: int = 3                              # parallel calls (free tier has small per-minute limits)

    max_upload_mb: int = 8
    free_monthly_quota: int = 5

    access_ttl_min: int = 15          # short-lived access token (kept in browser memory)
    refresh_ttl_days: int = 7         # long-lived refresh token (httpOnly cookie)
    login_max_fails: int = 5          # lock the account after N wrong passwords...
    login_lock_min: int = 15          # ...for this many minutes

    admin_email: str = ""
    admin_password: str = ""

    @property
    def is_prod(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    # Refuse to boot in production with a weak/default secret: a leaked default = forged admin tokens.
    if s.is_prod and (len(s.secret_key) < 32 or s.secret_key.startswith("dev-only")):
        raise RuntimeError("SECRET_KEY must be a long random value in production")
    return s
