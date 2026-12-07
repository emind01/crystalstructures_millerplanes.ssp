"""Read and write local preferences for the crystal viewer."""

import json
import os
from pathlib import Path
import tempfile


TEXT_SIZES = {'Standard': 0, 'Large': 2, 'Extra large': 4}


def preferences_path():
    if os.name == 'nt':
        base = os.environ.get('APPDATA') or Path.home() / 'AppData' / 'Roaming'
    else:
        base = os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config'
    return Path(base) / 'solidstate' / 'preferences.json'


def load_preferences(path):
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    cleaned = {}
    for key in ('dark', 'atom_labels'):
        if isinstance(data.get(key), bool):
            cleaned[key] = data[key]
    if isinstance(data.get('text_size'), str) and data['text_size'] in TEXT_SIZES:
        cleaned['text_size'] = data['text_size']
    if isinstance(data.get('export_folder'), str):
        cleaned['export_folder'] = data['export_folder']
    return cleaned


def save_preferences(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(data, stream)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
