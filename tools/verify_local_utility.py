"""Read-only local utility integrity check; does not execute or transfer files."""
import argparse
import hashlib
from pathlib import Path
import re

def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-fA-F]{64}", args.sha256):
        parser.error("expected SHA-256 must be 64 hexadecimal characters")
    try:
        actual = sha256(args.file)
    except OSError as exc:
        parser.exit(2, str(exc) + "\n")
    print("SHA-256:", actual)
    match = actual == args.sha256.lower()
    print("Match" if match else "Mismatch")
    return 0 if match else 1

if __name__ == "__main__":
    raise SystemExit(main())
