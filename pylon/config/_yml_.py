import yaml

def _load_yaml(text):
    return yaml.safe_load(text)

def _dump_yaml(data):
    return yaml.safe_dump(data, sort_keys=False)