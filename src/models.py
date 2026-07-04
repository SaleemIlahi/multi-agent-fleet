import json
import hashlib

def canon(obj) -> bytes:
    """Canonicalize a JSON-serializable object for consistent hashing."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def sha(obj) -> str:
    """Compute sha256 prefix hash of an object."""
    return "sha256:" + hashlib.sha256(canon(obj)).hexdigest()
