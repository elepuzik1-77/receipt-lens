'''Tests for receipt parsing and the command-line report.'''
from __future__ import annotations

import io
import json
from pathlib import Path
import tempfile
import unittest

from receipt.cli import run
from receipt.parser import ReceiptError, failed_only, load_receipts, normalize_receipt


SAMPLE_RECEIPTS = [
    {
        'transactionHash': '0xaaa',
        'blockNumber': '0x12',
        'gasUsed': '0x5208',
        'status': '0x1',
        'logs': [{'address': '0x1'}, {'address': '0x2'}],
    },
    {
        'transactionHash': '0xbbb',
        'blockNumber': 19,
        'gasUsed': 53000,
        'status': '0x0',
        'logs': [],
    },
]


class NormalizeReceiptTests(unittest.TestCase):
    def test_hex_quantities_and_log_count(self):
        summary = normalize_receipt(SAMPLE_RECEIPTS[0])
        self.assertEqual(summary.block_number, 18)
        self.assertEqual(summary.gas_used, 21000)
        self.assertEqual(summary.log_count, 2)
        self.assertFalse(summary.failed)

    def test_status_defaults_to_success(self):
        raw = {'transactionHash': '0xccc', 'gasUsed': 1}
        self.assertFalse(normalize_receipt(raw).failed)

    def test_missing_gas_is_rejected(self):
        with self.assertRaises(ReceiptError):
            normalize_receipt({'transactionHash': '0xddd'})

    def test_boolean_quantity_is_rejected(self):
        with self.assertRaises(ReceiptError):
            normalize_receipt({'transactionHash': '0xeee', 'gasUsed': True})


class LoadReceiptTests(unittest.TestCase):
    def _write_json(self, payload):
        handle = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8')
        with handle:
            json.dump(payload, handle)
        self.addCleanup(Path(handle.name).unlink, missing_ok=True)
        return Path(handle.name)

    def test_loads_receipts_wrapper(self):
        path = self._write_json({'receipts': SAMPLE_RECEIPTS})
        receipts = load_receipts(path)
        self.assertEqual(len(receipts), 2)
        self.assertEqual(receipts[1].gas_used, 53000)

    def test_rejects_invalid_json(self):
        path = self._write_json([])
        path.write_text('{', encoding='utf-8')
        with self.assertRaises(ReceiptError):
            load_receipts(path)


class FilterAndCliTests(unittest.TestCase):
    def test_failed_only_filters_successes(self):
        receipts = [normalize_receipt(item, index) for index, item in enumerate(SAMPLE_RECEIPTS)]
        self.assertEqual([item.tx_hash for item in failed_only(receipts)], ['0xbbb'])

    def test_cli_prints_failed_receipt(self):
        handle = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8')
        with handle:
            json.dump(SAMPLE_RECEIPTS, handle)
        self.addCleanup(Path(handle.name).unlink, missing_ok=True)
        out = io.StringIO()
        code = run(Path(handle.name), only_failed=True, out=out)
        self.assertEqual(code, 0)
        self.assertIn('0xbbb', out.getvalue())
        self.assertNotIn('0xaaa', out.getvalue())

    def test_cli_reports_read_errors(self):
        out = io.StringIO()
        code = run(Path('/nonexistent/receipts.json'), out=out)
        self.assertEqual(code, 2)
        self.assertEqual(out.getvalue(), '')


if __name__ == '__main__':
    unittest.main()
