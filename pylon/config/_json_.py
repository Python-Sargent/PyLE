import json

def _load_json(text):
    return json.loads(text)

def _dump_json(data):
    return json.dumps(data, indent=2)

def _save_json(path, data):
    with open(path, "w") as file:
        file.write(_dump_json(data))