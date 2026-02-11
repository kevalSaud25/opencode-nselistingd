from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

NSE_BASE_URL = os.getenv("NSE_BASE_URL", "https://www.nseindia.com")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
FETCH_INTERVAL_HOURS = int(os.getenv("FETCH_INTERVAL_HOURS", "24"))

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate",
}
