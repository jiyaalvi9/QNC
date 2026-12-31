"""Open a video source: USB camera, CCTV (RTSP), phone camera app, or a video file."""
import os

import cv2

# TCP is more reliable than UDP for most CCTV cameras. Must be set before opening.
os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp")

USB = "USB camera"
CCTV = "CCTV (RTSP)"
PHONE = "Phone camera (app)"
UPLOAD = "Upload video"
SOURCE_TYPES = [USB, CCTV, PHONE, UPLOAD]


def open_capture(kind, value):
    """Return an opened cv2.VideoCapture, or None if it could not be opened.

    kind  : one of SOURCE_TYPES
    value : USB -> camera number (0, 1, ...), CCTV/PHONE -> stream URL, UPLOAD -> file path
    """
    if kind == USB:
        backend = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY
        cap = cv2.VideoCapture(int(value), backend)
    else:
        cap = cv2.VideoCapture(str(value))
    if not cap.isOpened():
        cap.release()
        return None
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)   # keep live streams from lagging behind
    return cap


def frames(cap, every_nth=1):
    """Yield frames, skipping so only every Nth one is processed. Stops when the source ends."""
    i = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            return
        i += 1
        if i % every_nth == 0:
            yield frame
