'''Endpoint probing and latency summaries.'''

from __future__ import annotations

import json
import socket
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

DEFAULT_METHOD = 'eth_blockNumber'


@dataclass(frozen=True)
class Sample:
    endpoint: str
    ok: bool
    latency_ms: float | None
    block: int | None
    error: str | None


def load_endpoints(path: Path) -> list[str]:
    endpoints: list[str] = []
    for raw_line in path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#'):
            continue
        endpoints.append(line)
    return endpoints


def decode_block(value: object) -> int | None:
    if not isinstance(value, str) or not value.startswith('0x'):
        return None
    try:
        return int(value, 16)
    except ValueError:
        return None


def percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = round((len(ordered) - 1) * fraction)
    return ordered[index]


def probe_once(url: str, method: str, timeout: float, request_id: int) -> Sample:
    payload = json.dumps(
        {'jsonrpc': '2.0', 'id': request_id, 'method': method, 'params': []}
    ).encode('utf-8')
    request = urllib.request.Request(
        url,
        data=payload,
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read()
        latency = (time.perf_counter() - started) * 1000
        data = json.loads(body.decode('utf-8'))
        if 'error' in data:
            return Sample(url, False, latency, None, str(data['error'])[:120])
        return Sample(url, True, latency, decode_block(data.get('result')), None)
    except (
        OSError,
        TimeoutError,
        socket.timeout,
        urllib.error.URLError,
        json.JSONDecodeError,
        ValueError,
    ) as exc:
        latency = (time.perf_counter() - started) * 1000
        return Sample(url, False, latency, None, type(exc).__name__)


def run_probe(
    endpoints: list[str], samples: int, method: str, timeout: float
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for endpoint in endpoints:
        batch = [
            probe_once(endpoint, method, timeout, request_id)
            for request_id in range(1, samples + 1)
        ]
        latencies = [
            item.latency_ms
            for item in batch
            if item.ok and item.latency_ms is not None
        ]
        blocks = [item.block for item in batch if item.block is not None]
        errors = [item.error for item in batch if item.error]
        rows.append(
            {
                'endpoint': endpoint,
                'ok': len(latencies),
                'p50_ms': percentile(latencies, 0.50),
                'p95_ms': percentile(latencies, 0.95),
                'block': max(blocks) if blocks else None,
                'error': errors[-1] if errors else None,
            }
        )
    return rows
