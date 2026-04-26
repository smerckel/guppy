import threading
import time
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

MAX_HISTORY = 500


@dataclass
class GliderState:
    glider_id: str
    name: str
    lat: float = 0.0
    lon: float = 0.0
    track: List[Tuple[float, float]] = field(default_factory=list)
    timestamps: List[float] = field(default_factory=list)
    engineering: Dict[str, List[float]] = field(default_factory=dict)
    science: Dict[str, List[float]] = field(default_factory=dict)
    last_update: float = field(default_factory=time.time)


_lock = threading.Lock()
_gliders: Dict[str, GliderState] = {}


def get_all() -> Dict[str, GliderState]:
    with _lock:
        return dict(_gliders)


def glider_ids() -> List[str]:
    with _lock:
        return list(_gliders.keys())


def upsert(data: dict) -> None:
    gid = data["glider_id"]
    ts = data.get("timestamp", time.time())

    with _lock:
        if gid not in _gliders:
            _gliders[gid] = GliderState(glider_id=gid, name=data.get("name", gid))

        g = _gliders[gid]
        g.lat = data["lat"]
        g.lon = data["lon"]
        g.last_update = ts

        g.track.append((data["lat"], data["lon"]))
        if len(g.track) > MAX_HISTORY:
            g.track = g.track[-MAX_HISTORY:]

        g.timestamps.append(ts)
        if len(g.timestamps) > MAX_HISTORY:
            g.timestamps = g.timestamps[-MAX_HISTORY:]

        for key, val in data.get("engineering", {}).items():
            g.engineering.setdefault(key, []).append(val)
            if len(g.engineering[key]) > MAX_HISTORY:
                g.engineering[key] = g.engineering[key][-MAX_HISTORY:]

        for key, val in data.get("science", {}).items():
            g.science.setdefault(key, []).append(val)
            if len(g.science[key]) > MAX_HISTORY:
                g.science[key] = g.science[key][-MAX_HISTORY:]
