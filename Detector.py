"""YOLO person detection, tracking, queue zone and wait estimate."""
import math
import time
from datetime import datetime

import cv2
from ultralytics import YOLO

import Config
from Status import crowd_level


class QueueDetector:
    def __init__(self, model_path=Config.YOLO_MODEL):
        self.model = YOLO(model_path)
        self.entered = {}     # track id -> time the person entered the queue zone
        self.last_seen = {}   # track id -> last time the person was detected

    def reset(self):
        """Forget all tracks. Call before starting a new video or camera session."""
        self.entered.clear()
        self.last_seen.clear()
        predictor = getattr(self.model, "predictor", None)
        for tracker in getattr(predictor, "trackers", None) or []:
            tracker.reset()

    def process(self, frame, zone, area, counters=Config.DEFAULT_COUNTERS,
                service_min=Config.SERVICE_MINUTES_PER_PERSON, blur=True):
        """Run detection on one BGR frame.

        zone is (x1, y1, x2, y2) as fractions of the frame, e.g. (0.1, 0.3, 0.9, 0.95).
        Returns (annotated RGB image, stats dict).
        """
        h, w = frame.shape[:2]
        zx1, zy1, zx2, zy2 = int(zone[0] * w), int(zone[1] * h), int(zone[2] * w), int(zone[3] * h)

        result = self.model.track(
            frame, persist=True, conf=Config.CONF, imgsz=Config.IMG_SIZE,
            classes=[Config.PERSON_CLASS], tracker="bytetrack.yaml", verbose=False,
        )[0]

        boxes, ids = [], []
        if result.boxes is not None and len(result.boxes):
            boxes = result.boxes.xyxy.cpu().numpy().astype(int).tolist()
            if result.boxes.id is not None:
                ids = result.boxes.id.cpu().numpy().astype(int).tolist()
            else:
                ids = [None] * len(boxes)

        now = time.time()
        out = frame.copy()
        in_zone_ids, queue_count, dwell_times = set(), 0, []

        for (x1, y1, x2, y2), tid in zip(boxes, ids):
            foot_x, foot_y = (x1 + x2) // 2, y2          # where the person stands
            inside = zx1 <= foot_x <= zx2 and zy1 <= foot_y <= zy2
            if tid is not None:
                self.last_seen[tid] = now
                if inside:
                    self.entered.setdefault(tid, now)
                    dwell_times.append(now - self.entered[tid])
                    in_zone_ids.add(tid)
            if inside:
                queue_count += 1

            if blur:   # hide faces: blur the top quarter of each person box
                y_end = y1 + max(1, (y2 - y1) // 4)
                roi = out[max(y1, 0):max(y_end, 0), max(x1, 0):max(x2, 0)]
                if roi.size:
                    out[max(y1, 0):max(y_end, 0), max(x1, 0):max(x2, 0)] = cv2.GaussianBlur(roi, (31, 31), 0)

            colour = (80, 200, 80) if inside else (160, 160, 160)
            cv2.rectangle(out, (x1, y1), (x2, y2), colour, 2)
            if tid is not None:
                cv2.putText(out, f"#{tid}", (x1, max(y1 - 6, 12)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, colour, 1, cv2.LINE_AA)

        # forget people who left the zone or the frame
        for tid in list(self.entered):
            if tid not in in_zone_ids:
                self.entered.pop(tid)
        for tid in list(self.last_seen):
            if now - self.last_seen[tid] > 60:
                self.last_seen.pop(tid)

        cv2.rectangle(out, (zx1, zy1), (zx2, zy2), (0, 140, 255), 2)
        cv2.putText(out, "Queue zone", (zx1 + 6, zy1 + 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 140, 255), 2, cv2.LINE_AA)

        crowd_count = len(boxes)
        stats = {
            "area": area,
            "crowd_count": crowd_count,
            "queue_count": queue_count,
            "level": crowd_level(crowd_count),
            "est_wait_min": math.ceil(queue_count * service_min / max(counters, 1)),
            "avg_wait_in_zone_min": round(sum(dwell_times) / len(dwell_times) / 60, 1) if dwell_times else 0.0,
            "ts": now,
            "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        return cv2.cvtColor(out, cv2.COLOR_BGR2RGB), stats
