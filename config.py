import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("LIVRO_AZUL_DATA_DIR", PROJECT_ROOT / "data"))
DB_PATH = DATA_DIR / "livro_azul.db"
LEGACY_USERS_FILES = (
    DATA_DIR / "users.json",
    PROJECT_ROOT / "users.json",
    SRC_DIR / "users.json",
)
PORT = int(os.environ.get("LIVRO_AZUL_PORT", "8550"))
PASSWORD_ITERATIONS = 600_000
LEGACY_PASSWORD_ITERATIONS = 120_000
