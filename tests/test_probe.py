'''Tests for probing, summaries, and storage.'''

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from rpclat.cli import format_table
from rpclat.probe import Sample, decode_block, load_endpoints, percentile, run_probe
from rpclat.store import connect, recent_results, record_results


class EndpointFileTest(unittest.TestCase):
    def test_skips_comments_and_blanks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'endpoints.txt'
            path.write_text('# primary\n\nhttps://rpc-a.invalid\n https://rpc-b.invalid \n', encoding='utf-8')
            self.assertEqual(
                load_endpoints(path),
                ['https://rpc-a.invalid', 'https://rpc-b.invalid'],
            )


class DecodeTest(unittest.TestCase):
    def test_decodes_hex_quantity(self) -> None:
        self.assertEqual(decode_block('0x10'), 16)

    def test_rejects_non_hex_values(self) -> None:
        self.assertIsNone(decode_block('latest'))
        self.assertIsNone(decode_block(42))


class PercentileTest(unittest.TestCase):
    def test_returns_none_for_empty_input(self) -> None:
        self.assertIsNone(percentile([], 0.5))

    def test_uses_nearest_rank(self) -> None:
        self.assertEqual(percentile([10.0, 20.0, 30.0], 0.5), 20.0)
        self.assertEqual(percentile([10.0, 20.0, 30.0], 0.95), 30.0)


class RunProbeTest(unittest.TestCase):
    def test_summarizes_mixed_samples(self) -> None:
        batch = [
            Sample('https://rpc-a.invalid', True, 10.0, 100, None),
            Sample('https://rpc-a.invalid', False, 30.0, None, 'URLError'),
        ]
        with mock.patch('rpclat.probe.probe_once', side_effect=batch):
            rows = run_probe(['https://rpc-a.invalid'], 2, 'eth_blockNumber', 1.0)
        self.assertEqual(rows[0]['ok'], 1)
        self.assertEqual(rows[0]['p50_ms'], 10.0)
        self.assertEqual(rows[0]['block'], 100)
        self.assertEqual(rows[0]['error'], 'URLError')


class StoreTest(unittest.TestCase):
    def test_records_and_reads_recent_results(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            connection = connect(Path(tmp) / 'history.sqlite')
            record_results(
                connection,
                'eth_blockNumber',
                [
                    {
                        'endpoint': 'https://rpc-a.invalid',
                        'ok': 3,
                        'p50_ms': 12.5,
                        'p95_ms': 18.0,
                        'block': 200,
                        'error': None,
                    }
                ],
            )
            rows = recent_results(connection, 5)
            connection.close()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['block'], 200)


class TableTest(unittest.TestCase):
    def test_formats_empty_latency(self) -> None:
        text = format_table(
            [
                {
                    'endpoint': 'https://rpc-a.invalid',
                    'ok': 0,
                    'p50_ms': None,
                    'p95_ms': None,
                    'block': None,
                }
            ]
        )
        self.assertIn('endpoint', text)
        self.assertIn('https://rpc-a.invalid', text)


if __name__ == '__main__':
    unittest.main()
