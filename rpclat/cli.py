'''Command-line entry point for rpclat.'''

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from .probe import DEFAULT_METHOD, load_endpoints, run_probe
from .store import connect, record_results


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='rpclat',
        description='Measure JSON-RPC latency and block freshness across endpoints.',
    )
    parser.add_argument('endpoints', type=Path, help='file with one JSON-RPC URL per line')
    parser.add_argument('--samples', type=int, default=3, help='requests per endpoint')
    parser.add_argument('--timeout', type=float, default=5.0, help='request timeout in seconds')
    parser.add_argument('--db', type=Path, default=Path('rpclat.sqlite'), help='SQLite history file')
    parser.add_argument('--method', default=DEFAULT_METHOD, help='JSON-RPC method to call')
    parser.add_argument('--json', action='store_true', help='print JSON instead of a table')
    return parser


def format_table(rows: list[dict[str, object]]) -> str:
    lines = [
        '{:<26} {:>3} {:>7} {:>7} {:>10}'.format(
            'endpoint', 'ok', 'p50_ms', 'p95_ms', 'block'
        )
    ]
    for row in rows:
        p50 = '' if row['p50_ms'] is None else '{:.1f}'.format(row['p50_ms'])
        p95 = '' if row['p95_ms'] is None else '{:.1f}'.format(row['p95_ms'])
        block = '' if row['block'] is None else str(row['block'])
        lines.append(
            '{:<26} {:>3} {:>7} {:>7} {:>10}'.format(
                str(row['endpoint'])[:26], row['ok'], p50, p95, block
            )
        )
    return '\\n'.join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not 1 <= args.samples <= 20:
        parser.error('--samples must be between 1 and 20')
    if args.timeout <= 0:
        parser.error('--timeout must be positive')
    try:
        endpoints = load_endpoints(args.endpoints)
    except OSError as exc:
        print(f'cannot read endpoint file: {exc}', file=sys.stderr)
        return 2
    if not endpoints:
        print('endpoint file is empty', file=sys.stderr)
        return 2
    try:
        connection = connect(args.db)
    except sqlite3.Error as exc:
        print(f'cannot open database: {exc}', file=sys.stderr)
        return 2
    try:
        rows = run_probe(endpoints, args.samples, args.method, args.timeout)
        record_results(connection, args.method, rows)
    finally:
        connection.close()
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        print(format_table(rows))
    return 0 if all(int(row['ok']) > 0 for row in rows) else 1


if __name__ == '__main__':
    raise SystemExit(main())
