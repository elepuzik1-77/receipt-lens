'''Normalize transaction receipt JSON into summary records.'''
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any, Iterable


class ReceiptError(ValueError):
    '''Raised when a receipt file or entry cannot be interpreted.'''


@dataclass(frozen=True)
class ReceiptSummary:
    '''The fields needed for a compact receipt report.'''

    tx_hash: str
    block_number: int
    gas_used: int
    log_count: int
    status: int

    @property
    def failed(self) -> bool:
        '''Return True when the receipt status is not success.'''
        return self.status != 1

    def as_line(self) -> str:
        '''Render the summary as a single output line.'''
        state = 'failed' if self.failed else 'success'
        return (
            f'{self.tx_hash} block={self.block_number} '
            f'gas={self.gas_used} logs={self.log_count} status={state}'
        )


def _quantity(value: Any, field: str) -> int:
    '''Convert an integer or hex quantity into a non-negative int.'''
    if isinstance(value, bool):
        raise ReceiptError(f'{field} must be a quantity')
    if isinstance(value, int):
        if value < 0:
            raise ReceiptError(f'{field} must not be negative')
        return value
    if isinstance(value, str):
        text = value.strip()
        if text.startswith(('0x', '0X')):
            try:
                number = int(text, 16)
            except ValueError as exc:
                raise ReceiptError(f'{field} is not a valid hex quantity') from exc
            if number < 0:
                raise ReceiptError(f'{field} must not be negative')
            return number
        if text.isdigit():
            return int(text)
    raise ReceiptError(f'{field} must be an integer or hex quantity')


def _transaction_hash(raw: dict[str, Any], index: int) -> str:
    value = raw.get('transactionHash') or raw.get('transaction_hash')
    if not isinstance(value, str) or not value.strip():
        raise ReceiptError(f'receipt {index} has no transaction hash')
    return value.strip()


def _log_count(raw: dict[str, Any]) -> int:
    logs = raw.get('logs')
    if logs is None:
        return 0
    if not isinstance(logs, list):
        raise ReceiptError('logs must be a list')
    return len(logs)


def normalize_receipt(raw: Any, index: int = 0) -> ReceiptSummary:
    '''Validate one receipt object and return a summary.'''
    if not isinstance(raw, dict):
        raise ReceiptError(f'receipt {index} must be an object')
    tx_hash = _transaction_hash(raw, index)
    block_number = _quantity(raw.get('blockNumber', raw.get('block_number', 0)), 'blockNumber')
    gas_value = raw.get('gasUsed', raw.get('gas_used'))
    gas_used = _quantity(gas_value, 'gasUsed')
    status = _quantity(raw.get('status', 1), 'status')
    return ReceiptSummary(tx_hash, block_number, gas_used, _log_count(raw), status)


def _receipt_items(payload: Any) -> list[Any]:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        if 'receipts' in payload:
            items = payload['receipts']
            if not isinstance(items, list):
                raise ReceiptError('receipts must be a list')
            return items
        if 'transactionHash' in payload or 'transaction_hash' in payload:
            return [payload]
    raise ReceiptError('expected a receipt array or an object with a receipts array')


def load_receipts(path: str | Path) -> list[ReceiptSummary]:
    '''Read a JSON file and normalize every receipt it contains.'''
    source = Path(path)
    try:
        text = source.read_text(encoding='utf-8')
    except OSError as exc:
        raise ReceiptError(f'cannot read {source}: {exc.strerror or exc}') from exc
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ReceiptError(f'invalid JSON at line {exc.lineno}: {exc.msg}') from exc
    return [normalize_receipt(item, index) for index, item in enumerate(_receipt_items(payload))]


def failed_only(receipts: Iterable[ReceiptSummary]) -> list[ReceiptSummary]:
    '''Return only receipts whose status is not success.'''
    return [receipt for receipt in receipts if receipt.failed]
