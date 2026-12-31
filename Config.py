"""Settings for the QNC hospital queue and crowd detection system.

Change values here instead of hunting through the other files.
"""
from pathlib import Path

BASE_DIR = Path(__file__).parent
STATUS_FILE = BASE_DIR / "latest_status.json"   # read by Api.py and the chatbot
HISTORY_FILE = BASE_DIR / "history.csv"         # one row every few seconds

# --- Detection -------------------------------------------------------------
# yolov8n.pt works straight away (it already knows "person").
# After you train your own model, point this at its best.pt, for example:
# YOLO_MODEL = r"C:\QNC\runs\detect\train\weights\best.pt"
YOLO_MODEL = "yolov8n.pt"
PERSON_CLASS = 0          # class id of "person" in your model
CONF = 0.10               # lower finds more people but adds false boxes
IMG_SIZE = 960

# --- Crowd level, based on the number of people in the whole frame ----------
LOW_BELOW = 8
MEDIUM_BELOW = 15         # at or above this the level is High

# --- Wait time estimate ----------------------------------------------------
SERVICE_MINUTES_PER_PERSON = 3
DEFAULT_COUNTERS = 2

# --- Ollama ------------------------------------------------------------------
OLLAMA_HOST = "http://localhost:11434"
OLLAMA_MODEL = "llama3.2"     # any model you have pulled: run `ollama list`

# --- Areas (names shown in the app and sent to the mobile app) --------------
AREAS = ["Emergency", "OPD", "Pharmacy"]

# --- Mobile API ------------------------------------------------------------
API_PORT = 8000
