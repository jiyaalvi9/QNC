"""Shared status store.

The Streamlit app writes the latest numbers for each area to a JSON file.
Api.py (for the mobile app) and ChatBot.py read the same file.
"""
import csv
import json
import os
import time

import Config


def read_status():
    """Return {area: stats}, each with an 'age_seconds' field. {} if nothing yet."""
    try:
        data = json.loads(Config.STATUS_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, PermissionError):
        return {}
    now = time.time()
    for stats in data.values():
        stats["age_seconds"] = int(now - stats.get("ts", now))
    return data


def write_status(stats):
    """Store the latest stats for one area. Skips quietly if the file is busy."""
    try:
        data = json.loads(Config.STATUS_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, PermissionError):
        data = {}
    data[stats["area"]] = stats
    tmp = Config.STATUS_FILE.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        os.replace(tmp, Config.STATUS_FILE)
    except PermissionError:
        pass   # on Windows the file can be locked while the API reads it


def append_history(stats):
    new_file = not Config.HISTORY_FILE.exists()
    with open(Config.HISTORY_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["time", "area", "crowd_count", "queue_count", "level", "est_wait_min"])
        writer.writerow([stats["updated"], stats["area"], stats["crowd_count"],
                         stats["queue_count"], stats["level"], stats["est_wait_min"]])


def crowd_level(count):
    """Low / Medium / High from the number of people in the frame."""
    if count < Config.LOW_BELOW:
        return "Low"
    if count < Config.MEDIUM_BELOW:
        return "Medium"
    return "High"
