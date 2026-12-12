import os


class Settings:
    def __init__(self):
        self.database_url = os.getenv("DATABASE_URL") or "sqlite:///faq.db"
        self.admin_token = os.getenv("ADMIN_TOKEN", "")
        self.llm_api_key = os.getenv("LLM_API_KEY", "")
        self.llm_base_url = (os.getenv("LLM_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.llm_model = os.getenv("LLM_MODEL", "")
        self.cors_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
        self.max_upload_bytes = 10 * 1024 * 1024
        self.rate_limit_per_minute = int(os.getenv("RATE_LIMIT_PER_MINUTE", "30"))
