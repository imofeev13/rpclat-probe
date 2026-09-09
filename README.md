# rpclat-probe

Probe JSON-RPC endpoints for request latency and block freshness. The CLI reads a
newline-delimited endpoint file, samples each URL, and stores results in SQLite
for later comparison.

## Quick start

```sh
git clone https://github.com/imofeev13/rpclat-probe
cd rpclat-probe
python -m rpclat.cli endpoints.txt --samples 5
```

No third-party packages are required; Python 3.11 or newer is enough.

## Usage

```sh
python -m rpclat.cli endpoints.txt --samples 5 --db rpclat.sqlite --timeout 4
```

`endpoints.txt` contains one HTTP(S) JSON-RPC URL per line. Blank lines and lines
starting with `#` are ignored.

## Options

| Flag | Default | Purpose |
| --- | --- | --- |
| `endpoints` | required | File with one JSON-RPC URL per line |
| `--samples` | `3` | Requests per endpoint, capped at 20 |
| `--timeout` | `5.0` | Per-request socket timeout in seconds |
| `--db` | `rpclat.sqlite` | SQLite file for probe history |
| `--method` | `eth_blockNumber` | JSON-RPC method used for the probe |
| `--json` | off | Print machine-readable summary instead of a table |

## Sample input

```
https://rpc-a.invalid
https://rpc-b.invalid
```

## Sample output

```
endpoint                  ok   p50_ms   p95_ms   block
https://rpc-a.invalid     5    42.1     88.4     21834211
https://rpc-b.invalid     4    91.7    150.2     21834209
```

The `block` column is decoded from the `result` field as a hexadecimal quantity.
An endpoint that fails every sample exits with status 1.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | At least one sample succeeded for every endpoint |
| `1` | One or more endpoints failed all samples |
| `2` | Invalid arguments, endpoint file, or SQLite path |

## Development

```sh
python -m unittest discover -s tests -v
```

Results are appended to the `probes` table. Use the stored rows to compare
endpoint freshness over time. The project is released under the MIT license.
