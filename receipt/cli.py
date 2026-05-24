'''Command-line interface for receipt summaries.'''
from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Sequence, TextIO

from .parser import ReceiptError, failed_only, load_receipts


def build_parser() -> argparse.ArgumentParser:
    '''Create the argument parser used by the command.'''
    parser = argparse.ArgumentParser(
        prog='receipt',
        description='Summarize gas used and log counts from transaction receipts.',
    )
    parser.add_argument('path', type=Path, help='JSON file containing receipts')
    parser.add_argument(
        '--failed-only',
        action='store_true',
        help='print only receipts with a non-success status',
    )
    return parser


def run(path: Path, only_failed: bool = False, out: TextIO | None = None) -> int:
    '''Load receipts, print summaries, and return a process exit code.'''
    stream = out or sys.stdout
    try:
        receipts = load_receipts(path)
    except ReceiptError as exc:
        print(f'receipt: {exc}', file=sys.stderr)
        return 2
    selected = failed_only(receipts) if only_failed else receipts
    for receipt in selected:
        print(receipt.as_line(), file=stream)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    '''Parse arguments and run the receipt report.'''
    args = build_parser().parse_args(argv)
    return run(args.path, args.failed_only)


if __name__ == '__main__':
    raise SystemExit(main())
