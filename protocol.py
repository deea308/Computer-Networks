import json

def encode(msg: dict) -> bytes:
    """Serializare dictionar → bytes JSON cu terminator de linie pentru TCP streaming."""
    return (json.dumps(msg) + "\n").encode("utf-8")


def decode(raw: bytes) -> dict:
    """Deserializare bytes JSON → dictionar."""
    return json.loads(raw.decode("utf-8"))

