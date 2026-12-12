"""Start the API, loading settings from the .env file in the repository root."""
import os
from pathlib import Path

import uvicorn
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

if __name__ == "__main__":
    from app.main import create_app

    # Hosts such as Render set PORT and sit behind a proxy that forwards the visitor's address.
    port = os.getenv("PORT")
    uvicorn.run(create_app(), host="0.0.0.0" if port else "127.0.0.1", port=int(port or 8000),
                forwarded_allow_ips="*" if port else None)
