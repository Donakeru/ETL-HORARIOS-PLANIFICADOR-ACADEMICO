import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# root path
BASE_DIR = Path(__file__).resolve().parent.parent

# data paths
DATA_DIR = Path(os.getenv("DATA_DIR"), BASE_DIR / "data")
INPUT_DIR = DATA_DIR / "input" / os.getenv("CURRENT_SEMESTER")
OUTPUT_DIR = DATA_DIR / "output"
REJECTED_DIR = DATA_DIR / "rejected"
LOGS_DIR = DATA_DIR / "logs"
