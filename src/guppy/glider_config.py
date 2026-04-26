from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import yaml

# config/ lives at the project root, three levels above this file (src/guppy/)
_CONFIG_DIR = Path(__file__).parent.parent.parent / "config"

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
    parameters: List[Parameter] = field(default_factory=list)


@dataclass
class GliderConfig:
    glider_id: str
    name: str
    sensors: List[Sensor]
    engineering: List[str]  # ordered glider_keys for the engineering panel
    science: List[str]      # ordered glider_keys for the science panel

    def param_lookup(self) -> Dict[str, Parameter]:
        """Return {glider_key: Parameter} for every parameter across all sensors."""
        return {
            p.glider_key: p
            for sensor in self.sensors
            for p in sensor.parameters
        }


def _load_sensor(sensor_id: str) -> Sensor:
    path = _CONFIG_DIR / "sensors" / f"{sensor_id}.yaml"
    with open(path) as f:
        data = yaml.safe_load(f)
    return Sensor(
        sensor_id=data["sensor_id"],
        name=data["name"],
        parameters=[
            Parameter(p["name"], p["glider_key"], p["unit"])
            for p in data.get("parameters", [])
        ],
    )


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
        engineering=data.get("engineering", []),
        science=data.get("science", []),
    )
    _cache[glider_id] = cfg
    return cfg
