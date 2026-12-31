"""Small JSON API for the mobile app.

Run it next to the Streamlit app:
    uvicorn Api:app --host 0.0.0.0 --port 8000

The Android app calls:
    GET http://<pc-ip>:8000/status            all areas
    GET http://<pc-ip>:8000/status/OPD        one area
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

import Status

app = FastAPI(title="QNC status API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])


@app.get("/status")
def all_status():
    return Status.read_status()


@app.get("/status/{area}")
def one_status(area: str):
    data = Status.read_status()
    for name, stats in data.items():
        if name.lower() == area.lower():
            return stats
    raise HTTPException(status_code=404, detail=f"No data for area '{area}'")


@app.get("/health")
def health():
    return {"ok": True}
