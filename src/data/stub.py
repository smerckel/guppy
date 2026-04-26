"""Synthetic glider data generator for development without a real backend."""

import asyncio
import math
import time
from typing import Optional

import glider_config
from state import upsert

_INITIAL = [
    {"glider_id": "sg001", "lat": 58.00, "lon": 2.00},
    {"glider_id": "sg002", "lat": 57.50, "lon": 1.50},
    {"glider_id": "sg003", "lat": 58.50, "lon": 2.50},
]

_PHASES = [i * (2 * math.pi / len(_INITIAL)) for i in range(len(_INITIAL))]


def _value(key: str, t: float, phase: float, depth: float) -> Optional[float]:
    """Return a plausible synthetic value for the given glider_key."""
    match key:
        case "battery_v":
            return max(10.0, 15.0 - 0.002 * t)
        case "pitch_deg":
            return -22.0 * math.sin(t * 0.05 + phase)
        case "roll_deg":
            return 3.0 * math.sin(t * 0.10 + phase + 0.5)
        case "heading_deg":
            return (90.0 + math.degrees(phase) + t * 0.3) % 360.0
        case "depth_m":
            return depth
        case "pressure_dbar":
            return depth * 1.0076  # seawater: 1 dbar ≈ 0.99 m
        case "temperature_c":
            return 12.0 + 3.0 * math.sin(t * 0.02 + phase) - 0.04 * depth
        case "conductivity_S_m":
            return 4.0 + 0.5 * math.sin(t * 0.02 + phase)
        case "salinity_psu":
            return 35.0 + 0.3 * math.cos(t * 0.03 + phase)
        case "chlorophyll_ug_l":
            return max(0.0, 0.5 + 0.4 * math.sin(t * 0.07 + phase))
        case "dissolved_oxygen_umol_l":
            return 280.0 + 15.0 * math.cos(t * 0.04 + phase)
        case "oxygen_saturation_percent":
            return 95.0 + 5.0 * math.cos(t * 0.04 + phase)
        case _:
            return None


async def simulate():
    t = 0
    while True:
        for g, phase in zip(_INITIAL, _PHASES):
            gid = g["glider_id"]
            depth = 50.0 * abs(math.sin(t * 0.05 + phase)) + 5.0
            lat = g["lat"] + 0.001 * t * math.cos(phase + t * 0.015)
            lon = g["lon"] + 0.001 * t * math.sin(phase + t * 0.012)

            cfg = glider_config.load(gid)
            engineering: dict = {}
            science: dict = {}

            if cfg is not None:
                eng_set = set(cfg.engineering)
                sci_set = set(cfg.science)
                all_keys = {p.glider_key for s in cfg.sensors for p in s.parameters}
                for key in all_keys:
                    val = _value(key, t, phase, depth)
                    if val is None:
                        continue
                    if key in eng_set:
                        engineering[key] = val
                    elif key in sci_set:
                        science[key] = val
            else:
                # No config: fall back to a minimal set so something is visible
                engineering = {
                    "battery_v": _value("battery_v", t, phase, depth),
                    "pitch_deg": _value("pitch_deg", t, phase, depth),
                    "depth_m": depth,
                }
                science = {
                    "temperature_c": _value("temperature_c", t, phase, depth),
                }

            upsert({
                "glider_id": gid,
                "name": cfg.name if cfg else gid,
                "timestamp": time.time(),
                "lat": lat,
                "lon": lon,
                "engineering": engineering,
                "science": science,
            })

        t += 1
        await asyncio.sleep(2)
