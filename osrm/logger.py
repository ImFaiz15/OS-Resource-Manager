"""Activity logging to logs/activity.log."""
import logging
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG_FILE = ROOT / "logs" / "activity.log"


def get_logger():
    log = logging.getLogger("osrm")
    if not log.handlers:
        log.setLevel(logging.INFO)
        try:
            LOG_FILE.parent.mkdir(exist_ok=True)
            handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
        except OSError:
            handler = logging.NullHandler()   # never crash because logging failed
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s"))
        log.addHandler(handler)
    return log
