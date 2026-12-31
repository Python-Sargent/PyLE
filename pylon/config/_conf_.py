def _load_conf(lines):
    out = {}
    for line in lines:
        if len(line) > 0:
            kv_pair = line.split(" = ")
            key = kv_pair[0] or "unknown_property"
            value = kv_pair[1] or None
            out[key] = value

def _dump_conf(data):
    out = ""
    for key, value in data.items():
        out += str(key) + " = " + str(value) + "\n"
    return out

def _save_conf(path, data):
    with open(path, "w") as file:
        file.write(_dump_conf(data))