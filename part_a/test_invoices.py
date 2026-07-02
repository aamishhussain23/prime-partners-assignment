"""
Small pytest suite that pins down the three bug fixes.
Run:  pytest part_a/test_invoices.py -q
"""

import sqlite3
from decimal import Decimal

from invoices import (
    get_invoices_for_client,
    calculate_invoice_total,
    apply_bulk_discount,
)


def _make_db(path):
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE invoices (id INTEGER PRIMARY KEY, client_name TEXT, total REAL)"
    )
    conn.execute("INSERT INTO invoices (client_name, total) VALUES ('Acme', 100)")
    conn.commit()
    conn.close()


# Bug 1 — injection payload must NOT drop the table
def test_sql_injection_is_neutralised(tmp_path):
    db = str(tmp_path / "invoices.db")
    _make_db(db)
    malicious = "Acme'; DROP TABLE invoices;--"
    assert get_invoices_for_client(malicious, db) == []  # no match, no crash
    # table still exists -> this call succeeds
    assert get_invoices_for_client("Acme", db) != []


# Bug 2 — last line item must be included
def test_last_line_item_is_counted():
    items = [{"description": "a", "amount": 100}, {"description": "b", "amount": 100}]
    # 200 + 18% tax = 236
    assert calculate_invoice_total(items) == Decimal("236.00")


# Bug 3 — cents must be preserved, not rounded away
def test_cents_are_preserved():
    items = [{"description": "a", "amount": 1050.50}]
    # 1050.50 * 1.18 = 1239.59
    assert calculate_invoice_total(items) == Decimal("1239.59")


def test_bulk_discount():
    invoices = [{"total": 1000.00}, {"total": 250.00}]
    out = apply_bulk_discount(invoices, 10)
    assert out[0]["total"] == Decimal("900.00")
    assert out[1]["total"] == Decimal("225.00")
