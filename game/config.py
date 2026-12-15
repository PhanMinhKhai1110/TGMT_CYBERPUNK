"""Project paths and persistent player preferences."""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / 'assets'
CONFIG = ROOT / 'config' / 'settings.json'

DEFAULT = {
    'width': 0, 'height': 0, 'mode': 'resize', 'scale': 100, 'limit': 60,
    'fx': True, 'fps': False, 'flash': True, 'shake': False,
    'master': 60, 'music': 20, 'skill': 50, 'ui': 45,
    'items': 45, 'environment': 15, 'alerts': 40, 'gestures': 40,
    'critical': True, 'gesture_audio': True, 'mute': False,
    'camera': 0, 'preview': True, 'small_camera': False,
}


def load_settings(path):
    """Merge known keys with defaults, including preferences added in newer versions."""
    try:
        raw = json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        raw = {}
    if not isinstance(raw, dict):
        raw = {}
    values = DEFAULT.copy()
    for key, default in DEFAULT.items():
        if type(raw.get(key)) is type(default):
            values[key] = raw[key]
    return values, raw


def write_settings(path, settings):
    """Replace only after the full configuration is written successfully."""
    path.parent.mkdir(exist_ok=True, parents=True)
    payload = json.dumps(settings, ensure_ascii=False, indent=2) + "\n"
    temp = NamedTemporaryFile('w', dir=path.parent, prefix='.settings-', suffix='.tmp',
                              encoding='utf8', delete=False)
    try:
        with temp:
            temp.write(payload)
        Path(temp.name).replace(path)
    finally:
        Path(temp.name).unlink(missing_ok=True)
