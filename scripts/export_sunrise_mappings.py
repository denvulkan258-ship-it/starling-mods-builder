#!/usr/bin/env python3
"""Export the complete Sunrise developer mapping to TXT, JSON, and Sunrise Tiny."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "SUNRISE-DEV-MAPPINGS.md"
COMMIT = "8eb271b31629aa7941618596b70ca93fc576fcb5"
APPENDIX_MARKER = "### A.1 — Índice integral da API Rust"
ENTRY_RE = re.compile(
    r"<details><summary><code>(?P<path>.*?)</code>\s*"
    r"<small>\((?P<kind>.*?)\)</small></summary>"
    r"(?P<body>.*?)</details>",
    re.DOTALL,
)
SIGNATURE_RE = re.compile(r"```rust\n(.*?)\n```", re.DOTALL)
SOURCE_RE = re.compile(r"\[source\]\(([^)]+)\)")


def parse_symbols(markdown: str) -> tuple[int, list[dict[str, str | None]]]:
    try:
        appendix = markdown[markdown.index(APPENDIX_MARKER) :]
    except ValueError as exc:
        raise ValueError(f"API appendix marker not found: {APPENDIX_MARKER}") from exc

    count_match = re.search(r"\*\*Índice:\*\*\s+(\d+)\s+símbolos", appendix)
    if not count_match:
        raise ValueError("Declared complete API symbol count not found")
    expected_count = int(count_match.group(1))

    symbols: list[dict[str, str | None]] = []
    for match in ENTRY_RE.finditer(appendix):
        body = match.group("body")
        signature = SIGNATURE_RE.search(body)
        source = SOURCE_RE.search(body)
        if signature is None:
            raise ValueError(f"Missing Rust signature for {match.group('path')}")
        source_url = source.group(1) if source else None
        if source_url is not None and COMMIT not in source_url:
            raise ValueError(f"Incorrectly pinned source for {match.group('path')}")
        symbols.append(
            {
                "kind": match.group("kind"),
                "path": match.group("path"),
                "signature": signature.group(1),
                "source": source_url,
            }
        )

    if len(symbols) != expected_count:
        raise ValueError(
            f"API index declares {expected_count} symbols but contains {len(symbols)} entries"
        )
    paths = [symbol["path"] for symbol in symbols]
    if len(paths) != len(set(paths)):
        raise ValueError("API index contains duplicate symbol paths")
    return expected_count, symbols


def plain_text(markdown: str) -> str:
    text = markdown.replace("\r\n", "\n")
    text = re.sub(r"<a\s+id=[\"'][^\"']+[\"']\s*>|</a>", "", text, flags=re.IGNORECASE)
    text = re.sub(
        r"</?(?:details|summary|small|code|span|div)\b[^>]*>",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 <\2>", text)
    text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"^```[^\n]*$", "", text, flags=re.MULTILINE)
    text = re.sub(r"`([^`\n]+)`", r"\1", text)
    text = re.sub(r"^>\s?", "", text, flags=re.MULTILINE)
    text = re.sub(r"[ \t]+$", "", text, flags=re.MULTILINE)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


def tiny_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r")


def write_exports(
    markdown: str,
    expected_count: int,
    symbols: list[dict[str, str | None]],
) -> None:
    txt_path = ROOT / "SUNRISE-DEV-MAPPINGS.txt"
    json_path = ROOT / "SUNRISE-DEV-MAPPINGS.json"
    tiny_path = ROOT / "SUNRISE-DEV-MAPPINGS.tiny"

    txt_path.write_text(plain_text(markdown), encoding="utf-8")

    data = {
        "format": "sunrise-dev-mappings-json",
        "format_version": 1,
        "metadata": {
            "sunrise_commit": COMMIT,
            "crates": ["sunrise-mod-api", "sunrise-mod-vocab"],
            "symbol_count": expected_count,
            "symbols_are_rustdoc_public_items_and_trait_members": True,
            "source_is_null_when_rustdoc_has_no_direct_source_span": True,
        },
        "guide_markdown": markdown,
        "symbols": symbols,
    }
    json_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    tiny_lines = [
        "sunrise-tiny\t1",
        f"meta\tapi_commit\t{COMMIT}",
        "meta\tcrates\tsunrise-mod-api,sunrise-mod-vocab",
        f"meta\tsymbol_count\t{expected_count}",
        "columns\tkind\tpath\tsignature\tsource",
    ]
    for symbol in symbols:
        values = (
            symbol["kind"],
            symbol["path"],
            symbol["signature"],
            symbol["source"] or "-",
        )
        tiny_lines.append("symbol\t" + "\t".join(tiny_escape(value) for value in values))
    tiny_path.write_text("\n".join(tiny_lines) + "\n", encoding="utf-8")

    print(f"Wrote {txt_path.name}, {json_path.name}, and {tiny_path.name}: {expected_count} symbols")


def main() -> int:
    try:
        markdown = SOURCE.read_text(encoding="utf-8")
        count, symbols = parse_symbols(markdown)
        write_exports(markdown, count, symbols)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
