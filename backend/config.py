import os
from dotenv import load_dotenv

# Load .env relative to this config file's location
env_path = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_path):
    load_dotenv(dotenv_path=env_path)
else:
    load_dotenv()

# Database configuration (SQLite by default, allows PostgreSQL override via DATABASE_URL)
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./fitment_analyzer.db")

# Groq Configuration for SLM
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")

# Embedding Model Configuration
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "nomic-ai/nomic-embed-text-v1.5")
EMBEDDING_FALLBACK_NAME = "all-MiniLM-L6-v2"
