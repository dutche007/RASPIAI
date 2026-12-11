import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()
PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
LOGS_DIR = PROJECT_ROOT / "logs"
GEMINI_LIVE_MODEL = os.environ.get("GEMINI_LIVE_MODEL", "gemini-4-live")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
INPUT_SAMPLE_RATE = int(os.environ.get("INPUT_SAMPLE_RATE", "16000"))
OUTPUT_SAMPLE_RATE = int(os.environ.get("OUTPUT_SAMPLE_RATE", "24000"))
AUDIO_CHANNELS = int(os.environ.get("AUDIO_CHANNELS", "1"))
AUDIO_SAMPLE_WIDTH = int(os.environ.get("AUDIO_SAMPLE_WIDTH", "2"))
FOLLOWUP_TIMEOUT_SECONDS = int(os.environ.get("FOLLOWUP_TIMEOUT_SECONDS", "20"))
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")

# Memory configuration (Phase 5)
MAX_HISTORY_ENTRIES = int(os.environ.get("MAX_HISTORY_ENTRIES", "100"))
MAX_FACTS = int(os.environ.get("MAX_FACTS", "50"))
MAX_SUMMARIES = int(os.environ.get("MAX_SUMMARIES", "12"))
SUMMARY_DAILY_HOUR = int(os.environ.get("SUMMARY_DAILY_HOUR", "3"))  # 3 AM local
MEMORY_RETENTION_DAYS = int(os.environ.get("MEMORY_RETENTION_DAYS", "90"))
