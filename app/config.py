from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
PROFILE_PATH = DATA_DIR / "master_profile.json"
DB_PATH = DATA_DIR / "jobmatch.db"
OLLAMA_URL = "http://127.0.0.1:11434"
OLLAMA_MODEL = "deepseek-r1:7b"