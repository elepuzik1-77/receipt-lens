# receipt-lens

Reads a JSON array of Ethereum transaction receipts and prints one compact line per receipt: transaction hash, block number, gas used, log count, and status. A single receipt object or an object with a `receipts` array is also accepted.

Run it against an exported receipt file:

```sh
python -m receipt.cli receipts.json --failed-only
```

Sample output:

```text
0xabc123 block=19000001 gas=21000 logs=2 status=success
0xdef456 block=19000002 gas=53000 logs=0 status=failed
```

The parser accepts integer values and `0x`-prefixed quantities. Missing `logs` defaults to an empty list; missing `status` defaults to success.

Tests: `python -m unittest discover -s tests`.
