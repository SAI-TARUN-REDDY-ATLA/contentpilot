"""Environment configuration and .env auto-loader."""

import os
from pathlib import Path


def load_dotenv(env_path: Path = Path(".env")) -> None:
    """Load key-value pairs from .env into os.environ if not already present."""
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and val:
                os.environ.setdefault(key, val)


# Automatically load .env on module import
load_dotenv()
