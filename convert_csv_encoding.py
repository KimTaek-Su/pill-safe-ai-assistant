from __future__ import annotations

import argparse
from pathlib import Path


def convert_csv(input_path: Path, output_path: Path, src_encoding: str) -> None:
    raw = input_path.read_bytes()
    text = raw.decode(src_encoding)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig makes Excel/VS Code/Data Wrangler detect UTF-8 reliably.
    output_path.write_text(text, encoding="utf-8-sig", newline="")


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert CSV encoding to UTF-8 (with BOM).")
    parser.add_argument("--in", dest="input", required=True, help="Input CSV path")
    parser.add_argument("--out", dest="output", required=True, help="Output CSV path")
    parser.add_argument(
        "--src-encoding",
        default="cp949",
        help="Source encoding (default: cp949). Try euc-kr if needed.",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input not found: {input_path}")

    convert_csv(input_path, output_path, args.src_encoding)
    print(f"Converted: {input_path} -> {output_path} (src={args.src_encoding}, dst=utf-8-sig)")


if __name__ == "__main__":
    main()
