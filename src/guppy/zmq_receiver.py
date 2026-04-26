"""
ZeroMQ subscriber that feeds live glider data into the shared state.

The backend should publish JSON-encoded messages on a ZMQ PUB socket.
Expected message schema:

  {
    "glider_id": "sg001",
    "name": "Seaglider 001",       # optional, used on first contact
    "timestamp": 1714123456.789,   # Unix time
    "lat": 58.123,
    "lon": 2.456,
    "engineering": {
      "battery_v": 14.8,
      "pitch_deg": -20.5,
      "depth_m": 45.2,
      "heading_deg": 270.0
    },
    "science": {
      "temperature_c": 12.3,
      "salinity_psu": 35.1,
      "chlorophyll_ug_l": 0.45,
      "dissolved_oxygen_umol_l": 280.5
    }
  }

Usage in app.py (inside an async main):
    asyncio.create_task(receive_loop("tcp://localhost:5555"))
"""

import asyncio
import json

import zmq.asyncio

from state import upsert
from utils.logging import get_logger

logger = get_logger(__name__)

async def receive_loop(endpoint: str, topic: bytes = b"") -> None:
    ctx = zmq.asyncio.Context()
    sock = ctx.socket(zmq.SUB)
    sock.connect(endpoint)
    sock.setsockopt(zmq.SUBSCRIBE, topic)
    try:
        while True:
            raw = await sock.recv()
            try:
                upsert(json.loads(raw))
            except (json.JSONDecodeError, KeyError):
                pass
    finally:
        sock.close()
        ctx.term()


