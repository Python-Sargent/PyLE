import json
from pathlib import Path

def _load_json(text):
    return json.loads(text)

def _dump_json(data):
    return json.dumps(data, indent=2)