'''Round-trip test for SQLite history.'''

import tempfile
import unittest
from pathlib import Path

from rpclat.store import connect, recent_results, record_results


class StoreRoundTripTest(unittest.TestCase):
    def test_records_two_endpoints(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            connection = connect(Path(tmp) / 'history.sqlite')
            record_results(
                connection,
                'eth_blockNumber',
                [
                    {
                        'endpoint': 'https://rpc-a.invalid',
                        'ok': 2,
                        'p50_ms': 11.0,
                        'p95_ms': 12.0,
                        'block': 300,
                        'error': None,
                    },
                    {
                        'endpoint': 'https://rpc-b.invalid',
                        'ok': 1,
                        'p50_ms': 21.0,
                        'p95_ms': 21.0,
                        'block': 299,
                        'error': 'URLError',
                    },
                ],
            )
            rows = recent_results(connection, 10)
            connection.close()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['endpoint'], 'https://rpc-b.invalid')


if __name__ == '__main__':
    unittest.main()
