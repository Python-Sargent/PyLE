import yaml

def _load_yaml(text):
    return yaml.safe_load(text)

def _save_yaml(path, data):
    with open(path, "w") as file:
        file.write(_dump_yaml(data))

def _dump_yaml(data):
    return yaml.safe_dump(data, sort_keys=False)