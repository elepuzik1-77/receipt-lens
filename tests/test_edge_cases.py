'''Edge case coverage for receipt parsing.'''
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from receipt.parser import ReceiptError, load_receipts, normalize_receipt


class EdgeCaseTests(unittest.TestCase):
    def _write(self, payload):
        handle = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8')
        with handle:
            json.dump(payload, handle)
        self.addCleanup(Path(handle.name).unlink, missing_ok=True)
        return Path(handle.name)

    def test_empty_array_is_valid(self):
        self.assertEqual(load_receipts(self._write([])), [])

    def test_single_receipt_object_is_accepted(self):
        path = self._write({'transactionHash': '0xabc', 'gasUsed': '0x10'})
        self.assertEqual(load_receipts(path)[0].gas_used, 16)

    def test_receipts_key_requires_list(self):
        with self.assertRaises(ReceiptError):
            load_receipts(self._write({'receipts': {}}))

    def test_missing_logs_defaults_to_zero(self):
        summary = normalize_receipt({'transactionHash': '0xdef', 'gasUsed': 1})
        self.assertEqual(summary.log_count, 0)

    def test_invalid_hex_is_rejected(self):
        with self.assertRaises(ReceiptError):
            normalize_receipt({'transactionHash': '0x123', 'gasUsed': '0xzz'})


if __name__ == '__main__':
    unittest.main()
