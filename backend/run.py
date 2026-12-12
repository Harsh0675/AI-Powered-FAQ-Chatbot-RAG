"""Start the API, loading settings from the .env file in the repository root."""
from pathlib import Path

import uvicorn
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

if __name__ == "__main__":
    from app.main import create_app

    uvicorn.run(create_app(), host="127.0.0.1", port=8000)
