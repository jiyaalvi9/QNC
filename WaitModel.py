"""Used by the app: turns a camera count into an estimated wait in minutes."""
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import joblib

MODEL_FILE = Path(__file__).with_name("wait_model.joblib")


@lru_cache(maxsize=1)
def _load():
    return joblib.load(MODEL_FILE)


def predict_wait(people, counters, area="hospital_opd", now=None):
    """Minutes, or None when the model can't answer (then use the simple formula)."""
    if not MODEL_FILE.is_file():
        return None
    b = _load()
    # unknown area, or a longer queue than it ever trained on
    if area not in b["max_people"] or people > b["max_people"][area]:
        return None
    if people <= 0:
        return 0.0
    now = now or datetime.now()
    row = [[b["areas"].index(area), people, max(1, counters),
            now.hour + now.minute / 60, now.weekday()]]
    return round(max(0.0, float(b["model"].predict(row)[0])), 1)


if __name__ == "__main__":
    for n in (0, 2, 5, 10):
        print(n, "people, 2 counters ->", predict_wait(n, 2), "min")
