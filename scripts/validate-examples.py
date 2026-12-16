#!/usr/bin/env python3
"""Extrai os `example` do mappings para mods minimos e compila cada um com o builder local.

Prova que o codigo embutido no mappings compila contra o SDK pinado (8eb271b3).
Uso: python3 validate-examples.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

MAP = Path("/data/data/com.termux/files/home/starling-build/starling-mods-builder/sunrise-8eb271b3.map.jsonl")
WORK = Path("/data/data/com.termux/files/home/starling-build/.cache/mappings-examples")
BUILDER = Path("/data/data/com.termux/files/home/starling-build/build-local-mod.sh")
OUT = Path("/data/data/com.termux/files/home/starling-build/.cache/local-build/out")
PIN = "8eb271b31629aa7941618596b70ca93fc576fcb5"

CARGO = """[package]
name = "mod-{ident}"
version = "0.1.0"
edition = "2024"

[lib]
crate-type = ["cdylib"]

[dependencies]
sunrise-mod-api = {{ path = ".sunrise/sdk/api/crates/sunrise-mod-api" }}
"""

MANIFEST = """id = "{ident}"
name = "Example {ident}"
version = "0.1.0"
description = "Example extracted from the mappings"
authors = ["mappings"]
api = "0.2"
side = "client"

[native]
game = "26.3"
sunrise = "{pin}"
"""


def main() -> int:
    WORK.mkdir(parents=True, exist_ok=True)
    examples = []
    for line in MAP.read_text().splitlines():
        rec = json.loads(line)
        if rec.get("k") == "example":
            examples.append(rec)
    failed = []
    for rec in examples:
        ident = rec["id"].split(":", 1)[1].replace("-", "_")
        root = WORK / ident
        (root / "src").mkdir(parents=True, exist_ok=True)
        (root / "Cargo.toml").write_text(CARGO.format(ident=ident))
        (root / "sunrise-mod.toml").write_text(MANIFEST.format(ident=ident, pin=PIN))
        (root / "src/lib.rs").write_text(rec["code"])
        print(f"== compilando {rec['id']} ...", flush=True)
        proc = subprocess.run(
            ["bash", str(BUILDER), str(root), str(OUT)],
            capture_output=True, text=True,
        )
        if proc.returncode != 0:
            tail = (proc.stdout + proc.stderr).strip().splitlines()[-8:]
            print("\n".join(tail))
            failed.append(rec["id"])
        else:
            print(f"   OK {rec['id']}")
    print(f"exemplos: {len(examples) - len(failed)}/{len(examples)} compilam")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
