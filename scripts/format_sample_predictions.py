from __future__ import annotations

import argparse
import re
from pathlib import Path


def parse_blocks(text: str):
    blocks = []
    current = {}
    for line in text.splitlines():
        line = line.rstrip()
        if line.startswith("--- #"):
            if current:
                blocks.append(current)
                current = {}
            continue
        if line.startswith("Text:"):
            current["text"] = line.split("Text:", 1)[1].strip()
        elif line.startswith("True:"):
            current["true"] = line.split("True:", 1)[1].strip()
        elif line.startswith("Predicted:"):
            m = re.match(r"Predicted:\s*(.+?)\s*\(confidence:\s*([0-9.]+)\)", line)
            if m:
                current["pred"] = m.group(1).strip()
                current["conf"] = m.group(2).strip()
    if current:
        blocks.append(current)
    return [b for b in blocks if {"text", "true", "pred", "conf"} <= set(b)]


def escape_md(text: str) -> str:
    text = text.replace("|", "\\|")
    text = text.replace("`", "\\`")
    return text


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert notebook wrong-prediction output into a markdown table."
    )
    parser.add_argument("input", type=Path, help="Path to a text file with notebook output.")
    parser.add_argument(
        "--limit",
        type=int,
        default=5,
        help="Maximum number of rows to emit.",
    )
    args = parser.parse_args()

    text = args.input.read_text(encoding="utf-8")
    blocks = parse_blocks(text)[: args.limit]

    print("| Text | True | Predicted | Confidence |")
    print("| --- | --- | --- | ---: |")
    for block in blocks:
        text = escape_md(block["text"])
        print(f"| `{text}` | `{block['true']}` | `{block['pred']}` | `{block['conf']}` |")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
