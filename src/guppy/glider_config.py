from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import yaml

# config/ lives at the project root, three levels above this file (src/guppy/)
_CONFIG_DIR = Path(__file__).parent.parent.parent / "config"
_CATEGORIES = ("engineering", "science")

# In-process cache so YAML files are not re-read on every callback tick
_cache: Dict[str, Optional["GliderConfig"]] = {}


@dataclass
class Parameter:
    name: str       # display label, e.g. "Temperature"
    glider_key: str # key used in ZMQ messages, e.g. "temperature_c"
    unit: str       # display unit, e.g. "°C"


@dataclass
class Sensor:
    sensor_id: str
    name: str
    category: str   # "engineering" or "science", derived from subdirectory
    parameters: List[Parameter] = field(default_factory=list)


@dataclass
class GliderConfig:
    glider_id: str
    name: str
    sensors: List[Sensor]

    @property
    def engineering(self) -> List[str]:
        """Ordered glider_keys for all engineering-category sensors."""
        return [p.glider_key for s in self.sensors if s.category == "engineering" for p in s.parameters]

    @property
    def science(self) -> List[str]:
        """Ordered glider_keys for all science-category sensors."""
        return [p.glider_key for s in self.sensors if s.category == "science" for p in s.parameters]

    def param_lookup(self) -> Dict[str, Parameter]:
        """Return {glider_key: Parameter} for every parameter across all sensors."""
        return {p.glider_key: p for s in self.sensors for p in s.parameters}


def _load_sensor(sensor_id: str) -> Sensor:
    for category in _CATEGORIES:
        path = _CONFIG_DIR / "sensors" / category / f"{sensor_id}.yaml"
        if path.exists():
            with open(path) as f:
                data = yaml.safe_load(f)
            return Sensor(
                sensor_id=data["sensor_id"],
                name=data["name"],
                category=category,
                parameters=[
                    Parameter(p["name"], p["glider_key"], p["unit"])
                    for p in data.get("parameters", [])
                ],
            )
    searched = ", ".join(str(_CONFIG_DIR / "sensors" / c) for c in _CATEGORIES)
    raise FileNotFoundError(f"Sensor '{sensor_id}' not found in: {searched}")


def load(glider_id: str) -> Optional[GliderConfig]:
    """Load and cache the config for a glider. Returns None if no config file exists."""
    if glider_id in _cache:
        return _cache[glider_id]

    path = _CONFIG_DIR / "gliders" / f"{glider_id}.yaml"
    if not path.exists():
        _cache[glider_id] = None
        return None

    with open(path) as f:
        data = yaml.safe_load(f)

    cfg = GliderConfig(
        glider_id=data["glider_id"],
        name=data["name"],
        sensors=[_load_sensor(s) for s in data.get("sensors", [])],
    )
    _cache[glider_id] = cfg
    return cfg
