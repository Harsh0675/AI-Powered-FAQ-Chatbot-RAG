import os
import secrets


class Settings:
    def __init__(self):
        url = os.getenv("DATABASE_URL") or "sqlite:///faq.db"
        # Hosts hand out postgres:// URLs; SQLAlchemy needs the driver named.
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                url = "postgresql+psycopg://" + url[len(prefix):]
        self.database_url = url
        self.admin_token = os.getenv("ADMIN_TOKEN", "")
        # Without JWT_SECRET, sign-ins stop working after each restart.
        self.jwt_secret = os.getenv("JWT_SECRET") or secrets.token_hex(32)
        self.llm_api_key = os.getenv("LLM_API_KEY", "")
        self.llm_base_url = (os.getenv("LLM_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.llm_model = os.getenv("LLM_MODEL", "")
        self.embedding_model = os.getenv("LLM_EMBEDDING_MODEL", "")
        # A free model that runs on this computer (English, Hindi and more). "off" disables it.
        local = os.getenv("LOCAL_EMBEDDING_MODEL") or "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        self.local_embedding_model = "" if local.lower() == "off" else local
        # How close in meaning a passage must be (0 to 1). The right value depends on the model.
        self.similarity_threshold = float(os.getenv("SIMILARITY_THRESHOLD") or 0.40)
        # Publish the invented sample documents when the database has none (for demos).
        self.seed_samples = os.getenv("SEED_SAMPLES", "").lower() == "true"
        self.cors_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
        self.max_upload_bytes = 10 * 1024 * 1024
        self.max_ocr_pages = 20
        self.rate_limit_per_minute = int(os.getenv("RATE_LIMIT_PER_MINUTE", "30"))

    @property
    def llm_ready(self) -> bool:
        return bool(self.llm_api_key and self.llm_model)
