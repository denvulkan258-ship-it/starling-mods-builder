#!/usr/bin/env python3
"""Verifica os .so gerados: ELF aarch64, exports do entrypoint, identidade 8eb271b3,
NEEDED apenas libc/libdl e tamanho compativel com um mod real."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

OUT = Path("/data/data/com.termux/files/home/starling-build/.cache/local-build/out")
PIN = b"8eb271b31629aa7941618596b70ca93fc576fcb5"
ALLOWED_NEEDED = {"libc.so", "libdl.so", "liblog.so", "libm.so"}


def readelf(args: list[str], path: Path) -> str:
    proc = subprocess.run(["readelf", *args, str(path)], capture_output=True, text=True)
    return proc.stdout


def main() -> int:
    names = sys.argv[1:]
    files = sorted(OUT.glob("*.so"))
    if names:
        files = [f for f in files if any(n in f.name for n in names)]
    bad = 0
    for path in files:
        data = path.read_bytes()
        syms = readelf(["-sW", "--dyn-syms"], path)
        exports = re.findall(r"\b(sunrise_native_build|sunrise_native_mod_v1)\b", syms)
        machine = "AArch64" in readelf(["-h"], path)
        ident = PIN in data
        needed = re.findall(r"\(NEEDED\)\s+Shared library: \[([^\]]+)\]", readelf(["-dW"], path))
        unexpected = [n for n in needed if n not in ALLOWED_NEEDED]
        ok = machine and ident and len(set(exports)) == 2 and not unexpected and path.stat().st_size > 400_000
        status = "OK " if ok else "BAD"
        print(f"{status} {path.name:52s} {path.stat().st_size//1024:5d}KB "
              f"exports={sorted(set(exports))} needed={needed}")
        if not ok:
            bad += 1
    print(f"{len(files) - bad}/{len(files)} validos")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
