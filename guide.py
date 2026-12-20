"""Render a local Strata launch command. Never execute it or open a model."""
import argparse
import json
from pathlib import Path
import re

PROFILES = Path(__file__).with_name("profiles.json")
LIMITS = {
    "prompt-cache": (1, 8),
    "prompt-cache-every": (512, 131072),
    "conversation-cache-mib": (0, 8192),
    "conversation-cache-min-free-mib": (2560, 65536),
    "conversation-cache-swap-block-mib": (0, 256),
    "conversation-spill-mib": (0, 0),
    "vram-reserve-mib": (800, 32768),
}


def load():
    data = json.loads(PROFILES.read_text(encoding="utf-8"))
    if set(data) != {"basic", "daily", "agent"}:
        raise ValueError("Unknown profile set")
    for cfg in data.values():
        if set(cfg) != {"context", "engine"} or cfg["context"] not in ("32k", "64k", "128k"):
            raise ValueError("Unexpected profile fields or context")
        if not isinstance(cfg["engine"], dict):
            raise ValueError("Expected an engine object")
        for key, value in cfg["engine"].items():
            if key not in LIMITS or type(value) is not int:
                raise ValueError("Expected an allowlisted integer override")
            floor, ceiling = LIMITS[key]
            if not floor <= value <= ceiling:
                raise ValueError(f"Outside guide bounds for {key}")
    return data


def command(profile="basic", *, start=False, vision="off", port=8080):
    cfg = load()[profile]
    if vision not in ("off", "cpu") or type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError("Invalid vision mode or port")
    args = ["strata", "launch", "--family", "qwen4-35b-a3b", "--model", "UD-IQ4_XS",
            "--context", cfg["context"], "--kv", "int8", "--parallel", "1",
            "--vision", vision, "--access", "local", "--port", str(port), "--drafting", "auto"]
    for k, v in cfg["engine"].items():
        args.extend(["--set", f"{k}={v}"])
    args.extend(["--yes", "--no-tui"] if start else ["--plan"])
    if not all(re.fullmatch(r"[a-zA-Z0-9_=-]+", x) for x in args):
        raise ValueError("Unexpected command token")
    return args


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", nargs="?", choices=tuple(load()), default="basic")
    parser.add_argument("--start-command", action="store_true",
                        help="Print a command that can download weights and start the server")
    parser.add_argument("--vision", choices=("off", "cpu"), default="off")
    parser.add_argument("--port", type=int, default=8080)
    opts = parser.parse_args()
    print(" ".join(command(opts.profile, start=opts.start_command, vision=opts.vision, port=opts.port)))
